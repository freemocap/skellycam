"""The command `skellycam certify <level>` (specs/certify.md section 21, ADR-9H8G). It calls `certify_plan()` and
`certify()` of `skellycam` in its own process, prints the progress and writes the module report as JSON. It starts no
server, sends nothing on the network and adds no lock. `skellycam/__main__.py` imports it only for the argument
`certify`."""

import argparse
import contextlib
import json
import os
import signal
import sys
import threading
from pathlib import Path

import skellycam
from skellycam.system import default_paths

EXIT_OK, EXIT_FAILED, EXIT_USAGE, EXIT_NO_FILE, EXIT_NOT_ACCEPTED, EXIT_CTRL_C = 0, 1, 2, 3, 4, 130
CANCEL_LINE = "Cancel: the run stops and puts the cameras back. Wait."  # 21.5 item 2
CLEANING_UP_LINE = "Cleaning up: the run puts the cameras back."  # 21.2 item 4


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="skellycam certify", description="Run the certify checks of skellycam.")
    parser.add_argument("level", choices=("quick", "full"))
    parser.add_argument("--camera", action="append", dest="cameras", metavar="LABEL",
                        help="check only this camera label (more than once is allowed)")
    parser.add_argument("--opencv-checks", action="store_true", help="add the OpenCV block of full")
    parser.add_argument("--output-folder", metavar="FOLDER", help="the folder of the report file")
    parser.add_argument("--plan", action="store_true", help="write the plan and stop; no camera is opened")
    return parser


def _minutes(seconds: float | int) -> str:
    minutes, rest = divmod(round(seconds), 60)
    return f"{minutes} min {rest:02d} s"


def _print_plan(plan: dict) -> None:
    print(f"Certify {plan['kind']}: about {_minutes(plan['seconds_estimate'])}, {plan['total']} checks")
    for camera in plan["details"]["cameras"]:
        print(f"  camera {camera['label']}: {camera['name']}, checked: {camera['checked']}, "
              f"evidence: {camera['evidence']}")
    for key in ("risks", "downloads", "system_changes"):
        for sentence in plan.get(key) or []:
            print(f"{key.replace('_', ' ').capitalize()}: {sentence}")


class _Progress:
    """21.2 item 4: one line when a step starts, one line when a check gets its result."""

    def __init__(self) -> None:
        self.printed: set[str] = set()
        self.cleaning = False

    def __call__(self, message: dict) -> None:
        for check in message["checks"]:
            if check["result"] is not None and check["name"] not in self.printed:
                self.printed.add(check["name"])
                reason = f" ({check['reason']})" if check.get("reason") is not None else ""
                print(f"[{message['done']}/{message['total']}] {check['name']}: {check['result']}{reason}")
        if message["step"] is not None:
            print(f"... {message['step']['name']}")
        if message["state"] == "cleaning-up" and not self.cleaning:
            self.cleaning = True
            print(CLEANING_UP_LINE)


def _print_report(report: dict) -> None:
    for item in report.get("summary", []):
        reason = f" ({item['reason']})" if item.get("reason") is not None else ""
        print(f"{item['name']}: {item['result']}{reason}")
    reasons = report["evidence"]["reasons"]
    print("valid as evidence" if report["evidence"]["valid"] else f"not valid as evidence: {', '.join(reasons)}")
    print(f"Failed checks: {sum(row['result'] == 'fail' for row in report['checks'] + report['cleanup'])}")
    for notice in report.get("notices", []):
        print(f"Notice: {notice['code']} ({(notice.get('values') or {}).get('camera')})")


def _write_report(report: dict, folder: Path) -> Path:
    """21.3: never replaces a file; `-1`, `-2`, ... before `.json` when the name exists. The file appears whole:
    the name is reserved with `x`, the text goes to a temporary name, and `os.replace` puts it on the reserved name."""
    stamp = report["created_utc"].replace("-", "").replace(":", "")
    folder.mkdir(parents=True, exist_ok=True)
    text = json.dumps(report, indent=1, ensure_ascii=False) + "\n"
    for number in range(10_000):
        path = folder / f"certify-report-{stamp}{f'-{number}' if number else ''}.json"
        try:
            open(path, "x").close()
        except FileExistsError:
            continue
        temporary = path.with_name(path.name + ".tmp")
        try:
            with open(temporary, "w", encoding="utf-8", newline="\n") as file:
                file.write(text)
            os.replace(temporary, path)
        except BaseException:
            for leftover in (temporary, path):
                with contextlib.suppress(OSError):
                    leftover.unlink()
            raise
        return path
    raise FileExistsError(f"no free name for the report file in {folder}")


