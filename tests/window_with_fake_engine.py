"""The app window with a fake engine. test_window.py starts this as a separate program."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from fake_engine import FakeEngine  # noqa: E402 (needs the line above)

from tools.app_window_control import run_app_outside_the_screen  # noqa: E402
from translator import web_server  # noqa: E402
from translator.translation import Translator  # noqa: E402

if __name__ == "__main__":
    # The window stops web_server.engine at the end; that real one never started
    web_server.translator = Translator(FakeEngine())
    web_server.engine.make_ready = lambda model: 0
    run_app_outside_the_screen()
