"""Version 4 Phase 1 comparison, as fixed in results/explore_v4/rules_phase1.md.

Usage: python phase1_compare.py band_stability.jsonl discovery
       python phase1_compare.py band_stability.jsonl confirmation <T threshold from discovery>
Essays with no leave one out variant (stable_share None) keep their label under rule S.
"""
import json
import sys
from collections import defaultdict

import numpy as np
from scipy.optimize import minimize
from scipy.stats import beta

CUT = 0.5
BANDS = [(7.94, 9.0), (9.0, 10.5), (10.5, 12.0)]


def ci(k, n):
    lo = beta.ppf(0.025, k, n - k + 1) if k else 0.0
    hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return f"{k}/{n} ({100*lo:.0f} to {100*hi:.0f}%)"


def group(r):
    if r["label"] == "ai":
        return f"ai/{r['source']}"
    g = f"human/{r['source']}/{r['author_group']}"
    return g + ("/CHN" if r["region"] == "CHN" else "")


def s_removes(r):
    return r["stable_share"] is not None and r["stable_share"] < CUT


def report(rows, name, removes):
    hum = [r for r in rows if r["label"] == "human"]
    ai = [r for r in rows if r["label"] == "ai"]
    hr = sum(map(removes, hum))
    ak = sum(not removes(r) for r in ai)
    print(f"  {name}: humans removed {ci(hr, len(hum))}, AI kept {ci(ak, len(ai))}")
    by = defaultdict(list)
    for r in rows:
        by[group(r)].append(r)
    for g in sorted(by):
        rs = by[g]
        k = sum(map(removes, rs)) if g.startswith("human") else sum(not removes(r) for r in rs)
        print(f"      {g:32s} {'removed' if g.startswith('human') else 'kept':7s} {ci(k, len(rs))}")
    return hr, ak


def fit(X, y):
    X = np.column_stack([np.ones(len(X)), X])
    mu, sd = X[:, 1:].mean(0), X[:, 1:].std(0)
    Z = X.copy()
    Z[:, 1:] = (X[:, 1:] - mu) / sd

    def nll(w):
        z = Z @ w
        return np.sum(np.logaddexp(0, z) - y * z) + 1e-3 * w[1:] @ w[1:]
    w = minimize(nll, np.zeros(Z.shape[1]), method="BFGS").x
    return lambda Xn: 1 / (1 + np.exp(-(np.column_stack([np.ones(len(Xn)), (Xn - mu) / sd]) @ w)))


def auroc(p, y):
    pos, neg = p[y == 1], p[y == 0]
    return np.mean([(a > b) + 0.5 * (a == b) for a in pos for b in neg])


def main():
    rows = [json.loads(line) for line in open(sys.argv[1])]
    half = sys.argv[2]
    data = [r for r in rows if r["half"] == half]
    print(f"== {half}: {sum(r['label']=='human' for r in data)} human, {sum(r['label']=='ai' for r in data)} AI")

    hs, as_ = report(data, "Rule S (stable_share < 0.5)", s_removes)

    scores = sorted({r["score"] for r in data})
    if half == "discovery":
        t = next(s for s in scores
                 if sum(r["label"] == "human" and r["score"] <= s for r in data) >= hs)
    else:
        t = float(sys.argv[3])
    print(f"  Rule T threshold {t:.4f}")
    report(data, f"Rule T (score <= {t:.2f} removed)", lambda r: r["score"] <= t)

    # other direction: highest threshold that still keeps as many AI as S keeps
    t2 = max(s for s in [7.94] + scores if sum(r["label"] == "ai" and r["score"] > s for r in data) >= as_)
    h2 = sum(r["label"] == "human" and r["score"] <= t2 for r in data)
    nh = sum(r["label"] == "human" for r in data)
    print(f"  Other direction: threshold {t2:.4f} keeps as many AI as S, removes humans {ci(h2, nh)}")

    print("  Median variant score by band (human vs AI):")
    for lo, hi in BANDS:
        for lab in ("human", "ai"):
            v = [r["median_variant"] for r in data
                 if r["label"] == lab and lo < r["score"] <= hi and r["median_variant"] is not None]
            sh = [r["stable_share"] for r in data
                  if r["label"] == lab and lo < r["score"] <= hi and r["stable_share"] is not None]
            if v:
                print(f"      {lo:5.2f} to {hi:5.2f} {lab:5s} n={len(v):3d} median of median_variant "
                      f"{np.median(v):6.2f}  IQR {np.percentile(v,25):6.2f} to {np.percentile(v,75):6.2f}  "
                      f"stable(>=0.5) {sum(s >= CUT for s in sh)}/{len(sh)}")
            else:
                print(f"      {lo:5.2f} to {hi:5.2f} {lab:5s} n=  0")
    return t


if __name__ == "__main__":
    main()
