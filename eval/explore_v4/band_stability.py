"""Exploratory, version 4 Phase 1: stability of every borderline student essay (raw score 7.94 to 12).

Borderline essays: student essays of 150 words or more, human or AI (attacked texts left out), from all data
already seen (eval_v2 and eval_v3), whose raw GPTTrace score is above 7.94 (the M1 threshold of eval_v3) and
at most 12. Each gets the share of its leave one sentence out variants still above 7.94.

Before any result is read, every essay is put in a discovery or a confirmation half by its group, from a
hash of the group key with a fixed salt, so that both essays of one writer and all essays of one prompt stay
in one half. The analysis is first done on the discovery half only.

Prints one line per essay and resumes from the rows already written.

Usage (from ~/Projects/detechum):
    caffeinate -i taskpolicy -b .venv/bin/python <this file> <output.jsonl>
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import load_all_v2, load_all_v3  # noqa: E402
from detechum.explain import sentence_contributions  # noqa: E402
from detechum.models import GPTTRACE, verify_model  # noqa: E402
from detechum.normalize import normalize  # noqa: E402
from detechum.scorers.gpttrace import GPTTraceScorer  # noqa: E402

LOW, HIGH = 7.94, 12.0
SALT = "detechum/v4/phase1/halves"


def half(group_key: str) -> str:
    return "discovery" if hashlib.sha256(f"{SALT}/{group_key}".encode()).digest()[0] % 2 == 0 else "confirmation"


def main():
    out = Path(sys.argv[1])
    scores = {}
    for f in ("results/eval_v2/scores.jsonl", "results/eval_v3/scores.jsonl"):
        for line in open(f):
            r = json.loads(line)
            scores[r["sha256"]] = r["ai_score"]
    todo, seen = [], set()
    for r in load_all_v2(Path("data/external")) + load_all_v3(Path("data/external")):
        d = sha256(r["text"])
        if (d in seen or d not in scores or r["domain"] != "student_essay" or r["label"] not in ("human", "ai")
                or "attacked" in r["flags"] or len(r["text"].split()) < 150 or not LOW < scores[d] <= HIGH):
            continue
        seen.add(d)
        todo.append(r | {"sha": d, "score": scores[d]})
    todo.sort(key=lambda r: r["sha"])
    done = {json.loads(line)["sha"] for line in out.read_text().splitlines()} if out.exists() else set()
    print(f"{len(todo)} borderline essays, {len(done)} already done", flush=True)
    scorer = GPTTraceScorer(verify_model(GPTTRACE, Path("data/external/models")), "mps", typography=False)
    with out.open("a") as fh:
        for i, r in enumerate(todo, start=1):
            if r["sha"] in done:
                continue
            cs = sentence_contributions(normalize(r["text"])[0], scorer, r["score"])
            share = sum(c.score_without > LOW for c in cs) / len(cs) if cs else None
            fh.write(json.dumps({
                "sha": r["sha"], "label": r["label"], "source": r["source"], "region": r.get("region"),
                "author_group": r.get("author_group"), "generator": r.get("generator"),
                "half": half(r["group_key"]), "score": r["score"], "n_variants": len(cs), "stable_share": share,
                "min_variant": min((c.score_without for c in cs), default=None),
                "median_variant": sorted(c.score_without for c in cs)[len(cs) // 2] if cs else None}) + "\n")
            fh.flush()
            print(f"{i}/{len(todo)} {r['label']:5s} {r['source']}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
