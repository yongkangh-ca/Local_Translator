"""The user's word list: how certain names and terms must be translated.

The user writes one term on each line, for example: neural network = NN
"""


def parse_glossary(glossary_text):
    """Return a list of (term, translation). Lines that are not finished are left out."""
    terms = []
    for line in glossary_text.splitlines():
        term, equals_sign, translation = line.partition("=")
        if equals_sign and term.strip() and translation.strip():
            terms.append((term.strip(), translation.strip()))
    return terms


def find_used_terms(terms, text):
    """Return only the terms that are in the text; others could confuse the model.

    A term works in both directions, so one list is enough for both languages.
    """
    lowercase_text = text.lower()
    used_terms = []
    for term, translation in terms:
        if term.lower() in lowercase_text:
            used_terms.append((term, translation))
        elif translation.lower() in lowercase_text:
            used_terms.append((translation, term))
    return used_terms
