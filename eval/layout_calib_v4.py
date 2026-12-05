"""Layout variants on calib of eval_plan_v4 (docs/evaluation/plan.md §12, items 3 and 4c).

The calib look found that PELIC texts with blank lines between paragraphs are above the M1 threshold more often
(2.4% against 0.3%). This scores the same texts with their layout changed and every word kept, to tell a layout
effect from a content effect, and to choose the layout changes of check (c) before the tag.

Texts: the PELIC texts of calib with at least one line break inside. Each is scored as `detechum score` sees it
(L0, after normalize) and with each variant that changes it:
  V1  blank lines between paragraphs made single line breaks
  V2  all line breaks made single spaces
  V3  indentation at the start of lines removed
  V4  single line breaks made blank lines (texts with no blank line only)
  V5  Windows line endings (CR LF)

Only calib is read. The output holds hashes, groups and scores, no text. Prints one line per text and resumes.
Texts go in order of saved score, highest first.

Usage (from ~/Projects/detechum):
    caffeinate -i .venv/bin/python eval/layout_calib_v4.py
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import load_all_v4  # noqa: E402
from detechum.models import GPTTRACE, verify_model  # noqa: E402
from detechum.normalize import normalize  # noqa: E402
from detechum.scorers.gpttrace import GPTTraceScorer  # noqa: E402

BLANK = re.compile(r"\n[ \t ]*\n[\s]*")


def variants(t: str) -> dict:
    """t is the normalized text. A variant that leaves t unchanged is left out."""
    out = {"L0": t,
           "V1": BLANK.sub("\n", t),
           "V2": re.sub(r"[ \t ]*\n\s*", " ", t),
           "V3": re.sub(r"\n[ \t 　]+", "\n", t),
           "V4": re.sub(r"\n", "\n\n", t) if not BLANK.search(t) else t,
           "V5": t.replace("\n", "\r\n")}
    return {k: v for k, v in out.items() if k == "L0" or v != t}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifest", type=Path, default=Path("eval/manifests_v4/calib.jsonl"))
    ap.add_argument("--scores", type=Path, default=Path("results/eval_v4/scores.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v4/layout_calib.jsonl"))
    ap.add_argument("--device", default="mps")
    args = ap.parse_args()
    if "calib" not in args.manifest.name:
        raise SystemExit("this script reads calib only; test waits for the tag eval_plan_v4")

    rows = {json.loads(line)["sha256"]: json.loads(line) for line in args.manifest.read_text().splitlines()}
    saved = {json.loads(line)["sha256"]: json.loads(line)["ai_score"] for line in args.scores.read_text().splitlines()}
    texts = {}
    for r in load_all_v4(Path("data/external")):
        digest = sha256(r["text"])
        if digest in rows:
            texts[digest] = normalize(r["text"])[0]
    # Highest saved score first, so the texts near the threshold are done early and the run can stop there.
    # The rows of a first run in hash order (an unbiased sample) are kept by the resume.
    todo = sorted((d for d in rows if "\n" in texts[d]), key=lambda d: (-saved[d], d))
    done = {json.loads(line)["sha256"] for line in args.out.read_text().splitlines()} if args.out.exists() else set()
    print(f"{len(todo)} texts with line breaks, {len(done)} already done", flush=True)

    scorer = GPTTraceScorer(verify_model(GPTTRACE, Path("data/external/models")), args.device, typography=False)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a") as fh:
        for i, digest in enumerate(todo, start=1):
            if digest in done:
                continue
            r, var = rows[digest], variants(texts[digest])
            values = dict(zip(var, (float(s) for s in scorer.score(list(var.values())))))
            fh.write(json.dumps({"sha256": digest, "l1": r["l1"], "task": r["task"], "saved": saved[digest],
                                 **values}, sort_keys=True) + "\n")
            fh.flush()
            moved = "  ".join(f"{k} {v - values['L0']:+.2f}" for k, v in values.items() if k != "L0")
            print(f"{i}/{len(todo)}  L0 {values['L0']:6.2f} (saved {saved[digest]:6.2f})  {moved}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
