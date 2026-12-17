# 9H8G — Choices of the standalone certify command

**Status:** absorbed into
[`specs/certify.md#21-the-command-skellycam-certify-9h8g`](../../specs/certify.md#21-the-command-skellycam-certify-9h8g),
2026-12-09 (commit to dom/answers-q1462; Q1351 is complete: the Ctrl-C lane merged first; 21.8 states the open work of Q1352; was accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)); was proposed, 2026-12-08 (agent of the spec lane `dom/certify-cli`; the owner agreed only to the words below)).

## Decision

The words of the owner, 2026-12-08: "yes, standalone skellycam certify command as a lane". The proposal that he
agreed to: "`skellycam certify quick|full` calls the function, prints the progress and writes the report JSON to a
folder." The routes that start a run in the app stay in freemocap (`specs/certify.md` 1 [U]): no route and no UI.

[`specs/certify.md` section 21](../../specs/certify.md#21-the-command-skellycam-certify-9h8g) states the command.
Its tests are T-CERT-236 to T-CERT-247. The choices of the agent:

1. **Form.** `skellycam certify <level> [options]`. `entry_point()` runs the command only when its first argument is
   `certify`. Each other call, also the bare `skellycam`, starts the server as today.
2. **Options.** `--camera <label>` (repeatable, `cameras`), `--opencv-checks`, `--output-folder`, and `--plan` (only
   `certify_plan()`, no camera opened, no file). No option for `recording_folder`, `test_media_dir`, `abandon` or
   `long_take`. An unknown label gives exit code 2, because `certify()` drops it with no error.
3. **Recording folder.** The command gives `recording_folder` the skellycam recordings folder, where standalone
   skellycam records (2.4).
4. **Console.** The plan first (estimate, total, cameras, risks), one line for each step start and each result, a
   clean-up line, then the summary, the evidence line, the count of `fail` rows, the notices and the path of the file.
   A plan with `total` 0 gives no run (contract 2.6, 2.7).
5. **Consent.** `full` asks one question and starts only on the answer `yes` (8.4 [U]). No option skips it.
6. **Questions.** The command asks none of the plan questions. The report has no `answers`.
7. **Ctrl-C.** The first Ctrl-C sets the `cancel` event. The run then does what a cancel does today: it kills the
   session tree, and phase G sets back the controls of each touched camera. A later Ctrl-C does nothing more. There
   is no forced exit, because it skips phase G.
8. **File.** The returned module report, unchanged, as JSON, in `certify_reports/` of the skellycam base folder or in
   `--output-folder`. The name is `certify-report-<yyyymmddThhmmssZ>.json` from `created_utc`. The command never
   replaces a file. When the write fails, the command prints the JSON on stdout.
9. **Exit codes.** 0 no `fail` row; 1 a `fail` row or `cameras-busy`; 2 usage; 3 no file; 4 no consent; 130 Ctrl-C.
10. **Busy cameras.** The command adds no lock. The facts of today are in 21.6.
11. **Build.** One lane: `skellycam/core/certify/command.py`, `skellycam/__main__.py`, one test file. It is not a
    camera-safety lane: it changes no camera process, no stop path and no restore (21.9).

## Reason

The command is the only way to run certify on a system with no FreeMoCap (AGENTS.md section 4). Each choice keeps
the command thin: it maps arguments, prints and writes, and the existing function does the run. The consent follows
the decision of the owner for the full run. The exit codes let a person or a CI job see a failure. The JSON fallback
on stdout keeps a long run when the disk refuses the file.

## Evidence

Code facts: `entry_point()` of `skellycam/__main__.py` reads no argument; `certify()` and `run()` of
`skellycam/core/certify/run.py` write no report file; `_session_child` and `_recheck_child` do not ignore `SIGINT`,
and `managed_worker.py` does. Contract: `report-format.md` 4.1 and 4.2 of skellycertify; its issue form lists
"skellycam (run alone from its clone)" and asks for `certify-report-<time>.md`. freemocap writes that Markdown file
in `freemocap/system/certify/report_file.py` and sends it in `freemocap/system/certify/relay.py`.

## Alternatives rejected

- An HTTP route or a UI page: the owner keeps the routes in freemocap.
- A forced exit at a second Ctrl-C, as the server has: it skips phase G and can leave the controls changed.
- A new lock against a server: 20.5 already gives `camera-in-use` for a camera of another process.

## Answers of the user, 2026-12-08 (Q1351 to Q1354)

The words of the owner: "Q1351-1354 agree". These answers are decided. Items 1 to 11 above stay proposed.

- **Q1351.** The Ctrl-C fix of 21.5 item 4 (the session child and the phase G child ignore `SIGINT` and `SIGBREAK`)
  is its own camera-safety lane, with a design review and mutation runs. It comes first: the command merges only
  after the fix is merged. Both lanes can be built at the same time.
- **Q1352.** The command writes only the JSON file now. A writer of the Markdown report file for the issue form is
  the next small lane.
- **Q1353.** The command sends nothing. skellycam gets no relay client. A person hands the file in through the issue
  form.
- **Q1354.** No new lock against a running server. A camera that a server holds gets `not-run` `camera-in-use`, and
  the run goes on. Only a second certify run is refused.

## Open work

The certify item of [open-work.md](../open-work.md).
