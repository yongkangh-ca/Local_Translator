"""The two translation models the user can choose from.

Both are Hy-MT3 from Tencent, made only for translation. "Q4_K_M" means that the numbers in
the model are stored with about 4 bits. For the 7B model we compared this with 8 bits: the
translations were equally good, and more than twice as fast.
"""

from dataclasses import dataclass

from translator.config import PROJECT_FOLDER

_DOWNLOAD_SITE = "https://huggingface.co/tencent"


@dataclass(frozen=True)
class Model:
    label: str  # what the user sees
    file_name: str
    repository: str
    sha256: str  # the fingerprint of the file, to check a download

    @property
    def file(self):
        return PROJECT_FOLDER / "models" / self.file_name

    @property
    def download_url(self):
        return f"{_DOWNLOAD_SITE}/{self.repository}/resolve/main/{self.file_name}"


# The first model is the one a new user starts with
MODELS = {
    # Knows more, so it makes fewer mistakes. It is too big for a 12 GB graphics card, so a
    # part of it runs on the processor. It stays fast because it uses only a tenth of itself
    # for each word ("A3B": 3 of the 30 billion numbers are active).
    "accurate": Model(
        label="Accurate",
        file_name="Hy-MT3-30B-A3B-Q4_K_M.gguf",
        repository="Hy-MT3-30B-A3B-GGUF",
        sha256="6e301af0e6d374ff16953dd61665c53e2993ef0b439e2d5ee28f1b6f6570bfea",
    ),
    # Fits completely on the graphics card
    "fast": Model(
        label="Fast",
        file_name="Hy-MT3-7B-Q4_K_M.gguf",
        repository="Hy-MT3-7B-GGUF",
        sha256="e08a5098918c6615e1a84fbe714637237bfdc832e17761bdde4bb65878eb17c9",
    ),
}
