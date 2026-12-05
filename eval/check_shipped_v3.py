"""Verdicts of the shipped detector on the calib split of eval_plan_v3 (docs/evaluation/plan.md §11).

The shipped detector is GPTTrace with the student essay calibration of eval_v2 (results/eval_v2/calibration.json),
as `detechum score --kind student_essay` uses it. No head was adopted (§11, item 2), so this is what a user gets.
Each text goes through `cli.analyse` with its saved raw score, so the verdict is the one the command would give.

Test is read only after the tag eval_plan_v3 (§11, item 6). Plan §12, item 5 reads it again with the scores of
the layout fix (results/eval_v4/v3_fixed/scores.jsonl) and the calibration of eval_v4. The output is counts
per writer group, region and AI batch, with no text.

Usage: .venv/bin/python eval/check_shipped_v3.py
"""

import argparse
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from corpora import load_all_v3
from build_manifests import sha256
from detechum.cli import analyse, select_kind
from detechum.normalize import normalize
from detechum.stats import clopper_pearson

LIKELY_AI = "Likely AI written or AI edited"


class SavedScores:
    """Stands in for the scorer: gives back the score saved by score_corpora.py for each normalized text."""

    def __init__(self, name: str, by_text: dict):
        self.name, self.by_text = name, by_text

    def score(self, texts):
        return [self.by_text[t]["ai_score"] for t in texts]

    def is_truncated(self, text):
        return self.by_text[text]["truncated"]


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--manifest", type=Path, default=Path("eval/manifests_v3/calib.jsonl"))
    ap.add_argument("--scores", type=Path, default=Path("results/eval_v3/scores.jsonl"))
    ap.add_argument("--calibration", type=Path, default=Path("results/eval_v2/calibration.json"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v3/shipped_on_calib.json"))
    args = ap.parse_args()
    if "calib" not in args.manifest.name and not subprocess.run(["git", "tag", "-l", "eval_plan_v3"],
                                                                 capture_output=True, text=True).stdout.strip():
        raise SystemExit("test is read only after the tag eval_plan_v3")

    rows = {json.loads(line)["sha256"]: json.loads(line) for line in args.manifest.read_text().splitlines()}
    saved = {json.loads(line)["sha256"]: json.loads(line) for line in args.scores.read_text().splitlines()}
    calibration = select_kind(json.loads(args.calibration.read_text()), "student_essay")
    texts = {}
    for r in load_all_v3(args.data):
        digest = sha256(r["text"])
        if digest in rows:
            texts[digest] = r["text"]
    by_text = {normalize(texts[d])[0]: saved[d] for d in rows}
    scorer = SavedScores(next(iter(saved.values()))["scorer"], by_text)

    counts = defaultdict(Counter)
    for digest, r in rows.items():
        if r["length_words"] < 150:
            continue
        verdict = analyse(texts[digest], scorer, calibration, explain=False)["verdict"]
        if r["label"] == "human":
            keys = [f"human/{r['writer_type']}", f"human/{r['writer_type']}/{r['region']}",
                    f"human/{r['writer_type']}/{r['level']}"]
        else:
            keys = [f"ai/{r['source']}", f"ai/{r['source']}/{r['variant'].split('/')[1]}"]
        for key in ["human" if r["label"] == "human" else "ai"] + keys:
            counts[key][verdict] += 1

    report = {"calibration": calibration["name"], "manifest": str(args.manifest), "groups": {}}
    for key in sorted(counts):
        c = counts[key]
        n, k = sum(c.values()), c[LIKELY_AI]
        low, high = clopper_pearson(k, n)
        report["groups"][key] = {"n": n, "likely_ai": k, "rate": k / n, "ci95": [low, high], "verdicts": dict(c)}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    for key, g in report["groups"].items():
        print(f"{key:40s} n={g['n']:5d}  Likely AI {g['likely_ai']:4d} ({g['rate']:.1%}, upper {g['ci95'][1]:.1%})")


if __name__ == "__main__":
    main()
