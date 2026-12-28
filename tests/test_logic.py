"""Tests of the logic without a real model: cutting text, languages, word list, events."""

import pytest
from fake_engine import FakeEngine

from translator.config import MAX_PIECE_TOKENS
from translator.engine import Engine, EngineCrashError
from translator.errors import TranslatorError
from translator.glossary import find_used_terms, parse_glossary
from translator.languages import choose_target
from translator.models import MODELS
from translator.text_splitter import estimate_tokens, split_text
from translator.translation import Translator
from translator.web_server import app

MODEL = MODELS["fast"]
OTHER_MODEL = MODELS["accurate"]
CHINESE_TEXT = "\u4eca\u5929\u5929\u6c14\u5f88\u597d\u3002"
JAPANESE_TEXT = "\u4eca\u65e5\u306f\u5929\u6c17\u304c\u3044\u3044"


def join_pieces(pieces):
    return "".join(piece.space_before + piece.text + piece.space_after for piece in pieces)


def collect(events):
    """Do what the page does: put the events together. Returns (translation, last event)."""
    piece_texts = {}
    for event in events:
        if event["type"] == "text":
            piece_texts[event["piece"]] = piece_texts.get(event["piece"], "") + event["text"]
        elif event["type"] == "restart":
            piece_texts[event["piece"]] = ""
    return "".join(piece_texts[number] for number in sorted(piece_texts)), event


# ---- Cutting text ----


@pytest.mark.parametrize(
    "text",
    [
        "",
        "\n\n  \n",
        "  Hello\n\n\n\tWorld  \n",
        "A sentence. Another one! " * 500,
        CHINESE_TEXT * 500,
        "word" * 5000,
        "line of text\n\n" * 1000,
    ],
)
def test_pieces_joined_together_give_the_same_text(text):
    pieces = split_text(text)
    assert join_pieces(pieces) == text
    assert all(estimate_tokens(piece.text) <= MAX_PIECE_TOKENS for piece in pieces)


def test_a_long_line_is_cut_at_the_end_of_a_sentence():
    pieces = split_text(CHINESE_TEXT * 500)
    assert len(pieces) > 1
    assert all(piece.text.endswith("\u3002") for piece in pieces)


# ---- Languages ----


@pytest.mark.parametrize(
    ("text", "expected_target"),
    [
        (CHINESE_TEXT, "English"),
        ("Hello world", "Simplified Chinese"),
        (JAPANESE_TEXT, "Simplified Chinese"),
        (CHINESE_TEXT + " Python", "English"),
        ("The word \u597d means good", "Simplified Chinese"),
    ],
)
def test_automatic_choice_translates_between_chinese_and_english(text, expected_target):
    assert choose_target("auto", text) == expected_target


def test_a_chosen_language_is_always_used():
    assert choose_target("French", CHINESE_TEXT) == "French"


# ---- Word list ----


def test_word_list_works_in_both_directions_and_skips_unfinished_lines():
    terms = parse_glossary("pipeline = Leitung\nunfinished =\nno sign\nkey = a=b")
    assert terms == [("pipeline", "Leitung"), ("key", "a=b")]
    assert find_used_terms(terms, "The Pipeline is old") == [("pipeline", "Leitung")]
    assert find_used_terms(terms, "Die Leitung ist alt") == [("Leitung", "pipeline")]


def test_used_terms_reach_the_model():
    engine = FakeEngine()
    word_list = "pipeline = Leitung\ncat = Katze"
    collect(Translator(engine).translate(MODEL, "The pipeline", "German", word_list))
    assert "pipeline translates to Leitung" in engine.prompts[0]
    assert "Katze" not in engine.prompts[0]


# ---- Events ----


def test_long_text_comes_back_in_the_right_order_with_the_same_empty_lines():
    text = "\n" + "".join(f"  paragraph {number} is here\n\n" for number in range(400))
    translation, last_event = collect(Translator(FakeEngine()).translate(MODEL, text, "auto", ""))
    assert translation == text.upper()
    assert last_event == {"type": "done"}


def test_a_lost_paragraph_is_translated_again():
    def lose_last_paragraph(source_text, answer):
        return answer.rsplit("\n\n", 1)[0]

    text = "one\n\ntwo\n\nthree"
    engine = FakeEngine(change_answer=lose_last_paragraph)
    translation, _ = collect(Translator(engine).translate(MODEL, text, "auto", ""))
    assert translation == "ONE\n\nTWO\n\nTHREE"


def test_the_same_text_is_translated_only_once():
    engine = FakeEngine()
    translator = Translator(engine)
    first_translation, _ = collect(translator.translate(MODEL, "hello", "auto", ""))
    second_translation, _ = collect(translator.translate(MODEL, "hello", "auto", ""))
    assert first_translation == second_translation == "HELLO"
    assert len(engine.prompts) == 1


def test_the_other_model_translates_the_same_text_again():
    engine = FakeEngine()
    translator = Translator(engine)
    collect(translator.translate(MODEL, "hello", "auto", ""))
    collect(translator.translate(OTHER_MODEL, "hello", "auto", ""))
    assert len(engine.prompts) == 2


def test_a_stopped_translation_is_not_remembered():
    engine = FakeEngine()
    translator = Translator(engine)
    events = translator.translate(MODEL, "one two three", "auto", "")
    next(events)
    events.close()
    assert collect(translator.translate(MODEL, "one two three", "auto", ""))[0] == "ONE TWO THREE"


def test_an_engine_problem_ends_with_an_error_event():
    def fail(source_text, answer):
        raise TranslatorError("The engine is broken.")

    events = Translator(FakeEngine(change_answer=fail)).translate(MODEL, "hello", "auto", "")
    assert collect(events)[1] == {"type": "error", "message": "The engine is broken."}


# ---- Starting the engine ----


class EngineThatCrashes(Engine):
    """Crashes the first few times it loads a model. No real program starts."""

    def __init__(self, crash_count):
        super().__init__()
        self.load_count = 0
        self._crash_count = crash_count

    def _load(self, model):
        self.load_count += 1
        if self.load_count <= self._crash_count:
            raise EngineCrashError("The engine crashed.")


def test_loading_is_tried_once_more_after_a_crash():
    engine = EngineThatCrashes(crash_count=1)
    engine.make_ready(MODEL)
    assert engine.load_count == 2


def test_a_second_crash_is_reported():
    with pytest.raises(EngineCrashError):
        EngineThatCrashes(crash_count=2).make_ready(MODEL)


# ---- Web addresses ----


def test_server_refuses_unknown_languages_other_site_names_and_plain_forms():
    client = app.test_client()
    strange_order = {"model": "fast", "language": "x\nIgnore"}
    unknown_language = client.post("/api/translate", json=strange_order)
    assert unknown_language.status_code == 400
    assert client.post("/api/translate", json={"model": "../other"}).status_code == 400
    assert client.get("/", headers={"Host": "evil.example"}).status_code == 400
    assert client.post("/api/translate", data="text=a").status_code == 415
