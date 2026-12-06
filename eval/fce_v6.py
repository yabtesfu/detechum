"""eval_plan_v6, CLC FCE (docs/evaluation/plan.md §14, item 2): split, score and check the shipped detector.

The question is whether the shipped student essay detector labels learners of other first languages as AI.
Nothing is fitted on FCE. Two detectors, one GPTTrace score per text (normalize with C1):
  * eval_v5, shipped: results/eval_v5/calibration.json (a byte copy of eval_v2's), `--kind student_essay`;
  * eval_v4, for reference: results/eval_v4/calibration.json, `--kind student_essay`.

One text is one answer of 150 words or more; the group is the script. calib is Cambridge's dev file; test is its
train and test files together. Gates, applied on test only:
  F1  texts labelled "Likely AI" by eval_v5: two sided 95% Clopper Pearson upper bound at most 2%.
  F2  for every first language with at least 50 texts: one sided 95% lower bound of its "Likely AI" rate under
      eval_v5 at most 1%.
Reported, not gated: verdicts of both detectors by first language, answer score, age and length.

Everything written here is derived from FCE and goes to data/external/fce_v6/, outside git, until Cambridge
consents to publication.

Usage (from ~/Projects/detechum):
    .venv/bin/python eval/fce_v6.py split
    caffeinate -i taskpolicy -b .venv/bin/python eval/fce_v6.py score --split calib
    .venv/bin/python eval/fce_v6.py check --split calib
Test is scored and checked only after the tag eval_plan_v6.
"""

import argparse
import hashlib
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
from corpora import clc_fce  # noqa: E402
from run import rate  # noqa: E402
from detechum.cli import select_kind  # noqa: E402
from detechum.normalize import normalize  # noqa: E402

MIN_WORDS, MIN_GROUP = 150, 50
HUMAN_LIMIT, L1_LIMIT = 0.02, 0.01
TAG = "eval_plan_v6"
TEST_MANIFEST = "c466e6df268e807e5e11439c389c2234d14046e8b99667a8bc9daf2ebdd4e46c"  # frozen before the tag
CALS = {"eval_v5": "results/eval_v5/calibration.json", "eval_v4": "results/eval_v4/calibration.json"}


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def texts(data: Path) -> dict:
    """Every FCE answer of 150 words or more, by SHA 256, with its normalized text and words."""
    out, short, repeated = {}, 0, 0
    for r in clc_fce(data / "clc_fce"):
        clean = normalize(r["text"])[0]
        words = len(clean.split())
        if words < MIN_WORDS:
            short += 1
            continue
        d = sha256(r["text"])
        if d in out:
            repeated += 1
            continue
        out[d] = dict(r, clean=clean, length_words=words)
    print(f"{short} answers under {MIN_WORDS} words and {repeated} repeated texts left out", flush=True)
    return out


