"""Does AI detection hold after the layout fix of eval_plan_v4? (docs/evaluation/plan.md §12)

Compares the calib split of eval_plan_v2 scored before the fix (results/eval_v2/scores.jsonl) and after it
(results/eval_v4/v2_calib_fixed/scores.jsonl, from seed_v2_calib_fixed.py and score_corpora.py). For all texts
and for student essays it reports, before and after:
  * texts above the rounded M1 threshold of eval_v3 (7.945), human and AI;
  * the threshold that flags 1% of the human texts, refitted on the same texts, and the AI rate there;
  * AUROC;
  * verdicts of the shipped calibration of eval_v2 (the main one for all texts, the student essay one for
    student essays).
Texts are used as in eval_v2: label human or ai, not from a source in the scorer's training, not attacked.

No model is loaded: the fix changes only whitespace, so the word count that sets the verdict's length band is
the manifest's length_words before and after, and each verdict comes from `cli.analyse` given the saved score.

Usage: .venv/bin/python eval/compare_v2_calib_fixed.py

After the tag eval_plan_v4 the same comparison is made on the test split of eval_plan_v2 (plan §12, item 4d),
each side with its own calibration and M1 threshold (eval_v2: 7.864; eval_v4: 7.734):

    .venv/bin/python eval/compare_v2_calib_fixed.py --manifest eval/manifests_v2/test.jsonl \
        --after results/eval_v4/v2_test_fixed/scores.jsonl --before-calibration results/eval_v2/calibration.json \
        --calibration results/eval_v4/calibration.json --m1-before 7.864 --m1-after 7.734 \
        --out results/eval_v4/v2_test_fixed/comparison.json
"""

import argparse
import json
import statistics
from collections import Counter
from pathlib import Path

from check_shipped_v3 import LIKELY_AI
from detechum.cli import analyse, select_kind
from detechum.stats import threshold_for_fpr
from detechum.verdict import Verdict
from run import SEEN, auroc, rate

M1_V3 = 7.945
KIND = "student_essay"


class FixedScore:
    """Stands in for the scorer: every text gets one saved score."""

    def __init__(self, name: str, row: dict):
        self.name, self.row = name, row

    def score(self, texts):
        return [self.row["ai_score"]] * len(texts)

    def is_truncated(self, text):
        return self.row["truncated"]


def verdict(row: dict, words: int, calibration: dict) -> str:
    if words < 1:  # one human text of the test split of eval_plan_v2 has no words; the tool refuses it
        return Verdict.NO_VERDICT.value
    return analyse(" ".join(["w"] * words), FixedScore(row["scorer"], row), calibration, explain=False)["verdict"]


def measure(rows: list[dict], scores: dict, calibration: dict, m1: float) -> dict:
    human = [scores[r["sha256"]]["ai_score"] for r in rows if r["label"] == "human"]
    ai = [scores[r["sha256"]]["ai_score"] for r in rows if r["label"] == "ai"]
    t1 = threshold_for_fpr(human, 0.01)
    verdicts = {label: Counter(verdict(scores[r["sha256"]], r["length_words"], calibration)
                               for r in rows if r["label"] == label) for label in ("human", "ai")}
    return {"m1": m1, "above_m1": {"human": rate(sum(s > m1 for s in human), len(human)),
                                   "ai": rate(sum(s > m1 for s in ai), len(ai))},
            "threshold_1pct_refit": t1, "ai_above_refit": rate(sum(s > t1 for s in ai), len(ai)),
            "auroc": auroc(human, ai),
            "median": {"human": statistics.median(human), "ai": statistics.median(ai)},
            "verdicts": {label: dict(c) for label, c in verdicts.items()},
            "likely_ai": {label: rate(c[LIKELY_AI], sum(c.values())) for label, c in verdicts.items()}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, default=Path("eval/manifests_v2/calib.jsonl"))
    ap.add_argument("--before", type=Path, default=Path("results/eval_v2/scores.jsonl"))
    ap.add_argument("--after", type=Path, default=Path("results/eval_v4/v2_calib_fixed/scores.jsonl"))
    ap.add_argument("--calibration", type=Path, default=Path("results/eval_v2/calibration.json"))
    ap.add_argument("--before-calibration", type=Path, help="calibration for the scores before the fix "
                    "(default: --calibration)")
    ap.add_argument("--m1-before", type=float, default=M1_V3)
    ap.add_argument("--m1-after", type=float, default=M1_V3)
    ap.add_argument("--out", type=Path, default=Path("results/eval_v4/v2_calib_fixed/comparison.json"))
    args = ap.parse_args()

    rows = [json.loads(line) for line in args.manifest.read_text().splitlines()]
    scores = {name: {json.loads(line)["sha256"]: json.loads(line) for line in path.read_text().splitlines()}
              for name, path in (("before", args.before), ("after", args.after))}
    missing = {r["sha256"] for r in rows} - scores["after"].keys()
    if missing:
        raise SystemExit(f"{len(missing)} texts of {args.manifest} have no score after the fix yet")
    usable = [r for r in rows if r["label"] in ("human", "ai") and SEEN not in r["flags"]
              and "attacked" not in r["flags"]]
    m1 = {"before": args.m1_before, "after": args.m1_after}
    calibrations = {}
    for name, path in (("before", args.before_calibration or args.calibration), ("after", args.calibration)):
        full = json.loads(path.read_text())
        calibrations[name] = {"all": full, KIND: select_kind(full, KIND)}
    groups = {"all": usable, KIND: [r for r in usable if r["domain"] == KIND]}

    report = {"m1": m1, "groups": {}}
    for group, items in groups.items():
        moved = {}
        for label in ("human", "ai"):
            pairs = [(scores["before"][r["sha256"]]["ai_score"], scores["after"][r["sha256"]]["ai_score"])
                     for r in items if r["label"] == label]
            moved[label] = {"changed": sum(b != a for b, a in pairs),
                            "median_shift_of_changed": statistics.median([a - b for b, a in pairs if b != a] or [0]),
                            "fell_below_m1": sum(b > m1["before"] and a <= m1["after"] for b, a in pairs),
                            "rose_above_m1": sum(a > m1["after"] and b <= m1["before"] for b, a in pairs)}
        report["groups"][group] = {"calibration": {n: c[group]["name"] for n, c in calibrations.items()},
                                   "moved": moved,
                                   **{name: measure(items, scores[name], calibrations[name][group], m1[name])
                                      for name in ("before", "after")}}

    args.out.write_text(json.dumps(report, indent=1) + "\n")
    for group, g in report["groups"].items():
        print(f"== {group} ({g['calibration']})")
        for label in ("human", "ai"):
            print(f"  {label:5s} moved: {g['moved'][label]}")
        for name in ("before", "after"):
            m = g[name]
            print(f"  {name:6s} >{m['m1']} human {m['above_m1']['human']['k']}/{m['above_m1']['human']['n']}"
                  f"  ai {m['above_m1']['ai']['rate']:.1%}  | refit 1% thr {m['threshold_1pct_refit']:.3f}"
                  f"  ai {m['ai_above_refit']['rate']:.1%}  | AUROC {m['auroc']:.4f}"
                  f"  | Likely AI human {m['likely_ai']['human']['k']}  ai {m['likely_ai']['ai']['rate']:.1%}")


if __name__ == "__main__":
    main()
