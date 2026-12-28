"""Keeps the app to one window: a second start only shows the window that is already open.

Two copies would load the model twice, and the graphics memory is too small for that.
"""

import ctypes
import time
from ctypes import wintypes

WINDOW_TITLE = "Local Translator"
# pywebview makes its windows with Windows Forms, whose window kinds start like this
PYWEBVIEW_WINDOW_KIND = "WindowsForms"
MAX_TEXT_LENGTH = 256
# The other copy may have started only a moment ago and have no window yet
WAIT_FOR_WINDOW_SECONDS = 10
RETRY_SECONDS = 0.2

COPY_MARK_NAME = "LocalTranslator.OnlyOneCopy"
ERROR_ALREADY_EXISTS = 183
RESTORE_WINDOW = 9
WARNING_ICON = 0x30

_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_kernel32.CreateMutexW.restype = wintypes.HANDLE
_kernel32.CreateMutexW.argtypes = [wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR]
_user32 = ctypes.WinDLL("user32")
_WINDOW_CHECKER = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
_user32.EnumWindows.argtypes = [_WINDOW_CHECKER, wintypes.LPARAM]
_user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
_user32.IsIconic.argtypes = [wintypes.HWND]
_user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
_user32.SetForegroundWindow.argtypes = [wintypes.HWND]


def is_first_copy():
    """Leave a mark in Windows (a "mutex"). Windows removes it when this program ends."""
    _kernel32.CreateMutexW(None, False, COPY_MARK_NAME)
    return ctypes.get_last_error() != ERROR_ALREADY_EXISTS


def show_open_window():
    deadline = time.monotonic() + WAIT_FOR_WINDOW_SECONDS
    while time.monotonic() < deadline:
        window = find_window(WINDOW_TITLE)
        if window:
            if _user32.IsIconic(window):  # it is minimized
                _user32.ShowWindow(window, RESTORE_WINDOW)
            _user32.SetForegroundWindow(window)
            return
        time.sleep(RETRY_SECONDS)
    show_message("Local Translator is already starting. Wait a moment, then try again.")


def find_window(title):
    """Return the window's number in Windows, or None when there is no such window."""
    found_windows = []

    def check_window(window, _unused):
        # Other programs can have the same title (a folder in Explorer), so check the kind too
        if _read_text(_user32.GetWindowTextW, window) == title:
            if _read_text(_user32.GetClassNameW, window).startswith(PYWEBVIEW_WINDOW_KIND):
                found_windows.append(window)
        return True

    _user32.EnumWindows(_WINDOW_CHECKER(check_window), 0)
    return found_windows[0] if found_windows else None


def _read_text(windows_function, window):
    text = ctypes.create_unicode_buffer(MAX_TEXT_LENGTH)
    windows_function(window, text, MAX_TEXT_LENGTH)
    return text.value


def show_message(message):
    _user32.MessageBoxW(None, message, WINDOW_TITLE, WARNING_ICON)
