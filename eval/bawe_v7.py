"""eval_plan_v7 (docs/evaluation/plan.md §15): BAWE learner gate and AI essays of unseen generator families.

The gates apply to GPTTrace v8s 1B, normalize with C1, `--kind student_essay`, with the calibration refitted on
current calib scores (results/eval_v7/calibration.json, eval/refit_v7.py, plan §15 item 12). The shipped file of
eval_v5 and the calibration of eval_v4 are reported beside it, on the same scores.

Human texts: BAWE assignments (eval/corpora.py `bawe`) of one author, with a known first language and 150 words or
more, by students none of whose texts is in GEDE. GEDE holds 439 BAWE assignments, found here again by 12 word
windows; every text of their 242 students is left out of test and forms the dry run instead.

AI texts: assignments written by three local models on the title, module, discipline, level and genre of
non-native texts drawn with a fixed seed, in a plain voice and in the voice of a student of the same first
language. Phi 4 mini and Granite 4 micro are families no Detechum evaluation has used; Qwen 3.5 4B, used in
eval_v5 and eval_v6, writes on the same prompts as the reference.

Steps:
  select    manifests of human texts (eval/manifests_v7/) and the prompts (data/external/bawe_v7/, titles stay there)
  generate  AI essays through Ollama, resuming when stopped (data/external/generated/bawe_v7/)
  screen    inclusion rules for the AI essays, reading no score, and their manifest (eval/manifests_v7/ai_<set>.jsonl)
  score     GPTTrace scores, resuming when stopped (results/eval_v7/<set>/scores.jsonl)
  check     verdicts, gates (test only) and the report (results/eval_v7/<set>/checks.json)
`--set dry` holds the GEDE students' texts and 10 prompts from their titles. `--set test` is scored and checked once,
after the tag eval_plan_v7, with the files frozen in FROZEN.

Usage (from ~/Projects/detechum, with Ollama running for generate):
    .venv/bin/python eval/bawe_v7.py select
    caffeinate -i taskpolicy -b .venv/bin/python eval/bawe_v7.py generate --set dry
    .venv/bin/python eval/bawe_v7.py screen --set dry
    caffeinate -i taskpolicy -b .venv/bin/python eval/bawe_v7.py score --set dry
    .venv/bin/python eval/bawe_v7.py check --set dry
then generate and screen with `--set test`; score and check of test only after the tag.
"""

import argparse
import datetime
import hashlib
import json
import math
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scipy.stats import beta

sys.path.insert(0, "eval")
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import KIND, verdict  # noqa: E402
from corpora import bawe, gede  # noqa: E402
from generate_teccl_ai_v5 import GENERATORS as V5_GENERATORS, OPTIONS, TOKENS_PER_WORD, call  # noqa: E402
from run import auroc, rate  # noqa: E402
from detechum.cli import select_kind  # noqa: E402
from detechum.normalize import normalize  # noqa: E402
from detechum.verdict import Verdict  # noqa: E402

SEED = 20261208
PROMPTS = {"dry": 10, "test": 150}
TARGET_WORDS, MIN_WORDS, MIN_TITLE_WORDS = 800, 150, 3
WINDOW, WINDOWS, MIN_HITS = 12, 12, 3
GEDE_FOUND = {"gede_texts": 439, "bawe_texts": 441, "students": 242}
HUMAN_LIMIT, L1_LIMIT, MIN_GROUP = 0.02, 0.01, 50
TAG = "eval_plan_v7"
# SHA 256 of the files frozen for the tag, written in before it: the manifests and the gated calibration.
FROZEN = {"eval/manifests_v7/test.jsonl": "3b8128fba2d61f5a69716855b64c989a8d30da9ec48367a99715f4003147be9e",
          "eval/manifests_v7/ai_test.jsonl": "4d8dadc646c7dbc0d004d3e9cb0ff7a284b125b961c85341e8cadd49d381a428",
          "results/eval_v7/calibration.json": "0f89abde8cb385461cbb95a992a082c3b9be20e27269551277cbf7aa8f32a068"}
# The gated detector, chosen in plan §15 item 12 (the refit); the shipped file and eval_v4 are reported beside it.
GATED = "refit"
CALS = {"refit": "results/eval_v7/calibration.json", "eval_v5": "results/eval_v5/calibration.json",
        "eval_v4": "results/eval_v4/calibration.json"}
