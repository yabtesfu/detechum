---
name: Detechum
description: Evidence before certainty. A local AI text checker that shows its numbers and can decline.
colors:
  desk: "#0b1014"
  desk-dot: "#16222b"
  desk-ink: "#e6ecef"
  desk-muted: "#a2afb8"
  desk-faint: "#1a2731"
  focus-desk: "#4fd0e4"
  card: "#f4f1e6"
  field: "#fffdf6"
  paper: "#ebe6d6"
  paper-2: "#e2dccb"
  bevel-hi: "#fffdf6"
  bevel-lo: "#bfb8a0"
  hard: "#05080b"
  bar: "#0a6b80"
  bar-ink: "#f5fbfc"
  bar-off: "#d6d0bd"
  bar-off-ink: "#131c24"
  ink: "#131c24"
  ink-2: "#33414d"
  muted: "#535f69"
  rule: "#d3cdb9"
  rule-strong: "#8f8a78"
  block: "#8f8a78"
  track: "#ddd6c3"
  accent: "#0a6b80"
  accent-strong: "#08586a"
  accent-press: "#064654"
  accent-hi: "#3d97aa"
  accent-lo: "#053d49"
  accent-ink: "#f5fbfc"
  accent-soft: "#dcefef"
  focus: "#0a6b80"
  error: "#a3341f"
  error-bg: "#fbeeea"
  error-line: "#b8573f"
  warn: "#5a3b00"
  warn-bg: "#fdf3df"
  warn-line: "#b78a2c"
  px-k: "#0b1014"
  px-w: "#e6ecef"
  px-g: "#9fb0bb"
  px-c: "#22c3dd"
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
  none-line: "#a9a79d"
  none-band: "#77776e"
typography:
  wallpaper:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "clamp(3rem, 9vw, 7.5rem)"
    fontWeight: 800
    lineHeight: 0.9
    letterSpacing: "-0.03em"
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
  bar-label:
    fontFamily: "system-ui, -apple-system, \"Segoe UI\", Roboto, \"Helvetica Neue\", Arial, sans-serif"
    fontSize: "0.875rem"
    fontWeight: 700
    lineHeight: 1.2
  mono:
    fontFamily: "ui-monospace, \"SF Mono\", Menlo, Consolas, monospace"
    fontSize: "0.875rem"
rounded:
  none: "0"
  pill: "999px"
spacing:
  xs: "0.5rem"
  sm: "0.75rem"
  md: "1rem"
  lg: "1.5rem"
  xl: "2rem"
  2xl: "3rem"
  taskbar: "3.25rem"
  container: "72rem"
components:
  window:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "0 1.5rem 1.5rem"
  window-bar:
    backgroundColor: "{colors.bar-off}"
    textColor: "{colors.bar-off-ink}"
    typography: "{typography.bar-label}"
    height: "30px"
    padding: "2px 4px 2px 0.75rem"
  window-bar-active:
    backgroundColor: "{colors.bar}"
    textColor: "{colors.bar-ink}"
  window-fold:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    size: "24px"
  details-bar:
    backgroundColor: "{colors.bar-off}"
    textColor: "{colors.bar-off-ink}"
    typography: "{typography.bar-label}"
    height: "36px"
    padding: "2px 0.75rem"
  details-bar-hover:
    backgroundColor: "{colors.paper-2}"
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.accent-ink}"
    rounded: "{rounded.none}"
    height: "44px"
    padding: "0 1.125rem"
  button-primary-hover:
    backgroundColor: "{colors.accent-strong}"
  button-primary-active:
    backgroundColor: "{colors.accent-press}"
  button-quiet:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    height: "44px"
    padding: "0 1.125rem"
  button-quiet-hover:
    backgroundColor: "{colors.paper}"
  button-quiet-active:
    backgroundColor: "{colors.paper-2}"
  button-small:
    height: "40px"
    padding: "0 0.75rem"
  taskbar:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    height: "{spacing.taskbar}"
  task-button:
    backgroundColor: "{colors.card}"
    textColor: "{colors.ink}"
    height: "38px"
    padding: "0 0.75rem"
  task-button-current:
    backgroundColor: "{colors.paper-2}"
  tray:
    backgroundColor: "{colors.field}"
    textColor: "{colors.muted}"
    height: "38px"
  field:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "1rem"
  sentence-blocks:
    backgroundColor: "{colors.field}"
    textColor: "{colors.block}"
    height: "6px"
