"""All settings of Local Translator in one place."""

from pathlib import Path

PROJECT_FOLDER = Path(__file__).resolve().parent.parent

# ---- The window and the small web server behind it ----
SERVER_HOST = "127.0.0.1"  # only this computer can reach it
# Always the same number: the window keeps the word list and the choices for one address
SERVER_PORT = 5105
MAX_REQUEST_BYTES = 2 * 1024 * 1024
WINDOW_DATA_FOLDER = PROJECT_FOLDER / "window-data"
APP_LOG_FILE = PROJECT_FOLDER / "app.log"

# ---- The engine: llama.cpp, the program that runs a model (see models.py) ----
ENGINE_FILE = PROJECT_FOLDER / "engine" / "llama-server.exe"
ENGINE_LOG_FILE = PROJECT_FOLDER / "engine.log"
ENGINE_START_TIMEOUT_SECONDS = 180
# Graphics memory that the model leaves free for Windows and other programs. With the normal
# 1024, starting the big model crashed in 2 of 5 tries; with 2048 it never did, at the same speed.
FREE_GRAPHICS_MEMORY_MB = 2048
# After this rest the engine frees the graphics memory. The next translation loads the
# model again, which takes a few seconds.
IDLE_SECONDS_BEFORE_SLEEP = 15 * 60

# ---- How text is cut and translated ----
# A token is a small piece of text (about one Chinese character or most of an English word).
# Pieces of a long text are translated at the same time.
PIECES_AT_THE_SAME_TIME = 4
# Longer pieces give the model more context, shorter ones finish sooner
MAX_PIECE_TOKENS = 600
CONTEXT_TOKENS_PER_PIECE = 4096
# A translation is never much longer than its source. This stops a model that repeats itself.
MAX_OUTPUT_PER_INPUT_TOKEN = 3
EXTRA_OUTPUT_TOKENS = 200
# Finished pieces are remembered, so changing one sentence does not translate everything again
REMEMBERED_TRANSLATIONS = 500
