# Results and limits of the shipped detector

What each evaluation found about the detector as it ships, and where it falls short. Each item links to the
report with the full tables. The [README](../../README.md) summarizes this list; the plan behind every run is
in [plan.md](plan.md).

* The calibration was fitted on the calib split of eval_plan_v2: 4,653 human and 4,011 AI texts, and for
  `--kind student_essay` 4,197 human and 2,187 AI essays ([report](../../results/eval_v2/report.md)). P(AI)
  assumes that mix of texts. It was refitted on the same texts after the layout fix below
  (`results/eval_v4/calibration.json`); `results/eval_v2/calibration.json` belongs to the detector before it.
* Since 26 Dec 2026, use `results/eval_v7/calibration.json` for all texts: with `--kind student_essay` for
  student essays, without `--kind` for other English text. On 1,600 fresh human texts written before 30 Nov
  2022 ([report](../../results/eval_v8/report.md)), its general calibration labelled 3 as AI (0.19%, up to
  0.55%): 2 of 600 questions on English Language Learners (up to 1.20%), 1 of 600 posts on Travel, The Workplace
  and Seasoned Advice, 0 of 400 Wikinews articles. It caught all 881 AI texts of three small models in a plain
  and a second language voice. eval_v4, the general file before it, gave the same verdict to every human text
  and missed one AI text. The texts labelled AI are short questions; long learner texts, other kinds of text
  and larger or commercial models were not tested.
* For student essays, `results/eval_v7/calibration.json` with `--kind student_essay` is the
  calibration of eval_v2 fitted again on the calib scores the tool computes now (layout fix and C1), with its
  student essay cutoff chosen on calib so that it labels no more learner texts as AI than the file before it
  ([plan §15, item 12](plan.md)). On 1,371 BAWE texts never seen ([report](../../results/eval_v7/report.md)) it
  labelled 0 of 454 texts by non-native students as AI (up to 0.81%; 0 of 181 Chinese) and 1 of 917 by native
  students, and caught 887 of 900 AI essays of three small models (98.6%). Against the file before it, it caught
  14 more AI essays, labelled 1 more native text as AI and gave "Can't tell reliably" to 19 human texts instead
  of 9. BAWE texts are long assignments: the scorer read only their beginning. Its general calibration (without
  `--kind`) was tested in eval_v8, above.
* On short learner essays already seen (TECCL and PELIC test, [report](../../results/eval_v8/refit_seen.md)), the
  refit labels no learner text as AI (0 of 2,539 and 0 of 3,447; the file before it 0 and 3), but it declines a
  verdict more often: "Can't tell reliably" for 1.7% of TECCL and 3.7% of PELIC texts, against 0.7% and 1.9%. It
  also catches fewer short AI essays: 771 of 833 TECCL test essays (92.6%) against 803 (96.4%), and 153 of 212
  Gemma essays in a Chinese learner's voice against 184. The changes are all in essays under 500 words.
* Until 14 Dec 2026 the student essay file was `results/eval_v5/calibration.json`, the student essay
  calibration of eval_v2, kept because the refit of eval_v4 doubled the human essays labelled as AI. It was
  fitted on scores taken before the layout fix, so its P(AI), interval and calibration counts compare a
  current score with scores the tool no longer computes; its verdict counts below were measured on current
  scores and stand ([plan §15, item 11](plan.md)). Its cutoff is stricter: an essay of 150 to 499 words is
  labelled AI from a score of 8.19, against 7.40 with eval_v4, so it labels fewer texts as AI on the same
  scores; it does not separate learners from AI better.
  On fresh texts never seen ([report](../../results/eval_v5/report.md)) it labelled 0 of 2,539 essays by Chinese
  learners as AI, against 1 for eval_v4, and caught 803 of 833 AI essays (96.4%) against 815 (97.8%). All
  30 essays it missed were written by AI in the voice of a Chinese learner of English. Without `--kind`,
  `results/eval_v4/calibration.json` was used then: the general calibration of the eval_v5 file was not tested. The
  tool now warns when a calibration file does not record its normalizer, as this one does not.
* The test results below were measured before the layout fix. Rescored with the fix and the refit (texts
  already seen, [report](../../results/eval_v4/report.md)), AI student essays labelled as AI go from 88.3% to
  87.7%, and human student essays labelled as AI from 15 to 30 of 3,967 (0.8%, up to 1.1%). Over all kinds
  of text, AI texts labelled as AI fall from 92.7% to 84.4%, because blank lines had raised AI scores too.
  These verdict rates include texts under 150 words, which receive no verdict. The earlier 90.6% figure
  below measures raw scores above M1.
* On the test split, no essay of an English learner (0 of 3,245) or of a native writer (0 of 242) was
  flagged. 15 of 3,910 human student essays of 150 words or more were labelled as AI, all of them polished
  essays by unknown writers from one source (IvyPanda). Of the AI student essays, 90.6% were flagged at a 1%
  false positive rate.
