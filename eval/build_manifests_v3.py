"""Write the calib and test manifests of eval_plan_v3 (docs/evaluation/plan.md §11, item 5).

calib and test hold new texts only: the ICNALE essays, the OLMo essays on ELLIPSE topics and the OLMo
essays on the ICNALE statements. A text whose SHA 256 is in train (the manifests of eval_v1 and eval_v2) is
left out. Groups are dealt to the smaller split by the rule of eval_v1, within a stratum: the region for
ICNALE, the statement for the OLMo essays on the ICNALE statements and the whole source for the others.
Each stratum is shuffled with the seed f"{run.SEED}/{stratum}". No text is written to the manifests.

Usage: cd eval && ../.venv/bin/python build_manifests_v3.py
"""

import argparse
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from build_manifests import SPLITS, sha256
from corpora import load_all_v3
from detechum.normalize import normalize
from run import SEED


def stratum(r: dict) -> str:
    if r["source"] == "icnale":
        return f"icnale/{r['region']}"
    if r["source"] == "olmo_icnale":
        return f"olmo_icnale/{r['topic']}"
    if r["source"] == "pelic":  # eval_plan_v4; no source of eval_plan_v3 is affected
        return f"pelic/{r['l1']}"
    if r["source"] == "teccl":  # eval_plan_v5; no source of an earlier plan is affected
        return f"teccl/{r['school']}"
    return r["source"]


def deal(rows: list[dict]) -> None:
    by_stratum = defaultdict(lambda: defaultdict(list))
    for r in rows:
        by_stratum[stratum(r)][r["group_key"]].append(r)
    for name in sorted(by_stratum):
        groups = by_stratum[name]
        keys = sorted(groups)
        random.Random(f"{SEED}/{name}").shuffle(keys)
        size = Counter()
        for key in keys:
            split = min(SPLITS, key=lambda s: size[s])
            size[split] += len(groups[key])
            for r in groups[key]:
                r["split"] = split


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--data", type=Path, default=Path("../data/external"))
    ap.add_argument("--train", type=Path, nargs="+", default=[Path("manifests"), Path("manifests_v2")])
    ap.add_argument("--out", type=Path, default=Path("manifests_v3"))
    args = ap.parse_args()

    train = {json.loads(line)["sha256"] for folder in args.train for split in SPLITS
             for line in (folder / f"{split}.jsonl").read_text().splitlines()}
    records = load_all_v3(args.data)
    seen, rows, in_train, repeated = set(), [], 0, 0
    for r in records:
        digest = sha256(r["text"])
        if digest in train:
            in_train += 1
            continue
        if digest in seen:
            repeated += 1
            continue
        seen.add(digest)
        rows.append({"sha256": digest, "length_words": len(normalize(r["text"])[0].split()),
                     **{k: v for k, v in r.items() if k != "text"}})
    deal(rows)

    args.out.mkdir(parents=True, exist_ok=True)
    for split in SPLITS:
        part = [r for r in rows if r["split"] == split]
        (args.out / f"{split}.jsonl").write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in part))
        print(f"{split}: {len(part)} texts", dict(sorted(Counter((r["source"], r["label"]) for r in part).items())))
    print(f"{in_train} texts in train and {repeated} repeated texts left out")
    groups = defaultdict(set)
    for r in rows:
        groups[r["group_key"]].add(r["split"])
    print("groups in both splits:", sum(len(s) > 1 for s in groups.values()))


if __name__ == "__main__":
    main()
