"""The certify report file of `skellycam/certify_app/report_file.py` against the contract of skellycertify (report
format 1.13.0-alpha.3, section 4).

The app is the fake second app "CamApp" (`camapp_values.py`), with the own texts of `OWN_TEXTS`. The sample files are
in `certify_app_report_file_samples.py`. `build_report_file` makes the two valid files of the relay again byte for
byte, but for the schema id of the file, the layout of the data block and the part 8 table (`_as_built_now`). When the
skellycertify checkout and node are present beside this repository, the validator of the relay
(`relay/src/report.js`, `relay/src/privacy.js`) checks the built file.
The tests come from FreeMoCap `freemocap/tests/test_certify_report_file.py` at `0766df7b`.
"""

import copy
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from skellycam.certify_app import report_file
from skellycam.certify_app.app import current
from skellycam.certify_app.report_file import ReportFileError, build_report_file, clean_note, privacy_rule, scrub_note
from skellycam.tests.certify.certify_app_report_file_samples import SAMPLES

RELAY_SRC = Path(__file__).resolve().parents[4] / "skellycertify" / "relay" / "src"
# The cases of the `cleanNote` test of the UI (FreeMoCap `freemocap-ui/src/services/server/clean-note-cases.json`).
CLEAN_NOTE_CASES = json.loads(r"""
[
  ["Line one.\nLine two: 5 min, 30% (ok) - fine? yes/no; a_b + c = d · it's", "Line one.\nLine two: 5 min, 30% (ok) - fine? yes/no; a_b + c = d · it's"],
  ["great!", "great "],
  ["say \"hi\" & `code` *", "say  hi     code   "],
  ["a\tb\r\nc\u0000d\u202ee\u00a0f", "a b \nc d e f"],
  ["ok \ud83d\ude00", "ok  "],
  ["it\u2019s \u2014 fine", "it s   fine"],
  ["<b>@me #1 [x](y)", " b  me  1  x (y)"],
  ["see https://example.com", "see httpsexample.com"],
  ["www.example.com and WwW.Example", "example.com and Example"],
  ["ww://w.", ""],
  [":/:///", ""],
  ["wwwww.w.", ""],
  ["h:t/t/p://x", "h:t/t/px"],
  ["\u65e5\u672c\u8a9e \u00dcn\u00efc\u00f6d\u00e9 e\u0301 \u0928\u092e\u0938\u094d\u0924\u0947 \u00b2\u00bd", "\u65e5\u672c\u8a9e \u00dcn\u00efc\u00f6d\u00e9 e\u0301 \u0928\u092e\u0938\u094d\u0924\u0947 \u00b2\u00bd"],
  ["my address is 203.0.113.9.", "my address is 203 0 113 9."],
  ["1.2.3.4.5.6.7", "1 2 3 4 5 6 7"],
  ["version 1.2.3, 256.1.1.1, x1.2.3.4", "version 1.2.3, 256.1.1.1, x1.2.3.4"]
]
""")
# The own texts of the app that the tests use: a code of the app, `reason-lost` and the text of an exception class name.
OWN_TEXTS = {"session-failed": "The test session stopped with an error.",
             "reason-lost": "The app stopped before the run ended, so the reason is not known."}
EXCEPTION_TEXT = "The check stopped with an error."


@pytest.fixture(autouse=True)
def _camapp_and_no_sibling_texts(camapp, monkeypatch):
    """CamApp with `OWN_TEXTS`. Part 8 reads the texts of the other packages from their installed lists; these tests
    fix them as none, so a package that adds texts does not change the expected tables. The texts of the app stay."""
    camapp.replace(own_reason_texts=OWN_TEXTS, exception_text=EXCEPTION_TEXT)
    real = report_file.package_texts.__wrapped__
    monkeypatch.setattr(report_file, "package_texts", lambda name: real(name) if name == current().name else {})


def _sample(name: str) -> tuple[str, dict]:
    text = SAMPLES[name]
    return text, json.loads(text.split("```json\n")[1].rsplit("```", 1)[0])


def _relay_verdict(body: bytes) -> dict:
    """The relay's parse and privacy verdict on `body`, from its own JavaScript."""
    script = (f"import {{parseReport}} from '{(RELAY_SRC / 'report.js').as_uri()}';"
              f"import {{privacyRule}} from '{(RELAY_SRC / 'privacy.js').as_uri()}';"
              "let t='';process.stdin.setEncoding('utf8');process.stdin.on('data',c=>t+=c);process.stdin.on('end',()=>{"
              "try{const r=parseReport(t);console.log(JSON.stringify({rule:privacyRule(r.markdown,r.data)}));}"
              "catch(e){console.log(JSON.stringify({refused:e.code,detail:e.detail}));}});")
    result = subprocess.run(["node", "--input-type=module", "-e", script], input=body, capture_output=True, timeout=60,
                            check=True)
    return json.loads(result.stdout)


HOST = {"os": {"name": "Windows", "label": "Windows 11 Home 26H2"}, "cpu": {"name": "Intel(R) Core(TM) i7-14700K"},
        "memory_bytes": 68388003840,
        "gpus": [{"vendor": "nvidia", "name": "NVIDIA GeForce RTX 3070", "id": "10de:2484", "vram_bytes": 8589934592},
                 {"vendor": "intel", "name": "Intel(R) UHD Graphics 770", "id": "8086:a780", "vram_bytes": 134217728}]}
SUMMARY = [{"group": "ep", "name": "TensorRT RTX", "device": "10de:2484", "result": "pass"},
           {"group": "gpu-jpeg", "name": "TensorRT RTX", "device": "10de:2484", "result": "pass"},
           {"group": "ep", "name": "CUDA", "device": "10de:2484", "result": "pass"},
           {"group": "gpu-jpeg", "name": "CUDA", "device": "10de:2484", "result": "fail"},
           {"group": "ep", "name": "DirectML", "device": "10de:2484", "result": "pass"},
           {"group": "ep", "name": "DirectML", "device": "8086:a780", "result": "pass"},
           {"group": "ep", "name": "CPU", "device": None, "result": "record-only"}]
TABLE = """| GPU | Module | Result |
|---|---|---|
| NVIDIA RTX 3070 8 GB | TensorRT RTX | pass |
| NVIDIA RTX 3070 8 GB | TensorRT RTX GPU decode | pass |
| NVIDIA RTX 3070 8 GB | CUDA | pass |
| NVIDIA RTX 3070 8 GB | CUDA GPU decode | fail |
| NVIDIA RTX 3070 8 GB | DirectML | pass |
| Intel UHD 770 | DirectML | pass |
| - | CPU | record |
"""
SYSTEM = "- OS: Windows 11 26H2\n- CPU: Intel Core i7-14700K\n- RAM: 64 GB\n"