@contextlib.contextmanager
def _cancel_on_ctrl_c(cancel: threading.Event):
    """21.5 items 1 and 3: the handler sets the event. No forced exit. The old handlers come back after the run."""
    def handler(signum, frame) -> None:
        first = not cancel.is_set()
        cancel.set()  # first: a broken output must never stop the cancel or raise into the put-back step
        if first:
            with contextlib.suppress(Exception):
                print(CANCEL_LINE, flush=True)

    signals = [s for s in (signal.SIGINT, getattr(signal, "SIGBREAK", None)) if s is not None]
    old = {s: signal.signal(s, handler) for s in signals}
    try:
        yield
    finally:
        for s, previous in old.items():
            signal.signal(s, previous)


def _run(args: argparse.Namespace) -> int:
    options = dict(cameras=args.cameras, opencv_checks=args.opencv_checks)
    try:
        plan = skellycam.certify_plan(args.level, **options)
    except KeyboardInterrupt:
        return EXIT_CTRL_C
    except Exception as error:
        print(f"certify plan failed: {type(error).__name__}: {error}", file=sys.stderr)
        return EXIT_NO_FILE
    labels = [camera["label"] for camera in plan["details"]["cameras"]]
    unknown = [label for label in args.cameras or [] if label not in labels]
    if unknown:
        print(f"Unknown camera label {', '.join(unknown)}. The labels of the plan: {', '.join(labels)}",
              file=sys.stderr)
        return EXIT_USAGE
    _print_plan(plan)
    if args.plan:
        return EXIT_OK
    if plan["total"] == 0:
        print(f"Nothing to check at level {args.level}.")
        return EXIT_OK
    if args.level == "full":
        try:
            print("Start the full run? Type yes to start: ", end="", file=sys.stderr, flush=True)  # not in a log file
            answer = input()
        except (EOFError, OSError, RuntimeError):  # RuntimeError: `sys.stdin` is None
            return EXIT_NOT_ACCEPTED
        except KeyboardInterrupt:
            return EXIT_CTRL_C
        if answer.strip() != "yes":
            return EXIT_NOT_ACCEPTED
    cancel = threading.Event()
    try:
        with _cancel_on_ctrl_c(cancel):
            report = skellycam.certify(args.level, _Progress(), cancel, recording_folder=default_paths.
                                       get_default_skellycam_recordings_path(), **options)
    except Exception as error:
        print(f"certify failed: {type(error).__name__}: {error}", file=sys.stderr)
        return EXIT_NO_FILE
    folder = Path(args.output_folder or Path(default_paths.get_default_skellycam_base_folder_path()) / "certify_reports")
    try:
        path = _write_report(report, folder)
    except Exception as error:
        with contextlib.suppress(Exception):
            print(f"The report file failed: {type(error).__name__}: {error}", file=sys.stderr)
            print(json.dumps(report, indent=1, ensure_ascii=False))
        return EXIT_NO_FILE
    with contextlib.suppress(Exception):  # a closed output (`| head`) must not change the code or lose the file
        _print_report(report)
        print(f"Report file: {path}")
    if cancel.is_set():
        return EXIT_CTRL_C
    failed = any(row["result"] == "fail" for row in report["checks"] + report["cleanup"])
    return EXIT_FAILED if failed or "cameras-busy" in report["evidence"]["reasons"] else EXIT_OK


def main(argv: list[str]) -> int:
    """The exit code of `skellycam certify <argv>` (21.4)."""
    try:
        args = _parser().parse_args(argv)
    except SystemExit as exit_:  # argparse: 2 for a usage error, 0 for --help
        return exit_.code if isinstance(exit_.code, int) else EXIT_USAGE
    return _run(args)
