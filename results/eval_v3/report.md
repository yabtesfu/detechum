# eval_v3: the shipped detector on new essays

Run once on the test split of eval_plan_v3, on 4 Dec 2026 at 18:17 UTC, from the tagged commit `686b2b7`
(tag `eval_plan_v3`) by `eval/run_v3.py`. Plan: [docs/evaluation/plan.md](../../docs/evaluation/plan.md) §11.

## What was measured

No trained head was adopted (plan §11, item 2), so this run measures the detector that users get today:
GPTTrace v8s 1B with the student essay calibration of eval_v2, as `detechum score --kind student_essay`
applies it. Nothing was refitted on the new texts except the M1 threshold, which came from calib.

The test split holds texts excluded from earlier evaluation splits. The deviations below record the
scoring and score exposure before the tag.

* 2,785 human essays of ICNALE, written around 2012: learners of English in six EFL regions (China,
  Indonesia, Japan, Korea, Taiwan, Thailand) and four ESL regions (Hong Kong, Pakistan, the Philippines,
  Singapore), and English native speakers. Each writer wrote on a part-time job for college students and on
  smoking in restaurants.
* 566 AI essays of OLMo 2 1B Instruct, of 150 words or more: 283 on ELLIPSE topics and 283 on the two ICNALE
  statements, in plain, learner, grade and humanlike voices.

All counts below are texts of 150 words or more. Intervals are 95% Clopper Pearson intervals.

## Results

| | Labelled "Likely AI written or AI edited" | Rate (95% interval) |
|---|---|---|
| AI essays | 561 of 566 | 99.1% (98.0 to 99.7) |
| Human essays | 16 of 2,785 | 0.6% (0.3 to 0.9) |
| EFL learners | 11 of 1,889 | 0.6% (0.3 to 1.0) |
| ESL learners | 5 of 696 | 0.7% (0.2 to 1.7) |
| Native speakers | 0 of 200 | 0.0% (0.0 to 1.8) |

The other 5 AI essays got "Can't tell reliably", as did 99 human essays. AI essays in the learner voice were
the hardest: 56 of 58 and 84 of 87 caught; every other voice was caught in full.

**M1:** at the raw score threshold that flags 1% of the human essays of calib (7.94), 562 of 566 AI essays
(99.3%) and 19 of 2,785 human essays (0.7%) were above it.

**M3, the gate for English learners, passed.** Learners: 16 of 2,585, upper bound 1.0%, below the limit of
2%, and below 1.5 times the upper bound of native speakers (1.8%).

## By region

| Region | Labelled AI | Rate (95% interval) |
|---|---|---|
| China | 9 of 397 | 2.3% (1.0 to 4.3) |
| Singapore | 5 of 199 | 2.5% (0.8 to 5.8) |
| Japan | 1 of 399 | 0.3% (0.0 to 1.4) |
| Korea | 1 of 299 | 0.3% (0.0 to 1.8) |
| Hong Kong, Indonesia, Pakistan, the Philippines, Taiwan, Thailand | 0 of 1,291 | 0.0% |
| Native speakers | 0 of 200 | 0.0% (0.0 to 1.8) |

## The two checks fixed before the tag

* **(a) Chinese learners are labelled as AI more often than the learners of the other five EFL regions.
  Confirmed.** 9 of 397 (2.3%) against 2 of 1,492 (0.1%), one sided Fisher exact p = 0.00003. The finding of
  calib holds on new writers.
* **(b) Learner essays with at least 2 template phrases are labelled as AI more often. Not confirmed.** 1 of
  265 (0.4%) against 15 of 2,320 (0.6%), p = 0.82. The exam template explanation, which came from reading
  calib essays, does not hold on test. The cause of the higher rate for Chinese learners is not known.

## Seen after the tag, not tested

Singapore, an ESL region, had 5 of 199 essays labelled as AI (2.5%); on calib it had 3 of 200. This was not
a check fixed before the tag, so it is a lead for the next plan, not a result.

## Deviations

* The scoring of test was started before the tag, by mistake, and paused after 160 of the
  3,480 test texts (recorded in plan §11, item 6).
* During the review before the tag, a verification command printed a diff that contained the score file,
  with those 160 raw test scores and no labels. No metric was computed from them and no rule was changed. This
  is recorded on the branch `docs/v3-freeze-timing` (commit `a5ed384`), which was not merged before the tag.
* The run log says "with uncommitted changes". The only change was `results/eval_v3/scores.jsonl`, which held
  the test scores not yet committed; the code was that of the tag.

## Limits

* Every AI essay came from one small model, OLMo 2 1B, which GPTTrace catches easily. 99.1% says nothing
  about larger or newer models; eval_v2 measured those (90.6% of AI student essays).
* The learners are from ten Asian regions only, and they wrote on two topics under timed conditions.
* 99 human essays (3.6%) got "Can't tell reliably". That label accuses no one, but it gives the writer no
  clear answer either.

## Files

`metrics.json` (every count and interval), `predictions.jsonl` (raw score, verdict and template phrase
count per text, no text), `run_log.jsonl`. Inputs by SHA 256: calib manifest `353d7145…`, test manifest
`f66d6a0d…`, scores `902212bc…`, calibration `3d75c7ea…`.
