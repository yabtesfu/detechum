# Evaluation version 4: results on test

Plan: [docs/evaluation/plan.md §12](../../docs/evaluation/plan.md), frozen by the tag `eval_plan_v4`. Test was
scored once, after the tag.

Detector under test: GPTTrace v8s 1B with the layout fix of eval_plan_v4 (blank lines between paragraphs and
Windows line endings become single line breaks; outer whitespace is stripped), and the calibration refitted on
the calib texts of eval_plan_v2 scored with the fix ([calibration.json](calibration.json), `--kind
student_essay`). M1 threshold: 7.734.

## Summary

| Check | Result | Outcome |
|---|---|---|
| (a) Learner gate: upper bound of PELIC texts labelled "Likely AI" at most 2% | 9 of 3,447 (0.3%, up to 0.5%) | **Passed** |
| (b) Chinese learners labelled as AI no more often than other learners | 5 of 691 against 4 of 2,756, one sided Fisher p = 0.020 | **Failed**: the gap of eval_v3 is still there |
| (c) Layout changes that keep the words | normalize undoes 4 of the 8 changes; joining lines raises scores | Reported, not a gate |
| (d) AI side on the test split of eval_plan_v2, texts already seen | AI student essays labelled as AI 88.3% to 87.7%; human student essays 15 to 30 of 3,967 | Reported, not a gate |

## (a) and (b): PELIC learner texts

[shipped_on_test.json](shipped_on_test.json), from `eval/check_shipped_v4.py --manifest
eval/manifests_v4/test.jsonl --scores results/eval_v4/pelic_test/scores.jsonl --calibration
results/eval_v4/calibration.json --m1 7.734`.

| Group | Texts | Labelled "Likely AI" | Upper bound (95%) | Above M1 |
|---|---|---|---|---|
| All | 3,447 | 9 (0.3%) | 0.5% | 6 |
| Chinese | 691 | 5 (0.7%) | 1.7% | 3 |
| Korean | 706 | 2 (0.3%) | 1.0% | 1 |
| Japanese | 257 | 1 (0.4%) | 2.1% | 1 |
| Arabic | 1,106 | 1 (0.1%) | 0.5% | 1 |
| Other first languages | 687 | 0 | | 0 |
| Paragraph task | 2,140 | 7 (0.3%) | 0.7% | 4 |
| Essay task | 1,307 | 2 (0.2%) | 0.6% | 2 |
| 400 words or more | 874 | 0 | 0.4% | 0 |
| No line break and no outer whitespace | 313 | 4 (1.3%) | 3.2% | 3 |

The threshold that flags 1% of these texts is 6.026, below M1.

Check (b) fails as it was written before the tag: the p value is under 0.05. The rate for Chinese learners is
low in absolute terms and under the gate of (a), and it is lower than in eval_v3 on ICNALE (2.3%). On calib
the gap looked gone (0 of 692); test does not confirm that. With 9 labelled texts in all, one or two texts move
the p value a lot, which is a reason to report the uncertainty, not to discount the result.

Looked at after the run, on texts now seen: texts with no line break are not more common among Chinese
learners (126 of 691, 18%) than among the others (531 of 2,756, 19%). These similar frequencies leave the
cause of the gap unresolved. Any cause found from here on is an exploration and needs new texts to be confirmed.

## (c) Layout changes on PELIC test

[layout_test_summary.json](layout_test_summary.json) and per text scores in [layout_test.jsonl](layout_test.jsonl),
from `eval/layout_test_v4.py`. Each change is applied to the text as stored. "Normalized back" means
`normalize` gives the same scoring text as for the text as stored, so the change cannot move the verdict.

| Change | Applies to | Normalized back | Scored | Median score shift | Verdict changed | To "Likely AI" | Crossed M1 up / down |
|---|---|---|---|---|---|---|---|
| S1 space added at the start | 3,447 | 3,447 | 0 | | 0 | 0 | 0 / 0 |
| N1 line break added at the start | 3,447 | 3,447 | 0 | | 0 | 0 | 0 / 0 |
| V1 blank lines made single line breaks | 1,918 | 1,918 | 0 | | 0 | 0 | 0 / 0 |
| V2 all line breaks made spaces | 2,790 | 70 | 2,720 | +1.12 | 152 | 12 | 8 / 1 |
| V3 indentation removed | 1,679 | 688 | 991 | −0.86 | 49 | 0 | 0 / 1 |
| V4 single line breaks made blank lines | 872 | 407 | 465 | −1.18 | 33 | 0 | 0 / 1 |
| V5 Windows line endings | 2,790 | 2,790 | 0 | | 0 | 0 | 0 / 0 |
| I4 four spaces after each line break | 2,790 | 885 | 1,905 | +0.10 | 82 | 3 | 3 / 2 |

* Added leading spaces or line breaks, removal of blank lines, and Windows line endings gave identical
  scoring text wherever they applied. Adding blank lines can still change indentation, as described below.
* Joining all lines into one paragraph (V2) raises the score of a learner text (median +1.12) and moved 12 of
  2,720 texts to "Likely AI". A writer who pastes a text without its line breaks can be labelled as AI where
  the same text with its paragraphs is not. This fits the higher rate of texts with no line break in the table
  above (4 of 313).
