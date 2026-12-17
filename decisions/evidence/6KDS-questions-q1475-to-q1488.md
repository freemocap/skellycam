# 6KDS — The questions Q1475 to Q1488 of 2026-12-09

This file is the evidence of [ADR-6KDS](../entries/6KDS-decisions-of-the-user-of-2026-12-09-q1475-to-q1488.md). The questions, word for word. "Recommendation:" marks the recommendation of each question.

- Q1475: "No real-camera run of the focus step while unattended: The new certify focus step writes to a real
  camera's focus. It has only run on fake cameras. A Kiyo Pro wedge needs a replug, and nobody is there while you
  are away. Shall I leave the first real-camera run until you are at the machine?" Recommendation: "Yes. I run it
  only with you present, cameras one at a time, Kiyo Pro last."
- Q1476: "The push waits for that run: You decided the focus check comes before the push. Shall 'comes before' mean
  merged, green on fake cameras, and run one time on real cameras? Then the push and the move of the main folder
  wait for you. The alternative is to push after the merge and the full test run, with the real-camera result
  marked not verified." Recommendation: "Yes, the push waits. The first write to a real camera should not be on a
  pushed branch that freemocap imports."
- Q1477: "A time-out waits like a cancel: When the `full` time limit ends while a camera has auto focus off, certify
  first switches auto focus on again, then stops. This is the same as your cancel rule (Q1469). (ADR-C8GP item
  21)" Recommendation: "Yes."
- Q1478: "23 s, not 'about 10 s': You agreed that a cancel waits 'at most about 10 s' for the restore. The design
  needs up to 23 s in the worst case: a write still in its apply, then the settle, then the restore write. A normal
  cancel takes about 3 s. (item 22)" Recommendation: "Yes, 23 s as the hard limit."
- Q1479: "A failed or timed-out open in the focus step does not fail the no-hang gate: You decided that a hang at
  the focus write fails the no-hang gate (Q1470). The design reports `open-failed` and `timed-out` in this step as
  a failed focus check only, with a notice. (item 20)" Recommendation: "Yes, keep it. The camera stays usable, and
  the row says what happened."
- Q1480: "T-CERT-153 lists the two focus checks as `full` only: This existing test says the quick plan equals the
  full plan less six `full`-only checks. The focus checks `auto-off:af` and `control:autofocus` are `full` only by
  your decision (Q1422, Q1423), so the test fails now. The fix adds the two names to its list and to its spec row.
  It changes an existing test, so I ask." Recommendation: "Yes."
- Q1481: "Accept three proposed entries as they are: ADR-8HHG (a browser test sends no request outside its harness;
  merged and reviewed), ADR-SPZ0 (build choices of the camera-name order and the plan total; merged and reviewed),
  ADR-KK0S (choices of the UI clean-up; on its branch, green, not merged). ADR-C8GP and ADR-6NQA wait for the code
  review. ADR-W0QR waits for the next round." Recommendation: "Yes, accept the three."
- Q1482: "Merge the UI clean-up now: The branch is ready: nine dead files deleted, the loading-lock fix, type checks
  clean, 107 camera tests and 124 browser tests passed. You said no merge of 'after the push' lanes until you are
  back. You are here now." Recommendation: "Yes, merge it after the focus branch, so the full run covers both."
- Q1483: "No custom resolution size in the UI: The custom size field was only in the deleted old panel. The settings
  box offers only the sizes the camera lists. The clean-up removes the field's code and the spec text."
  Recommendation: "Yes, keep it out."
- Q1484: "About 12 more unreached UI files: The clean-up lane found about 12 other files that the app entry does not
  reach. It left them, because they were outside its brief." Recommendation: "Yes to a second small clean-up lane
  after the push, with one review round."
- Q1485: "A setting for the camera restore folder: The restore store is always in the skellycam data folder, under
  `camera_restore`. The freemocap session asks for a way to set that folder from the host." Recommendation: "No
  setting now. It waits until after your end-to-end test, as a minor item."
- Q1486: "Kit wording for the open-work move-out rule: The kit session holds this until you say yes. Its generic
  wording: at 90 % of the limit, items move out by kind to 'the normative document that owns the work'. It goes
  after the hard-limit rule in the skill `change-decision-log`. I pass your words to the kit session unchanged."
  Recommendation: "Yes."
- Q1487: "Kit rule 'a test sends no request to a real service': The kit has no block for test rules, so the place
  is not chosen. Options: a new short 'Tests' block in the kit `AGENTS.md`, or keep the rule in skellycam only."
  Recommendation: "A new short block in the kit `AGENTS.md`, because freemocap and skellytracker have the same
  risk."
- Q1488: "Fix the stale spec texts in one docs lane: Lanes found eight spec sentences that no longer match the code
  or a decision, for example in `specs/certify.md` 21.5 and `specs/windows-capture.md` 11.5.4. No decision
  changes." Recommendation: "Yes, one docs lane after the push."
