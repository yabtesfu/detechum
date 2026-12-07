"""eval_plan_v6 (docs/evaluation/plan.md §14, item 4): the shipped student essay detector on PELIC test, by first
language. Texts already seen: PELIC test was scored and read for eval_v4 (results/eval_v4/report.md).

Two detectors, both `--kind student_essay`:
  * eval_v5, shipped: normalize with C1 and results/eval_v5/calibration.json;
  * eval_v4: the normalize of eval_plan_v4, its saved scores (results/eval_v4/pelic_test/scores.jsonl) and
    results/eval_v4/calibration.json. It must reproduce the published 9 of 3,447, or the script stops.
C1 changes the scoring text of some PELIC texts (indented paragraphs). Those are scored again with C1, into
results/eval_v6/pelic_c1/scores.jsonl, resuming when stopped; the others keep their saved score, since the
scoring text is the same. Reported, not gated: "Likely AI" and every verdict by first language (as in eval_v4, a
first language with under 30 texts joins "other"), task and length. PELIC is CC BY-NC-ND 4.0: scores and counts
only.

Usage (from ~/Projects/detechum):
    caffeinate -i taskpolicy -b .venv/bin/python eval/pelic_l1_v6.py
"""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import KIND, verdict  # noqa: E402
from corpora import pelic  # noqa: E402
from layout_calib_v5 import baseline_normalizer  # noqa: E402
from run import rate  # noqa: E402
from detechum.cli import select_kind  # noqa: E402
from detechum.normalize import normalize  # noqa: E402

MIN_GROUP, PUBLISHED_V4 = 30, 9
CALS = {"eval_v5": "results/eval_v5/calibration.json", "eval_v4": "results/eval_v4/calibration.json"}


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def length(w: int) -> str:
    return "under 200" if w < 200 else "200 to 399" if w < 400 else "400 or more"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--models", type=Path, default=Path("data/external/models"))
    ap.add_argument("--device", default=None)
    ap.add_argument("--out", type=Path, default=Path("results/eval_v6"))
    args = ap.parse_args()

    man = load("eval/manifests_v4/test.jsonl")
    saved = load("results/eval_v4/pelic_test/scores.jsonl")
    assert {m["source"] for m in man.values()} == {"pelic"} and man.keys() <= saved.keys()
    old = baseline_normalizer()
    changed = {}
    for r in pelic(args.data / "pelic"):
        d = sha256(r["text"])
        if d in man and d not in changed:
            clean = normalize(r["text"])[0]
            changed[d] = clean if clean != old(r["text"])[0] else None
    assert changed.keys() == man.keys(), "some PELIC test texts are missing from data/external"
    changed = {d: t for d, t in changed.items() if t is not None}
    print(f"{len(changed)} of {len(man)} texts change under C1 and are scored again", flush=True)

    cals = {n: select_kind(json.loads(Path(p).read_text()), KIND) for n, p in CALS.items()}
    v4_total = sum(verdict(saved[d], m["length_words"], cals["eval_v4"]) == LIKELY_AI for d, m in man.items())
    if v4_total != PUBLISHED_V4:
        raise SystemExit(f"eval_v4 labels {v4_total} texts as AI here, not the published {PUBLISHED_V4}")

    fresh_file = args.out / "pelic_c1/scores.jsonl"
    if changed.keys() - (load(fresh_file).keys() if fresh_file.exists() else set()):
        import torch
        from learner_calib_v6 import score_missing  # imports the scorer, so only when scoring

        device = args.device or ("mps" if torch.backends.mps.is_available() else "cpu")
        score_missing([{"sha256": d, "clean": t} for d, t in sorted(changed.items())], fresh_file, args.models,
                      device)
    fresh = load(fresh_file) if changed else {}

    l1_size = Counter(m["l1"] for m in man.values())
    rows = []
    for d, m in man.items():
        v = {"eval_v5": verdict(fresh.get(d, saved[d]), m["length_words"], cals["eval_v5"]),
             "eval_v4": verdict(saved[d], m["length_words"], cals["eval_v4"])}
        rows.append({"l1": m["l1"] if l1_size[m["l1"]] >= MIN_GROUP else f"other (under {MIN_GROUP} texts)",
                     "task": m["task"], "length": length(m["length_words"]), "c1_changed": d in changed,
                     "verdicts": v, **{n: v[n] == LIKELY_AI for n in cals}})
    def summary(g: list) -> dict:
        return {"texts": len(g), "verdicts": {n: dict(Counter(r["verdicts"][n] for r in g)) for n in cals},
                "likely_ai": {n: rate(sum(r[n] for r in g), len(g)) for n in cals},
                "paired": dict(Counter(f"eval_v5 {'AI' if r['eval_v5'] else 'not AI'}, "
                                       f"eval_v4 {'AI' if r['eval_v4'] else 'not AI'}" for r in g))}

    def by(key: str) -> dict:
        return {str(v): summary([r for r in rows if r[key] == v])
                for v in sorted({r[key] for r in rows}, key=lambda v: (-sum(r[key] == v for r in rows), str(v)))}

    report = {"texts_already_seen": True, "c1_changed": len(changed), "all": summary(rows),
              "by": {k: by(k) for k in ("l1", "task", "length", "c1_changed")}}
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "pelic_l1.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print("all", {n: f"{x['k']}/{x['n']}" for n, x in report["all"]["likely_ai"].items()})
    for l1, s in report["by"]["l1"].items():
        print(f"  {l1:28s} {s['texts']:5d}", {n: f"{x['k']} (up to {x['ci95'][1]:.2%})"
                                              for n, x in s["likely_ai"].items()})


if __name__ == "__main__":
    main()
