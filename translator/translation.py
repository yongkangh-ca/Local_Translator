"""Translates a whole text: cuts it, translates several pieces at once, and reports events.

The page gets the events one by one and shows the text while it grows:
- {"type": "loading"}                             the model is not in the memory yet; please wait
- {"type": "start", "target": "English", "pieceCount": 3}
- {"type": "text", "piece": 0, "text": "Hello"}   add this text to piece 0
- {"type": "restart", "piece": 0}                 forget the text of piece 0, a better one follows
- {"type": "error", "message": "..."}             what went wrong; no more events follow
- {"type": "waiting"}                             nothing new; the page ignores this
- {"type": "done"}
"""

import queue
import re
import threading
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

from translator import config
from translator.errors import TranslatorError
from translator.glossary import find_used_terms, parse_glossary
from translator.languages import choose_target
from translator.models import Model
from translator.prompts import make_prompt
from translator.stop_signal import StopSignal
from translator.text_splitter import estimate_tokens, split_text

# We only notice that the page hung up when we send something, so we never stay silent for long
_LONGEST_SILENCE_SECONDS = 0.2
# Empty lines stand between paragraphs. The brackets make split() keep them in the result.
_EMPTY_LINES = re.compile(r"(\n[ \t]*\n\s*)")
# A worker sends this instead of text when it throws its translation away and starts again
START_AGAIN = object()


class TranslationMemory:
    """Remembers finished translations. It forgets the oldest ones, and all when we stop."""

    def __init__(self, max_count):
        self._translations = OrderedDict()
        self._max_count = max_count
        self._lock = threading.Lock()

    def find(self, key):
        with self._lock:
            if key in self._translations:
                self._translations.move_to_end(key)
            return self._translations.get(key)

    def remember(self, key, translation):
        with self._lock:
            self._translations[key] = translation
            if len(self._translations) > self._max_count:
                self._translations.popitem(last=False)


@dataclass(frozen=True)
class Job:
    """What stays the same for all pieces of one text."""

    model: Model
    engine_port: int
    target_language: str
    terms: list
    stop_signal: StopSignal


class Translator:
    def __init__(self, engine):
        self._engine = engine
        self._memory = TranslationMemory(config.REMEMBERED_TRANSLATIONS)

    def translate(self, model, text, requested_language, glossary_text):
        """Yield the events. Closing this generator stops the work."""
        if not self._engine.is_ready(model):
            yield {"type": "loading"}
        try:
            engine_port = self._engine.make_ready(model)
        except TranslatorError as error:
            yield {"type": "error", "message": str(error)}
            return
        job = Job(
            model=model,
            engine_port=engine_port,
            target_language=choose_target(requested_language, text),
            terms=parse_glossary(glossary_text),
            stop_signal=StopSignal(),
        )
        pieces = split_text(text)
        yield {"type": "start", "target": job.target_language, "pieceCount": len(pieces)}

        events = queue.Queue()
        workers = ThreadPoolExecutor(config.PIECES_AT_THE_SAME_TIME)
        try:
            for number, piece in enumerate(pieces):
                workers.submit(self._translate_piece, number, piece, job, events)
            yield from _pass_on_events(events, len(pieces))
        finally:
            # We also come here when the page hangs up, for example after more typing
            job.stop_signal.stop()
            workers.shutdown(wait=False, cancel_futures=True)

    def _translate_piece(self, number, piece, job, events):
        """Runs in a worker thread. Always ends with a "piece done" or an "error" event."""
        try:
            for new_text in self._stream_piece(piece, job):
                if new_text is START_AGAIN:
                    events.put({"type": "restart", "piece": number})
                else:
                    events.put({"type": "text", "piece": number, "text": new_text})
            events.put({"type": "piece done"})
        except TranslatorError as error:
            events.put({"type": "error", "message": str(error)})
        except Exception as error:  # a silent thread would leave the page waiting forever
            events.put({"type": "error", "message": f"Something unexpected went wrong: {error}"})

    def _stream_piece(self, piece, job):
        yield piece.space_before
        if piece.text:
            translation = ""
            for new_text in self._stream_translation(piece.text, job):
                translation += new_text
                yield new_text
            if not job.stop_signal.is_stopped() and has_lost_paragraphs(piece.text, translation):
                yield START_AGAIN
                yield piece.space_before
                yield from self._stream_each_paragraph(piece.text, job)
        yield piece.space_after

    def _stream_each_paragraph(self, text, job):
        """Slower, and the model sees less context, but no paragraph can get lost."""
        for part in _EMPTY_LINES.split(text):
            if part.strip():
                yield from self._stream_translation(part, job)
            else:
                yield part

    def _stream_translation(self, source_text, job):
        used_terms = find_used_terms(job.terms, source_text)
        prompt = make_prompt(source_text, job.target_language, used_terms)
        memory_key = (job.model, prompt)
        remembered_translation = self._memory.find(memory_key)
        if remembered_translation is not None:
            yield remembered_translation
            return
        max_output_tokens = (
            int(estimate_tokens(source_text) * config.MAX_OUTPUT_PER_INPUT_TOKEN)
            + config.EXTRA_OUTPUT_TOKENS
        )
        translation = ""
        for new_text in self._engine.stream_answer(
            job.engine_port, prompt, max_output_tokens, job.stop_signal
        ):
            translation += new_text
            yield new_text
        # A cancelled translation is not complete, so it must not be used again
        if not job.stop_signal.is_stopped():
            self._memory.remember(memory_key, translation)


def has_lost_paragraphs(source_text, translation):
    """The model sometimes skips a paragraph, mostly when a text repeats itself."""
    return _count_paragraphs(translation) < _count_paragraphs(source_text)


def _count_paragraphs(text):
    return sum(1 for part in _EMPTY_LINES.split(text) if part.strip())


def _pass_on_events(events, piece_count):
    unfinished_count = piece_count
    while unfinished_count > 0:
        try:
            event = events.get(timeout=_LONGEST_SILENCE_SECONDS)
        except queue.Empty:
            event = {"type": "waiting"}
        if event["type"] == "piece done":
            unfinished_count -= 1
            continue
        yield event
        if event["type"] == "error":
            return
    yield {"type": "done"}
