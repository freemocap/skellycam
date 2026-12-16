"""The rules of the CI workflows that the user decided (ADR-S1DJ; the form: ADR-C47T).

- One uv version (Q854): each `astral-sh/setup-uv` step of each workflow pins the uv version of
  `doc-checks.yml`. That file is kit text ("The same uv in each repo"), so it is the one source. The
  specs and the Active entries of the decision log name no other uv version.
- The push runs (Q915 item 4; ADR-PA3A for `test.yml`): `test.yml`, `player.yml` and `ring-arm64.yml` run on each
  push to the product branch `dom/native-jpeg`. `capture.yml` and `recorder.yml` run only by hand and have only a
  macOS job: `test.yml` runs their tests on Windows and Linux (ADR-JV30). No workflow names the retired name
  `dom/integration` (ADR-V7TV: Q1097, Q1134).
- The shards (ADR-JV30): the full tier of `test.yml` splits `skellycam/tests/` into the shards of `SHARD_PATHS`, one
  job for each shard and system. Each test file is in exactly one shard. The last shard takes each file that no other
  shard names, so a new folder runs. The quick tier has one job for each system.
- macOS by hand on the product branch (ADR-N14T, ADR-C47T, ADR-QF7V): on a push, `capture-macos` and
  `recorder-macos` do not run; `player-macos` does not run on a push to `dom/native-jpeg` but runs on a pull
  request into `main` or `development`; `test.yml` runs on Windows and Linux on a push and also on macOS on a pull
  request to `main` or `development`. The Windows and Linux jobs and the arm64 job `ring-portable` have no job
  condition.
- The quick tier (ADR-FM2D): `test.yml`, `player.yml` and `frontend-typecheck.yml` run on each pull request into
  `main`, `development` or `dom/native-jpeg`, with no path filter. A pull request into `dom/native-jpeg` runs no
  macOS job. `test.yml` and `player.yml` each end with a gate job that runs always, needs each other job of the
  workflow and has the permission `actions: read` (ADR-CCQ2). Its first step has no condition: it prints
  `toJSON(needs)`, reads the conclusion of each other job of the run attempt from the API, and fails when one is not
  `success` or `skipped`. Its second step is `exit 1` unless each needed job has the result `success`, or `skipped`
  for a job with a job condition; a result that the gate does not know fails it. No part of the gate has
  `continue-on-error`. The quick steps of `test.yml` are the two phases of the quick set of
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


@pytest.mark.parametrize("workflow", ["test.yml", "frontend-typecheck.yml", "player.yml", "ring-arm64.yml"])
def test_the_workflow_runs_on_each_push_to_dom_native_jpeg(workflow: str) -> None:
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    branches = re.search(r"^  push:\n    branches: \[([^\]]*)\]", text, re.MULTILINE)
    assert branches, f"{workflow}: no push branches"
    assert "dom/native-jpeg" in [b.strip() for b in branches.group(1).split(",")]


@pytest.mark.parametrize(("workflow", "job"), [("capture.yml", "capture-macos"), ("recorder.yml", "recorder-macos")])
def test_the_capture_and_recorder_workflows_run_only_macos_and_only_by_hand(workflow: str, job: str) -> None:
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    assert "\non:\n  workflow_dispatch:\n\n" in text
    assert re.findall(r"^  ([\w-]+):\n", text.split("\njobs:\n", 1)[1], re.MULTILINE) == [job]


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
        ("capture.yml", "capture-macos", BY_HAND),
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


QUICK_IF = "github.base_ref == 'dom/native-jpeg'"
FULL_IF = "github.base_ref != 'dom/native-jpeg'"
# ADR-CCQ2: a matrix leg that no runner took made the result of its job match neither 'failure' nor 'cancelled'
# (runs 49619428204, 49759440642, 49789826253, 49804371552, 49844431638). "abandoned" stands for such an
# undocumented value.
BAD_RESULTS = ("failure", "cancelled", "abandoned")
# The leg check of each gate: the conclusion of each job of this run attempt, from the API, except the gate itself.
LEG_CHECK = """          echo "$NEEDS"
          legs=$(gh api "repos/$GITHUB_REPOSITORY/actions/runs/$GITHUB_RUN_ID/attempts/$GITHUB_RUN_ATTEMPT/jobs" --paginate \\
            --jq '.jobs[] | select(.name != "{gate}") | "\\(.conclusion) \\(.name)"')
          echo "$legs"
          if grep -v -E '^(success|skipped) ' <<< "$legs"; then exit 1; fi
