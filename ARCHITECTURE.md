# Architecture

How Local Translator is built, for people who want to change it. How to use it is in
[README.md](README.md).

## The big picture

```
Browser page          Python server (Flask)           Engine (llama.cpp)
static/, templates/   app.py, translator/             engine/llama-server.exe
      |                       |                               |
      |  text, language       |  one request for each piece   |
      | --------------------> | ----------------------------> |  a model from models/
      |                       |                               |  on the graphics card
      | <-------------------- | <---------------------------- |
      |  events, bit by bit   |  words, bit by bit            |
```

All three run on the same computer and listen only on 127.0.0.1, the address that other
computers cannot reach. The server starts the engine and stops it again.

## One translation, step by step

1. `static/js/main.js` waits for a short pause in the typing. It hangs up the old request, if
   there is one, and `static/js/translate_api.js` sends the text.
2. `app.py` checks the request and gives it to `translator/translation.py`, the center of the
   program.
3. `translation.py` asks `engine.py` to load the model, if it is not loaded yet.
4. `languages.py` chooses the target language, and `text_splitter.py` cuts the text into pieces.
5. Four worker threads each take a piece. `glossary.py` finds the user's terms in it,
   `prompts.py` writes the request, and `engine.py` sends it to llama.cpp.
6. Each new word goes back to the page as an event. The page puts the pieces in order. All events
   are listed at the top of `translation.py`.
7. When a piece is complete, its paragraphs are counted. If one is missing, the piece is
   translated again, one paragraph at a time.

## The files

| Place | What it does |
|---|---|
| `app.py` | Starts the site and connects web addresses to the logic |
| `translator/translation.py` | Runs a whole translation and remembers finished pieces |
| `translator/engine.py` | Starts llama.cpp and talks to it |
| `translator/text_splitter.py` | Cuts long texts into pieces |
| `translator/prompts.py` | The requests to the model |
| `translator/languages.py` | The languages; add a line to offer another one |
| `translator/glossary.py` | The word list |
| `translator/models.py` | The two models: files, download addresses, fingerprints |
| `translator/config.py` | All other settings |
| `translator/stop_signal.py` | Stops old work when the text changes |
| `translator/windows_job.py` | Makes sure the engine stops together with the program |
| `translator/errors.py` | The error type whose text the user sees |
| `templates/`, `static/` | The page, in plain JavaScript without a build step |
| `tests/` | Automatic tests; most use `fake_engine.py` instead of a model |
| `tools/` | Helper scripts (listed in the README) |
| `assets/`, `docs/` | The icon and the README picture |
| `engine/`, `models/` | llama.cpp and the models (not in Git, too big) |

## Why it is built this way

- **A model made for translation**, not a general chat model: it is more exact for its size. The
  requests use the wording of its official description, because it was trained with it.
- **Always the most likely word** (temperature 0): the same text always gives the same result.
- **Pieces of about 600 tokens:** big enough for context, small enough to work on four at once.
- **One model at a time**, because two do not fit in the memory. Each start of the engine uses a
  new port, so old work fails instead of getting an answer from the wrong model.
- **The whole model is read at the start** (`--load-mode none`). The normal way used 7 GB more
  memory in our test, and some translations became slow.
- **The server is never silent for long.** It only notices that the page hung up when it sends
  something, so it sends a "waiting" event when there is no new word.

## Rules that must not be broken

- No text leaves the computer. The page may load only its own files, and the engine runs with
  `--offline`.
- Other programs and websites cannot use the engine (it needs a random key) or the server (it
  accepts only JSON requests to its own name).
- A translation that stopped halfway is never shown or remembered as a complete one.