def _module(name="skellytracker", created="2026-11-20T00:25:51Z", checks=(), summary=SUMMARY, host=HOST, valid=True):
    module = {"schema": "skellycertify.report/1.4.0", "package": {"name": name, "version": "2.0.0"}, "kind": "full",
              "created_utc": created, "host": host, "checks": list(checks),
              "evidence": {"valid": valid, "reasons": [] if valid else ["modified-tree"]}}
    return module if summary is None else {**module, "summary": summary}


def _as_built_now(sample: str) -> str:
    """A 1.4.0 sample as the writer builds it now: the file's own schema id is 1.13.0-alpha.3, each module keeps its own, the
    benchmark table has the header of 1.10.0, each item of the `checks` list of a module is on one line of the
    data block (format 1.10.0, 4.2), and part 8 has the table of 1.12.0 (skellytracker's codes have no text yet, so
    its two rows of one module are one row)."""
    sample = re.sub(r'\{\n "schema": "skellycertify\.report/1\.\d+\.0",', f'{{\n "schema": "{report_file.SCHEMA}",', sample, count=1)
    sample = sample.replace("| GPU | Module | Stage | ms/frame | FPS |", "| GPU | Module | Stage | ms/frame set | Frame sets/s |")
    sample = sample.replace("| Package | Module | Test | Result | Reason |\n|---|---|---|---|---|\n"
                            "| skellytracker | TensorRT RTX | trt-rtx@10de-2484-0 | fail | image-failed |\n"
                            "| skellytracker | TensorRT RTX | trt-rtx@10de-2484-0:image | fail | output-mismatch |\n",
                            "| Package | Module | Reason |\n|---|---|---|\n| skellytracker | TensorRT RTX | did not pass a check |\n")

    def one_line(checks: re.Match) -> str:  # each check of one `checks` list: its lines become one line
        return re.sub(r"(?m)^    \{\n(?:     .*\n)*?    \}",
                      lambda item: "    " + json.dumps(json.loads(item.group()), ensure_ascii=False), checks.group())
    return re.sub(r'(?m)^   "checks": \[\n(?:    .*\n)*?   \]', one_line, sample)


def _head(body: bytes) -> str:
    return body.decode("utf-8").split("\n## Data\n")[0]


def test_t_cert_456_one_module_all_pass_prints_the_short_summary():
    name, body = build_report_file([_module(checks=[{"name": "x", "result": "pass", "reason": None}])], None, None)
    assert name == "certify-report-20261120T002551Z.md"
    assert _head(body) == ("# Certify report\n\nskellytracker 2.0.0 · full run · 2026-11-20 00:25 UTC · valid as evidence\n\n"
                           f"{SYSTEM}\n{TABLE}\nCameras: not checked on this system.\n")
    assert json.loads(body.decode("utf-8").split("```json\n")[1].rsplit("```", 1)[0])["schema"] == report_file.SCHEMA


def test_t_cert_457_a_failed_check_adds_the_failed_table_and_the_note_is_cleaned_and_quoted():
    module = _module(checks=[{"name": "directml@8086-a780-0", "result": "fail", "reason": "image-mismatch"},
                             {"name": "y", "result": "pass", "reason": None}], valid=False)
    text = _head(build_report_file([module], "works | elsewhere\n# ![x](y) a_b", None)[1])
    assert "· not valid as evidence: modified-tree" in text
    assert ("Checks that did not pass:\n\n| Package | Module | Reason |\n|---|---|---|\n"
            "| skellytracker | | did not pass a check |\n\n") in text
    assert text.endswith("Note of the person:\n\n> works   elsewhere\n>     x (y) a\\_b\n")
    assert "Checks that did not pass:" not in _head(build_report_file([_module()], None, None)[1])


def test_t_cert_458_a_not_run_check_has_a_row_only_when_a_partial_or_failed_item_names_its_module():
    camera = [{"group": "camera", "name": "Logitech C922", "device": "046d:085c", "result": "partial"},
              {"group": "camera", "name": "Razer Kiyo", "device": "1532:0e05", "result": "skipped", "reason": "busy"}]
    checks = [{"name": "set-fps", "module": "Logitech C922", "result": "fail", "reason": "timed-out"},
              {"name": "record-30s", "module": "Logitech C922", "result": "not-run", "reason": "over-budget"},
              {"name": "open", "module": "Razer Kiyo", "result": "not-run", "reason": "camera-busy"},
              {"name": "usb3", "result": "not-run", "reason": "no-usb3"}]
    sections = [{"id": "1", "name": "cameras", "result": "fail", "reason": "timed-out"},
                {"id": "2", "name": "crashed-part", "result": "fail", "reason": "crashed"}]
    module = _module("skellycam", checks=[{**check, "section": "1"} for check in checks], summary=camera)
    text = _head(build_report_file([{**module, "sections": sections}], None, None)[1])
    assert "| Logitech C922 | partial |\n| Razer Kiyo | skipped (busy) |\n" in text
    assert text.endswith("Checks that did not pass:\n\n| Package | Module | Reason |\n|---|---|---|\n"
                         "| skellycam | Logitech C922 | The check took longer than its time limit. |\n"
                         "| skellycam | Logitech C922 | The time limit of the run ended before this check. |\n"
                         "| skellycam | | The check stopped with an error. |\n")


def test_t_cert_459_part_8_shows_the_owners_text_drops_a_note_for_the_team_and_merges_identical_rows():
    """Format 1.12.0, 4.2 part 8: a common code has the text of 5.3, a code of the app the text of `own_reason_texts`,
    a code with no text `did not pass a check`, an exception class name of the app "The check stopped with an error."
    (owner, Q325); `not-built` (a note for the team) gives no row; identical rows are one."""
    camera = [{"group": "camera", "name": "Logitech C922", "device": "046d:085c", "result": "fail"}]
    skellycam = _module("skellycam", summary=camera, checks=[
        {"name": "cam.0:rate", "module": "Logitech C922", "result": "fail", "reason": "rate-low"},
        {"name": "cam.0:mode", "module": "Logitech C922", "result": "fail", "reason": "no-mjpg-mode"},
        {"name": "cam.0:clock", "module": "Logitech C922", "result": "fail", "reason": "not-built"},
        {"name": "cam.0:open", "module": "Logitech C922", "result": "not-run", "reason": "cancelled"}])
    own = _module("camapp", summary=None, checks=[
        {"name": "posthoc-session", "module": "Post-hoc session", "result": "fail", "reason": "session-failed"},
        {"name": "data-folder", "module": "Data folder", "result": "fail", "reason": "PermissionError"}])
    text = _head(build_report_file([skellycam, own], None, None)[1])
    assert text.endswith("Checks that did not pass:\n\n| Package | Module | Reason |\n|---|---|---|\n"
                         "| skellycam | Logitech C922 | did not pass a check |\n"
                         "| skellycam | Logitech C922 | The run was cancelled before this check ended. |\n"
                         "| camapp | Post-hoc session | The test session stopped with an error. |\n"
                         "| camapp | Data folder | The check stopped with an error. |\n")
    only_note = _module("skellycam", summary=camera, checks=[{**skellycam["checks"][2]}])
    assert "Checks that did not pass:" not in _head(build_report_file([only_note], None, None)[1])


