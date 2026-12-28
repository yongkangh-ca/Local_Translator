# Local Translator

A Windows app that translates text on your own computer. It works without internet, and no text ever
leaves the computer. It uses Hy-MT3, an AI model from Tencent made only for translation.

![The app: an English story on the left and its Chinese translation on the right](docs/images/screenshot.png)

## Install

You need Windows 11 (or Windows 10 with the Microsoft Edge WebView2 Runtime), an NVIDIA graphics card (12 GB for the speeds below), 32 GB of memory and
30 GB of free disk space.

1. Install [Git](https://git-scm.com/) and [uv](https://docs.astral.sh/uv/), which gets Python
   and the packages for you. Then get this project:

   ```
   git clone https://github.com/yongkangh-ca/Local_Translator.git
   ```

2. In the project folder, run `uv run python tools/download_models.py`. It gets both models
   (25 GB).
3. Download [llama.cpp for Windows](https://github.com/ggml-org/llama.cpp/releases): the CUDA
   build and the "cudart" DLL files of the same version. Put all files directly into a folder
   `engine` in the project, so that `engine/llama-server.exe` exists. This project was tested
   with build b13171.

## Start

Double-click `Start Local Translator.bat`. The app opens in its own window. The first start needs
internet, to download the Python packages; later starts do not.
It loads the model first, which takes about 5 to 15 seconds. Then type or paste: the
translation starts by itself. Close the window to stop the program and free the memory.

For a Desktop shortcut with the icon, double-click `Create desktop shortcut.bat` after the first
start. Do it again if you move the folder.

## What it can do

- **Automatic direction:** Chinese becomes English, everything else becomes Chinese.
  Or choose one of 21 languages.
- **Quality:** see the table below. Changing it loads the other model.
- **Word list:** decide how names and terms are translated, one on each line:
  `term = translation`. It works in both directions and is kept after closing.
- **Long texts:** cut into pieces that are translated at the same time. The program counts the
  paragraphs, and translates a piece again if the model skipped one.
- Links, code, numbers and Markdown signs normally stay as they are.
- **Swap** translates the result back, which is a quick way to check it.

Measured with this hardware (RTX 5070 with 12 GB, Ryzen 7 8700F, 32 GB memory):

| Quality | Model | One sentence | 2,900 English characters | Graphics memory |
|---|---|---|---|---|
| Accurate (first choice) | 30B-A3B | 0.4 to 1.0 s | 16 s | about 10 GB, plus normal memory |
| Fast | 7B | 0.1 to 0.3 s | 6 s | about 7 GB |

## Limits

- No AI translation is always right. In our test, both models turned the medical sentence "We
  held her beta blocker overnight" (stopped the medicine) into the opposite. Let a person check
  medical, legal and safety texts.
- The program fills most of the graphics memory. Close other programs that need it.
  After 15 minutes without work the model leaves the memory; the next translation loads it again.
- It translates text, not files such as Word or PDF.

## How the code works

[ARCHITECTURE.md](ARCHITECTURE.md) shows the parts of the program and follows one translation
through them. These scripts help with the work:

| Tool | What it does |
|---|---|
| `tools/download_models.py` | Downloads the models and checks them |
| `tools/make_icon.py` | Makes the icon: `uv run python tools/make_icon.py assets/app.ico` |
| `tools/take_screenshot.py` | Makes the picture above: `uv run python tools/take_screenshot.py docs/images/screenshot.png` |
| `tools/app_window_control.py` | Lets the tests and the screenshot tool use the real window |
| `tools/window_picture.py` | Takes a picture of one window, for the screenshot tool |
| `tools/create_shortcut.ps1` | Makes the Desktop shortcut; `Create desktop shortcut.bat` runs it |

## Tests

Double-click `Run tests.bat`, or run `uv run python tests/run_tests.py`. They load both real
models and open the window outside the screen, so close Local Translator and other programs that use the graphics card first. Without the models, the tests that
need them are skipped.

## License

This project: [MIT](LICENSE). The model and llama.cpp are not part of it; you download them
yourself: [Hy-MT3](https://huggingface.co/tencent/Hy-MT3-7B-GGUF) (Apache 2.0) and
[llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT).
