"""`detechum-ui`: start the local web interface on 127.0.0.1.

The server binds to the loopback address only, and offers no option to change that, so the text a
person pastes never reaches the network. The model is loaded on the first analysis, not at start.
"""

import argparse
import sys
import webbrowser
from pathlib import Path

DEFAULT_CALIBRATION = Path("results/eval_v5/calibration.json")
DEFAULT_KIND = "student_essay"
HOST = "127.0.0.1"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="detechum-ui", description="Local web interface for Detechum.")
    parser.add_argument("--models", type=Path, default=Path("data/external/models"),
                        help="folder that holds the model files (default data/external/models)")
    parser.add_argument("--calibration", type=Path,
                        help=f"calibration file used by default (default {DEFAULT_CALIBRATION}, kind {DEFAULT_KIND})")
    parser.add_argument("--kind", help="kind of text used by default with --calibration, such as student_essay")
    parser.add_argument("--results", type=Path, default=Path("results"),
                        help="folder searched for */calibration.json (default results)")
    parser.add_argument("--device", help="torch device; chosen automatically when omitted")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--demo", action="store_true",
                        help="use stand in scores instead of the model; every result is marked as a demo")
    parser.add_argument("--open", action="store_true", help="open the interface in the default browser")
    args = parser.parse_args(argv)

    try:
        import uvicorn
        from detechum_ui.app import create_app
    except ImportError as exc:
        raise SystemExit(f"the web interface needs its extra: pip install -e '.[ui]' ({exc})")
    from detechum_ui.service import Service, ServiceError, Settings, read_calibration

    calibration, kind = (args.calibration, args.kind) if args.calibration else (DEFAULT_CALIBRATION,
                                                                                args.kind or DEFAULT_KIND)
    try:
        scorer_name = read_calibration(calibration)["scorer"]
    except ServiceError as exc:
        raise SystemExit(f"{exc}\nRun detechum-ui from the repository folder, or pass --calibration.")
    settings = Settings(models=args.models, calibration=calibration, kind=kind, results=args.results,
                        device=args.device, demo=args.demo)

    if args.demo:
        from detechum_ui.demo import StandInScorer

        def load_scorer():
            return StandInScorer(scorer_name), None
    else:
        def load_scorer():
            from detechum.cli import _load_scorer  # verifies every model file before loading anything
            return _load_scorer(args.models, args.device)

    url = f"http://{HOST}:{args.port}/"
    print(f"Detechum interface at {url} (this computer only)" + (" in demo mode" if args.demo else ""))
    if args.open:
        webbrowser.open(url)
    uvicorn.run(create_app(Service(settings, load_scorer), args.port), host=HOST, port=args.port,
                log_level="warning")
    return 0


if __name__ == "__main__":
    sys.exit(main())
