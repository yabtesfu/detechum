"""Build the figures of the README from files committed in this repository.

    .venv/bin/python docs/assets/build_assets.py          # SVG figures and badges
    .venv/bin/python docs/assets/build_assets.py --logo   # also the header logo, with Google Chrome

No model is loaded and nothing is scored. Every number comes from a committed result file:

* screenshots/score-cant-tell.svg: `detechum score` output for one AI essay of the eval_v5 test split. The saved
  GPTTrace score of that essay (results/eval_v5/test/scores.jsonl) is passed through `detechum.cli.analyse`
  and `render_text` with the student essay calibration of the recommended file, results/eval_v7/calibration.json,
  the way the eval scripts replay saved scores (eval/compare_v2_calib_fixed.py). The essay text is not used or
  shown.
* charts/learner-checks-*.svg: results/eval_v3/metrics.json, results/eval_v4/shipped_on_test.json,
  results/eval_v5/test_checks.json, results/eval_v7/test/checks.json and results/eval_v8/general_test/checks.json.
* charts/ai-texts-*.svg: results/eval_v7/test/checks.json and results/eval_v8/general_test/checks.json.
* diagrams/pipeline-*.svg: the steps of `detechum.cli.main` and `analyse`, in the order they run.

branding/logo.png is the original logo and is never changed. branding/logo-header.png is cropped from it.
"""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs" / "assets"
sys.path.insert(0, str(ROOT / "src"))

SANS = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Noto Sans', Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# Surfaces follow GitHub's light and dark themes. The accent is the cyan of the logo, stepped for each
# surface; the reference series is a gray, so the shipped detector is the only colored mark.
THEMES = {
    "light": {"card": "#f6f8fa", "border": "#d1d9e0", "text": "#1f2328", "secondary": "#59636e",
              "muted": "#818b98", "grid": "#dde3e9", "accent": "#0891b2", "reference": "#9ea7b3",
              "gate": "#9a6700", "chip": "#ffffff"},
    "dark": {"card": "#151b23", "border": "#3d444d", "text": "#f0f6fc", "secondary": "#9198a1",
             "muted": "#656c76", "grid": "#262c36", "accent": "#0ea5c0", "reference": "#57606a",
             "gate": "#d29922", "chip": "#0d1117"},
}
LOGO_BACKGROUND = "#03060d"  # sampled from the corners of branding/logo.png


def load(path: str):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def jsonl(path: str) -> list[dict]:
    return [json.loads(line) for line in (ROOT / path).read_text(encoding="utf-8").splitlines() if line.strip()]


def text(x, y, s, size=13, fill="#000", weight=400, anchor="start", family=SANS, extra=""):
    return (f'<text x="{x:.1f}" y="{y:.1f}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{fill}" text-anchor="{anchor}" {extra}>{escape(s)}</text>')


def wrap(s: str, size: float, width: float) -> list[str]:
    """Wrap sans text to a width in pixels, from an average glyph width of 0.53 em."""
    return textwrap.wrap(s, max(10, int(width / (size * 0.53))))


def card(width, height, t, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
            f'viewBox="0 0 {width} {height}" role="img">'
            f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{t["card"]}" '
            f'stroke="{t["border"]}"/>{body}</svg>\n')


def eyebrow(x, y, label, t):
    return (f'<rect x="{x}" y="{y - 8}" width="8" height="8" rx="1.5" fill="{t["accent"]}"/>'
            + text(x + 16, y, label.upper(), 11, t["secondary"], 600, family=MONO, extra='letter-spacing="1.2"'))


# Terminal demo ---------------------------------------------------------------------------------------

DEMO_ESSAY = "75448d5ddf6e"  # first 12 hex digits of the sha256 in eval/manifests_v5/test.jsonl
DEMO_COMMAND = ["$ detechum score essay.txt --kind student_essay --no-explain \\",
                "    --calibration results/eval_v7/calibration.json"]
