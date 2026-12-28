"""Makes the picture for README.md: the real app window with the real "Accurate" model.

Close Local Translator and Llama Studio first, then run it from the project folder:
uv run python tools/take_screenshot.py docs/images/screenshot.png
The tool opens its own window outside the screen.
"""

import sys
import tempfile
from pathlib import Path

from playwright.sync_api import expect

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from tools.app_window_control import open_controlled_app  # noqa: E402 (needs the line above)
from tools.window_picture import take_window_picture  # noqa: E402
from translator.app_window import WINDOW_MIN_SIZE  # noqa: E402
from translator.single_window import WINDOW_TITLE, find_window  # noqa: E402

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


def save_screenshot(picture_file, data_folder):
    with open_controlled_app(data_folder) as page:
        # Otherwise the time in the picture would include loading the model
        expect(page.locator("#status")).to_have_text("Ready", timeout=LOADING_TIMEOUT_MS)
        page.fill("#source", EXAMPLE_TEXT)
        # The time next to the language appears when the translation is complete
        expect(page.locator("#result-info")).to_contain_text(" s", timeout=TRANSLATION_TIMEOUT_MS)
        picture = take_window_picture(find_window(WINDOW_TITLE))
    # The user may have opened the app in the meantime; a minimized window is very small
    if picture.width < WINDOW_MIN_SIZE[0]:
        sys.exit("The window was minimized. Close Local Translator, then try again.")
    picture.save(picture_file)


def main():
    if len(sys.argv) != 2:
        sys.exit("Say where to save the picture, for example docs/images/screenshot.png")
    if find_window(WINDOW_TITLE):
        sys.exit("Local Translator is open. Close its window first, then try again.")
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as data_folder:
        save_screenshot(sys.argv[1], data_folder)
    print(f"Saved {sys.argv[1]}")


if __name__ == "__main__":
    main()
