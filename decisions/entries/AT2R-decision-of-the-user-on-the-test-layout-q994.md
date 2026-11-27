# AT2R — Decision of the user on the test layout, Q994

**Status:** absorbed into [`AGENTS.md#test-layout`](../../AGENTS.md#test-layout), 2026-11-27 (commit to
dom/test-layout-rule; was accepted, 2026-11-27 (user, Q994)).

## Decision

The user answered "yes" to Q994. The answer accepts the recommendation of the question.

1. A folder tells what a test needs installed and what the test is about. The top folder tells what the test
   needs installed: `skellycam/tests/` needs the product installed, `skellycam-ui/` needs Node, and
   `tools/tests/` needs only pytest. No file in `tools/` imports the product
   (`tools/tests/test_tools_import_no_product.py` checks this). Below the top folder, each folder holds the tests
   of one subject, and the subject matches the spec that owns the tests.
2. A marker tells under what condition a test runs, for example `pace`, `capture_timing`, `capture_local`,
   `camera_hardware`, `ring_slow` or `recorder_slow`. There is no folder for a condition.
3. Each UI test folder is `tests/unit/` or `tests/browser/`.
4. The rule goes into the instructions of the repository now. No test moves in that change.
5. A later lane, at a quiet moment with no open lanes, only moves files. It changes no test content.
   - It moves the loose test files of `skellycam/tests/` into subject folders, for example `server/`,
     `camera_group/`, `playback/` and `config/`. It first checks the odd files, for example
     `test_hardware_regressions.py` and `test_usb_connection.py`.
   - It renames each UI test folder that is not `tests/unit/` or `tests/browser/`. The question named
     `components/playback/tests`, `store/slices` and `electron/main/services/tests`.
   - The same change updates the test tables of the specs and the path filters of the workflows.

## Reason

The user accepted the recommendation of Q994.

## Open work

See [open-work.md](../open-work.md).
