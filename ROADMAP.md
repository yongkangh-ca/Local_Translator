# Roadmap

What changed, when, and why. Newest first.

---

### 2026-12-28 11:21 · Make the app black and stop crashes while loading

- **What:** Black page, title bar and icon (`static/css/app.css`, `static/icon.svg`,
  `translator/app_window.py`). The engine leaves 2 GB of graphics memory free and tries a
  second time after a crash (`translator/engine.py`).
- **Why:** The user does not like green and likes black. So the app is always black, also when
  Windows is light. While making the new picture, the big model crashed in 2 of 5 starts,
  because it left only 400 MB free. With 2 GB it worked in 6 of 6, at the same speed.

### 2026-12-28 11:04 · Open in an app window instead of the browser

- **What:** `translator/app_window.py` shows the page in a pywebview window, and
  `translator/web_server.py` has the web addresses that were in `app.py`.
  `translator/single_window.py` lets a second start show the open window. The Desktop shortcut
  starts the app without a black console window.
- **Why:** The user wanted a local app, not a website. The page still talks to Python over HTTP,
  because that can send a translation bit by bit and stop it in the middle. The word list and
  choices made in the browser before are not taken over.

### 2026-12-28 10:57 Â· Add an offline translator with two quality levels

- **What:** The first version. `translator/` cuts a text into pieces and translates them with
  llama.cpp and the Hy-MT3 models, `static/` and `templates/` are the page, `tools/` gets the
  models and makes the icon, the picture and the Desktop shortcut. ARCHITECTURE.md explains it.
- **Why:** The user wanted translation that is offline, fast and exact. One model could not be
  both, so there are two: in 15 difficult sentences the 30B model was more exact, and the 7B
  model is about three times as fast. The 7B model with 8 bits was tried and left out: not
  better, but less than half as fast. Left out on purpose: opening Word and PDF files.
