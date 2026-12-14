"""Format 1.12.0 and the reason texts (specs/certify.md 3.8, section 17): T-CERT-295 to T-CERT-298.

No test opens a camera. T-CERT-298 runs the detection rows of the session on fake detection results.
"""

import importlib
import json
import subprocess
import sys
import tomllib
import unicodedata
from pathlib import Path
from types import SimpleNamespace

import pytest

from skellycam.tests.certify.report_rules import COMMON_CODES, NOTE_MARK, markdown_problems, reason_tables

CATALOG = importlib.import_module("skellycam.core.certify.catalog")
ROOT = Path(__file__).resolve().parents[3]
LIST = "Codes of skellycam"
RULE_18 = set(" .,:;_+=()'%/?·-")  # C 6 rule 18: the characters beside letters, marks and digits


def list_texts() -> dict[str, str]:
    _, header, rows = next(t for t in reason_tables() if t[0] == LIST)
    column = header.index("Text for the person")
    return {cells[0].strip("`"): cells[column] for cells in rows}


def text_problems(text: str) -> list[str]:
    """C 5.4: at most 200 characters, only the characters of rule 18, rules 17 and 20, no `://` and no `www.`."""
    out = [] if 1 <= len(text) <= 200 else [f"length {len(text)}"]
    out += [f"character {ch!r} (U+{ord(ch):04X})" for ch in text
            if unicodedata.category(ch)[0] not in "LMN" and ch not in RULE_18]
    out += markdown_problems(text)
    out += [token for token in ("://", "www.") if token in text.lower()]
    return out


def test_t_cert_295_each_text_obeys_c_5_4():
    """T-CERT-295, C 5.4, C 6 rules 17, 18 and 20: each text of the column `Text for the person` of "Codes of
    skellycam" that is not the mark has 1 to 200 characters, only letters, marks, digits, the space and the
    characters of rule 18; `markdown_problems` gives nothing; no `://` and no `www.`."""
    texts = {code: text for code, text in list_texts().items() if text != NOTE_MARK}
    assert texts
    bad = {code: found for code, text in texts.items() if (found := text_problems(text))}
    assert not bad, bad
    for text in ("x" * 201, "100 × 200", "see http://a", "go to WWW.x", "a <b>", "1.2.3.4"):  # the rule refuses each
        assert text_problems(text), text


def test_t_cert_296_each_reason_code_has_a_text_or_the_mark():
    """T-CERT-296, C 5.3, C 5.4: "Codes of skellycam" is the first table with `Code` and `Text for the person`;
    "Common codes" has no such column; each row has the cell count of its header; each code of `REASON_CODES` that
    is not a common code has a text or exactly the mark, also `camera-wedged` and `camera-not-restored`; no common
    code of C 5.3 has a row there (C 5.3 gives their texts); no class name of an exception has a row (format 1.13.0,
    ADR-9BCA: the common code `raised`); each
    notice code has a row in "Notice codes" whose last cell starts with `Camera <name>`."""
    tables = reason_tables()
    first = next(t for t in tables if {"Code", "Text for the person"} <= set(t[1]))
    assert first[0] == LIST
    assert "Text for the person" not in next(t for t in tables if t[0] == "Common codes")[1]
    for heading, header, rows in tables:
        assert all(len(cells) == len(header) for cells in rows), heading
    texts = list_texts()
    needed = [c for c in CATALOG.REASON_CODES if c not in COMMON_CODES]
    assert {"camera-wedged", "camera-not-restored"} <= set(needed)
    missing = [c for c in needed if not texts.get(c) or (texts[c].startswith("A note for the team")
                                                         and texts[c] != NOTE_MARK)]
    assert not missing, missing
    assert not [c for c in COMMON_CODES if c in texts]
    assert not [c for c in texts if c.startswith("<")]
    assert texts["camera-wedged"] == "stopped responding; unplug it and plug it in again"
    assert texts["camera-not-restored"] == "a setting was not put back after the check"
    _, header, rows = next(t for t in tables if t[0] == "Notice codes")
    notices = {cells[0].strip("`"): cells for cells in rows}
    for code in CATALOG.NOTICE_CODES:
        assert notices[code][-1].startswith("Camera <name>"), code


