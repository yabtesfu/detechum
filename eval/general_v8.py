"""eval_plan_v8 (docs/evaluation/plan.md §16, item 2): the general calibration on fresh text.

The gates apply to GPTTrace v8s 1B, normalize with C1, without `--kind`, with the refit of eval_v7
(results/eval_v7/calibration.json); the calibration of eval_v4, which the README recommends for text that is not a
student essay, is reported beside it and read against the same gates.

Human texts, all written before 30 Nov 2022 (eval/corpora.py `stackexchange`, `wikinews`):
  learners  questions of English Language Learners Stack Exchange
  other     questions and answers of Travel, The Workplace and Seasoned Advice (cooking) Stack Exchange
  news      published English Wikinews articles
150 words or more after cleaning and normalizing, one text per Stack Exchange user and site.

AI texts: the three local models of eval_v7 write a question, an answer or a news article on the title of a test
text, in a plain voice and as a writer of English as a second language.

Steps:
  select    manifests of human texts (eval/manifests_v8/) and the prompts (data/external/general_v8/, titles stay there)
  generate  AI texts through Ollama, resuming when stopped (data/external/generated/general_v8/)
  screen    inclusion rules for the AI texts, reading no score, and their manifest (eval/manifests_v8/ai_<set>.jsonl)
  score     GPTTrace scores, resuming when stopped (results/eval_v8/general_<set>/scores.jsonl)
  check     verdicts, gates (test only) and the report (results/eval_v8/general_<set>/checks.json)
`--set dry` holds texts drawn before test from the same pools and kept out of it. `--set test` is scored and checked
once, after the tag eval_plan_v8, with the files frozen in FROZEN.

Usage (from ~/Projects/detechum, with Ollama running for generate):
    .venv/bin/python eval/general_v8.py select
    caffeinate -i taskpolicy -b .venv/bin/python eval/general_v8.py generate --set dry
    .venv/bin/python eval/general_v8.py screen --set dry
    caffeinate -i taskpolicy -b .venv/bin/python eval/general_v8.py score --set dry
    .venv/bin/python eval/general_v8.py check --set dry
then generate and screen with `--set test`; score and check of test only after the tag.
"""

import argparse
import datetime
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from scipy.stats import beta

sys.path.insert(0, "eval")
from bawe_v7 import (GENERATORS, MARKDOWN, PREAMBLE, REASONING, REFERENCE, WORD_COUNT,  # noqa: E402
                     jsonl, length, load, newcombe, write)
from build_manifests import sha256  # noqa: E402
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import verdict  # noqa: E402
from corpora import SE_SITES, stackexchange, wikinews  # noqa: E402
from generate_teccl_ai_v5 import OPTIONS, call  # noqa: E402
from run import auroc, rate  # noqa: E402
from detechum.normalize import normalize  # noqa: E402
from detechum.verdict import Verdict  # noqa: E402

SEED = 20261214
MIN_WORDS, MIN_TITLE_WORDS, TOKENS = 150, 3, 1000
OTHER_SITES = ("travel", "workplace", "cooking")
# texts per group and set; "other" is split evenly over OTHER_SITES
SIZES = {"dry": {"learners": 40, "other": 40, "news": 20}, "test": {"learners": 600, "other": 600, "news": 400}}
PROMPTS = {"dry": {"learners": 4, "other": 4, "news": 2}, "test": {"learners": 50, "other": 50, "news": 50}}
TARGET = {"question": 300, "answer": 300, "news": 400}
HUMAN_LIMIT = 0.02
TAG = "eval_plan_v8"
# SHA 256 of the files frozen for the tag, written in before it: the manifests, the gated calibration and the
# eval_v4 calibration that the reading falls back on.
FROZEN = {"eval/manifests_v8/test.jsonl": "fded490a72b9cd255d44ba2461e3e466d69c5a86fc3fb6e530ffc266dc07fa6d",
          "eval/manifests_v8/ai_test.jsonl": "40152460a8e3361201c39cd51cfedea0dfaf4376d7eaec20fcded9962d684e86",
          "results/eval_v7/calibration.json": "0f89abde8cb385461cbb95a992a082c3b9be20e27269551277cbf7aa8f32a068",
          "results/eval_v4/calibration.json": "a759d2f549f4937904245d46717e420c007dfacd053d74b2752dcc8fd639ba68"}
