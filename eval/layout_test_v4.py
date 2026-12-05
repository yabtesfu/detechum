"""Check (c) of eval_plan_v4: layout changes on the PELIC texts of test (docs/evaluation/plan.md §12, item 4c).

Each PELIC text of test is also run with layout changes that keep its words, applied to the text as stored:
  S1  a space added at the start
  N1  a line break added at the start
  V1  blank lines between paragraphs made single line breaks
  V2  all line breaks made single spaces
  V3  indentation at the start of lines removed
  V4  single line breaks made blank lines (texts with no blank line only)
  V5  Windows line endings (CR LF)
  I4  four spaces added at the start of each line after a line break
A change that leaves the stored text as it is does not apply to that text. A change that `normalize` turns back
into the same text is checked to give the same scoring text and is not scored; the others are scored. Reported
per change: the texts whose verdict changes (shipped calibration of eval_v4, kind student_essay) and those that
cross the M1 threshold. Reported, not a gate.

The output holds hashes, groups and scores, no text. Prints one line per text and resumes; texts go in order of
saved score, highest first. When every text is done it writes the summary.

Usage (from ~/Projects/detechum, after the tag eval_plan_v4):
    .venv/bin/python eval/layout_test_v4.py --count
    caffeinate -i taskpolicy -b .venv/bin/python eval/layout_test_v4.py
"""

import argparse
import json
import re
import statistics
import subprocess
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI, SavedScores  # noqa: E402
from corpora import load_all_v4  # noqa: E402
from detechum.cli import analyse, select_kind  # noqa: E402
from detechum.normalize import normalize  # noqa: E402

M1 = 7.734  # M1 threshold of eval_plan_v4 (plan §12, item 1)
BLANK = re.compile(r"\n[ \t \r]*\n[\s]*")
CHANGES = ("S1", "N1", "V1", "V2", "V3", "V4", "V5", "I4")


def variants(t: str) -> dict:
    """t is the text as stored. A change that leaves t as it is is left out."""
    out = {"S1": " " + t,
           "N1": "\n" + t,
           "V1": BLANK.sub("\n", t),
           "V2": re.sub(r"[ \t \r]*\n\s*", " ", t),
           "V3": re.sub(r"\n[ \t 　]+", "\n", t),
           "V4": t.replace("\n", "\n\n") if not BLANK.search(t) else t,
           "V5": t.replace("\r\n", "\n").replace("\n", "\r\n"),
           "I4": t.replace("\n", "\n    ")}
    return {k: v for k, v in out.items() if v != t}


