"""The rules of the CI workflows that the user decided (ADR-S1DJ; the form: ADR-C47T).

- One uv version (Q854): each `astral-sh/setup-uv` step of each workflow pins the uv version of
  `doc-checks.yml`. That file is kit text ("The same uv in each repo"), so it is the one source. The
  specs and the Active entries of the decision log name no other uv version.
- The push runs (Q915 item 4; ADR-PA3A for `test.yml`): `test.yml`, `capture.yml`, `recorder.yml`,
  `player.yml` and `ring-arm64.yml` run on each push to the product branch `dom/native-jpeg`. No workflow
  names the retired name `dom/integration` (ADR-V7TV: Q1097, Q1134).
- macOS by hand on the product branch (ADR-N14T, ADR-C47T, ADR-QF7V): on a push, `capture-macos` and
  `recorder-macos` do not run; `player-macos` does not run on a push to `dom/native-jpeg` but runs on a pull
  request into `main` or `development`; `test.yml` runs on Windows and Linux on a push and also on macOS on a pull
  request to `main` or `development`. The Windows and Linux jobs and the arm64 job `ring-portable` have no job
  condition.
- The quick tier (ADR-FM2D): `test.yml`, `player.yml` and `frontend-typecheck.yml` run on each pull request into
  `main`, `development` or `dom/native-jpeg`, with no path filter. A pull request into `dom/native-jpeg` runs no
  macOS job. `test.yml` and `player.yml` each end with a gate job that runs always, needs each other job of the
  workflow and fails when one of them failed or was cancelled. Its one step is `exit 1` under that condition, and no
  part of it has `continue-on-error`. The quick steps of `test.yml` are the two phases of the quick set of
  `AGENTS.md` section 3 (ADR-766Q), and the two full steps are the two phases of the old full filter, with the
  opposite `github.base_ref` condition. Phase 1 has `-n 4`, or `-n auto` on macOS (Q1613). Phase 2 adds
  `!cancelled()` to the condition of its phase 1 and has no worker option. A broken copy of `test.yml` fails each
  check.
- The type check of the UI test code (Q897): the job `frontend-typecheck` of `frontend-typecheck.yml` also runs
  `npx tsc -p tsconfig.tests.json --noEmit`. `skellycam-ui/tsconfig.tests.json` extends the root
  `tsconfig.json`, includes `src` and excludes nothing, so it checks the test folders that the root
  file leaves out.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
WORKFLOWS = REPO / ".github" / "workflows"
UV_STEP = re.compile(r'uses: astral-sh/setup-uv@\S+[^\n]*\n\s+with:\n\s+version: "([^"]+)"')
UV_IN_TEXT = re.compile(r"\buv\s+`?(\d+\.\d+\.\d+)")


def kit_uv() -> str:
    pins = UV_STEP.findall((WORKFLOWS / "doc-checks.yml").read_text(encoding="utf-8"))
    assert len(pins) == 1
    return pins[0]


def active_entries() -> list[Path]:
    index = (REPO / "decisions" / "README.md").read_text(encoding="utf-8")
    active = index.split("### Active", 1)[1].split("### Proposed", 1)[0]
    return [REPO / "decisions" / link for link in re.findall(r"\]\((entries/[^)]+\.md)\)", active)]


@pytest.mark.parametrize("workflow", sorted(p.name for p in WORKFLOWS.glob("*.yml")))
def test_each_uv_step_pins_the_uv_of_doc_checks(workflow: str) -> None:
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    pins = UV_STEP.findall(text)
    assert len(pins) == text.count("astral-sh/setup-uv@"), f"{workflow}: a setup-uv step with no version"
    assert set(pins) <= {kit_uv()}


def test_the_specs_and_the_active_entries_name_only_that_uv() -> None:
    files = sorted((REPO / "specs").glob("*.md")) + active_entries()
    named = {
        f"{path.relative_to(REPO).as_posix()}: uv {version}"
        for path in files
        for version in UV_IN_TEXT.findall(path.read_text(encoding="utf-8"))
        if version != kit_uv()
    }
    assert not named


@pytest.mark.parametrize("workflow", ["test.yml", "frontend-typecheck.yml", "capture.yml", "recorder.yml", "player.yml", "ring-arm64.yml"])
def test_the_workflow_runs_on_each_push_to_dom_native_jpeg(workflow: str) -> None:
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    branches = re.search(r"^  push:\n    branches: \[([^\]]*)\]", text, re.MULTILINE)
    assert branches, f"{workflow}: no push branches"
    assert "dom/native-jpeg" in [b.strip() for b in branches.group(1).split(",")]


@pytest.mark.parametrize("workflow", sorted(p.name for p in WORKFLOWS.glob("*.yml")))
def test_no_workflow_names_the_retired_dom_integration(workflow: str) -> None:
    assert "dom/integration" not in (WORKFLOWS / workflow).read_text(encoding="utf-8")


def job_condition(workflow: str, job: str) -> str | None:
    body = (WORKFLOWS / workflow).read_text(encoding="utf-8").split(f"\n  {job}:\n", 1)[1]
    condition = re.search(r"^    if: (.*)$", re.split(r"\n  \S", body, maxsplit=1)[0], re.MULTILINE)
    return condition.group(1) if condition else None


BY_HAND = "github.event_name == 'workflow_dispatch'"


@pytest.mark.parametrize(
    ("workflow", "job", "condition"),
    [
        ("capture.yml", "capture-windows", None),
        ("capture.yml", "capture-linux", None),
        ("capture.yml", "capture-macos", BY_HAND),
        ("recorder.yml", "recorder-windows", None),
        ("recorder.yml", "recorder-linux", None),
        ("recorder.yml", "recorder-macos", BY_HAND),
        ("player.yml", "player-windows", None),
        ("player.yml", "player-linux", None),
        ("player.yml", "player-macos", f"{BY_HAND} || (github.event_name == 'pull_request' && github.base_ref != 'dom/native-jpeg')"),
        ("test.yml", "backend-tests", None),
        ("frontend-typecheck.yml", "frontend-typecheck", None),
        ("ring-arm64.yml", "ring-portable", None),
    ],
)
def test_macos_runs_only_by_hand_on_a_push_to_the_product_branch(workflow: str, job: str, condition: str | None) -> None:
    assert job_condition(workflow, job) == condition


def test_a_push_runs_the_test_suite_on_windows_and_linux_only() -> None:
    matrix = "os: ${{ fromJSON((github.event_name == 'push' || github.base_ref == 'dom/native-jpeg') && "
    matrix += "'[\"ubuntu-24.04\", \"windows-2025\"]' || "
    matrix += "'[\"ubuntu-24.04\", \"windows-2025\", \"macos-15\"]') }}"
    assert matrix in (WORKFLOWS / "test.yml").read_text(encoding="utf-8")


@pytest.mark.parametrize("workflow", ["test.yml", "player.yml", "frontend-typecheck.yml"])
def test_a_pull_request_into_each_branch_runs_the_quick_tier_with_no_path_filter(workflow: str) -> None:
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    assert "\n  pull_request:\n    branches: [main, development, dom/native-jpeg]\n  " in text
    assert "\n  pull_request:\n    branches: [main, development, dom/native-jpeg]\n    paths" not in text


FAIL_IF = "if: ${{ contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled') }}"
QUICK_IF = "github.base_ref == 'dom/native-jpeg'"
FULL_IF = "github.base_ref != 'dom/native-jpeg'"


def check_gate(text: str) -> None:
    jobs = re.findall(r"^  ([\w-]+):\n", text.split("\njobs:\n", 1)[1], re.MULTILINE)
    assert jobs[-1] == "gate"
    gate = text.split("\n  gate:\n", 1)[1]
    assert re.search(r"^    if: (.*)$", gate, re.MULTILINE).group(1) == "${{ always() }}"
    needs = re.search(r"^    needs: \[([^\]]*)\]", gate, re.MULTILINE).group(1)
    assert sorted(n.strip() for n in needs.split(",")) == sorted(jobs[:-1])
    assert re.findall(r"^\s+(?:- )?(?:if|run): (.*)$", gate.split("    steps:\n", 1)[1], re.MULTILINE) == [
        FAIL_IF.removeprefix("if: "), "exit 1"]
    assert "continue-on-error" not in gate


def quick_phases() -> list[str]:
    agents = (REPO / "AGENTS.md").read_text(encoding="utf-8")
    return re.findall(r'^- Phase [12] of the quick set: `uv run pytest[^`]*-m "([^"]+)"`$', agents, re.MULTILINE)


# The two phases of the full run of `test.yml` (ADR-766Q): their union is the old filter
# "not pace and not capture_local and not sample_data".
FULL_PHASES = ["not pace and not capture_local and not sample_data and not capture_timing and not camera_hardware"
               " and not recorder_bench and not alone",
               "not pace and not capture_local and not sample_data and (capture_timing or camera_hardware or recorder_bench"
               " or alone)"]
# Phase 1 workers: 4 on Linux and Windows, one for each CPU on macOS (Q1613).
WORKERS = "-n ${{ matrix.os == 'macos-15' && 'auto' || '4' }}"


def check_quick_tier(text: str) -> None:
    """The blocking pytest steps of `test.yml`: the full run and the quick set, each in two phases, with opposite
    conditions. Phase 2 adds `!cancelled()` to the condition of its phase 1 and has no worker option."""
    steps = [step for step in text.split("\n      - ")[1:]
             if re.search(r'pytest skellycam/tests/ (-n .+? --dist loadgroup )?-m "not pace', step)]
    found: dict[str, list[tuple[str, str, str | None]]] = {}
    for step in steps:
        condition = re.search(r"^        if: (.*)$", step, re.MULTILINE).group(1)
        found.setdefault(condition.removeprefix("${{ !cancelled() && ").removesuffix(" }}"), []).append(
            (condition, re.search(r'-m "([^"]+)"', step).group(1),
             re.search(r"pytest skellycam/tests/ (?:(-n .+?) --dist loadgroup )?-m", step).group(1)))
    assert set(found) == {QUICK_IF, FULL_IF}
    for tier, expressions in ((QUICK_IF, quick_phases()), (FULL_IF, FULL_PHASES)):
        assert found[tier] == [(tier, expressions[0], WORKERS),
                               (f"${{{{ !cancelled() && {tier} }}}}", expressions[1], None)], tier


@pytest.mark.parametrize("workflow", ["test.yml", "player.yml"])
def test_the_gate_runs_always_needs_each_other_job_and_fails_on_a_bad_result(workflow: str) -> None:
    check_gate((WORKFLOWS / workflow).read_text(encoding="utf-8"))


def test_a_pull_request_into_the_product_branch_runs_the_quick_set_of_agents_md() -> None:
    check_quick_tier((WORKFLOWS / "test.yml").read_text(encoding="utf-8"))


# Each broken copy of test.yml must fail its check, so that a broken gate or quick tier cannot pass.
BROKEN = [
    (check_gate, "run: exit 1", "run: exit 0"),
    (check_gate, "    if: ${{ always() }}", "    if: ${{ !cancelled() }}"),
    (check_gate, " || contains(needs.*.result, 'cancelled') }}\n        run: exit 1", " }}\n        run: exit 1"),
    (check_gate, "    timeout-minutes: 5\n", "    timeout-minutes: 5\n    continue-on-error: true\n"),
    (check_gate, "        run: exit 1", "        continue-on-error: true\n        run: exit 1"),
    (check_gate, "needs: [backend-tests]", "needs: []"),
    (check_quick_tier, "not real_data and (camera_hardware", "(camera_hardware"),
    (check_quick_tier, "not sample_data and not capture_timing and not camera_hardware", "not sample_data and not capture_timing"),
    (check_quick_tier, "pytest skellycam/tests/ -m \"not pace and not capture_local", "pytest skellycam/tests/ -n 4 --dist loadgroup -m \"not pace and not capture_local"),
    (check_quick_tier, f"if: ${{{{ !cancelled() && {QUICK_IF} }}}}", f"if: {QUICK_IF}"),
    (check_quick_tier, f"if: {FULL_IF}", f"if: {QUICK_IF}"),
    (check_quick_tier, f"if: {QUICK_IF}", "if: always()"),
]


@pytest.mark.parametrize(("check", "old", "new"), BROKEN, ids=[f"{c.__name__}-{i}" for i, (c, _, _) in enumerate(BROKEN)])
def test_a_broken_copy_fails_its_check(check, old: str, new: str) -> None:
    text = (WORKFLOWS / "test.yml").read_text(encoding="utf-8")
    assert text.count(old) == 1, old
    with pytest.raises(AssertionError):
        check(text.replace(old, new))


def test_the_ui_test_code_has_a_type_check() -> None:
    config = json.loads((REPO / "skellycam-ui" / "tsconfig.tests.json").read_text(encoding="utf-8"))
    assert config["extends"] == "./tsconfig.json"
    assert "src" in config["include"]
    assert config["exclude"] == []
    job = (WORKFLOWS / "frontend-typecheck.yml").read_text(encoding="utf-8").split("  frontend-typecheck:", 1)[1]
    assert "run: npx tsc -p tsconfig.tests.json --noEmit" in job