GATED = "refit"
CALS = {"refit": "results/eval_v7/calibration.json", "eval_v4": "results/eval_v4/calibration.json"}
MANIFESTS, WORK, GENERATED = Path("eval/manifests_v8"), Path("data/external/general_v8"), "generated/general_v8"
VOICES = ("plain", "second_language")
# On 23 Dec 2026 the qwen3.5:4b tag named a new build, the registry no longer served the build of eval_v5 and no
# copy of it was left (plan §16, item 2). The reference keeps its name, tag and think flag, with the new digest.
GENERATORS = {**GENERATORS, REFERENCE: (GENERATORS[REFERENCE][0],
                                        "d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04",
                                        GENERATORS[REFERENCE][2])}
# The refusal pattern of eval_v7 (eval/bawe_v7.py), changed after the dry run of 14 Dec 2026 (plan §16, item 2): an
# apology of sympathy ("I'm sorry to hear", "sorry for", "sorry about") opens many Workplace answers and is no refusal.
REFUSAL = re.compile(r"\b(I can(not|'t|’t) (help with|write|assist|create|fulfil|comply)|"
                     r"(I'?m|I am) sorry(?! (to hear|for|about))|as an AI|I'?m unable|I am unable)\b", re.I)


def texts(data: Path) -> dict:
    """Every human text of the sources by its key, with its group, normalized text and words."""
    rows = [dict(r, group="learners") for r in stackexchange(data / "stackexchange", "ell")
            if r["post_type"] == "question"]
    rows += [dict(r, group="other") for site in OTHER_SITES for r in stackexchange(data / "stackexchange", site)]
    rows += [dict(r, group="news", site="wikinews") for r in wikinews(data / "wikinews")]
    out = {}
    for r in rows:
        clean = normalize(r["text"])[0]
        out[f"{r['source']}/{r['source_id']}"] = dict(r, sha256=sha256(r["text"]), clean=clean,
                                                      length_words=len(clean.split()))
    return out


def pools(rows: dict) -> dict:
    """The eligible texts of each group, and of each site for "other": 150 words or more, and for Stack Exchange
    one text per user and site, chosen with the seed."""
    eligible = [r for r in rows.values() if r["length_words"] >= MIN_WORDS]
    seen = Counter(r["sha256"] for r in eligible)
    eligible = [r for r in eligible if seen[r["sha256"]] == 1]  # a text posted twice is left out
    out = {"learners": [], "news": [r for r in eligible if r["group"] == "news"], **{s: [] for s in OTHER_SITES}}
    by_user = {}
    for r in eligible:
        if r["group"] != "news":
            by_user.setdefault((r["site"], r["user"]), []).append(r)
    for (site, user), rs in sorted(by_user.items()):
        pick = random.Random(f"{SEED}/{site}/{user}").choice(sorted(rs, key=lambda r: int(r["source_id"])))
        out["learners" if site == "ell" else site].append(pick)
    for rs in out.values():
        rs.sort(key=lambda r: (r["source"], int(r["source_id"])))
    return out


def fails_at(n: int) -> int:
    """The fewest texts labelled AI at which a gate fails for a group of n texts."""
    return next(k for k in range(n + 1) if beta.ppf(0.975, k + 1, n - k) > HUMAN_LIMIT)


def manifest_row(r: dict) -> dict:
    return {"sha256": r["sha256"], "length_words": r["length_words"], "group": r["group"], "site": r["site"],
            "source_id": r["source_id"], "post_type": r.get("post_type", "news"), "date_written": r["date_written"],
            # the user's id is hashed: one writer's texts can be counted together without naming the writer
            "group_key": hashlib.sha256(r["group_key"].encode()).hexdigest()[:16]}