def test_t_cert_460_a_package_list_gives_its_texts_and_a_text_that_breaks_a_rule_shows_the_fallback(tmp_path, monkeypatch):
    """Format 1.12.0, 5.4: the table of the package's `REASON_CODES.md` with the cells `Code` and `Text for the person`.
    A text over 200 characters, or with a character that rule 18 does not keep, or with `://` or `www.` (rule 17), or a
    form of a code, shows `did not pass a check`. A missing file gives no text."""
    codes = tmp_path / "REASON_CODES.md"
    codes.write_text("\n".join([
        "| Code | Meaning |", "|---|---|", "| `other` | Not a text table. |", "",
        "| Code | Meaning | Text for the person |", "|---|---|---|",
        "| `rate-low` | m | The camera is slow. Try more light. |",
        "| `same-model` | m | A note for the team: no row. |",
        "| `too-long` | m | " + "a" * 201 + " |",
        "| `max-long` | m | " + "b" * 200 + " |",
        "| `angle` | m | See <b>this</b>. |",
        "| `link` | m | See www.example.org now. |",
        "| `quote` | m | Say \"hi\". |",
        "| `ep-<code>` | m | A form. |", ""]), encoding="utf-8")
    texts = report_file.code_texts(codes)
    assert texts == {"rate-low": "The camera is slow. Try more light.", "same-model": None, "max-long": "b" * 200}
    assert report_file.code_texts(tmp_path / "absent.md") == {}
    # the app's `reason-lost` in the report of another package has the app's text (crash_record.py)
    assert report_file.reason_text("skellytracker", "reason-lost") == report_file.reason_text("camapp", "reason-lost") \
        != report_file.NO_TEXT
    monkeypatch.setattr(report_file, "package_texts", lambda name: texts if name == "skellycam" else {})
    camera = [{"group": "camera", "name": "Logitech C922", "device": "046d:085c", "result": "fail"}]
    checks = [{"name": f"cam.0:{code}", "module": "Logitech C922", "result": "fail", "reason": code}
              for code in ("rate-low", "same-model", "too-long", "angle", "link")]
    text = _head(build_report_file([_module("skellycam", summary=camera, checks=checks)], None, None)[1])
    assert text.endswith("| Package | Module | Reason |\n|---|---|---|\n"
                         "| skellycam | Logitech C922 | The camera is slow. Try more light. |\n"
                         "| skellycam | Logitech C922 | did not pass a check |\n")



SPEC = Path(__file__).resolve().parents[4] / "skellyspecs" / "certify-reports" / "report-format.md"


@pytest.mark.skipif(not SPEC.is_file(), reason="needs the skellyspecs checkout beside skellycam")
def test_t_cert_461_the_common_texts_are_the_texts_of_the_contract():
    """`COMMON_TEXTS` is a copy of the table of texts of 5.3 of report-format.md (format 1.12.0)."""
    table = SPEC.read_text(encoding="utf-8").split("| Code | Text for the person |")[1].split("\n\n")[0]
    rows = dict(re.findall(r"(?m)^\| `([a-z-]+)` \| (.+?) \|$", table))
    assert {code: None if text.startswith(report_file.TEAM_NOTE) else text for code, text in rows.items()} \
        == report_file.COMMON_TEXTS


def test_t_cert_462_a_cancelled_or_interrupted_module_reads_incomplete_and_skipped_items_say_why():
    reviewed = [{"group": "ep", "name": "CUDA", "device": "10de:2484", "result": "skipped", "reason": "reviewed"},
                {"group": "ep", "name": "DirectML", "device": "10de:2484", "result": "partial", "gate": "dml:gate"}]
    cancelled = {**_module(summary=reviewed), "evidence": {"valid": False, "reasons": ["cancelled"]}}
    text = _head(build_report_file([cancelled], None, None)[1])
    assert "· full run · 2026-11-20 00:25 UTC · incomplete · not valid as evidence: cancelled\n" in text
    assert ("| NVIDIA RTX 3070 8 GB | CUDA | skipped (already reviewed) |\n"
            "| NVIDIA RTX 3070 8 GB | DirectML | partial |\n") in text
    interrupted = {**_module("skellycam"), "evidence": {"valid": False, "reasons": ["modified-tree", "interrupted"]}}
    listed = _head(build_report_file([_module(), interrupted], None, {"name": "camapp", "version": "2.0.0"})[1])
    assert ("- skellytracker 2.0.0 · full run · valid as evidence\n"
            "- skellycam 2.0.0 · full run · incomplete · not valid as evidence: modified-tree, interrupted\n") in listed


def test_t_cert_463_benchmark_items_give_the_benchmark_table_after_the_gpu_table():
    bench = [{"group": "benchmark", "name": "CUDA", "device": "10de:2484", "stage": "pipeline-1", "ms_per_frame": 12.44,
              "fps": 80},
             {"group": "benchmark", "name": "CPU", "device": None, "stage": "blender-export", "ms_per_frame": 95, "fps": 10.55}]
    text = _head(build_report_file([_module(summary=SUMMARY + bench)], None, None)[1])
    assert (f"{TABLE}\n| GPU | Module | Stage | ms/frame set | Frame sets/s |\n|---|---|---|---|---|\n"
            "| NVIDIA RTX 3070 8 GB | CUDA | pipeline-1 | 12.4 | 80.0 |\n| - | CPU | blender-export | 95.0 | 10.6 |\n\n"
            "Cameras:") in text
    assert "| Stage |" not in _head(build_report_file([_module()], None, None)[1])


def test_t_cert_464_private_and_path_markers_show_without_angle_brackets_in_the_markdown():
    host = {**HOST, "os": {"name": "Linux", "label": "<private> Linux 24.04"}, "cpu": {"name": "<path> CPU"}}
    _, body = build_report_file([_module(host=host)], None, None)
    head = _head(body)
    assert "- OS: private Linux 24.04\n- CPU: path CPU\n" in head and "<" not in head
    assert '"<private> Linux 24.04"' in body.decode("utf-8")  # the JSON keeps the value


def test_t_cert_465_ipv4_looking_values_and_link_markup_are_harmless_only_in_the_markdown():
    host = {**HOST, "os": {"name": "Linux", "label": "Ubuntu 24.04.1 kernel 6.8.0.45"},
            "gpus": [{**HOST["gpus"][0], "name": "Test GPU 1.2.3.4.5.6.7"}]}
    camera = {"group": "camera", "name": "see https://x](y) WWW.z ]:", "device": "046d:085c", "result": "fail"}
    _, body = build_report_file([_module(host=host, summary=SUMMARY + [camera])], None, None)
    head, text = _head(body), body.decode("utf-8")
    assert "- OS: Ubuntu 24.04.1 kernel 6 8 0 45\n" in head and "| Test 1 2 3 4 5 6 7 8 GB | CUDA | pass |" in head
    assert "| see https: //x] (y) WWW .z ] : | fail |" in head
    assert all(f'"{value}"' in text for value in ("Ubuntu 24.04.1 kernel 6.8.0.45", "Test GPU 1.2.3.4.5.6.7",
                                                  "see https://x](y) WWW.z ]:"))  # the JSON keeps each value
    if RELAY_SRC.is_dir() and shutil.which("node") is not None:
        assert _relay_verdict(body) == {"rule": 0}