"""
NEGATABLE = r"contains\([^()]*\)|needs\.(?:\*|[\w-]+)\.result|'[^']*'"


def gate_fails(condition: str, results: dict[str, str]) -> bool:
    """Evaluate the `if:` of a gate step (`||`, `&&`, `!`, `==`, `!=`, `contains`) for these results of its jobs."""
    expression = condition.removeprefix("${{").removesuffix("}}")
    # In GitHub `!` binds tighter than `==`; Python `not` binds looser, so wrap its operand.
    expression = re.sub(rf"!({NEGATABLE})", r"(not \1)", expression)
    assert not re.search(r"!(?!=)", expression), f"`!` before an operand that this check does not read: {condition}"
    expression = expression.replace("needs.*.result", repr(list(results.values())))
    expression = re.sub(r"needs\.([\w-]+)\.result", lambda m: repr(results[m.group(1)]), expression)
    expression = expression.replace("||", " or ").replace("&&", " and ")
    return bool(eval(expression, {"__builtins__": {}}, {"contains": lambda items, item: item in items}))


def check_gate(text: str) -> None:
    body = text.split("\njobs:\n", 1)[1]
    jobs = re.findall(r"^  ([\w-]+):\n", body, re.MULTILINE)
    blocks = dict(zip(jobs, re.split(r"^  [\w-]+:\n", body, flags=re.MULTILINE)[1:]))
    assert jobs[-1] == "gate"
    gate = blocks.pop("gate")
    assert re.search(r"^    if: (.*)$", gate, re.MULTILINE).group(1) == "${{ always() }}"
    needs = re.search(r"^    needs: \[([^\]]*)\]", gate, re.MULTILINE).group(1)
    assert sorted(n.strip() for n in needs.split(",")) == sorted(blocks)
    assert "\n    permissions:\n      actions: read\n    steps:\n" in gate, "the leg check reads the jobs of the run"
    assert "continue-on-error" not in gate and "exit 0" not in gate
    show, fail = re.split(r"^      - ", gate.split("    steps:\n", 1)[1], flags=re.MULTILINE)[1:]
    # Step 1 runs in each gate run: it logs each result and fails on a leg that did not succeed.
    name = re.search(r"^    name: (.*)$", gate, re.MULTILINE).group(1)
    assert not re.search(r"^        if: ", show, re.MULTILINE)
    assert "          NEEDS: ${{ toJSON(needs) }}\n" in show and "          GH_TOKEN: ${{ github.token }}\n" in show
    assert "        run: |\n" + LEG_CHECK.format(gate=name) + "\n" in show, "the leg check"
    # Step 2 lists the good results: `success`, and `skipped` only for a job with a job condition.
    assert fail.rstrip().endswith("\n        run: exit 1")
    condition = re.search(r"^        if: (.*)$", fail, re.MULTILINE).group(1)
    conditional = {job for job, block in blocks.items() if re.search(r"^    if: ", block, re.MULTILINE)}
    good = dict.fromkeys(blocks, "success")
    assert not gate_fails(condition, good)
    for job in good:
        assert gate_fails(condition, good | {job: "skipped"}) == (job not in conditional), (job, "skipped")
        for bad in BAD_RESULTS:
            assert gate_fails(condition, good | {job: bad}), (job, bad)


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
WHOLE, SHARD = "skellycam/tests/", "${{ env.SHARD_PATHS }}"  # the paths of the quick steps and of the full steps
PATHS = r"pytest (skellycam/tests/|\$\{\{ env\.SHARD_PATHS \}\}) "


def check_shards(text: str) -> None:
    """Each test file is in exactly one shard of the full tier, and the quick tier has the one job `all`."""
    quick, full = re.search(r"^        shard: \$\{\{ fromJSON\(github\.base_ref == 'dom/native-jpeg' && '(.+?)' \|\| '(.+?)'\) \}\}$",
                            text, re.MULTILINE).groups()
    shards = json.loads(re.search(r"SHARD_PATHS: >-\s+\$\{\{ fromJSON\('(.+?)'\)\[matrix\.shard\] \}\}", text, re.DOTALL).group(1))
    assert json.loads(quick) == ["all"]
    assert json.loads(full) == list(shards)

    def holds(path: str, file: str) -> bool:
        return file == path or file.startswith(path.rstrip("/") + "/")

    for test in (REPO / "skellycam" / "tests").rglob("test_*.py"):
        file = test.relative_to(REPO).as_posix()
        found = []
        for name, words in shards.items():
            ignored = [w.removeprefix("--ignore=") for w in words.split() if w.startswith("--ignore=")]
            named = [w for w in words.split() if not w.startswith("--")]
            if any(holds(p, file) for p in named) and not any(holds(p, file) for p in ignored):
                found.append(name)
        assert len(found) == 1, f"{file}: shards {found}"
        if file.startswith("skellycam/tests/take_recorder/"):  # the shard with the checkout of T-REC-37 and the D: temp folder
            assert set(re.findall(r"matrix\.shard == '([^']+)'", text)) == set(found), file
    assert text.count(f"pytest {WHOLE}") == 2, "only the two quick steps name the whole folder"
    assert list(shards.values())[-1].split()[0] == WHOLE, "the last shard takes each file that no other shard names"


def check_quick_tier(text: str) -> None:
    """The blocking pytest steps of `test.yml`: the full run and the quick set, each in two phases, with opposite
    conditions. Phase 2 adds `!cancelled()` to the condition of its phase 1 and has no worker option."""
    steps = [step for step in text.split("\n      - ")[1:]
             if re.search(PATHS + r'(-n .+? --dist loadgroup )?-m "not pace', step)]
    found: dict[str, list[tuple[str, str, str, str | None]]] = {}
    for step in steps:
        condition = re.search(r"^        if: (.*)$", step, re.MULTILINE).group(1)
        found.setdefault(condition.removeprefix("${{ !cancelled() && ").removesuffix(" }}"), []).append(
            (condition, re.search(PATHS, step).group(1), re.search(r'-m "([^"]+)"', step).group(1),
             re.search(PATHS + r"(?:(-n .+?) --dist loadgroup )?-m", step).group(2)))
    assert set(found) == {QUICK_IF, FULL_IF}
    for tier, paths, expressions in ((QUICK_IF, WHOLE, quick_phases()), (FULL_IF, SHARD, FULL_PHASES)):
        assert found[tier] == [(tier, paths, expressions[0], WORKERS),
                               (f"${{{{ !cancelled() && {tier} }}}}", paths, expressions[1], None)], tier


@pytest.mark.parametrize("workflow", ["test.yml", "player.yml"])
def test_the_gate_runs_always_needs_each_other_job_and_fails_on_a_bad_result(workflow: str) -> None:
    check_gate((WORKFLOWS / workflow).read_text(encoding="utf-8"))


def test_a_pull_request_into_the_product_branch_runs_the_quick_set_of_agents_md() -> None:
    check_quick_tier((WORKFLOWS / "test.yml").read_text(encoding="utf-8"))


def test_each_test_file_is_in_one_shard() -> None:
    check_shards((WORKFLOWS / "test.yml").read_text(encoding="utf-8"))


# Each broken copy of test.yml must fail its check, so that a broken gate or quick tier cannot pass.
BROKEN = [
    (check_gate, "        run: exit 1", "        run: exit 0"),
    (check_gate, "    if: ${{ always() }}", "    if: ${{ !cancelled() }}"),
    (check_gate, "if: ${{ needs.backend-tests.result != 'success' }}",
     "if: ${{ contains(needs.*.result, 'failure') || contains(needs.*.result, 'cancelled') }}"),  # before ADR-CCQ2
    (check_gate, "needs.backend-tests.result != 'success' }}",
     "needs.backend-tests.result != 'success' && needs.backend-tests.result != 'skipped' }}"),
    (check_gate, "needs.backend-tests.result != 'success' }}", "!needs.backend-tests.result == 'success' }}"),
    (check_gate, "needs.backend-tests.result != 'success' }}", "needs.backend-tests.result == 'failure' }}"),
    (check_gate, "    timeout-minutes: 5\n", "    timeout-minutes: 5\n    continue-on-error: true\n"),
    (check_gate, "        run: exit 1", "        continue-on-error: true\n        run: exit 1"),
    (check_gate, "    permissions:\n      actions: read\n", ""),
    (check_gate, "          echo \"$NEEDS\"\n", ""),
    (check_gate, "          GH_TOKEN: ${{ github.token }}\n", ""),
    (check_gate, "/attempts/$GITHUB_RUN_ATTEMPT/jobs", "/jobs"),
    (check_gate, 'select(.name != "Tests gate")', 'select(.name != "gate")'),
    (check_gate, "          if grep -v -E '^(success|skipped) ' <<< \"$legs\"; then exit 1; fi\n", ""),
    (check_gate, "      - name: Show each result, and fail when a leg did not succeed\n",
     "      - name: Show each result, and fail when a leg did not succeed\n        if: ${{ failure() }}\n"),
    (check_gate, "needs: [backend-tests]", "needs: []"),
    (check_quick_tier, "not real_data and (camera_hardware", "(camera_hardware"),
    (check_quick_tier, "not sample_data and not capture_timing and not camera_hardware", "not sample_data and not capture_timing"),
    (check_quick_tier, f"pytest {SHARD} -m \"not pace and not capture_local", f"pytest {SHARD} -n 4 --dist loadgroup -m \"not pace and not capture_local"),
    (check_quick_tier, f"pytest {SHARD} -m \"not pace and not capture_local", "pytest skellycam/tests/ -m \"not pace and not capture_local"),
    (check_shards, "skellycam/tests/capture skellycam/tests/preview", "skellycam/tests/capture"),
    (check_shards, " --ignore=skellycam/tests/preview", ""),
    (check_shards, "if: matrix.shard == 'rest'\n", "if: matrix.shard == 'capture'\n"),
    (check_shards, f'pytest {SHARD} -m "pace', 'pytest skellycam/tests/ -m "pace'),
    (check_shards, '"certify", "capture", "rest"]', '"certify", "rest"]'),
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
