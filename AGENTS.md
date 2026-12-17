# Repository Instructions

<!-- kit:writing-rules -->
All new and changed documentation must use ASD-STE100 Simplified Technical English.
This rule applies to `AGENTS.md`, skills, decision entries and templates.
Use short sentences. Use active voice. Use one instruction per sentence.
Use "must" for a requirement.
Keep technical names, field names, values, formulas, code and YAML unchanged.
<!-- /kit -->

## 1. Purpose

SkellyCam captures synchronized frames from two or more USB cameras, records them, and streams them.
It is the camera backend of FreeMoCap, and it is also usable alone. Its main parts are the Python
package in `skellycam/`, the Electron UI in `skellycam-ui/` and the docs site in `skellycam-docs/`.
This repository has no module log. `skellycam-ui/` and `skellycam-docs/` have no `AGENTS.md`.
skellytracker and skellyfileformat use the same decision-log rules. Each keeps its own
copy ([ADR-2S1P](decisions/entries/2S1P-bootstrap-answers-with-binding-specs.md) items 5 and 8).

| Path | Role |
|---|---|
| `AGENTS.md` | The root instructions file for coding agents |
| `CLAUDE.md` | A local file. Git does not track it, because `.gitignore` ignores it. If you want one, put only `@AGENTS.md` in it ([ADR-XT31](decisions/entries/XT31-kit-adoption-choices-camera-media-check-and-fills.md)). |
| `decisions/` | Decision log ([`README.md`](decisions/README.md)) and its open work ([`open-work.md`](decisions/open-work.md)) |
| `specs/` | The specifications. An accepted decision entry links each one. |
| `tools/` | The doc checks: `check_decision_log.py`, `check_links.py`, `check_private_data.py`, `check_camera_media.py`, `check_line_ends.py`, `check_other_systems.py`, `check_spec_counts.py` and `check_references.py`, and the kit sync `kit_sync.py`. The build tool `build_info.py` writes the build file of the certify report at each build. The test selector `select_tests.py` prints the tests of a change. Their tests are in `tools/tests/`. |
| `kit.toml` | The values of this repository for the tools, and the kit commit that it took ([section 4](#4-project-rules)) |
| `certify-tree-rule.toml` | The tree rule of certify: the paths whose change does not make the source tree modified. The `[shared]` block comes from the kit. `[repo]` holds the values of this repository ([specs/certify.md](specs/certify.md) 3.5.16). |
| `certify-tree-rule-cases.toml` | The shared cases of the tree rule. T-CERT-186 runs each case ([specs/certify.md](specs/certify.md) 3.5.16). |
| `plans/` | A local working folder. Git ignores it. |
| `.claude/skills/` | The skills ([section 2](#2-skills)). Git tracks this folder and `.claude/settings.json`, and ignores the rest of `.claude/` ([ADR-0001](decisions/entries/0001-decision-log-agents-md-and-private-data.md)). |
| `.githooks/` | The git hooks of a worktree that adopts these rules ([section 3](#3-install-and-test)) |
| `skellycam/` | The Python package and its tests in `skellycam/tests/` |
| `skellycam-ui/` | The Electron and React UI |
| `skellycam-docs/` | The Docusaurus docs site |

## 2. Skills

<!-- kit:skills -->
Load the skill that matches the task.
If your agent does not support skills, read the file `.claude/skills/<skill>/SKILL.md`.
The rules in this file also apply.
<!-- /kit -->

| Skill | Use it to |
|---|---|
| [`commit-files`](.claude/skills/commit-files/SKILL.md) | Make a commit, or add a recording, a camera frame, an image or another large file |
| [`change-decision-log`](.claude/skills/change-decision-log/SKILL.md) | Add a decision entry, change a status, absorb or supersede an entry, or move a row of a log |
| [`kit-or-local`](.claude/skills/kit-or-local/SKILL.md) | Change a text of the kit or of the certify contract, or decide whether a rule stays local or goes to the kit as a request |
| [`lanes-and-worktrees`](.claude/skills/lanes-and-worktrees/SKILL.md) | Give work to lanes or sub-agents, review or merge it, or make or remove a worktree |
| [`verify-on-other-systems`](.claude/skills/verify-on-other-systems/SKILL.md) | Get a fact from another system: another OS, or hardware that the system that you work on does not have |
| [`supervise-lanes`](.claude/skills/supervise-lanes/SKILL.md) | Supervise lanes: start, test, review and merge them, and push the product branch |
| [`ui-style-system`](.agents/skills/ui-style-system/SKILL.md) | Add or change a screen, a component, a CSS file, a colour, an icon, a dialog or a tooltip, or fix a finding of the UI style check |

### Way of work

This repository works in lanes ([`lanes-and-worktrees`](.claude/skills/lanes-and-worktrees/SKILL.md)).
The permanent worktrees are the main folder `skellycam`, the integration worktree `../skellycam-int` and the
research worktree `../skellycam-research`.
Camera-safety work can damage hardware or data: the open, the read or the close of a camera, the detection, the
capture, the recording and the frame ring.

## 3. Install and Test

Run `uv sync`.
Then run these two commands once in each worktree of this branch ([section 8](#8-private-data)):

```sh
git config extensions.worktreeConfig true
git config --worktree core.hooksPath .githooks
```

Do not run `uv run pre-commit install`. The worktrees of this clone share one `.git/hooks` folder,
and a branch without `.pre-commit-config.yaml` would then fail each commit.
The hooks in `.githooks/` run the pre-commit hooks, the commit-msg hook and the pre-push hook of
`.pre-commit-config.yaml`. Other worktrees keep their own hooks.
Use `uv run` for project commands.
Do not depend on an activated virtual environment.

Run `uv run pytest tools/tests` to run only the doc checks.
The doc checks test the decision log, the relative links, the private-data rule, the camera-media
rule, the line ends, the other-systems rule, the counts of `specs/windows-capture.md`, the citations
and the kit text.
Report each new test failure to the user.
Fix the failures of one root cause in one PR.

### When to run

A change must run the tests of each row that its files match
([ADR-SE6K](decisions/entries/SE6K-when-to-run-table-in-agents-md.md)).
Each change also runs `uv run pytest tools/tests`. The quick set includes it.
The tests of each row must pass.
The development machine runs the tests of a change. CI runs the full set: it has many machines, and each shard of
`test.yml` has its own ([ADR-JV30](decisions/entries/JV30-ci-shards-and-no-full-local-run-before-a-push.md)).

- **Before a push**, each lane has run the tests of its change. The supervisor makes no extra test run on the merged
  head. Thus, in this repository, the lines of the skill `lanes-and-worktrees` "Before a push, run the full test set
  once on the final merged head", "runs the tests on the merged head" and "Only merges and the test runs on the merged
  head happen in it" ask for no test run, and in "the merged head is green" "green" means that the tests of the lane
  passed and its review is clean
  ([ADR-P26C](decisions/entries/P26C-the-tests-before-a-push-and-the-watch-of-the-push-ci.md)).
- **After a push**, go on with the work, and watch the CI run of the push to the end. A red CI run stops each later
  push until a fix is green ([ADR-P26C](decisions/entries/P26C-the-tests-before-a-push-and-the-watch-of-the-push-ci.md)).
  A new push cancels a test run of CI that has not ended. This is allowed: the new run tests the newer head.
- **Before a pull request into upstream or a release**, the CI runs of the head must pass. Also run the local set,
  and start `test.yml` by hand: that run adds macOS and the `pace` tests.

The local set holds the tests that no push runs in CI. It runs in one process:
`uv run pytest -m "pace or capture_local or sample_data"`. For the camera tests, run
`uv run pytest -m camera_hardware` with `SKELLYCAM_HARDWARE=1`.

The full run and the local set take the test lock of the machine alone. A run of a test with a marker that the quick set
leaves out, or with the marker `alone`, also takes it alone. Each phase of the quick set takes it alone.
After a trial of phase 1 of the quick set beside other runs, phase 1 can share the lock again
([ADR-QEB4](decisions/entries/QEB4-two-phase-test-runs-with-pytest-xdist.md) item 6).
A run with `SKELLYCAM_BENCH=1` or `SKELLYCAM_HARDWARE=1` also takes it alone.
A run of tests with none of these markers can share the lock
with two other such runs (skill [`supervise-lanes`](.claude/skills/supervise-lanes/SKILL.md#test-runs)).

| Changed files | Tests to run |
|---|---|
| Only docs, `decisions/`, `specs/` or `tools/` | `uv run pytest tools/tests skellycam/tests/preview/test_interface_note.py skellycam/tests/certify/test_source_tree.py skellycam/tests/certify/test_certify_check_list.py skellycam/tests/preview/test_old_format_deleted.py skellycam/tests/frame_ring/test_camera_process.py::test_t_ring_32_old_code_gone`. These product tests read `specs/` or `skellycam-docs/`. |
| `skellycam-ui/**` | In `skellycam-ui/`: `npm run test:cameras`, `npm run test:player:unit`, `npm run test:recording-shutdown`, `npm run test:certify` and `npm run test:player:browser`. They can run at the same time. The type checks `npx tsc --noEmit` and `npx tsc -p tsconfig.tests.json --noEmit`. Then `uv run pytest skellycam/tests/preview/test_camera_message_fixture.py skellycam/tests/preview/test_old_format_deleted.py` (under 1 s). |
| `skellycam/__init__.py`, `skellycam/api/**`, `skellycam/core/**`, `skellycam/utilities/**`, `pyproject.toml`, `uv.lock`, `skellycam/tests/preview/**`, `skellycam/tests/capture/fake_source.py`, `skellycam/tests/capture_timings/summary_fixture.json` | The other rows that match, and `npm run test:player:unit` and `npm run test:player:browser`. The browser suite starts `uv run python -m skellycam.tests.preview.ui_server`. |
| Only test files | `uv run pytest <changed test files>`, with no marker filter |
| A `conftest.py`, `skellycam/tests/mocks/**`, a shared test helper, `pyproject.toml` or `uv.lock` | The quick set. For `pyproject.toml` or `uv.lock`, also the two UI suites of the row above. |
| Python product code | The quick set, and `uv run pytest <test files of the changed code>` with no marker filter |
| Each other file, for example `.github/workflows/**`, `certify-tree-rule*.toml`, `kit.toml` or another root file | The quick set |

A file of the first row or of the row "Only test files" in a change with other files adds the commands of its row.
It does not match the row "Each other file"
([ADR-SV00](decisions/entries/SV00-decision-of-the-user-on-docs-files-in-a-mixed-change.md),
[ADR-Y1NP](decisions/entries/Y1NP-choices-of-the-test-selector-tool.md)).

The quick set is
`uv run pytest -m "not pace and not capture_timing and not capture_local and not ring_slow and not recorder_slow and not certify_slow and not sample_data and not real_data"`.

Run the quick set and the full run in two phases, one after the other
([ADR-QEB4](decisions/entries/QEB4-two-phase-test-runs-with-pytest-xdist.md)).
Phase 2 runs the tests with the marker `pace`, `capture_timing`, `capture_local`, `camera_hardware`,
`recorder_bench` or `alone` in one process. Thus a run with `SKELLYCAM_HARDWARE=1` opens the cameras from one
process only.
Set `SKELLYCAM_HARDWARE=1` only for phase 2. A phase-1 worker with it set can end its process at the end of the
session (`skellycam/tests/capture/conftest.py`).
Phase 1 runs each other test on 4 workers of `pytest-xdist`.
Give `alone` to a test that measures real time with a tight bound, holds a no-trip window, or shares one run
(`one_run`) with a `pace` test. Write the reason after the marker in the comment `# Q1584: <reason>`.
A test that fails only in phase 1 of CI gets `alone`, not a looser bound (Q912). When a fault of the product
causes the failure, fix the product, and the test stays in phase 1
([ADR-766Q](decisions/entries/766Q-two-phase-test-steps-in-ci.md)).
Run phase 2 also when phase 1 fails.

- Phase 1 of the quick set: `uv run pytest -n 4 --dist loadgroup -m "not pace and not capture_timing and not capture_local and not ring_slow and not recorder_slow and not certify_slow and not sample_data and not real_data and not camera_hardware and not recorder_bench and not alone"`
- Phase 2 of the quick set: `uv run pytest -m "not pace and not capture_timing and not capture_local and not ring_slow and not recorder_slow and not certify_slow and not sample_data and not real_data and (camera_hardware or recorder_bench or alone)"`
- Phase 1 of the full run: `uv run pytest -n 4 --dist loadgroup -m "not pace and not capture_timing and not capture_local and not camera_hardware and not recorder_bench and not alone"`
- Phase 2 of the full run: `uv run pytest -m "pace or capture_timing or capture_local or camera_hardware or recorder_bench or alone"`

`uv run python tools/select_tests.py` prints the rows that a change matches and their commands.

### Test layout

A folder tells what a test needs installed and what the test is about. A marker tells under what
condition a test runs. Do not make a folder for a condition
([ADR-AT2R](decisions/entries/AT2R-decision-of-the-user-on-the-test-layout-q994.md)).

The top folder tells what a test needs installed:

| Folder | What the test needs |
|---|---|
| `skellycam/tests/` | The product, installed with `uv sync` |
| `skellycam-ui/` | Node and the npm packages of `skellycam-ui/package.json` |
| `tools/tests/` | Only pytest, from the dev group of `pyproject.toml`. No file in `tools/` imports the product. `tools/tests/test_tools_import_no_product.py` checks this. |

Below a top folder, each folder holds the tests of one subject. The subject is the subject of the
spec that owns the tests. One subject can have more than one spec
([ADR-PJH3](decisions/entries/PJH3-choices-of-the-test-layout-rule-lane.md)). For example,
`skellycam/tests/capture/` holds the tests of `specs/windows-capture.md`, `specs/unix-capture.md`
and `specs/camera-requests.md`.

In `skellycam-ui/`, a test file is in a folder `tests/unit/` (the Node test runner) or
`tests/browser/` (Playwright).

Support folders hold helpers, not a subject: `tests/bench/`, `tests/harness/` and `tests/fixtures/` in
`skellycam-ui/`, and `skellycam/tests/mocks/`; the files directly in `skellycam/tests/` (`conftest.py`,
`pace.py`, `skip_guard.py`, `old_video_writer.py`, `test_pace_marker.py`) serve the whole suite.
`skellycam/tests/reference_recordings/` is not a support folder: it is the subject folder of the spec of its reader
([ADR-C8DD](decisions/entries/C8DD-decisions-of-the-user-on-the-test-layout-moves.md)).

A marker gives the condition under which a test runs, for example `pace`, `capture_timing`,
`capture_local`, `camera_hardware`, `ring_slow` or `recorder_slow`. The list `markers` in
`[tool.pytest.ini_options]` of `pyproject.toml` gives each marker and its condition.

<!-- kit:tests -->
### Tests

A test never sends a request to the port of a real service on the machine.
A test harness blocks each network request by default.
It allows only a server that the test started on a port that the system chose.
A blocked request fails the test.
<!-- /kit -->

## 4. Project Rules

Pin each Python package, npm package, git revision, CI action and toolchain to one exact version.
Use `==` for Python. Do not use a version range.
Pin a CI action to its full commit SHA.
Python is `==3.13.18` (`pyproject.toml`).
Do not change code that your task does not need.
SkellyCam must stay usable alone. No file in `skellycam/`, also a test, imports `freemocap`, `skellytracker` or
`skellyforge` (Q1104, [ADR-3M79](decisions/entries/3M79-decisions-of-the-user-on-the-upstream-development-merge.md)).
`tools/tests/test_product_imports_no_other_app.py` checks this rule.

### UI style

The UI uses one style system: the tokens in `skellycam-ui/packages/style/styles/color.css`, the shared
components in `skellycam-ui/packages/style/components`, and one type scale and corner scale.
SkellyCam holds the source of the shared style in the package `@skellycam/style`
(`skellycam-ui/packages/style`). FreeMoCap imports it
([ADR-8YD2](decisions/entries/8YD2-decisions-of-the-user-on-the-shared-packages.md)).
Load the skill [`ui-style-system`](.agents/skills/ui-style-system/SKILL.md) before you change the UI.
Use a shared component or class when one does the job. When it does not, extend it. Do not make a
new variant in a screen.
Do not write a literal colour, a ramp token, a z-index number or a size off the scale outside the
token files.
`tools/check_ui_style.py` checks these rules. The pre-commit hook runs it on the files of the
commit, CI runs it on each file, and an agent hook (`tools/ui_style_hook.py`, in
`.claude/settings.json` for Claude Code) runs it after each UI edit. A file fails when it has more
findings than the baseline `skellycam-ui/ui-style-baseline.json`. Do not raise the baseline without
the agreement of the user and a decision entry.
The UI rules of [`skellycam-ui/AGENTS.md`](skellycam-ui/AGENTS.md) name the parts.
This text is staged as the kit unit "UI style" and moves into a kit block when the kit takes it.

### Certify screens

SkellyCam holds the source of the certify server code `skellycam/certify_app/` and of the package
`@skellycam/certify` in `skellycam-ui/packages/certify/`. FreeMoCap imports them
([specs/shared-packages.md](specs/shared-packages.md) 5.4 and 5.5).
SkellyCam gives its own values in `skellycam/certify_values.py` ([specs/certify.md](specs/certify.md) 22).

<!-- kit:kit-text -->
Some text of this repository comes from the agents and ADR kit of freemocap/project. This is each
file and each block that `kit.toml` lists in `[kit.hashes]`. A block is the text between the lines
`<!-- kit:<name> -->` and `<!-- /kit -->`. Do not delete the marker lines.
`uv run pytest tools/tests` runs `tools/kit_sync.py check`. It fails when such a text is not the
kit text.
To change such a text, add a decision entry, change the text, and run
`uv run python tools/kit_sync.py propose`. It writes the change into the kit checkout in
`../project`. The kit change then needs its own PR to freemocap/project. Its commit subject cites
the entry of this repository.
To take a newer kit, run `uv run python tools/kit_sync.py pull`. Put the kit commit in the body of
the commit that takes it.
<!-- /kit -->

<!-- kit:line-ends -->
Each text file uses LF line ends, on each system. The kit block of `.gitattributes` makes git
write LF, also when `core.autocrlf` is set. Do not change that block.
`tools/check_line_ends.py` fails a commit and CI when the index holds a CRLF line end.
To repair the index, run `git add --renormalize .` and commit the result by itself.
<!-- /kit -->

### Other systems only through certify

<!-- kit:other-systems -->
You can test only on the system that you work on. You can reach each other system only through the
self-test of the project and its report. Another system is another OS, or hardware that the system
that you work on does not have.
When you cannot verify a fact on the system that you work on, do not write a script or a manual
step for a person to run on another system. Add a check to the self-test.
Sections 5.5 and 5.6 of `report-format.md` of the skellycertify repository tell how to add a check,
when a check can exist, and its level.
Mark the fact "not verified" until a report gives its result.
The one exception is a CI runner with no device. It can still run the checks that need no device.
Load the skill [`verify-on-other-systems`](.claude/skills/verify-on-other-systems/SKILL.md) for
this work.
<!-- /kit -->

The self-test is `skellycam.certify(level)` ([specs/certify.md](specs/certify.md)). Mark a fact not
verified with `[NV]`.
The pre-commit hook runs `tools/check_other_systems.py` on the files that the commit adds, and
`uv run pytest tools/tests` and CI run it on each tracked file. It gives the same result on each
system. It refuses a script outside the product code that names or guards for any system, unless
one of its first 5 lines is the comment `script-purpose: <kind> ...`. The kinds are
`certify-check <name>`, `local-study (<what>)`, `tool (<what>)` and `ci (<workflow>)` (see its
docstring). `<name>` must match a check name of the list `specs/certify-checks.yaml`
([specs/certify.md](specs/certify.md) 3.1). If the check is not in the list, add it to the spec and
the list first (see the skill). The result of a `local-study` is a fact about the system
of its author only. Mark it not verified for each other system.
The rule, the skill and the check come from
[ADR-VV4Q](decisions/entries/VV4Q-other-systems-only-through-certify.md),
[ADR-K3BX](decisions/entries/K3BX-certify-check-names-must-be-in-the-certify-spec.md),
[ADR-C307](decisions/entries/C307-script-purpose-field-and-check-names-of-the-certify-spec.md) and
[ADR-K9B7](decisions/entries/K9B7-design-of-the-other-systems-rule-skill-and-check.md).

## 5. Decision Log

<!-- kit:decision-log -->
Read [`decisions/README.md`](decisions/README.md) and
[`open-work.md`](decisions/open-work.md) before you change the code, the CI or these instructions.
For a task in a module with a log, also read the `decisions/README.md` and the
`decisions/open-work.md` of that module. The `AGENTS.md` of the module links to its log.
An entry goes in the log of a module only when each file that its Decision section names or
changes is in that module.
All other entries go in the root log, also each case that you cannot decide.
A new module log needs the approval of the user. The PR that adds it also adds its folder to
`module_logs` in the table `[check_decision_log]` of `kit.toml`.
Each log has a `README.md` with an Active table, a Proposed table and `## Open work`, an
`evidence.md` with the Evidence table, a `historical.md`, an `open-work.md` and its entry files in
`entries/`. The Rules and `template.md` are only in the root log.
All logs have one ID space. Do not add a module name to an ID.
When the scope of a module entry grows to more than one module, a new root entry supersedes it.
A tool is code that a test, a hook, a CI job, a skill or a workflow step runs, or code that writes a
tracked file. It is in the root `tools/`, also when only one module uses it. The one exception is a
tool that imports the product: it is in the product package. A tool has tests.
No file in `tools/` imports the product, also in a repo that skips `doc-checks.yml`.
The doc checks in CI install only the dev group.
`tools/tests/test_tools_import_no_product.py` checks this rule.
A script made the evidence for an entry or did its one-off job, and the entry names it. It is in
`scripts/` of the log that holds the entry. Its own tests, if any, are in `scripts/tests/`.
A script does not change after its entry is decided. When a step starts to run it, move it to
`tools/`, or to the product package when it imports the product, and add a test.
The [Rules](decisions/README.md#rules) of the index give the rules for reading a log.
Before you add or change an entry, a status or a row of a table, load the skill
[`change-decision-log`](.claude/skills/change-decision-log/SKILL.md). It gives the allowed edits, the status changes and
the other rules for a change that no tool checks. `tools/check_decision_log.py` checks the tables, the IDs and the
limits.
Add one entry for each new decision or measurement.
Get its ID from `uv run python tools/check_decision_log.py --new`.
End each commit subject that adds or changes an entry with `(ADR-<ID>)`.
Cite each entry as a Markdown link with `ADR-<ID>` as the link text, in upper case, for example
[ADR-0001](decisions/entries/0001-decision-log-agents-md-and-private-data.md).
This rule applies to each text that you write: a tracked file, a plan, a PR body and a reply to the
user. In a reply or a plan, the path is relative to the repository root or to the file.
A commit message cannot hold a working link. In the commit body, write `ADR-<ID>` with no link.
Cite an entry of another repository with the repository name and `ADR-<ID>`. Also link it with a
full-SHA permalink when the entry is on the default branch of that repository
(see the [Rules](.claude/skills/change-decision-log/SKILL.md#rules)).
<!-- /kit -->

<!-- kit:sources -->
Cite each source in the form of its kind:

- An external document, for example a paper, a vendor page, a docs page, a README, a licence or a
  model card: a citation marker and an entry in a bibliography file.
  [`CITATIONS.md`](CITATIONS.md) gives the form of a marker and of an entry.
- A measurement: the decision entry that holds it.
- Code: a permalink that pins a full commit SHA.

Keep the evidence of a measurement in this form:

- Track the script that made the measurement in `scripts/` of the log of its entry, in the commit
  of the entry. Remove private data from the script first. Do not decide an entry on a script that
  git does not track.
- Do not track the raw output of a run, for example logs, arrays and dumps. Keep it outside git.
  Delete it when the entry is decided.
- Write the numbers that the entry uses in the entry, or in a file in `evidence/` of its log. Give
  the tool and its version, the command, the number of runs and the spread.
- When a run cannot be made again, for example because the hardware or the data is gone, say so in
  the entry. Then a small summary file in `evidence/` replaces a new run.
- Do not change a decided entry that says that its script was not kept. Before a new decision uses
  its numbers, make the run again with a tracked script, in a new entry.

`references.bib` in the repository root and each decision log outside `research/` hold only the
source of a published or decided thing.
When the repository has a `research/` module, these rules also apply:

- Research-only work goes in `research/`: its note, and its sources in `research/references.bib`.
- Only a file under `research/` cites an entry of `research/references.bib`.
- A key is in one of the two bibliography files only.
- When the work of a research note is decided, move its sources to `references.bib` in the commit
  of the decision entry. Keep each key.
- `research/` is a module. Its `AGENTS.md` gives the rules of a research note. Its decision log is
  in `research/decisions/`.

`uv run pytest tools/tests` checks the markers and the bibliography files.
<!-- /kit -->

### Lists of the open-work move-out

The move-out rule of the skill [`change-decision-log`](.claude/skills/change-decision-log/SKILL.md#rules) moves
an item to a list of the spec that owns it. A list is a section of that spec whose heading names its kind: not
built, not verified (or unverified) or weak points, for example `specs/certify.md` 23.1 to 23.3,
`specs/frame-ring.md` 13 and `specs/preview.md` 12.2 and 12.3. A spec with no such list gets it as a subsection of
a last section "Not built, not verified, weak points", as in `specs/certify.md` 23.

## 6. Git Rules

<!-- kit:plans-folder -->
- `plans/` is a local working folder. Git ignores it. Do not commit it. Do not cite or link to
  `plans/`, or cite the content of a plan
  ([ADR-0001](decisions/entries/0001-decision-log-agents-md-and-private-data.md)).
  <!-- /kit -->
  <!-- kit:push-and-attribution -->
- Do not push to a git remote without the approval of the user. One approval for a PR covers its
  push, its draft PR and its description.
- Ask the user before any other action that is visible outside this machine, for example a PR
  comment, a later change to a PR description, a change of a draft PR to ready, a release or a
  published image. A force-push is a new push. It needs its own approval.
- Do not add AI attribution, for example a `Co-Authored-By:` trailer, to a commit or a PR. This
  rule overrides a default of a tool or a harness that adds attribution.
  <!-- /kit -->
- Open each PR against `development` of upstream (`freemocap/skellycam`)
  ([ADR-EQY4](decisions/entries/EQY4-base-the-work-on-upstream-sfn26-without-rust.md)).
- Put one kind of change in each PR: "code", "docs" and "CI".

## 7. Tool Calls

<!-- kit:tool-calls -->
Before a tool call that needs user permission, write a one-line summary of the call.
The summary must tell what the call does and what it changes.
Write the summary in the message text, not only in the tool description.
<!-- /kit -->

## 8. Private Data

<!-- kit:private-data -->
This repository is public, or it can become public. Git history is permanent
([ADR-0001](decisions/entries/0001-decision-log-agents-md-and-private-data.md)).
Do not write these in a tracked file, a commit message or a PR body:

- a credential, a token, a password or a private key;
- an absolute path in a user folder;
- a hostname or a user name in prose;
- an email address that is not on the allowlist of `tools/check_private_data.py` and `kit.toml`;
- a private URL or a private IP address;
- a raw dump of `env`, `pip list`, `nvidia-smi` or `docker inspect`.

Do not commit a camera recording (video or audio) or a camera frame (a still image or a raw frame
from a camera). These files are large, and they can contain private information. The one exception
is a golden reference file: its path starts with an item of `golden_paths` in the table
`[check_camera_media]` of `kit.toml`. Load the [`commit-files`](.claude/skills/commit-files/SKILL.md)
skill before each commit.

- A screenshot that shows a camera image is a camera frame. A chart, a diagram or a UI screenshot
  that shows no camera image is not a camera frame.
- A results folder can hold summaries, for example JSON, CSV and Markdown files. It must not hold
  the media. Keep large media outside the repository.
- To show a camera frame to the user, give its local path. Do not commit the frame.

- Use paths relative to the repository, for example `../skellyfileformat/spec/`.
- Give a measurement as a summary with its tool and its version.
- A report field or a test fake can contain a hostname.
- Text from `plans/` must obey these rules before it goes into a tracked file.
- To also block a hostname or a user name, put it in `.private-terms` in the repository root. Git
  ignores that file. Do not commit it.
- If you find private data in a tracked file, remove it with a redaction edit. Then tell the user,
  because git history keeps the data. Also revoke a leaked credential.
- The pre-commit hook runs `gitleaks`, `tools/check_private_data.py` and
  `tools/check_camera_media.py` on the files of the commit. CI runs `gitleaks` on each push and PR.
  `uv run pytest tools/tests` and CI run `tools/check_private_data.py` on each file of the
  repository. `.gitleaks.toml` holds the reviewed false positives.
- The commit-msg hook warns about AI attribution. If you are an AI agent and you see
  this warning, tell the user.
- Turn on secret scanning and push protection for a private repository on the day that it becomes
  public.
<!-- /kit -->