DEMO_CALIBRATION = "results/eval_v7/calibration.json"


def demo_output() -> str:
    from detechum.cli import analyse, render_text, select_kind
    from detechum.models import GPTTRACE

    row = next(r for r in jsonl("eval/manifests_v5/test.jsonl") if r["sha256"].startswith(DEMO_ESSAY))
    saved = next(r for r in jsonl("results/eval_v5/test/scores.jsonl") if r["sha256"] == row["sha256"])

    class SavedScore:  # stands in for the scorer: returns the score GPTTrace gave this essay on test
        name = saved["scorer"]

        def score(self, texts):
            return [saved["ai_score"]]

        def is_truncated(self, cleaned):
            return saved["truncated"]

        # The verdict depends on the word count and the score only, so placeholder words of the right count
        # stand in for the essay.
    calibration = select_kind(load(DEMO_CALIBRATION), "student_essay")
    result = analyse(" ".join(["w"] * row["length_words"]), SavedScore(), calibration, explain=False,
                     model=GPTTRACE.record())
    return render_text(result)


def terminal_svg(output: str, columns=94) -> str:
    lines = list(DEMO_COMMAND) + [""]
    for line in output.splitlines():
        indent = len(line) - len(line.lstrip(" "))
        hang = indent + 2 if line.lstrip().startswith("* ") else 29 if " ...." in line[:28] else indent
        lines += textwrap.wrap(line, columns, subsequent_indent=" " * hang, drop_whitespace=True) or [""]
    char, step, pad, bar = 7.85, 19, 28, 38
    width = int(columns * char + 2 * pad)
    height = bar + pad + len(lines) * step + pad - 6
    fg, dim, faint, accent = "#d6dde5", "#8b96a3", "#55606d", "#22c3dd"
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
           f'viewBox="0 0 {width} {height}" role="img">',
           f'<rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="12" fill="{LOGO_BACKGROUND}" '
           f'stroke="#1e2a36"/>',
           f'<path d="M1 {bar} H{width - 1}" stroke="#16202b"/>']
    for i in range(3):
        out.append(f'<circle cx="{pad + i * 18}" cy="{bar / 2}" r="5" fill="#26313d"/>')
    out.append(text(width / 2, bar / 2 + 4, "detechum score", 12, dim, family=MONO, anchor="middle"))
    caveat_from = max(i for i, line in enumerate(lines) if not line)  # the closing caveat paragraph
    span = lambda s, fill, weight=400: f'<tspan fill="{fill}" font-weight="{weight}">{escape(s)}</tspan>'
    y = bar + pad + 4
    for i, line in enumerate(lines):
        if line.startswith("$"):
            body = span("$", accent) + span(line[1:], fg)
        elif i < len(DEMO_COMMAND):
            body = span(line, fg)
        elif " ...." in line[:28]:  # "Label ...... value" rows of render_text
            label, value = line[:27].rstrip(" ."), line[28:]
            verdict = label == "Verdict"
            body = (span(label, dim) + span(line[len(label):28], faint)
                    + span(value, accent if verdict else fg, 700 if verdict else 400))
        elif line in ("Why", "Found in the input") or line.startswith("Document:"):
            body = span(line, "#ffffff", 700)
        elif i > caveat_from or (line.startswith("  ") and not line.lstrip().startswith("*")
                                 and not line.startswith("   ")):
            body = span(line, dim)
        else:
            body = span(line, fg)
        out.append(f'<text x="{pad}" y="{y}" font-family="{MONO}" font-size="13" xml:space="preserve">{body}</text>')
        y += step
    out.append("</svg>\n")
    return "".join(out)


# Pipeline diagram ------------------------------------------------------------------------------------