* V4 is scored for 465 texts although the fix turns blank lines into single line breaks: `normalize` also
  removes the indentation after a blank line, but keeps it after a single line break. Those texts lose their
  indentation, as in V3, and their scores fall.
* Most verdict changes are between "Likely human written" and "Can't tell reliably".

## (d) AI side: test split of eval_plan_v2 with the fix

[v2_test_fixed/comparison.json](v2_test_fixed/comparison.json), from `eval/compare_v2_calib_fixed.py
--manifest eval/manifests_v2/test.jsonl --after results/eval_v4/v2_test_fixed/scores.jsonl
--before-calibration results/eval_v2/calibration.json --calibration results/eval_v4/calibration.json
--m1-before 7.864 --m1-after 7.734`. Texts the fix leaves unchanged keep their eval_v2 score; 5,978 of
the measured texts got a new score. These texts were seen in eval_v2, so this is a measure on texts already seen and not a rerun of
eval_v2. The refit never used them. The eval_v2 column reproduces the [eval_v2 report](../eval_v2/report.md)
(3,116 of 3,302 AI texts and 22 of 4,300 human texts above M1).

This comparison includes texts under 150 words, which receive no verdict. The student essay denominators
are 1,735 AI and 3,967 human texts; 1,711 AI and 3,910 human essays meet the 150 word minimum.
The earlier 90.6% figure counts raw scores above the student essay M1 threshold of 7.096. The 88.3% baseline
here counts final "Likely AI" verdicts, after the interval and abstention checks. The M1 rows in this table
use each detector's threshold fitted on all text types, shown above.

| | eval_v2 | eval_v4 (fix and refit) |
|---|---|---|
| All texts: AI above M1 | 3,116 of 3,302 (94.4%), M1 7.864 | 2,856 of 3,302 (86.5%), M1 7.734 |
| All texts: AI labelled "Likely AI" | 3,062 (92.7%) | 2,787 (84.4%) |
| All texts: human labelled "Likely AI" | 15 of 4,300 (0.3%) | 19 of 4,300 (0.4%) |
| Student essays: AI above M1 | 1,561 of 1,735 (90.0%) | 1,532 of 1,735 (88.3%) |
| Student essays: AI labelled "Likely AI" | 1,532 (88.3%) | 1,521 (87.7%) |
| Student essays: human labelled "Likely AI" | 15 of 3,967 (0.4%) | 30 of 3,967 (0.8%, up to 1.1%) |
| Student essays: AUROC | 0.986 | 0.985 |

* Blank lines had raised AI scores as well as learner scores. Without them, 260 AI texts fall below M1 and
  none rise above it. Over all kinds of text, AI detection falls by about 8 points.
* For student essays, the use the student essay calibration is shipped for, AI detection barely moves, but
  human essays labelled as AI double, from 15 to 30. The refit moved the cut to win back AI essays, and that
  cost falls on human essays. It matches calib, where the refit took human student essays labelled as AI from
  12 to 24.

## Item 5: ICNALE essays of eval_v3 with the fix

Run on 6 Dec 2026 at the maintainer's request. These essays were seen in eval_v3, so this is a measure on texts
already seen and not a rerun of eval_v3; the refit never used them. Essays the fix leaves unchanged keep their
eval_v3 score (`seed_v2_calib_fixed.py --v3`, against the normalization of `eval_plan_v3`); 2,011 of 6,971
were scored again (`score_corpora.py --v3 --manifests eval/manifests_v3 --out results/eval_v4/v3_fixed`). Verdicts from
`eval/check_shipped_v3.py` with the student essay calibration: [shipped_on_test.json](v3_fixed/shipped_on_test.json)
and [shipped_on_calib.json](v3_fixed/shipped_on_calib.json). The "before" column reproduces the eval_v3 report
and the committed calib file.

| ICNALE | Test before | Test after | Calib before | Calib after |
|---|---|---|---|---|
| Learners labelled "Likely AI" | 16 of 2,585 (up to 1.0%) | 5 of 2,585 (up to 0.5%) | 19 of 2,586 | 5 of 2,586 |
| China | 9 of 397 | **0 of 397** | 13 of 397 | 1 of 397 |
| Other five EFL regions | 2 of 1,492 | 2 of 1,492 | 1 of 1,493 | 1 of 1,493 |
| China against the others, one sided Fisher p | 0.00003 | 1.0 | 0.00000002 | 0.38 |
| Native writers | 0 of 200 | **1 of 200** | 1 of 200 | **4 of 200** |
| AI essays labelled "Likely AI" | 561 of 566 (99.1%) | 553 of 566 (97.7%) | 586 of 591 | 576 of 591 |

* The Chinese gap of eval_v3 is gone on ICNALE. The fix changed 200 EFL essays, with a median score shift of
  −11.25: these are the essays that start with a space, found after eval_v3.
* No native essay changed score. The natives labelled as AI rose from 1 to 5 of 400 across both splits only
  because of the refitted calibration, the same cost seen in (d).
* So on ICNALE the Chinese gap was the leading space. On PELIC (check b) the texts were scored after the strip
  and the gap is smaller but present, so it has another cause, not yet known.

## Open

* The Chinese gap of (b) and the effect of joining lines in (c) need new texts before any change to the
  detector is claimed to fix them.
* The refit doubled human student essays labelled as AI in (d) and raised natives on ICNALE. A calibration that
  keeps the human rate of eval_v2 at some cost in AI detection is a choice for the next plan.