* On new essays of Asian learners of English (ICNALE, test split of eval_plan_v3,
  [report](../../results/eval_v3/report.md)), the same calibration labelled 16 of 2,585 learner essays as AI
  (0.6%) and no essay of a native speaker (0 of 200); the learner gate passed. But essays of Chinese learners
  were labelled as AI more often: 9 of 397 (2.3%, up to 4.3%), against 2 of 1,492 for the other EFL regions.
  This was found on calib and confirmed on test. The exam template explanation did not hold. Singapore also
  showed 5 of 199, which was not tested.
* The likely cause, found after that run on texts already seen: some ICNALE files start with a space (200
  of the 794 Chinese essays, 20 Singaporean, 13 Pakistani). One space before an essay by an English learner
  raised its GPTTrace score by about 10 (median; ICNALE and ELLIPSE), less for other human essays, and by
  about 1 for AI essays. 13 of the 16 essays labelled as AI on test started with a space; with the space
  removed, none of the 233 ICNALE essays that start with one scores above the 1% threshold of calib. The
  command now strips the text before scoring. Rescored with the current detector (texts already seen,
  [report](../../results/eval_v4/report.md)), Chinese learners on ICNALE test go from 9 to 0 of 397 labelled as AI,
  and all learners from 16 to 5 of 2,585; native writers go from 0 to 1 of 200, from the refit.
* Blank lines between paragraphs had the same kind of effect: on 3,568 new learner texts (PELIC, calib split
  of eval_plan_v4), removing them took 42 of the 49 texts above the 1% threshold below it, and adding them
  pushed 10 over. The command now scores a blank line as one line break. On those texts, the fixed detector
  with the refitted calibration labels 11 as AI (0.3%), against 36 before.
* Indentation had a smaller effect of the same kind: the command kept it after a single line break, and
  removing it lowered learner scores. It is now removed after every line break (step 2 of the draft
  eval_plan_v5, measured on calib only). On the same 3,568 PELIC calib texts, with the calibration of eval_v2,
  texts labelled as AI go from 6 to 3; the calib essays the calibration is fitted on keep the same
  verdicts. Not yet confirmed on new texts.
* On 3,447 new learner texts (PELIC, test split of eval_plan_v4, scored once after the tag,
  [report](../../results/eval_v4/report.md)), the fixed detector labels 9 as AI (0.3%, up to 0.5%); the learner
  gate of at most 2% passed. Texts of Chinese learners are still labelled as AI more often: 5 of 691 (0.7%,
  up to 1.7%) against 4 of 2,756 for the other learners (one sided Fisher p = 0.02). The gap is smaller than
  on ICNALE but still there. Joining all lines of a learner text into one paragraph raised its score (median
  +1.1) and moved 12 of 2,720 texts to "Likely AI": keep the paragraphs when pasting a text.
* The same 3,447 PELIC texts with the student essay detector shipped since eval_v5 (texts already seen,
  [report](../../results/eval_v6/report.md)): 3 labelled as AI (up to 0.25%) against 9, and 0 of 177 Spanish, 146
  Thai, 92 Turkish, 55 Taiwanese, 52 Portuguese and 50 French learners. Chinese learners have 2 of the 3 (2 of
  691); with counts this small, a gap between first languages can be neither confirmed nor ruled out.
* Weak spots: AI essays of small Llama models (about 70% flagged), AI essays written in the voice of an
  English learner (about 77%) and Claude student essays (79%). A humanlike AI essay can get "Can't tell
  reliably": its score overlaps human essays, and a second detector tested on calib did not separate them
  without flagging more essays of English learners (plan §10).
* Tested attacks are DIPPER paraphrases and AI rewrites, which lowered detection by at most 1.7 points.
  Commercial humanizers and light human edits are not tested. The nonnative release gate of the plan could
  not be evaluated, because no native text was flagged and its ratio has no value.
* The earlier pilot calibration is kept in [results/calibration_pilot_v2/](../../results/calibration_pilot_v2/report.md).
  With it, no text is labelled as AI, because no length band has the 99 human texts that the 1% error target
  needs.
* The command does not detect the language or the kind of text. A text unlike the calibration texts is
  scored like any other.
* Texts under 150 words get no verdict.
* The label "Likely AI written or AI edited" covers both cases. The scorer flags most human essays that an
  AI polished and cannot separate them from text an AI wrote.
* GPTTrace reads at most 512 tokens. For longer texts only the beginning is scored, and the output says so.
* The sentence list shows what moves the score, not which sentences are AI written. In a test with one
  planted AI sentence per essay, the top ranked sentence was the planted one in 27 of 50 essays
  ([report](../../results/attribution_pilot_v1/report.md)).
* Reasons based on word predictability are not shown. That signal runs higher for nonnative writers
  ([report](../../results/explanation_pilot_v1/report.md)).
