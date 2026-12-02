"""Save the GPTTrace features of the texts of the train split of eval_plan_v3 (docs/evaluation/plan.md §11).

The features of a text are the mean of GPTTrace's last hidden states over its tokens, the vector that GPTTrace's
own classifier reads (its configuration pools by mean), and its raw score. Both come from one pass of the pinned
model: a hook on the classifier head copies the pooled vector while the score is computed as `score_corpora.py`
computes it, so the score saved here is the score of the other runs.

Train holds every text of the manifests given, of both their splits: those of eval_v1 and eval_v2 have been
seen and may be used for training (plan §11, item 1). Texts are normalized first, as `detechum score` does.

Output, in --out (under data/external, which git ignores):

* features.f32: one row of 1,792 float32 numbers per text, little endian, in the order of index.jsonl.
* index.jsonl: one row per text with its SHA 256, raw score and whether it was cut at 512 tokens. No label.
* meta.json: the model, the layout of features.f32 and the manifests read.

An interrupted run continues from the rows already written. The pass reads each text once with the model, about
as long as the scoring of eval_v2, so run it when the machine is free:

    caffeinate -i .venv/bin/python eval/extract_features.py
"""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import torch

from corpora import load_all_v2
from detechum.models import GPTTRACE, ModelVerificationError, verify_model
from detechum.normalize import normalize
from detechum.scorers.gpttrace import GPTTraceScorer

BATCH = 8
DIM = 1792


def wanted_digests(manifest_dirs: list[Path]) -> list[str]:
    digests = set()
    for folder in manifest_dirs:
        for split in ("calib", "test"):
            digests |= {json.loads(line)["sha256"] for line in (folder / f"{split}.jsonl").read_text().splitlines()}
    return sorted(digests)


def resume(out: Path) -> int:
    """Rows already written, after cutting features.f32 back to the rows that index.jsonl names."""
    index, features = out / "index.jsonl", out / "features.f32"
    rows = len(index.read_text().splitlines()) if index.exists() else 0
    if features.exists():
        size = rows * DIM * 4
        if features.stat().st_size < size:
            raise SystemExit(f"{features} holds fewer rows than {index}; delete both and start again")
        with features.open("r+b") as fh:
            fh.truncate(size)
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--manifests", type=Path, nargs="+", default=[Path("eval/manifests"), Path("eval/manifests_v2")])
    ap.add_argument("--models", type=Path, default=Path("data/external/models"))
    ap.add_argument("--out", type=Path, default=Path("data/external/features/gpttrace_train"))
    ap.add_argument("--device", default="mps" if torch.backends.mps.is_available() else "cpu")
    ap.add_argument("--limit", type=int, default=None, help="extract only the first N texts (for a smoke test)")
    args = ap.parse_args()

    wanted = wanted_digests(args.manifests)[:args.limit]
    texts = {}
    for r in load_all_v2(args.data):
        texts.setdefault(hashlib.sha256(r["text"].encode("utf-8")).hexdigest(), r["text"])
    missing = set(wanted) - texts.keys()
    if missing:
        raise SystemExit(f"{len(missing)} manifest texts are not in {args.data}; rerun eval/fetch_data.py")

    args.out.mkdir(parents=True, exist_ok=True)
    done = resume(args.out)
    index = [json.loads(line) for line in (args.out / "index.jsonl").read_text().splitlines()] if done else []
    if [row["sha256"] for row in index] != wanted[:done]:
        raise SystemExit(f"{args.out} was written for other texts or another order; use a new --out")
    todo = wanted[done:]
    print(f"{done} texts already done, {len(todo)} to do", flush=True)
    if not todo:
        return

    try:
        folder = verify_model(GPTTRACE, args.models)
    except ModelVerificationError as exc:
        raise SystemExit(f"{exc}; rerun eval/fetch_models.py")
    scorer = GPTTraceScorer(folder, args.device, typography=False)
    pooled = []
    scorer.model.head.register_forward_pre_hook(lambda module, inputs: pooled.append(inputs[0].float().cpu()))
    (args.out / "meta.json").write_text(json.dumps({
        "model": GPTTRACE.record(), "scorer": scorer.name, "dim": DIM, "dtype": "float32, little endian",
        "feature": "mean of the last hidden states over the attention mask, the input of the classifier head",
        "manifests": [str(p) for p in args.manifests], "texts": len(wanted)}, indent=2) + "\n")

    with (args.out / "features.f32").open("ab") as feats, (args.out / "index.jsonl").open("a") as idx:
        for start in range(0, len(todo), BATCH):
            batch = todo[start:start + BATCH]
            cleaned = [normalize(texts[digest])[0] for digest in batch]
            pooled.clear()
            scores = scorer.score(cleaned, batch_size=BATCH)
            vectors = torch.cat(pooled).numpy()
            if vectors.shape != (len(batch), DIM):
                raise SystemExit(f"pooled vectors of shape {vectors.shape}, expected {(len(batch), DIM)}")
            feats.write(vectors.astype("<f4").tobytes())
            for digest, text, value in zip(batch, cleaned, scores):
                idx.write(json.dumps({"sha256": digest, "ai_score": value,
                                      "truncated": scorer.is_truncated(text)}) + "\n")
            feats.flush()
            idx.flush()
            if (start // BATCH) % 25 == 0:
                print(f"{start + len(batch)}/{len(todo)}", flush=True)
    print("done", flush=True)


def load_features(out: Path) -> tuple[list[dict], np.ndarray]:
    """The index rows and the feature matrix written by this script."""
    index = [json.loads(line) for line in (out / "index.jsonl").read_text().splitlines()]
    matrix = np.fromfile(out / "features.f32", dtype="<f4").reshape(-1, DIM)
    if len(matrix) != len(index):
        raise ValueError(f"{out}: {len(matrix)} feature rows for {len(index)} index rows")
    return index, matrix


if __name__ == "__main__":
    main()
