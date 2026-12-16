# 7HHJ — Choices of the new certification checks of skellycam

**Status:** proposed, 2026-12-14 (agent, from the answers of the user of 2026-12-14 to Q2 to Q10 of the task "Add
the new certification checks to SkellyCam").
**Depends on:** [skellyspecs ADR-26W6](https://github.com/domisjustanumber/skellyspecs/blob/1e971bf9a5eb1920d55557f20016cc67285690be/certify-reports/decisions/entries/26W6-format-1-13-0-apple-silicon-usb-controller-recording-disk-and-crash-exit-code.md) and
[skellyspecs ADR-9BCA](https://github.com/domisjustanumber/skellyspecs/blob/1e971bf9a5eb1920d55557f20016cc67285690be/certify-reports/decisions/entries/9BCA-fixed-reason-codes-the-common-code-raised-and-record-only-templates.md) (accepted on 2026-12-14), at commit 1e971bf9a5eb1920d55557f20016cc67285690be on
`main` [U Q1703, [ADR-F915](F915-decisions-of-the-user-on-a-cancelled-check-the-skellyspecs-pin-and-t-cert-86.md)]

## Decision

The rules are in [`specs/certify.md` 3.10](../../specs/certify.md#310-the-new-certification-checks-format-1130-alpha3-u-new-checks-q2-to-q10-p).
The user decided the items that 3.10 marks [U]. This entry holds the choices that 3.10 marks [P]:

1. A `usb-controller` item obeys the rule of the user (pass: the cameras of the controller held their rate together;
   fail: alone but not together; partial: each other case), not the text of the format. `capacity` has one entry
   for each mode. The failure issue of the item uses the code `usb-controller-limit`.
2. skellycam writes no `codec` item of Quick Sync, because the format needs its GPU in `host.gpus`.
3. `system:disk` has the extra `not-run` code `disk-full`.
4. The log windows hold the log of the run and of the session child, not of the camera processes. The run writes
   no window until skellycam pins a skellylogs with `LogWindow`.
5. The budget of quick is 34 s, for the two JPEG encode rows.
6. The CPU architecture helper (`native_machine`) and the CI job "Certify templates" are marked to drop when the
   copy script of FreeMoCap brings the same code.
7. `facts.with_facts` changes each reason that is a class name to `raised` and puts the class name in the fact
   `error`, at one place for each row of the report.

## Reason

- Item 1: the words of the user for Q5 give a rule for each result. The text of the format gives another rule.
- Item 2: a `codec` item with a device that is not in `host.gpus` breaks the format.
- Item 3: a full disk is a known cause, and a known cause gets a code of the package (ADR-9BCA).
- Item 4: the camera processes are grandchildren of the run. Their log needs a change of the camera process code.
- Item 5: the measured time of the two rows is about 3 s, and the quick time limit of 30 s had no room for it.
- Item 6: the user said on 2026-12-14 that SkellyCam takes the shared certify code from FreeMoCap with a copy
  script. The script is not on GitHub yet.
- Item 7: many old paths of the run give the class name as the reason. One change at the report keeps each of them
  inside the rule.

## Open work

- The user reviews items 1 to 7.
- Move the skellylogs pin after the push of the skellylogs branch.
- Done on 2026-12-16 by commit 459b7be1b: the skellyspecs pin of the CI job "Certify templates" moved to
  1e971bf9a5eb1920d55557f20016cc67285690be.