def test_t_cert_466_two_modules_of_two_packages_print_the_system_once_and_a_line_for_each_module():
    camera = {"group": "camera", "name": "Logitech C922", "device": "046d:085c", "result": "fail"}
    ticks = _module(checks=[{"name": "a ``` b", "result": "pass", "reason": None}])  # the fence outgrows a run of ticks
    modules = [ticks, _module("skellycam", "2026-11-19T10:00:00Z", summary=[camera], valid=False)]
    name, body = build_report_file(modules, "a ``` b", {"name": "camapp", "version": "2.0.0", "commit": None})
    text = body.decode("utf-8")
    assert name == "certify-report-20261119T100000Z.md"
    assert text.startswith("# Certify report\n\ncamapp 2.0.0 · 2026-11-19 10:00 UTC\n\n"
                           "- skellytracker 2.0.0 · full run · valid as evidence\n"
                           "- skellycam 2.0.0 · full run · not valid as evidence: modified-tree\n\n- OS: ")
    assert text.count("- CPU:") == 1 and "| Camera | Result |\n|---|---|\n| Logitech C922 | fail |\n" in text
    assert text.endswith("\n````\n") and "\n````json\n" in text and "\r" not in text
    assert json.loads(text.split("````json\n")[1].rsplit("````", 1)[0])["note"] == "a     b"
    own = _module("camapp", summary=None, valid=False, host={key: HOST[key] for key in ("os", "cpu", "memory_bytes")})
    assert _head(build_report_file([own, _module()], None, {"name": "camapp", "version": "2.0.0"})[1]) == (
        "# Certify report\n\ncamapp 2.0.0 · 2026-11-20 00:25 UTC\n\n"
        "- camapp 2.0.0 · full run · not valid as evidence: modified-tree\n"
        "- skellytracker 2.0.0 · full run · valid as evidence\n\n"
        f"{SYSTEM}\n{TABLE}\nCameras: not checked on this system.\n")


def test_t_cert_467_a_file_with_two_reports_of_one_package_takes_the_oldest_time_in_its_name_and_header():
    """Spec 4.2 (format 1.6.0): the oldest `created_utc` of the module reports, whatever their order in the file."""
    modules = [_module(created="2026-11-21T09:30:00Z"), _module(created="2026-11-20T23:05:59Z")]
    name, body = build_report_file(modules, None, {"name": "camapp", "version": "2.0.0", "commit": None})
    assert name == "certify-report-20261120T230559Z.md"
    assert body.decode("utf-8").startswith("# Certify report\n\ncamapp 2.0.0 · 2026-11-20 23:05 UTC\n\n")


def test_t_cert_468_display_names_shorten_only_the_markdown():
    assert report_file.gpu_display_name("NVIDIA GeForce RTX 3070") == "NVIDIA RTX 3070"
    assert report_file.gpu_display_name("Intel(R) UHD Graphics 770") == "Intel UHD 770"
    assert report_file.gpu_display_name("Intel(R) Arc(TM) A770 Graphics") == "Intel A770"
    assert report_file.gpu_display_name("AMD Radeon RX 7800 XT") == "AMD RX 7800 XT"
    assert report_file.cpu_display_name("Intel(R) Core(TM) i7-14700K") == "Intel Core i7-14700K"
    assert report_file.cpu_display_name("13th Gen Intel(R) Core(TM) i9-13900K") == "Intel Core i9-13900K"
    assert report_file.cpu_display_name("Intel(R) Core(TM) i7-8700 CPU @ 3.20GHz") == "Intel Core i7-8700"
    assert report_file.cpu_display_name("AMD Ryzen 7 7700X 8-Core Processor") == "AMD Ryzen 7 7700X"
    assert report_file.os_display_name("Windows 11 Home 26H2") == report_file.os_display_name("Windows 11 Pro 26H2") \
        == "Windows 11 26H2"
    _, body = build_report_file([_module()], None, None)
    assert '"NVIDIA GeForce RTX 3070"' in body.decode("utf-8")  # the JSON keeps the driver's name


def test_t_cert_469_a_gpu_that_no_ep_item_names_gets_one_not_checked_row():
    none = _head(build_report_file([_module(summary=None), _module(summary=[])], None, None)[1])
    assert none.endswith(f"{SYSTEM}\n| GPU | Module | Result |\n|---|---|---|\n| NVIDIA RTX 3070 8 GB | | not checked |\n"
                         "| Intel UHD 770 | | not checked |\n\nCameras: not checked on this system.\n")
    one = _head(build_report_file([_module(summary=SUMMARY[2:3])], None, None)[1])
    assert ("| GPU | Module | Result |\n|---|---|---|\n| NVIDIA RTX 3070 8 GB | CUDA | pass |\n"
            "| Intel UHD 770 | | not checked |\n\n") in one
    bare = _head(build_report_file([_module(summary=None, host={"cpu": HOST["cpu"]})], None, None)[1])
    assert "| GPU |" not in bare and "- CPU: Intel Core i7-14700K\n\nCameras:" in bare


def test_t_cert_470_the_system_list_takes_each_value_from_the_first_host_that_has_it():
    text = _head(build_report_file([_module(summary=None, host={"cpu": {"name": "AMD Ryzen 7 7700X 8-Core Processor"}}),
                                    _module()], None, None)[1])
    assert "\n- OS: Windows 11 26H2\n- CPU: AMD Ryzen 7 7700X\n- RAM: 64 GB\n\n" in text


def test_t_cert_471_the_system_list_has_the_recording_disk_of_the_first_host_that_has_it():
    """Format 1.13.0, 4.2 part 3 and display names: the kind, then the write speed in MiB/s when the host gives it."""
    def disk(value):
        return _head(build_report_file([_module(summary=None), _module(host={**HOST, "recording_disk": value})], None, None)[1])
    assert f"\n{SYSTEM}- Recording disk: NVMe, 1450 MiB/s\n\n" in disk({"kind": "nvme", "write_mib_s": 1450})
    assert f"\n{SYSTEM}- Recording disk: USB disk\n\n" in disk({"kind": "usb", "write_mib_s": None})
    assert "Recording disk" not in disk(None)


