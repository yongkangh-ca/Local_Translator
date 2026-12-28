"""The error type for problems we can explain to the user."""


class TranslatorError(Exception):
    """Its text is shown on the page, so it says what happened and what to do next."""
