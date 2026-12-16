"""T-CERT-262 (specs/certify.md 3.1, 3.7; report-format.md 5.7 of skellycertify): the list of check names
`specs/certify-checks.yaml` against the names that the certify code can write. No camera, no git.

The two tests of 5.7: each name that a run writes matches an entry of the list, and each entry is known to the code
or marked not built. Each entry also gives the level of the code.
"""

import re
from pathlib import Path

import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.test_certify import CATALOG, IDENTITY, good, product, run_with

REPO = Path(__file__).resolve().parents[3]
LIST = REPO / "specs" / "certify-checks.yaml"
LEVELS = ("quick", "full")
BACKENDS = ("media-foundation", "v4l2", "avfoundation")
KEYS = {"name", "level", "built", "device_classes", "failure_facts"}
DEVICE_CLASSES = {"usb-camera-v4l2", "usb-camera-avfoundation"}  # 3.1
PLACEHOLDER = re.compile(r"<[a-z]+>")
ANY = "[A-Za-z0-9_.:@-]+"  # C 5.7: a placeholder matches one or more characters of a check name
MODEL = r"cam\.[a-z0-9-]+\.(?:[0-9a-f]{4}-[0-9a-f]{4}|nousb-nousb)"
MODE = r"[0-9]+x[0-9]+@[0-9.]+"
# Tighter forms of the placeholders of 3.1, so that `<label>:rate` does not also match `group:take:rate`
FORMS = {"<label>": MODEL + r"\.[0-9]+", "<model>": MODEL, "<base>": MODE, "<mode>": MODE, "<largest>": MODE,
         "<w>": "[0-9]+", "<h>": "[0-9]+", "<format>": "[A-Z0-9]+"}


def scalar(text):
    text = text.strip()
    if text in ("true", "false"):
        return text == "true"
    if text.startswith("[") and text.endswith("]"):
        return [item.strip() for item in text[1:-1].split(",") if item.strip()]
    return text[1:-1] if text[:1] in "\"'" and text[-1:] == text[:1] else text


def read_list(text):
    """The entries of the fixed form of 3.1: `checks:`, then `  - key: value` and `    key: value` lines. Each other
    line that is not a comment or empty fails the test."""
    lines = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    assert lines[0] == "checks:", lines[0]
    entries = []
    for line in lines[1:]:
        item, key = re.fullmatch(r"  - (\w+): (.+)", line), re.fullmatch(r"    (\w+): (.+)", line)
        assert item or (key and entries), f"a line of another form: {line!r}"
        if item:
            entries.append({})
        name, value = (item or key).groups()
        assert name not in entries[-1], line
        entries[-1][name] = scalar(value)
    return entries


ENTRIES = read_list(LIST.read_text(encoding="utf-8"))


def pattern(name):
    return re.compile("".join(FORMS.get(part, ANY) if PLACEHOLDER.fullmatch(part) else re.escape(part)
                              for part in re.split(r"(<[a-z]+>)", name)))


PATTERNS = [(entry, pattern(entry["name"])) for entry in ENTRIES]


def matching(name, built):
    return [entry for entry, regex in PATTERNS if entry["built"] is built and regex.fullmatch(name)]


def code_names():
    """{level: (names that the code writes as rows, names of `not_built`)} over the three backends, with a camera
    with a mode of `<base>`, a camera with no `<base>`, and a rate camera and a phone of the OpenCV block (10.8)."""
    catalog, identity = product(CATALOG), product(IDENTITY)
    out = {level: (set(), set()) for level in LEVELS}
    for backend in BACKENDS:
        first, second = identity.label(backend, 0x046D, 0x085C, 0), identity.label(backend, None, None, 0)
        units = [(first, (1280, 720, 30.0), "Logitech C922"), (second, None, "Camera (no USB id)")]
        for level in LEVELS:
            rows, not_built = out[level]
            rows.update(name for name, _ in catalog.planned_checks(level, units, backend))
            rows.update({"session:exit", "delete-work-folder", "write-record", f"release:{first}",
                         f"{first}:not-reached"})
            if level == "full":  # the block of 10.8 runs only in full (2.4)
                rows.add(catalog.OPENCV_DETECT)
                rows.update(catalog.opencv_names(identity.label("opencv", 0x046D, 0x085C, 0), "rate"))
                rows.update(catalog.opencv_names(identity.label("opencv", 0x05AC, 0x1234, 0), "phone"))
            listed = catalog.not_built(level, units, backend)
            not_built.update(listed["run"])
            not_built.update(f"{first}:{c}".replace(":base", ":" + catalog.mode_name(1280, 720, 30.0))
                             for c in listed["camera"])
    return out


CODE = code_names()