def test_t_cert_472_platform_codec_and_usb_controller_items_get_rows_of_the_component_table():
    """Format 1.13.0, 4.2 part 6: `Module` is the name; a codec on a GPU adds `on <GPU>`; a USB controller its PCI id."""
    items = [{"group": "platform", "name": "Platform", "device": None, "result": "pass"},
             {"group": "codec", "name": "JPEG decode nvJPEG", "device": "10de:2484", "result": "pass",
              "codec": "jpeg", "direction": "decode", "implementation": "nvjpeg"},
             {"group": "codec", "name": "JPEG encode", "device": None, "result": "fail",
              "codec": "jpeg", "direction": "encode", "implementation": "turbojpeg"},
             {"group": "usb-controller", "name": "USB controller", "device": "8086:a36d", "result": "partial"},
             {"group": "component", "name": "Data folder", "device": None, "result": "pass"}]
    text = _head(build_report_file([_module(summary=SUMMARY + items)], None, None)[1])
    assert (f"{TABLE}\n| Module | Result |\n|---|---|\n| Platform | pass |\n| JPEG decode nvJPEG on NVIDIA RTX 3070 8 GB | pass |\n"
            "| JPEG encode | fail |\n| USB controller 8086:a36d | partial |\n| Data folder | pass |\n\n") in text


def test_t_cert_473_a_long_note_line_is_wrapped_under_the_2000_character_rule():
    _, body = build_report_file([_module()], "word " * 399 + "x" * 4, None)
    assert max(len(line) for line in _head(body).splitlines()) <= 2000


def test_t_cert_474_the_valid_sample_is_the_file_the_writer_builds_from_its_own_data():
    text, data = _sample("valid.md")
    assert build_report_file(data["modules"], data["note"], data["app"])[1].decode("utf-8") == _as_built_now(text)


def test_t_cert_475_component_items_give_the_component_table_after_the_benchmark_table():
    bench = [{"group": "benchmark", "name": "CPU", "device": None, "stage": "tracking", "ms_per_frame": 82, "fps": 12.2}]
    parts = [{"group": "component", "name": "Data folder", "device": None, "result": "fail"},
             {"group": "component", "name": "MediaPipe", "device": None, "result": "skipped", "reason": "reviewed"},
             {"group": "component", "name": "Blender", "device": None, "result": "skipped", "reason": "not-installed"}]
    text = _head(build_report_file([_module(summary=SUMMARY + bench + parts)], None, None)[1])
    assert ("| - | CPU | tracking | 82.0 | 12.2 |\n\n| Module | Result |\n|---|---|\n| Data folder | fail |\n"
            "| MediaPipe | skipped (already reviewed) |\n| Blender | skipped (not installed) |\n\n"
            "Cameras: not checked on this system.\n") in text
    assert f"{TABLE}\n| Module | Result |\n|---|---|\n| Data folder | fail |\n" in _head(
        build_report_file([_module(summary=SUMMARY + parts[:1])], None, None)[1]), "directly after the GPU table"
    assert "\n| Module | Result |" not in _head(build_report_file([_module()], None, None)[1])


def test_t_cert_476_the_component_sample_is_the_file_the_writer_builds_and_the_relay_accepts_its_mixed_versions():
    text, data = _sample("valid-component.md")
    assert [module["schema"] for module in data["modules"]] == ["skellycertify.report/1.10.0", "skellycertify.report/1.4.0"]
    _, body = build_report_file(data["modules"], data["note"], data["app"])
    assert body.decode("utf-8") == _as_built_now(text) and "| Module | Result |\n|---|---|\n| Build identity | pass |\n" in text
    assert "| Install facts | record |\n| Blender | skipped (not installed) |\n\n" in text  # format 1.6.0
    assert data["modules"][0]["test_media"] == [{"name": "quick_frames.zip", "sha256":
                                                 "a973456f417eab8e24ea8aa3f118a48142aa55143af69c73ee6799cb4f94c1f4",
                                                 "bytes": 6215661, "source": "bundled"}]
    if RELAY_SRC.is_dir() and shutil.which("node") is not None:
        assert _relay_verdict(body) == {"rule": 0}
        bad = body.replace(b'"name": "quick_frames.zip"', b'"name": "media/quick_frames.zip"')
        assert _relay_verdict(bad) == {"refused": "bad-value", "detail": "report.modules[0].test_media[0].name"}


def test_t_cert_477_the_note_and_the_privacy_rules_refuse_a_file():
    _, data = _sample("valid.md")
    with pytest.raises(ReportFileError) as long_note:
        build_report_file(data["modules"], "x" * 2001, data["app"])
    assert long_note.value.code == "bad-note"
    with pytest.raises(ReportFileError) as mac:  # the cleaning keeps ":" and digits, so a MAC address is still refused
        build_report_file(data["modules"], "adapter 00:1a:2b:3c:4d:5e", data["app"])
    assert (mac.value.code, mac.value.rule) == ("privacy-rule", 4)
    assert mac.value.detail == "The note holds a MAC address. The relay does not accept it (privacy rule 4)."
    _, refused = _sample("refused-privacy.md")
    assert privacy_rule([], refused) == 1
    assert privacy_rule(["![image](x)"], data) == 8
    assert privacy_rule([], {"modules": [], "note": None, "serial": "1"}) == 2


def test_t_cert_478_scrub_note_removes_paths_and_this_hosts_names(monkeypatch):
    monkeypatch.setattr(report_file.getpass, "getuser", lambda: "alice")
    monkeypatch.setattr(report_file.socket, "gethostname", lambda: "ALICE-PC")
    # The fake path is in two parts, so that tools/check_private_data.py does not report it.
    note = scrub_note("  Alice ran it on alice-pc from C:\\Us" "ers\\alice\\freemocap_data, malice stays\r\n")
    assert note == "<private> ran it on <private> from <path>, malice stays"
    assert scrub_note("   ") is None and scrub_note(None) is None


@pytest.mark.parametrize(("note", "clean"), CLEAN_NOTE_CASES)
def test_t_cert_479_clean_note_keeps_what_the_relay_keeps_and_nothing_else(note, clean):
    assert clean_note(note) == clean


def test_t_cert_480_the_file_holds_the_cleaned_note_and_refuses_only_a_note_too_long_after_cleaning():
    _, data = _sample("valid.md")
    built = json.loads(build_report_file(data["modules"], "mail someone@example.org!", data["app"])[1].decode("utf-8")
                       .split("```json\n")[1].rsplit("```", 1)[0])
    assert built["note"] == "mail someone example.org " and clean_note(None) is None
    shortened = build_report_file(data["modules"], "www." + "x" * 1998, data["app"])[1].decode("utf-8")
    assert f'"note": "{"x" * 1998}"' in shortened
    with pytest.raises(ReportFileError) as long_note:
        build_report_file(data["modules"], "!" * 2001, data["app"])
    assert long_note.value.code == "bad-note"


@pytest.mark.skipif(not RELAY_SRC.is_dir() or shutil.which("node") is None,
                    reason="needs the skellycertify checkout beside skellycam and node")
