"""The web interface's service layer. Needs no model weights and no web framework."""

import json
import tempfile
import unittest
from pathlib import Path

from detechum.cli import analyse, select_kind
from detechum.verdict import Verdict
from detechum_ui.demo import PRESETS, StandInScorer
from detechum_ui.service import NORMALIZER_WARNING, MAX_CHARS, Service, ServiceError, Settings, normalizer_warnings

ROOT = Path(__file__).resolve().parents[1]
CALIBRATION = ROOT / "results" / "eval_v5" / "calibration.json"
SCORER_NAME = json.loads(CALIBRATION.read_text())["scorer"]
ESSAY = " ".join(f"Sentence number {i} says something plain about the town library." for i in range(1, 24))  # 230 words


def service(demo=True, load=None, results=ROOT / "results"):
    settings = Settings(models=Path("unused"), calibration=CALIBRATION, kind="student_essay", results=results,
                        demo=demo)
    return Service(settings, load or (lambda: (StandInScorer(SCORER_NAME), None)))


class ScoreTest(unittest.TestCase):
    def test_result_is_the_output_of_analyse_unchanged(self):
        out = service().score(ESSAY, demo_score=PRESETS["high"])
        cal = select_kind(json.loads(CALIBRATION.read_text()), "student_essay")
        direct = analyse(ESSAY, StandInScorer(SCORER_NAME, PRESETS["high"]), cal)
        self.assertEqual(out["result"], direct)
        self.assertTrue(out["meta"]["demo"])
        self.assertEqual(out["meta"]["kind"], "student_essay")

    def test_demo_presets_reach_the_three_labels_with_the_default_calibration(self):
        svc = service()
        verdicts = {name: svc.score(ESSAY, demo_score=x)["result"]["verdict"] for name, x in PRESETS.items()}
        self.assertEqual(verdicts, {"low": Verdict.LIKELY_HUMAN.value, "middle": Verdict.CANT_TELL.value,
                                    "high": Verdict.LIKELY_AI.value})

    def test_short_text_gets_no_verdict(self):
        out = service().score("A few words only.", demo_score=PRESETS["high"])
        self.assertEqual(out["result"]["verdict"], Verdict.NO_VERDICT.value)

    def test_sentence_effects_come_from_removal(self):
        out = service().score(ESSAY, demo_score=PRESETS["middle"])
        strongest = out["result"]["sentences"]["strongest"]
        self.assertTrue(strongest)
        self.assertTrue(all(s["contribution"] >= 1.0 for s in strongest))
        off = service().score(ESSAY, explain=False)
        self.assertIsNone(off["result"]["sentences"])

    def test_hidden_characters_are_reported_as_findings(self):
        out = service().score(ESSAY.replace("plain", "pl\u0430in", 1).replace("town", "to\u200bwn", 1))
        self.assertTrue(out["result"]["evasion_suspected"])
        self.assertEqual(len(out["result"]["normalization"]), 2)

    def test_named_calibration_without_kind_uses_the_whole_file(self):
        out = service().score(ESSAY, calibration=str(CALIBRATION), kind=None)
        self.assertIsNone(out["result"]["calibration"]["kind"])
        self.assertIsNone(out["meta"]["kind"])

    def test_unknown_calibration_path_is_refused(self):
        with self.assertRaises(ServiceError) as ctx:
            service().score(ESSAY, calibration="/etc/passwd")
        self.assertEqual(ctx.exception.status, 400)

    def test_unknown_kind_is_refused(self):
        with self.assertRaises(ServiceError):
            service().score(ESSAY, calibration=str(CALIBRATION), kind="poem")

    def test_stand_in_score_is_refused_outside_demo_mode(self):
        with self.assertRaises(ServiceError):
            service(demo=False).score(ESSAY, demo_score=1.0)

    def test_empty_and_overlong_texts_are_refused(self):
        for text in ("", "  \n ", "a" * (MAX_CHARS + 1)):
            with self.assertRaises(ServiceError):
                service().score(text)

    def test_a_second_request_while_one_runs_is_refused(self):
        svc = service()
        svc._lock.acquire()
        try:
            with self.assertRaises(ServiceError) as ctx:
                svc.score(ESSAY)
            self.assertEqual(ctx.exception.status, 409)
        finally:
            svc._lock.release()

    def test_failed_model_check_is_reported_and_releases_the_lock(self):
        def fail():
            raise SystemExit("model file missing: model.safetensors")

        svc = service(demo=False, load=fail)
        with self.assertRaises(ServiceError) as ctx:
            svc.score(ESSAY)
        self.assertEqual(ctx.exception.status, 503)
        self.assertIn("model file missing", str(ctx.exception))
        self.assertEqual(svc.status()["scorer_state"], "failed")
        self.assertFalse(svc.status()["busy"])

    def test_any_load_error_is_reported_and_not_left_loading(self):
        def fail():
            raise RuntimeError("out of memory")

        svc = service(demo=False, load=fail)
        with self.assertRaises(ServiceError) as ctx:
            svc.score(ESSAY)
        self.assertEqual(ctx.exception.status, 503)
        self.assertEqual(svc.status()["scorer_state"], "failed")

    def test_model_is_loaded_once_on_the_first_analysis(self):
        calls = []

        def load():
            calls.append(1)
            return StandInScorer(SCORER_NAME), None

        svc = service(load=load)
        self.assertEqual(svc.status()["scorer_state"], "not loaded")
        svc.score(ESSAY)
        svc.score(ESSAY)
        self.assertEqual(len(calls), 1)


