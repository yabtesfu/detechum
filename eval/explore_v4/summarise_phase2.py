"""Print every number of results/explore_v4/report.md for Phase 2. Needs no model.

Part A needs the ICNALE files in data/external/icnale (not distributed) and the saved scores of eval_v3.
Parts B and C read only the files in results/explore_v4.

Usage (from ~/Projects/detechum): .venv/bin/python eval/explore_v4/summarise_phase2.py
"""
import json
import sys
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.stats import beta, fisher_exact

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import icnale  # noqa: E402

M1 = 7.94
OUT = Path("results/explore_v4")
OTHER_EFL = {"IDN", "JPN", "KOR", "THA", "TWN"}


def ci(k, n):
    lo = beta.ppf(0.025, k, n - k + 1) if k else 0.0
    hi = beta.ppf(0.975, k + 1, n - k) if k < n else 1.0
    return f"{k}/{n} ({100 * lo:.1f} to {100 * hi:.1f}%)"


def part_a():
    scores = {}
    for line in open("results/eval_v3/scores.jsonl"):
        r = json.loads(line)
        scores[r["sha256"]] = r["ai_score"]
    rows = []
    for r in icnale(Path("data/external/icnale")):
        d = sha256(r["text"])
        if d in scores and len(r["text"].split()) >= 150:
            # the scores were made before outer whitespace was stripped, so the raw first character counts
            visible = "".join(c for c in r["text"] if unicodedata.category(c) != "Cf")
            rows.append({"region": r["region"], "level": r["level"], "topic": r["topic"], "sha": d,
                         "lead": visible[:1].isspace(), "flag": scores[d] > M1})
    print(f"== Part A: {len(rows)} ICNALE essays, share above {M1}")
    for name, key, sub in (("region", lambda r: r["region"], rows),
                           ("level", lambda r: r["level"], rows),
                           ("topic", lambda r: r["topic"], rows),
                           ("CHN or other EFL, by level", lambda r: (r["region"] == "CHN", r["level"]),
                            [r for r in rows if r["region"] == "CHN" or r["region"] in OTHER_EFL]),
                           ("region, by leading space", lambda r: (r["region"], r["lead"]), rows)):
        print(f"  by {name}")
        groups = defaultdict(list)
        for r in sub:
            groups[key(r)].append(r["flag"])
        for k in sorted(groups):
            print(f"    {str(k):28s} {ci(sum(groups[k]), len(groups[k]))}")
    a = [sum(r["flag"] for r in rows if r["lead"]), sum(not r["flag"] for r in rows if r["lead"])]
    b = [sum(r["flag"] for r in rows if not r["lead"]), sum(not r["flag"] for r in rows if not r["lead"])]
    print(f"  leading space {ci(a[0], sum(a))}, none {ci(b[0], sum(b))}, "
          f"one sided Fisher p {fisher_exact([a, b], alternative='greater')[1]:.1e}")
    lead = {r["sha"]: (r["region"], r["lead"]) for r in rows}
    flagged = [json.loads(line) for line in open("results/eval_v3/predictions.jsonl")]
    flagged = [p for p in flagged if p["sha256"] in lead and p["verdict"].startswith("Likely AI")]
    print(f"  eval_v3 test, human essays labelled AI: {len(flagged)}, with a leading space "
          f"{sum(lead[p['sha256']][1] for p in flagged)}: {Counter(lead[p['sha256']] for p in flagged)}")
    writers = defaultdict(list)
    for r in icnale(Path("data/external/icnale")):
        d = sha256(r["text"])
        if r["region"] == "CHN" and d in scores and len(r["text"].split()) >= 150:
            writers[r["group_key"]].append(scores[d] > M1)
    n2 = sum(len(v) == 2 for v in writers.values())
    p = sum(map(sum, writers.values())) / sum(map(len, writers.values()))
    print(f"  CHN writers with both essays above {M1}: {sum(len(v) == 2 and all(v) for v in writers.values())} "
          f"(about {n2 * p * p:.1f} expected if independent)")


def part_b():
    rows = [json.loads(line) for line in open(OUT / "perturb.jsonl")]
    print(f"== Part B: {len(rows)} essays {dict(Counter(r['group'] for r in rows))}")
    print(f"  P0 largest difference from the saved score: {max(abs(r['P0'][0] - r['score']) for r in rows):.1e}")
    for edit in ("P1", "P2", "P3", "P4", "P5"):
        for g in ("collapse", "stable_human", "ai"):
            v = [(s, s - r["score"]) for r in rows if r["group"] == g for s in r[edit]]
            print(f"  {edit} {g:12s} above {M1}: {sum(s > M1 for s, _ in v)}/{len(v)}  "
                  f"median change {np.median([d for _, d in v]):6.2f}")


def part_c():
    rows = [json.loads(line) for line in open(OUT / "leading_space.jsonl")]
    print(f"== Part C: {len(rows)} texts {dict(Counter(r['pool'] for r in rows))}")
    for pool in ("icnale_lead", "icnale_none", "other_human", "ai"):
        rs = [r for r in rows if r["pool"] == pool]
        for way in ("space_before", "newline_before", "space_after"):
            d = [r[way] - r["stripped"] for r in rs]
            print(f"  {pool:12s} {way:15s} median change {np.median(d):6.2f}  crosses {M1} upward "
                  f"{sum(r[way] > M1 >= r['stripped'] for r in rs)}/{len(rs)}")
        print(f"  {pool:12s} above {M1}: stripped {sum(r['stripped'] > M1 for r in rs)}, "
              f"space before {sum(r['space_before'] > M1 for r in rs)}")
    by = defaultdict(list)
    for r in rows:
        by[("AI" if r["pool"] == "ai" else "human", r["source"])].append(r["space_before"] - r["stripped"])
    print("  median change from one space before, by source")
    for k in sorted(by):
        print(f"    {k[0]:5s} {k[1]:14s} n={len(by[k]):3d}  {np.median(by[k]):6.2f}")


if __name__ == "__main__":
    part_a()
    part_b()
    part_c()
