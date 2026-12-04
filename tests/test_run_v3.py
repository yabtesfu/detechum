import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "eval"))

import run_v3  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402

THRESHOLDS = {"m3_nonnative_fpr_upper_bound_max": 0.02, "m3_nonnative_to_native_fpr_ratio_max": 1.5}


def humans(group: str, flagged: int, n: int) -> list[dict]:
    return [{"author_group": group, "verdict": LIKELY_AI if i < flagged else "Likely human written"}
            for i in range(n)]


class TemplatePhrasesTest(unittest.TestCase):
    def test_counts_each_phrase_once_case_blind(self):
        text = "Nowadays opinions are often divided. As far as I am concerned, First of all, first of all."
        # "opinions are divided" is not a substring of "opinions are often divided".
        self.assertEqual(run_v3.template_phrases(text), 4)

    def test_plain_text_has_none(self):
        self.assertEqual(run_v3.template_phrases("I worked in a cafe last summer and liked it."), 0)


class M3Test(unittest.TestCase):
    def test_passes_when_both_bounds_hold(self):
        result = run_v3.m3(humans("nonnative", 0, 2000) + humans("native", 0, 200), THRESHOLDS)
        self.assertEqual(result["gate"], "passed")

    def test_fails_on_the_absolute_bound(self):
        result = run_v3.m3(humans("nonnative", 30, 1000) + humans("native", 10, 100), THRESHOLDS)
        self.assertFalse(result["bound_ok"])
        self.assertEqual(result["gate"], "failed")

    def test_fails_on_the_ratio(self):
        result = run_v3.m3(humans("nonnative", 10, 2000) + humans("native", 0, 5000), THRESHOLDS)
        self.assertTrue(result["bound_ok"])
        self.assertFalse(result["ratio_ok"])
        self.assertEqual(result["gate"], "failed")

    def test_not_evaluable_without_native_texts(self):
        self.assertEqual(run_v3.m3(humans("nonnative", 0, 100), THRESHOLDS)["gate"], "not evaluable")


class FisherTest(unittest.TestCase):
    def test_confirms_a_clearly_higher_rate(self):
        result = run_v3.fisher(humans("nonnative", 10, 200), humans("nonnative", 1, 1000))
        self.assertTrue(result["confirmed"])

    def test_does_not_confirm_equal_rates(self):
        result = run_v3.fisher(humans("nonnative", 2, 200), humans("nonnative", 10, 1000))
        self.assertFalse(result["confirmed"])


if __name__ == "__main__":
    unittest.main()
