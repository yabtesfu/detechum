"""Write the calib and test manifests of eval_plan_v4 (docs/evaluation/plan.md §12, item 2).

calib and test hold the PELIC texts of 150 words or more. A text whose SHA 256 is in an earlier manifest
(eval_v1, eval_v2, eval_v3) is left out. Students are dealt to the smaller split by the rule of eval_v1,
within a stratum, the student's first language; each stratum is shuffled with the seed f"{run.SEED}/{stratum}".
No text is written to the manifests.

Usage: cd eval && ../.venv/bin/python build_manifests_v4.py
"""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from build_manifests import SPLITS, sha256
from build_manifests_v3 import deal
from corpora import load_all_v4
from detechum.normalize import normalize

MIN_WORDS = 150


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("../data/external"))
    ap.add_argument("--earlier", type=Path, nargs="+",
                    default=[Path("manifests"), Path("manifests_v2"), Path("manifests_v3")])
    ap.add_argument("--out", type=Path, default=Path("manifests_v4"))
    args = ap.parse_args()

    earlier = {json.loads(line)["sha256"] for folder in args.earlier for split in SPLITS
               if (folder / f"{split}.jsonl").exists()
               for line in (folder / f"{split}.jsonl").read_text().splitlines()}
    seen, rows, in_earlier, repeated, short = set(), [], 0, 0, 0
    for r in load_all_v4(args.data):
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
        rows.append({"sha256": digest, "length_words": words, **{k: v for k, v in r.items() if k != "text"}})
    deal(rows)  # the stratum of a PELIC text is its first language, see build_manifests_v3.stratum

    args.out.mkdir(parents=True, exist_ok=True)
    for split in SPLITS:
        part = [r for r in rows if r["split"] == split]
        (args.out / f"{split}.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in part))
        print(f"{split}: {len(part)} texts in {len({r['group_key'] for r in part})} students",
              dict(Counter(r["l1"] for r in part).most_common(6)))
    print(f"{short} texts under {MIN_WORDS} words, {in_earlier} in earlier manifests and {repeated} repeated "
          f"texts left out")
    groups = defaultdict(set)
    for r in rows:
        groups[r["group_key"]].add(r["split"])
    print("students in both splits:", sum(len(s) > 1 for s in groups.values()))


if __name__ == "__main__":
    main()
