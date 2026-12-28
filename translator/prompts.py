"""The request text for the model.

The wording comes from the model card of Hy-MT3 (its official description). The model was
trained with these sentences, so other words can make the translation worse.
"""


def make_prompt(text, target_language, used_terms):
    if not used_terms:
        return (
            f"Translate the following text into {target_language}. Note that you should only "
            f"output the translated result without any additional explanation:\n\n{text}"
        )
    term_lines = "\n".join(f"{term} translates to {result}" for term, result in used_terms)
    return (
        f"Reference the following translations:\n{term_lines}\n\n"
        f"Translate the following text into {target_language}. Note that you must ONLY "
        f"output the translated result without any additional explanation:\n\n{text}"
    )
