"""Cuts a long text into pieces that the model can translate at the same time.

A piece holds as many whole lines as fit, because the model translates better when it sees
the sentences around a sentence. The empty space around a piece is kept apart, so the
translation gets exactly the same empty lines as the source.
"""

import re
from dataclasses import dataclass

from translator.config import MAX_PIECE_TOKENS

_LINE_WITH_ITS_ENDING = re.compile(r"[^\n]*\n+|[^\n]+")
# A sentence ends with . ! ? and a space, or with a Chinese full stop, ! or ? (no space needed)
_SENTENCE = re.compile(
    r".*?(?:[.!?;][\"')\]]*\s+|[\u3002\uff01\uff1f\uff1b][\u201d\u2019\u300d\u300f]*|$)", re.S
)
# Chinese, Japanese and Korean characters are about one token each
_WIDE_CHARACTER = re.compile(r"[\u3040-\u30ff\u3400-\u9fff\uac00-\ud7af]")
_TOKENS_PER_OTHER_CHARACTER = 0.35


@dataclass(frozen=True)
class Piece:
    space_before: str
    text: str
    space_after: str


def estimate_tokens(text):
    wide_count = len(_WIDE_CHARACTER.findall(text))
    return wide_count + (len(text) - wide_count) * _TOKENS_PER_OTHER_CHARACTER


def split_text(text):
    """Return the pieces. Joined together again they give exactly the same text."""
    pieces = []
    current_text = ""
    for part in _cut_into_small_parts(text.replace("\r\n", "\n")):
        if current_text.strip() and estimate_tokens(current_text + part) > MAX_PIECE_TOKENS:
            pieces.append(_make_piece(current_text))
            current_text = ""
        current_text += part
    if current_text:
        pieces.append(_make_piece(current_text))
    return pieces


def _cut_into_small_parts(text):
    """Yield whole lines. Only a line that is too long is cut, at the end of sentences."""
    for line in _LINE_WITH_ITS_ENDING.findall(text):
        if estimate_tokens(line) <= MAX_PIECE_TOKENS:
            yield line
            continue
        for sentence in _SENTENCE.findall(line):
            yield from _cut_by_length(sentence)


def _cut_by_length(sentence):
    """Cut a "sentence" without any full stop, for example a very long list of words."""
    while estimate_tokens(sentence) > MAX_PIECE_TOKENS:
        # One token is at least one character, so this many characters always fit
        last_space = sentence.rfind(" ", 1, MAX_PIECE_TOKENS)
        cut_position = last_space + 1 if last_space > 0 else MAX_PIECE_TOKENS
        yield sentence[:cut_position]
        sentence = sentence[cut_position:]
    if sentence:
        yield sentence


def _make_piece(text):
    core = text.strip()
    if not core:
        return Piece(space_before=text, text="", space_after="")
    start = text.index(core)
    return Piece(text[:start], core, text[start + len(core) :])
