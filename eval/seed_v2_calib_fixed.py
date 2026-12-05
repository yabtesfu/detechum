"""Start the rescoring of the calib split of eval_plan_v2 with the layout fix of eval_plan_v4 (plan.md §12).

The fix makes `normalize` turn blank lines between paragraphs into single line breaks and Windows line endings
into line breaks. A calib text whose normalized form is the same before and after the fix keeps its score of
eval_v2, so this writes those rows into a new scores file. score_corpora.py then scores only the texts the fix
changes, since it continues from the rows already written:

    .venv/bin/python eval/seed_v2_calib_fixed.py
    caffeinate -i .venv/bin/python eval/score_corpora.py --v2 --manifests eval/manifests_v2 --splits calib \
        --out results/eval_v4/v2_calib_fixed

The original normalization is read from eval_plan_v2, so both outer whitespace and paragraph layout changes
are included when deciding which saved scores can be reused. After the tag eval_plan_v4, the same is
done for the test split of eval_plan_v2 (plan §12, item 4d):

    .venv/bin/python eval/seed_v2_calib_fixed.py --manifest eval/manifests_v2/test.jsonl \
        --out results/eval_v4/v2_test_fixed/scores.jsonl
    caffeinate -i .venv/bin/python eval/score_corpora.py --v2 --manifests eval/manifests_v2 --splits test \
        --out results/eval_v4/v2_test_fixed

With --v3 the same is done for the ICNALE essays of eval_plan_v3 (plan §12, item 5), against the normalization
of eval_plan_v3, from the scores of results/eval_v3/scores.jsonl:

    .venv/bin/python eval/seed_v2_calib_fixed.py --v3 --manifest eval/manifests_v3/test.jsonl \
        --scores results/eval_v3/scores.jsonl --out results/eval_v4/v3_fixed/scores.jsonl
    .venv/bin/python eval/seed_v2_calib_fixed.py --v3 --manifest eval/manifests_v3/calib.jsonl \
        --scores results/eval_v3/scores.jsonl --out results/eval_v4/v3_fixed/scores.jsonl --append
    caffeinate -i taskpolicy -b .venv/bin/python eval/score_corpora.py --v3 --manifests eval/manifests_v3 \
        --out results/eval_v4/v3_fixed
"""

import argparse
import json
import subprocess
from pathlib import Path

from build_manifests import sha256
from corpora import load_all_v2, load_all_v3
from detechum.normalize import normalize

BEFORE_FIX = "eval_plan_v2"


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("data/external"))
    ap.add_argument("--manifest", type=Path, default=Path("eval/manifests_v2/calib.jsonl"))
    ap.add_argument("--scores", type=Path, default=Path("results/eval_v2/scores.jsonl"))
    ap.add_argument("--out", type=Path, default=Path("results/eval_v4/v2_calib_fixed/scores.jsonl"))
    ap.add_argument("--v3", action="store_true", help="the corpora and normalization of eval_plan_v3")
    ap.add_argument("--append", action="store_true", help="add the rows of a second split to --out")
    args = ap.parse_args()
    if args.out.exists() != args.append:
        raise SystemExit(f"{args.out} exists; the seed is written once" if args.out.exists()
                         else f"{args.out} does not exist; --append adds a split to a written seed")
    before_fix = "eval_plan_v3" if args.v3 else BEFORE_FIX
    if "calib" not in args.manifest.name and not subprocess.run(["git", "tag", "-l", "eval_plan_v4"],
                                                                 capture_output=True, text=True).stdout.strip():
        raise SystemExit("test is scored only after the tag eval_plan_v4")

    source = subprocess.run(["git", "show", f"{before_fix}:src/detechum/normalize.py"], check=True,
                            capture_output=True, text=True).stdout
    before = {"__name__": "normalize_before_fix"}
    exec(compile(source, f"{before_fix}:normalize.py", "exec"), before)

    wanted = {json.loads(line)["sha256"] for line in args.manifest.read_text().splitlines()}
    saved = {json.loads(line)["sha256"]: line for line in args.scores.read_text().splitlines()}
    same, changed = set(), set()
    for r in (load_all_v3 if args.v3 else load_all_v2)(args.data):
        digest = sha256(r["text"])
        if digest in wanted and digest not in same | changed:
            (same if normalize(r["text"])[0] == before["normalize"](r["text"])[0] else changed).add(digest)
    if (same | changed) != wanted:
        raise SystemExit(f"{len(wanted - same - changed)} texts of {args.manifest} are not in {args.data}")

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("a" if args.append else "w") as fh:
        fh.write("".join(saved[d] + "\n" for d in sorted(same)))
    print(f"{len(same)} texts unchanged by the fix keep their score; {len(changed)} are left to score")


if __name__ == "__main__":
    main()
