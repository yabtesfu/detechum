"""Score every text of the split manifests with the primary scorer (docs/evaluation/plan.md §4).

`--scorer desklib` scores with the candidate second signal of plan §10 instead, into
scores_desklib.jsonl. `--splits calib` scores the calib split only. `--v3` reads the corpora of eval_plan_v3
(plan §11), whose test split is scored only after the tag eval_plan_v3; `--v4` those of eval_plan_v4
(plan §12), whose test split is scored only after the tag eval_plan_v4; `--v5` TECCL of eval_plan_v5
(plan §13), whose test split is refused until the tag eval_plan_v5 exists.

Texts are normalized first, as `detechum score` does, so the scores are those the command would
give. The output holds one row per text with its SHA 256 and no label, so that writing it reads no
label of the test split. An interrupted run continues from the rows already written.

Usage: python eval/score_corpora.py [--data data/external] [--manifests eval/manifests] [--out results/eval_v1]
"""

import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import torch

from corpora import load_all, load_all_v2, load_all_v3, load_all_v4, load_all_v5
from detechum.models import DESKLIB, GPTTRACE, ModelVerificationError, verify_model
from detechum.normalize import normalize
from detechum.scorers.gpttrace import GPTTraceScorer

SCORERS = {"gpttrace": (GPTTRACE, "scores.jsonl", lambda folder, device: GPTTraceScorer(folder, device, typography=False)),
           "desklib": (DESKLIB, "scores_desklib.jsonl", None)}

BATCH = 8


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--manifests", type=Path, default=Path("eval/manifests"))
    ap.add_argument("--models", type=Path, default=Path("data/external/models"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v1"))
    ap.add_argument("--device", default="mps" if torch.backends.mps.is_available() else "cpu")
    ap.add_argument("--v2", action="store_true", help="read the corpora of eval_plan_v2 (plan §10)")
    ap.add_argument("--v3", action="store_true", help="read the calib and test corpora of eval_plan_v3 (plan §11)")
    ap.add_argument("--v4", action="store_true", help="read the calib and test corpus of eval_plan_v4 (plan §12)")
    ap.add_argument("--v5", action="store_true", help="read the calib and test corpus of eval_plan_v5 (plan §13)")
    ap.add_argument("--scorer", choices=SCORERS, default="gpttrace")
    ap.add_argument("--splits", nargs="+", choices=("calib", "test"), default=["calib", "test"])
    args = ap.parse_args()
    if args.v5 and "test" in args.splits and not subprocess.run(
            ["git", "tag", "-l", "eval_plan_v5"], capture_output=True, text=True).stdout.strip():
        raise SystemExit("the test split of eval_plan_v5 is scored only after the tag eval_plan_v5; use --splits calib")
    args.out.mkdir(parents=True, exist_ok=True)

    wanted = {json.loads(line)["sha256"] for split in args.splits
              for line in (args.manifests / f"{split}.jsonl").read_text().splitlines()}
    texts = {}
    for r in (load_all_v5 if args.v5 else load_all_v4 if args.v4 else load_all_v3 if args.v3 else load_all_v2 if args.v2 else load_all)(args.data):
        texts.setdefault(hashlib.sha256(r["text"].encode("utf-8")).hexdigest(), r["text"])
    missing = wanted - texts.keys()
    if missing:
        raise SystemExit(f"{len(missing)} manifest texts are not in {args.data}; rerun eval/fetch_data.py")

    pinned, filename, build = SCORERS[args.scorer]
    scores_file = args.out / filename
    done = {json.loads(line)["sha256"] for line in scores_file.read_text().splitlines()} if scores_file.exists() else set()
    todo = sorted(wanted - done)
    print(f"{len(done)} texts already scored, {len(todo)} to score", flush=True)
    if not todo:
        return
    try:
        folder = verify_model(pinned, args.models)
        if build is None:  # imported only when used, so that the GPTTrace runs need nothing new
            from detechum.scorers.desklib import DesklibScorer
            scorer = DesklibScorer(folder, args.device)
        else:
            scorer = build(folder, args.device)
    except ModelVerificationError as exc:
        raise SystemExit(f"{exc}; rerun eval/fetch_models.py")
    with scores_file.open("a") as fh:
        for start in range(0, len(todo), BATCH):
            batch = todo[start:start + BATCH]
            cleaned = [normalize(texts[digest])[0] for digest in batch]
            for digest, text, value in zip(batch, cleaned, scorer.score(cleaned, batch_size=BATCH)):
                fh.write(json.dumps({"sha256": digest, "scorer": scorer.name, "ai_score": value,
                                     "truncated": scorer.is_truncated(text)}) + "\n")
            fh.flush()
            if (start // BATCH) % 25 == 0:
                print(f"{start + len(batch)}/{len(todo)}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
