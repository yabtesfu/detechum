"""Refit of the calibration of eval_v2 on calib scores taken after the layout fix (docs/evaluation/plan.md §12).

The fix of eval_plan_v4 turns blank lines between paragraphs into single line breaks before scoring. It moved the
scores of AI texts more than those of human texts (results/eval_v4/v2_calib_fixed/comparison.json), so the
calibration of eval_v2 no longer matches the scores the tool computes. This refits it with the code, seed, texts
and choices of eval_v2 (`run_v2.py`: all texts, and student essays only as the kind "student_essay"); only the
scores differ. Only calib is read: no text of a test split is used.

Usage: .venv/bin/python eval/refit_v4.py
"""

import argparse
import json
from pathlib import Path

from run import evaluate, load_rows, load_thresholds
from run_v2 import ATTACKED, KIND

ROOT = Path(__file__).parent


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, default=ROOT / "manifests_v2" / "calib.jsonl")
    ap.add_argument("--scores", type=Path, default=ROOT.parent / "results/eval_v4/v2_calib_fixed/scores.jsonl")
    ap.add_argument("--out", type=Path, default=ROOT.parent / "results/eval_v4/calibration.json")
    args = ap.parse_args()
    if "calib" not in args.manifest.name:
        raise SystemExit("the calibration is fitted on calib only")

    t = load_thresholds(ROOT / "config" / "thresholds.yaml")
    scores = {}
    for line in args.scores.read_text().splitlines():
        row = json.loads(line)
        scores[row["sha256"]] = {k: row[k] for k in ("scorer", "ai_score", "truncated")}
    calib = load_rows(args.manifest, scores)
    for r in calib:
        if "attacked" in r["flags"]:
            r["label"] = ATTACKED

    # evaluate() needs rows to measure; calib is passed again and its in-sample metrics are not reported.
    _, calibration, _ = evaluate(calib, [dict(r) for r in calib], t)
    kind_rows = [r for r in calib if r["domain"] == KIND]
    _, kind_calibration, _ = evaluate(kind_rows, [dict(r) for r in kind_rows], t)

    calibration |= {"name": "calibration_eval_v4", "description": (
        "The calibration of eval_v2 fitted again on the same calib texts, scored after the layout fix of "
        "eval_plan_v4 (blank lines between paragraphs become single line breaks). See docs/evaluation/plan.md §12.")}
    kind_calibration = {k: v for k, v in kind_calibration.items() if k != "scorer"} | {
        "name": f"calibration_eval_v4/{KIND}", "description": (
            "Fitted only on the student essays of the calib split of eval_plan_v2, scored after the layout fix of "
            "eval_plan_v4. Use it only for texts that are student essays; the tool does not check this.")}
    calibration["kinds"] = {KIND: kind_calibration}
    args.out.write_text(json.dumps(calibration, indent=1) + "\n")
    print(f"wrote {args.out}: tau {calibration['tau']}, {KIND} tau {kind_calibration['tau']}")


if __name__ == "__main__":
    main()
