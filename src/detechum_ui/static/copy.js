// Wording the interface adds around the tool's own output. The verdict names, reasons and caveats
// come from detechum.cli unchanged; only the one line summaries below are written for the interface.
// Keyed by the exact verdict strings of detechum.verdict.Verdict.

export const VERDICTS = {
  "Likely human written": {
    key: "human",
    summary: "The score sits on the human side of the threshold, and the calibration texts of this length rule " +
      "out AI at the stated error rate.",
  },
  "Can't tell reliably": {
    key: "cant-tell",
    summary: "The evidence does not support a label either way, so Detechum gives none. This is a result, not an " +
      "error: declining to guess is how Detechum avoids false accusations.",
  },
  "Likely AI written or AI edited": {
    key: "ai",
    summary: "The score sits on the AI side, and human writers of this length rarely score this high. A person may " +
      "have written the text and an AI edited it. Look at the writing and talk with the writer before drawing " +
      "any conclusion.",
  },
  "No verdict (outside calibrated conditions)": {
    key: "none",
    summary: "The text is outside the conditions Detechum has measured error rates for, so no label is given. " +
      "This is a result, not an error.",
  },
};

export const FALLBACK_VERDICT = { key: "none", summary: "" };

export const FINDINGS_NOTE =
  "Invisible characters and lookalike letters can hide text from detectors. They also appear when text is " +
  "copied from some apps, websites or keyboards. Detechum removed them before scoring and reports them here as " +
  "a separate finding; they are not counted as evidence of AI writing.";

export const NOTHING_FOUND =
  "No invisible characters, lookalike letters or typographic spaces were found.";

export const SENTENCES_INTRO =
  "A separate measure from P(AI). Each sentence was removed in turn and the rest scored again; the effect is the " +
  "change in the raw score, not a probability.";

export const KIND_NAMES = { student_essay: "student essays" };