PIPELINE = [
    ("Read", "cli.py", "A UTF 8 text file, or standard input with -."),
    ("Verify the model", "models.py",
     "The size and SHA 256 of every pinned file are checked before anything is loaded. A missing, changed or "
     "extra file stops the run, and no score is printed."),
    ("Normalize", "normalize.py",
     "Removes invisible characters and lookalike letters inside Latin words, and evens out spaces, line endings, "
     "blank lines and indentation. Possible evasion is listed in the report."),
    ("Score", "scorers/gpttrace.py",
     "GPTTrace v8s 1B gives a logit margin for the first 512 tokens. Longer texts are flagged as truncated."),
    ("Sentence effects", "explain.py",
     "Optional. Each sentence is removed in turn and the rest scored again: what moves the number, not which "
     "sentences an AI wrote."),
    ("Calibrate", "calibration.py",
     "An isotonic map turns the score into P(AI) with a 90% bootstrap interval, fitted on labelled calibration "
     "texts. Without a calibration file the run stops at the raw score."),
    ("Decide", "verdict.py, conformal.py",
     "A label needs the whole interval on one side of the threshold, and the calibration texts of the same "
     "length band must rule out the other class at a 1% (human) or 5% (AI) error target."),
]
VERDICTS = ["Likely human written", "Can't tell reliably", "Likely AI written or AI edited", "No verdict"]


def pipeline_svg(t) -> str:
    width, left, rail = 880, 40, 58
    col_name, col_desc = 84, 300
    desc_width = width - col_desc - left
    body = [eyebrow(left, 44, "How a score becomes a verdict", t),
            text(left, 70, "detechum score, step by step, in the order the code runs", 13, t["secondary"])]
    y, nodes = 112, []
    for name, module, desc in PIPELINE:
        lines = wrap(desc, 13, desc_width)
        nodes.append(y)
        body.append(text(col_name, y + 5, name, 15, t["text"], 600))
        body.append(text(col_name, y + 25, module, 12, t["muted"], family=MONO))
        for j, line in enumerate(lines):
            body.append(text(col_desc, y + 5 + j * 19, line, 13, t["secondary"]))
        y += max(48, 19 * len(lines) + 22) + 14
    chips_y = y + 14
    rail_path = (f'<path d="M{rail} {nodes[0]} V{chips_y - 22}" stroke="{t["grid"]}" stroke-width="2"/>')
    dots = "".join(f'<circle cx="{rail}" cy="{ny}" r="6" fill="{t["card"]}" stroke="{t["accent"]}" stroke-width="2"/>'
                   for ny in nodes)
    chip_x, chips = col_name, []
    for i, verdict in enumerate(VERDICTS):
        w = len(verdict) * 7.3 + 28
        ink = t["accent"] if i < 3 else t["muted"]
        chips.append(f'<rect x="{chip_x}" y="{chips_y - 16}" width="{w:.0f}" height="30" rx="15" fill="{t["chip"]}" '
                     f'stroke="{ink}" stroke-width="1.2" {"" if i < 3 else "stroke-dasharray=\"3 3\""}/>')
        chips.append(text(chip_x + w / 2, chips_y + 4, verdict, 13, t["text"], 500, "middle"))
        chip_x += w + 10
    note = ("No verdict: under 150 words, no calibration file, or a length band with too few calibration texts "
            "to rule out either class.")
    notes = [text(col_name, chips_y + 44 + j * 18, line, 12, t["muted"]) for j, line in enumerate(wrap(note, 12, width - col_name - left))]
    arrow = (f'<path d="M{rail} {chips_y - 22} V{chips_y - 1} H{col_name - 10}" fill="none" stroke="{t["grid"]}" '
             f'stroke-width="2"/><path d="M{col_name - 14} {chips_y - 5} l6 4 l-6 4" fill="none" '
             f'stroke="{t["grid"]}" stroke-width="2"/>')
    height = int(chips_y + 44 + 18 * len(notes) + 20)
    return card(width, height, t, rail_path + arrow + dots + "".join(body + chips + notes))


# Charts ----------------------------------------------------------------------------------------------

