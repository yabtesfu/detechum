"""AI essays in a learner's voice on TECCL calib prompts, for the calib look of eval_plan_v6 (plan §14, item 3).

Same models, instruction and settings as the fresh AI side of eval_plan_v5 (eval/generate_teccl_ai_v5.py), with
thinking off for both, but only the learner voice and only calib: each essay is paired with one TECCL calib text,
drawn with a fixed seed in proportion to school level, and takes its prompt, word count and school level. The
question is whether real learner essays and AI essays in a learner's voice on the same prompts are separated by
the score at all, before any change to the detector is designed. An essay under 150 words is kept and marked
dropped, never regenerated.

Essays go to data/external/generated/teccl_calib_v6/<generator>/, never to git. Resumes when stopped.

Usage (from ~/Projects/detechum, with Ollama running):
    .venv/bin/python eval/generate_learner_ai_v6.py --count
    caffeinate -i taskpolicy -b .venv/bin/python eval/generate_learner_ai_v6.py
"""

import argparse
import datetime
import hashlib
import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import teccl  # noqa: E402
from generate_teccl_ai_v5 import GENERATORS, LEARNER, MIN_WORDS, OPTIONS, SCHOOL, TOKENS_PER_WORD, call  # noqa: E402

SEED = 20261207
PER_GENERATOR = 300


def draw(rows: list, name: str) -> list:
    """PER_GENERATOR texts, allocated to school levels by largest remainder, drawn at random within each."""
    rng = random.Random(f"{SEED}/{name}")
    by = {s: sorted((r for r in rows if r["school"] == s), key=lambda r: r["sha256"])
          for s in sorted({r["school"] for r in rows})}
    quota = {s: PER_GENERATOR * len(g) / len(rows) for s, g in by.items()}
    alloc = {s: int(q) for s, q in quota.items()}
    for s in sorted(quota, key=lambda s: quota[s] - alloc[s], reverse=True)[:PER_GENERATOR - sum(alloc.values())]:
        alloc[s] += 1
    picked = [r for s, g in by.items() for r in rng.sample(g, alloc[s])]
    rng.shuffle(picked)
    return picked


def tasks(data: Path) -> list:
    calib = [json.loads(line) for line in Path("eval/manifests_v5/calib.jsonl").read_text().splitlines()]
    wanted = {r["sha256"] for r in calib}
    prompts = {sha256(r["text"]): r["prompt"] for r in teccl(data / "teccl") if sha256(r["text"]) in wanted}
    out = []
    for name in GENERATORS:
        for i, r in enumerate(draw(calib, name)):
            essay_id = f"{name}-calib-{i:03d}"
            out.append({"id": essay_id, "generator": name, "voice": "learner", "school": r["school"],
                        "target_words": r["length_words"], "paired_sha256": r["sha256"],
                        "prompt_key": r["prompt_key"],
                        "seed": int(hashlib.sha256(f"{SEED}/{essay_id}".encode()).hexdigest()[:8], 16),
                        "instruction": LEARNER.format(n=r["length_words"], prompt=prompts[r["sha256"]],
                                                      school=SCHOOL.get(r["school"], "student"))})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--count", action="store_true", help="print the plan of essays and stop")
    args = ap.parse_args()

    todo = tasks(args.data)
    root = args.data / "generated/teccl_calib_v6"
    done = set()
    for name in GENERATORS:
        rec = root / name / "records.jsonl"
        if rec.exists():
            done |= {json.loads(line)["id"] for line in rec.read_text().splitlines()}
    print(f"{len(todo)} essays planned, {len(done)} written", flush=True)
    if args.count:
        print(json.dumps({g: dict(Counter(t["school"] for t in todo if t["generator"] == g)) for g in GENERATORS}))
        return

    version = call("/api/version")["version"]
    installed = {m["name"]: m["digest"] for m in call("/api/tags")["models"]}
    for tag, digest, _ in GENERATORS.values():
        if installed.get(tag) != digest:
            raise SystemExit(f"{tag}: installed digest {installed.get(tag)} is not the pinned {digest}")

    for i, t in enumerate(todo, start=1):
        if t["id"] in done:
            continue
        tag, digest, think = GENERATORS[t["generator"]]
        body = {"model": tag, "prompt": t["instruction"], "stream": False, "think": think,
                "options": dict(OPTIONS, seed=t["seed"], num_predict=int(TOKENS_PER_WORD * t["target_words"]))}
        resp = call("/api/generate", body)
        text = resp["response"].strip()
        words = len(re.findall(r"\S+", text))
        folder = root / t["generator"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{t['id']}.txt").write_text(text + "\n", encoding="utf-8")
        row = {k: v for k, v in t.items() if k != "instruction"} | {
            "model": tag, "digest": digest, "ollama": version, "options": body["options"], "think": think,
            "words": words, "dropped": words < MIN_WORDS, "done_reason": resp.get("done_reason"),
            "written_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
        with (folder / "records.jsonl").open("a") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        print(f"{i}/{len(todo)}  {t['id']}  target {t['target_words']:4d}  words {words:4d}"
              f"{'  DROPPED' if row['dropped'] else ''}  {resp.get('done_reason')}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
