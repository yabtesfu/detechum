# The eval_v7 refit on learner texts already seen

Plan: [docs/evaluation/plan.md §16, item 1](../../docs/evaluation/plan.md), written on 14 Dec 2026 before any
verdict of the refit on these texts was computed. From `eval/refit_seen_v8.py`:
[refit_seen.json](refit_seen.json). No text was scored: the scores are the saved ones of eval_v5 (TECCL test)
and of eval_v4 and eval_v6 (PELIC test, with C1). These are **texts already seen**, so nothing here is a gate.
The shipped file gives its published counts again on the same scores.

All three detectors are `--kind student_essay`: the refit (`results/eval_v7/calibration.json`, recommended since
14 Dec 2026), the file shipped before it (eval_v5) and eval_v4.

## Learner texts

| | Texts | Refit "Likely AI" | Shipped | eval_v4 | Refit "Can't tell" | Shipped "Can't tell" |
|---|---|---|---|---|---|---|
| TECCL, Chinese learners | 2,539 | **0** (up to 0.15%) | 0 | 1 | 44 | 19 |
| PELIC, 11 first languages | 3,447 | **0** (up to 0.11%) | 3 | 7 | 126 | 65 |

* The refit labels no learner text of either corpus as AI. On PELIC the 3 texts the shipped file labels AI (2
  Chinese, 1 Japanese) get "Can't tell reliably" from the refit.
* It gives "Can't tell reliably" to about twice as many learner texts: 44 against 19 on TECCL, 126 against 65
  on PELIC (3.7% against 1.9%). Every move between the two files goes from a verdict to "Can't tell"; none
  goes the other way.
* The extra "Can't tell" verdicts are in essays under 500 words, most of them 150 to 249 words: TECCL 35
  against 13 there, PELIC 86 against 35. No text of 500 words or more changes verdict.

## AI essays (TECCL test)

| Generator and voice | Essays | Refit "Likely AI" | Shipped | eval_v4 |
|---|---|---|---|---|
| Qwen 3.5 4B, plain | 223 | 223 | 223 | 223 |
| Qwen 3.5 4B, Chinese learner's voice | 225 | 222 | 223 | 224 |
| Gemma 4 E4B, plain | 173 | 173 | 173 | 173 |
| Gemma 4 E4B, Chinese learner's voice | 212 | **153 (72.2%)** | 184 (86.8%) | 195 (92.0%) |
| **All** | 833 | **771 (92.6%, 90.6 to 94.3%)** | 803 (96.4%) | 815 (97.8%) |

* The refit catches 32 fewer AI essays than the shipped file; 31 of them are Gemma essays in a Chinese
  learner's voice. Those essays get "Can't tell reliably", not "Likely human written": the refit labels no
  essay here as human.
* As for learner texts, the loss is in short essays: 501 of 556 essays of 150 to 249 words caught, against 533.

## Reading

Plan §16, item 1: the refit labels no more learner texts as AI than the shipped file on either corpus (0 against
0 and 0 against 3), so the reading rule asks for no note. The cost the rule did not cover is reported here and
in results.md: on short essays the refit says "Can't tell reliably" more often, for learners and for AI essays in
a learner's voice. It keeps learners from being labelled AI by declining more verdicts, not by separating them
better, the same trade eval_v5 made with a stricter cutoff.

On BAWE (eval_v7: long texts, scored on their first 512 tokens) the refit caught more AI essays than the shipped
file. On these short essays it catches fewer. Neither result is a test of the other.

## Limits

* Texts already seen: TECCL test was scored and read for eval_v5, PELIC test for eval_v4 and eval_v6.
* The AI essays come from two small local models; the learner voice essays imitate Chinese learners only.
* TECCL and PELIC allow scores and counts only; no text is published.
