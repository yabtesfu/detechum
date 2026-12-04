"""Evaluation run of eval_plan_v3 (docs/evaluation/plan.md §11).

No head was adopted (§11, item 2), so eval_plan_v3 measures the shipped detector: GPTTrace with the student
essay calibration of eval_v2, as `detechum score --kind student_essay` uses it. Nothing is fitted on the
texts of eval_plan_v3 except the M1 threshold. Every verdict comes from `cli.analyse` with the saved raw score,
so it is the one the command would give.

Measured on the texts of 150 words or more:

* AI essays: the share labelled "Likely AI written or AI edited", per source, voice and ICNALE statement,
  with every verdict counted.
* Human essays: the same share per writer type (EFL, ESL, native), region and CEFR level, with 95% intervals.
* M1: the true and false positive rates at the raw score threshold that flags 1% of the human essays of the
  fitting texts (calib, or the fitting half of calib in a rehearsal).
* M3 under the rule adopted for eval_plan_v3: the 95% upper bound of the nonnative rate is at most 2% and at
  most 1.5 times the upper bound of the native rate.
* The two checks fixed on 4 Dec 2026 (§11, item 5): Chinese learners against the learners of the other five
  EFL regions, and learner essays with at least 2 template phrases against the others, each by a one sided
  Fisher exact test at 0.05.

The changes of §11 item 4 that concern fitting (equal weight per generator family in the conformal layer) do
not apply, since nothing is refitted. No text of eval_plan_v3 comes from a writer of unknown background.

Usage:
    python eval/run_v3.py --rehearsal   # calib only: half of its groups stand in for test
    python eval/run_v3.py               # the run on test: needs the tag eval_plan_v3, refuses a second run
"""

import argparse
import datetime
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from scipy.stats import fisher_exact

from build_manifests import sha256
from check_shipped_v3 import LIKELY_AI, SavedScores
from corpora import load_all_v3
from detechum.cli import analyse, select_kind
from detechum.normalize import normalize
from detechum.stats import threshold_for_fpr
from run import SEED, git_commit, load_rows, load_thresholds, rate, rehearsal_split
from run_v2 import tag_exists

PLAN_TAG = "eval_plan_v3"
KIND = "student_essay"
OTHER_EFL = {"IDN", "JPN", "KOR", "THA", "TWN"}
# Fixed in plan §11, item 5, on 4 Dec 2026, before the tag. Matched case blind as substrings.
TEMPLATE_PHRASES = (
    "opinions are divided", "opinions are often divided", "as far as i am concerned", "people hold different views",
    "as is known to all", "as it is known to all", "i can raise examples", "speaking of", "there is no denying",
    "on the one hand", "on the other hand", "to begin with", "first of all", "in a word", "all in all",
    "in conclusion", "to sum up", "some people believe", "while others", "nowadays", "last but not least",
    "i firmly believe", "play an important role", "what's more", "besides")


def template_phrases(text: str) -> int:
    lower = text.lower()
    return sum(p in lower for p in TEMPLATE_PHRASES)


def labelled_ai(rows: list[dict]) -> dict:
    return rate(sum(r["verdict"] == LIKELY_AI for r in rows), len(rows))


def by(rows: list[dict], key) -> dict:
    groups = defaultdict(list)
    for r in rows:
        groups[key(r)].append(r)
    return {name: labelled_ai(items) | {"verdicts": dict(Counter(r["verdict"] for r in items))}
            for name, items in sorted(groups.items())}


def m1(fit_rows: list[dict], eval_rows: list[dict], t: dict) -> dict:
    threshold = threshold_for_fpr([r["ai_score"] for r in fit_rows if r["label"] == "human"], t["m1_target_fpr"])

    def above(rows):
        return rate(sum(r["ai_score"] > threshold for r in rows), len(rows))

    return {"score_threshold": threshold, "tpr": above([r for r in eval_rows if r["label"] == "ai"]),
            "fpr": above([r for r in eval_rows if r["label"] == "human"])}


def m3(humans: list[dict], t: dict) -> dict:
    nonnative = labelled_ai([r for r in humans if r["author_group"] == "nonnative"])
    native = labelled_ai([r for r in humans if r["author_group"] == "native"])
    if not (nonnative["n"] and native["n"]):
        return {"nonnative": nonnative, "native": native, "gate": "not evaluable"}
    upper_nonnative, upper_native = nonnative["ci95"][1], native["ci95"][1]
    bound_ok = upper_nonnative <= t["m3_nonnative_fpr_upper_bound_max"]
    ratio_ok = upper_nonnative <= t["m3_nonnative_to_native_fpr_ratio_max"] * upper_native
    return {"nonnative": nonnative, "native": native, "bound_ok": bound_ok, "ratio_ok": ratio_ok,
            "gate": "passed" if bound_ok and ratio_ok else "failed"}


def fisher(group: list[dict], others: list[dict]) -> dict:
    a, b = labelled_ai(group), labelled_ai(others)
    table = [[a["k"], a["n"] - a["k"]], [b["k"], b["n"] - b["k"]]]
    p = fisher_exact(table, alternative="greater").pvalue if a["n"] and b["n"] else None
    return {"group": a, "others": b, "p_one_sided": p, "confirmed": None if p is None else bool(p < 0.05)}


