"""Tests of the real app window, outside the screen. The engine is a fake one.

The Copy button is not tested here, because this window uses the real clipboard of the user.

What the page does is tested in test_page.py. Here we test what only the window can break.
"""

from pathlib import Path

from playwright.sync_api import expect

from tools.app_window_control import find_free_port, open_controlled_app
from translator.app_window import WINDOW_BACKGROUND_COLOR
from translator.config import PROJECT_FOLDER

START_SCRIPT = Path(__file__).resolve().parent / "window_with_fake_engine.py"
# What the user would see selected after pressing Ctrl+A in the translation
SELECT_TRANSLATION = """() => {
  getSelection().selectAllChildren(document.getElementById('translation'));
  return getSelection().toString();
}"""


def test_window_and_page_have_the_same_background():
    style_sheet = (PROJECT_FOLDER / "static" / "css" / "app.css").read_text(encoding="utf-8")
    assert f"--page: {WINDOW_BACKGROUND_COLOR};" in style_sheet


def test_window_translates_and_remembers_choices_after_a_restart(tmp_path):
    app_port = find_free_port()
    with open_controlled_app(tmp_path, START_SCRIPT, app_port) as page:
        expect(page.locator("#status")).to_have_text("Ready")
        page.fill("#source", "hello window")
        expect(page.locator("#translation")).to_have_text("HELLO WINDOW")
        assert page.evaluate(SELECT_TRANSLATION) == "HELLO WINDOW"
        page.select_option("#language", "French")
        page.click("#show-glossary")
        page.fill("#glossary", "cat = chat")
    with open_controlled_app(tmp_path, START_SCRIPT, app_port) as page:
        expect(page.locator("#language")).to_have_value("French")
        expect(page.locator("#glossary")).to_have_value("cat = chat")