def pct(v):
    return f"{v * 100:.2f}".rstrip("0").rstrip(".") + "%"


def interval_chart(t, title, subtitle, groups, x_max, ticks, sources, gate=None, reference=None, legend=None,
                   x_min=0.0, value_header="Labelled / texts"):
    width, left = 880, 40
    label_w, right_w = 250, 150
    plot_x0, plot_x1 = left + label_w, width - left - right_w
    sx = lambda v: plot_x0 + (v - x_min) / (x_max - x_min) * (plot_x1 - plot_x0)
    body = [eyebrow(left, 44, title, t), text(left, 70, subtitle, 13, t["secondary"])]
    y = 104
    if legend:
        lx = left
        for kind, label in legend:
            if kind == "filled":
                body.append(f'<circle cx="{lx + 5}" cy="{y - 4}" r="5" fill="{t["accent"]}"/>')
            else:
                body.append(f'<circle cx="{lx + 5}" cy="{y - 4}" r="4.5" fill="{t["card"]}" stroke="{t["reference"]}" stroke-width="2"/>')
            body.append(text(lx + 16, y, label, 12, t["secondary"]))
            lx += 16 + len(label) * 6.6 + 24
        y += 26
    body.append(text(plot_x1 + right_w, y, value_header, 11, t["muted"], 600, "end", MONO))
    top = y + 12
    rows_svg, y = [], top
    for header, rows in groups:
        if header:
            y += 40
            rows_svg.append(text(left, y, header, 12, t["muted"], 600, family=MONO))
            y -= 4
        for row in rows:
            y += 28
            lo, hi = row["ci"]
            rows_svg.append(text(left + (12 if header else 0), y + 4, row["label"], 13, t["text"]))
            rows_svg.append(f'<path d="M{sx(lo):.1f} {y} H{sx(hi):.1f}" stroke="{t["accent"]}" stroke-width="2" '
                            f'stroke-linecap="round"/>')
            if reference is not None and row.get("reference") is not None:
                rows_svg.append(f'<circle cx="{sx(row["reference"]):.1f}" cy="{y}" r="4.5" fill="{t["card"]}" '
                                f'stroke="{t["reference"]}" stroke-width="2"/>')
            rows_svg.append(f'<circle cx="{sx(row["rate"]):.1f}" cy="{y}" r="5" fill="{t["accent"]}" '
                            f'stroke="{t["card"]}" stroke-width="2"/>')
            rows_svg.append(text(plot_x1 + right_w, y + 4, row["value"], 13, t["text"], 400, "end",
                                 extra='font-variant-numeric="tabular-nums"'))
    bottom = y + 22
    grid = []
    for v in ticks:
        grid.append(f'<path d="M{sx(v):.1f} {top} V{bottom}" stroke="{t["grid"]}"/>')
        grid.append(text(sx(v), bottom + 18, pct(v), 11, t["muted"], anchor="middle",
                         extra='font-variant-numeric="tabular-nums"'))
    if gate is not None:
        value, label = gate
        grid.append(f'<path d="M{sx(value):.1f} {top - 4} V{bottom}" stroke="{t["gate"]}" stroke-width="1.5" '
                    f'stroke-dasharray="4 4"/>')
        grid.append(text(sx(value) + 8, top + 6, label, 11, t["gate"], 600))
    y = bottom + 46
    foot = []
    for line in sources:
        foot.append(text(left, y, line, 11, t["muted"], family=MONO))
        y += 16
    return card(width, int(y + 8), t, "".join(body + grid + rows_svg + foot))


def ci_row(label, stat, reference=None):
    k, n = stat["k"], stat["n"]
    return {"label": label, "rate": stat["rate"], "ci": stat["ci95"], "value": f"{k:,} / {n:,}",
            "reference": reference["rate"] if reference else None}


