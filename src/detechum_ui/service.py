"""The part of the web interface that does not depend on a web framework.

It loads calibration files, runs `detechum.cli.analyse` one text at a time and returns its result
unchanged, with a small `meta` block beside it. Tests drive it with a stand in scorer, so they need no
model weights and no web framework.
"""

import json
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from detechum.calibration import INTERVAL_LEVEL
from detechum.cli import AI_EDITED_NOTE, CAVEAT, SENTENCE_CAVEAT, analyse, select_kind
from detechum.verdict import MIN_WORDS_FOR_VERDICT, Verdict

# A pasted text longer than this is refused before it reaches the scorer. GPTTrace reads only the
# first 512 tokens, and sentence analysis stops after 60 sentences, so nothing useful is lost.
MAX_CHARS = 200_000

# Stopgap, to be removed once this branch has the normalizer check of detechum.cli.analyse. The
# wording is the tool's own, from that change, so the warning reads the same in both places.
NORMALIZER_WARNING = ("This calibration file does not record the text normalizer its scores were taken with, so "
                      "they may predate the current one. P(AI), its interval and the counts of calibration texts "
                      "below may then not match this score.")


class ServiceError(Exception):
    """A request the service cannot carry out. `status` is the HTTP status the API answers with."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.status = status


@dataclass(frozen=True)
class Settings:
    models: Path              # folder with the pinned model files
    calibration: Path         # calibration file used when a request names none
    kind: str | None          # kind of text used when a request names none, such as student_essay
    results: Path             # folder searched for */calibration.json
    device: str | None = None
    demo: bool = False        # stand in scores, never a real result


def read_calibration(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise ServiceError(f"calibration file not found: {path}", 404)
    except (OSError, ValueError) as exc:
        raise ServiceError(f"calibration file {path} could not be read: {exc}")
    if not isinstance(data, dict) or not isinstance(data.get("kinds") or {}, dict):
        raise ServiceError(f"{path} is not a calibration file")
    missing = {"name", "scorer", "tau", "description", "calibrator"} - set(data)
    if missing:
        raise ServiceError(f"{path} is not a calibration file; it lacks {', '.join(sorted(missing))}")
    return data


def describe_calibration(path: Path, data: dict) -> dict:
    return {"path": str(path), "name": data["name"], "description": data["description"], "scorer": data["scorer"],
            "kinds": sorted(data.get("kinds") or {}),
            "kind_descriptions": {k: v.get("description", "") if isinstance(v, dict) else ""
                                  for k, v in (data.get("kinds") or {}).items()},
            "records_normalizer": "normalizer" in data,
            "normalizer": data.get("normalizer")}


def normalizer_warnings(calibration_file: dict, result: dict) -> list[str]:
    """The warning for a calibration file that does not record its normalizer, if `analyse` did not give it."""
    if result.get("calibration") is None or "normalizer" in calibration_file:
        return []
    if any(NORMALIZER_WARNING in reason for reason in result["reasons"]):
        return []
    return [NORMALIZER_WARNING]


def _demo_presets() -> dict:
    from detechum_ui.demo import PRESETS
    return PRESETS


class Service:
    """Runs one analysis at a time. A request made while another runs is refused, not queued."""

    def __init__(self, settings: Settings, load_scorer: Callable[[], tuple[object, dict | None]]):
        self.settings = settings
        self._load_scorer = load_scorer
        self._lock = threading.Lock()
        self._scorer, self._model, self._state = None, None, "not loaded"

    def calibration_paths(self) -> list[Path]:
        found = sorted(self.settings.results.glob("*/calibration.json"))
        default = self.settings.calibration
        return [default] + [p for p in found if p.resolve() != default.resolve()]

    def calibrations(self) -> list[dict]:
        out = []
        for path in self.calibration_paths():
            try:
                out.append(describe_calibration(path, read_calibration(path)))
            except ServiceError as exc:
                out.append({"path": str(path), "error": str(exc)})
        return out

    def _allowed(self, requested: str | None) -> Path:
        """Only the default file and the files found under `results` may be named by a request."""
        if requested is None:
            return self.settings.calibration
        for path in self.calibration_paths():
            if str(path) == requested:
                return path
        raise ServiceError(f"unknown calibration file: {requested}. Choose one listed by /api/calibrations.")

    def status(self) -> dict:
        s = self.settings
        return {
            "demo": s.demo, "models": str(s.models), "device": s.device, "scorer_state": self._state,
            "busy": self._lock.locked(), "model": self._model,
            "default_calibration": str(s.calibration), "default_kind": s.kind,
            "max_chars": MAX_CHARS, "min_words_for_verdict": MIN_WORDS_FOR_VERDICT,
            "interval_level": INTERVAL_LEVEL, "verdicts": [v.value for v in Verdict],
            "copy": {"caveat": CAVEAT, "sentence_caveat": SENTENCE_CAVEAT, "ai_edited_note": AI_EDITED_NOTE},
            "demo_presets": _demo_presets() if s.demo else None,
        }

    def _scorer_ready(self):
        if self._scorer is None:
            self._state = "loading"
            try:
                self._scorer, self._model = self._load_scorer()
            except SystemExit as exc:  # detechum.cli reports a failed model check this way
                self._state = "failed"
                raise ServiceError(str(exc.code), 503)
            except Exception as exc:  # for example out of memory while loading the weights
                self._state = "failed"
                raise ServiceError(f"the model could not be loaded: {exc}", 503)
            self._state = "loaded"
        return self._scorer

    def score(self, text: str, calibration: str | None = None, kind: str | None = None, explain: bool = True,
              demo_score: float | None = None) -> dict:
        """Return {"result": the output of analyse, "meta": what the interface adds}.

        Without `calibration`, the calibration file and kind of the settings apply. With it, `kind`
        applies as given, and None compares the text with the whole file. `demo_score` sets the stand
        in score and is refused outside demo mode.
        """
        if not isinstance(text, str) or not text.strip():
            raise ServiceError("the text is empty")
        if len(text) > MAX_CHARS:
            raise ServiceError(f"the text has {len(text):,} characters; the limit is {MAX_CHARS:,}")
        if demo_score is not None and not self.settings.demo:
            raise ServiceError("a stand in score can only be set in demo mode")
        path = self._allowed(calibration)
        calibration_file = read_calibration(path)
        if calibration is None:
            kind = self.settings.kind
        try:
            selected = select_kind(calibration_file, kind)
        except ValueError as exc:
            raise ServiceError(str(exc))

        if not self._lock.acquire(blocking=False):
            raise ServiceError("another text is being analysed; try again when it finishes", 409)
        try:
            started = time.monotonic()
            scorer = self._scorer_ready()
            if demo_score is not None:
                scorer.base = demo_score
            try:
                result = analyse(text, scorer, selected, explain=explain, model=self._model)
            except ValueError as exc:
                raise ServiceError(str(exc))
            elapsed = time.monotonic() - started
        finally:
            self._lock.release()
        return {"result": result,
                "meta": {"calibration_path": str(path), "kind": kind, "explain": explain, "demo": self.settings.demo,
                         "elapsed_seconds": round(elapsed, 2), "warnings": normalizer_warnings(calibration_file, result)}}