def summarize(rows: dict, texts: dict, saved: dict, done: dict, calibration: dict) -> dict:
    name = next(iter(saved.values()))["scorer"]

    def verdict(text: str, row: dict) -> str:
        return analyse(text, SavedScores(name, {normalize(text)[0]: row}), calibration, explain=False)["verdict"]

    base = {d: verdict(texts[d], saved[d]) for d in done}
    report = {"m1": M1, "calibration": calibration["name"], "n_texts": len(done), "changes": {}}
    for change in CHANGES:
        applied = [d for d in done if change in done[d]]
        scored = [d for d in applied if "score" in done[d][change]]
        moved = Counter()
        shifts = []
        for d in scored:
            v, before, after = done[d][change], saved[d]["ai_score"], done[d][change]["score"]
            shifts.append(after - before)
            new = verdict(variants(texts[d])[change], {"ai_score": after, "truncated": v["truncated"]})
            if new != base[d]:
                moved[f"{base[d]} -> {new}"] += 1
            moved["rose_above_m1"] += after > M1 >= before
            moved["fell_below_m1"] += before > M1 >= after
        report["changes"][change] = {
            "applied": len(applied), "normalized_back": len(applied) - len(scored), "scored": len(scored),
            "median_shift": statistics.median(shifts) if shifts else None,
            "verdict_changed": sum(n for k, n in moved.items() if "->" in k),
            "verdict_moves": {k: n for k, n in moved.items() if "->" in k},
            "to_likely_ai": sum(n for k, n in moved.items() if k.endswith(f"-> {LIKELY_AI}")),
            "rose_above_m1": moved["rose_above_m1"], "fell_below_m1": moved["fell_below_m1"]}
    return report


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--manifest", type=Path, default=Path("eval/manifests_v4/test.jsonl"))
    ap.add_argument("--scores", type=Path, default=Path("results/eval_v4/pelic_test/scores.jsonl"))
    ap.add_argument("--calibration", type=Path, default=Path("results/eval_v4/calibration.json"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v4/layout_test.jsonl"))
    ap.add_argument("--summary", type=Path, default=Path("results/eval_v4/layout_test_summary.json"))
    ap.add_argument("--count", action="store_true", help="print how many texts and changes need scoring, and stop")
    ap.add_argument("--device", default="mps")
    args = ap.parse_args()
    if not subprocess.run(["git", "tag", "-l", "eval_plan_v4"], capture_output=True, text=True).stdout.strip():
        raise SystemExit("test is read only after the tag eval_plan_v4")

    rows = {json.loads(line)["sha256"]: json.loads(line) for line in args.manifest.read_text().splitlines()}
    saved = {json.loads(line)["sha256"]: json.loads(line) for line in args.scores.read_text().splitlines()}
    if rows.keys() - saved.keys():
        raise SystemExit(f"{len(rows.keys() - saved.keys())} test texts have no score yet")
    texts = {}
    for r in load_all_v4(args.data):
        digest = sha256(r["text"])
        if digest in rows:
            texts[digest] = r["text"]
    if rows.keys() - texts.keys():
        raise SystemExit(f"{len(rows.keys() - texts.keys())} test texts are not in {args.data}")

    # For each text: the changes that apply, and the scoring text of those normalize does not turn back.
    plan, base_clean = {}, {}
    for d in rows:
        base_clean[d] = normalize(texts[d])[0]
        plan[d] = {}
        for change, v in variants(texts[d]).items():
            clean = normalize(v)[0]
            plan[d][change] = None if clean == base_clean[d] else clean
    to_score = Counter(c for p in plan.values() for c, clean in p.items() if clean is not None)
    print(f"{len(rows)} texts; scored per change: {dict(to_score)}; "
          f"{sum(to_score.values())} scorings", flush=True)
    if args.count:
        return

    done = {}
    if args.out.exists():
        for line in args.out.read_text().splitlines():
            row = json.loads(line)
            done[row["sha256"]] = row["changes"]
    todo = sorted(rows, key=lambda d: (-saved[d]["ai_score"], d))
    print(f"{len(done)} already done", flush=True)

    scorer = None
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a") as fh:
        for i, d in enumerate(todo, start=1):
            if d in done:
                continue
            wanted = {c: clean for c, clean in plan[d].items() if clean is not None}
            if wanted and scorer is None:
                from detechum.models import GPTTRACE, verify_model
                from detechum.scorers.gpttrace import GPTTraceScorer
                scorer = GPTTraceScorer(verify_model(GPTTRACE, args.data / "models"), args.device,
                                        typography=False)
            values = dict(zip(wanted, (float(s) for s in scorer.score(list(wanted.values()))))) if wanted else {}
            changes = {c: ({"score": values[c], "truncated": scorer.is_truncated(plan[d][c])} if c in values
                           else {"same": True}) for c in plan[d]}
            done[d] = changes
            r = rows[d]
            fh.write(json.dumps({"sha256": d, "l1": r["l1"], "task": r["task"], "saved": saved[d]["ai_score"],
                                 "changes": changes}, sort_keys=True) + "\n")
            fh.flush()
            moved = "  ".join(f"{c} {v - saved[d]['ai_score']:+.2f}" for c, v in values.items())
            print(f"{i}/{len(todo)}  saved {saved[d]['ai_score']:6.2f}  {moved or 'nothing to score'}", flush=True)

    calibration = select_kind(json.loads(args.calibration.read_text()), "student_essay")
    report = summarize(rows, texts, saved, done, calibration)
    args.summary.write_text(json.dumps(report, indent=1) + "\n")
    for change, c in report["changes"].items():
        print(f"{change}: applied {c['applied']}, scored {c['scored']}, verdict changed {c['verdict_changed']} "
              f"(to Likely AI {c['to_likely_ai']}), crossed M1 up {c['rose_above_m1']} down {c['fell_below_m1']}")
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
