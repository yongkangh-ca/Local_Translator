"""Stands in for the real engine, so most tests need no graphics card and run fast."""


class FakeEngine:
    """Answers with the source text in capital letters, one word at a time."""

    def __init__(self, change_answer=None):
        self.prompts = []
        self._change_answer = change_answer

    def is_ready(self, model):
        return True

    def make_ready(self, model):
        return 0  # the port, which only the real engine needs

    def stream_answer(self, port, prompt, max_output_tokens, stop_signal):
        self.prompts.append(prompt)
        # The source text comes after the first empty line that follows the instruction
        source_text = prompt.split("explanation:\n\n", 1)[1]
        answer = source_text.upper()
        if self._change_answer:
            answer = self._change_answer(source_text, answer)
        for position, word in enumerate(answer.split(" ")):
            if stop_signal.is_stopped():
                return
            yield word if position == 0 else " " + word