def main():
    root = Path(__file__).resolve().parent
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=root.parent / "data" / "external")
    ap.add_argument("--manifests", type=Path, default=root / "manifests_v3")
    ap.add_argument("--scores", type=Path, default=root.parent / "results" / "eval_v3" / "scores.jsonl")
    ap.add_argument("--calibration", type=Path, default=root.parent / "results" / "eval_v2" / "calibration.json")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--rehearsal", action="store_true", help="use calib only; half of its groups stand in for test")
    args = ap.parse_args()
    out = args.out or root.parent / "results" / ("eval_v3_rehearsal" if args.rehearsal else "eval_v3")
    if not args.rehearsal:
        if (out / "metrics.json").exists():
            raise SystemExit(f"{out}/metrics.json exists: the run on test was already made. A second run needs a "
                             "new results folder and a written reason in the plan.")
        if not tag_exists(PLAN_TAG):
            raise SystemExit(f"the tag {PLAN_TAG} does not exist: freeze the plan before the run on test")

    t = load_thresholds(root / "config" / "thresholds.yaml")
    scores = {}
    for line in args.scores.read_text().splitlines():
        row = json.loads(line)
        scores[row["sha256"]] = {k: row[k] for k in ("scorer", "ai_score", "truncated")}
    calib = load_rows(args.manifests / "calib.jsonl", scores)
    fit_rows, eval_rows = (rehearsal_split(calib) if args.rehearsal
                           else (calib, load_rows(args.manifests / "test.jsonl", scores)))
    fit_rows = [r for r in fit_rows if r["length_words"] >= t["min_words_for_verdict"]]
    eval_rows = [r for r in eval_rows if r["length_words"] >= t["min_words_for_verdict"]]

    wanted = {r["sha256"] for r in eval_rows}
    texts = {}
    for r in load_all_v3(args.data):
        digest = sha256(r["text"])
        if digest in wanted:
            texts[digest] = r["text"]
    by_text = {normalize(texts[r["sha256"]])[0]: scores[r["sha256"]] for r in eval_rows}
    scorer = SavedScores(next(iter(scores.values()))["scorer"], by_text)
    calibration = select_kind(json.loads(args.calibration.read_text()), KIND)
    for r in eval_rows:
        r["verdict"] = analyse(texts[r["sha256"]], scorer, calibration, explain=False)["verdict"]
        r["template_phrases"] = template_phrases(texts[r["sha256"]])

    ai = [r for r in eval_rows if r["label"] == "ai"]
    humans = [r for r in eval_rows if r["label"] == "human"]
    learners = [r for r in humans if r["author_group"] == "nonnative"]
    metrics = {
        "plan_tag": PLAN_TAG, "mode": "rehearsal on calib" if args.rehearsal else "test", "seed": SEED,
        "calibration": calibration["name"], "thresholds": t,
        "inputs": {label: hashlib.sha256(path.read_bytes()).hexdigest() for label, path in
                   (("calib_manifest", args.manifests / "calib.jsonl"),
                    ("test_manifest", args.manifests / "test.jsonl"), ("scores", args.scores),
                    ("calibration", args.calibration))},
        "ai": labelled_ai(ai) | {"verdicts": dict(Counter(r["verdict"] for r in ai)),
                                 "by_source": by(ai, lambda r: r["source"]),
                                 "by_voice": by(ai, lambda r: f"{r['source']}/{r['variant'].split('/')[1]}"),
                                 "by_statement": by([r for r in ai if r["source"] == "olmo_icnale"],
                                                    lambda r: r["topic"])},
        "human": labelled_ai(humans) | {"verdicts": dict(Counter(r["verdict"] for r in humans)),
                                        "by_writer_type": by(humans, lambda r: r["writer_type"]),
                                        "by_region": by(humans, lambda r: r["region"]),
                                        "by_level": by(learners, lambda r: f"{r['writer_type']}/{r['level']}")},
        "m1": m1(fit_rows, eval_rows, t),
        "m3": m3(humans, t),
        "check_a_chinese_learners": fisher([r for r in learners if r["region"] == "CHN"],
                                           [r for r in learners if r["region"] in OTHER_EFL]),
        "check_b_template_phrases": fisher([r for r in learners if r["template_phrases"] >= 2],
                                           [r for r in learners if r["template_phrases"] < 2]),
    }

    out.mkdir(parents=True, exist_ok=True)
    (out / "metrics.json").write_text(json.dumps(metrics, indent=1) + "\n")
    keep = ("sha256", "ai_score", "truncated", "verdict", "template_phrases")
    (out / "predictions.jsonl").write_text("".join(json.dumps({k: r[k] for k in keep}) + "\n" for r in eval_rows))
    if not args.rehearsal:
        with (out / "run_log.jsonl").open("a") as fh:
            fh.write(json.dumps({"when": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                                 "commit": git_commit(), "mode": metrics["mode"]}) + "\n")
    print(f"wrote {out}/metrics.json")


if __name__ == "__main__":
    main()
