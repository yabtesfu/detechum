"""eval_plan_v6 (docs/evaluation/plan.md §14, item 3): AI essays in a learner's voice against TECCL calib.

The essays come from eval/generate_learner_ai_v6.py: Qwen 3.5 4B and Gemma 4 E4B, 300 each, in the voice of a
Chinese student, on the prompts, lengths and school levels of TECCL calib texts. Essays under 150 words (counted as
the manifests count them, after normalize) are left out. The script scores the rest with GPTTrace after normalize
with C1, as `detechum score` does, and resumes when stopped. It then compares them with the 2,474 TECCL calib texts
already scored for eval_plan_v5 (results/eval_v5/teccl/scores.jsonl):

  * AUROC, all and by generator and school level (human texts of the same school level);
  * score quantiles of the human texts and of each generator;
  * how often an AI essay scores above the TECCL text it was paired with;
  * verdicts under the eval_v5 calibration (shipped for student essays) and the eval_v4 one.

Calib only: no test text is read. The output holds scores, counts and rates, no text.

Usage (from ~/Projects/detechum):
    caffeinate -i taskpolicy -b .venv/bin/python eval/learner_calib_v6.py
"""

import argparse
import json
import statistics
import sys
from collections import Counter
from pathlib import Path

import torch

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import KIND, verdict  # noqa: E402
from corpora import teccl_ai  # noqa: E402
from run import auroc, rate  # noqa: E402
from detechum.cli import select_kind  # noqa: E402
from detechum.models import GPTTRACE, ModelVerificationError, verify_model  # noqa: E402
from detechum.normalize import normalize  # noqa: E402
from detechum.scorers.gpttrace import GPTTraceScorer  # noqa: E402

MIN_WORDS, BATCH = 150, 8
CALS = {"eval_v5": "results/eval_v5/calibration.json", "eval_v4": "results/eval_v4/calibration.json"}


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line) for line in Path(path).read_text().splitlines()}


def quantiles(xs: list) -> dict:
    q = statistics.quantiles(xs, n=20, method="inclusive")
    return {"p5": q[0], "p25": q[4], "p50": q[9], "p75": q[14], "p95": q[18]}


def score_missing(essays: list, out: Path, models: Path, device: str) -> None:
    done = load(out).keys() if out.exists() else set()
    todo = [e for e in essays if e["sha256"] not in done]
    print(f"{len(done)} essays already scored, {len(todo)} to score", flush=True)
    if not todo:
        return
    try:
        scorer = GPTTraceScorer(verify_model(GPTTRACE, models), device, typography=False)
    except ModelVerificationError as exc:
        raise SystemExit(f"{exc}; rerun eval/fetch_models.py")
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("a", encoding="utf-8", newline="\n") as fh:  # the same bytes on Windows as elsewhere
        for start in range(0, len(todo), BATCH):
            batch = todo[start:start + BATCH]
            cleaned = [e["clean"] for e in batch]
            for e, value in zip(batch, scorer.score(cleaned, batch_size=BATCH)):
                fh.write(json.dumps({"sha256": e["sha256"], "scorer": scorer.name, "ai_score": value,
                                     "truncated": scorer.is_truncated(e["clean"])}) + "\n")
            fh.flush()
            print(f"{start + len(batch)}/{len(todo)}", flush=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--models", type=Path, default=Path("data/external/models"))
    ap.add_argument("--device", default="mps" if torch.backends.mps.is_available() else "cpu")
    ap.add_argument("--out", type=Path, default=Path("results/eval_v6/learner_calib"))
    args = ap.parse_args()

    essays, short = [], Counter()
    for r in teccl_ai(args.data / "generated/teccl_calib_v6"):
        clean = normalize(r["text"])[0]
        words = len(clean.split())
        if words < MIN_WORDS:
            short[r["generator"]] += 1
            continue
        essays.append({"sha256": sha256(r["text"]), "clean": clean, "length_words": words,
                       "generator": r["generator"], "school": r["school"], "id": r["source_id"]})
    records = {json.loads(line)["id"]: json.loads(line)
               for folder in (args.data / "generated/teccl_calib_v6").iterdir() if folder.is_dir()
               for line in (folder / "records.jsonl").read_text().splitlines()}
    for e in essays:
        e["paired_sha256"] = records[e["id"]]["paired_sha256"]
    score_missing(essays, args.out / "scores.jsonl", args.models, args.device)

    ai_scores = load(args.out / "scores.jsonl")
    human = load("eval/manifests_v5/calib.jsonl")
    h_scores = load("results/eval_v5/teccl/scores.jsonl")
    assert human.keys() <= h_scores.keys(), "TECCL calib is not fully scored"
    cals = {name: select_kind(json.loads(Path(p).read_text()), KIND) for name, p in CALS.items()}

    for e in essays:
        e["score"] = ai_scores[e["sha256"]]["ai_score"]
        e["verdicts"] = {n: verdict(ai_scores[e["sha256"]], e["length_words"], c) for n, c in cals.items()}
    h_rows = [dict(m, score=h_scores[d]["ai_score"],
                   verdicts={n: verdict(h_scores[d], m["length_words"], c) for n, c in cals.items()})
              for d, m in human.items()]

    def side(rows: list) -> dict:
        return {"texts": len(rows), "quantiles": quantiles([r["score"] for r in rows]),
                "verdicts": {n: dict(Counter(r["verdicts"][n] for r in rows)) for n in cals},
                "likely_ai": {n: rate(sum(r["verdicts"][n] == LIKELY_AI for r in rows), len(rows)) for n in cals}}

    def separation(ai: list, hum: list) -> dict:
        return {"auroc": auroc([r["score"] for r in hum], [r["score"] for r in ai]), "ai": side(ai)}

    gens = sorted({e["generator"] for e in essays})
    paired = [e for e in essays if e["paired_sha256"] in human]
    report = {
        "essays_written": len(records), "under_150_words": dict(short), "essays_scored": len(essays),
        "truncated": sum(ai_scores[e["sha256"]]["truncated"] for e in essays),
        "teccl_calib": side(h_rows),
        "all": separation(essays, h_rows),
        "by_generator": {g: separation([e for e in essays if e["generator"] == g], h_rows) for g in gens},
        "by_school": {s: {"teccl_texts": sum(r["school"] == s for r in h_rows),
                          **separation([e for e in essays if e["school"] == s], [r for r in h_rows if r["school"] == s])}
                      for s in sorted({e["school"] for e in essays})},
        "ai_above_its_pair": {g: rate(sum(e["score"] > h_scores[e["paired_sha256"]]["ai_score"] for e in paired
                                          if e["generator"] == g), sum(e["generator"] == g for e in paired))
                              for g in gens},
    }
    p99 = statistics.quantiles([r["score"] for r in h_rows], n=100, method="inclusive")[98]
    report["teccl_p99"] = p99
    report["ai_above_teccl_p99"] = {g: rate(sum(e["score"] > p99 for e in essays if e["generator"] == g),
                                            sum(e["generator"] == g for e in essays)) for g in gens}
    (args.out.parent / "learner_calib.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: report[k] for k in ("essays_scored", "under_150_words", "truncated")}))
    print("AUROC all", round(report["all"]["auroc"], 4),
          {g: round(v["auroc"], 4) for g, v in report["by_generator"].items()})
    for g, v in report["by_generator"].items():
        print(g, {n: f"{x['k']}/{x['n']}" for n, x in v["ai"]["likely_ai"].items()})
    print("TECCL likely AI", {n: f"{x['k']}/{x['n']}" for n, x in report["teccl_calib"]["likely_ai"].items()})


if __name__ == "__main__":
    main()