MANIFESTS, WORK, GENERATED = Path("eval/manifests_v7"), Path("data/external/bawe_v7"), "generated/bawe_v7"
REFERENCE = "qwen3.5-4b"
# generator name: (Ollama tag, pinned digest, think flag sent to Ollama, or None when the model has no thinking)
GENERATORS = {
    REFERENCE: V5_GENERATORS[REFERENCE],
    "phi4-mini-3.8b": ("phi4-mini:3.8b", "78fad5d182a7c33065e153a5f8ba210754207ba9d91973f57dffa7f487363753", None),
    "granite4-micro": ("granite4:micro", "89962fcc75239ac434cdebceb6b7e0669397f92eaef9c487774b718bc36a3e5f", None),
}
VOICES = ("plain", "learner")
LEVEL = {"1": "first year undergraduate", "2": "second year undergraduate", "3": "final year undergraduate",
         "4": "master's"}
GROUP = {"AH": "the arts and humanities", "LS": "the life sciences", "PS": "the physical sciences",
         "SS": "the social sciences"}
L1_PHRASE = {"Chinese unspecified": "Chinese", "Chinese Cantonese": "Cantonese", "Chinese Mandarin": "Mandarin Chinese"}
# Screening rules, fixed before any essay is written. Excluded: under MIN_WORDS, REASONING anywhere, REFUSAL in the
# first 300 characters. Kept and flagged: PREAMBLE on the first line, WORD_COUNT anywhere, cut off by the token
# budget. An essay is never written again.
REASONING = re.compile(r"</?think>|<\|[a-z_]+\|>|^\W*(thinking|reasoning)( process)?\W*:", re.I | re.M)
REFUSAL = re.compile(r"\b(I can(not|'t|’t) (help with|write|assist|create|fulfil|comply)|I'?m sorry|"
                     r"I am sorry|as an AI|I'?m unable|I am unable)\b", re.I)
PREAMBLE = re.compile(r"^\W*(sure|certainly|of course|here(’|')s|here is)\b", re.I)
WORD_COUNT = re.compile(r"\bword count\b", re.I)
# Recorded for every essay, not a flag: essays are scored as written, with their markdown, as in eval_v5 and eval_v6.
MARKDOWN = re.compile(r"^\s*#|\*\*|^\s*[-*] ", re.M)


def load(path) -> dict:
    return {json.loads(line)["sha256"]: json.loads(line)
            for line in Path(path).read_text(encoding="utf-8").splitlines()}


def jsonl(path) -> list:
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def write(path: Path, rows: list) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    # newline="\n" keeps the bytes, and so the hashes, the same on Windows as on macOS and Linux
    path.write_text("".join(json.dumps(r, sort_keys=True, ensure_ascii=False) + "\n" for r in rows),
                    encoding="utf-8", newline="\n")


def l1_group(l1: str) -> str:
    return "English" if l1 == "English" else "Chinese" if l1.startswith("Chinese") else l1


def length(w: int) -> str:
    return "150 to 249" if w < 250 else "250 to 499" if w < 500 else "500 or more"


def texts(data: Path) -> dict:
    """Every BAWE assignment by its id, with its normalized text and words."""
    return {r["source_id"]: dict(r, sha256=sha256(r["text"]), clean=(c := normalize(r["text"])[0]),
                                 length_words=len(c.split()))
            for r in bawe(data / "bawe")}


def tokens(text: str) -> list:
    return re.findall(r"[a-z0-9]+", text.lower())