def pooled(stats: list[dict]) -> dict:
    """One rate over several disjoint groups, with its 95% Clopper Pearson interval."""
    from detechum.stats import clopper_pearson

    k, n = sum(s["k"] for s in stats), sum(s["n"] for s in stats)
    return {"k": k, "n": n, "rate": k / n, "ci95": list(clopper_pearson(k, n))}


def learner_chart(t) -> str:
    v3, v4, v5 = (load("results/eval_v3/metrics.json"), load("results/eval_v4/shipped_on_test.json"),
                  load("results/eval_v5/test_checks.json"))
    v7, v8 = load("results/eval_v7/test/checks.json")["human"], load("results/eval_v8/general_test/checks.json")["human"]
    groups = [
        ("eval_v3 · ICNALE, learners in Asia", [
            ci_row("All learners", v3["m3"]["nonnative"]),
            ci_row("Chinese learners", v3["check_a_chinese_learners"]["group"])]),
        ("eval_v4 · PELIC, University of Pittsburgh ELI", [
            ci_row("All learners", v4["groups"]["all"] | {"k": v4["groups"]["all"]["likely_ai"]}),
            ci_row("Chinese first language", v4["groups"]["l1/Chinese"] | {"k": v4["groups"]["l1/Chinese"]["likely_ai"]})]),
        ("eval_v5 · TECCL, Chinese learners", [
            ci_row("All learners", v5["teccl"]["likely_ai"]["candidate"])]),
        ("eval_v7 · BAWE, non-native students", [
            ci_row("All non-native students", v7["nonnative"]["likely_ai"]["refit"]),
            ci_row("Chinese first language", v7["nonnative_by"]["l1_group"]["Chinese"]["likely_ai"]["refit"])]),
        ("eval_v8 · English Language Learners questions", [
            ci_row("All learners", v8["by_group"]["learners"]["likely_ai"]["refit"])]),
    ]
    return interval_chart(
        t, "Learner texts labelled Likely AI",
        "Human texts by English learners, each test split scored once, with 95% Clopper Pearson intervals",
        groups, 0.045, [0, 0.01, 0.02, 0.03, 0.04],
        ["Sources: results/eval_v3/metrics.json, results/eval_v4/shipped_on_test.json,",
         "         results/eval_v5/test_checks.json, results/eval_v7/test/checks.json,",
         "         results/eval_v8/general_test/checks.json"],
        gate=(0.02, "Learner gate: upper bound at most 2%"))


def ai_chart(t) -> str:
    """AI texts caught by the recommended file (eval_v7) and by the file it replaced, on the two tests of it."""
    v7, v8 = load("results/eval_v7/test/checks.json")["ai"], load("results/eval_v8/general_test/checks.json")["ai"]

    def rows(groups, before):
        voices = [(label, groups[key]["likely_ai"]) for label, key in groups["_voices"]]
        both = [(name, pooled([s[name] for _, s in voices])) for name in ("refit", before)]
        return [ci_row(groups["_all"], both[0][1], both[1][1])] + [
            ci_row(label, s["refit"], s[before]) for label, s in voices]

    essays = dict(v7["by_voice"], _all="All AI essays",
                  _voices=[("Plain voice", "plain"), ("Voice of a learner", "learner")])
    other = {voice: {"likely_ai": {d: pooled([v8["by_generator_and_voice"][f"{g} / {voice}"]["likely_ai"][d]
                                              for g in v8["by_generator"]]) for d in ("refit", "eval_v4")}}
             for voice in ("plain", "second_language")}
    other |= {"_all": "All AI texts", "_voices": [("Plain voice", "plain"), ("Second language voice", "second_language")]}
    groups = [("eval_v7 · BAWE assignment prompts, --kind student_essay", rows(essays, "eval_v5")),
              ("eval_v8 · Stack Exchange and Wikinews titles, no --kind", rows(other, "eval_v4"))]
    return interval_chart(
        t, "AI texts labelled Likely AI",
        "Texts written for each test by three small local models, with 95% Clopper Pearson intervals",
        groups, 1.0, [0.95, 0.975, 1.0],
        ["Sources: results/eval_v7/test/checks.json, results/eval_v8/general_test/checks.json"],
        reference=True, x_min=0.95,
        legend=[("filled", "Recommended file (eval_v7)"),
                ("hollow", "File before it: eval_v5 for essays, eval_v4 for other texts")],
        value_header="eval_v7: caught / texts")