def split(args) -> None:
    rows = texts(args.data)
    out = {"calib": [], "test": []}
    for d, r in sorted(rows.items(), key=lambda kv: kv[1]["source_id"]):
        out["calib" if r["fce_split"] == "dev" else "test"].append(
            {"sha256": d, "length_words": r["length_words"],
             **{k: r[k] for k in ("source_id", "group_key", "fce_split", "l1", "age", "score", "combined_score")}})
    groups = [{r["group_key"] for r in out[s]} for s in out]
    assert not groups[0] & groups[1], "a script is in both calib and test"
    args.work.mkdir(parents=True, exist_ok=True)
    for s, rs in out.items():
        (args.work / f"{s}.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rs))
    print({s: len(rs) for s, rs in out.items()})


def needs_tag(split_name: str, work: Path) -> None:
    if split_name != "test":
        return
    if not subprocess.run(["git", "tag", "-l", TAG], capture_output=True, text=True).stdout.strip():
        raise SystemExit(f"FCE test is scored and checked only after the tag {TAG}")
    if hashlib.sha256((work / "test.jsonl").read_bytes()).hexdigest() != TEST_MANIFEST:
        raise SystemExit(f"{work / 'test.jsonl'} is not the test split frozen for {TAG}")


def score(args) -> None:
    from learner_calib_v6 import score_missing  # imports torch, so only when scoring

    needs_tag(args.split, args.work)
    man = load(args.work / f"{args.split}.jsonl")
    rows = texts(args.data)
    score_missing([{"sha256": d, "clean": rows[d]["clean"]} for d in man], args.work / f"{args.split}_scores.jsonl",
                  args.models, args.device)


def lower_one_sided(k: int, n: int) -> float:
    return 0.0 if k == 0 else float(beta.ppf(0.05, k, n - k + 1))


def length(w: int) -> str:
    return "under 200" if w < 200 else "200 to 399" if w < 400 else "400 or more"


def check(args) -> None:
    needs_tag(args.split, args.work)
    if Path(CALS["eval_v5"]).read_bytes() != Path("results/eval_v2/calibration.json").read_bytes():
        raise SystemExit("results/eval_v5/calibration.json is not the frozen copy of eval_v2's")
    cals = {n: select_kind(json.loads(Path(p).read_text()), KIND) for n, p in CALS.items()}
    man = load(args.work / f"{args.split}.jsonl")
    scores_file = args.work / f"{args.split}_scores.jsonl"
    scores = load(scores_file) if scores_file.exists() else {}
    if man.keys() - scores.keys():
        raise SystemExit(f"{len(man.keys() - scores.keys())} {args.split} texts have no score yet")
    rows = []
    for d, m in man.items():
        v = {n: verdict(scores[d], m["length_words"], c) for n, c in cals.items()}
        rows.append(dict(m, verdicts=v, length=length(m["length_words"]), **{n: v[n] == LIKELY_AI for n in cals}))

    def summary(g: list) -> dict:
        return {"texts": len(g), "verdicts": {n: dict(Counter(r["verdicts"][n] for r in g)) for n in cals},
                "likely_ai": {n: rate(sum(r[n] for r in g), len(g)) for n in cals}}

    def by(key: str) -> dict:
        return {str(v): summary([r for r in rows if r[key] == v]) for v in sorted({r[key] for r in rows}, key=str)}

    report = {"split": args.split, "all": summary(rows),
              "by": {k: by(k) for k in ("l1", "score", "age", "length")}}
    allk = report["all"]["likely_ai"]["eval_v5"]
    f2 = {l1: {"texts": s["texts"], "likely_ai": s["likely_ai"]["eval_v5"]["k"],
               "lower_one_sided": lower_one_sided(s["likely_ai"]["eval_v5"]["k"], s["texts"])}
          for l1, s in report["by"]["l1"].items() if s["texts"] >= MIN_GROUP}
    gates = {"F1": {"rule": "eval_v5 upper bound at most 2%", "upper": allk["ci95"][1],
                    "pass": allk["ci95"][1] <= HUMAN_LIMIT},
             "F2": {"rule": f"for every first language with at least {MIN_GROUP} texts, one sided lower bound "
                            "of the eval_v5 rate at most 1%", "groups": f2,
                    "pass": all(g["lower_one_sided"] <= L1_LIMIT for g in f2.values())}}
    if args.split == "test":
        report["gates"] = gates
        report["outcome"] = "pass" if all(g["pass"] for g in gates.values()) else "fail"
    else:
        report["gates_not_applied_on_calib"] = gates
    out = args.work / f"{args.split}_checks.json"
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: report[k] for k in report if k in ("gates", "gates_not_applied_on_calib", "outcome")},
                     indent=1))
    print("all", {n: f"{x['k']}/{x['n']}" for n, x in report["all"]["likely_ai"].items()})
    for l1, s in report["by"]["l1"].items():
        print(f"  {l1:3s} {s['texts']:4d}", {n: s["verdicts"][n] for n in cals})


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step", choices=("split", "score", "check"))
    ap.add_argument("--split", choices=("calib", "test"), default="calib")
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--work", type=Path, default=Path("data/external/fce_v6"))
    ap.add_argument("--models", type=Path, default=Path("data/external/models"))
    ap.add_argument("--device", default=None)
    args = ap.parse_args()
    if args.step == "score" and args.device is None:
        import torch
        args.device = "mps" if torch.backends.mps.is_available() else "cpu"
    {"split": split, "score": score, "check": check}[args.step](args)


if __name__ == "__main__":
    main()
