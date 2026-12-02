"""Fit the detector head of eval_plan_v3 on the train split (docs/evaluation/plan.md §11, item 2).

The head is a logistic regression with an L2 penalty on the features of `extract_features.py`: GPTTrace's
pooled last hidden states and its raw score, each standardized. Its log odds are the new raw score.

The rules below were written before any result of the head was seen:

* Texts: every text of train with at least the minimum length of the verdict rules (150 words). The positive
  class is every text not written by a person alone, attacked and AI edited texts included.
* Weights: the two classes carry the same total weight. Within the human class, each text of a nonnative
  writer weighs `w_nonnative` times as much as the others.
* Settings: the penalty and `w_nonnative` are chosen from GRID by cross validation over five folds of
  groups, so that no group is in a training fold and its held out fold. Every text gets the score of the
  fold model that did not see it.
* Choice: on student essays of at least 150 words, at the threshold that flags 1% of the human essays
  (held out scores, all folds together), the setting with the highest true positive rate on AI essays that
  are not attacked is chosen among those whose flag rate on human essays of nonnative writers is not above
  that of GPTTrace alone at its own such threshold. Ties go to the larger penalty. If no setting qualifies,
  no head is written and eval_plan_v3 uses GPTTrace alone.
* The chosen setting is then fitted on all of train.

This is a choice of settings on texts that have been seen. Whether the head is adopted is decided by the rule
of plan §11, item 3, on the new calib split, not here.

Output, in --out: cv.json (every setting, GPTTrace alone and the choice) and, if a setting qualifies,
head.json (the standardization, the weights, the setting and the identity of the features).

Usage: .venv/bin/python eval/train_head.py
"""

import argparse
import json
import random
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from detechum.stats import threshold_for_fpr
from extract_features import load_features
from run import SEED, git_commit, rate

MIN_WORDS = 150
KIND = "student_essay"
FOLDS = 5
TARGET_FPR = 0.01
GRID = [{"penalty": p, "w_nonnative": w} for w in (1, 2, 4) for p in (1e-4, 1e-3, 1e-2, 1e-1, 1.0)]


def load_train(manifest_dirs: list[Path], features: Path) -> tuple[list[dict], np.ndarray]:
    """The rows of train that are long enough, with their manifest fields and raw score, and their features."""
    meta = {}
    for folder in manifest_dirs:
        for split in ("calib", "test"):
            for line in (folder / f"{split}.jsonl").read_text().splitlines():
                r = json.loads(line)
                meta.setdefault(r["sha256"], r)
    index, matrix = load_features(features)
    keep = [i for i, row in enumerate(index) if meta[row["sha256"]]["length_words"] >= MIN_WORDS]
    rows = [meta[index[i]["sha256"]] | {"ai_score": index[i]["ai_score"]} for i in keep]
    x = np.column_stack([matrix[keep].astype(np.float64), [r["ai_score"] for r in rows]])
    return rows, x


def sample_weights(rows: list[dict], w_nonnative: float) -> np.ndarray:
    human = np.array([r["label"] == "human" for r in rows])
    w = np.where(human & np.array([r["author_group"] == "nonnative" for r in rows]), w_nonnative, 1.0)
    w[human] /= w[human].sum()
    w[~human] /= w[~human].sum()
    return w / 2


def fit(x: np.ndarray, y: np.ndarray, w: np.ndarray, penalty: float, start: np.ndarray | None = None) -> dict:
    """Weighted logistic regression with an L2 penalty on standardized features; the intercept is not penalized.

    The loss is the weighted mean log loss (the weights sum to 1) plus penalty / 2 times the squared norm."""
    mean, sd = x.mean(axis=0), x.std(axis=0)
    sd[sd == 0] = 1.0
    z = (x - mean) / sd

    def loss(b):
        m = b[0] + z @ b[1:]
        value = w @ (np.logaddexp(0, m) - y * m) + penalty / 2 * b[1:] @ b[1:]
        g = w * (1 / (1 + np.exp(-m)) - y)
        return value, np.concatenate([[g.sum()], z.T @ g + penalty * b[1:]])

    result = minimize(loss, np.zeros(z.shape[1] + 1) if start is None else start, jac=True, method="L-BFGS-B",
                      options={"maxiter": 2000})
    if not result.success:
        raise RuntimeError(f"the fit did not converge: {result.message}")
    return {"mean": mean, "sd": sd, "weights": result.x}


