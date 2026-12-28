"""Downloads the translation models into models/. Needed only once, on a new computer.

Run it from the project folder: uv run python tools/download_models.py
A download that stopped halfway continues where it was. The check at the end compares the
file with the fingerprint (SHA-256) published on Hugging Face.

The other big part, llama.cpp, is not downloaded here because the right one depends on the
graphics card. See README.md, "On a new computer".
"""

import hashlib
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from translator.models import MODELS  # noqa: E402 (needs the line above)


def download(model):
    model.file.parent.mkdir(exist_ok=True)
    # The unfinished file has another name, so the translator never uses half a model
    unfinished_file = model.file.with_suffix(".part")
    # curl is part of Windows. "--continue-at -" means: go on where the file ends.
    subprocess.run(
        ["curl.exe", "--fail", "--location", "--retry", "5", "--continue-at", "-"]
        + ["--output", str(unfinished_file), model.download_url],
        check=True,
    )
    print("Checking the file...")
    if calculate_sha256(unfinished_file) != model.sha256:
        unfinished_file.unlink()
        sys.exit("The downloaded file is damaged and was removed. Run this tool again.")
    unfinished_file.rename(model.file)


def calculate_sha256(file_path):
    with open(file_path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def main():
    for model in MODELS.values():
        if model.file.exists():
            print(f"{model.file_name} is already there.")
            continue
        try:
            download(model)
        except subprocess.CalledProcessError:
            sys.exit("The download stopped. Check the internet, then run this tool again.")
        print(f"{model.file_name} is ready.")


if __name__ == "__main__":
    main()
