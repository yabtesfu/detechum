# Installing, running and reproducing Detechum

The complete reference for setting up Detechum, scoring a text and rebuilding the published results. The
[README](../README.md) has the short version.

## Setup

Requirements: Python 3.12 or newer and [uv](https://docs.astral.sh/uv/).

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -e ".[models]"
.venv/bin/python -m unittest discover -s tests
```

On Windows, in PowerShell, write `.venv\Scripts\` where this guide says `.venv/bin/`
(`.venv\Scripts\python.exe`, `.venv\Scripts\detechum.exe`, `.venv\Scripts\detechum-ui.exe`). Run the scripts in
`eval/` as `.venv\Scripts\python.exe -X utf8 eval\...`: some of them read and write text in the system's default
encoding, which is UTF 8 on macOS and Linux but not on Windows. `detechum score` and the web interface do not
need it. PyTorch from PyPI runs on the CPU on Windows; for an NVIDIA GPU, install a CUDA build of PyTorch first.

The core package requires NumPy and SciPy.
The `models` extra adds PyTorch and Transformers for the scorers in `src/detechum/scorers` and the
experiments in `eval/`.

`.venv/bin/python eval/fetch_models.py` downloads the pinned model files (about 12 GB) into `data/external/models`,
which is not committed. Weights download as 32 MB ranges over parallel connections, and a stalled
connection is retried automatically. If the run is interrupted, start it again: completed ranges are kept.
Every file is checked against the SHA 256 pinned for its revision in `src/detechum/models.py`. `--only gpttrace`
fetches the 4.1 GB that the command needs; the other models are used only by experiments in `eval/`.

## Scoring a text

```bash
.venv/bin/detechum score text.txt --calibration results/eval_v7/calibration.json
.venv/bin/detechum score essay.txt --calibration results/eval_v7/calibration.json --kind student_essay
```

The command removes invisible characters, lookalike letters and the spaces and line breaks at the start
and end of the text, turns blank lines between paragraphs and Windows line endings into single line breaks,
removes the indentation at the start of each line, scores the text with GPTTrace v8s 1B, maps the
score to P(AI) with a 90% interval and prints a verdict with its reasons. A label is given only when the
whole interval lies on one side of the threshold and the calibration texts of similar length rule out the
other class. Otherwise the verdict is "Can't tell reliably". It then removes each sentence in
turn, scores the rest again, and lists the sentences whose removal lowers the score most. Use `-` as the
file name to read standard input, `--json` for the full result and `--no-explain` to skip the sentence
analysis, which needs one scorer pass per sentence. The file is read as UTF 8; a byte order mark at its start,
which Notepad and Windows PowerShell often write, is dropped and not reported as an invisible character. The
model takes about 4.1 GB of memory, so on a GPU with less, use `--device cpu`. Without `--calibration` it prints
the raw score and no verdict. `--kind student_essay` compares the text only with the student essays of the calibration; the
command does not check that the text is one.

Before it loads the model, the command checks every file in the model folder against the size and SHA 256
pinned in `src/detechum/models.py`: the weights, the tokenizer, the configuration and the model's
`normalize.py`. A missing, changed or extra file stops the command with the name of the file, and no score
is printed. Reading the 4.1 GB of weights took about 4 seconds on the development machine (Apple silicon).
The JSON result records the model repository, revision and weights digest. The check catches a wrong
revision, a broken download and a replaced file. It does not protect against someone who can also change
the installed code.

## The local web interface

The web interface shows the same result as `detechum score --json`, laid out for reading: the verdict, P(AI)
with its 90% interval, the sentences that raise the score, the reasons, and what the normalizer found in the
input. It needs the `ui` extra, which the command line detector does not:

```bash
uv pip install --python .venv/bin/python -e ".[ui,models]"
.venv/bin/detechum-ui --open
```

The server listens on 127.0.0.1 only, so a pasted text never leaves the computer, and it refuses requests
that come from other web pages. The text is not saved. The model loads on the first check, not at start.
By default a text is compared with the student essays of `results/eval_v7/calibration.json`. For other English
text, choose "All texts in the file" under "Compare with" on the Settings page: that is the general calibration of the same file,
tested on fresh text in [eval_v8](../results/eval_v8/report.md). `--calibration` and `--kind` choose another
default, and the Settings page lists every `results/*/calibration.json`.
`--models` and `--device` work as they do for `detechum score`.

`detechum-ui --demo` runs the interface without the model or its dependencies. Scores are stand ins chosen
on the page, passed through the real calibration and verdict code, and every result is marked as a demo.
The Revision page shows the planned design of revision mode (architecture §6), which is not yet available.

## Rebuilding the results

`.venv/bin/python eval/calibration_pilot.py` rebuilds the pilot calibration files and their report from the
committed scores. It needs no model weights.

To rebuild `results/eval_v1` from the corpora:

```bash
git clone https://github.com/Weixin-Liang/ChatGPT-Detector-Bias data/external/liang
.venv/bin/python eval/fetch_data.py                 # about 23 MB, every file checked against its SHA 256
.venv/bin/python eval/build_manifests.py            # compare with the committed eval/manifests
cd eval
../.venv/bin/python score_corpora.py --data ../data/external --manifests manifests \
    --models ../data/external/models --out ../results/eval_v1
../.venv/bin/python run.py && ../.venv/bin/python report.py ../results/eval_v1
```

Scoring the 12,318 texts took about three hours on the development machine and keeps it busy. It can be
stopped and started again; scores already saved are kept. `run.py` refuses to run on test when
`results/eval_v1/metrics.json` exists, so move that file away first to recompute it.

To rebuild `results/eval_v2`, after the steps above:

```bash
.venv/bin/python eval/fetch_data.py --v2            # about 156 MB more
cd eval && ./night_v2.sh                            # Qwen essays, v2 manifests and scores, a few hours
../.venv/bin/python run_v2.py && ../.venv/bin/python report_v2.py ../results/eval_v2
```

The manifests need the 300 Claude essays of calib, which were written by Claude Code subagents and are not
distributed (`eval/record_claude_essays.py` holds their tasks). Their scores are committed in
`results/eval_v2/scores.jsonl`, and `run_v2.py` reads only the manifests and the scores, so the last line
works without them.

The `eval_plan_v1` tag is the freeze reference for the metrics, thresholds and verdict rules in
[docs/evaluation/plan.md](evaluation/plan.md) and `eval/config/thresholds.yaml`. The one run on its test split,
`eval_v1`, is recorded in §9 of the plan. The tag `eval_plan_v2` does the same for its run, `eval_v2`.
The saved scores of `eval_v1`, `eval_v2` and `eval_v3` were made before the command stripped the start and
end of a text. To rebuild them exactly, use the code at the tag of that run.
