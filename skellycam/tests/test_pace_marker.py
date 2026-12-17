"""The marker `pace` (specs/windows-capture.md 16.1; a decision of the user of 2026-11-23, Q619: "A red workflow
should mean a real fault").

A test whose result depends on the pace of the machine or on a wall-clock limit has the marker `pace`. On a real
machine it runs strict. Each workflow runs it in a step of its own with `continue-on-error: true` and
`SKELLYCAM_PACE_MARGIN: "3"`, and leaves it out of its blocking step with `not pace`. No push runs it
(ADR-JV30). This test checks the registration, the marked tests and each workflow of `.github/workflows/`.
"""

import ast
import importlib
import os
import re
import shlex
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
PACE_TESTS = [
    ("skellycam.tests.capture.test_bounded_call", "test_t_unx_26_the_bounded_calls_end_within_their_tolerance"),
    ("skellycam.tests.capture.test_media_foundation_source", "test_t_unx_76_the_timing_values_of_the_stand_in"),
    ("skellycam.tests.capture.test_media_foundation_source", "test_f7_the_hung_close_ends_within_its_tolerance"),
    ("skellycam.tests.frame_ring.test_concurrency", "test_t_ring_12_the_writer_timing_is_unchanged_after_a_reader_kill"),
    ("skellycam.tests.frame_ring.test_camera_process", "test_t_ring_23_write_p99_with_four_readers"),
    ("skellycam.tests.take_recorder.test_connection", "test_a_slow_stop_has_a_gap_only_on_the_last_row"),
    # fix lane 6 (Q669 to Q672 of the user [ADR-F4N7])
    ("skellycam.tests.capture.test_source_interface", "test_t_cap_04_read_frame_returns_within_its_tolerance"),
    ("skellycam.tests.capture.test_hangs", "test_t_cap_40_the_exit_and_the_gap_are_within_their_tolerance"),
    ("skellycam.tests.capture.test_hangs", "test_t_cap_82_the_other_camera_has_no_gap_above_100_ms"),
    ("skellycam.tests.capture.test_states", "test_a_row_of_the_two_cameras_is_one_moment"),
    # THREAD workers (Q672) and PROCESS workers (Q721 [ADR-2AQT])
    ("skellycam.tests.capture.test_stall_watch", "test_the_loop_passes_have_no_pause_above_1_s_under_load"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_05_the_cameras_that_fit_get_their_share"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_09_the_answered_cameras_get_their_share"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_10_each_camera_gets_its_share"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_13_client_1_gets_its_share"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_15_b_gets_8_messages_within_0_5_s"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_16_b_gets_30_messages_within_2_s"),
    # step 4b: the share of T-PRV-26 (Q827 [ADR-NA1N])
    ("skellycam.tests.preview.test_endpoint", "test_t_prv_26_each_camera_gets_its_share"),
    # Q905 [ADR-P3EZ]: the give waits of the short stall of T-REC-STALL
    ("skellycam.tests.take_recorder.test_benchmarks", "test_t_rec_stall_short_has_no_give_wait"),
    # Q917 (b) [ADR-N7ZR]: the waits and the counts of the slow holder of the status locks
    ("skellycam.tests.capture.test_status_locks", "test_a_live_but_slow_holder_waits_once_and_logs_one_line"),
    # Q922, Q923 [ADR-D2YZ]: the give waits of T-REC-36 and the count of T-PRV-17
    ("skellycam.tests.take_recorder.test_queue_and_writer", "test_t_rec_36_has_no_give_wait"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_17_b_gets_15_messages_within_1_s"),
    # Q907, Q928 [ADR-9V4Y]: the connection limit of the shutdown of the server (recorder.md 9.1)
    ("skellycam.tests.take_recorder.test_server_exit", "test_the_server_ends_within_the_connection_limit"),
    # Q931: no camera ends under load with THREAD workers (a GIL of the test process; the product uses processes)
    ("skellycam.tests.capture.test_stall_watch", "test_no_camera_ends_under_load_with_thread_workers"),
    # Q934: the bound of 9.1 item 9 after a second Ctrl-C
    ("skellycam.tests.take_recorder.test_second_ctrl_c", "test_a_second_ctrl_c_ends_every_process_within_its_bound"),
    ("skellycam.tests.take_recorder.test_second_ctrl_c", "test_the_forced_exit_comes_5_s_after_the_abort"),
    ("skellycam.tests.take_recorder.test_second_ctrl_c", "test_one_press_with_two_signals_is_an_ordinary_quit"),
    # Q960 [ADR-TG83]: the writer p99 of T-RING-36 after a reader kill (as T-RING-12)
    ("skellycam.tests.frame_ring.test_bgr_ring", "test_t_ring_36_the_writer_timing_is_unchanged_after_a_reader_kill"),
    # T-CERT-209: the bounds of the read and the kill of the git process tree (certify.md 3.5.16)
    ("skellycam.tests.certify.test_source_tree", "test_t_cert_209_the_read_and_the_kill_end_within_their_bounds"),
    # Q1588 [ADR-EZA2]: the capture interval p99 of T-RING-38 and the decode median ratio of T-RING-44
    ("skellycam.tests.frame_ring.test_decode_stage", "test_t_ring_38_the_capture_interval_is_unchanged"),
    ("skellycam.tests.frame_ring.test_decode_stage", "test_t_ring_44_the_decode_is_at_most_1_3_times_slower"),
]
# A test whose failure does not depend on the pace blocks (16.1): the functional halves of the split tests, the
# long-interval test (no bound of time), the slow stop (its row counts are the lock rule), and the tests of item 1
# of fix lane 4 (no answer from a camera process). Fix lane 6 adds its blocking halves and T-PRV-54.
NOT_PACE = [
    ("skellycam.tests.capture.test_bounded_call", "test_t_unx_26_generic_bounded_call_with_a_limit"),
    ("skellycam.tests.capture.test_media_foundation_source", "test_t_unx_76_media_foundation_diagnostics"),
    ("skellycam.tests.capture.test_media_foundation_source",
     "test_t_unx_76_long_intervals_count_with_the_period_of_the_granted_mode"),
    ("skellycam.tests.capture.test_media_foundation_source",
     "test_f7_a_hanging_restore_ends_the_close_as_hung_within_its_bound"),
    ("skellycam.tests.frame_ring.test_concurrency", "test_t_ring_12_reader_killed"),
    ("skellycam.tests.frame_ring.test_camera_process", "test_t_ring_23_write_with_four_readers"),
    ("skellycam.tests.take_recorder.test_connection", "test_a_slow_stop_ends_each_camera_at_the_last_frame"),
    ("skellycam.tests.take_recorder.test_connection",
     "test_t_rec_44_hang_ends_the_process_and_the_take_level_completes_its_file"),
    ("skellycam.tests.take_recorder.test_connection", "test_a_busy_main_process_does_not_look_dead"),
    # fix lane 6: the blocking halves, the tests with conditions in place of fixed counts (Q671) and T-PRV-54 (Q670)
    ("skellycam.tests.capture.test_source_interface", "test_t_cap_04_read_frame_times_out_without_spinning"),
    ("skellycam.tests.capture.test_hangs", "test_t_cap_40_hang_in_open_ends_only_that_process"),
    ("skellycam.tests.capture.test_hangs", "test_t_cap_82_hung_control_read_while_ready"),
    ("skellycam.tests.capture.test_hangs", "test_t_cap_110_files_after_a_hang"),
    ("skellycam.tests.capture.test_states", "test_a_camera_selected_again_shares_the_gate_with_a_restarted_camera"),
    ("skellycam.tests.capture.test_stall_watch", "test_the_watch_ends_no_healthy_camera_under_load"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_05_camera_ids_that_do_not_fit"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_09_a_camera_with_no_answer_does_not_hold_back_the_others"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_10_four_cameras_that_keep_up"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_13_two_clients"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_15_ring_recreated"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_16_a_camera_stops"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_54_the_next_message_after_an_answer_holds_the_newest_frame"),
    ("skellycam.tests.preview.test_endpoint", "test_t_prv_26_the_product_endpoint_sends_camera_messages"),
    # Q905 [ADR-P3EZ]: no lost frame, equal rows and finished files of the short stall of T-REC-STALL
    ("skellycam.tests.take_recorder.test_benchmarks", "test_t_rec_stall_short_pass_parts"),
    # Q917 (b) [ADR-N7ZR]: the slow holder never makes the status stop its tries; no torn JSON escapes
    ("skellycam.tests.capture.test_status_locks", "test_a_live_but_slow_holder_and_torn_json_never_raise"),
    # Q922, Q923 [ADR-D2YZ]: the blocking halves of T-REC-36 and T-PRV-17
    ("skellycam.tests.take_recorder.test_queue_and_writer", "test_t_rec_36_1080p60_frames_of_600_kb_for_30_s"),
    ("skellycam.tests.preview.test_ws_flow", "test_t_prv_17_reader_removed_then_closed"),
    # Q907, Q928 [ADR-9V4Y]: the server process ends after /shutdown with a lost connection
    ("skellycam.tests.take_recorder.test_server_exit", "test_the_server_ends_after_shutdown_with_a_lost_connection"),
    # Q934: each process ends and each hold is released after a second Ctrl-C
    ("skellycam.tests.take_recorder.test_second_ctrl_c", "test_a_second_ctrl_c_ends_every_process_and_releases_each_hold"),
    ("skellycam.tests.take_recorder.test_second_ctrl_c", "test_a_hung_take_stop_ends_with_the_forced_exit"),
    # Q960 [ADR-TG83]: the other readers after the reader kill of T-RING-36
    ("skellycam.tests.frame_ring.test_bgr_ring", "test_t_ring_36_reader_killed"),
    # T-CERT-209: each process of the git tree ends
    ("skellycam.tests.certify.test_source_tree", "test_t_cert_209_the_killed_tree_is_gone"),
    # Q1588 [ADR-EZA2]: the frames, skips and threads of T-RING-38 and T-RING-44
    ("skellycam.tests.frame_ring.test_decode_stage", "test_t_ring_38_slow_decode_skips"),
    ("skellycam.tests.frame_ring.test_decode_stage", "test_t_ring_44_decode_speed_with_the_capture_stub"),
]


def marker_names(module, name):
    function = getattr(importlib.import_module(module), name)
    return {mark.name for mark in getattr(function, "pytestmark", [])}


def test_the_marker_is_registered():
    markers = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"]["ini_options"]["markers"]
    assert any(line.split(":")[0].strip() == "pace" for line in markers), markers


@pytest.mark.parametrize("module, name", PACE_TESTS, ids=[name for _, name in PACE_TESTS])
def test_each_pace_test_has_the_marker(module, name):
    assert "pace" in marker_names(module, name)


def test_the_marked_tests_are_exactly_the_pace_tests():
    """16.1: a `pace` test holds only the checks that depend on the pace. No other test of the package has the marker."""
    marked = set()
    for path in (REPO / "skellycam" / "tests").rglob("test_*.py"):
        lines = path.read_text(encoding="utf-8").splitlines()
        for index, line in enumerate(lines):
            if line.strip().startswith("@pytest.mark.pace"):
                following = next(text for text in lines[index + 1:] if text.startswith("def test_"))
                marked.add(following.split("(")[0].removeprefix("def "))
    assert marked == {name for _, name in PACE_TESTS}


@pytest.mark.parametrize("module, name", NOT_PACE, ids=[name for _, name in NOT_PACE])
def test_a_test_that_fails_for_another_reason_has_no_marker(module, name):
    assert "pace" not in marker_names(module, name)


def pytest_steps(job):
    """(step, paths, marker expression) of each step of `job` that runs pytest on `skellycam/tests`."""
    found = []
    for step in job.get("steps", []):
        # tools/tests/test_workflows.py checks that the shards of test.yml hold each test file one time
        run = (step.get("run") or "").replace("${{ env.SHARD_PATHS }}", "skellycam/tests/")
        if "pytest" not in run or "skellycam/tests" not in run:
            continue
        words = shlex.split(run.replace("\n", " "))
        paths = sorted(word for word in words if word.startswith("skellycam/tests"))
        expression = words[words.index("-m") + 1] if "-m" in words else ""
        found.append((step, paths, expression))
    return found


def is_pace_step(step, expression):
    return re.search(r"(?<!not )\bpace\b", expression) is not None and "not pace" not in expression


# No pace step runs on a push (ADR-JV30). The workflows with no entry have no push trigger.
PACE_IF = {
    "test.yml": "${{ !cancelled() && github.event_name != 'push' && github.base_ref != 'dom/native-jpeg' }}",
    "ring-arm64.yml": "${{ !cancelled() && github.event_name != 'push' }}",
}


@pytest.mark.parametrize("workflow", sorted(p.name for p in (REPO / ".github" / "workflows").glob("*.yml")))
def test_each_workflow_runs_the_pace_tests_in_a_step_that_does_not_fail_the_run(workflow):
    jobs = yaml.safe_load((REPO / ".github" / "workflows" / workflow).read_text(encoding="utf-8")).get("jobs", {})
    for job_name, job in jobs.items():
        steps = pytest_steps(job)
        blocking = [(step, paths, expression) for step, paths, expression in steps if not is_pace_step(step, expression)]
        pace = [(step, paths, expression) for step, paths, expression in steps if is_pace_step(step, expression)]
        for step, paths, expression in blocking:
            assert "not pace" in expression, f"{workflow} {job_name}: {step.get('name')} runs the pace tests"
            assert any(set(paths) <= set(other) for _, other, _ in pace), \
                f"{workflow} {job_name}: no pace step for {paths}"
        for step, _, _ in pace:
            assert step.get("continue-on-error") is True, f"{workflow} {job_name}: {step.get('name')}"
            assert (step.get("env") or {}).get("SKELLYCAM_PACE_MARGIN") == "3", f"{workflow} {job_name}"
            assert step.get("if") == PACE_IF.get(workflow, "${{ !cancelled() }}"), f"{workflow} {job_name}: {step.get('name')}"


# The workers of phase 1 (ADR-766Q): 4 on Linux and Windows, one for each CPU on macOS (Q1613). A matrix job picks
# the value with this expression.
MATRIX_WORKERS = "${{ matrix.os == 'macos-15' && 'auto' || '4' }}"
EMPTY_PASSES = " || [ $? -eq 5 ]"  # a phase 2 that selects no test passes; no other `||` may hide a failure


@pytest.mark.parametrize("workflow", sorted(p.name for p in (REPO / ".github" / "workflows").glob("*.yml")))
def test_each_workflow_runs_its_blocking_tests_in_two_phases(workflow):
    """ADR-QEB4 in CI (Q1606, ADR-766Q): a blocking step with the filter `F` becomes phase 1 `F and not X1 and not X2
    ...` with the worker options, then phase 2 `F and (X1 or X2 ...)` in one process, with the same paths and env. X
    are the phase-2 markers that `F` does not leave out. Phase 1 has `-n 4` on Linux and Windows and `-n auto` on macOS
    (Q1613). Phase 2 runs also when phase 1 fails. No blocking step has `continue-on-error` or a `||` after pytest,
    except `|| [ $? -eq 5 ]` on a step in one process. A step with no worker option must select only tests with a
    phase-2 marker (the phase-2 steps, the pace steps and the real-time gap steps); a step with no `-m` selects each
    test. The check runs each expression on each set of the markers of pyproject.toml."""
    from _pytest.mark.expression import Expression

    names = [m.split(":")[0].strip() for m in
             tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["pytest"]["ini_options"]["markers"]]
    sets = [{name for index, name in enumerate(names) if bits >> index & 1} for bits in range(2 ** len(names))]

    def selects(expression):
        if not expression:
            return [True] * len(sets)
        compiled = Expression.compile(expression)
        return [compiled.evaluate(lambda name, **_: name in marks) for marks in sets]

    in_phase_2 = [bool(marks & PHASE_2) for marks in sets]
    jobs = yaml.safe_load((REPO / ".github" / "workflows" / workflow).read_text(encoding="utf-8")).get("jobs", {})
    for job_name, job in jobs.items():
        runner = job.get("runs-on", "")
        workers = "MATRIX_WORKERS" if runner == "${{ matrix.os }}" else "auto" if runner.startswith("macos") else "4"
        steps = pytest_steps(job)
        for index, (step, paths, expression) in enumerate(steps):
            where = f"{workflow} {job_name}: {step.get('name')}"
            run = step["run"].replace(MATRIX_WORKERS, "MATRIX_WORKERS")
            words = shlex.split(run.replace("\n", " "))
            words = words[words.index("pytest"):]
            # only the pytest command: a pace step pipes its log through `tail -n 20`
            words = words[:next((i for i, w in enumerate(words) if w in {">", "|", "||", "&&"} or w.endswith(";")), len(words))]
            if not is_pace_step(step, expression):
                assert step.get("continue-on-error") is not True, where
                assert "||" not in run.rstrip().removesuffix(EMPTY_PASSES if "-n" not in words else ""), f"{where} can pass on a failure"
            if "-n" not in words:
                assert not {"--numprocesses", "--dist", "-d"} & set(words), where
                assert all(two or not one for one, two in zip(selects(expression), in_phase_2)), \
                    f"{where} runs a test with no phase-2 marker in one process"
                continue
            start = words.index("-n")
            assert words[start:start + 4] == ["-n", workers, "--dist", "loadgroup"], where
            partners = [(other, found) for other, other_paths, found in steps[index + 1:]
                        if other_paths == paths and re.fullmatch(r".+ and \([^()]+\)", found) and not is_pace_step(other, found)]
            assert partners, f"{where} has no phase 2"
            other, found = partners[0]
            base, markers = re.fullmatch(r"(.+) and \(([^()]+)\)", found).groups()
            markers = markers.split(" or ")
            assert set(markers) <= PHASE_2, where
            assert expression == base + "".join(f" and not {m}" for m in markers), where
            assert all(one == (whole and not two) for one, whole, two in zip(selects(expression), selects(base), in_phase_2)), \
                f"{where}: phase 1 selects a test with a phase-2 marker"
            assert "!cancelled()" in (other.get("if") or ""), f"{where}: phase 2 must run when phase 1 fails"
            assert other.get("env") == step.get("env"), where


def test_the_margin_is_1_on_a_real_machine(monkeypatch):
    pace = importlib.import_module("skellycam.tests.pace")
    monkeypatch.delenv("SKELLYCAM_PACE_MARGIN", raising=False)
    assert pace.margin() == 1.0
    monkeypatch.setenv("SKELLYCAM_PACE_MARGIN", "3")
    assert pace.margin() == 3.0
    monkeypatch.setenv("SKELLYCAM_PACE_MARGIN", "0.5")  # never stricter than the machine of the user
    assert pace.margin() == 1.0


PHASE_2 = {"pace", "capture_timing", "capture_local", "camera_hardware", "recorder_bench", "alone"}  # the markers of phase 2 of AGENTS.md (ADR-QEB4)


def mark_names(node):
    """The names `X` of each `pytest.mark.X` in `node`."""
    return {n.attr for n in ast.walk(node) if isinstance(n, ast.Attribute)
            and isinstance(n.value, ast.Attribute) and n.value.attr == "mark"}


def test_the_tests_of_one_shared_run_are_in_one_phase():
    """ADR-QEB4: the tests that share one run (`one_run`) are in one process. Phase 2 of a two-phase run holds each
    test with a marker of `PHASE_2`, so the tests of one key have such a marker all or none. Limits: the check reads
    only top-level `def test_*` functions, takes a `pytest.param(..., marks=...)` mark as a mark of the whole function,
    finds only a bare `one_run(...)` call, and compares the source text of the key. No test uses another form today."""
    split = []
    for path in sorted((REPO / "skellycam" / "tests").rglob("test_*.py")):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        module = set().union(*(mark_names(node) for node in tree.body if isinstance(node, ast.Assign)
                               and any(getattr(t, "id", "") == "pytestmark" for t in node.targets)))
        phases = {}
        for function in tree.body:
            if not isinstance(function, ast.FunctionDef) or not function.name.startswith("test_"):
                continue
            marks = module | set().union(*(mark_names(d) for d in function.decorator_list))
            for call in ast.walk(function):
                if isinstance(call, ast.Call) and getattr(call.func, "id", "") == "one_run":
                    phases.setdefault(ast.unparse(call.args[0]), {})[function.name] = bool(marks & PHASE_2)
        split += [(path.name, key, tests) for key, tests in phases.items() if len(set(tests.values())) > 1]
    assert not split, split


def test_the_time_limit_covers_each_test_of_the_quick_set():
    """ADR-9NRJ: the limit leaves out exactly the markers that the quick set of AGENTS.md leaves out."""
    from skellycam.tests import conftest

    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    quick = re.search(r'The quick set is\n`uv run pytest -m "([^"]+)"`', agents).group(1)
    assert set(re.findall(r"not (\w+)", quick)) == conftest.NOT_QUICK
    workflow = yaml.safe_load((REPO / ".github" / "workflows" / "test.yml").read_text(encoding="utf-8"))
    assert workflow["env"][conftest.QUICK_LIMIT_SETTING] == "30"


@pytest.mark.parametrize("workers", [[], ["-n", "1"]], ids=["one process", "a worker"])
@pytest.mark.parametrize(("marker", "limit", "code"), [("", "0.1", 1), ("certify_slow", "0.1", 0), ("", "", 0)],
                         ids=["quick", "slow marker", "no limit"])
def test_a_quick_test_over_the_time_limit_fails_the_run(tmp_path, marker, limit, code, workers):
    """ADR-9NRJ: with the setting, a passed test with no slow marker that takes longer than the limit fails the run."""
    (tmp_path / "pytest.ini").write_text("[pytest]\nmarkers = certify_slow\n", encoding="utf-8")
    mark = f"@pytest.mark.{marker}\n" if marker else ""
    (tmp_path / "test_one.py").write_text(f"import time\nimport pytest\n{mark}def test_a():\n    time.sleep(0.3)\n", encoding="utf-8")
    process = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "skellycam.tests.conftest", "-p", "no:cacheprovider",
                              *workers, str(tmp_path)], capture_output=True, text=True, timeout=120, cwd=str(tmp_path),
                             env={**os.environ, "SKELLYCAM_QUICK_LIMIT_S": limit})
    assert process.returncode == code, process.stdout[-2000:]
    assert ("test_one.py::test_a" in process.stdout) == bool(code)
