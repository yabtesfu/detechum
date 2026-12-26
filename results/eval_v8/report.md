# Evaluation version 8: the general calibration on fresh text

Plan: [docs/evaluation/plan.md §16, item 2](../../docs/evaluation/plan.md), frozen by the tag `eval_plan_v8` on
`5806ecb`. The detector checked is GPTTrace v8s 1B, normalize with C1, and the general calibration (without
`--kind`) of the eval_v7 refit, [results/eval_v7/calibration.json](../eval_v7/calibration.json). The general
calibration of [eval_v4](../eval_v4/calibration.json), recommended for other texts until now, is reported beside
it. Test was scored once, on 26 Dec 2026, on CPU in fp32, from the tagged commit, and checked once:
[general_test/scores.jsonl](general_test/scores.jsonl), [general_test/checks.json](general_test/checks.json).
The first item of this plan, the refit on learner texts already seen, has its own
[report](refit_seen.md).

Human texts, all written before 30 Nov 2022:

* English Language Learners, Travel, The Workplace and Seasoned Advice (Stack Exchange), questions and answers
  first posted from 2018, from the dump of April 2024 on the Internet Archive, under CC BY-SA 3.0 and 4.0;
* English Wikinews articles of 2005 to 2022, from the dump of 1 Dec 2026, under CC BY 2.5 since 25 Sep 2005
  and in the public domain before.

This repository holds hashes, post and page identifiers, counts and scores of these texts, never the texts.

## Gates: passed

| Gate | Rule | Result |
|---|---|---|
| G1 | All human texts labelled "Likely AI": two sided 95% upper bound at most 2% | 3 of 1,600, up to 0.55% (fails at 22) |
| G2 | Learners (ELL questions) labelled "Likely AI": the same bound | 2 of 600, up to 1.20% (fails at 6) |

Both calibrations pass both gates with the same counts.

## Human texts

| Group | Texts | Refit "Likely AI" | Refit "Can't tell reliably" | eval_v4 "Likely AI" |
|---|---|---|---|---|
| Learners: ELL questions | 600 | **2** (up to 1.20%) | 13 | 2 |
| Other writers: Travel, The Workplace, Seasoned Advice | 600 | **1** | 16 | 1 |
| News: Wikinews | 400 | **0** | 8 | 0 |
| **All** | 1,600 | **3** (0.19%, up to 0.55%) | 37 | 3 |

* The two files give the same verdict to every one of the 1,600 human texts. On human writing this test does
  not tell them apart.
* The 3 texts labelled AI are all questions under 500 words: two ELL questions (160 and 265 words) and one
  question on The Workplace (178 words). No answer and no news article is labelled AI.
* Learners minus other writers: +0.17 points, 95% Newcombe interval -0.64 to 1.05 points, so no difference is
  shown.
* "Can't tell reliably" by length: 20 of 1,059 texts of 150 to 249 words, 14 of 462 of 250 to 499 and 3 of 79
  of 500 or more. By site: ELL 13 of 600, The Workplace 9 of 200, Wikinews 8 of 400, Seasoned Advice 5 of 200,
  Travel 2 of 200.
* 165 human texts are longer than the 512 tokens the scorer reads, so only their beginning was scored.

## AI texts

900 texts written for 150 prompts (50 per group), each by three small local models in a plain voice and in the
voice of a writer of English as a second language. The screen kept 881: it excluded 19 Phi texts under 150
words, 14 of them ELL questions.

| Generator | Texts | Refit "Likely AI" | eval_v4 "Likely AI" |
|---|---|---|---|
| Qwen 3.5 4B (reference) | 300 | 300 | 299 |
| Phi 4 mini 3.8B | 281 | 281 | 281 |
| Granite 4 micro | 300 | 300 | 300 |
| **All** | 881 | **881 (100%, 99.6 to 100%)** | 880 |

* The refit labels every kept AI text as AI, in both voices (plain 440 of 440, second language 441 of 441) and
  in every group (learner prompts 286, other 297, news 298).
* The one text eval_v4 does not label AI is a Qwen text in the second language voice on an "other" prompt
  (316 words); eval_v4 gives it "Can't tell reliably".
* Against the reference, on the same prompt and voice, no difference is shown for Phi or Granite: there is no
  pair in which only one of the two texts is labelled AI.
* AUROC against the human texts, a secondary number: 0.99998 to 1.00000 for every generator and voice. The
  scores still overlap: the lowest AI score (7.90) is below the highest human score (8.93).
* 440 AI texts are longer than 512 tokens.

## Reading

Plan §16, item 2: the refit passes G1 and G2, so the README recommends `results/eval_v7/calibration.json` for
all texts, one file, with these counts: `--kind student_essay` for student essays, without `--kind` for other
English text.

The choice between the two files rests on the plan, not on a difference here. On these texts they agree on
every human text and differ on one AI text. Recommending one file removes the need to pick a calibration file
by the kind of text, and the refit records the normalizer its scores were taken with, which eval_v4 does not,
so the tool no longer warns about it.

G2 was strict: had the true learner rate been 1%, the calibration's target, it would have passed with
probability 45% (plan §16, item 2, power). The observed rate is 2 of 600 (0.33%).

## Limits

* The learners are learners by the purpose of the ELL site, not by a recorded first language or level. Their
  texts are questions, mostly short (509 of 600 under 250 words); essays, reports and long texts by learners
  are not tested here.
* Other writers are three Stack Exchange sites; news is Wikinews, whose articles can have several authors.
  Kinds of text outside these, such as fiction, email or social media posts, are not tested.
* Clopper Pearson intervals treat texts as independent. Each Stack Exchange user gave at most one text per site.
* The AI texts come from three small local models at 4 bit, prompted with the titles of human texts. They say
  nothing of larger or commercial models, of humanizers or of human editing.
* The reference Qwen 3.5 4B is a newer build than in eval_v5 to eval_v7 (plan §16, item 2, 23 Dec note), so
  Qwen results across those evaluations compare two builds.
* AI texts were generated on two machines and test was scored on CPU. In the review before the tag, 16 dry AI
  texts scored again on CPU differed from their scores on the first machine's GPU by at most 0.00001.
