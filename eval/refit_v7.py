"""eval_plan_v7 (docs/evaluation/plan.md §15, item 12): refit the calibration of eval_v2 on the calib scores of the
current tool and choose the operating point of its student essay calibration on calib.

Scores, none taken here: the calib texts of eval_plan_v2 with the fixed scores of eval_v4, and the C1 scores of
eval_v5 where C1 changes the text. The fit is the code, seed, texts and choices of eval_v2 (`run_v2.py`,
`refit_v4.py`); the same procedure on the original eval_v2 scores must give results/eval_v2/calibration.json again.

Student essay tau: candidates 0.50 to 0.95 in steps of 0.05. A candidate is allowed when, on calib with current
scores, it labels at most 12 of the 4,197 human student essays of eval_plan_v2 "Likely AI", and no more PELIC calib
and no more TECCL calib texts than the shipped file (results/eval_v5/calibration.json). The allowed candidate with
the smallest tau is chosen; with none, no calibration file is written.

Writes results/eval_v7/refit_selection.json and, when a candidate is chosen, results/eval_v7/calibration.json.

Usage (from ~/Projects/detechum): .venv/bin/python eval/refit_v7.py
"""

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, "eval")
from check_shipped_v3 import LIKELY_AI  # noqa: E402
from compare_v2_calib_fixed import verdict  # noqa: E402
from run import evaluate, load_rows, load_thresholds  # noqa: E402
from run_v2 import ATTACKED, KIND  # noqa: E402
from detechum.calibration import Calibrator, brier_score, expected_calibration_error  # noqa: E402
from detechum.cli import select_kind  # noqa: E402
from detechum.normalize import NORMALIZER_VERSION  # noqa: E402
from detechum.verdict import Verdict  # noqa: E402

V2_MANIFEST = Path("eval/manifests_v2/calib.jsonl")
V2_SCORES, FIXED = Path("results/eval_v2/scores.jsonl"), Path("results/eval_v4/v2_calib_fixed/scores.jsonl")
C1_SCORES = Path("results/eval_v5/layout_c1_calib.jsonl")
PELIC = (Path("eval/manifests_v4/calib.jsonl"), Path("results/eval_v4/scores_fixed.jsonl"))
TECCL = (Path("eval/manifests_v5/calib.jsonl"), Path("results/eval_v5/teccl/scores.jsonl"))
SHIPPED, OUT = Path("results/eval_v5/calibration.json"), Path("results/eval_v7")
TAUS = [round(0.50 + 0.05 * i, 2) for i in range(10)]
BUDGET, C1_IN_V2 = 12, 46
FIELDS = ("scorer", "ai_score", "truncated")


def read_scores(path: Path) -> dict:
    return {r["sha256"]: {k: r[k] for k in FIELDS} for r in map(json.loads, path.read_text().splitlines())}


def with_c1(scores: dict, corpus: str, expected: int | None = None) -> dict:
    """`scores` with the C1 score of every text of `corpus` that C1 changes."""
    c1 = {r["sha256"]: {k: r[k] for k in FIELDS}
          for r in map(json.loads, C1_SCORES.read_text().splitlines()) if r["corpus"] == corpus}
    assert c1.keys() <= scores.keys(), f"C1 scores of {corpus} texts that have no score to replace"
    assert expected is None or len(c1) == expected, f"{len(c1)} C1 scores of {corpus}, expected {expected}"
    return scores | c1


def fit(scores: dict, t: dict) -> dict:
    """The calibration file of eval_v2's procedure on these scores: all texts, and student essays as a kind."""
    calib = load_rows(V2_MANIFEST, scores)
    for r in calib:
        if "attacked" in r["flags"]:
            r["label"] = ATTACKED
    _, calibration, _ = evaluate(calib, [dict(r) for r in calib], t)
    kind_rows = [r for r in calib if r["domain"] == KIND]
    _, kind_calibration, _ = evaluate(kind_rows, [dict(r) for r in kind_rows], t)
    calibration["kinds"] = {KIND: {k: v for k, v in kind_calibration.items() if k != "scorer"}}
    return calibration


def fitted_part(cal: dict) -> str:
    """What the fit decides, without the names and descriptions, for comparing two files."""
    keep = ("scorer", "tau", "target_fpr", "calibrator", "conformal")
    part = {k: cal[k] for k in keep} | {"kind": {k: cal["kinds"][KIND][k] for k in keep if k != "scorer"}}
    return json.dumps(part, sort_keys=True)


def rows(manifest: Path, scores: dict, keep=lambda r: True) -> list:
    return [r | scores[r["sha256"]] for r in map(json.loads, manifest.read_text().splitlines()) if keep(r)]


def counts(group: list, cal: dict) -> dict:
    return dict(Counter(verdict(r, r["length_words"], cal) for r in group))


