<div align="center">

<img src="docs/assets/branding/logo-header.png" width="220" alt="Detechum logo: a wireframe human face under a detective's hat, above the word Detechum">

<h3>Evidence before certainty.</h3>

<p>Open source AI text detection that reports a calibrated probability, shows the evidence behind it,<br>
and answers <em>Can't tell reliably</em> when that evidence is too weak for a label.</p>

<p>
<a href="https://github.com/yabtesfu/detechum/actions/workflows/tests.yml"><img src="https://github.com/yabtesfu/detechum/actions/workflows/tests.yml/badge.svg?branch=main" alt="Tests on main"></a>
<a href="LICENSE"><img src="docs/assets/badges/license.svg" alt="License: Apache 2.0"></a>
<a href="pyproject.toml"><img src="docs/assets/badges/python.svg" alt="Python 3.12, 3.13 and 3.14"></a>
<a href="#quick-start"><img src="docs/assets/badges/install.svg" alt="Install from source"></a>
</p>

<p>
<a href="#overview">Overview</a> ·
<a href="#quick-start">Quick start</a> ·
<a href="#how-it-works">How it works</a> ·
<a href="#reading-a-verdict">Verdicts</a> ·
<a href="#research">Research</a> ·
<a href="#limits-and-responsible-use">Limits</a> ·
<a href="#contributing">Contributing</a>
</p>

</div>

<br>

## Overview

Detechum scores an English text with an open detector model, converts the score into a probability using
labelled texts whose error rates have been measured, and gives a verdict only when that measured evidence
supports one. Every verdict comes with the numbers that produced it.

A detector score on its own says little. The useful questions are how often a verdict is wrong, and for which
writers. Detechum is built around them:

* **It can decline.** A label needs the whole 90% interval of P(AI) on one side of the threshold, and the
  calibration texts of the same length must rule out the other class. Otherwise the answer is *Can't tell
  reliably*.
* **A false accusation is the costlier error.** The error target for ruling out a human writer is 1%, against
  5% for ruling out AI.
* **English learners are measured as their own group.** In the project's first pilot, a raw GPTTrace cutoff
  flagged 43 of 91 TOEFL essays by nonnative writers, against 6 of 91 native essays cut to the same lengths
  ([report](results/bias_v1/report.md)). The registered tests of versions 3, 4 and 5 each required the upper
  bound for learner essays labelled AI to be at most 2%.
* **The research can be checked.** Every evaluation plan is frozen with a git tag before its test texts are
  scored, and the scores, manifests and scripts behind the published numbers are in this repository.

It is meant for researchers who study detectors and how they fail, for developers who need a detector whose
output can be audited, and for anyone who wants to see how a verdict was reached before relying on it.

