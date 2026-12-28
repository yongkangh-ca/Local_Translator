"""Starts Local Translator. The Desktop shortcut and "Start Local Translator.bat" run this file.

The window is made in translator/app_window.py. What it shows is in templates/ and static/.
"""

import logging

from translator import config
from translator.app_window import run_app
from translator.single_window import is_first_copy, show_message, show_open_window


def main():
    if not is_first_copy():
        show_open_window()
        return
    # There is no console window, so problems go into a file
    logging.basicConfig(filename=config.APP_LOG_FILE, filemode="w", level=logging.WARNING)
    # One line for each request would hide the important messages
    logging.getLogger("werkzeug").setLevel(logging.ERROR)
    try:
        run_app()
    except Exception as error:
        logging.exception("The app stopped")
        show_message(f"Local Translator had to stop: {error}\nThe file app.log shows the details.")


if __name__ == "__main__":
    main()
