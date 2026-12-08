# Evaluation version 5: results on test

Plan: [docs/evaluation/plan.md §13](../../docs/evaluation/plan.md), frozen by the tag `eval_plan_v5` on
`93e4506`. Test was scored once, after the tag (`score_corpora.py --v5 --splits test --manifests
eval/manifests_v5 --out results/eval_v5/test`). Checks from `eval/check_v5.py`:
[test_checks.json](test_checks.json).

Two detectors, one score per text (GPTTrace v8s 1B), both with `--kind student_essay`:

* **Candidate:** normalize with C1 (indentation removed after every line break) and
  [calibration.json](calibration.json), a byte copy of the eval_v2 calibration.
* **eval_v4:** the normalize of `eval_plan_v4` and the eval_v4 calibration, the detector shipped until now.

The two normalizers give the same scoring text for all 3,372 test texts, so the two detectors differ only in
their calibration.

## Summary

| Check | Result | Outcome |
|---|---|---|
| H1: TECCL texts labelled "Likely AI" by the candidate, upper bound at most 2% | 0 of 2,539 (up to 0.15%) | **Passed** |
| H2: no more TECCL texts labelled "Likely AI" than eval_v4 | candidate 0, eval_v4 1 | **Passed** |
| A1: AI detection lost against eval_v4, one sided upper bound at most 6% | 12 of 833 (1.4%, up to 2.3%) | **Passed** |

eval_v5 passes: all three checks pass.

## Correction, 8 Dec 2026

An audit of the saved scores (nothing scored again; no outcome above changes) found that two of the three checks
compare nested decisions. For a student essay, "Likely AI" is a score cutoff for each length band: 8.185 for 150
to 499 words and 10.277 for 500 words or more with the candidate's calibration, 7.403 in every band with
eval_v4's. Both detectors read the same score for every test text, and the candidate's cutoff is higher in every
band, so every text it labels as AI is also labelled AI by eval_v4.

* **H2 could not fail.** It is a description, not a check. "0 gained" in A1 holds by construction, and A1
  measures the AI essays lost to the higher cutoff.
* **H1 stands** as a real check: 0 of 2,539 TECCL texts at or above the cutoff.
* **C1 changed none of the 3,372 test texts**, so this test checked the calibration only.
* The gain in learner protection comes from a stricter operating point, not from a better separation of
  learners and AI. See [plan §9](../../docs/evaluation/plan.md), eval_v5.

## TECCL: 2,539 texts by Chinese learners

| | Candidate | eval_v4 |
|---|---|---|
| "Likely AI written or AI edited" | 0 (up to 0.15%) | 1 (0.04%, up to 0.22%) |
| "Can't tell reliably" | 19 | 44 |
| "Likely human written" | 2,520 | 2,494 |

* The one text eval_v4 labels as AI is a university text from Sichuan, of 200 to 399 words. No other region,
  school level, tier or length has a text labelled as AI by either detector.
* Henan, flagged on calib (4 of 159 under eval_v4), has 29 texts in test, none labelled as AI by either
  detector. With 29 texts the upper bound is 11.9%, so test neither confirms nor rules out the calib pattern.

## AI essays: 833 essays written for this test

Qwen 3.5 4B and Gemma 4 E4B, on the prompts, lengths and school levels of TECCL test texts; half in a plain
voice, half in the voice of a Chinese student learning English. Rates are "Likely AI" verdicts, with 95%
intervals.

| | Essays | Candidate | eval_v4 |
|---|---|---|---|
| All | 833 | 803 (96.4%, 94.9 to 97.6) | 815 (97.8%, 96.6 to 98.7) |
| Qwen 3.5 4B | 448 | 446 (99.6%) | 447 (99.8%) |
| Gemma 4 E4B | 385 | 357 (92.7%, 89.7 to 95.1) | 368 (95.6%, 93.0 to 97.4) |
| Plain voice | 396 | 396 (100%) | 396 (100%) |
| Learner voice | 437 | 407 (93.1%, 90.3 to 95.3) | 419 (95.9%, 93.6 to 97.5) |
| Under 200 words | 308 | 292 (94.8%) | 298 (96.8%) |
| 200 to 399 words | 452 | 441 (97.6%) | 444 (98.2%) |
| 400 words or more | 73 | 70 (95.9%) | 73 (100%) |

* Paired: 803 essays labelled AI by both, 12 by eval_v4 only, 0 by the candidate only. The loss of 1.4 points
  is smaller than the 3.6 points seen on calib.
* Every missed essay is in the learner voice: both detectors catch all 396 plain essays. The learner voice
  stays the weak spot, mostly for Gemma.
* The candidate labels 1 AI essay "Likely human written"; eval_v4 labels none. All other misses are "Can't
  tell reliably".

## Limits

* TECCL has Chinese learners only, so a gap between first languages cannot be measured here. It has no author
  id: groups join region, school level, tier and year, so one writer across years may be in calib and test.
* The AI essays come from two small local models. They are fresh to the detector, but the rates do not stand for
  larger or newer models, or for humanizers.
* Short AI essays (under 150 words) were left out by the rule; 65 of them were Gemma's. The AI essays run a
  little longer than the human texts they pair with.
* The calibration was chosen and checked with `--kind student_essay`. The general calibration in the same
  file (used without `--kind`) is the one of eval_v2 and was not checked by this plan.