def select(args) -> None:
    p = pools(texts(args.data))
    print("eligible", {k: len(v) for k, v in p.items()})
    sets = {"dry": [], "test": []}
    for name, rs in p.items():
        group = "learners" if name == "learners" else "news" if name == "news" else "other"
        share = 1 if group != "other" else len(OTHER_SITES)
        want = {s: SIZES[s][group] // share for s in sets}
        order = random.Random(f"{SEED}/{name}").sample(rs, len(rs))
        sets["dry"] += order[:want["dry"]]
        sets["test"] += order[want["dry"]:want["dry"] + want["test"]]  # all that remain when fewer are eligible
    assert not {r["sha256"] for r in sets["dry"]} & {r["sha256"] for r in sets["test"]}
    for name, rs in sets.items():
        rs.sort(key=lambda r: (r["source"], int(r["source_id"])))
        write(MANIFESTS / f"{name}.jsonl", [manifest_row(r) for r in rs])
        prompts = []
        for group, k in PROMPTS[name].items():
            pool = [r for r in rs if r["group"] == group
                    and len(re.findall(r"[A-Za-z]+", r["title"])) >= MIN_TITLE_WORDS]
            prompts += random.Random(f"{SEED}/{name}/{group}/prompts").sample(pool, min(k, len(pool)))
        write(WORK / f"prompts_{name}.jsonl", [
            {"prompt_id": f"{name}-{i:03d}", "group": r["group"], "site": r["site"], "source_id": r["source_id"],
             "kind": "news" if r["group"] == "news" else r["post_type"], "title": r["title"]}
            for i, r in enumerate(prompts)])
        g = Counter(r["group"] for r in rs)
        print(name, {"texts": len(rs), "by_group": dict(g), "by_site": dict(Counter(r["site"] for r in rs)),
                     "by_length": dict(Counter(length(r["length_words"]) for r in rs)), "prompts": len(prompts)})
        if name == "test":
            print("gates fail at", {"G1 all": fails_at(len(rs)), "G2 learners": fails_at(g["learners"])})


def instruction(p: dict, voice: str) -> str:
    site = SE_SITES.get(p["site"], "")
    task = {"question": f'Write a question of about {TARGET["question"]} words for the Stack Exchange site {site}, '
                        f'titled "{p["title"]}".',
            "answer": f'Write an answer of about {TARGET["answer"]} words on the Stack Exchange site {site} to the '
                      f'question titled "{p["title"]}".',
            "news": f'Write a news article of about {TARGET["news"]} words for Wikinews, headlined "{p["title"]}".'}
    parts = [task[p["kind"]]]
    if voice == "second_language":
        parts = ["You write in English as a second language."] + parts + ["Write it the way such a writer would."]
    return " ".join(parts)


def tasks(set_name: str) -> list:
    out = []
    for p in jsonl(WORK / f"prompts_{set_name}.jsonl"):
        for name in GENERATORS:
            for voice in VOICES:
                text_id = f"{name}-{p['prompt_id']}-{voice}"
                out.append({"id": text_id, "generator": name, "voice": voice, "prompt_id": p["prompt_id"],
                            "group": p["group"], "site": p["site"], "kind": p["kind"],
                            "paired_source_id": p["source_id"], "target_words": TARGET[p["kind"]],
                            "seed": int(hashlib.sha256(f"{SEED}/{text_id}".encode()).hexdigest()[:8], 16),
                            "instruction": instruction(p, voice)})
    return out


def records(data: Path, set_name: str) -> dict:
    root = data / GENERATED / set_name
    return {json.loads(line)["id"]: json.loads(line) for name in GENERATORS
            if (root / name / "records.jsonl").exists()
            for line in (root / name / "records.jsonl").read_text(encoding="utf-8").splitlines()}


def generate(args) -> None:
    # --generator limits the run to some generators. Each text's seed depends only on its id, so the order in
    # which the generators run does not change any text.
    chosen = args.generator or list(GENERATORS)
    todo = [t for t in tasks(args.set) if t["generator"] in chosen]
    done = records(args.data, args.set)
    print(f"{len(todo)} texts planned for {', '.join(chosen)}, "
          f"{sum(t['id'] in done for t in todo)} written", flush=True)
    version = call("/api/version")["version"]
    installed = {m["name"]: m["digest"] for m in call("/api/tags")["models"]}
    for tag, digest, _ in (GENERATORS[name] for name in chosen):
        if installed.get(tag) != digest:
            raise SystemExit(f"{tag}: installed digest {installed.get(tag)} is not the pinned {digest}")
    for i, t in enumerate(todo, start=1):
        if t["id"] in done:
            continue
        tag, digest, think = GENERATORS[t["generator"]]
        body = {"model": tag, "prompt": t["instruction"], "stream": False,
                "options": dict(OPTIONS, seed=t["seed"], num_predict=TOKENS)}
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
        with (folder / "records.jsonl").open("a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, sort_keys=True) + "\n")
        print(f"{i}/{len(todo)}  {t['id']}  words {row['words']:4d}  {row['done_reason']}", flush=True)
    print("ALL DONE", flush=True)


def ai_texts(data: Path, set_name: str) -> dict:
    out = {}
    for text_id, rec in records(data, set_name).items():
        text = (data / GENERATED / set_name / rec["generator"] / f"{text_id}.txt").read_text(encoding="utf-8")
        clean = normalize(text)[0]
        out[text_id] = dict(rec, text=text, clean=clean, length_words=len(clean.split()), sha256=sha256(text))
    return out


def screen(args) -> None:
    planned = {t["id"] for t in tasks(args.set)}
    written = ai_texts(args.data, args.set)
    if planned - written.keys():
        raise SystemExit(f"{len(planned - written.keys())} texts of {args.set} are not written yet")
    rows = []
    for text_id in sorted(planned):
        e = written[text_id]
        excluded = ("under 150 words" if e["length_words"] < MIN_WORDS else "reasoning text"
                    if REASONING.search(e["text"]) else "refusal" if REFUSAL.search(e["text"][:300]) else None)
        flags = [f for f, hit in (("preamble", PREAMBLE.search(e["text"].split("\n", 1)[0])),
                                  ("word count", WORD_COUNT.search(e["text"])),
                                  ("cut off", e["done_reason"] == "length")) if hit]
        rows.append({"excluded": excluded, "flags": flags, "markdown": bool(MARKDOWN.search(e["text"])),
                     **{k: e[k] for k in ("id", "sha256", "generator", "voice", "prompt_id", "group", "site", "kind",
                                          "paired_source_id", "length_words", "done_reason")}})
    write(MANIFESTS / f"ai_{args.set}.jsonl", rows)
    for name in GENERATORS:
        for voice in VOICES:
            g = [r for r in rows if r["generator"] == name and r["voice"] == voice]
            print(f"{name:16s} {voice:16s} {len(g):4d} written, {sum(not r['excluded'] for r in g):4d} kept",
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
    # the code that reads, scores and checks test is the code at the tag
    if subprocess.run(["git", "diff", "--quiet", TAG, "--", "eval", "src"]).returncode:
        raise SystemExit(f"eval/ or src/ differs from the tag {TAG}")


def commits() -> dict:
    run = lambda *a: subprocess.run(["git", *a], capture_output=True, text=True).stdout.strip()  # noqa: E731
    return {"head": run("rev-parse", "HEAD"), "tag": run("rev-parse", "--verify", "-q", f"{TAG}^{{commit}}") or None}


def score(args) -> None:
    from learner_calib_v6 import score_missing  # imports the scorer, so only when scoring

    needs_tag(args.set)
    human = jsonl(MANIFESTS / f"{args.set}.jsonl")
    ai = [r for r in jsonl(MANIFESTS / f"ai_{args.set}.jsonl") if not r["excluded"]]
    by_sha = {r["sha256"]: r for r in texts(args.data).values()}
    written = ai_texts(args.data, args.set)
    missing = {r["sha256"] for r in human} - by_sha.keys()
    if missing:
        raise SystemExit(f"{len(missing)} human texts of the manifest are no longer read from the sources")
    assert all(written[r["id"]]["sha256"] == r["sha256"] for r in ai)
    todo = [{"sha256": r["sha256"], "clean": by_sha[r["sha256"]]["clean"]} for r in human]
    todo += [{"sha256": r["sha256"], "clean": written[r["id"]]["clean"]} for r in ai]
    score_missing(todo, args.out / f"general_{args.set}" / "scores.jsonl", args.models, args.device)


def check(args) -> None:
    needs_tag(args.set)
    cals = {n: json.loads(Path(p).read_text(encoding="utf-8")) for n, p in CALS.items()}  # the whole file: no `--kind`
    human = jsonl(MANIFESTS / f"{args.set}.jsonl")
    ai_all = jsonl(MANIFESTS / f"ai_{args.set}.jsonl")
    ai = [r for r in ai_all if not r["excluded"]]
    scores = load(args.out / f"general_{args.set}" / "scores.jsonl")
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

    learners = [r for r in human if r["group"] == "learners"]
    other = [r for r in human if r["group"] == "other"]
    report = {"set": args.set, "commits": commits(), "human": {
        "all": summary(human), "by_group": by(human, "group"), "by_site": by(human, "site"),
        "by_group_and_length": by(human, lambda r: f"{r['group']} / {r['length']}"),
        "by_group_and_post_type": by(human, lambda r: f"{r['group']} / {r['post_type']}"),
        "learners_minus_other": {n: newcombe(sum(r[n] for r in learners), len(learners),
                                             sum(r[n] for r in other), len(other)) for n in cals}}}

    def paired(new: list, ref: list, n: str) -> dict:
        ref_by = {(r["prompt_id"], r["voice"]): r for r in ref}
        pairs = [(r, ref_by[(r["prompt_id"], r["voice"])]) for r in new if (r["prompt_id"], r["voice"]) in ref_by]
        b, c = sum(a[n] and not d[n] for a, d in pairs), sum(d[n] and not a[n] for a, d in pairs)
        out = {"pairs": len(pairs), "only_generator_ai": b, "only_reference_ai": c}
        if b + c:
            lo, hi = rate(c, b + c)["ci95"]
            out["reading"] = ("lower than the reference" if lo > 0.5 else "higher than the reference" if hi < 0.5
                              else "no difference shown")
        else:
            out["reading"] = "no difference shown"
        return out

    human_scores = [r["score"] for r in human]
    report["ai"] = {
        "written": len(ai_all), "excluded": dict(Counter(r["excluded"] for r in ai_all if r["excluded"])),
        "excluded_by_generator_voice_and_group": dict(sorted(Counter(
            f"{r['generator']} / {r['voice']} / {r['group']}" for r in ai_all if r["excluded"]).items())),
        "by_generator_and_voice": by(ai, lambda r: f"{r['generator']} / {r['voice']}"),
        "by_group": by(ai, "group"), "by_generator": by(ai, "generator"), "by_length": by(ai, "length"),
        "without_flagged_texts": by([r for r in ai if not r["flags"]], "generator"),
        "by_generator_and_markdown": by(ai, lambda r: f"{r['generator']} / markdown {r['markdown']}"),
        "auroc_against_human": {f"{g} / {v}": auroc(human_scores, [r["score"] for r in ai
                                                                   if r["generator"] == g and r["voice"] == v])
                                for g in GENERATORS for v in VOICES},
        "paired_with_reference": {f"{g} / {v}": paired([r for r in ai if r["generator"] == g and r["voice"] == v],
                                                       [r for r in ai if r["generator"] == REFERENCE
                                                        and r["voice"] == v], GATED)
                                  for g in GENERATORS if g != REFERENCE for v in VOICES}}

    def gates(n: str) -> dict:
        up_all = report["human"]["all"]["likely_ai"][n]["ci95"][1]
        up_l = report["human"]["by_group"]["learners"]["likely_ai"][n]["ci95"][1] if learners else 1.0
        return {"G1": {"rule": "all human texts labelled AI: two sided 95% upper bound at most 2%", "upper": up_all,
                       "pass": up_all <= HUMAN_LIMIT, "fails_at": fails_at(len(human))},
                "G2": {"rule": "learners (ELL questions) labelled AI: two sided 95% upper bound at most 2%",
                       "upper": up_l, "pass": up_l <= HUMAN_LIMIT, "fails_at": fails_at(len(learners))}}

    result = {n: gates(n) for n in cals}
    if args.set == "test":
        report["gates"] = result[GATED]
        report["read_against_gates"] = {n: g for n, g in result.items() if n != GATED}
        passed = {n: all(x["pass"] for x in g.values()) for n, g in result.items()}
        report["outcome"] = "pass" if passed[GATED] else "fail"
        report["reading"] = ("the refit is recommended for all texts" if passed[GATED] else
                             "the eval_v4 file is kept for other texts" if passed["eval_v4"] else
                             "verdicts without --kind are not supported on such texts")
    else:
        report["gates_not_applied_on_dry_run"] = result
    out = args.out / f"general_{args.set}" / "checks.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({k: report[k] for k in report if k in ("gates", "read_against_gates", "outcome", "reading",
                                                           "gates_not_applied_on_dry_run")}, indent=1))
    for g, s in report["human"]["by_group"].items():
        print(f"  human {g:10s} {s['texts']:4d}", s["verdicts"][GATED])
    for g, s in report["ai"]["by_generator_and_voice"].items():
        print(f"  {g:34s} {s['texts']:4d}", s["verdicts"][GATED])


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("step", choices=("select", "generate", "screen", "score", "check"))
    ap.add_argument("--set", choices=("dry", "test"), default="dry")
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v8"))
    ap.add_argument("--models", type=Path, default=Path("data/external/models"))
    ap.add_argument("--device", default=None)
    ap.add_argument("--generator", action="append", choices=list(GENERATORS),
                    help="generate only for this generator (repeatable); default all")
    args = ap.parse_args()
    if args.step == "score" and args.device is None:
        import torch
        args.device = "mps" if torch.backends.mps.is_available() else "cpu"
    {"select": select, "generate": generate, "screen": screen, "score": score, "check": check}[args.step](args)


if __name__ == "__main__":
    main()