> [!IMPORTANT]
> A verdict is a statistical signal about a text. It is not evidence that a person cheated, and it should
> never be the basis of an accusation on its own. Human writers, including English learners, can receive
> *Likely AI written or AI edited*. See [Limits and responsible use](#limits-and-responsible-use).

Detechum is research software at version 0.0.1. It runs locally, from source. It is not published on PyPI
and there is no hosted service.

<br>

<div align="center">
<img src="docs/assets/screenshots/score-cant-tell.svg" width="760" alt="Terminal output of detechum score for a 359 word essay with the recommended eval_v7 file: P(AI) 0.83 with a 90% interval of 0.70 to 0.92, verdict Can't tell reliably, the model revision verified by SHA 256, the calibration used, and three reasons, including that the interval contains the threshold 0.85 and that 9 of 2,240 human calibration essays of similar length score as high">
</div>

<sub>An essay written by Gemma 4 E4B in the voice of a Chinese learner of English, from the version 5 test,
checked with the recommended file. P(AI) is high at 0.83, but its interval includes the student essay
threshold of 0.85, so no label is given. The output
comes from Detechum's own report code applied to the essay's saved score
([how it was made](docs/assets/build_assets.py)); long lines are wrapped. The essay text is not shown.</sub>

## Quick start

You need Python 3.12 or newer, [uv](https://docs.astral.sh/uv/) and about 4.1 GB of disk space for the
model. Detechum was developed on Apple silicon and Windows; continuous integration runs the model free tests on
Linux and Windows with Python 3.12, 3.13 and 3.14. The commands below are for macOS and Linux. On Windows, in
PowerShell, write `.venv\Scripts\` where they say `.venv/bin/`, for example:

```powershell
uv pip install --python .venv\Scripts\python.exe -e ".[models]"
.venv\Scripts\detechum.exe score essay.txt --calibration results/eval_v7/calibration.json --kind student_essay
```

```bash
git clone https://github.com/yabtesfu/detechum.git
cd detechum
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -e ".[models]"
```

Then download the detector model. This is the only step that fetches model weights, and you run it yourself:

```bash
.venv/bin/python eval/fetch_models.py --only gpttrace    # about 4.1 GB from Hugging Face
```

The script fetches the pinned revision of [GPTTrace v8s 1B](https://huggingface.co/nakas/gpttrace-v8s-1b)
into `data/external/models` and checks every file against its SHA 256. An interrupted download resumes where
it stopped. `detechum score` never downloads anything: if a model file is missing or changed, it stops
without a score.

Score a text with the recommended calibration, `results/eval_v7/calibration.json`, one file for all texts:

```bash
# A student essay, compared only with the student essays of the calibration
.venv/bin/detechum score essay.txt --calibration results/eval_v7/calibration.json --kind student_essay

# Any other English text
.venv/bin/detechum score text.txt --calibration results/eval_v7/calibration.json
```

On fresh text written before 30 November 2022 ([version 8](results/eval_v8/report.md)), the second command labelled
3 of 1,600 human texts as AI (2 of 600 questions by English learners) and caught all 881 AI texts of three small
models.

| Option | Effect |
|---|---|
| `-` as the file name | Read the text from standard input |
| `--json` | Print the full result as JSON, including the model revision and weights digest |
| `--no-explain` | Skip the sentence analysis, which costs one scorer pass per sentence |
| `--device` | Choose the torch device; by default Apple GPU (`mps`), then `cuda`, then `cpu`. The model needs about 4.1 GB of memory, so use `--device cpu` on a smaller GPU |
| `--models` | Folder that holds the model files (default `data/external/models`) |
| no `--calibration` | Print the raw score only, with no probability and no verdict |

The tests need no model and no network:

```bash
.venv/bin/python -m unittest discover -s tests
```

There is also a local web interface that shows the same result laid out for reading. It runs on
127.0.0.1 only, so a pasted text never leaves the computer:

```bash
uv pip install --python .venv/bin/python -e ".[ui,models]"
.venv/bin/detechum-ui --open
```

How it works, and how to run it without the model, is in
[the local web interface](docs/usage.md#the-local-web-interface) section of the usage guide.

The full command reference, and the steps to rebuild every published result, are in
[docs/usage.md](docs/usage.md).

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/diagrams/pipeline-dark.svg">
  <img src="docs/assets/diagrams/pipeline-light.svg" width="880" alt="Pipeline of detechum score in seven steps: read the text; verify the model files by size and SHA 256; normalize the text; score it with GPTTrace v8s 1B on the first 512 tokens; optionally measure sentence effects; calibrate the score to P(AI) with a 90% interval; decide the verdict from the interval and the calibration texts of the same length band. The possible verdicts are Likely human written, Can't tell reliably, Likely AI written or AI edited, and No verdict.">
</picture>

Layout alone used to move scores. A single space before an essay raised its GPTTrace score by about 10 for
learners of English (median), and blank lines between paragraphs raised the scores of learner and AI texts
alike. The evaluations found both effects, and the normalizer now strips outer whitespace and turns blank lines
into single line breaks before scoring.

P(AI) reads as the share of AI texts among calibration texts that scored like this one. It therefore depends
on the mix of human and AI texts the calibration was fitted on, which is why the report names the calibration
and its size.

The design, and the reasons behind each step, are in [docs/design/architecture.md](docs/design/architecture.md).

## Reading a verdict

| Verdict | When it is given |
|---|---|
| **Likely human written** | The whole 90% interval is below the threshold, and AI is ruled out by the calibration texts of the same length band. |
| **Can't tell reliably** | The interval contains the threshold, or the calibration texts of that length do not single out one class. |
| **Likely AI written or AI edited** | The whole interval is at or above the threshold, and a human writer is ruled out at the 1% error target. |
| **No verdict (outside calibrated conditions)** | The text has under 150 words, no calibration file was given, or its length band has too few calibration texts to rule out either class. |

The AI label covers editing on purpose. In a pilot, GPTTrace at its model card threshold flagged 75 of 91
TOEFL essays that GPT 4 had polished. It cannot tell a human essay an AI improved from one an AI wrote, and
the label says so.

The list of sentences that raise the score shows what moves the number, not which sentences an AI wrote. In a
test with one planted AI sentence per essay, the top ranked sentence was the planted one in 27 of 50 essays
([report](results/attribution_pilot_v1/report.md)).

## Research

Detechum's results come from preregistered evaluations. Each can fail, and some checks have.

* **Plans are frozen before test.** Metrics, thresholds, verdict rules and pass criteria are written in
  [docs/evaluation/plan.md](docs/evaluation/plan.md) and fixed by a tag, `eval_plan_v1` to `eval_plan_v8`.
  Changing a criterion afterwards needs a new tag and a written reason.
* **Calibration and test are kept apart.** The calib split fits the probability map, the threshold and the
  conformal layer. The test split is scored once, after the tag, and only for reported numbers. Splits are
  grouped by prompt, document or writer, as far as each corpus records them, to keep near duplicates apart.
* **Texts already seen are labelled as such.** A later look at a test split is reported as a measure on texts
  already seen, without a gate.
* **Every rate has its interval.** Counts come with 95% Clopper Pearson intervals. Zero texts labelled AI is
  reported with its upper bound, because no errors in a sample does not mean no errors.
* **Negative results stay in.** A second detector, Desklib, combined with GPTTrace caught more AI essays on
  calib but flagged more essays of English learners (11 against 3 of 1,625), so it was rejected. Failed checks
  and dated corrections remain in the reports.

### Timeline

| Version | Question | What it found |
|---|---|---|
| [v1](results/eval_v1/report.md) | First run on held out texts | 99.4% of AI texts flagged at the threshold that flags 1% of human calibration texts. Test held no AI student essays and no native writers, so the run was easier than real use. |
| [v2](results/eval_v2/report.md) | Student essays, native writers, paraphrase attacks | Adds the student essay calibration. No essay by an English learner (0 of 3,245) or a native writer (0 of 242) was flagged; all 15 human essays labelled AI were polished essays by unknown writers from one source. |
| [v3](results/eval_v3/report.md) | New learners (ICNALE) and a new generator | Learner gate passed, 16 of 2,585. Chinese learners were labelled AI more often (9 of 397), confirmed on test and later traced, on texts already seen, to a leading space in some files. |
| [v4](results/eval_v4/report.md) | Formatting sensitivity and learner disparities (PELIC) | Layout normalization and a refitted calibration. Learner gate passed, 9 of 3,447. Chinese learners were still labelled AI more often (5 of 691, p = 0.020), and the refit doubled human student essays labelled AI on texts already seen. |
| [v5](results/eval_v5/report.md) | A student essay detector for release (TECCL) | Ships indentation removal with the version 2 student essay calibration. 0 of 2,539 Chinese learner texts labelled AI, 803 of 833 AI essays caught. Corrected on 8 Dec 2026: the gain comes from a stricter cutoff, not a better separation. |
| [v6](results/eval_v6/report.md) | Remaining score overlap and learner groups | Of the 30 learner voice AI essays missed on calib, 15 score no higher than the highest learner essay of their length band; the other 15 are lost to the conservative cutoff (in sample). PELIC by first language: 3 of 3,447 labelled AI (texts already seen). One further check is held until its data licence allows publication. |
| [v7](results/eval_v7/report.md) | Long academic writing of non-native students (BAWE) and two new generators | Ships a student essay calibration refitted on the scores the tool computes now. 0 of 454 texts by non-native students labelled AI (0 of 181 Chinese), 1 of 917 by native students; 887 of 900 AI essays caught, and Phi and Granite no less often than the reference Qwen. |
| [v8](results/eval_v8/report.md) | The general calibration (without `--kind`) on fresh text: learner questions, Stack Exchange posts, Wikinews | Recommends the eval_v7 file for all texts. 3 of 1,600 human texts labelled AI (2 of 600 by English learners, up to 1.20%), the same verdicts as eval_v4 on every human text; 881 of 881 AI texts caught. |

### Two results in figures

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/learner-checks-dark.svg">
  <img src="docs/assets/charts/learner-checks-light.svg" width="880" alt="Dot plot of learner texts labelled Likely AI on five test splits, with 95% intervals. eval_v3, ICNALE: all learners 16 of 2,585, Chinese learners 9 of 397, whose interval crosses the 2% gate. eval_v4, PELIC: all learners 9 of 3,447, Chinese first language 5 of 691. eval_v5, TECCL: 0 of 2,539. eval_v7, BAWE: non-native students 0 of 454, Chinese first language 0 of 181. eval_v8, English Language Learners questions: 2 of 600. Every all learner interval ends below 2%.">
</picture>

<sub>Each run checked the detector it put forward for release, on test texts it had not seen. Versions 7 and 8
checked the recommended file: its student essay calibration on BAWE, its general calibration on the English
Language Learners questions. The 2% gate applies to all learners of a run; the Chinese rows were separate
checks. In version 3 they exposed a gap that the gate alone would have hidden.</sub>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/charts/ai-texts-dark.svg">
  <img src="docs/assets/charts/ai-texts-light.svg" width="880" alt="Dot plot of AI texts labelled Likely AI by the recommended eval_v7 file against the file before it, with 95% intervals. eval_v7, BAWE assignment prompts with --kind student_essay: all essays 887 of 900 against 873, plain voice 446 of 450 against 441, voice of a learner 441 of 450 against 432. eval_v8, Stack Exchange and Wikinews titles without --kind: all texts 881 of 881 against 880, plain voice 440 of 440 for both, second language voice 441 of 441 against 440.">
</picture>

<sub>On essays, the recommended file catches 14 more AI essays than the file before it; 9 of the 13 it misses
are written in a learner's voice. On other texts it catches all 881. The texts come from three small local
models and say nothing about larger or commercial ones.</sub>

The numbers do not cover commercial humanizers, light human edits, languages other than English, or kinds of
text other than those calibrated. The full record of results and limits for the shipped detector is in
[docs/evaluation/results.md](docs/evaluation/results.md).

## Limits and responsible use

* **Not proof.** A verdict is one signal. Before acting on *Likely AI written or AI edited*, look at the
  writing itself and talk with the writer.
* **English only.** The command does not detect the language or the kind of text. A text unlike the
  calibration texts is scored like any other.
* **Length.** Texts under 150 words get no verdict. GPTTrace reads at most 512 tokens, so for longer texts
  only the beginning is scored, and the report says so.
* **Calibration populations.** The student essay calibration was fitted on 4,197 human and 2,187 AI essays,
  the general one on 4,653 human and 4,011 AI texts. P(AI) assumes those mixes. `--kind student_essay` is
  taken on trust and not checked against the text.
* **Known weak spots.** On the version 2 test, AI essays of small Llama models were caught about 70% of the
  time, AI essays in a learner's voice about 77% and Claude student essays 79%. A humanlike AI essay can get
  *Can't tell reliably*. With the eval_v7 student essay file, short essays get *Can't tell reliably* more often,
  for learners (3.7% of PELIC texts) and for AI essays in a learner's voice (Gemma: 153 of 212 caught), on texts
  already seen ([report](results/eval_v8/refit_seen.md)).
* **Keep the paragraphs.** Joining all lines of a learner text into one paragraph raised its score and moved
  12 of 2,720 PELIC texts to *Likely AI*.
* **Attacks.** Paraphrasing with DIPPER and AI rewrites lowered detection by at most 1.7 points. Commercial
  humanizers and light human edits have not been tested.

## Documentation

| Document | What it covers |
|---|---|
| [docs/usage.md](docs/usage.md) | Installation, every option of `detechum score`, model verification, rebuilding results |
| [docs/design/architecture.md](docs/design/architecture.md) | The pipeline, calibration, abstention and explanation design |
| [docs/evaluation/plan.md](docs/evaluation/plan.md) | The preregistered plans of every version, with dated corrections |
| [docs/evaluation/results.md](docs/evaluation/results.md) | Results and limits of the shipped detector, item by item |
| [docs/research/phase1_methods.md](docs/research/phase1_methods.md) | Detection methods from primary sources |
| [docs/research/phase2_commercial_tools.md](docs/research/phase2_commercial_tools.md) | How commercial detectors present their results |
| [results/](results/) | Every evaluation report, with scores as text hashes and numbers |

## Contributing

Contributions are welcome. For anything that can move a verdict, please open an issue first, so the change
can go through an evaluation plan.

The open questions in the reports point to where help would count most:

* A student essay calibration that protects learners as well as the shipped one at less cost in AI
  detection, and a way to separate learner voice AI essays from learner essays.
* The cause of the remaining gap for Chinese learners on PELIC, and human essays by writers of other first
  languages and by native writers, with documented dates and licences.
* Measurements against humanizers and light human edits, and of the effect of joining lines.
* Recording the Detechum version and a hash of the calibration manifest in every result, and tying each
  calibration file to a model revision ([architecture §7](docs/design/architecture.md#7-reproducibility)).
* Reasons a writer can act on that do not run higher for nonnative writers
  ([report](results/explanation_pilot_v1/report.md)).

A few rules keep the research sound:

* Pull requests run the unit tests on Python 3.12, 3.13 and 3.14. Tests must not need model weights.
* A change to a metric, threshold or verdict rule goes through a new section of the plan and a new tag
  before any test text is scored.
* Never commit essay text, `data/external/` or model weights. Each corpus has its own licence: ICNALE text
  may not be redistributed, PELIC is CC BY-NC-ND 4.0, TECCL is for personal research, and CLC FCE needs
  Cambridge's written consent before aggregated statistics are published.

## Citation and acknowledgements

There is no paper yet. To cite Detechum, name this repository and the plan tag your numbers come from, for
example `eval_plan_v5`.

Detechum scores with [GPTTrace v8s 1B](https://huggingface.co/nakas/gpttrace-v8s-1b) by nakas (CC BY-SA 4.0).
The evaluations draw on ICNALE, PELIC, TECCL, ELLIPSE, GEDE, Ghostbuster, DACTYL, MELD-eval, TextSight and the
essays released by Liang et al., each under its own terms, which [the plan](docs/evaluation/plan.md) records.
AI essays for the tests were generated locally with open models, among them Qwen, Gemma, OLMo, Phi and Granite.

The BAWE texts of eval_v7 are used under the corpus conditions, which ask for these words: "The data in this study
come from the British Academic Written English (BAWE) corpus, which was developed at the Universities of Warwick,
Reading and Oxford Brookes under the directorship of Hilary Nesi and Sheena Gardner (formerly of the Centre for
Applied Linguistics [previously called CELTE], Warwick), Paul Thompson (Department of Applied Linguistics, Reading)
and Paul Wickens (Westminster Institute of Education, Oxford Brookes), with funding from the ESRC
(RES-000-23-0800)."

## License

The code is released under the [Apache License 2.0](LICENSE). Model weights and corpora are not part of this
repository and keep their own licences.