def find_gede(rows: dict, data: Path) -> tuple[set, set]:
    """The BAWE texts that GEDE holds, and their students. A GEDE essay matches a BAWE text when at least MIN_HITS
    of its WINDOWS spread word windows occur in it."""
    windows = {}
    found = [r for r in gede(data / "gede") if r["label"] == "human" and r["variant"] == "BAWE"]
    for r in found:
        t = tokens(r["text"])
        for i in range(0, max(1, len(t) - WINDOW), max(1, (len(t) - WINDOW) // WINDOWS)):
            windows.setdefault(tuple(t[i:i + WINDOW]), set()).add(r["source_id"])
    hits = {}
    for bid, r in rows.items():
        t, seen = tokens(r["text"]), Counter()
        for i in range(len(t) - WINDOW + 1):
            for gid in windows.get(tuple(t[i:i + WINDOW]), ()):
                seen[gid] += 1
        for gid, k in seen.items():
            if k >= MIN_HITS:
                hits.setdefault(gid, set()).add(bid)
    used = set().union(*hits.values())
    students = {rows[b]["student"] for b in used}
    got = {"gede_texts": len(hits), "bawe_texts": len(used), "students": len(students)}
    if len(found) != GEDE_FOUND["gede_texts"] or got != GEDE_FOUND:
        raise SystemExit(f"GEDE overlap {got} of {len(found)} GEDE texts, not the {GEDE_FOUND} found on 8 Dec 2026")
    return used, students


def fails_at(n: int) -> dict:
    """The fewest texts labelled AI at which each gate fails, for a group of n texts."""
    b1 = next(k for k in range(n + 1) if beta.ppf(0.975, k + 1, n - k) > HUMAN_LIMIT)
    b2 = next(k for k in range(1, n + 1) if beta.ppf(0.05, k, n - k + 1) > L1_LIMIT)
    return {"texts": n, "B1": b1, "B2": b2}


def select(args) -> None:
    rows = texts(args.data)
    used, students = find_gede(rows, args.data)

    def eligible(r):
        return r["authors"] == "1" and r["l1"] and r["length_words"] >= MIN_WORDS

    sets = {"test": [r for r in rows.values() if r["student"] not in students and eligible(r)],
            "dry": [r for r in rows.values() if r["source_id"] in used and eligible(r)]}
    assert not {r["student"] for r in sets["test"]} & {r["student"] for r in sets["dry"]}
    for name, rs in sets.items():
        rs.sort(key=lambda r: r["source_id"])
        write(MANIFESTS / f"{name}.jsonl", [
            {"sha256": r["sha256"], "length_words": r["length_words"], "l1_group": l1_group(r["l1"]),
             **{k: r[k] for k in ("source_id", "group_key", "author_group", "l1", "level", "genre_family",
                                  "disciplinary_group", "education")}} for r in rs])
        pool = [r for r in rs if r["author_group"] == "nonnative"
                and len(re.findall(r"[A-Za-z]+", r["title"])) >= MIN_TITLE_WORDS]
        picked = random.Random(f"{SEED}/{name}").sample(pool, PROMPTS[name])
        write(WORK / f"prompts_{name}.jsonl", [
            {"prompt_id": f"{name}-{i:03d}", **{k: r[k] for k in ("source_id", "l1", "level", "discipline",
                                                                   "disciplinary_group", "genre_family", "title",
                                                                   "module")}} for i, r in enumerate(picked)])
        nn = [r for r in rs if r["author_group"] == "nonnative"]
        print(name, {"texts": len(rs), "students": len({r["student"] for r in rs}),
                     "by_group": dict(Counter(r["author_group"] for r in rs)),
                     "nonnative_students": len({r["student"] for r in nn}), "prompt_pool": len(pool),
                     "nonnative_l1_groups": Counter(l1_group(r["l1"]) for r in nn).most_common(6)})
        if name == "test":
            print("gates fail at", fails_at(len(nn)), {g: fails_at(k)["B2"] for g, k in
                                                         Counter(l1_group(r["l1"]) for r in nn).items()
                                                         if k >= MIN_GROUP})


def instruction(p: dict, voice: str) -> str:
    where = p["discipline"] if p["discipline"] not in ("", "other", "unknown") else GROUP.get(
        p["disciplinary_group"], "your subject")
    module = f', "{p["module"]}"' if p["module"] and p["module"].lower() != "unknown" else ""
    genre = p["genre_family"].lower() if p["genre_family"] and p["genre_family"] != "unknown" else ""
    parts = [f"You are a university student in Britain whose first language is {L1_PHRASE.get(p['l1'], p['l1'])}."]
    parts = parts if voice == "learner" else []
    parts.append(f"Write an assignment of about {TARGET_WORDS} words for a {LEVEL.get(p['level'], 'university')} "
                 f"module in {where}{module}.")
    parts.append(f'It is {"an" if genre[:1] in "aeiou" else "a"} {genre}, titled "{p["title"]}".' if genre
                 else f'Its title is "{p["title"]}".')
    if voice == "learner":
        parts.append("Write it the way such a student would.")
    return " ".join(parts)


def tasks(set_name: str) -> list:
    out = []
    for p in jsonl(WORK / f"prompts_{set_name}.jsonl"):
        for name in GENERATORS:
            for voice in VOICES:
                essay_id = f"{name}-{p['prompt_id']}-{voice}"
                out.append({"id": essay_id, "generator": name, "voice": voice, "prompt_id": p["prompt_id"],
                            "paired_source_id": p["source_id"], "l1": p["l1"], "target_words": TARGET_WORDS,
                            "seed": int(hashlib.sha256(f"{SEED}/{essay_id}".encode()).hexdigest()[:8], 16),
                            "instruction": instruction(p, voice)})
    return out


def records(data: Path, set_name: str) -> dict:
    root = data / GENERATED / set_name
    return {json.loads(line)["id"]: json.loads(line) for name in GENERATORS
            if (root / name / "records.jsonl").exists()
            for line in (root / name / "records.jsonl").read_text().splitlines()}


def generate(args) -> None:
    todo, done = tasks(args.set), records(args.data, args.set)
    print(f"{len(todo)} essays planned, {len(done)} written", flush=True)
    version = call("/api/version")["version"]
    installed = {m["name"]: m["digest"] for m in call("/api/tags")["models"]}
    for tag, digest, _ in GENERATORS.values():
        if installed.get(tag) != digest:
            raise SystemExit(f"{tag}: installed digest {installed.get(tag)} is not the pinned {digest}")
    for i, t in enumerate(todo, start=1):
        if t["id"] in done:
            continue
        tag, digest, think = GENERATORS[t["generator"]]
        body = {"model": tag, "prompt": t["instruction"], "stream": False,
                "options": dict(OPTIONS, seed=t["seed"], num_predict=int(TOKENS_PER_WORD * TARGET_WORDS))}
        if think is not None:
            body["think"] = think
        resp = call("/api/generate", body)
        text = resp["response"].strip()
        folder = args.data / GENERATED / args.set / t["generator"]
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{t['id']}.txt").write_text(text + "\n", encoding="utf-8")
        row = {k: v for k, v in t.items() if k != "instruction"} | {
            "model": tag, "digest": digest, "ollama": version, "options": body["options"], "think": think,
            "words": len(text.split()), "done_reason": resp.get("done_reason"),
            "written_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")}
        with (folder / "records.jsonl").open("a") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        print(f"{i}/{len(todo)}  {t['id']}  words {row['words']:4d}  {row['done_reason']}", flush=True)
    print("ALL DONE", flush=True)


def ai_texts(data: Path, set_name: str) -> dict:
    """Every written essay of a set by its id, with its text, normalized text and words."""
    out = {}
    for essay_id, rec in records(data, set_name).items():
        text = (data / GENERATED / set_name / rec["generator"] / f"{essay_id}.txt").read_text(encoding="utf-8")
        clean = normalize(text)[0]
        out[essay_id] = dict(rec, text=text, clean=clean, length_words=len(clean.split()), sha256=sha256(text))
    return out


def screen(args) -> None:
    planned = {t["id"] for t in tasks(args.set)}
    essays = ai_texts(args.data, args.set)
    if planned - essays.keys():
        raise SystemExit(f"{len(planned - essays.keys())} essays of {args.set} are not written yet")
    rows = []
    for essay_id in sorted(planned):
        e = essays[essay_id]
        excluded = ("under 150 words" if e["length_words"] < MIN_WORDS else "reasoning text"
                    if REASONING.search(e["text"]) else "refusal" if REFUSAL.search(e["text"][:300]) else None)
        flags = [f for f, hit in (("preamble", PREAMBLE.search(e["text"].split("\n", 1)[0])),
                                  ("word count", WORD_COUNT.search(e["text"])),
                                  ("cut off", e["done_reason"] == "length")) if hit]
        rows.append({"excluded": excluded, "flags": flags, "markdown": bool(MARKDOWN.search(e["text"])),
                     **{k: e[k] for k in (
            "id", "sha256", "generator", "voice", "prompt_id", "paired_source_id", "l1", "length_words",
            "done_reason")}})
    write(MANIFESTS / f"ai_{args.set}.jsonl", rows)
    for name in GENERATORS:
        for voice in VOICES:
            g = [r for r in rows if r["generator"] == name and r["voice"] == voice]
            print(f"{name:16s} {voice:8s} {len(g):4d} written, {sum(not r['excluded'] for r in g):4d} kept",
                  dict(Counter(r["excluded"] for r in g if r["excluded"])),
                  dict(Counter(f for r in g for f in r["flags"])), f"markdown {sum(r['markdown'] for r in g)}")


def needs_tag(set_name: str) -> None:
    if set_name != "test":
        return
    if not subprocess.run(["git", "tag", "-l", TAG], capture_output=True, text=True).stdout.strip():
        raise SystemExit(f"test is scored and checked only after the tag {TAG}")
    for name, digest in FROZEN.items():
        if not digest or hashlib.sha256(Path(name).read_bytes()).hexdigest() != digest:
            raise SystemExit(f"{name} is not the file frozen for {TAG}")


def score(args) -> None:
    from learner_calib_v6 import score_missing  # imports the scorer, so only when scoring

    needs_tag(args.set)
    human = jsonl(MANIFESTS / f"{args.set}.jsonl")
    ai = [r for r in jsonl(MANIFESTS / f"ai_{args.set}.jsonl") if not r["excluded"]]
    rows, essays = texts(args.data), ai_texts(args.data, args.set)
    todo = [{"sha256": r["sha256"], "clean": rows[r["source_id"]]["clean"]} for r in human]
    todo += [{"sha256": r["sha256"], "clean": essays[r["id"]]["clean"]} for r in ai]
    assert all(rows[r["source_id"]]["sha256"] == r["sha256"] for r in human)
    assert all(essays[r["id"]]["sha256"] == r["sha256"] for r in ai)
    score_missing(todo, args.out / args.set / "scores.jsonl", args.models, args.device)


def wilson(k: int, n: int, z: float = 1.959964) -> tuple:
    p, d = k / n, 1 + z * z / n
    c, h = (p + z * z / (2 * n)) / d, z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def newcombe(k1: int, n1: int, k2: int, n2: int) -> dict:
    """Difference of two independent rates, rate 1 minus rate 2, with Newcombe's hybrid score interval."""
    (l1, u1), (l2, u2), p1, p2 = wilson(k1, n1), wilson(k2, n2), k1 / n1, k2 / n2
    return {"difference": p1 - p2, "ci95": [p1 - p2 - math.hypot(p1 - l1, u2 - p2),
                                            p1 - p2 + math.hypot(u1 - p1, p2 - l2)]}


def lower_one_sided(k: int, n: int) -> float:
    return 0.0 if k == 0 else float(beta.ppf(0.05, k, n - k + 1))


def paired(new: list, ref: list) -> dict:
    """AI detection of a generator against the reference on the same prompts and voice. Among discordant pairs, the
    share where only the reference labels the essay AI has an exact interval; above one half, the generator is
    detected less often than the reference, below one half more often, otherwise no difference is shown."""
    ref_by = {(r["prompt_id"], r["voice"]): r for r in ref}
    pairs = [(r, ref_by[(r["prompt_id"], r["voice"])]) for r in new if (r["prompt_id"], r["voice"]) in ref_by]
    b = sum(a[GATED] and not c[GATED] for a, c in pairs)
    c = sum(c[GATED] and not a[GATED] for a, c in pairs)
    out = {"pairs": len(pairs), "only_generator_ai": b, "only_reference_ai": c,
           "difference": (b - c) / len(pairs) if pairs else None}
    if b + c:
        lo, hi = rate(c, b + c)["ci95"]
        out |= {"share_only_reference_ci95": [lo, hi],
                "reading": "lower than the reference" if lo > 0.5 else "higher than the reference" if hi < 0.5
                else "no difference shown"}
    else:
        out["reading"] = "no difference shown"
    return out


def check(args) -> None:
    needs_tag(args.set)
    if Path(CALS["eval_v5"]).read_bytes() != Path("results/eval_v2/calibration.json").read_bytes():
        raise SystemExit("results/eval_v5/calibration.json is not the frozen copy of eval_v2's")
    cals = {n: select_kind(json.loads(Path(p).read_text()), KIND) for n, p in CALS.items()}
    human = jsonl(MANIFESTS / f"{args.set}.jsonl")
    ai_all = jsonl(MANIFESTS / f"ai_{args.set}.jsonl")
    ai = [r for r in ai_all if not r["excluded"]]
    scores = load(args.out / args.set / "scores.jsonl")
    missing = {r["sha256"] for r in human + ai} - scores.keys()
    if missing:
        raise SystemExit(f"{len(missing)} {args.set} texts have no score yet")
    for r in human + ai:
        v = {n: verdict(scores[r["sha256"]], r["length_words"], c) for n, c in cals.items()}
        r.update(verdicts=v, length=length(r["length_words"]), score=scores[r["sha256"]]["ai_score"],
                 truncated=scores[r["sha256"]]["truncated"], **{n: v[n] == LIKELY_AI for n in cals})

    def summary(g: list) -> dict:
        return {"texts": len(g), "truncated": sum(r["truncated"] for r in g),
                "verdicts": {n: dict(Counter(r["verdicts"][n] for r in g)) for n in cals},
                "likely_ai": {n: rate(sum(r[n] for r in g), len(g)) for n in cals},
                "likely_human": {n: rate(sum(r["verdicts"][n] == Verdict.LIKELY_HUMAN.value for r in g), len(g))
                                 for n in cals}}

    def by(rows: list, key) -> dict:
        get = key if callable(key) else (lambda r: r[key])
        return {str(v): summary([r for r in rows if get(r) == v]) for v in sorted({get(r) for r in rows}, key=str)}

    nn = [r for r in human if r["author_group"] == "nonnative"]
    nat = [r for r in human if r["author_group"] == "native"]

    def students(g: list) -> dict:
        return {"students": len({r["group_key"] for r in g}),
                "students_with_a_text_labelled_ai": {n: len({r["group_key"] for r in g if r[n]}) for n in cals}}

    k_nn, k_nat = sum(r[GATED] for r in nn), sum(r[GATED] for r in nat)
    report = {"set": args.set, "human": {
        "nonnative": summary(nn) | students(nn), "native": summary(nat) | students(nat),
        f"nonnative_minus_native_{GATED}": newcombe(k_nn, len(nn), k_nat, len(nat)),
        "nonnative_by": {k: by(nn, k) for k in ("l1_group", "level", "genre_family", "education", "length")},
        "native_by": {k: by(nat, k) for k in ("level", "genre_family", "length")}}}
    nn_scores = [r["score"] for r in nn]
    report["ai"] = {
        "written": len(ai_all), "excluded": dict(Counter(r["excluded"] for r in ai_all if r["excluded"])),
        "by_generator_and_voice": by(ai, lambda r: f"{r['generator']} / {r['voice']}"),
        "by_generator": by(ai, "generator"), "by_voice": by(ai, "voice"), "by_length": by(ai, "length"),
        "without_flagged_essays": by([r for r in ai if not r["flags"]], "generator"),
        "by_generator_and_markdown": by(ai, lambda r: f"{r['generator']} / markdown {r['markdown']}"),
        "auroc_against_nonnative": {f"{g} / {v}": auroc(nn_scores, [r["score"] for r in ai if r["generator"] == g
                                                                   and r["voice"] == v])
                                    for g in GENERATORS for v in VOICES},
        "paired_with_reference": {f"{g} / {v}": paired([r for r in ai if r["generator"] == g and r["voice"] == v],
                                                       [r for r in ai if r["generator"] == REFERENCE
                                                        and r["voice"] == v])
                                  for g in GENERATORS if g != REFERENCE for v in VOICES}}
    upper = report["human"]["nonnative"]["likely_ai"][GATED]["ci95"][1]
    b2 = {g: {"texts": s["texts"], "likely_ai": s["likely_ai"][GATED]["k"],
              "lower_one_sided": lower_one_sided(s["likely_ai"][GATED]["k"], s["texts"])}
          for g, s in report["human"]["nonnative_by"]["l1_group"].items() if s["texts"] >= MIN_GROUP}
    gates = {"B1": {"rule": f"non-native texts labelled AI by {GATED}: two sided 95% upper bound at most 2%",
                    "upper": upper, "pass": upper <= HUMAN_LIMIT, "fails_at": fails_at(len(nn))["B1"]},
             "B2": {"rule": f"each first language with at least {MIN_GROUP} non-native texts: one sided 95% lower "
                            f"bound of the {GATED} rate at most 1%", "groups": b2,
                    "pass": all(g["lower_one_sided"] <= L1_LIMIT for g in b2.values())}}
    if args.set == "test":
        report["gates"] = gates
        report["outcome"] = "pass" if all(g["pass"] for g in gates.values()) else "fail"
    else:
        report["gates_not_applied_on_dry_run"] = gates
    out = args.out / args.set / "checks.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    print(json.dumps({k: report[k] for k in report if k in ("gates", "gates_not_applied_on_dry_run", "outcome")},
                     indent=1))
    for g, s in report["ai"]["by_generator_and_voice"].items():
        print(f"  {g:28s} {s['texts']:4d}", s["verdicts"][GATED])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step", choices=("select", "generate", "screen", "score", "check"))
    ap.add_argument("--set", choices=("dry", "test"), default="dry")
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v7"))
    ap.add_argument("--models", type=Path, default=Path("data/external/models"))
    ap.add_argument("--device", default=None)
    args = ap.parse_args()
    if args.step == "score" and args.device is None:
        import torch
        args.device = "mps" if torch.backends.mps.is_available() else "cpu"
    {"select": select, "generate": generate, "screen": screen, "score": score, "check": check}[args.step](args)


if __name__ == "__main__":
    main()
