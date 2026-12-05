# Version 4 Phase 2: why do some human essays collapse? Written 5 Dec 2026, before any Phase 2 result

Already known (Phase 1, texts already seen): many human essays in the band 7.94 to 12, most of them by
Chinese ICNALE learners, fall far below 7.94 when any one sentence is removed; AI essays of the same score
do not.

Ruled out before this phase:

* A scoring mismatch: the saved scores and the variants go through the same normalize and scorer, and the
  saved scores were reproduced (alone, batched, on CPU).
* Memorised ICNALE text: the GPTTrace card and its training data card list no ICNALE; its human student
  essays are ASAP 2.0 and PIILO. The card names "formal or academic human prose by non-native writers" as a
  weak spot.

## Part A: learner metadata, no model

On every ICNALE essay of 150 words or more already scored (calib and test of eval_v3), the share above 7.94
by region, by proficiency level, by topic, and by region and level together. Question: is the Chinese rate
explained by level or topic? Reported as counts with exact 95% intervals; no test is decided on it.

## Part B: perturbation controls

Essays (all from band_stability.jsonl):

* collapse: human essays with stable_share below 0.5
* stable human: human essays with stable_share 0.5 or more
* AI: AI essays with score at most 10.5, the range where the human essays lie

Edits, with a fixed seed per essay; none removes a sentence:

* P0 the text unchanged (must give the saved score)
* P1 one word deleted, three times
* P2 two neighbouring words swapped, three times
* P3 two neighbouring sentences swapped, three times
* P4 one sentence repeated after itself, three times
* P5 all line breaks replaced by single spaces, once

For each group and edit: the share of edited texts still above 7.94, and the median score change.

Reading, fixed now:

* If collapse essays mostly fall below 7.94 after P1 or P2 (one word), while AI essays stay above, the high
  score is a fragile point and not carried by content: a word level smoothed score (Cohen et al. 2019) is
  the principled form of the Phase 1 rule.
* If they stay above 7.94 after P1, P2 and P3 but fell on sentence removal, the score rests on the full set
  of sentences being present, and sentence removal is the right probe.
* If P5 alone moves them below 7.94, the cause is layout, not wording.
* If P0 does not give the saved score, the phase stops.

This is exploration on texts already seen. It names a cause to test in version 4; it proves none.

## Part C, added 5 Dec 2026 after part B, before any part C score

Part B and a count without the model point to one cause: ICNALE files that begin with a space (233 of
5,571, all from China, Singapore and Pakistan) are labelled as AI far more often (36 of 233 against 11 of
5,338). Sentence removal and P5 both strip that space. `detechum score` does not strip it.

Test whether a leading space raises GPTTrace scores in general. Texts, all student essays of 150 words or
more already scored, with a fixed seed: all 233 ICNALE essays with a leading space; 150 ICNALE essays without
one; 100 other human essays; 100 AI essays. Each text is stripped of outer whitespace, then scored four
ways: stripped; one space before; one line break before; one space after.

Reading, fixed now: if one space before raises the score of human essays from other sources too, the cause
is a general input weakness of GPTTrace, and stripping outer whitespace before scoring is the fix for version
4 (which needs a new calibration, so it goes through the plan). If it raises only ICNALE essays, the cause is
specific to those texts and stays open.
