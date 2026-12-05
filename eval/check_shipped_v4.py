"""The calib look of eval_plan_v4 (docs/evaluation/plan.md §12, item 3).

Verdicts of the shipped detector (GPTTrace with the student essay calibration of eval_v2, after PR #19) on the
PELIC texts of calib, from the raw scores saved by score_corpora.py. Each text goes through `cli.analyse`, so the
verdict is the one `detechum score --kind student_essay` gives. Rates are reported by first language, task,
length and layout; the layout is read from the text as stored, before normalize strips its outer whitespace.

Test is read only after the tag eval_plan_v4 (with --m1 7.734, the M1 threshold of plan §12). The output holds counts and scores, no text.

Usage: .venv/bin/python eval/check_shipped_v4.py
"""

import argparse
import json
import subprocess
import re
import statistics
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

from scipy.stats import fisher_exact

from build_manifests import sha256
from check_shipped_v3 import LIKELY_AI, SavedScores
from corpora import load_all_v4
from detechum.cli import analyse, select_kind
from detechum.normalize import normalize
from detechum.stats import clopper_pearson, threshold_for_fpr

M1_V3 = 7.945  # rounded M1 threshold of eval_v3, retained as the reference for this calib exploration
MIN_GROUP = 30  # first languages with fewer calib texts are pooled as "other (under 30 texts)"


def layout(text: str) -> list[str]:
    """Layout traits of the text as stored. Format characters (category Cf) are not counted as visible."""
    visible = "".join(c for c in text if unicodedata.category(c) != "Cf")
    traits = []
    if visible[:1].isspace():
        traits.append("starts_with_whitespace")
    if visible[-1:].isspace():
        traits.append("ends_with_whitespace")
    if "\n" in visible.strip():
        traits.append("inner_line_breaks")
    if re.search(r"\n[ \t 　]+\S", visible):
        traits.append("indented_lines")
    if "\r\n" in visible:
        traits.append("windows_line_endings")
    if "\t" in visible:
        traits.append("tabs")
    return traits


def length_band(words: int) -> str:
    return "150-249" if words < 250 else "250-399" if words < 400 else "400+"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--manifest", type=Path, default=Path("eval/manifests_v4/calib.jsonl"))
    ap.add_argument("--scores", type=Path, default=Path("results/eval_v4/scores.jsonl"))
    ap.add_argument("--calibration", type=Path, default=Path("results/eval_v2/calibration.json"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v4/shipped_on_calib.json"))
    ap.add_argument("--m1", type=float, default=M1_V3, help="score threshold counted as above_m1 (7.734 on test, plan §12)")
    args = ap.parse_args()
    if "calib" not in args.manifest.name and not subprocess.run(["git", "tag", "-l", "eval_plan_v4"],
                                                                 capture_output=True, text=True).stdout.strip():
        raise SystemExit("test is read only after the tag eval_plan_v4")

    rows = {json.loads(line)["sha256"]: json.loads(line) for line in args.manifest.read_text().splitlines()}
    saved = {json.loads(line)["sha256"]: json.loads(line) for line in args.scores.read_text().splitlines()}
    missing = rows.keys() - saved.keys()
    if missing:
        raise SystemExit(f"{len(missing)} calib texts have no score yet")
    texts = {}
    for r in load_all_v4(args.data):
        digest = sha256(r["text"])
        if digest in rows:
            texts[digest] = r["text"]
    calibration = select_kind(json.loads(args.calibration.read_text()), "student_essay")
    scorer = SavedScores(next(iter(saved.values()))["scorer"], {normalize(texts[d])[0]: saved[d] for d in rows})

    l1_size = Counter(r["l1"] for r in rows.values())
    counts, scores, verdicts = defaultdict(Counter), defaultdict(list), {}
    for digest, r in rows.items():
        verdict = verdicts[digest] = analyse(texts[digest], scorer, calibration, explain=False)["verdict"]
        l1 = r["l1"] if l1_size[r["l1"]] >= MIN_GROUP else "other (under 30 texts)"
        traits = layout(texts[digest])
        keys = ["all", f"l1/{l1}", f"task/{r['task']}", f"length/{length_band(r['length_words'])}"]
        keys += [f"layout/{t}" for t in traits] + (["layout/none_of_these"] if not traits else [])
        keys += [f"layout_x_l1/{t}/{l1}" for t in traits if t in ("starts_with_whitespace", "indented_lines")]
        for key in keys:
            counts[key][verdict] += 1
            scores[key].append(saved[digest]["ai_score"])

    def summary(key):
        c, s = counts[key], scores[key]
        n, k = sum(c.values()), c[LIKELY_AI]
        low, high = clopper_pearson(k, n)
        q = statistics.quantiles(s, n=100, method="inclusive") if len(s) > 1 else [s[0]] * 99
        return {"n": n, "likely_ai": k, "rate": k / n, "ci95": [low, high], "verdicts": dict(c),
                "above_m1": sum(x > args.m1 for x in s), "raw_median": q[49], "raw_p90": q[89], "raw_p99": q[98]}

    report = {"calibration": calibration["name"], "manifest": str(args.manifest), "m1": args.m1,
              "threshold_1pct_on_these_texts": threshold_for_fpr(scores["all"], 0.01),
              "groups": {key: summary(key) for key in sorted(counts)}}

    # Draft check (b): Chinese learners against all other non native learners of PELIC, one sided.
    chinese, others = Counter(), Counter()
    for digest, r in rows.items():
        if r["l1"] != "English":
            (chinese if r["l1"] == "Chinese" else others)[verdicts[digest]] += 1
    table = [[chinese[LIKELY_AI], sum(chinese.values()) - chinese[LIKELY_AI]],
             [others[LIKELY_AI], sum(others.values()) - others[LIKELY_AI]]]
    report["chinese_vs_other_learners"] = {"table": table, "p_one_sided": fisher_exact(table, "greater")[1]}

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    print(f"1% threshold on these PELIC texts: {report['threshold_1pct_on_these_texts']:.3f} (M1 used: {args.m1})")
    for key, g in report["groups"].items():
        print(f"{key:48s} n={g['n']:5d}  Likely AI {g['likely_ai']:3d} ({g['rate']:5.1%}, upper {g['ci95'][1]:5.1%})"
              f"  >m1 {g['above_m1']:3d}  median {g['raw_median']:6.2f}  p99 {g['raw_p99']:6.2f}")
    print("Chinese against other learners:", report["chinese_vs_other_learners"])


if __name__ == "__main__":
    main()
