"""Stand in scorer for demo mode: the interface can be shown and tested without the model or the GPU.

The scores are chosen by hand. They pass through the real calibration, conformal layer and verdict
code, so every screen state can be reached, but they say nothing about the text. The interface marks
every demo result as such, and the stand in never records a model, so no result claims verified files.
"""

from detechum.explain import split_sentences

# Raw scores that, for a student essay of about 230 words under results/eval_v7/calibration.json,
# lead to each verdict: Likely human written up to about 0.75, Can't tell reliably from 1.0 to 9.25,
# Likely AI from 9.5. Each preset sits well inside its band. Checked by tests/test_ui_service.py.
PRESETS = {"low": -2.0, "middle": 5.0, "high": 11.0}


class StandInScorer:
    """Scores the full text `base`; removing a sentence lowers that by a fixed amount for the sentence."""

    def __init__(self, name: str, base: float = PRESETS["middle"]):
        self.name, self.base = name, base
        self._variants: dict[str, int] = {}

    @staticmethod
    def _effect(sentence: str) -> float:
        # Fixed per sentence, between 0.0 and 2.8, so the sentence list varies from text to text.
        return (sum(map(ord, sentence)) % 29) / 10

    def score(self, texts: list[str]) -> list[float]:
        out = []
        for text in texts:
            if text in self._variants:
                out.append(self.base - self._variants[text])
                continue
            # A text not seen as a variant is a full text: remember the variants explain.py will build.
            spans = split_sentences(text)
            self._variants = {f"{text[:a].rstrip()} {text[b:].lstrip()}".strip(): self._effect(text[a:b])
                              for a, b in spans}
            out.append(self.base)
        return out

    def is_truncated(self, text: str) -> bool:
        return False
