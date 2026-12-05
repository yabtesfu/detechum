"""Exploratory, version 4 Phase 2, part C: does one leading space raise GPTTrace scores in general?

Texts (student essays of 150 words or more, already scored): every ICNALE essay that starts with a space,
150 ICNALE essays without one, 100 other human essays, 100 AI essays, drawn with a fixed seed. Each is
stripped, then scored stripped, with a space before, with a line break before and with a space after.

Prints one line per text and resumes from the rows already written.

Usage (from ~/Projects/detechum):
    caffeinate -i taskpolicy -b .venv/bin/python <this file> <output.jsonl>
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import load_all_v2, load_all_v3  # noqa: E402
from detechum.models import GPTTRACE, verify_model  # noqa: E402
from detechum.normalize import normalize  # noqa: E402
from detechum.scorers.gpttrace import GPTTraceScorer  # noqa: E402

SEED = "detechum/v4/phase2/leading_space"
WAYS = {"stripped": "{}", "space_before": " {}", "newline_before": "\n{}", "space_after": "{} "}


def main():
    out = Path(sys.argv[1])
    scores = {}
    for f in ("results/eval_v2/scores.jsonl", "results/eval_v3/scores.jsonl"):
        for line in open(f):
            r = json.loads(line)
            scores[r["sha256"]] = r["ai_score"]
    pools, seen = {"icnale_lead": [], "icnale_none": [], "other_human": [], "ai": []}, set()
    for r in load_all_v2(Path("data/external")) + load_all_v3(Path("data/external")):
        d = sha256(r["text"])
        if (d in seen or d not in scores or r["domain"] != "student_essay" or r["label"] not in ("human", "ai")
                or "attacked" in r["flags"] or len(r["text"].split()) < 150):
            continue
        seen.add(d)
        t = normalize(r["text"])[0]
        if r["label"] == "ai":
            pool = "ai"
        elif r["source"] == "icnale":
            pool = "icnale_lead" if t[:1].isspace() else "icnale_none"
        else:
            pool = "other_human"
        pools[pool].append(r | {"sha": d, "clean": t, "score": scores[d]})
    sizes = {"icnale_lead": None, "icnale_none": 150, "other_human": 100, "ai": 100}
    todo = []
    for name, rows in pools.items():
        rows.sort(key=lambda r: r["sha"])
        if sizes[name] is not None:
            rows = random.Random(f"{SEED}/{name}").sample(rows, sizes[name])
        todo += [r | {"pool": name} for r in rows]
    done = {json.loads(line)["sha"] for line in out.read_text().splitlines()} if out.exists() else set()
    print(f"{len(todo)} texts, {len(done)} already done", flush=True)
    scorer = GPTTraceScorer(verify_model(GPTTRACE, Path("data/external/models")), "mps", typography=False)
    with out.open("a") as fh:
        for i, r in enumerate(todo, start=1):
            if r["sha"] in done:
                continue
            base = r["clean"].strip()
            res = dict(zip(WAYS, (float(s) for s in scorer.score([w.format(base) for w in WAYS.values()]))))
            fh.write(json.dumps({"sha": r["sha"], "pool": r["pool"], "source": r["source"], "region": r.get("region"),
                                 "saved": r["score"], **res}) + "\n")
            fh.flush()
            print(f"{i}/{len(todo)} {r['pool']:12s} stripped {res['stripped']:6.2f}  space before "
                  f"{res['space_before']:6.2f}", flush=True)
    print("done", flush=True)


if __name__ == "__main__":
    main()
