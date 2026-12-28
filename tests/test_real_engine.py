"""Tests with the real model on the graphics card.

They check facts that every good translation has (numbers, names, code), not exact words.
"""

import subprocess
import sys
import textwrap
import time

import pytest
from test_logic import collect

from translator import config
from translator.engine import Engine
from translator.models import MODELS
from translator.translation import Translator

STOP_TIMEOUT_SECONDS = 10
LONGEST_WAIT_SECONDS = 2
FAST = MODELS["fast"]
ACCURATE = MODELS["accurate"]

pytestmark = pytest.mark.skipif(
    not all(file.exists() for file in (config.ENGINE_FILE, FAST.file, ACCURATE.file)),
    reason="A model or llama.cpp is missing. See README.md, 'Install'.",
)


@pytest.fixture(scope="module")
def translator(tmp_path_factory):
    # Not the normal log file, because the user may have the program open
    config.ENGINE_LOG_FILE = tmp_path_factory.mktemp("engine") / "engine.log"
    engine = Engine()
    yield Translator(engine)
    engine.stop()


def test_english_to_chinese_keeps_numbers_code_and_links(translator):
    text = "Run `pip install foo==2.1.3` before 5 May.\n\n- See https://example.com/docs?a=1"
    translation, last_event = collect(translator.translate(FAST, text, "auto", ""))
    assert last_event == {"type": "done"}
    assert "`pip install foo==2.1.3`" in translation
    assert "https://example.com/docs?a=1" in translation
    assert "\n\n- " in translation
    assert "\u8fd0\u884c" in translation  # "run"


def test_chinese_to_english_gets_the_money_right(translator):
    # "The company bought back shares for 30 million yuan."
    text = "\u516c\u53f8\u4ee53000\u4e07\u5143\u56de\u8d2d\u4e86\u80a1\u4efd\u3002"
    translation, _ = collect(translator.translate(FAST, text, "auto", ""))
    assert "30 million" in translation


def test_word_list_decides_the_translation(translator):
    text = "The pipeline is old."
    translation, _ = collect(translator.translate(FAST, text, "German", "pipeline = Datenstrecke"))
    assert "Datenstrecke" in translation


def test_changing_the_model_works_and_the_accurate_one_translates(translator):
    # "Unless Party A agrees in writing"
    text = "\u9664\u975e\u7532\u65b9\u4e66\u9762\u540c\u610f"
    events = list(translator.translate(ACCURATE, text, "auto", ""))
    assert events[0] == {"type": "loading"}
    translation, last_event = collect(events)
    assert last_event == {"type": "done"}
    assert "Unless Party A" in translation


def test_a_short_text_does_not_wait_for_stopped_long_texts(translator):
    long_text = "The quick brown fox jumps over the lazy dog. " * 300
    for number in range(4):
        events = translator.translate(FAST, f"{number} {long_text}", "German", "")
        # Go on until the workers have started, then hang up like the page does
        while next(events)["type"] not in ("text", "waiting"):
            pass
        events.close()
    start_time = time.monotonic()
    translation, _ = collect(translator.translate(FAST, "Good morning", "German", ""))
    assert "Guten Morgen" in translation
    assert time.monotonic() - start_time < LONGEST_WAIT_SECONDS


def test_an_engine_that_dies_gives_an_error_and_starts_again(translator):
    long_text = "A new day begins and the birds are singing. " * 100
    events = translator.translate(FAST, long_text, "French", "")
    while next(events)["type"] != "text":
        pass
    translator._engine.stop()
    assert collect_last(events)["type"] == "error"
    translation, _ = collect(translator.translate(FAST, "Good morning", "French", ""))
    assert "Bonjour" in translation


def collect_last(events):
    *_, last_event = events
    return last_event


def test_engine_stops_when_the_program_is_killed():
    """Start a small program with a child in our job, kill it hard, and look for the child."""
    program = textwrap.dedent(
        f"""
        import subprocess, sys, time
        sys.path.insert(0, {str(config.PROJECT_FOLDER)!r})
        from translator.windows_job import stop_together_with_us
        child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
        stop_together_with_us(child)
        print(child.pid, flush=True)
        time.sleep(60)
        """
    )
    parent = subprocess.Popen([sys.executable, "-c", program], stdout=subprocess.PIPE, text=True)
    child_id = int(parent.stdout.readline())
    assert _is_running(child_id)
    parent.kill()
    parent.wait()
    deadline = time.monotonic() + STOP_TIMEOUT_SECONDS
    while _is_running(child_id) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert not _is_running(child_id)


def _is_running(process_id):
    result = subprocess.run(
        ["tasklist", "/FI", f"PID eq {process_id}", "/NH"], capture_output=True, text=True
    )
    return str(process_id) in result.stdout