---

# Design System: Detechum

## Overview

**Creative North Star: "Night desk"**

Detechum runs as a small desktop on the writer's own computer. The logo's near black tile becomes the desk, dithered in a 6px checker; the logo's cyan lights the title bar of the window that matters; cream windows with bevelled 2px edges hold the work; a taskbar fixed to the bottom of the screen is the main navigation, with the pixel mark and wordmark as its start button and a "Local only" tray at its right end. The retro shell is a frame that says "this is a program on your machine, nothing is sent anywhere", and it stops at the window edge.

Inside each window the content stays calm. Every word of a result is set in the plain system sans at full reading size; the P(AI) dial carries its value and its 90% interval together, with the threshold drawn plainly; the four verdict colours are distinct, quiet hues and none of them is an alarm red. A worried writer should read the verdict and its reasons first and only then notice the desk around them. The shell supplies chrome (title bars, bevels, the taskbar, pixel icons, the stepped window pop, the block bars) and never supplies a tone of voice; even the window names in the title bars are plain words in the body face.

The system follows the operating system's colour scheme. The desk stays night in both schemes. In the dark scheme the windows turn charcoal (#151b20), the active title bar turns to the bright logo cyan (#4fd0e4) with dark ink, and the verdict hues lift to pastel tints; those values live in the sidecar.

