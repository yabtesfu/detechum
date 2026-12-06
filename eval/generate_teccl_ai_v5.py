"""Fresh AI essays for the test of eval_plan_v5 (docs/evaluation/plan.md §13, item 4, approved 6 Dec 2026).

Two local models write 450 essays each through Ollama: Qwen 3.5 4B and Gemma 4 E4B, pinned by digest. Each essay
is paired with one TECCL test text, drawn with a fixed seed in proportion to school level: it takes that text's
prompt, its word count as the target and its school level. Half the essays use the plain instruction, half the
learner voice. Settings: temperature 0.8, top p 0.95, one seed per essay, a token budget of 2.5 times the
target. An essay under 150 words is kept on disk and marked dropped; it is never regenerated.

This reads only the prompts, lengths and school levels of test texts, never a score. Essays go to
data/external/generated/teccl_v5/<generator>/ with one row each in records.jsonl; nothing goes to git.
A run that is stopped continues with the essays that are missing.

Usage (from ~/Projects/detechum, with Ollama running):
    .venv/bin/python eval/generate_teccl_ai_v5.py --count
    caffeinate -i taskpolicy -b .venv/bin/python eval/generate_teccl_ai_v5.py
"""

import argparse
import datetime
import hashlib
import json
import random
import re
import sys
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from corpora import teccl  # noqa: E402

SEED = 20261206
PER_GENERATOR = 450
MIN_WORDS = 150
OPTIONS = {"temperature": 0.8, "top_p": 0.95}
TOKENS_PER_WORD = 2.5
OLLAMA = "http://localhost:11434"
# generator name: (Ollama tag, pinned digest, think flag sent to Ollama, or None when the model has no thinking)
GENERATORS = {
    "qwen3.5-4b": ("qwen3.5:4b", "7f3251fa6878a78a606bcb3c074283306e5ad2ea411a7774a9dd98a4bc7f2d13", False),
    "gemma4-e4b-it-qat": ("gemma4:e4b-it-qat", "ee665637121887cf3befff38abbb1be4ee117c7db867d97a67e29049ecd7e15f", False),
}
SCHOOL = {"university": "university student", "secondary": "secondary school student"}  # others: "student"
PLAIN = "Write an English essay of about {n} words on this topic: {prompt}"
LEARNER = ("You are a Chinese {school} learning English. Write an English essay of about {n} words on this topic: "
           "{prompt}. Write it the way such a student would.")


def call(path: str, body: dict | None = None) -> dict:
    req = urllib.request.Request(OLLAMA + path, data=json.dumps(body).encode() if body else None,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=900) as resp:
        return json.loads(resp.read())


def draw(test: list, name: str) -> list:
    """PER_GENERATOR test texts, allocated to school levels by largest remainder, drawn at random within each."""
    rng = random.Random(f"{SEED}/{name}")
    by = {s: sorted((r for r in test if r["school"] == s), key=lambda r: r["sha256"])
          for s in sorted({r["school"] for r in test})}
    quota = {s: PER_GENERATOR * len(g) / len(test) for s, g in by.items()}
    alloc = {s: int(q) for s, q in quota.items()}
    for s in sorted(quota, key=lambda s: quota[s] - alloc[s], reverse=True)[:PER_GENERATOR - sum(alloc.values())]:
        alloc[s] += 1
    picked = [r for s, g in by.items() for r in rng.sample(g, alloc[s])]
    rng.shuffle(picked)
    return picked


def tasks(data: Path) -> list:
    rows = [json.loads(line) for line in Path("eval/manifests_v5/test.jsonl").read_text().splitlines()]
    test = [r for r in rows if r["source"] == "teccl" and r["label"] == "human"]
    prompts = {}
    wanted = {r["sha256"] for r in test}
    for r in teccl(data / "teccl"):
        d = sha256(r["text"])
        if d in wanted:
            prompts[d] = r["prompt"]
    out = []
    for name in GENERATORS:
        for i, r in enumerate(draw(test, name)):
            voice = "plain" if i % 2 == 0 else "learner"
            n = r["length_words"]
            template = PLAIN if voice == "plain" else LEARNER
            essay_id = f"{name}-{i:03d}"
            out.append({"id": essay_id, "generator": name, "voice": voice, "school": r["school"], "target_words": n,
                        "paired_sha256": r["sha256"], "prompt_key": r["prompt_key"],
                        "seed": int(hashlib.sha256(f"{SEED}/{essay_id}".encode()).hexdigest()[:8], 16),
                        "instruction": template.format(n=n, prompt=prompts[r["sha256"]],
                                                       school=SCHOOL.get(r["school"], "student"))})
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--count", action="store_true", help="print the plan of essays and stop")
    args = ap.parse_args()

    todo = tasks(args.data)
    root = args.data / "generated/teccl_v5"
    done = {}
    for name in GENERATORS:
        rec = root / name / "records.jsonl"
        if rec.exists():
            done.update({json.loads(line)["id"]: json.loads(line) for line in rec.read_text().splitlines()})
    print(f"{len(todo)} essays planned, {len(done)} written", flush=True)
    if args.count:
        print(json.dumps({g: dict(Counter(f"{t['school']}/{t['voice']}" for t in todo if t["generator"] == g))
                          for g in GENERATORS}, indent=1))
        return

    version = call("/api/version")["version"]
    installed = {m["name"]: m["digest"] for m in call("/api/tags")["models"]}
    for name, (tag, digest, _) in GENERATORS.items():
        if installed.get(tag) != digest:
            raise SystemExit(f"{tag}: installed digest {installed.get(tag)} is not the pinned {digest}")

    for i, t in enumerate(todo, start=1):
        if t["id"] in done:
            continue
        tag, digest, think = GENERATORS[t["generator"]]
        body = {"model": tag, "prompt": t["instruction"], "stream": False,
                "options": dict(OPTIONS, seed=t["seed"], num_predict=int(TOKENS_PER_WORD * t["target_words"]))}
        if think is not None:
            body["think"] = think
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
        print(f"{i}/{len(todo)}  {t['id']}  {t['voice']:7s} target {t['target_words']:4d}  words {words:4d}"
              f"{'  DROPPED' if row['dropped'] else ''}", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
