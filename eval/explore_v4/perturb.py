"""Exploratory, version 4 Phase 2, part B: small edits that remove no sentence.

Rules: results/explore_v4/rules_phase2.md.

Groups from band_stability.jsonl: collapse (human, stable_share < 0.5), stable human, and AI with score at
most 10.5. Each essay gets P0 unchanged, P1 one word deleted (x3), P2 two neighbouring words swapped (x3),
P3 two neighbouring sentences swapped (x3), P4 one sentence repeated (x3), P5 line breaks made spaces.

Prints one line per essay and resumes from the rows already written.

Usage (from ~/Projects/detechum):
    caffeinate -i taskpolicy -b .venv/bin/python <this file> <band_stability.jsonl> <output.jsonl>
"""
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import load_all_v2, load_all_v3  # noqa: E402
from detechum.explain import split_sentences  # noqa: E402
from detechum.models import GPTTRACE, verify_model  # noqa: E402
from detechum.normalize import normalize  # noqa: E402
from detechum.scorers.gpttrace import GPTTraceScorer  # noqa: E402

REPEATS = 3


def group(r):
    if r["label"] == "ai":
        return "ai" if r["score"] <= 10.5 else None
    return "collapse" if r["stable_share"] is not None and r["stable_share"] < 0.5 else "stable_human"


def edits(t, sha):
    words = [m.span() for m in re.finditer(r"\S+", t)]
    spans = split_sentences(t)
    out = {"P0": [t]}

    def rng(kind, k):
        return random.Random(f"{sha}/{kind}/{k}")

    out["P1"] = []
    for k in range(REPEATS):
        s, e = words[rng("P1", k).randrange(1, len(words))]
        out["P1"].append(t[:s] + t[e:].lstrip(" ") if t[e:e + 1] == " " else t[:s].rstrip(" ") + t[e:])
    out["P2"] = []
    for k in range(REPEATS):
        i = rng("P2", k).randrange(len(words) - 1)
        (s1, e1), (s2, e2) = words[i], words[i + 1]
        out["P2"].append(t[:s1] + t[s2:e2] + t[e1:s2] + t[s1:e1] + t[e2:])
    out["P3"], out["P4"] = [], []
    if len(spans) >= 2:
        for k in range(REPEATS):
            j = rng("P3", k).randrange(len(spans) - 1)
            (a1, b1), (a2, b2) = spans[j], spans[j + 1]
            out["P3"].append(t[:a1] + t[a2:b2] + t[b1:a2] + t[a1:b1] + t[b2:])
            a, b = spans[rng("P4", k).randrange(len(spans))]
            out["P4"].append(t[:b] + " " + t[a:b] + t[b:])
    out["P5"] = [re.sub(r"\s*\n\s*", " ", t).strip()]
    return out


def main():
    band, out = Path(sys.argv[1]), Path(sys.argv[2])
    picked = {}
    for line in band.read_text().splitlines():
        r = json.loads(line)
        if group(r):
            picked[r["sha"]] = r | {"group": group(r)}
    texts = {}
    for r in load_all_v2(Path("data/external")) + load_all_v3(Path("data/external")):
        d = sha256(r["text"])
        if d in picked and d not in texts:
            texts[d] = r["text"]
    todo = sorted(picked)
    done = {json.loads(line)["sha"] for line in out.read_text().splitlines()} if out.exists() else set()
    print(f"{len(todo)} essays, {len(done)} already done", flush=True)
    scorer = GPTTraceScorer(verify_model(GPTTRACE, Path("data/external/models")), "mps", typography=False)
    with out.open("a") as fh:
        for i, sha in enumerate(todo, start=1):
            if sha in done:
                continue
            r = picked[sha]
            ed = edits(normalize(texts[sha])[0], sha)
            flat = [v for vs in ed.values() for v in vs]
            scores = iter(float(s) for s in scorer.score(flat))
            res = {kind: [next(scores) for _ in vs] for kind, vs in ed.items()}
            fh.write(json.dumps({"sha": sha, "group": r["group"], "label": r["label"], "source": r["source"],
                                 "region": r["region"], "half": r["half"], "score": r["score"], **res}) + "\n")
            fh.flush()
            print(f"{i}/{len(todo)} {r['group']:12s} {r['source']}  P0 {res['P0'][0]:.2f} (saved {r['score']:.2f})",
                  flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
