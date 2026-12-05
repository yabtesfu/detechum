# Exploration for version 4: why Chinese learners were labelled as AI more often

Done on 5 Dec 2026, on texts already seen (eval_v2 and eval_v3), after the eval_v3 run. Nothing here is a
frozen result. The rules of each part were written before its scores were read
([phase 1](rules_phase1.md), [phase 2](rules_phase2.md)).

## Result

**Some ICNALE files start with a space, and one leading space raises GPTTrace's score of a learner's essay
by about 10.** In this exploration, leading whitespace explains most of the higher rate for Chinese learners
in eval_v3.

* ICNALE essays that start with a space: 36 of 233 above the M1 threshold (7.94). Essays without one: 11 of
  5,338. The 233 are 200 of the 794 Chinese essays, 20 Singaporean and 13 Pakistani ones.
* Chinese essays without a leading space: 1 of 594 above 7.94, like the other regions.
* On the test split of eval_v3, 13 of the 16 human essays labelled as AI started with a space: all 9
  Chinese ones and 4 of the 5 Singaporean ones.
* With the space stripped, none of the 233 scores above 7.94.
* One space added before a stripped text raised the score by a median of 11.1 (ICNALE essays that had
  one), 9.7 (other ICNALE essays) and 10.0 (ELLIPSE essays), but 2.8 for Ghostbuster human essays (10),
  -0.1 for GEDE human essays (7) and 1.0 for AI essays. A line break before raised it by about 1; a space
  after did nothing.

`detechum score` now strips outer whitespace before scoring (PR #19). That fix is not yet measured on new
texts.

## How it was found

1. **Phase 1, stability.** In the band 7.94 to 12, many human essays fell far below 7.94 when any one
   sentence was removed; AI essays did not. A rule using this did better than a raised threshold fixed on
   the discovery half (confirmation half: 27 of 55 human essays removed and 178 of 181 AI essays kept,
   against 17 and 167). **This is withdrawn as a finding about the method:** the sentence removal code
   strips the text, so every variant also lost the leading space.
2. **Phase 2, part A (no model).** Proficiency level and topic do not explain the Chinese rate (level
   B1_1: 22 of 460 Chinese against 0 of 1,176 for the other EFL regions), and the flags do not cluster by
   writer.
3. **Part B, small edits.** Deleting or swapping a word, swapping two sentences or repeating one barely moved
   the falling essays (median change -0.1 to -0.3). Joining the lines, which also strips the text, dropped
   36 of 41 below 7.94 (median -13.5). The model card and its training data card list no ICNALE text.
4. **Part C, leading space.** The numbers above.

## Limits

* Texts already seen. Ghostbuster and GEDE human samples are small (10 and 7).
* Why a leading space has this effect inside the model is not known; it matches the model card's own
  weak spot, "formal or academic human prose by non-native writers".
* 124 AI texts of the v2 calibration (GEDE and Liang) start with whitespace, and no human text does. Their
  scores, and the AI detection rates of earlier reports for those sources, may be about 1 higher than
  with the fix.

## Files

`band_stability.jsonl`, `perturb.jsonl` and `leading_space.jsonl` hold hashes and scores, no text. They were
made by the scripts in `eval/explore_v4/` using the normalization and scoring code from commit `8efeac6`,
before the fix. Reproducing them requires that normalization behavior: the current `normalize` strips the
text, which changes the samples and scores. `eval/explore_v4/phase1_compare.py`
and `eval/explore_v4/summarise_phase2.py` print every number above without the model.
