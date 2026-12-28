"""Makes the window of the app.

pywebview shows our page inside a normal Windows window, so no browser is needed. The page
comes from web_server.py, which runs in the background of the same program.
"""

import ctypes
import socket
import winreg

import webview

from translator import config
from translator.errors import TranslatorError
from translator.single_window import WINDOW_TITLE
from translator.web_server import engine, start_web_server

ICON_FILE = config.PROJECT_FOLDER / "assets" / "app.ico"
WINDOW_WIDTH = 1180
WINDOW_HEIGHT = 760
WINDOW_MIN_SIZE = (480, 480)
# The same as --page in static/css/app.css, so the window does not flash while loading
LIGHT_BACKGROUND = "#f2f4f3"
DARK_BACKGROUND = "#171b1a"
THEME_SETTINGS = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
# Windows groups taskbar buttons by this name. Without our own name, the app
# would share Python's taskbar button and show Python's icon.
WINDOWS_APP_ID = "LocalTranslator.App"


def run_app(port=config.SERVER_PORT, data_folder=config.WINDOW_DATA_FOLDER, **window_settings):
    """Open the window and wait until it is closed. Tests choose other settings."""
    if _is_port_used(port):
        raise TranslatorError(
            f"Another program uses port {port}. Close that program or restart the computer."
        )
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(WINDOWS_APP_ID)
    start_web_server(port)
    background_color = DARK_BACKGROUND if _is_windows_dark() else LIGHT_BACKGROUND
    window = webview.create_window(
        WINDOW_TITLE,
        # First an empty page: the right-click menu can only be allowed for the page after it
        html=f"<body style='background: {background_color}'></body>",
        width=WINDOW_WIDTH,
        height=WINDOW_HEIGHT,
        min_size=WINDOW_MIN_SIZE,
        background_color=background_color,
        text_select=True,
        **window_settings,
    )
    window.events.loaded += lambda: _show_our_page(window, f"http://{config.SERVER_HOST}:{port}/")
    try:
        # Without "private mode", the window remembers the word list and the choices
        webview.start(icon=str(ICON_FILE), private_mode=False, storage_path=str(data_folder))
    finally:
        engine.stop()


def _show_our_page(window, page_url):
    """Runs after each page. Replaces the empty first page."""
    if (window.get_current_url() or "").startswith(page_url):
        return
    # A part of .NET. Python can find it only after pywebview has started .NET.
    from System import Action

    # Windows allows changes to a window only in the thread that made it
    window.native.Invoke(Action(lambda: _allow_right_click_menu(window)))
    window.load_url(page_url)


def _allow_right_click_menu(window):
    """pywebview turns this menu off, but copy and paste by mouse are useful here."""
    window.native.webview.CoreWebView2.Settings.AreDefaultContextMenusEnabled = True


def _is_port_used(port):
    with socket.socket() as connection:
        return connection.connect_ex((config.SERVER_HOST, port)) == 0


def _is_windows_dark():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, THEME_SETTINGS) as settings:
            uses_light_theme, _ = winreg.QueryValueEx(settings, "AppsUseLightTheme")
            return not uses_light_theme
    except OSError:
        return False  # the setting does not exist, so Windows is light
