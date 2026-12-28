# Roadmap

What changed, when, and why. Newest first.

---

### 2026-12-28 10:57 · Add an offline translator with two quality levels

- **What:** The first version. `translator/` cuts a text into pieces and translates them with
  llama.cpp and the Hy-MT3 models, `static/` and `templates/` are the page, `tools/` gets the
  models and makes the icon, the picture and the Desktop shortcut. ARCHITECTURE.md explains it.
- **Why:** The user wanted translation that is offline, fast and exact. One model could not be
  both, so there are two: in 15 difficult sentences the 30B model was more exact, and the 7B
  model is about three times as fast. The 7B model with 8 bits was tried and left out: not
  better, but less than half as fast. Left out on purpose: opening Word and PDF files.
