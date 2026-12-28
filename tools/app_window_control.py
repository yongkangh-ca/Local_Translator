"""Opens the real app window outside the screen and controls it with Playwright.

tests/test_window.py and tools/take_screenshot.py use it. Example:
    with open_controlled_app(data_folder) as page:
        page.fill("#source", "Hello")
It uses its own port and its own data folder, so it never touches the user's window or word list.
"""

import socket
import subprocess
import sys
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

PROJECT_FOLDER = Path(__file__).resolve().parent.parent
START_TIMEOUT_SECONDS = 30
CLOSE_TIMEOUT_SECONDS = 15
RETRY_SECONDS = 0.2
# Far to the left of the screen, so the window does not disturb the user
OUTSIDE_THE_SCREEN = -10000


@contextmanager
def open_controlled_app(data_folder, start_script=__file__, app_port=None):
    """Give the page inside the window, and close the app afterwards.

    start_script must call run_app_outside_the_screen(). A test can use its own script to
    replace the engine first. Use the same app_port again to see the settings of last time.
    """
    app_port = app_port or find_free_port()
    control_port = find_free_port()
    app_process = subprocess.Popen(
        [sys.executable, str(start_script), str(app_port), str(control_port), str(data_folder)],
        cwd=PROJECT_FOLDER,
        stdin=subprocess.PIPE,
    )
    with sync_playwright() as playwright:
        # Close the app before Playwright, which could wait forever for an open page
        try:
            yield _connect(playwright, app_process, app_port, control_port)
        finally:
            _close_app(app_process)


def _close_app(app_process):
    """Close the window like a user does, so it can save its data. Use force only if needed."""
    app_process.stdin.close()  # _close_window_with_input() waits for this
    try:
        app_process.wait(CLOSE_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        # Python in .venv starts a second process, so "/T" (the whole tree) is needed
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(app_process.pid)], capture_output=True)
        raise RuntimeError("The app did not end after its window was closed.") from None


def find_free_port():
    with socket.socket() as free_socket:
        free_socket.bind(("127.0.0.1", 0))
        return free_socket.getsockname()[1]


def _connect(playwright, app_process, app_port, control_port):
    deadline = time.monotonic() + START_TIMEOUT_SECONDS
    while time.monotonic() < deadline:
        if app_process.poll() is not None:
            raise RuntimeError("The app closed while starting. Run app.py to see why.")
        try:
            browser = playwright.chromium.connect_over_cdp(f"http://127.0.0.1:{control_port}")
            page = browser.contexts[0].pages[0]
            page.wait_for_url(f"http://127.0.0.1:{app_port}/")
            return page
        except (PlaywrightError, IndexError):
            # The window is not ready yet
            time.sleep(RETRY_SECONDS)
    raise RuntimeError("The app window did not open in time.")


def run_app_outside_the_screen():
    """The start script calls this. It reads what open_controlled_app wrote after its name."""
    sys.path.insert(0, str(PROJECT_FOLDER))
    import webview

    from translator.app_window import run_app

    app_port, control_port, data_folder = sys.argv[1:]
    webview.settings["REMOTE_DEBUGGING_PORT"] = int(control_port)
    threading.Thread(target=_close_window_with_input, daemon=True).start()
    run_app(int(app_port), data_folder, x=OUTSIDE_THE_SCREEN, y=0, focus=False)


def _close_window_with_input():
    """Close the window when the program that started us closes our input, or ends."""
    import webview

    sys.stdin.read()
    # The list is empty when the user has closed the window from the taskbar
    for window in webview.windows:
        window.destroy()


if __name__ == "__main__":
    run_app_outside_the_screen()
