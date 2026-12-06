"""The checks of eval_plan_v5 on test (docs/evaluation/plan.md §13, items 3 to 5), written before the tag.

Two detectors, the same GPTTrace scores:
  * the candidate: normalize with C1 and results/eval_v5/calibration.json (a byte copy of eval_v2's);
  * eval_v4: the normalize of the tag eval_plan_v4 and results/eval_v4/calibration.json.
Both use the student essay calibration. The two normalizers give the same scoring text for every test text, so
one score serves both; the script checks this again and stops if it does not hold.

Gates:
  H1  TECCL texts labelled "Likely AI" by the candidate: two sided 95% Clopper Pearson upper bound at most 2%.
  H2  The candidate labels no more TECCL texts as AI than eval_v4 does.
  A1  AI essays eval_v4 labels "Likely AI" and the candidate does not, over all AI essays: one sided 95%
      Clopper Pearson upper bound at most 6%.
Reported, not gated: verdict counts of both detectors, the paired table, Henan and every other region, school
level, tier and length for TECCL; AI detection by generator, voice, school level and length.

Usage (from ~/Projects/detechum, after the tag eval_plan_v5 and the scoring of test):
    .venv/bin/python eval/check_v5.py
`--split calib` runs the same code on calib (TECCL only, no gate), to check it reproduces teccl_calib.json.
"""

import argparse
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scipy.stats import beta

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import KIND, verdict  # noqa: E402
from corpora import load_all_v5  # noqa: E402
from layout_calib_v5 import baseline_normalizer  # noqa: E402
from run import rate  # noqa: E402
from detechum.cli import select_kind  # noqa: E402
from detechum.normalize import normalize  # noqa: E402

HUMAN_LIMIT, LOSS_LIMIT = 0.02, 0.06
CANDIDATE, BASELINE = "candidate", "eval_v4"


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def upper_one_sided(k: int, n: int) -> float:
    return 1.0 if k >= n else float(beta.ppf(0.95, k + 1, n - k))


def length(w: int) -> str:
    return "under 200" if w < 200 else "200 to 399" if w < 400 else "400 or more"


def table(rows: list, key) -> dict:
    out = {}
    for v in sorted({key(r) for r in rows}, key=str):
        g = [r for r in rows if key(r) == v]
        out[str(v)] = {d: rate(sum(r[d] for r in g), len(g)) for d in (CANDIDATE, BASELINE)}
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--split", choices=("calib", "test"), default="test")
    ap.add_argument("--scores", type=Path, default=None, help="default: results/eval_v5/test/scores.jsonl, "
                    "or results/eval_v5/teccl/scores.jsonl with --split calib")
    ap.add_argument("--out", type=Path, default=Path("results/eval_v5/test_checks.json"))
    args = ap.parse_args()
    if args.split == "test" and not subprocess.run(["git", "tag", "-l", "eval_plan_v5"], capture_output=True,
                                                   text=True).stdout.strip():
        raise SystemExit("test is checked only after the tag eval_plan_v5")
    scores_path = args.scores or Path(f"results/eval_v5/{'test' if args.split == 'test' else 'teccl'}/scores.jsonl")

    cand_file, v2_file = Path("results/eval_v5/calibration.json"), Path("results/eval_v2/calibration.json")
    if cand_file.read_bytes() != v2_file.read_bytes():
        raise SystemExit(f"{cand_file} is not the frozen copy of {v2_file}")
    cals = {CANDIDATE: select_kind(json.loads(cand_file.read_text()), KIND),
            BASELINE: select_kind(json.loads(Path("results/eval_v4/calibration.json").read_text()), KIND)}

    man = load(f"eval/manifests_v5/{args.split}.jsonl")
    scores = load(scores_path)
    if man.keys() - scores.keys():
        raise SystemExit(f"{len(man.keys() - scores.keys())} {args.split} texts have no score yet")
    old = baseline_normalizer()
    seen = set()
    for r in load_all_v5(Path("data/external")):
        d = sha256(r["text"])
        if d in man:
            seen.add(d)
            if old(r["text"])[0] != normalize(r["text"])[0]:
                raise SystemExit("a text is normalized differently by the two detectors; it needs its own score")
    assert seen == man.keys(), "some manifest texts are missing from data/external"

    rows = []
    for d, m in man.items():
        v = {name: verdict(scores[d], m["length_words"], cal) for name, cal in cals.items()}
        rows.append(dict(m, verdicts=v, **{name: v[name] == LIKELY_AI for name in cals},
                         length=length(m["length_words"])))
    human = [r for r in rows if r["label"] == "human"]
    ai = [r for r in rows if r["label"] == "ai"]

    def summary(g: list) -> dict:
        return {"texts": len(g),
                "verdicts": {name: dict(Counter(r["verdicts"][name] for r in g)) for name in cals},
                "likely_ai": {name: rate(sum(r[name] for r in g), len(g)) for name in cals},
                "paired": dict(Counter(f"{CANDIDATE} {'AI' if r[CANDIDATE] else 'not AI'}, "
                                       f"{BASELINE} {'AI' if r[BASELINE] else 'not AI'}" for r in g))}

    report = {"split": args.split, "scores": str(scores_path), "teccl": summary(human)}
    report["teccl"]["by"] = {k: table(human, lambda r, k=k: r[k]) for k in ("region", "school", "tier", "length")}
    report["teccl"]["henan"] = report["teccl"]["by"]["region"].get("河南")
    h = report["teccl"]["likely_ai"]
    gates = {"H1": {"rule": "candidate upper bound at most 2%", "upper": h[CANDIDATE]["ci95"][1],
                    "pass": h[CANDIDATE]["ci95"][1] <= HUMAN_LIMIT},
             "H2": {"rule": "candidate labels no more TECCL texts as AI than eval_v4",
                    "candidate": h[CANDIDATE]["k"], "eval_v4": h[BASELINE]["k"],
                    "pass": h[CANDIDATE]["k"] <= h[BASELINE]["k"]}}
    if ai:
        report["ai"] = summary(ai)
        report["ai"]["by"] = {k: table(ai, lambda r, k=k: r[k]) for k in ("generator", "voice", "school", "length")}
        lost = sum(r[BASELINE] and not r[CANDIDATE] for r in ai)
        gained = sum(r[CANDIDATE] and not r[BASELINE] for r in ai)
        up = upper_one_sided(lost, len(ai))
        gates["A1"] = {"rule": "upper bound of the AI detection lost against eval_v4 at most 6%", "lost": lost,
                       "gained": gained, "essays": len(ai), "loss": lost / len(ai), "upper_one_sided": up,
                       "pass": up <= LOSS_LIMIT}
    if args.split == "test":
        report["gates"] = gates
        report["outcome"] = "pass" if all(g["pass"] for g in gates.values()) and "A1" in gates else "fail"
    else:
        report["gates_not_applied_on_calib"] = gates

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: report[k] for k in report if k in ("gates", "gates_not_applied_on_calib", "outcome")},
                     indent=1, ensure_ascii=False))
    print("TECCL", json.dumps(report["teccl"]["likely_ai"]), "\nHenan", json.dumps(report["teccl"]["henan"]))


if __name__ == "__main__":
    main()
