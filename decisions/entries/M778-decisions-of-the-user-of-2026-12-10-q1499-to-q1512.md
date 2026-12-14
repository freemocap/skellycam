# M778 — Decisions of the user of 2026-12-10: Q1499 to Q1512

**Status:** accepted, 2026-12-10 (user; commit to dom/log-q1503). It stays accepted: rules 2 to 4 have no absorb
document on this branch, because another lane does that work. Rule 12 has no absorb document: no spec states the
translation indicator. Rules 1, 6, 7, 9, 10 and 13 are complete or one-off actions, or work that `open-work.md`
states. The specs state rules 5, 8, 11 and 14.

## Decision

The supervisor asked numbered questions on 2026-12-10. "agree" accepted the recommendation of each one.
The answer of the user, word for word: "Q1499 - Q1512 agree, but Q1511 and Q1512 come first, so we can buttuon up
the certify process with freemocap. Stop after that step, as you're going to run out of tokens soon." On
2026-12-14 the user told the supervisor to start the lanes of Q1500 to Q1503, Q1505, Q1506, Q1508 and Q1509:
"Yes, start those 4".

The rules:

1. **Q1499.** The branches `dom/stale-spec-text`, `dom/ui-cleanup-2` and `dom/kit-pull-29cd542` merge into the
   integration branch, with the tests of each. Done on 2026-12-10.
2. **Q1500.** Certify reaps each ended child process on Linux: one line in two places of
   `skellycam/core/certify/run.py`, and a test that each child has an exit code. It is camera-safety code, so a
   design review comes before the build.
3. **Q1501.** The browser suite runs with one worker on Linux CI. This stays when the next CI run is green.
4. **Q1502.** T-CERT-261 allows signal 0, which sends nothing. This change of an existing test is approved.
5. **Q1503.** The entries C8GP and 6NQA are accepted. [`specs/certify.md`](../../specs/certify.md) marks the answers
   Q1477 to Q1479 as decided.
6. **Q1504.** `sharpness_floor` stays at 100. The C930e gets another run of the focus step when the user is at the
   machine, with a page of text or a textured object in front of it.
7. **Q1505.** A lane that only reads studies the four reports and the code for the other fails of the real-camera
   run, and reports the causes. It opens no camera.
8. **Q1506.** In the list of check names, `built` is `true` when the code writes the row, else `false`. Thus
   `built: false` is for each check that the code does not write, also for a check that `details.not_built` does not
   name, for example the 300-frame take and the probes. This replaces item 2 of TGD0.
9. **Q1507.** The "Open folder" icon gets its correct file name in `icons.css`.
10. **Q1508.** `ResizableCameraView.tsx`, the four unused image files and `vite.config.flat.txt` are deleted, and
    the spec sentence that keeps the component is corrected, in the lane of rule 9.
11. **Q1509.** The settings box keeps the fixed size list 640x480, 1280x720 and 1920x1080. This replaces the wording
    of Q1483 in rule 9 of 6KDS and its evidence file, "the sizes the camera lists": an error of the supervisor.
12. **Q1510.** The translation indicator gets no switch. Its badge always shows, as before.
13. **Q1511.** The sections of the move-out stay: section 22 of `specs/certify.md` and 12.3 of `specs/preview.md`.
    Each request to another repository goes to the session of that repository. `open-work.md` gives the state of each
    request that is open.
14. **Q1512.** The reason texts are built with the ASCII `x` in `below-floor`
    ([ADR-22X5](22X5-choices-of-the-reason-texts-lane.md), absorbed). FreeMoCap keeps format 1.12.0 on its fork
    branch, and both packages release together with this build
    ([3.8](../../specs/certify.md#38-format-1120-and-the-reason-texts-u-q1512)).

The rules of [ADR-TGD0](TGD0-choices-of-the-format-1-11-0-lane.md), superseded by this entry, that stay:

- Item 2: [3.1](../../specs/certify.md#31-check-names-a), with rule 8. Item 2 also left a name out of the list when
  the code does not write it and `not_built` does not give it. Rule 8 ends this for a check that is not built, for
  example the 300-frame take. It stays for the examples of item 2: a dropped check (`system:backend`), a group name
  with no condition (`group:take-30`) and a filled-in example. 3.1 states them.
- Item 3: also 3.1.
- Item 4: [3.5.16](../../specs/certify.md#3516-git-in-a-source-checkout-and-the-tree-rule-u).
- Items 5 to 9: [3.7](../../specs/certify.md#37-format-1110-u-q1413-p). ADR-ZP56 built the camera-name order and the
  exact `total` of item 9.
- Item 1 (the kit pull) is a complete action.

The rules of [ADR-6KDS](6KDS-decisions-of-the-user-of-2026-12-09-q1475-to-q1488.md), superseded by this entry, that
stay:

- Rules 3 and 4 (Q1477, Q1478): [5.4.1](../../specs/certify.md#541-the-auto-focus-step-u-q1419-q1421-to-q1423-q1468-to-q1471-p)
  and [9.3](../../specs/certify.md#93-cancel-and-time-limits-a).
- Rule 5 (Q1479): 5.4.1 and [11.3](../../specs/certify.md#113-how-the-product-uses-it-u).
- Rule 6 (Q1480): T-CERT-153 in [17](../../specs/certify.md#17-test-list-of-the-certify-code).
- Rule 9 (Q1483), with rule 11: the UI has no custom size. "The size in the UI" in
  [`specs/windows-capture.md` 22.2](../../specs/windows-capture.md#222-rules-of-step-3b).
- Rule 11 (Q1485): the store stays in the folder `camera_restore` of the data folder
  ([`specs/unix-capture.md` 4.7.1](../../specs/unix-capture.md#471-the-restore-record-on-disk-u-q608)). No setting
  for the folder comes before the end-to-end test of the user. `open-work.md` holds the item.
- Rule 12 (Q1486): the [Rules](../../.claude/skills/change-decision-log/SKILL.md#rules) of the skill
  `change-decision-log`.
- Rule 13 (Q1487): [Tests](../../AGENTS.md#tests) of `AGENTS.md`.
- Rules 1, 2, 7, 8, 10 and 14 are complete: the focus step ran on real cameras with no wedge, the push came after
  it, and the branches are merged.

## Reason

These are the answers of the user. Rule 8: the list and spec 3.1 used `built: false` in this way from their first
commit. Rule 11: the settings box and the spec already had the fixed list.

## Evidence

The questions, word for word, with the recommendation of each:
[M778-questions-q1499-to-q1512.md](../evidence/M778-questions-q1499-to-q1512.md).

Code facts at commit `48687b187`: `group:take-300:*` and each `probe:*` entry of `specs/certify-checks.yaml` have
`built: false`, and `not_built` of `catalog.py` gives none of them. The size list of the
settings box is in `CameraGridSettingsModal.tsx`.

## Open work

[open-work.md](../open-work.md)