def log_odds(model: dict, x: np.ndarray) -> np.ndarray:
    return model["weights"][0] + ((x - model["mean"]) / model["sd"]) @ model["weights"][1:]


def folds_of(rows: list[dict]) -> np.ndarray:
    keys = sorted({r["group_key"] for r in rows})
    random.Random(f"{SEED}/head_folds").shuffle(keys)
    fold = {k: i % FOLDS for i, k in enumerate(keys)}
    return np.array([fold[r["group_key"]] for r in rows])


def measure(rows: list[dict], scores: np.ndarray) -> dict:
    """True positive rate and flag rates of human essays at the threshold that flags 1% of human essays."""
    essay = [i for i, r in enumerate(rows) if r["domain"] == KIND]
    human = [i for i in essay if rows[i]["label"] == "human"]
    ai = [i for i in essay if rows[i]["label"] == "ai" and "attacked" not in rows[i]["flags"]]
    threshold = threshold_for_fpr(scores[human], TARGET_FPR)

    def flagged(idx):
        return rate(int((scores[idx] > threshold).sum()), len(idx))

    by_group = {g: flagged([i for i in human if rows[i]["author_group"] == g]) for g in ("nonnative", "native", "unknown")}
    sources = sorted({rows[i]["source"] for i in human})
    return {"threshold": threshold, "tpr": flagged(ai), "fpr_human": flagged(human), "fpr_by_writer": by_group,
            "fpr_by_source": {s: flagged([i for i in human if rows[i]["source"] == s]) for s in sources}}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--manifests", type=Path, nargs="+", default=[Path("eval/manifests"), Path("eval/manifests_v2")])
    ap.add_argument("--features", type=Path, default=Path("data/external/features/gpttrace_train"))
    ap.add_argument("--out", type=Path, default=Path("results/head_v3"))
    args = ap.parse_args()

    rows, x = load_train(args.manifests, args.features)
    y = np.array([r["label"] != "human" for r in rows], dtype=float)
    fold = folds_of(rows)
    baseline = measure(rows, x[:, -1])
    print(f"{len(rows)} texts, {len(set(r['group_key'] for r in rows))} groups; GPTTrace alone: "
          f"TPR {baseline['tpr']['rate']:.3f}, nonnative {baseline['fpr_by_writer']['nonnative']['rate']:.4f}",
          flush=True)

    results = []
    for setting in GRID:
        held = np.empty(len(rows))
        for k in range(FOLDS):
            train = fold != k
            w = sample_weights([r for r, t in zip(rows, train) if t], setting["w_nonnative"])
            model = fit(x[train], y[train], w, setting["penalty"])
            held[~train] = log_odds(model, x[~train])
        m = measure(rows, held)
        ok = m["fpr_by_writer"]["nonnative"]["k"] / m["fpr_by_writer"]["nonnative"]["n"] <= \
            baseline["fpr_by_writer"]["nonnative"]["k"] / baseline["fpr_by_writer"]["nonnative"]["n"]
        results.append(setting | {"qualifies": ok, **m})
        print(f"{setting}: TPR {m['tpr']['rate']:.3f}, nonnative {m['fpr_by_writer']['nonnative']['rate']:.4f}"
              f"{'' if ok else ' (does not qualify)'}", flush=True)

    qualified = [r for r in results if r["qualifies"]]
    chosen = max(qualified, key=lambda r: (r["tpr"]["k"] / r["tpr"]["n"], r["penalty"])) if qualified else None
    args.out.mkdir(parents=True, exist_ok=True)
    record = {"git_commit": git_commit(), "features": json.loads((args.features / "meta.json").read_text()),
              "texts": len(rows), "folds": FOLDS, "gpttrace_alone": baseline, "settings": results,
              "chosen": None if chosen is None else {k: chosen[k] for k in ("penalty", "w_nonnative")}}
    (args.out / "cv.json").write_text(json.dumps(record, indent=2) + "\n")
    if chosen is None:
        print("no setting qualifies; no head is written", flush=True)
        return
    w = sample_weights(rows, chosen["w_nonnative"])
    model = fit(x, y, w, chosen["penalty"])
    (args.out / "head.json").write_text(json.dumps({
        "setting": record["chosen"], "features": record["features"], "inputs": "pooled vector (1,792) then raw score",
        "mean": model["mean"].tolist(), "sd": model["sd"].tolist(), "weights": model["weights"].tolist()}) + "\n")
    print(f"chosen {record['chosen']}; head written to {args.out / 'head.json'}", flush=True)


if __name__ == "__main__":
    main()
