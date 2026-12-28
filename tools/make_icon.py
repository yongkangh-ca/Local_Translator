"""Makes the Windows icon file (.ico) from static/icon.svg.

Run it from the project folder after changing the picture:
uv run python tools/make_icon.py assets/app.ico
Microsoft Edge draws the picture, because Windows has no other program for SVG files.
"""

import struct
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

SVG_FILE = Path(__file__).resolve().parent.parent / "static" / "icon.svg"
# Windows picks the best size for each place: title bars, the taskbar, the Desktop
ICON_SIZES = [16, 24, 32, 48, 64, 128, 256]


def draw_png_files():
    """Return the picture as PNG bytes, once for each size."""
    svg_text = SVG_FILE.read_text(encoding="utf-8")
    page_style = "<style>body { margin: 0 } svg { display: block; width: 100vw }</style>"
    png_files = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge")
        page = browser.new_page()
        for size in ICON_SIZES:
            page.set_viewport_size({"width": size, "height": size})
            page.set_content(page_style + svg_text)
            png_files.append(page.screenshot(omit_background=True))
        browser.close()
    return png_files


def pack_icon(png_files):
    """An .ico file is a short header, a table with one line for each picture, then the pictures."""
    header = struct.pack("<HHH", 0, 1, len(png_files))  # 1 means "icon"
    table_line_format = "<BBBBHHII"
    position = len(header) + struct.calcsize(table_line_format) * len(png_files)
    table = b""
    for size, png_file in zip(ICON_SIZES, png_files):
        # The format has one byte for the size, so 256 is written as 0
        size_byte = size % 256
        colors, unused, planes, bits_per_pixel = 0, 0, 1, 32
        table += struct.pack(
            table_line_format,
            *(size_byte, size_byte, colors, unused, planes, bits_per_pixel),
            *(len(png_file), position),
        )
        position += len(png_file)
    return header + table + b"".join(png_files)


def main():
    if len(sys.argv) != 2:
        sys.exit("Say where to save the icon: uv run python tools/make_icon.py assets/app.ico")
    icon_file = Path(sys.argv[1])
    icon_file.write_bytes(pack_icon(draw_png_files()))
    print(f"Saved {icon_file}")


if __name__ == "__main__":
    main()
