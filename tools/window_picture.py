"""Takes a picture of one window, also when it is outside the screen.

tools/take_screenshot.py uses it. Pillow has ImageGrab for this, but that gives an
empty picture for windows that show a web page, like ours.
"""

import ctypes
from ctypes import wintypes

from PIL import Image

# Tells Windows to include content that the graphics card draws, such as web pages
PRINT_FULL_CONTENT = 2
# Tells Windows to measure in real pixels, not in scaled ones
REAL_PIXELS_FOR_EACH_SCREEN = -4
# The visible frame. The normal window size also counts an invisible border.
DWM_VISIBLE_FRAME = 9
BYTES_PER_PIXEL = 4

user32 = ctypes.WinDLL("user32")
gdi32 = ctypes.WinDLL("gdi32")
# Without these types, Python would cut the 64-bit window numbers in half
user32.GetDC.restype = wintypes.HDC
user32.GetDC.argtypes = [wintypes.HWND]
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.PrintWindow.argtypes = [wintypes.HWND, wintypes.HDC, wintypes.UINT]
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleBitmap.restype = wintypes.HBITMAP
gdi32.CreateCompatibleBitmap.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int]
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.GetBitmapBits.argtypes = [wintypes.HBITMAP, wintypes.LONG, ctypes.c_void_p]
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wintypes.HDC]


def take_window_picture(window):
    user32.SetThreadDpiAwarenessContext(REAL_PIXELS_FOR_EACH_SCREEN)
    outer = wintypes.RECT()
    user32.GetWindowRect(window, ctypes.byref(outer))
    picture = _print_window(window, outer.right - outer.left, outer.bottom - outer.top)

    visible = wintypes.RECT()
    ctypes.windll.dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(window), DWM_VISIBLE_FRAME, ctypes.byref(visible), ctypes.sizeof(visible)
    )
    return picture.crop(
        (
            visible.left - outer.left,
            visible.top - outer.top,
            visible.right - outer.left,
            visible.bottom - outer.top,
        )
    )


def _print_window(window, width, height):
    """Let Windows draw the window into memory, and copy the pixels from there."""
    screen = user32.GetDC(None)
    memory = gdi32.CreateCompatibleDC(screen)
    bitmap = gdi32.CreateCompatibleBitmap(screen, width, height)
    gdi32.SelectObject(memory, bitmap)
    user32.PrintWindow(window, memory, PRINT_FULL_CONTENT)
    pixels = ctypes.create_string_buffer(width * height * BYTES_PER_PIXEL)
    gdi32.GetBitmapBits(bitmap, len(pixels), pixels)
    gdi32.DeleteDC(memory)
    gdi32.DeleteObject(bitmap)
    user32.ReleaseDC(None, screen)
    # Windows stores blue, green, red and one unused byte
    return Image.frombuffer("RGB", (width, height), pixels, "raw", "BGRX", 0, 1)
