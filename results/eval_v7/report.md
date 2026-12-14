# Evaluation version 7: results

Plan: [docs/evaluation/plan.md §15](../../docs/evaluation/plan.md), frozen by the tag `eval_plan_v7` on
`f285ce4`. The detector checked is GPTTrace v8s 1B, normalize with C1, and the refitted calibration
[results/eval_v7/calibration.json](calibration.json) (plan §15, item 12) with `--kind student_essay`. The
shipped student essay calibration ([eval_v5](../eval_v5/calibration.json)) and [eval_v4](../eval_v4/calibration.json)
are reported beside it. Test was scored and checked once, on 14 Dec 2026, from the tagged commit:
[test/scores.jsonl](test/scores.jsonl), [test/checks.json](test/checks.json).

Human texts: the BAWE corpus (Nesi and Gardner), Oxford LLDS item 20.500.14106/2539, under CC BY-NC-SA 3.0 and
the conditions written in its files. Assessed assignments written at Warwick, Reading and Oxford Brookes from 2000
to 2007, with every text of the 242 students that GEDE holds left out. This repository holds hashes, counts and
scores of these texts, never the texts or their titles.

> The data in this study come from the British Academic Written English (BAWE) corpus, which was developed at the
> Universities of Warwick, Reading and Oxford Brookes under the directorship of Hilary Nesi and Sheena Gardner
> (formerly of the Centre for Applied Linguistics [previously called CELTE], Warwick), Paul Thompson (Department of
> Applied Linguistics, Reading) and Paul Wickens (Westminster Institute of Education, Oxford Brookes), with funding
> from the ESRC (RES-000-23-0800).

## Gates: passed

| Gate | Rule | Result |
|---|---|---|
| B1 | Non-native texts labelled "Likely AI": two sided 95% upper bound at most 2% | 0 of 454, up to 0.81% (fails at 4) |
| B2 | Each first language with at least 50 non-native texts: one sided 95% lower bound at most 1% | Chinese: 0 of 181, lower bound 0 |

## Human texts

| | Texts | Students | Refit (gated) | Shipped (eval_v5) | eval_v4 |
|---|---|---|---|---|---|
| Non-native, "Likely AI" | 454 | 128 | **0** (up to 0.81%) | 0 | 4 |
| Non-native, "Can't tell reliably" | | | 7 | 4 | 13 |
| Native, "Likely AI" | 917 | 219 | **1** (up to 0.61%) | 0 | 4 |
| Native, "Can't tell reliably" | | | 12 | 5 | 23 |

* Every other human text is labelled "Likely human written". No text is without a verdict: all have 302 words or
  more, and all but 13 have 500 or more.
* Non-native minus native rate under the refit: -0.11 points, 95% Newcombe interval -0.62 to 0.73 points.
* The one native text labelled AI is a first year methodology recount; the shipped file gives it "Can't tell
  reliably".
* No first language, level, genre or education code has a non-native text labelled AI. Hindi has the most
  "Can't tell reliably" verdicts: 4 of 12 texts (2 under the shipped file).
* The refit gives "Can't tell reliably" to more human texts than the shipped file: 19 against 9 of 1,371.

## AI essays

900 essays, all kept by the screen: 150 BAWE titles, each written by three small local models in a plain voice and
in the voice of a student of the same first language as the paired human text.

| Generator | Essays | Refit "Likely AI" | Shipped | eval_v4 | Refit "Likely human written" |
|---|---|---|---|---|---|
| Qwen 3.5 4B (reference) | 300 | 295 (98.3%) | 290 | 299 | 0 |
| Phi 4 mini 3.8B | 300 | 300 (100%) | 299 | 300 | 0 |
| Granite 4 micro | 300 | 292 (97.3%) | 284 | 298 | 2 |
| **All** | 900 | **887 (98.6%, 97.5 to 99.2%)** | 873 (97.0%) | 897 (99.7%) | 2 |

* By voice, under the refit: plain 446 of 450, student voice 441 of 450. The 2 essays labelled "Likely human
  written" are Granite essays in a student's voice.
* Against the reference, on the same prompt and voice, no difference is shown for Phi or Granite in either voice
  (plan §15, item 6). Phi is labelled AI where Qwen is not in 5 pairs, never the other way round.
* Markdown, recorded but not flagged: Granite essays without markdown 197 of 204, with markdown 95 of 96. Qwen
  wrote markdown in all 300 and Phi in 286, so the comparison exists only for Granite.
* Without the flagged essays (a word count line or cut off by the token budget): Qwen 245 of 250, Phi 116 of 116,
  Granite 242 of 250.
* AUROC against the non-native texts, a secondary number: 0.9996 to 1.0000 for every generator and voice.

## Reading

Plan §15, item 8: the human gates pass and no new family is detected less often than the reference, so the
detector is kept, and the next plan checks the general calibration on fresh text.

Against the shipped file, the refit labels 14 more AI essays as AI on these texts, labels 1 more native text as AI
and gives "Can't tell reliably" to 10 more human texts. Its P(AI) and interval are fitted on scores the current
tool computes; those of the shipped file are not (plan §15, item 11).

## Limits

* The human texts are 2000 to 2007 assignments at three British universities, 1,358 of 1,371 over 500 words. The
  scorer reads only the first 512 tokens, so it saw the start of 1,369 of the 1,371 texts. Short learner essays are
  not tested here.
* Only Chinese has 50 non-native texts. Other first languages have between 1 and 29, too few for a narrow
  interval.
* Clopper Pearson intervals treat texts as independent; students wrote 3.5 test texts on average. No student has
  a non-native text labelled AI, so this does not change B1 or B2.
* The prompts use assignment titles, not the original briefs. The AI essays come from three small local models
  at 4 bit; the results say nothing of larger or commercial models, of humanizers or of human editing.
* The general calibration of the refit (without `--kind`, tau 0.678) was not tested.
* `eval/refit_v7.py` at the tag imports `NORMALIZER_VERSION`, which reached `main` in #32, merged after the tag
  (`16e82d7`). Rerun the refit from that commit or later. The scoring and the checks do not use it; the scores do
  not depend on it.