def test_t_cert_481_the_relay_validator_accepts_each_cleaned_case():
    _, data = _sample("valid.md")
    _, body = build_report_file(data["modules"], "\n".join(note for note, _ in CLEAN_NOTE_CASES), data["app"])
    assert _relay_verdict(body) == {"rule": 0}


@pytest.mark.skipif(not RELAY_SRC.is_dir() or shutil.which("node") is None,
                    reason="needs the skellycertify checkout beside skellycam and node")
def test_t_cert_482_the_relay_validator_accepts_the_built_file():
    _, data = _sample("valid.md")
    module = copy.deepcopy(data["modules"][0])
    module["created_utc"] = "2026-11-21T00:00:00Z"
    _, body = build_report_file([data["modules"][0], module], "two runs | `ticks`", current().app_block())
    assert _relay_verdict(body) == {"rule": 0}
    assert _relay_verdict(body.replace(b"Windows 11 Home 26H2", b"C:\\\\Us" b"ers\\\\x"))["rule"] == 1


def test_t_cert_483_modules_with_ids_pass_through_unchanged_in_a_file_that_declares_the_current_format():
    sample, data = _sample("valid-quick.md")  # two quick reports of one package, each with a v4 UUID id
    modules = copy.deepcopy(data["modules"])
    _, body = build_report_file(modules, data["note"], data["app"])
    text = body.decode("utf-8")
    assert text == _as_built_now(sample)  # its "Checks that did not pass:" table included
    built = json.loads(text.split("```json\n")[1].rsplit("```", 1)[0])
    assert built["schema"] == report_file.SCHEMA and built["modules"] == data["modules"]
    if RELAY_SRC.is_dir() and shutil.which("node") is not None:
        assert _relay_verdict(body) == {"rule": 0}
        bad_id = body.replace(b"3f2b8c1e-9a4d-4e7b-b6a1-0c5d2e8f7a90", b"quick-20261119T100000Z")
        assert _relay_verdict(bad_id)["refused"] == "bad-value"


def test_t_cert_484_the_data_block_has_each_check_on_one_line_and_the_rest_as_before():
    """Format 1.10.0, 4.2 "The lines of the data block": each item of a module's `checks` is one whole line."""
    checks = [{"name": "x", "result": "pass", "reason": None, "numbers": {"seconds": 1.5, "failed": ["a", "b"]}},
              {"name": "y", "result": "fail", "reason": "crashed"}]
    _, body = build_report_file([_module(checks=checks)], None, None)
    text = body.decode("utf-8")
    assert ('\n   "checks": [\n    {"name": "x", "result": "pass", "reason": null, "numbers": {"seconds": 1.5, '
            '"failed": ["a", "b"]}},\n    {"name": "y", "result": "fail", "reason": "crashed"}\n   ],\n') in text
    data = json.loads(text.split("```json\n")[1].rsplit("```", 1)[0])
    assert data["modules"][0]["checks"] == checks
    # each other part keeps the layout of `json.dumps(indent=1)`, also an empty `checks` list
    no_checks = {**data, "modules": [{**data["modules"][0], "checks": []}]}
    assert report_file._json_text(no_checks) == json.dumps(no_checks, indent=1, ensure_ascii=False)


def test_t_cert_485_a_test_media_name_may_end_in_a_media_extension_and_no_other_string():
    """Format 1.7.0: the `name` of an item directly in a module's `test_media` is exempt from privacy rule 7 (3.9)."""
    media = {"name": "sample.mp4", "sha256": "a" * 64, "bytes": 1, "source": "shared"}
    _, body = build_report_file([{**_module(), "test_media": [media]}], None, None)
    assert '"name": "sample.mp4"' in body.decode("utf-8")
    assert privacy_rule([], {"modules": [{"test_media": [{**media, "source": "a.mp4"}]}], "note": None}) == 7
    assert privacy_rule([], {"modules": [{"details": {"test_media": [media]}}], "note": None}) == 7
    assert privacy_rule(["sample.mp4"], {"modules": [], "note": None}) == 7
    if RELAY_SRC.is_dir() and shutil.which("node") is not None:
        assert _relay_verdict(body) == {"rule": 0}


def test_t_cert_486_a_declined_item_reads_skipped_declined():
    """Format 1.9.0: `skipped` with `declined` for an `ep`, `gpu-jpeg`, `camera` or `component` item (3.7, 4.2)."""
    declined = {"result": "skipped", "reason": "declined"}
    summary = [{"group": "ep", "name": "CUDA", "device": "10de:2484", **declined},
               {"group": "camera", "name": "Logitech C922", "device": "046d:085c", **declined},
               {"group": "component", "name": "Lamp check", "device": None, **declined}]
    _, body = build_report_file([_module(summary=summary)], None, None)
    head = _head(body)
    assert "| NVIDIA RTX 3070 8 GB | CUDA | skipped (declined) |\n" in head
    assert "| Lamp check | skipped (declined) |\n" in head and "| Logitech C922 | skipped (declined) |\n" in head
    if RELAY_SRC.is_dir() and shutil.which("node") is not None:
        assert _relay_verdict(body) == {"rule": 0}


