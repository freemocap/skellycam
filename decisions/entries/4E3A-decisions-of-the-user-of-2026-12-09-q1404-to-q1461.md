# 4E3A — Decisions of the user of 2026-12-09: Q1404 to Q1461

**Status:** accepted, 2026-12-09 (user; commit to dom/user-answers-1209). It stays accepted: rules 4 to 8 and 12
have no absorb document in this repository yet. They are later work of a certify lane, a design round, a cleanup
lane and a lane after the push. The kit text states rule 3: since kit 3849f96, the block `sources` of `AGENTS.md`
applies its `research/` rules only when the repository has a `research/` module.

## Decision

The supervisor asked numbered questions on 2026-12-09. Each question had a recommendation. "agree" or "yes" accepted
it. This entry records the answers that no other entry records. The answers of the user, word for word:
"Q1404-1406 agree, lights are on"; "Q1416 agree"; "Q1418 agree / [...] / Q1420 agree / Q1421 agree";
"Q1422-1423 agree"; "Q1432 skellycam is only going to run it's own certify process when installed stand-alone. If it
is installed as part of freemocap, freemocap will run the certify tests"; "Q1460 is this an audit of certify tests
against section 5.6 of the skellycertify contract? Otherwise Q1456-Q1460 agree" (the supervisor answered yes: an
audit of the certify checks against sections 5.6 and 5.8 of the contract); "Q1451 - Q1455 agree"; "Q1461 yes";
"Q1462 yes".

The rules:

1. **Q1404.** [ADR-3SRX](3SRX-choices-of-the-kit-sync-pilot.md) is accepted. No rule of this repository was lost:
   items 5 and 6 of 3SRX keep the two wordings in another form.
2. **Q1405.** Item 13 of [ADR-FC1C](FC1C-choices-of-the-spec-integration.md) is accepted as built:
   `<label>:time-gaps` judges where the source gives no sequence number, and its limit is "not calibrated". On
   Windows it is the check that judges today. Certify hardware runs on real cameras calibrate the limit.
   [`specs/certify.md`](../../specs/certify.md) 3.6.14 and 10.2 state this. FC1C stays proposed for its other items.
3. **Q1416.** skellycam gets no `research/` module log. The kit text of the block `sources` must allow a repository
   with no `research/` module. The kit session makes that change. Until then the block `sources` of `AGENTS.md`
   still names `research/` as a module.
4. **Q1421.** The certify auto focus check of Q1419 ([ADR-GXE9](GXE9-decisions-of-the-user-auto-focus-stays-on-at-the-open-q1418-to-q1420.md)
   rule 7) is a separate lane. It starts after the format 1.11.0 lane is merged, and it comes before the push for the
   end-to-end test of the user.
5. **Q1422, Q1423.** The certify `full` auto focus check:
   - It passes when it could measure. The report holds the flag of the model (for example `focus_read_true: false`)
     and both sharpness numbers. A camera whose image blurs does not make the `full` run fail.
   - A camera that reports auto focus off as found gets no write. The check is `not-run` with the reason "auto focus
     off as found". The check never switches auto focus on.
6. **Q1432.** skellycam runs its own certify process only when it is installed stand-alone. When it is installed
   as part of FreeMoCap, FreeMoCap runs the certify tests. How a skellycam report gets `tree_check` from its host
   stays open for a design round. The user did not decide the time of that work.
7. **Q1452.** A cleanup lane deletes the side-bar panel and tree view files that nothing mounts, after the push.
8. **Q1460.** The fixes of the audit of the certify checks against sections 5.6 and 5.8 of the skellycertify
   contract go to one certify lane after the push. Three fixes change check levels that the user decided in Q879.
   Each of these three goes to the user alone first. The audit table stays local, in the research folder.
9. **Q1459.** The supervisor asks the contract session to state the name `Camera vvvv:pppp` for a firmware text
   that is unreadable or empty after the filter. The supervisor sent this request on 2026-12-09.
10. **Q1455.** [ADR-TTE0](TTE0-entry-files-of-the-player-module.md) is accepted.
11. **Q1461.** [ADR-QZE9](QZE9-choices-of-the-worktree-clean-up-rules.md) is accepted.
12. **Q1462.** skellycam gets one public, named call that writes a camera MKV in the recording format with its
    timing CSV. The public API spec ([`specs/host-api.md`](../../specs/host-api.md)) states the call first.
    FreeMoCap then imports only that call. The three internal names `MkvFile`, `sidecar` and `folder_files` of
    `skellycam.core.take_recorder` stay free to change. Today the annotated-video writer of FreeMoCap imports them.
    The build comes after the push: the spec and the tests first, then the code.

One-off words, no rule: Q1406, Q1408, Q1412, Q1441 and Q1456 (hardware runs, the replug and "lights on"), Q1411
(the deletion of a backup folder of old-name files), and Q1414 (the skellycertify session commits the skellycam row
of its section 9, updated to the latest format).

Not decided here: Q1417 got no answer. The words of the user in ADR-GXE9 took its place: the focus setting goes into
a calibration process. Q1431 was a question back from the user. Q1432 replaced it. Q1442 was replaced by Q1444 to
Q1449 ([ADR-KMJ3](KMJ3-player-module-for-freemocap-q1443-to-q1450.md)).

## Reason

These are the answers of the user.

## Evidence

The question of Q1416, word for word: "**A `research/` module log**: the newer kit text says that `research/` is a
module with its own decision log. A new module log needs your approval. The research of skellycam is local only and
is not in this repository." The recommendation: "Yes to no module log: skellycam has no tracked `research/` folder,
so the kit check skips that folder (the kit pull lane already set this in `kit.toml`), and I tell the kit session
that the kit text must allow a repository without one." `kit.toml` has `skipped_folders = ["plans", "research"]` in
`[check_references]`.

The question of Q1462, word for word: "skellycam gets one public, named call for "write a camera MKV in the recording
format with its timing CSV", written into the public API spec first. FreeMoCap then imports only that, and the three
internal names stay free to change. Build it after the push, spec and tests first. Agree?" The three internal names
are `MkvFile`, `sidecar` and `folder_files` of `skellycam.core.take_recorder`.

## Open work

[open-work.md](../open-work.md)