def main():
    t = load_thresholds(Path("eval/config/thresholds.yaml"))
    v2_file = json.loads(Path("results/eval_v2/calibration.json").read_text())
    if fitted_part(fit(read_scores(V2_SCORES), t)) != fitted_part(v2_file):
        raise SystemExit("the procedure does not give results/eval_v2/calibration.json again on the eval_v2 scores")
    if SHIPPED.read_bytes() != Path("results/eval_v2/calibration.json").read_bytes():
        raise SystemExit(f"{SHIPPED} is not the frozen copy of eval_v2's")
    print("procedure reproduces eval_v2", flush=True)

    fixed = read_scores(FIXED)
    current = with_c1(fixed, "v2", C1_IN_V2)
    essay = lambda r: r["domain"] == KIND  # noqa: E731
    shipped = select_kind(json.loads(SHIPPED.read_text()), KIND)
    check = rows(V2_MANIFEST, fixed, essay)
    human_fixed = [r for r in check if r["label"] == "human"]
    if counts(human_fixed, shipped).get(LIKELY_AI) != BUDGET:
        raise SystemExit("the shipped file does not give the 12 of 4,197 of plan §13 on the fixed scores")

    v2 = rows(V2_MANIFEST, current, essay)
    human = [r for r in v2 if r["label"] == "human"]
    ai = [r for r in v2 if r["label"] == "ai" and "attacked" not in r["flags"]]
    pelic = rows(PELIC[0], with_c1(read_scores(PELIC[1]), "pelic"))
    teccl = rows(TECCL[0], read_scores(TECCL[1]))
    groups = {"v2_human": human, "v2_ai": ai, "pelic_calib": pelic, "teccl_calib": teccl}

    refit = fit(current, t)
    refit |= {"name": "calibration_eval_v7", "normalizer": NORMALIZER_VERSION, "description": (
        "The calibration of eval_v2 fitted again on the same calib texts, with the scores of the current normalizer "
        "(the layout fix of eval_plan_v4 and C1 of eval_plan_v5). See docs/evaluation/plan.md §15, item 12.")}

    def candidate(tau: float) -> dict:
        kind = dict(refit["kinds"][KIND], tau=tau)
        return select_kind(dict(refit, kinds={KIND: kind}), KIND)

    def measure(cal: dict) -> dict:
        out = {name: counts(g, cal) for name, g in groups.items()}
        return out | {"likely_ai": {name: c.get(LIKELY_AI, 0) for name, c in out.items()},
                      "ai_likely_human": out["v2_ai"].get(Verdict.LIKELY_HUMAN.value, 0)}

    base = measure(shipped)
    table = {}
    for tau in TAUS:
        m = measure(candidate(tau))
        m["allowed"] = (m["likely_ai"]["v2_human"] <= BUDGET
                        and m["likely_ai"]["pelic_calib"] <= base["likely_ai"]["pelic_calib"]
                        and m["likely_ai"]["teccl_calib"] <= base["likely_ai"]["teccl_calib"])
        table[f"{tau:.2f}"] = m
    allowed = [tau for tau in TAUS if table[f"{tau:.2f}"]["allowed"]]
    chosen = allowed[0] if allowed else None

    def probability(cal: dict) -> dict:
        model = Calibrator.from_dict(cal["calibrator"])
        p = [model.predict(r["ai_score"])[0] for r in human + ai]
        y = [0] * len(human) + [1] * len(ai)
        return {"ece": expected_calibration_error(p, y, t["m2_ece_bins"]), "brier": brier_score(p, y)}

    report = {"in_sample": True, "texts": {name: len(g) for name, g in groups.items()},
              "budget_v2_human": BUDGET, "shipped": base, "candidates": table, "chosen_tau": chosen,
              "general_tau": refit["tau"],
              "p_ai_on_current_calib_student_essays": {"shipped": probability(shipped),
                                                       "refit": probability(candidate(chosen or 0.5))}}
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "refit_selection.json").write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n")
    if chosen is not None:
        refit["kinds"][KIND] |= {"tau": chosen, "name": f"calibration_eval_v7/{KIND}", "description": (
            "Fitted only on the student essays of the calib split of eval_plan_v2, with the scores of the current "
            f"normalizer; tau {chosen} chosen on calib by the rule of plan §15, item 12. Use it only for texts that "
            "are student essays; the tool does not check this.")}
        (OUT / "calibration.json").write_text(json.dumps(refit, indent=1) + "\n")

    print("texts", report["texts"])
    print("shipped", base["likely_ai"], "AI labelled human", base["ai_likely_human"])
    for tau, m in table.items():
        print(f"  tau {tau}", m["likely_ai"], "AI labelled human", m["ai_likely_human"],
              "allowed" if m["allowed"] else "")
    print("chosen tau", chosen, "| general tau", refit["tau"])
    print("P(AI) on current calib student essays", report["p_ai_on_current_calib_student_essays"])


if __name__ == "__main__":
    main()