# A made-up skellycam quick report in the shape of skellycam `core/certify/run.py` `_report()` and its spec
# `specs/certify.md` 3.6.9 (format 1.7.0, no `id`): two models, one fails its rate check. No value is real.
_CAM, _GEN, _PIPE = "cam.media-foundation.046d-0843.0", "cam.media-foundation.4c4a-4a55.0", "Windows, Media Foundation, native JPEG"
SKELLYCAM_QUICK = {
    "schema": "skellycertify.report/1.7.0",
    "package": {"name": "skellycam", "version": "2.0.0-alpha.6", "commit": None, "tree_modified": None},
    "kind": "quick", "created_utc": "2026-11-23T18:13:51Z",
    "host": {"os": {"name": "Windows", "release": "11", "version": "10.0.26300", "build": 26300,
                    "label": "Windows 11 26H2", "arch": "x86_64"},
             "cpu": {"name": "Intel(R) Core(TM) i7-14700K"}, "memory_bytes": 68387078144},
    "checks": [
        {"name": "detect", "result": "pass", "reason": None, "module": _PIPE,
         "numbers": {"seconds": 0.9, "cameras": 2, "virtual": 1, "modes_read": True}},
        {"name": f"{_CAM}:opens", "result": "pass", "reason": None, "module": "Logitech C930e",
         "numbers": {"seconds_to_first_frame": 0.447}},
        {"name": f"{_CAM}:rate", "result": "pass", "reason": None, "module": "Logitech C930e",
         "numbers": {"measured_fps": 30.0, "luma_mean": 106.4, "jpeg_kb_mean": 129.6, "interval_max_ms": 48.1}},
        {"name": f"{_CAM}:modes:granted:1280x720@30", "result": "pass", "reason": None, "module": "Logitech C930e"},
        {"name": f"{_CAM}:settings-stick:readback", "result": "pass", "reason": None, "module": "Logitech C930e",
         "numbers": {"exposure_readback_open": -7, "exposure_readback": -8, "exposure_unit": "log2-s", "control_path": "iam"}},
        {"name": f"{_CAM}:native-jpeg:format", "result": "pass", "reason": None, "module": "Logitech C930e",
         "numbers": {"dht_inserted": 0, "dqt_distinct": 1, "dqt_sha256": "0" * 64}},
        {"name": f"{_GEN}:opens", "result": "pass", "reason": None, "module": "USB Camera",
         "numbers": {"seconds_to_first_frame": 0.088}},
        {"name": f"{_GEN}:rate", "result": "fail", "reason": "rate-low", "module": "USB Camera",
         "numbers": {"measured_fps": 25.74, "luma_mean": 141.3, "long_intervals": 0}},
        {"name": f"{_GEN}:not-reached", "result": "not-run", "reason": "prior-check-failed", "module": "USB Camera",
         "numbers": {"checks": 6}},
        {"name": "group:take:finished", "result": "pass", "reason": None, "module": _PIPE,
         "numbers": {"cameras": 1, "take_seconds": 3.14, "file_system": "ntfs", "take_warnings": []}}],
    "cleanup": [{"name": f"release:{_GEN}", "result": "fail", "reason": "camera-not-restored", "module": "USB Camera"}],
    "notices": [{"code": "camera-not-restored", "values": {"camera": "USB Camera"}}],
    "details": {"backend": "media-foundation", "os_key": "11 26H2", "abi": "lp64", "cpu_logical": 28, "logs_kept": 4,
                "cameras": [{"label": _CAM, "result": "pass", "failed": None, "reason": None, "usb_link": "USB 2"},
                            {"label": _GEN, "result": "fail", "failed": "rate", "reason": "rate-low",
                             "name_usb": "USB Camera", "controller_id": "8086:7ae0", "driver_kind": "uvc-inbox",
                             "driver_version": "10.0.26100.1150", "modes": ["MJPG 640x480@30", "MJPG 1280x720@30"]}],
                "not_built": {"camera": [], "run": ["group:open"]}},
    "summary": [{"group": "component", "name": _PIPE, "device": None, "result": "pass"},
                {"group": "camera", "name": "Logitech C930e", "device": "046d:0843", "result": "pass"},
                {"group": "camera", "name": "USB Camera", "device": "4c4a:4a55", "result": "fail"}],
    "evidence": {"valid": False, "reasons": ["no-commit", "modified-tree"]}}


def test_t_cert_487_a_kept_skellycam_report_reaches_the_hand_in_list_and_the_built_file():
    """ADR-7RFY: `keep_report` keeps skellycam's report (no `id`) in the store of the app; the hand-in list names it
    `skellycam`, and the file holds it unchanged beside the module of the sample, which the relay validator accepts."""
    from skellycam.certify_app import relay, report_store

    report_store.keep_report(copy.deepcopy(SKELLYCAM_QUICK))
    _, component = _sample("valid-component.md")
    report_store.keep_report(component["modules"][0])  # the quick module of FreeMoCap of the sample, with its `id`
    rows = {row["package"]: row for row in relay.hand_in_reports()}
    assert sorted(rows) == ["freemocap", "skellycam"] and rows["skellycam"]["has_failure"]
    _, body, _ = relay.report_file_for([row["report_id"] for row in rows.values()], None)
    text = body.decode("utf-8")
    assert SKELLYCAM_QUICK in json.loads(text.split("```json\n")[1].rsplit("```", 1)[0])["modules"]
    assert "| Camera | Result |\n|---|---|\n| Logitech C930e | pass |\n| USB Camera | fail |\n" in text
    assert "| skellycam | USB Camera | did not pass a check |\n" in text  # skellycam's codes have no text yet
    assert f"| {_PIPE} | pass |\n" in text  # the pipeline item is in the component table
    if RELAY_SRC.is_dir() and shutil.which("node") is not None:
        assert _relay_verdict(body) == {"rule": 0}


def _with(path: str, value) -> dict:
    """SKELLYCAM_QUICK with `value` at the dotted `path` (a number is a list index)."""
    report = copy.deepcopy(SKELLYCAM_QUICK)
    *parents, last = [int(part) if part.isdigit() else part for part in path.split(".")]
    target = report
    for part in parents:
        target = target[part]
    target[last] = value
    return report


# What the builder does with private data at each place where a real skellycam report could hold it: the privacy
# rule that refuses the whole file, the kind that the second guard names when it refuses the file (ADR-7E3C,
# code `private-data`), or 0 when the value goes into the file (and to a public issue) unchanged. The builder scrubs
# only the note (rules 12, 13); it changes no value of a module. This host's names are `fakeuser` and `FAKE-HOST-01`
# here. Fake paths are in two string parts, so that tools/check_private_data.py does not report them.
NAME, DEVICE_ID, LOCATION, HOME, ADDRESS = ("this system's user name or host name", "a Windows device instance id",
                                            "a device location path", "a home folder path", "an IPv4 address")
PRIVATE_PLACES = [
    ("host.hostname", "FAKE-HOST-01", 2),  # rule 2 is by key: also `"user": null` refuses the file
    ("host.user", None, 2),
    ("details.cameras.1.serial", "FAKESERIAL0001", 2),
    ("details.recording_folder", "C:\\Us" "ers\\fakeuser\\skellycam_data", 1),
    ("details.recording_folder", "/ho" "me/fakeuser/skellycam_data", 1),
    ("details.cameras.1.link", "\\\\?\\usb#vid_4c4a&pid_4a55#fakeserial#{00000000-0000-0000-0000-000000000000}", 1),
    ("details.take_file", "take_0001.mp4", 7),
    ("details.cameras.1.contact", "fake.user@example.com", 5),
    ("details.cameras.1.reason", "the camera stopped: Access denied", 9),
    ("details.error", "Traceback (most recent call last): fake", 10),
    # Rules 1 to 11 let these through; the second guard refuses them (the relay would file them):
    ("host.os.label", "Windows 11 26H2 on fake-host-01", NAME),  # a host name in a value, case ignored
    ("summary.2.name", "Webcam of fakeuser", NAME),  # a user name in a camera name
    ("checks.6.module", "FakeuserCam", NAME),  # also inside a longer word
    ("details.cameras.1.name_usb", "fakeuser", NAME),
    ("details.cameras.1.instance_id", "USB\\VID_4C4A&PID_4A55\\FAKESERIAL0001", DEVICE_ID),  # one backslash: no path
    ("details.cameras.1.location", "PCIROOT(0)#PCI(1400)#USBROOT(0)#USB(3)", LOCATION),
    ("details.recording_folder", "/mnt/c/us" "ers/someone/skellycam_data", HOME),  # rule 1 matches only `/Users/`
    ("details.recording_folder", "/HO" "ME/someone/skellycam_data", HOME),
    ("details.cameras.1.address", "192.0.2.10", ADDRESS),  # rule 20 checks only the Markdown and the note
    ("summary.1.name", "IP camera at 198.51.100.7.", ADDRESS),
    # These pass the builder and the relay unchanged:
    ("details.cameras.1.serial_number_text", "FAKESERIAL0001", 0),  # a bare serial has no form of its own: only rule 2
    ("details.cameras.1.camera_id", "f" * 40, 0),  # a hash: nothing in it is private
    ("details.cameras.1.device_path", "/dev/video0", 0),  # not private
    ("details.recording_folder", "/Volumes/FakeDisk/skellycam_data", 0),  # a disk name, not a home folder
    # a four-part version under a key that holds `version` (in two parts for tools/check_private_data.py)
    ("details.cameras.1.driver_version", "10.3" ".0.26", 0),
    ("details.cameras.1.firmware", "fw 1.10.0.1", 0),  # the first part is less than 10: a version
    ("host.os.label", "Ubuntu 24.04.1 kernel 6.8.0.45", 0),
    ("details.cameras.1.modes", ["MJPG 1280x720@30", "1.2.3.4.5.6.7", "v10.0.0.5", "10.0.26300"], 0),  # no lone address
]


