# Evaluation version 6: results

Plan: [docs/evaluation/plan.md §14](../../docs/evaluation/plan.md), frozen by the tag `eval_plan_v6` on
`fad27b9`. The detector checked is the one shipped for student essays since eval_v5: GPTTrace v8s 1B, normalize
with C1, [results/eval_v5/calibration.json](../eval_v5/calibration.json), `--kind student_essay`. eval_v4 is
shown for reference.

## PELIC by first language (texts already seen)

Plan §14, item 4. PELIC test was scored and read for eval_v4, so these are **texts already seen**, reported
without a gate. The shipped detector was never run on them before, and eval_v4 named only four first languages.
From `eval/pelic_l1_v6.py`: [pelic_l1.json](pelic_l1.json). C1 changes the scoring text of 991 of the 3,447
texts (indented paragraphs); those were scored again ([pelic_c1/scores.jsonl](pelic_c1/scores.jsonl)), the
others keep their eval_v4 score. eval_v4 reproduces its published 9 of 3,447.

"Likely AI" verdicts, with the upper end of the 95% interval:

| First language | Texts | Shipped (eval_v5) | eval_v4 |
|---|---|---|---|
| All | 3,447 | 3 (up to 0.25%) | 9 (up to 0.50%) |
| Arabic | 1,106 | 0 (up to 0.33%) | 1 |
| Korean | 706 | 0 (up to 0.52%) | 2 |
| Chinese | 691 | 2 (up to 1.04%) | 5 |
| Japanese | 257 | 1 (up to 2.15%) | 1 |
| Spanish | 177 | 0 (up to 2.06%) | 0 |
| Thai | 146 | 0 (up to 2.49%) | 0 |
| Turkish | 92 | 0 (up to 3.93%) | 0 |
| Taiwanese | 55 | 0 (up to 6.49%) | 0 |
| Portuguese | 52 | 0 (up to 6.85%) | 0 |
| French | 50 | 0 (up to 7.11%) | 0 |
| "Other", as recorded by PELIC | 34 | 0 (up to 10.28%) | 0 |
| First languages with under 30 texts, pooled | 81 | 0 (up to 4.45%) | 0 |

* Paired: the 3 texts the shipped detector labels as AI are also labelled AI by eval_v4; eval_v4 labels 6
  more. No text is labelled AI by the shipped detector alone.
* "Can't tell reliably" falls from 161 texts under eval_v4 to 65, and from 30 to 11 for Chinese learners.
* Of the 991 texts that C1 changes, none is labelled AI by the shipped detector (3 by eval_v4).
* Most of the drop from 9 to 3 comes from the calibration, not from C1. Changing only the calibration (old
  normalize, saved eval_v4 scores) gives 4 texts labelled AI; changing only the normalize (C1 scores, eval_v4
  calibration) gives 7. Audit calculation of 8 Dec 2026 from the same score files.
* Chinese learners still have 2 of the 3 texts labelled as AI. With counts this small, no gap between first
  languages can be confirmed or ruled out; no test of a gap was planned here.
* With 182 texts or fewer, a group with no text labelled AI still has an upper bound above 2%; for
  those first languages the result says little on its own.

## AI essays in a learner's voice (calib)

Plan §14, item 3, on calib only. 582 essays by Qwen 3.5 4B and Gemma 4 E4B in the voice of a Chinese student,
against 2,474 TECCL calib texts: AUROC 0.9998. The shipped detector labels 552 as AI, eval_v4 568. Corrected on
8 Dec 2026: read by the length bands the verdict uses, only 15 of the 30 essays it misses score at or below the
highest learner essay of their band; the other 15 score above every learner essay of their band and are missed
because the cutoff is conservative. In sample. Details: [learner_calib.json](learner_calib.json) and plan §14,
item 3.

## CLC FCE (results held)

Plan §14, item 2. FCE test was scored and checked once after the tag. Its licence asks for Cambridge's written
consent before aggregated statistics are published, and Cambridge has not replied yet. The results stay off
this repository until it does.

## Limits

* PELIC test texts are texts already seen: eval_v4 scored and read them. C1 was chosen in eval_plan_v5 on
  PELIC calib, not on these texts.
* PELIC writers are students of the English Language Institute of the University of Pittsburgh, 2006 to
  2012. Most first languages have too few texts for a narrow interval.
* The AI essays come from two small local models.
