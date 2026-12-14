---
name: Detechum
description: Evidence before certainty. A local AI text checker that shows its numbers and can decline.
colors:
  paper: "#f4f6f8"
  card: "#fcfdfd"
  paper-2: "#edf1f4"
  ink: "#131c24"
  ink-2: "#33414d"
  muted: "#56636e"
  rule: "#dde3e8"
  rule-strong: "#9aa6b0"
  track: "#e3e8ec"
  accent: "#0a6b80"
  accent-strong: "#08586a"
  accent-press: "#064654"
  accent-ink: "#f5fbfc"
  accent-soft: "#e2f2f5"
  focus: "#0a6b80"
  error: "#a3341f"
  error-bg: "#fbeeea"
  error-line: "#e3a897"
  warn: "#5a3b00"
  warn-bg: "#fdf3df"
  warn-line: "#d9a441"
  human: "#1f6b4a"
  human-bg: "#e6f3ec"
  human-line: "#8cc5a8"
  human-band: "#2f8a62"
  cant: "#33408f"
  cant-bg: "#ebedf9"
  cant-line: "#9ea7dd"
  cant-band: "#4c5ac2"
  ai: "#6c2f7c"
  ai-bg: "#f4eaf6"
  ai-line: "#c9a1d3"
  ai-band: "#8f449f"
  none: "#4a4a44"
  none-bg: "#efeee9"
  none-line: "#b9b7ad"
  none-band: "#77776e"
typography:
  display:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "1.75rem"
    fontWeight: 700
    lineHeight: 1.2
    letterSpacing: "-0.02em"
  figure:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "2.75rem"
    fontWeight: 700
    lineHeight: 1
    letterSpacing: "-0.02em"
    fontFeature: "\"tnum\""
  headline:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "1.375rem"
    fontWeight: 700
    lineHeight: 1.2
  title:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 600
    lineHeight: 1.3
    letterSpacing: "-0.01em"
  body:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "1rem"
    fontWeight: 400
    lineHeight: 1.6
  quote:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "1.0625rem"
    fontWeight: 400
    lineHeight: 1.55
  label:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 600
    lineHeight: 1.6
  caption:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "0.8125rem"
    fontWeight: 400
    lineHeight: 1.6
  mono:
    fontFamily: "ui-monospace, \"SF Mono\", Menlo, Consolas, monospace"
    fontSize: "0.875rem"
    fontWeight: 400
    lineHeight: 1.6
rounded:
  card: "16px"
  control: "10px"
  inner: "10px"
  pill: "999px"
spacing:
  xs: "0.5rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "1.5rem"
  xl: "2rem"
  2xl: "3rem"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.control}"
    padding: "0 1.125rem"
    height: "44px"
  button-primary-hover:
    backgroundColor: "{colors.accent-strong}"
    textColor: "{colors.accent-ink}"
  button-primary-active:
    backgroundColor: "{colors.accent-press}"
  button-quiet:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "0 1.125rem"
    height: "44px"
  button-quiet-hover:
    backgroundColor: "{colors.paper}"
  button-quiet-active:
    backgroundColor: "{colors.paper-2}"
  button-small:
    padding: "0 0.75rem"
    height: "40px"
    typography: "{typography.label}"
  card:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.card}"
    padding: "{spacing.lg}"
  input:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.control}"
    padding: "{spacing.md}"
  nav-link:
    textColor: "{colors.muted}"
    rounded: "{rounded.control}"
    padding: "0 0.75rem"
    height: "40px"
  nav-link-current:
    backgroundColor: "{colors.paper-2}"
    textColor: "{colors.ink}"
  notice-warning:
    backgroundColor: "{colors.warn-bg}"
    textColor: "{colors.warn}"
    rounded: "{rounded.inner}"
    padding: "0.75rem 1rem"
  notice-finding:
    backgroundColor: "{colors.accent-soft}"
    textColor: "{colors.ink}"
    rounded: "{rounded.inner}"
    padding: "0.75rem 1rem"
  form-error:
    backgroundColor: "{colors.error-bg}"
    textColor: "{colors.error}"
    rounded: "{rounded.inner}"
    padding: "0.75rem 1rem"
  demo-tag:
    backgroundColor: "{colors.warn-bg}"
    textColor: "{colors.warn}"
    rounded: "{rounded.pill}"
    padding: "0.25rem 0.75rem"
  score-head-human:
    backgroundColor: "{colors.human-bg}"
    textColor: "{colors.human}"
  score-head-cant-tell:
    backgroundColor: "{colors.cant-bg}"
    textColor: "{colors.cant}"
  score-head-ai:
    backgroundColor: "{colors.ai-bg}"
    textColor: "{colors.ai}"
  score-head-none:
    backgroundColor: "{colors.none-bg}"
    textColor: "{colors.none}"
