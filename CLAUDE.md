# Notes for working on this project

- Read `ARCHITECTURE.md` first, and update it when files are added, moved or removed.
- Local Flask site + llama.cpp. `app.py` has the web addresses, `translator/` the logic,
  `templates/` and `static/` the page (plain JavaScript modules, no build step).
- The events between server and page are listed at the top of `translator/translation.py`.
  A new event also needs a branch in `static/js/main.js`.
- **Prompts** (`translator/prompts.py`) are the official wording of the Hy-MT3 model card.
  Do not reword them without comparing translations before and after.
- The models are never told the source language; they find it themselves.
- **One engine, one model at a time.** A change of the model starts the engine on a new port, so
  old work fails instead of getting answers from the wrong model.
- The engine must never be reachable or usable by others: 127.0.0.1, a random key, `--offline`.
- `engine/` is a copy of the llama.cpp from Llama Studio, so an update there breaks nothing here.
- Python and packages are managed with **uv**: `uv run ...`, `uv add ...`, never `pip`.
- Every change must pass all tests: `uv run python tests/run_tests.py`.
  New tests go in `tests/test_*.py`. Test files run at the same time, so they must not
  depend on each other. Only `test_real_engine.py` may load a model; the others use
  `fake_engine.py`. Browser tests use the installed Microsoft Edge.
- The hook in `.githooks/` runs the tests before a commit
  (`git config core.hooksPath .githooks`).
- Scratch work goes in `draft/` (git-ignored); reusable scripts go in `tools/`.
