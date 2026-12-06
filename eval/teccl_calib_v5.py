"""eval_plan_v5 (docs/evaluation/plan.md §13): a look at TECCL calib, before the tag.

TECCL texts are all human, written by Chinese learners. This counts the texts labelled "Likely AI" under three
calibrations: eval_v2 unchanged (the candidate of step 1), the shipped eval_v4 refit, and the eval_v4 refit with
student essay tau 0.8. Scores come from `score_corpora.py --v5 --splits calib` (normalize with C1). It splits the
counts by school level, university tier, region, year, length and layout, and counts how the labelled texts
cluster in groups and prompts. Calib only. The output holds counts and rates, no text, no hash.

Usage (from ~/Projects/detechum):
    .venv/bin/python eval/teccl_calib_v5.py
"""

import json
import re
import statistics
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import KIND, verdict  # noqa: E402
from corpora import teccl  # noqa: E402
from run import rate  # noqa: E402
from detechum.cli import select_kind  # noqa: E402
from detechum.normalize import normalize  # noqa: E402

M1 = 7.734  # eval_v4, all text types
OUT = Path("results/eval_v5/teccl_calib.json")


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def layout(t: str) -> str:
    return "no line break" if "\n" not in t else "line breaks"


def length(w: int) -> str:
    return "under 200" if w < 200 else "200 to 399" if w < 400 else "400 or more"


def main():
    v4 = json.loads(Path("results/eval_v4/calibration.json").read_text())
    cals = {"eval_v2 unchanged": select_kind(json.loads(Path("results/eval_v2/calibration.json").read_text()), KIND),
            "eval_v4 shipped": select_kind(v4, KIND),
            "eval_v4 refit, tau 0.8": dict(select_kind(v4, KIND), tau=0.8)}
    man = load("eval/manifests_v5/calib.jsonl")
    scores = load("results/eval_v5/teccl/scores.jsonl")
    assert man.keys() == scores.keys(), "score every calib text first"
    shape = {}
    for r in teccl(Path("data/external/teccl")):
        d = sha256(r["text"])
        if d in man:
            shape[d] = layout(normalize(r["text"])[0])

    rows = [dict(m, score=scores[d]["ai_score"], layout=shape[d], length=length(m["length_words"]),
                 year=m["group_key"].split("/")[-1]) for d, m in man.items()]
    for name, cal in cals.items():
        for r in rows:
            r[name] = verdict(scores[r["sha256"]], r["length_words"], cal) == LIKELY_AI

    def count(g: list) -> dict:
        return {name: sum(r[name] for r in g) for name in cals} | {"texts": len(g)}

    report = {"texts": len(rows), "groups": len({r["group_key"] for r in rows}),
              "median_score": round(statistics.median(r["score"] for r in rows), 2),
              "above_m1": rate(sum(r["score"] > M1 for r in rows), len(rows)), "m1": M1,
              "likely_ai": {name: rate(sum(r[name] for r in rows), len(rows)) for name in cals},
              "verdicts": {name: dict(Counter(verdict(scores[r["sha256"]], r["length_words"], cal) for r in rows))
                           for name, cal in cals.items()}}
    report["strata"] = {key: {v: count([r for r in rows if r[key] == v]) for v in sorted({r[key] for r in rows}, key=str)}
                        for key in ("school", "tier", "year", "length", "layout", "region")}
    for name in cals:
        flagged = [r for r in rows if r[name]]
        report.setdefault("clusters", {})[name] = {
            "groups": sorted(Counter(r["group_key"] for r in flagged).values(), reverse=True),
            "prompts": sorted(Counter(r["prompt_key"] for r in flagged).values(), reverse=True)}

    OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: report[k] for k in ("texts", "median_score", "above_m1", "likely_ai", "clusters")}, indent=1))
    for key in ("school", "tier", "length", "layout", "year"):
        print(key, json.dumps(report["strata"][key], ensure_ascii=False))


if __name__ == "__main__":
    main()