class CalibrationTest(unittest.TestCase):
    def test_default_file_comes_first_and_is_described(self):
        cals = service().calibrations()
        self.assertEqual(cals[0]["path"], str(CALIBRATION))
        self.assertEqual(cals[0]["kinds"], ["student_essay"])
        self.assertIn("student_essay", cals[0]["kind_descriptions"])

    def test_file_that_is_not_a_calibration_is_listed_with_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "x").mkdir()
            (Path(tmp) / "x" / "calibration.json").write_text('{"name": "x"}')
            (Path(tmp) / "y").mkdir()
            (Path(tmp) / "y" / "calibration.json").write_text('[1, 2]')
            (Path(tmp) / "z").mkdir()
            (Path(tmp) / "z" / "calibration.json").write_text('{"kinds": [1]}')
            cals = service(results=Path(tmp)).calibrations()
        self.assertEqual(len(cals), 4)
        self.assertTrue(all("error" in c for c in cals[1:]))


class NormalizerWarningTest(unittest.TestCase):
    RESULT = {"calibration": {"name": "c"}, "reasons": []}

    def test_warns_when_the_file_does_not_record_its_normalizer(self):
        self.assertEqual(normalizer_warnings({}, self.RESULT), [NORMALIZER_WARNING])

    def test_silent_when_the_file_records_it(self):
        self.assertEqual(normalizer_warnings({"normalizer": "c1"}, self.RESULT), [])

    def test_silent_once_analyse_gives_the_warning_itself(self):
        self.assertEqual(normalizer_warnings({}, {"calibration": {}, "reasons": [NORMALIZER_WARNING]}), [])

    def test_silent_without_a_calibration(self):
        self.assertEqual(normalizer_warnings({}, {"calibration": None, "reasons": []}), [])

    def test_result_carries_the_warning_only_for_a_file_without_a_normalizer(self):
        data = json.loads(CALIBRATION.read_text())
        with tempfile.TemporaryDirectory() as tmp:
            for name, extra in (("without", {}), ("with", {"normalizer": "c1"})):
                path = Path(tmp) / f"{name}.json"
                path.write_text(json.dumps({k: v for k, v in data.items() if k != "normalizer"} | extra))
                settings = Settings(models=Path("unused"), calibration=path, kind="student_essay",
                                    results=Path(tmp) / "none", demo=True)
                svc = Service(settings, lambda: (StandInScorer(SCORER_NAME), None))
                warnings = svc.score(ESSAY)["meta"]["warnings"]
                self.assertEqual(warnings, [NORMALIZER_WARNING] if name == "without" else [])


if __name__ == "__main__":
    unittest.main()