**Key Characteristics:**
- A dithered near black desk with cream windows on it, square corners everywhere.
- 2px hard borders (#05080b) plus a 2px inset bevel on every raised surface; pressed states swap the bevel.
- Window title bars carry plain window names (Your text, Result, Why) in the body face; only the active window's bar is cyan.
- A bottom taskbar is the navigation; the current task button looks pressed in.
- Pixel-art icons drawn from grids (the 14 by 14 mark, 12 by 12 verdict icons), rendered with crisp edges.
- Calm content: system sans, the P(AI) dial with its interval inside, four verdict colours, light 20-block sentence bars.

## Colors

A night desk in two tones of near black, cream window stock, one deep cyan accent, and four quiet verdict hues; amber and a brick error colour are reserved for notices and form errors.

### Primary
- **Logo Cyan, deepened** (#0a6b80): the active title bar, the primary button, links, the focus ring inside windows, the checkbox, and finding notices. It is the logo's cyan pulled darker so it holds contrast on cream; hover and pressed steps are #08586a and #064654, and its bevel pair is #3d97aa over #053d49.
- **Bright Logo Cyan** (#4fd0e4): the focus ring on the desk itself (page heads), and the accent of the whole dark scheme.

### Neutral
- **Night Desk** (#0b1014): the page background, the logo's tile, dithered with **Desk Dot** (#16222b) in a 45 degree checker at 6px.
- **Desk Ink** (#e6ecef) and **Desk Muted** (#a2afb8): page titles, ledes and footer text set directly on the desk.
- **Desk Faint** (#1a2731): the oversized wallpaper wordmark only, barely above the desk.
- **Window Cream** (#f4f1e6): windows, the taskbar, quiet buttons. **Field Cream** (#fffdf6): text areas, selects, the tray, block bar wells, and the bevel highlight. **Paper** (#ebe6d6) and **Paper 2** (#e2dccb): hover and pressed fills.
- **Bevel Shade** (#bfb8a0): the lower right bevel edge on cream.
- **Hard Line** (#05080b): every 2px border and the rule under every title bar.
- **Inactive Bar** (#d6d0bd) with ink #131c24: title bars of windows that are not active, and the Details bar.
- **Ink** (#131c24), **Ink 2** (#33414d), **Muted** (#535f69): text inside windows and secondary text.
- **Rule** (#d3cdb9), **Rule Strong** (#8f8a78), **Track** (#ddd6c3): hairlines between list items and around block bars, dashed preview frames, and the empty dial track.
- **Block** (#8f8a78, #5f6b74 in dark): the filled cells of sentence block bars, a mid tone so the bars read as a measure, not an alarm.
- **Pixel set** (#0b1014, #e6ecef, #9fb0bb, #22c3dd): the four fills of the pixel mark, the logo's own colours, used nowhere else.

### Verdict colours
Each verdict has an ink, a tint background, a line and a band (the band draws the dial interval).
- **Human Green** (#1f6b4a on #e6f3ec, line #8cc5a8, band #2f8a62): "Likely human written".
- **Undecided Indigo** (#33408f on #ebedf9, line #9ea7dd, band #4c5ac2): "Can't tell reliably".
- **AI Plum** (#6c2f7c on #f4eaf6, line #c9a1d3, band #8f449f): "Likely AI written or AI edited".
- **No Verdict Stone** (#4a4a44 on #efeee9, line #a9a79d, band #77776e): "No verdict", always with dashed edges.

### Status
- **Brick** (#a3341f on #fbeeea, line #b8573f): form errors only.
- **Amber** (#5a3b00 on #fdf3df, line #b78a2c): the demo banner, the demo tag and calibration warnings.

### Named Rules
**The No Alarm Red Rule.** No verdict is ever red, orange or any colour that reads as danger; "Likely AI" is plum. Brick belongs to form errors only, never to a result.

**The Colour Is Never Alone Rule.** Every verdict carries its pixel icon and its full name in text, and every verdict swatch in a list is a bordered square; "No verdict" is told apart by dashed borders and outlines as well as by stone grey.

**The One Lit Bar Rule.** Only the window that holds the current task (the editor on Check, the result window on Result) gets the cyan title bar; every other bar is inactive cream grey.

## Typography

**Body and display font:** system-ui, -apple-system, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif. No web fonts are fetched. The system face reads as the writer's own computer and stays legible for second language readers; it also sets the window names in the title bars.
**Mono font:** ui-monospace, "SF Mono", Menlo, Consolas, monospace, for code and the revision template only.

### Hierarchy
- **Wallpaper** (800, clamp(3rem, 9vw, 7.5rem), line height 0.9, tracking -0.03em): the wordmark printed on the desk in Desk Faint, decorative, hidden below 30rem.
- **Display** (700, 1.75rem, 1.2, -0.02em): page titles on the desk ("Check a text", "Result").
- **Figure** (700, 2.75rem, 1, -0.02em, tabular figures): the P(AI) value in the dial.
- **Headline** (700, 1.375rem, 1.2): the verdict name in its verdict ink.
- **Title** (600, 1.0625rem, 1.3, -0.01em): window headings that differ from the window's bar name.
- **Body** (400, 1rem, 1.6): all reading text. Ledes step up to 1.0625rem.
- **Quote** (400, 1.0625rem, 1.55): quoted sentences in the sentence list.
- **Label** (600, 0.875rem): sentence index, effect size, fact terms, legend, tray, task buttons. The interval line inside the dial uses 600 at 0.8125rem in Ink 2.
- **Bar label** (700, 0.875rem, 1.2): window names in title bars and the Details bar, truncated with an ellipsis.
- **Mono** (0.875rem): code and the revision template.

### Named Rules
**The Chrome Only Rule.** The shell never changes the content's type. Title bars name windows in plain words in the body face; monospace appears in code and the template only; the verdict, its summary, the caveat, reasons and quoted sentences stay in the body face at full size. No pixel font is used for text.

**The One Name Rule.** A window is named once. When its own heading matches its bar name, the heading is visually hidden and kept for screen readers, so the eye reads the bar and assistive technology reads the heading.

**The Tabular Numbers Rule.** Every number that can change (P(AI), interval ends, threshold, effect sizes, facts) uses tabular figures.

## Layout

Mobile first in one column from 320px. The content column is capped at 72rem with a gutter of clamp(1rem, 4vw, 2rem). At 64rem and up the layout becomes two columns, a flexible main column and a 22rem side column; on the result view the result window sits in the right column and scrolls with the page. Windows are separated by 1.5rem; window padding is 1.5rem (1rem below 30rem). The spacing scale is 0.5, 0.75, 1, 1.5, 2 and 3rem.

The taskbar is fixed to the bottom at 3.25rem tall. The footer reserves that height and the document keeps a matching bottom scroll padding (taskbar plus 1rem), so neither content nor a focused control hides behind it. Below 40rem the tray is hidden. Below 30rem the wallpaper is hidden, the start button shrinks to the pixel mark alone (the wordmark stays for screen readers), the four task buttons flex to fill the row, and the text area drops to 7rem. Buttons and selects are at least 44px tall; taskbar buttons are 38px and small buttons 40px.

## Elevation & Depth

Depth comes from bevels, not shadows. Nothing casts a blurred or offset shadow; surfaces sit flat on the desk and look raised only through a 2px inset bevel inside a 2px hard border.

**Shadow Vocabulary**
- **bevel** (`inset 2px 2px 0 #fffdf6, inset -2px -2px 0 #bfb8a0`): windows, quiet buttons, task buttons, the fold button.
- **bevel-pressed** (`inset 2px 2px 0 #bfb8a0, inset -2px -2px 0 #fffdf6`): the current task button, the tray, and any button while pressed (together with a 1px translate).
- **bevel-field** (`inset 2px 2px 0 #bfb8a0`): sunken wells for text areas and selects.
- **bevel-primary** (`inset 2px 2px 0 #3d97aa, inset -2px -2px 0 #053d49`): the primary button, swapped when pressed.
- **taskbar edge** (`inset 0 2px 0 #fffdf6` under a 2px top border): the taskbar.

### Named Rules
**The Bevel Not Blur Rule.** Raised means a light top left edge and a dark bottom right edge; pressed means the reverse. Never add a blurred, offset or coloured drop shadow.

**The Light Measure Rule.** Sentence block bars sit flat inside a 1px Rule frame with no bevel and no hard border; a measure inside a window stays lighter than the chrome around it.

## Shapes

Square corners throughout: windows, buttons, fields, notices, title bars and verdict swatches all have 0 radius, and every raised edge is a 2px solid Hard Line. Hairlines inside windows are 1px Rule. Dashed edges mean "not a real result" (No verdict, the revision preview frame). Round forms belong only to things that are round by nature: the P(AI) dial with its round caps, the point marker, the interval swatch (999px) and the loading spinner.

Pixel art is drawn, never typed: the mark is a 14 by 14 grid and the verdict icons are 12 by 12 grids, built as runs of rects with crisp edges and filled in the current text colour. The desk dither is a pure CSS checker.

### Named Rules
**The Square Window Rule.** No rounded corners on any window, control, notice or swatch. A radius appears only on the dial and its legend marks.

## Components

### Windows
A cream card becomes a window when it has a name. **Shape:** 0 radius, 2px hard border, bevel, padding 0 1.5rem 1.5rem. **Title bar:** 30px minimum, the window name in Bar label type, inactive cream grey (#d6d0bd) or, on the active window, cyan (#0a6b80) with near white ink, and a 2px hard rule under it. Names are plain words: Your text, Result, Why, Sentences that raise the score most, Found in the input, Compared with, Settings, Detector, Reading a verdict, Limits, How it will work. **Fold:** a 24px bevelled square at the right of the bar showing a minimise line, or an outlined box when folded; folding hides everything but the bar and updates `aria-expanded` and the button's label. **Entry:** each window pops in with a clip from 30% inset to none over 0.2s in 4 steps.

**The Unfoldable Result Rule.** The result window and the editor (Your text) are fixed: they get no fold button, so the verdict can never be hidden.

### Details
Details is a window whose summary is its title bar: 36px, inactive bar colours, Bar label type, a chevron drawn from two borders at the right that points down when closed and up when open, Paper 2 on hover, and a 2px hard rule under it when open.

### Buttons
Square, 44px tall, 2px hard border, 600 weight. **Primary** (Check text, Use these settings): cyan fill with the cyan bevel; hover #08586a; pressed #064654 with the bevel swapped and a 1px shift. **Quiet** (everything else): window cream with the cream bevel, so it stays visible on the desk; hover Paper, pressed Paper 2. **Small:** 40px tall, 0.875rem. **Disabled:** 50% opacity, not allowed cursor, no shift. **Focus:** a 3px solid ring offset 2px, cyan inside windows and bright cyan on the desk.

### Taskbar
Fixed to the bottom, window cream, a 2px hard top border with a light inset edge. **Start button:** the pixel mark at 22px plus "Detechum" in 700; on phones the mark alone. **Task buttons:** bevelled cream, 38px, 500 weight; the current page is pressed in (bevel-pressed, Paper 2, 700); on phones they share the row equally. **Tray:** a sunken Field Cream well with a lock icon and "Local only" in Muted.

### Inputs
Text area and select on Field Cream with a 2px hard border and the sunken bevel; the text area is at least 14rem tall with 1rem padding and line height 1.65. The checkbox uses the accent colour.

### Result window and the P(AI) dial (signature)
The verdict head spans the window width on the verdict tint, with a 2px verdict line under it: the 12 by 12 pixel icon at 2.25rem in verdict ink, the verdict name in Headline, the summary in body ink, then the caveat in Ink 2 at 0.875rem above a 1px verdict line. Below it the dial: an arc up to 15rem wide with a 14px Track stroke, the 90% interval as a 14px band in the verdict band colour, the threshold as a 3px ink tick with its value, and the point as a cream circle with a 4px ink ring. The centre holds the P(AI) value in Figure type and, directly under it, the interval in words ("90% interval 0.23 to 0.41"), so the value and its interval are never separated. A small legend names point, interval and threshold. "No verdict" adds a dashed inner outline to the head. The interval is set on two lines ("90% interval" over "0.23 to 0.41") so the range never breaks in the middle. From 64rem wide the result window tightens so the value and its interval clear the taskbar on a laptop screen: 1rem window padding, the verdict name at Title size, the summary at 0.875rem and the dial at most 12.5rem wide, or 10.5rem when the screen is under 56rem tall.

### Sentence signals
Sentences divided by 1px rules: index and effect in Label, then a 20-block bar (a Field Cream well inside a 1px Rule frame, 20 equal cells 6px tall, filled in Block in proportion to the strongest sentence, at least one), then the quote in Quote type and the "Without it" line in Muted.

### Notices
Square, 2px border, 0.75rem by 1rem padding, bold title. **Warning:** amber. **Finding:** Accent Soft with an accent border. **Unavailable:** stone tint with a dashed stone border. The demo banner runs across the top of the page in amber with a 1px line.

## Do's and Don'ts

### Do:
- **Do** set every result word (verdict, summary, caveat, reasons, quoted sentences) in the system sans body face at full size; the shell is chrome only.
- **Do** give every raised surface a 2px #05080b border and the inset bevel, and swap the bevel when it is pressed.
- **Do** name each window in plain words in its title bar (700, 0.875rem, body face), and light only the active window's bar in cyan (#0a6b80, #4fd0e4 in dark).
- **Do** visually hide a window's heading when it repeats the bar name, and keep it for screen readers.
- **Do** keep the result window and the editor fixed, with no fold button.
- **Do** keep the 90% interval inside the dial, directly under the P(AI) value.
- **Do** draw verdict icons and the mark from pixel grids with crisp edges, filled in the current text colour.
- **Do** pair every verdict colour with its pixel icon and full verdict name, and mark "No verdict" with dashed edges.
- **Do** use tabular figures for every changing number.
- **Do** keep the taskbar at the bottom as the main navigation, with the current page pressed in, and keep bottom scroll padding so nothing hides behind it.
- **Do** respect reduced motion: the window pop and the spinner stop.

### Don't:
- **Don't** use red, orange or any alarm colour for a verdict; brick (#a3341f) is for form errors only.
- **Don't** round the corners of windows, buttons, fields, notices or swatches; radius belongs to the dial and its legend marks only.
- **Don't** add blurred, offset or coloured drop shadows; depth is bevels.
- **Don't** set window names, result text or anything outside code and the template in monospace, and never use a pixel font for text.
- **Don't** bevel or hard border the sentence block bars; they stay a light 1px frame.
- **Don't** add a fold or close control to the result window.
- **Don't** separate the P(AI) value from its interval.
- **Don't** light more than one title bar in cyan at a time.
- **Don't** let colour carry meaning alone.
- **Don't** fetch web fonts or icon packages; use system faces and inline grids.
