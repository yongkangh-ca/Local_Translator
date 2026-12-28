"""Makes the picture for README.md. It uses the real page and the real "Accurate" model.

Close Local Translator and Llama Studio first, then run it from the project folder:
uv run python tools/take_screenshot.py docs/images/screenshot.png
"""

import sys
import threading
from pathlib import Path

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import app as app_module  # noqa: E402 (needs the line above)

ANY_FREE_PORT = 0
WINDOW_SIZE = {"width": 1200, "height": 620}
LOADING_TIMEOUT_MS = 120_000
TRANSLATION_TIMEOUT_MS = 60_000
# Invented text, so no private text can get into the picture
EXAMPLE_TEXT = """The night train to the coast

The last train left at 11:40 p.m., and by midnight the city lights were gone. An old man \
across the aisle poured two cups of tea and pushed one toward me without a word.

"First time to the sea?" he asked at last.

- Tickets: $18.50 each
- Timetable: https://example.com/trains
"""


def take_screenshot(page, site_url, picture_file):
    page.goto(site_url)
    # Otherwise the time in the picture would include loading the model
    expect(page.locator("#status")).to_have_text("Ready", timeout=LOADING_TIMEOUT_MS)
    page.fill("#source", EXAMPLE_TEXT)
    # The time next to the language appears when the translation is complete
    expect(page.locator("#result-info")).to_contain_text(" s", timeout=TRANSLATION_TIMEOUT_MS)
    page.screenshot(path=picture_file)


def main():
    if len(sys.argv) != 2:
        sys.exit("Say where to save the picture, for example docs/images/screenshot.png")
    server = make_server("127.0.0.1", ANY_FREE_PORT, app_module.app, threaded=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(channel="msedge")
            # Two picture dots for each page dot keep the text sharp on GitHub
            page = browser.new_page(viewport=WINDOW_SIZE, device_scale_factor=2)
            take_screenshot(page, f"http://127.0.0.1:{server.server_port}/", sys.argv[1])
            browser.close()
    finally:
        server.shutdown()
        app_module.engine.stop()
    print(f"Saved {sys.argv[1]}")


if __name__ == "__main__":
    main()
