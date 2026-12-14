"""eval_plan_v8 (docs/evaluation/plan.md §16, item 1): the refit of eval_v7 on learner texts already seen.

TECCL test of eval_plan_v5 (human and AI essays) and PELIC test of eval_plan_v4, with saved scores of the current
tool; nothing is scored here. Three student essay detectors read the same scores: the refit
(results/eval_v7/calibration.json), the shipped file of eval_v5 and eval_v4. The shipped file must give its
published counts again, or the script stops. Reported, not gated. TECCL and PELIC allow scores and counts only.

Usage (from ~/Projects/detechum): .venv/bin/python eval/refit_seen_v8.py
"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "eval")
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import KIND, verdict  # noqa: E402
from run import rate  # noqa: E402
from detechum.cli import select_kind  # noqa: E402

CALS = {"refit": "results/eval_v7/calibration.json", "eval_v5": "results/eval_v5/calibration.json",
        "eval_v4": "results/eval_v4/calibration.json"}
PUBLISHED = {"teccl_human": 0, "teccl_ai": 803, "pelic": 3}
MIN_GROUP = 30
OUT = Path("results/eval_v8/refit_seen.json")


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def band(words: int) -> str:
    return ("under 150" if words < 150 else "150 to 249" if words < 250 else "250 to 499" if words < 500
            else "500 or more")


def rows(manifest: str, scores: dict) -> list:
    man = load(manifest)
    assert man.keys() <= scores.keys(), f"{len(man.keys() - scores.keys())} texts of {manifest} have no score"
    return [m | {k: scores[d][k] for k in ("scorer", "ai_score", "truncated")} for d, m in man.items()]


def summary(group: list, cals: dict) -> dict:
    out = {"texts": len(group), "verdicts": {}, "likely_ai": {}}
    for name, cal in cals.items():
        v = [verdict(r, r["length_words"], cal) for r in group]
        out["verdicts"][name] = dict(Counter(v))
        out["likely_ai"][name] = rate(sum(x == LIKELY_AI for x in v), len(v))
    return out


def by(group: list, key, cals: dict) -> dict:
    keys = Counter(key(r) for r in group)
    return {k: summary([r for r in group if key(r) == k], cals) for k in sorted(keys)}


def changed(group: list, cals: dict) -> dict:
    """How verdicts move from the shipped file to the refit, counted by pair."""
    pairs = Counter((verdict(r, r["length_words"], cals["eval_v5"]), verdict(r, r["length_words"], cals["refit"]))
                    for r in group)
    return {f"{a} -> {b}": n for (a, b), n in sorted(pairs.items()) if a != b}


def main():
    cals = {name: select_kind(json.loads(Path(p).read_text()), KIND) for name, p in CALS.items()}
    teccl = rows("eval/manifests_v5/test.jsonl", load("results/eval_v5/test/scores.jsonl"))
    pelic_scores = load("results/eval_v4/pelic_test/scores.jsonl") | load("results/eval_v6/pelic_c1/scores.jsonl")
    pelic = rows("eval/manifests_v4/test.jsonl", pelic_scores)
    groups = {"teccl_human": [r for r in teccl if r["label"] == "human"],
              "teccl_ai": [r for r in teccl if r["label"] == "ai"], "pelic": pelic}
    assert [len(g) for g in groups.values()] == [2539, 833, 3447]

    for name, group in groups.items():
        got = sum(verdict(r, r["length_words"], cals["eval_v5"]) == LIKELY_AI for r in group)
        if got != PUBLISHED[name]:
            raise SystemExit(f"the shipped file gives {got} {name} texts labelled AI, not the published "
                             f"{PUBLISHED[name]}")
    print("shipped file reproduces its published counts", flush=True)

    l1 = Counter(r["l1"] for r in pelic)
    report = {"texts_already_seen": True, "scores_taken_here": 0}
    for name, group in groups.items():
        report[name] = summary(group, cals) | {"by_length": by(group, lambda r: band(r["length_words"]), cals),
                                               "shipped_to_refit": changed(group, cals)}
    report["teccl_ai"]["by_generator_and_voice"] = by(groups["teccl_ai"],
                                                      lambda r: f"{r['generator']} / {r['voice']}", cals)
    report["pelic"]["by_l1"] = by(pelic, lambda r: r["l1"] if l1[r["l1"]] >= MIN_GROUP else "under 30 texts, pooled",
                                  cals)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")

    for name in groups:
        r = report[name]
        print(f"\n{name}: {r['texts']} texts")
        for cal in CALS:
            print(f"  {cal:8s} {r['verdicts'][cal]}")
        print("  shipped -> refit", r["shipped_to_refit"])
        for b, s in r["by_length"].items():
            print(f"  {b:12s} {s['texts']:5d}  refit {s['verdicts']['refit']}  shipped {s['verdicts']['eval_v5']}")


if __name__ == "__main__":
    main()