---

# Design System: Detechum

## Overview

**Creative North Star: "The Calibrated Instrument"**

Detechum looks like the category it belongs to, on purpose: a clean, cool, near white checker with the writer's text on the left and a score dial on the right, built to the standard of Apple's system apps, Stripe, Linear and Grammarly. The familiarity is a kindness to a worried writer. Nothing about the frame should make them work to find the answer, so the frame stays quiet: white cards on a cool grey ground, one cyan primary, system sans throughout, figures in tabular numerals.

The character lives in how the instrument reports. The dial never shows a lone percentage; it always carries the 90% interval as a coloured arc and the threshold as a dark tick, with a legend that names all three. The four verdicts each have their own calm colour, icon and full name, and declining to label ("Can't tell reliably", "No verdict") is drawn with exactly the same care as a label. There is no alarm red anywhere in the verdict language, because a label is a statistical signal and never a finding of guilt.

The system is light and dark from one set of role tokens: every colour has a dark counterpart under `prefers-color-scheme: dark`, the accent brightening to the logo's own cyan on the dark ground. It rejects the category's habits of a single big red percentage, gamified meters, hype colour and decorative chrome.

**Key Characteristics:**
- Cool near white ground with white cards, a hairline border and a soft two layer shadow.
- One filled primary action per view, in the logo's cyan deepened for contrast.
- Four verdict palettes (green, indigo, plum, warm grey with a dashed edge), none of them red.
- The P(AI) dial always shows point, interval and threshold together, with a legend.
- System sans for everything, tabular figures for every number.
- Mobile first, one column from 320px, a two column grid with a 22rem side column from 64rem.

## Colors

A quiet cool grey and white frame, one deep cyan for action and focus, and four calm, distinct verdict families that each come as text, tint, line and band.

