"""The evidence of ADR-G7A8: a pytest plugin that dumps each `run.run` call of the certify tests.

Run from the repository root, with this folder on PYTHONPATH for the test process only:
  REPORT_DUMP_DIR=<out> uv run pytest -p certify_split_report_dump -p no:cacheprovider skellycam/tests/certify ...
For each call:
the report (as `command._write_report` writes it), the progress messages (only when the test gave a progress callable,
so the run is not changed), the exception class, and `wedged_out` after the call. Written in a `finally`.
"""
import importlib
import json
import os
import re
from pathlib import Path

import pytest

OUT = Path(os.environ.get("REPORT_DUMP_DIR", "report_dump"))


def _plain(value):
    return json.loads(json.dumps(value, default=repr, ensure_ascii=False))


@pytest.fixture(autouse=True)
def _dump_reports(request, monkeypatch):
    run = importlib.import_module("skellycam.core.certify.run")
    real = run.run
    name = re.sub(r"[^A-Za-z0-9_.-]+", "_", request.node.nodeid)[-180:]
    count = [0]

    def wrapper(level, progress=None, cancel=None, **options):
        count[0] += 1
        entry = dict(level=level, options=sorted(options), messages=[], error=None, report=None, wedged_out=None)
        spy = None
        if progress is not None:
            def spy(message):
                entry["messages"].append(_plain(message))
                return progress(message)
        try:
            report = real(level, spy, cancel, **options)
            entry["report"] = json.dumps(report, indent=1, ensure_ascii=False, default=repr)
            return report
        except BaseException as error:
            entry["error"] = type(error).__name__
            raise
        finally:
            wedged = options.get("wedged_out")
            entry["wedged_out"] = sorted(map(str, wedged)) if wedged is not None else None
            OUT.mkdir(parents=True, exist_ok=True)
            (OUT / f"{name}__{count[0]}.json").write_text(json.dumps(entry, indent=1, ensure_ascii=False),
                                                          encoding="utf-8")

    monkeypatch.setattr(run, "run", wrapper)
    yield
