"""The languages on the page, and the automatic choice between Chinese and English."""

import re

AUTOMATIC = "auto"
CHINESE = "Simplified Chinese"
ENGLISH = "English"

# The names go into the request to the model, so they must be full English names.
# The model knows about 100 languages; add a line here to offer another one.
LANGUAGES = [
    CHINESE,
    "Traditional Chinese",
    ENGLISH,
    "Japanese",
    "Korean",
    "French",
    "German",
    "Spanish",
    "Portuguese",
    "Italian",
    "Russian",
    "Arabic",
    "Dutch",
    "Polish",
    "Turkish",
    "Ukrainian",
    "Vietnamese",
    "Thai",
    "Indonesian",
    "Malay",
    "Hindi",
]

_CHINESE_CHARACTER = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff]")
# Hiragana and katakana: only Japanese uses them
_JAPANESE_CHARACTER = re.compile(r"[\u3040-\u30ff]")
_LATIN_WORD = re.compile(r"[A-Za-z\u00c0-\u024f]+")
# A Chinese word has about two characters, so this compares words with words
_CHARACTERS_PER_CHINESE_WORD = 2


def choose_target(requested_language, text):
    """Return the language to translate into."""
    if requested_language != AUTOMATIC:
        return requested_language
    return ENGLISH if _is_mostly_chinese(text) else CHINESE


def _is_mostly_chinese(text):
    if _JAPANESE_CHARACTER.search(text):
        return False
    chinese_word_count = len(_CHINESE_CHARACTER.findall(text)) / _CHARACTERS_PER_CHINESE_WORD
    return chinese_word_count > len(_LATIN_WORD.findall(text))
