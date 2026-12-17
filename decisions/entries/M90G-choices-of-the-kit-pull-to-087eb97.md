# M90G — Choices of the kit pull to 087eb97

**Status:** done, 2026-12-09 (commit to dom/answers-q1462; each item is a complete action of the pull, `kit.toml` holds the value of item 4, and [ADR-YA3T](YA3T-choices-of-the-kit-pull-to-d2c1daf.md) took a newer kit; was accepted, 2026-12-09 (user, Q1464 of [ADR-YJB5](YJB5-decisions-of-the-user-of-2026-12-09-q1464-to-q1467-and-q1472-to-q1474.md)); was proposed, 2026-12-09 (agent; waits for the user)).

## Decision

An agent took the kit at commit 087eb97 with `tools/kit_sync.py pull`. The kit text agrees with
[ADR-X1T8](X1T8-two-way-kit-sync-adoption.md). The agent made these choices. Each one waits for the
user.

1. **The commit.** The pull is pinned to 087eb97. It is 4d908c7, which merged the proposal of
   [ADR-93K1](93K1-decision-of-the-user-on-the-place-of-t-prv-25.md), and one more commit that changes only the open
   work of the kit. The pull clears `[kit.pending]`.
2. **The markers.** The block `AGENTS.md#sources` starts empty at the end of section 5, after the
   block `decision-log`, as the kit README tells.
3. **`--replace CITATIONS.md`.** Each rule of the local `CITATIONS.md` is also in the kit text: the
   fields, the key next to its claim, the limits of a review, no invented author or date, `urldate`
   is the date of the reading. Only its old test command is gone.
4. **`[check_references]`.** `skipped_folders = ["plans", "research"]`, the example of the kit.
5. **The old test.** `tools/tests/test_references.py` is deleted. It has the module name of the
   kit file `tools/test_references.py`, so `tools/tests/test_references_repo.py` imported the wrong
   file. The kit tests check each rule of the old test.
6. **`references.bib`.** Each key, title, `urldate` and `claim` stays. The type `online` becomes
   `misc` for the three SDK headers and `manual` for the Linux ABI document. `author` is the name
   that the source states: "Microsoft Corporation" (the copyright line of the two Windows headers),
   "Apple Inc." (the copyright line of the macOS header) and "The kernel development community"
   (`author` of `Documentation/conf.py` of Linux). `review` is `excerpt`, because each reading
   covered a part of a file. The old review text moves to `note` with no change. Each URL pins the
   last commit that changed its file on or before 2026-11-10, from the public commit list of the
   cited repository. At that commit, the agent read the cited lines again.
7. **`SECRET_SCAN_BRANCHES`.** The value is deleted from `[values]`. The kit `secrets.yml` now
   scans each pull request with no branch filter, so no unit uses the value.
8. **Repository text.** Section 1 of `AGENTS.md` names `check_references.py`, and section 3 adds
   the citations to the list of the doc checks. One open-work sentence that this pull finished is
   deleted.

## Reason

Each choice keeps the rules of this repository and takes the kit text with no change.

## Consequences

- The kit check `test_each_marker_names_an_entry_that_its_file_can_cite_and_closes_on_its_line`
  failed on line 27 of `skellycam/core/camera_group/camera_start_failure.py`. The XPath text
  `[@SystemTime>=...]` had the form of a citation marker. The agent did not change the product code
  or the kit check. Kit commit `cb6f6f8` repaired the check, and the pull of
  [ADR-TGD0](TGD0-choices-of-the-format-1-11-0-lane.md) takes it.
- This repository has no `research/` module. The block `sources` says that it is a module with a
  log. A new module log needs the approval of the user (section 5 of `AGENTS.md`).

## Open work

See [open-work.md](../open-work.md).
