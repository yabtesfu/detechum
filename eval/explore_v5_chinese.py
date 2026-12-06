"""Step 3 of eval_plan_v5 (docs/evaluation/plan.md §13): the PELIC Chinese gap, explored on texts already seen.

Check (b) of eval_v4 found Chinese learners labelled as AI more often on PELIC test (5 of 691 against 4 of 2,756).
This looks at both PELIC splits of eval_plan_v4 with the scores and calibration of eval_v4 (the detector check b
measured): the split, the students behind the labelled texts, near duplicate texts of one student, and strata of
task, length, layout, prompt and the years of English a student reported. PELIC has no proficiency level in the
files fetched (that needs course.csv), so the reported years stand in for it. Everything here is an exploration;
a cause needs new texts to be confirmed.

The output holds counts, rates and p values only: no text, no hash, no student id.

Usage (from ~/Projects/detechum, after the tag eval_plan_v4):
    .venv/bin/python eval/explore_v5_chinese.py
"""

import csv
import itertools
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

from scipy.stats import fisher_exact, mannwhitneyu

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import KIND, verdict  # noqa: E402
from corpora import load_all_v4  # noqa: E402
from detechum.cli import select_kind  # noqa: E402

NEAR = 0.8  # word set overlap (Jaccard) at or above which two texts of one student count as the same text
OUT = Path("results/eval_v5/chinese_explore.json")


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def fisher(a, n, b, m) -> float:
    return float(fisher_exact([[a, n - a], [b, m - b]], alternative="greater")[1])


def compare(rows: list, top: float) -> dict:
    z = [r for r in rows if r["zh"]]
    o = [r for r in rows if not r["zh"]]
    out = {}
    for name, g in (("chinese", z), ("other", o)):
        out[name] = {"texts": len(g), "likely_ai": sum(r["ai"] for r in g),
                     "top_1pct": sum(r["score"] > top for r in g),
                     "median_score": round(statistics.median(r["score"] for r in g), 2) if g else None}
    return out


def main():
    data = Path("data/external")
    csv.field_size_limit(10 ** 9)
    with (data / "pelic/student_information.csv").open(newline="", encoding="utf-8") as fh:
        students = {r["anon_id"]: r for r in csv.DictReader(fh)}
    cal = select_kind(json.loads(Path("results/eval_v4/calibration.json").read_text()), KIND)
    man = {**{d: dict(r, split="calib") for d, r in load("eval/manifests_v4/calib.jsonl").items()},
           **{d: dict(r, split="test") for d, r in load("eval/manifests_v4/test.jsonl").items()}}
    scores = {**load("results/eval_v4/scores_fixed.jsonl"), **load("results/eval_v4/pelic_test/scores.jsonl")}
    raw = {}
    for r in load_all_v4(data):
        d = sha256(r["text"])
        if d in man:
            raw[d] = r["text"]

    rows = []
    for d, m in man.items():
        t = raw[d].strip()
        sid = m["group_key"].split("/")[-1]
        rows.append({"d": d, "split": m["split"], "zh": m["l1"] == "Chinese", "task": m["task"], "q": m["question_id"],
                     "words": m["length_words"], "sid": sid, "score": scores[d]["ai_score"],
                     "ai": verdict(scores[d], m["length_words"], cal) == LIKELY_AI,
                     "layout": ("no line break" if "\n" not in t else "blank lines" if re.search(r"\n[ \t]*\n", t)
                                else "indentation" if re.search(r"\n[ \t]+\S", t) else "single line breaks"),
                     "yrs_english": students[sid]["yrs_of_english_learning"] or "unknown",
                     "yrs_english_env": students[sid]["yrs_in_english_environment"] or "unknown",
                     "words_set": set(re.findall(r"[a-z']+", t.lower()))})
    ranked = sorted(r["score"] for r in rows)
    top = ranked[int(0.99 * len(ranked))]
    report = {"texts": len(rows), "top_1pct_threshold": round(top, 3), "calibration": cal["name"],
              "splits": {s: compare([r for r in rows if r["split"] == s], top) for s in ("calib", "test")},
              "both_splits": compare(rows, top)}
    b = report["both_splits"]
    report["fisher_likely_ai_both_splits"] = fisher(b["chinese"]["likely_ai"], b["chinese"]["texts"],
                                                    b["other"]["likely_ai"], b["other"]["texts"])
    report["mann_whitney_scores_chinese_higher"] = float(mannwhitneyu(
        [r["score"] for r in rows if r["zh"]], [r["score"] for r in rows if not r["zh"]], alternative="greater").pvalue)

    # Students behind the labelled texts, and test counted once per student.
    per = {}
    for zh in (True, False):
        flagged = Counter(r["sid"] for r in rows if r["ai"] and r["zh"] == zh)
        test = defaultdict(bool)
        for r in rows:
            if r["split"] == "test" and r["zh"] == zh:
                test[r["sid"]] |= r["ai"]
        per["chinese" if zh else "other"] = {"likely_ai_texts": sum(flagged.values()), "students": len(flagged),
                                             "texts_per_student": sorted(flagged.values(), reverse=True),
                                             "test_students": len(test), "test_students_with_likely_ai": sum(test.values())}
    report["students"] = per
    report["fisher_test_by_student"] = fisher(per["chinese"]["test_students_with_likely_ai"], per["chinese"]["test_students"],
                                              per["other"]["test_students_with_likely_ai"], per["other"]["test_students"])

    # Near duplicate texts of one student (the manifests removed exact repeats only).
    by_student = defaultdict(list)
    for r in rows:
        by_student[r["sid"]].append(r)
    pairs, in_pair, flagged_pairs = 0, set(), 0
    for texts in by_student.values():
        for a, c in itertools.combinations(texts, 2):
            if len(a["words_set"] & c["words_set"]) / max(1, len(a["words_set"] | c["words_set"])) >= NEAR:
                pairs += 1
                in_pair |= {a["d"], c["d"]}
                flagged_pairs += a["ai"] and c["ai"]
    report["near_duplicates"] = {"overlap_at_least": NEAR, "pairs": pairs, "texts_in_a_pair": len(in_pair),
                                 "pairs_both_likely_ai": flagged_pairs,
                                 "likely_ai_texts_in_a_pair": sum(r["ai"] for r in rows if r["d"] in in_pair)}

    strata = {}
    for name in ("task", "layout", "yrs_english", "yrs_english_env"):
        strata[name] = {v: compare([r for r in rows if r[name] == v], top) for v in sorted({r[name] for r in rows})}
    strata["length"] = {k: compare([r for r in rows if f(r["words"])], top) for k, f in
                        (("under 200", lambda w: w < 200), ("200 to 399", lambda w: 200 <= w < 400),
                         ("400 or more", lambda w: w >= 400))}
    shared = {q for q in {r["q"] for r in rows} if len({r["zh"] for r in rows if r["q"] == q}) == 2}
    strata["prompts_answered_by_both"] = compare([r for r in rows if r["q"] in shared], top)
    report["strata"] = strata

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1) + "\n")
    print(json.dumps({k: report[k] for k in ("both_splits", "fisher_likely_ai_both_splits", "students",
                                             "fisher_test_by_student", "near_duplicates")}, indent=1))


if __name__ == "__main__":
    main()
