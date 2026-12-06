"""Write the calib and test manifests of eval_plan_v5 (docs/evaluation/plan.md §13, item 4).

calib and test hold the TECCL texts of 150 words or more. The AI essays written on the prompts of TECCL test
texts (corpora.teccl_ai) go to test only, with the same word floor, after the TECCL texts are dealt. A text whose SHA 256 is in an earlier manifest
(eval_v1 to eval_v4) is left out. TECCL has no author id, so a group is a region, school level, university tier
and submission year (corpora.teccl). Groups are dealt to the smaller split by the rule of eval_v1, within a
stratum, the school level; each stratum is shuffled with the seed f"{run.SEED}/{stratum}". No text is written
to the manifests.

Usage: cd eval && ../.venv/bin/python build_manifests_v5.py
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from build_manifests import SPLITS, sha256
from build_manifests_v3 import deal
from corpora import load_all_v5
from detechum.normalize import normalize

MIN_WORDS = 150


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("../data/external"))
    ap.add_argument("--earlier", type=Path, nargs="+",
                    default=[Path("manifests"), Path("manifests_v2"), Path("manifests_v3"), Path("manifests_v4")])
    ap.add_argument("--out", type=Path, default=Path("manifests_v5"))
    args = ap.parse_args()

    earlier = {json.loads(line)["sha256"] for folder in args.earlier for split in SPLITS
               if (folder / f"{split}.jsonl").exists()
               for line in (folder / f"{split}.jsonl").read_text().splitlines()}
    seen, rows, ai_rows, in_earlier, repeated, short = set(), [], [], 0, 0, 0
    for r in load_all_v5(args.data):
        words = len(normalize(r["text"])[0].split())
        if words < MIN_WORDS:
            short += 1
            continue
        digest = sha256(r["text"])
        if digest in earlier:
            in_earlier += 1
            continue
        if digest in seen:
            repeated += 1
            continue
        seen.add(digest)
        if r["source"] == "teccl_ai":  # written for test only: never dealt, never in calib
            ai_rows.append({"sha256": digest, "length_words": words, "split": "test",
                            **{k: v for k, v in r.items() if k != "text"}})
            continue
        # The prompt title can be the student's own words, so only a hash of it enters the manifest.
        rows.append({"sha256": digest, "length_words": words, "prompt_key": sha256(r["prompt"].lower())[:12],
                     **{k: v for k, v in r.items() if k not in ("text", "prompt")}})
    deal(rows)  # the stratum of a TECCL text is its school level, see build_manifests_v3.stratum
    rows += ai_rows

    args.out.mkdir(parents=True, exist_ok=True)
    for split in SPLITS:
        part = [r for r in rows if r["split"] == split]
        (args.out / f"{split}.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in part))
        print(f"{split}: {len(part)} texts in {len({r['group_key'] for r in part})} groups",
              dict(Counter((r["label"], r["school"]) for r in part).most_common()))
    print(f"{short} texts under {MIN_WORDS} words, {in_earlier} in earlier manifests and {repeated} repeated "
          f"texts left out")
    groups = defaultdict(set)
    for r in rows:
        groups[r["group_key"]].add(r["split"])
    print("groups in both splits:", sum(len(s) > 1 for s in groups.values()))


if __name__ == "__main__":
    main()
