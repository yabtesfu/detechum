# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary: writers checking their own text before they hand it in, above all students and English learners who
fear being falsely accused of using AI. They come worried, often with an essay due, and want to know what a
detector would say about their writing and why. Teachers, reviewers and researchers use the same screen, but
the interface is written for the writer first.

## Product Purpose

Detechum is an open source AI text detector that runs on the writer's own computer. It scores an English text,
turns the score into a calibrated probability with a 90% interval, and gives a label only when measured error
rates support one. Success is a writer who understands what the result means, what it does not mean, and is
never shown a verdict as proof.

## Positioning

It can decline. "Can't tell reliably" and "No verdict" are results, not errors. A label needs the whole
interval on one side of the threshold and the calibration texts of the same length to rule out the other
class. A false accusation is treated as the costlier error (1% target for ruling out a human writer, against
5% for ruling out AI), and English learners are measured as their own group in preregistered evaluations.

## Operating Context

Local web app at 127.0.0.1, started with `detechum-ui`. The writer pastes or opens a .txt file, chooses
nothing more than the calibration (default: student essays of results/eval_v7/calibration.json), and reads
the result. Checks take seconds to a minute with sentence analysis. Used on a laptop, sometimes at phone width.

## Capabilities and Constraints

- Shows exactly what `detechum.cli.analyse` returns: the four verdicts word for word, P(AI) with its 90%
  interval, the sentences that raise the score (a separate measure, never merged with P(AI)), the reasons,
  the caveat text, and normalization findings (invisible characters, lookalike letters) reported as findings.
- Adds no detection logic. Revision mode has no backend: its page is a labelled preview, never faked results,
  never the words "undetectable", "guaranteed human" or "bypasses", no evasion tricks.
- Plain HTML, CSS and JavaScript served by FastAPI (optional `[ui]` extra). No build step, no new
  dependencies, no web fonts fetched from the network, no paid services.
- Text stays on the computer: the server binds 127.0.0.1 only and nothing is saved.
- No dash punctuation in UI copy.

## Brand Commitments

- Name: Detechum. Tagline: "Evidence before certainty."
- Logo: a wireframe human face under a detective's hat on a near black tile, with a cyan accent
  (docs/assets/branding/logo-header.png, logo.png).
- Voice: plain, careful, specific, never hype; describes the text, never the person's intent.

## Evidence on Hand

- Published evaluation results in README.md and results/eval_v1 to eval_v6 (for example, version 5 test:
  0 of 2,539 Chinese learner texts labelled AI, 803 of 833 AI essays caught).
- No users, testimonials, hosted service, or adoption figures exist; none may be invented.

## Product Principles

1. Never falsely accuse a writer; when in doubt, decline.
2. Declining is a first class answer, presented with the same care as a label.
3. Every verdict shows the numbers and reasons behind it.
4. The writer's text never leaves their computer.
5. Speak to a worried writer in plain words before showing the instrument.

## Accessibility & Inclusion

WCAG 2.2 AA contrast, full keyboard use, screen reader semantics, usable from 320 px wide, reduced motion
respected. Many users read English as a second language: short sentences, no idioms.