@pytest.fixture
def fake_host_names(monkeypatch):
    monkeypatch.setattr(report_file.getpass, "getuser", lambda: "fakeuser")
    monkeypatch.setattr(report_file.socket, "gethostname", lambda: "FAKE-HOST-01")


@pytest.mark.parametrize(("path", "value", "rule"), PRIVATE_PLACES)
def test_t_cert_488_private_data_in_a_skellycam_report_refuses_the_file_or_passes_through_unchanged(path, value, rule,
                                                                                        fake_host_names):
    report = _with(path, value)
    if rule:
        with pytest.raises(ReportFileError) as refused:
            build_report_file([report], None, current().app_block())
        where = re.sub(r"\.(\d+)", r"[\1]", path)
        if isinstance(rule, int):  # a sentence that names the report, the place and the kind, never the value
            assert (refused.value.code, refused.value.rule) == ("privacy-rule", rule)
            assert refused.value.detail == (f"The skellycam report holds {report_file.RULE_KINDS[rule]} at {where}. The "
                                            f"relay does not accept it (privacy rule {rule}), so the report stays on "
                                            "this system.")
            return
        assert refused.value.code == "private-data" and value not in refused.value.detail
        assert refused.value.detail.startswith(f"The skellycam report holds {rule} at {where}. ")
        return
    _, body = build_report_file([report], None, current().app_block())
    assert json.loads(body.decode("utf-8").split("```json\n")[1].rsplit("```", 1)[0])["modules"][0] == report
    if RELAY_SRC.is_dir() and shutil.which("node") is not None:
        assert _relay_verdict(body) == {"rule": 0}  # the relay files it as a public issue too


@pytest.mark.parametrize(("user", "host", "value", "refused"), [
    ("ann", "box.example.lan", "Ann's camera", True),  # a name of less than 5 characters: a whole word
    ("ann", "box.example.lan", "Planner Cam", False),  # ... but not inside a longer word
    ("ann", "box.example.lan", "BOX camera", True),  # the first label of a dotted host name
    ("test", "ubuntu", "Ubuntu test camera", False),  # a generic name is not private
])
def test_t_cert_489_the_name_guard_takes_short_names_as_whole_words_and_skips_generic_names(monkeypatch, user, host, value, refused):
    """ADR-7E3C: the guard reads the names as the note scrub does; a short name gives no refusal inside a longer word."""
    monkeypatch.setattr(report_file.getpass, "getuser", lambda: user)
    monkeypatch.setattr(report_file.socket, "gethostname", lambda: host)
    found = report_file.private_value([_with("summary.1.name", value)])
    assert (found is not None) == refused
    assert found is None or found == ("The skellycam report holds this system's user name or host name at summary[1].name. "
                                      "CamApp does not share it, because the report becomes a public issue. "
                                      "The report stays on this system.")
    assert report_file.private_value([{"package": {"name": value}, "x": value}]) == (
        "Module report 1 holds this system's user name or host name at package.name. CamApp does not share it, "
        "because the report becomes a public issue. The report stays on this system." if refused else None)


def test_t_cert_490_a_place_never_names_a_key_that_breaks_a_rule_or_the_second_guard(fake_host_names):
    """Below a key that breaks a rule or holds a private value, the place stops at `a key of <parent>`."""
    for key in ("fake.user@example.com", "fakeuser-cam"):
        report = _with("details.extra", {key: {"folder": "C:\\Us" "ers\\someone\\x"}})
        with pytest.raises(ReportFileError) as refused:
            build_report_file([report], None, None)
        assert refused.value.detail.startswith("The skellycam report holds a file path at a key of details.extra. ")
        assert key not in refused.value.detail


def test_t_cert_491_the_shareable_file_leaves_out_each_refused_report_and_builds_from_the_others(fake_host_names):
    """ADR-4ZPY: one refused report does not block the others; it is left out with its sentence, never its value."""
    rule_report = _with("details.cameras.1.contact", "fake.user@example.com")
    guard_report = _with("summary.2.name", "Webcam of fakeuser")
    good = copy.deepcopy(SKELLYCAM_QUICK)
    name, body, left_out = report_file.build_shareable_report_file([rule_report, good, guard_report], None,
                                                                   current().app_block())
    assert (name, body) == build_report_file([good], None, current().app_block())
    assert [(index, error.code, error.rule) for index, error in left_out] == [(0, "privacy-rule", 5), (2, "private-data", None)]
    assert left_out[0][1].detail == ("The skellycam report holds an email address at details.cameras[1].contact. The relay "
                                     "does not accept it (privacy rule 5), so the report stays on this system.")
    assert b"fakeuser" not in body and "fakeuser" not in left_out[1][1].detail
    with pytest.raises(ReportFileError) as all_refused:  # each report refused: the build is refused, with each reason
        report_file.build_shareable_report_file([rule_report, guard_report], None, None)
    assert (all_refused.value.code, all_refused.value.rule) == ("privacy-rule", 5)
    assert all_refused.value.detail == f"{left_out[0][1].detail} {left_out[1][1].detail}"
    with pytest.raises(ReportFileError) as note:  # the note concerns the whole file: it still refuses the whole file
        report_file.build_shareable_report_file([rule_report, good], "adapter 00:1a:2b:3c:4d:5e", None)
    assert (note.value.code, note.value.rule) == ("privacy-rule", 4) and note.value.detail.startswith("The note holds ")
    with pytest.raises(ReportFileError) as bad:  # a module that is not a report refuses the whole file, as before
        report_file.build_shareable_report_file([good, {**good, "created_utc": "yesterday"}], None, None)
    assert bad.value.code == "bad-module"