def test_t_cert_262_the_form_of_the_list():
    """T-CERT-262, 3.1, C 5.7: the keys, the levels, a unique name with a fixed part, and the device classes."""
    names = [entry["name"] for entry in ENTRIES]
    assert len(names) == len(set(names)), [n for n in names if names.count(n) > 1]
    for entry in ENTRIES:
        assert {"name", "level", "built"} <= set(entry) <= KEYS, entry
        assert not PLACEHOLDER.fullmatch(entry["name"]) and PLACEHOLDER.sub("", entry["name"]), entry
        assert product(CATALOG).NAME.match(PLACEHOLDER.sub("x", entry["name"])), entry
        assert entry["level"] and set(entry["level"]) <= set(LEVELS), entry
        assert isinstance(entry["built"], bool), entry
        assert set(entry.get("device_classes", [])) <= DEVICE_CLASSES, entry
        assert not (entry["built"] and "device_classes" in entry), entry


@pytest.mark.parametrize("level", LEVELS)
def test_t_cert_262_each_written_name_matches_a_built_entry_of_its_level(level):
    """T-CERT-262, C 5.7 first test: each name that the code writes as a row matches an entry with `built: true`
    whose `level` holds the level of the run."""
    rows, _ = CODE[level]
    missing = sorted(name for name in rows if not [e for e in matching(name, True) if level in e["level"]])
    assert not missing, missing


@pytest.mark.parametrize("level", LEVELS)
def test_t_cert_262_each_not_built_name_matches_an_entry_that_is_not_built(level):
    """T-CERT-262: each name of `details.not_built` matches an entry with `built: false` whose `level` holds the
    level."""
    _, not_built = CODE[level]
    missing = sorted(name for name in not_built if not [e for e in matching(name, False) if level in e["level"]])
    assert not missing, missing


def test_t_cert_262_each_entry_is_known_to_the_code_at_its_levels():
    """T-CERT-262, C 5.7 second test: an entry with `built: true` matches a written name at each level of its `level`
    and at no other level. An entry with `built: false` that matches a name of `not_built` matches one at each of its
    levels and at no other level."""
    wrong = []
    for entry, regex in PATTERNS:
        index = 0 if entry["built"] else 1
        levels = {level for level in LEVELS if any(regex.fullmatch(n) for n in CODE[level][index])}
        if (entry["built"] or levels) and levels != set(entry["level"]):
            wrong.append((entry["name"], sorted(levels), entry["level"]))
    assert not wrong, wrong


@pytest.mark.parametrize("level", LEVELS)
def test_t_cert_262_each_name_that_a_fake_run_writes_matches_a_built_entry(monkeypatch, tmp_path, level):
    """T-CERT-262, C 5.7 first test, on the rows that a run really writes: a run of two good fakes on the backend of
    this system; each name of `checks` and `cleanup` matches an entry with `built: true` of the level."""
    with capture_app(monkeypatch, [good(), good()]) as app:
        report = run_with(app, tmp_path, level=level)
    names = [row["name"] for row in report["checks"] + report.get("cleanup", [])]
    missing = sorted(name for name in names if not [e for e in matching(name, True) if level in e["level"]])
    assert names and not missing, missing


def test_failure_facts_of_each_entry_are_facts_of_the_word_list():
    """C 5.7, format 1.13.0 [new checks Q7]: `failure_facts` is only on a built entry, and each name is a fact that
    the package can write (`facts.FACT_TYPES`, the names of failure-facts.toml of skellyspecs)."""
    known = set(product("skellycam.core.certify.facts").FACT_TYPES)
    for entry in ENTRIES:
        facts = entry.get("failure_facts")
        if facts is None:
            continue
        assert entry["built"] and isinstance(facts, list) and facts, entry
        assert set(facts) <= known and len(facts) == len(set(facts)), entry


@pytest.mark.parametrize("level", LEVELS)
def test_each_fact_that_a_fake_run_writes_is_in_the_list_of_its_check(monkeypatch, tmp_path, level):
    """C 5.7 [new checks Q7]: a run with a slow camera on a known USB controller writes `fail` rows with facts; each
    fact key of a row is in `failure_facts` of the entry of its check."""
    usb = product("skellycam.core.device_detection.usb_connection")
    monkeypatch.setattr(usb, "usb_place", lambda path: usb.UsbPlace(controller="8086:a36d", hub_depth=1))
    with capture_app(monkeypatch, [good(rate=25.0), good()]) as app:
        report = run_with(app, tmp_path, level=level)
    rows = [row for row in report["checks"] + report.get("cleanup", []) if "facts" in row]
    assert rows, "the slow camera writes a fail row with facts"
    wrong = []
    for row in rows:
        entries = [e for e in matching(row["name"], True) if level in e["level"]]
        allowed = set().union(*(e.get("failure_facts", []) for e in entries))
        if not set(row["facts"]) <= allowed:
            wrong.append((row["name"], sorted(set(row["facts"]) - allowed)))
    assert not wrong, wrong