HOST_READ = r'''
import importlib.util, json, sys
from pathlib import Path
folder = Path(importlib.util.find_spec("skellycam").submodule_search_locations[0])
texts, column = {}, None
for line in (folder / "REASON_CODES.md").read_text(encoding="utf-8").splitlines():
    if not line.startswith("|"):
        if texts:
            break
        column = None
        continue
    cells = [cell.strip() for cell in line.strip()[1:-1].split("|")]
    if column is None:
        column = cells.index("Text for the person") if {"Code", "Text for the person"} <= set(cells) else -1
    elif column >= 0 and not set("".join(cells)) <= set("-:"):
        texts[cells[0].strip("`")] = cells[column]
print(json.dumps({"texts": texts, "imported": "skellycam" in sys.modules}))
'''


def test_t_cert_297_the_read_of_a_host_and_the_package_data():
    """T-CERT-297, 3.8 items 2 and 3: a fresh interpreter finds the package folder with `find_spec`, reads the first
    table with `Code` and `Text for the person`, and gets the cells of the file for each code that is not a common
    code; `skellycam` is not imported; `pyproject.toml` and `skellycam.spec` ship the file."""
    done = subprocess.run([sys.executable, "-c", HOST_READ], cwd=ROOT, capture_output=True, text=True, timeout=60,
                          encoding="utf-8")
    assert done.returncode == 0, done.stderr
    answer = json.loads(done.stdout)
    assert answer["imported"] is False
    assert answer["texts"] == list_texts()
    assert all(answer["texts"].get(c) for c in CATALOG.REASON_CODES if c not in COMMON_CODES)
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["package-data"]
    assert "REASON_CODES.md" in data["skellycam"]
    spec = (ROOT / "skellycam.spec").read_text(encoding="utf-8")
    assert any("datas" in line and "REASON_CODES.md" in line for line in spec.splitlines())


def native(fmt, width, height, num, den=1):
    return importlib.import_module("skellycam.core.camera.capture.modes").NativeMode(width, height, num, den, fmt)


MJPG = native("MJPG", 640, 480, 30)


@pytest.mark.parametrize("modes, expected", [
    ([native("YUY2", 1280, 720, 30), MJPG], True),
    ([native("NV12", 1280, 720, 30000, 1001), MJPG], True),
    ([native("YUY2", 1280, 720, 15), MJPG], False),
    ([native("MJPG", 1280, 720, 30)], False),
    ([native("RAW", 1280, 720, 30), MJPG], False),
    ([native("YUY2", 1920, 1080, 30)], False),
    (None, None)])
def test_t_cert_298_has_raw_720p30_on_the_detect_rows(modes, expected):
    """T-CERT-298, 3.8 item 4: `has_raw_720p30` on `<label>:detect` and `<label>:detect:mjpg-mode` from the YUY2 and
    NV12 modes of `capture_modes` at 1280x720 and the floor rate; `null` when the modes were not read; the result
    and the reason of `<label>:detect:mjpg-mode` are as before. The read uses the detection result only."""
    session = importlib.import_module("skellycam.core.certify.session")
    mode_list = importlib.import_module("skellycam.core.camera.capture.modes")
    device = SimpleNamespace(supported_modes=mode_list.supported_modes(modes or []),
                             capture_modes=mode_list.capture_modes(modes or []), modes_read=modes is not None)
    unit = session.Unit(label="cam.media-foundation.feed-0001.0", camera_id="c0", index=0, base=None, module="Cam",
                        device=device)
    rows, begins = [], []
    session.Session.detect_rows(SimpleNamespace(units=[unit], begin=begins.append, done=rows.append))
    assert begins == [unit.label + ":detect", unit.label + ":detect:mjpg-mode"] == [r["name"] for r in rows]
    detect, mjpg = rows
    assert detect["numbers"]["has_raw_720p30"] is expected and mjpg["numbers"]["has_raw_720p30"] is expected
    sizes = len(device.supported_modes)
    assert (mjpg["result"], mjpg["reason"]) == (("pass", None) if sizes else ("fail", "no-mjpg-mode"))
    assert mjpg["numbers"]["mjpg_sizes"] == detect["numbers"]["mjpg_sizes"] == sizes