### Primary
- **Logo Cyan** (#0a6b80): the one filled button, links, focus rings, the caret, the active toggle and the finding notice edge. Deepened from the logo's cyan for contrast on light grounds; in dark mode it becomes #4fd0e4 with near black text (#04232a) on it.
- **Cyan Deep** (#08586a) and **Cyan Pressed** (#064654): hover and active fills of the primary button, and link hover.
- **Cyan Wash** (#e2f2f5): the finding notice, the inserted line in the revision preview, and text selection.

### Verdict families
Each verdict has four steps: text (for the verdict name and icon), a tint (for the score card head and swatch fill), a line (for borders inside the score card) and a band (for the interval arc on the dial).
- **Human Green** (#1f6b4a, tint #e6f3ec, line #8cc5a8, band #2f8a62): "Likely human written".
- **Undecided Indigo** (#33408f, tint #ebedf9, line #9ea7dd, band #4c5ac2): "Can't tell reliably".
- **AI Plum** (#6c2f7c, tint #f4eaf6, line #c9a1d3, band #8f449f): "Likely AI written or AI edited".
- **No Verdict Stone** (#4a4a44, tint #efeee9, line #b9b7ad, band #77776e): "No verdict", always paired with a dashed edge.

### Status
- **Caution Amber** (#5a3b00 on #fdf3df, line #d9a441): the demo banner, the demo tag and calibration warnings. It marks the reliability of the tool, never the writer.
- **Error Rust** (#a3341f on #fbeeea, line #e3a897): form and request errors only. It is never used for a verdict.

### Neutral
- **Cool Paper** (#f4f6f8): the page ground.
- **Card White** (#fcfdfd): cards, header, footer and inputs.
- **Sunk Paper** (#edf1f4): the current nav item, pressed quiet buttons, the preview frame and skeleton bars.
- **Ink** (#131c24), **Ink Soft** (#33414d) and **Muted** (#56636e): body text, secondary text such as caveats, and hints, labels and captions.
- **Hairline** (#dde3e8) and **Strong Rule** (#9aa6b0): card borders and dividers; control borders and dashed preview frames.
- **Track** (#e3e8ec): the empty part of the dial and the sentence effect bars.

### Named Rules
**The No Alarm Red Rule.** No verdict is ever drawn in red or orange. Human, undecided, AI and no verdict use green, indigo, plum and stone; rust is reserved for software errors.

**The Never Colour Alone Rule.** Every verdict carries its icon and its full name next to its colour, and the no verdict state adds a dashed edge, so the result reads in greyscale and in forced colours.

**The One Cyan Rule.** Cyan means "act here" or "you are here": the primary button, links, focus and the finding notice. It never decorates.

## Typography

**Display, Body and Label Fonts:** the system sans stack (system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif), which renders as SF on a Mac. No web fonts are fetched; the product runs offline on 127.0.0.1.
**Mono Font:** ui-monospace, "SF Mono", Menlo, Consolas, monospace, for file paths and the revision template.

The type is plain and native on purpose: it should read like a system utility, not a brand site. Weight, not size, does most of the ranking.

### Hierarchy
- **Display** (700, 1.75rem, line height 1.2, tracking -0.02em): the one page heading per view ("Check a text", "Result").
- **Figure** (700, 2.75rem, line height 1, tracking -0.02em, tabular): the P(AI) value inside the dial. Nothing else is this large.
- **Headline** (700, 1.375rem, line height 1.2): the verdict name in the score card head, in the verdict colour.
- **Title** (600, 1.0625rem, line height 1.3): card titles, section headings and the details summary.
- **Body** (400, 1rem, line height 1.6): all running text. Ledes step up to 1.0625rem in Muted with a 60ch measure.
- **Quote** (400, 1.0625rem, line height 1.55): the quoted sentences in "Sentences that raise the score most".
- **Label** (600, 0.875rem): sentence indexes, effect figures, fact terms, the demo tag and small buttons. Hints use the same size at 400 in Muted.
- **Caption** (400, 0.8125rem): calibration file paths and preview labels.

### Named Rules
**The Tabular Figures Rule.** Every number a writer might compare (P(AI), interval ends, threshold, raw score effects, facts) uses tabular numerals so columns and repeated values line up.

## Layout

Mobile first in one column from 320px. Content sits in a centred container of 72rem with a fluid gutter (clamp(1rem, 4vw, 2rem)). From 64rem the check and result views become a two column grid: a flexible main column and a 22rem side column, 1.5rem apart. On Check the side column holds the idle dial and the comparison card; on Result it holds the score card, which is sticky at the top. Below 64rem the score card comes first.

Spacing follows a six step scale (0.5, 0.75, 1, 1.5, 2 and 3rem). Cards pad at 1.5rem (1rem below 30rem) and stack 1.5rem apart; elements inside a card sit 1rem apart. Page headings take 2rem above and 1.5rem below. Facts become a two column definition list (12rem terms) from 40rem, and the revision preview splits 3 to 2 from 44rem. Lists of repeated items (sentences, verdict guide entries) are divided by hairlines, not boxed.

## Elevation & Depth

Nearly flat, with one ambient lift. Cards sit on the paper with a hairline border and a soft two layer shadow; nothing else casts a shadow. Depth between regions comes from the tonal step between Cool Paper, Card White and Sunk Paper, and the score card head is lifted only by its verdict tint.

**Shadow Vocabulary**
- **card** (`0 1px 2px rgb(16 28 38 / 0.07), 0 2px 6px rgb(16 28 38 / 0.05)`; dark `rgb(0 0 0 / 0.35)` and `rgb(0 0 0 / 0.2)`): every card, including the score card and the details card.

### Named Rules
**The One Shadow Rule.** The card shadow is the only shadow. Buttons, notices, inputs, the header and the dial stay flat.

## Shapes

Softly rounded and consistent: cards at 16px, controls (buttons, inputs, nav links, selects) at 10px, inner panels (notices, form errors, the revision template and preview frame) at 10px, and pills (the demo tag, signal bars, the interval legend swatch) fully round. The score card head clips to the card radius at its top corners. Borders are 1px hairlines everywhere except two deliberate signals: a 2px dashed edge for the no verdict state and the unavailable notice, and a 2px dashed Strong Rule frame around the revision preview to mark it as a mock. The dial stroke is 14px with round caps.

## Components

### Buttons
Solid and calm, one primary per view.
- **Primary** (Logo Cyan fill, near white text, 10px radius, 44px tall, 1.125rem side padding, 600 weight): "Check text" and the one main action. Hover Cyan Deep, active Cyan Pressed.
- **Quiet** (transparent, Ink text, 1px Strong Rule border): secondary actions such as "Edit the text" and "Check another text". Hover fills Cool Paper and darkens the border to Ink Soft; active fills Sunk Paper.
- **Small** (40px tall, 0.75rem padding, 0.875rem text): the demo banner and compact actions.
- **Disabled**: 50% opacity, not allowed cursor, no hover change.
- **Focus**: 3px Logo Cyan outline, 2px offset, on every interactive element.

### Cards
White panels with a 1px Hairline border, 16px radius, the card shadow and 1.5rem padding. A card title in Title type opens each one; an optional intro paragraph follows in Muted. The details card is a native `details` element whose 44px summary ends in a drawn chevron that rotates over 200ms.

### Inputs
The textarea and selects share Card White, a 1px Strong Rule border and a 10px radius. The textarea is 14rem tall (9rem below 30rem) with 1rem padding and line height 1.65. Hover darkens the border to Ink Soft; focus adds the 3px cyan outline at a 1px offset and turns the border cyan. The sentence analysis switch is a native checkbox tinted with the accent, separated from the editor by a hairline.

### Navigation
A white header with a hairline under it: the logo tile (8px radius) and the bold wordmark on the left, the tagline after a hairline divider from 48rem, and four text links on the right. Links are 40px tall, Muted at 500 weight; hover fills Cool Paper with Ink text; the current page fills Sunk Paper at 600 weight.

### Notices
Inner panels with a 1px edge, 10px radius and 0.75rem by 1rem padding, with a bold title line. Warning uses Caution Amber; finding uses Cyan Wash with a cyan edge; unavailable uses the No Verdict Stone tint with a 2px dashed edge. Form errors use Error Rust on its tint.

### Score card (signature)
The result's anchor. Its head is tinted with the verdict family and divided from the body by the verdict line: a 2.25rem stroked icon, the verdict name in Headline type and verdict colour, a summary in Ink and the standing caveat in Ink Soft above a verdict coloured hairline. The body holds the P(AI) dial: a 240 degree track in Track grey, the 90% interval as a band in the verdict band colour, a dark threshold tick labelled with its value, the point as a white dot with a 4px Ink ring, and the figure centred inside. A legend lists point, interval and threshold with matching swatches, followed by the interval in words. The no verdict card swaps its border for a 2px dashed Stone edge. On Check the same card sits idle, reading "No result yet", over the four possible outcomes, each with a 0.75rem swatch.

### Sentence signals
A hairline divided list: a Label row with the sentence index and its effect, a 4px pill bar in Track filled with Muted, the sentence in Quote type, and a caption line with the score without it.

### Demo banner and tag
A full width Caution Amber strip above the header with the stand in score control, and a pill tag above demo results. Both say plainly that the result is not from the model.

## Do's and Don'ts

### Do:
- **Do** show P(AI) with its 90% interval band and threshold tick every time the dial carries a value, plus the legend that names them.
- **Do** give the four verdicts their own family (text, tint, line, band) and always pair the colour with the verdict's icon and full name.
- **Do** draw "Can't tell reliably" and "No verdict" with the same card, icon and typography as a label; the no verdict state keeps its 2px dashed edge.
- **Do** keep one filled Logo Cyan (#0a6b80) button per view and make every other action a quiet button.
- **Do** use tabular figures for every number a writer compares.
- **Do** define every new colour as a role token with a light value and a `prefers-color-scheme: dark` value.
- **Do** keep touch targets at 40px or more (44px for primary controls) and the 3px focus outline on everything interactive.

### Don't:
- **Don't** use red, orange or any alarm colour for a verdict; Error Rust (#a3341f) is for software errors only.
- **Don't** show a lone percentage or a dial without its interval and threshold.
- **Don't** add shadows beyond the single card shadow, or lift buttons, notices or the header.
- **Don't** fetch web fonts or introduce a display face; the system sans stack is the whole type system.
- **Don't** let colour carry meaning by itself anywhere, including the demo and warning states.
- **Don't** add small uppercase labels above headings, decorative gradients or illustration; the frame stays quiet so the result can speak.
