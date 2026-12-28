"""Tests of the page in Microsoft Edge, used like a person. The engine is a fake one."""

import threading

import pytest
from fake_engine import FakeEngine
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from translator import web_server
from translator.translation import Translator

ANY_FREE_PORT = 0


@pytest.fixture(scope="module")
def site():
    """The real server with a fake engine, and a browser."""
    web_server.engine = FakeEngine()
    web_server.translator = Translator(web_server.engine)
    server = make_server("127.0.0.1", ANY_FREE_PORT, web_server.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        yield browser, f"http://127.0.0.1:{server.server_port}/"
        browser.close()
    server.shutdown()


@pytest.fixture
def page(site):
    browser, site_url = site
    # Each context has its own storage, so no test sees the settings of another one
    context = browser.new_context(permissions=["clipboard-read", "clipboard-write"])
    page = context.new_page()
    script_errors = []
    page.on("pageerror", lambda error: script_errors.append(str(error)))
    page.goto(site_url)
    expect(page.locator("#status")).to_have_text("Ready")
    yield page
    context.close()
    assert script_errors == []


def test_typing_translates_without_a_click(page):
    page.locator("#source").press_sequentially("hello world")
    expect(page.locator("#translation")).to_have_text("HELLO WORLD")
    expect(page.locator("#result-info")).to_contain_text("Simplified Chinese")
    expect(page.locator("#character-count")).to_have_text("11 characters")


def test_copy_swap_and_clear(page):
    page.fill("#source", "first line\n\nsecond line")
    expect(page.locator("#translation")).to_have_text("FIRST LINE\n\nSECOND LINE")
    page.click("#copy")
    expect(page.locator("#copy")).to_have_text("Copied")
    copied_text = page.evaluate("navigator.clipboard.readText()")
    assert copied_text.replace("\r\n", "\n") == "FIRST LINE\n\nSECOND LINE"
    page.click("#swap")
    expect(page.locator("#source")).to_have_value("FIRST LINE\n\nSECOND LINE")
    page.click("#clear")
    expect(page.locator("#translation")).to_have_text("")


def test_language_and_word_list_are_kept_after_a_reload(page):
    page.select_option("#language", "French")
    page.select_option("#model", "fast")
    page.click("#show-glossary")
    page.fill("#glossary", "cat = chat")
    page.reload()
    expect(page.locator("#language")).to_have_value("French")
    expect(page.locator("#model")).to_have_value("fast")
    expect(page.locator("#glossary")).to_have_value("cat = chat")


def test_translated_code_is_shown_as_text_and_never_runs(page):
    page.fill("#source", "<img src=x onerror=alert(1)>")
    expect(page.locator("#translation")).to_have_text("<IMG SRC=X ONERROR=ALERT(1)>")
    assert page.locator("#translation img").count() == 0