# Badges ----------------------------------------------------------------------------------------------

def badge(label, value, color="#0e7490") -> str:
    w = lambda s: int(len(s) * 6.4 + 12)
    lw, vw = w(label), w(value)
    family = "Verdana, 'DejaVu Sans', Geneva, sans-serif"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{lw + vw}" height="20" role="img" '
            f'aria-label="{escape(label)}: {escape(value)}"><clipPath id="r"><rect width="{lw + vw}" height="20" rx="3"/>'
            f'</clipPath><g clip-path="url(#r)"><rect width="{lw}" height="20" fill="#555"/>'
            f'<rect x="{lw}" width="{vw}" height="20" fill="{color}"/></g>'
            f'<g fill="#fff" font-family="{family}" font-size="11" text-anchor="middle">'
            f'<text x="{lw / 2}" y="14">{escape(label)}</text><text x="{lw + vw / 2}" y="14">{escape(value)}</text>'
            f'</g></svg>\n')


# Logo ------------------------------------------------------------------------------------------------

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
# Square around the drawn content of the 1254 px original (content spans x 217 to 1051, y 154 to 982).
LOGO_CROP = (139, 73, 990)
LOGO_SIZE = 520  # shown at 260 px, so sharp on 2x screens


def build_logo():
    chrome = shutil.which("google-chrome") or shutil.which("chromium") or CHROME
    src = OUT / "branding" / "logo.png"
    x, y, side = LOGO_CROP
    scale = LOGO_SIZE / side
    page = (f'<html><body style="margin:0;background:transparent"><div style="width:{LOGO_SIZE}px;height:{LOGO_SIZE}px;'
            f'border-radius:{LOGO_SIZE * 0.07:.0f}px;overflow:hidden;background:{LOGO_BACKGROUND} url({src.as_uri()}) '
            f'no-repeat {-x * scale:.2f}px {-y * scale:.2f}px / {1254 * scale:.2f}px"></div></body></html>')
    with tempfile.TemporaryDirectory() as tmp:
        html = Path(tmp) / "logo.html"
        html.write_text(page)
        subprocess.run([chrome, "--headless", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files",
                        "--default-background-color=00000000", f"--window-size={LOGO_SIZE},{LOGO_SIZE}",
                        f"--screenshot={OUT / 'branding' / 'logo-header.png'}", html.as_uri()],
                       check=True, capture_output=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--logo", action="store_true", help="also crop the header logo, which needs Google Chrome")
    args = ap.parse_args()
    files = {"screenshots/score-cant-tell.svg": terminal_svg(demo_output()),
             "badges/license.svg": badge("license", "Apache 2.0"),
             "badges/python.svg": badge("python", "3.12 | 3.13 | 3.14"),
             "badges/install.svg": badge("install", "from source")}
    for mode, theme in THEMES.items():
        files[f"diagrams/pipeline-{mode}.svg"] = pipeline_svg(theme)
        files[f"charts/learner-checks-{mode}.svg"] = learner_chart(theme)
        files[f"charts/ai-texts-{mode}.svg"] = ai_chart(theme)
    for name, content in files.items():
        (OUT / name).parent.mkdir(parents=True, exist_ok=True)
        (OUT / name).write_text(content, encoding="utf-8", newline="\n")
        print(f"wrote docs/assets/{name}")
    if args.logo:
        build_logo()
        print("wrote docs/assets/branding/logo-header.png")


if __name__ == "__main__":
    main()
