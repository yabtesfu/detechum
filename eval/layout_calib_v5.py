"""Step 2 of eval_plan_v5 (docs/evaluation/plan.md §13): the indentation rule C1 on calib texts only.

C1 removes the spaces and tabs at the start of every line, after the normalization frozen at eval_plan_v4.
That baseline removes indentation after a blank line but keeps it after a single line break (check c of
eval_v4). Pinning it keeps this study reproducible after C1 is adopted. This scores every calib text that C1 changes:
  * the PELIC texts of calib of eval_plan_v4;
  * the human and AI texts of calib of eval_plan_v2 that the calibration is fitted on.
Texts C1 leaves as they are keep their saved score. Only calib is read. The output holds hashes, groups and scores,
no text. Prints one line per text and resumes.

When every text is scored, `--summary` compares the verdicts with and without C1 for the two calibration
candidates of step 1 (eval_v2 unchanged, and the refit of eval_v4 with student essay tau 0.8) and writes
results/eval_v5/layout_c1_summary.json.

Usage (from ~/Projects/detechum):
    .venv/bin/python eval/layout_calib_v5.py --count
    caffeinate -i taskpolicy -b .venv/bin/python eval/layout_calib_v5.py
    .venv/bin/python eval/layout_calib_v5.py --summary
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import load_all_v2, load_all_v4  # noqa: E402
from run import SEEN  # noqa: E402

INDENT = re.compile(r"\n[ \t　 ]+")


def c1(t: str) -> str:
    """t is the normalized text."""
    return INDENT.sub("\n", t)


def baseline_normalizer():
    source = subprocess.check_output(["git", "show", "eval_plan_v4:src/detechum/normalize.py"], text=True)
    namespace = {"__name__": "normalize_before_c1"}
    exec(compile(source, "eval_plan_v4:normalize.py", "exec"), namespace)
    return namespace["normalize"]


def wanted(manifest: Path, loader, data: Path, corpus: str, normalizer) -> dict:
    rows = {}
    for line in manifest.read_text().splitlines():
        r = json.loads(line)
        if r["label"] in ("human", "ai") and SEEN not in r["flags"] and "attacked" not in r["flags"]:
            rows[r["sha256"]] = r
    out = {}
    for r in loader(data):
        d = sha256(r["text"])
        if d in rows:
            t = normalizer(r["text"])[0]
            if c1(t) != t:
                m = rows[d]
                out[d] = {"corpus": corpus, "label": m["label"], "domain": m["domain"], "l1": m.get("l1"), "text": c1(t)}
    return out


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def summarize(c1_scores: dict) -> dict:
    from check_shipped_v3 import LIKELY_AI
    from compare_v2_calib_fixed import KIND, verdict
    from detechum.cli import select_kind
    from run import rate

    cals = {"eval_v2": select_kind(json.loads(Path("results/eval_v2/calibration.json").read_text()), KIND),
            "eval_v4 refit, tau 0.8": dict(select_kind(json.loads(Path("results/eval_v4/calibration.json").read_text()),
                                                       KIND), tau=0.8)}
    pelic, pelic_fixed = load("eval/manifests_v4/calib.jsonl"), load("results/eval_v4/scores_fixed.jsonl")
    v2 = [r for r in load("eval/manifests_v2/calib.jsonl").values() if r["label"] in ("human", "ai")
          and SEEN not in r["flags"] and "attacked" not in r["flags"] and r["domain"] == KIND]
    v2_fixed = load("results/eval_v4/v2_calib_fixed/scores.jsonl")
    out = {"rule": "C1: indentation removed after every line break", "candidates": {}}
    for name, cal in cals.items():
        res = {}
        for rule in ("now", "c1"):
            def score(fixed, d):
                return c1_scores[d] if rule == "c1" and d in c1_scores else fixed[d]
            v = {d: verdict(score(pelic_fixed, d), r["length_words"], cal) for d, r in pelic.items()}
            chinese = [d for d, r in pelic.items() if r["l1"] == "Chinese"]
            w = {lab: [verdict(score(v2_fixed, r["sha256"]), r["length_words"], cal) for r in v2 if r["label"] == lab]
                 for lab in ("human", "ai")}
            res[rule] = {"pelic_texts_likely_ai": rate(sum(x == LIKELY_AI for x in v.values()), len(v)),
                         "pelic_chinese_likely_ai": rate(sum(v[d] == LIKELY_AI for d in chinese), len(chinese)),
                         "v2_essays_human_likely_ai": rate(w["human"].count(LIKELY_AI), len(w["human"])),
                         "v2_essays_ai_likely_ai": rate(w["ai"].count(LIKELY_AI), len(w["ai"])),
                         "verdicts": v}
        res["pelic_verdicts_changed"] = sum(res["now"]["verdicts"][d] != res["c1"]["verdicts"][d] for d in pelic)
        for rule in ("now", "c1"):
            del res[rule]["verdicts"]
        out["candidates"][name] = res
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v5/layout_c1_calib.jsonl"))
    ap.add_argument("--count", action="store_true", help="print how many texts need scoring, and stop")
    ap.add_argument("--summary", action="store_true", help="compare verdicts once every text is scored")
    ap.add_argument("--device", default="mps")
    args = ap.parse_args()

    normalizer = baseline_normalizer()
    todo = wanted(Path("eval/manifests_v4/calib.jsonl"), load_all_v4, args.data, "pelic", normalizer)
    todo.update(wanted(Path("eval/manifests_v2/calib.jsonl"), load_all_v2, args.data, "v2", normalizer))
    done = set()
    if args.out.exists():
        done = {json.loads(line)["sha256"] for line in args.out.read_text().splitlines()}
    print(f"{len(todo)} calib texts changed by C1, {len(done & todo.keys())} already done", flush=True)
    if args.count:
        return
    if args.summary:
        if todo.keys() - done:
            raise SystemExit(f"{len(todo.keys() - done)} texts have no C1 score yet")
        report = summarize({d: r for d, r in load(args.out).items()})
        path = args.out.with_name("layout_c1_summary.json")
        path.write_text(json.dumps(report, indent=1) + "\n")
        print(json.dumps(report, indent=1))
        return

    from detechum.models import GPTTRACE, verify_model
    from detechum.scorers.gpttrace import GPTTraceScorer
    scorer = GPTTraceScorer(verify_model(GPTTRACE, args.data / "models"), args.device, typography=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a") as fh:
        for i, d in enumerate(sorted(todo), start=1):
            if d in done:
                continue
            r = todo[d]
            score = float(scorer.score([r["text"]])[0])
            fh.write(json.dumps({"sha256": d, "corpus": r["corpus"], "label": r["label"], "domain": r["domain"],
                                 "l1": r["l1"], "scorer": scorer.name, "ai_score": score,
                                 "truncated": scorer.is_truncated(r["text"])}, sort_keys=True) + "\n")
            fh.flush()
            print(f"{i}/{len(todo)}  {r['corpus']} {r['label']}  {score:6.2f}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
