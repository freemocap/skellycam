# M778 — The questions Q1499 to Q1512 of 2026-12-10

This file is the evidence of [ADR-M778](../entries/M778-decisions-of-the-user-of-2026-12-10-q1499-to-q1512.md). The questions, word for word.
"Recommendation:" marks the recommendation of each question. The supervisor wrote "I" and "my". "You" is the user.

## Q1499

> Merge three waiting branches: These are on their own branches and green; none touches camera code.
> - `dom/stale-spec-text`: nine stale spec sentences corrected from the code or from your decisions.
> - `dom/ui-cleanup-2`: ten dead UI files and six unused translation keys removed. It had its one review round.
> - `dom/kit-pull-29cd542`: takes the kit at 29cd542, including the new "Tests" block and the open-work move-out
>   rule.

Recommendation: Yes. Merge all three into integration and run the tests of each.

## Q1500

> Reap ended certify children on Linux: On Linux, certify never collects a child process after it ends, so a
> dead entry stays until the next process start. No camera process stays alive. A change on 12-08 removed the
> old cleanup line. The fix is one line in two places of `run.py`, plus a test that checks each child has an
> exit code.

Recommendation: Yes. Design review first, because it is camera-safety code, then build it on the Linux-fix branch.

## Q1501

> One browser worker on Linux CI: Three hover tests fail only on the Linux runner. The likely cause is that two
> test workers share one virtual display, so a second window clears the first one's hover. A Linux user does not
> see this.

Recommendation: Yes. Run the browser suite with one worker on Linux CI (about 4.4 minutes). Keep that if the next
CI run is green.

## Q1502

> T-CERT-261 accepts signal 0: On Linux, the process library checks that a process exists by sending signal 0,
> which sends nothing. The test failed on that. The spec forbids only Ctrl-C, Ctrl-Break and terminate signals.
> Allowing 0 widens the test by one value, so your Q912 rule applies.

Recommendation: Yes, allow signal 0.

## Q1503

> Accept the focus-step entries: Accept ADR-C8GP (the focus check design) and ADR-6NQA (nine build choices, all
> reviewed). Also mark your answers Q1477 to Q1479 as decided in the certify spec, which still calls those three
> points proposed.

Recommendation: Yes.

## Q1504

> The C930e needs a detailed scene: The focus step did not write to the C930e, because its picture measured 70
> against a floor of 100. The floor is a guess that was never calibrated. The C922 measured 242 and the Kiyo Pro
> 1633.

Recommendation: Keep the floor at 100. Run the C930e again when you are at the machine, with a page of text or a
textured object in front of it.

## Q1505

> Look into the other real-camera fails: The real-camera run also failed some checks that are not part of the
> focus step:
> - frames late in the sync-rate check, in each run;
> - on the Kiyo Pro: the image-effect check, the group rate, frame gaps, and the sequence gate.
>
> Also, each camera's `full` run took under a minute, against a plan of about 12 minutes for four cameras.

Recommendation: Yes. A read-only lane studies the four reports and the code, and reports causes. No camera opens.

## Q1506

> Supersede TGD0 item 2: Item 2 says `built: false` is only for checks that `not_built` names. The check list
> and spec section 3.1 use it for every check the code does not write, also the 300-frame take and the probes.
> They have done so since the first commit.

Recommendation: Yes. A new entry supersedes item 2 with the wording of spec 3.1.

## Q1507

> Fix the missing "Open folder" icon: `icons.css` names `import-icon.svg`, but the file is `import_icon.svg`.
> The icon is missing on every OS, in the recording-complete dialog and on the playback page.

Recommendation: Yes, a small UI fix.

## Q1508

> Delete the UI leftovers: `ResizableCameraView.tsx` is unused, but a spec sentence keeps it. Four image files
> and an old config copy (`vite.config.flat.txt`) are also unused.

Recommendation: Yes. Delete all of them and correct the spec sentence, in the same UI lane as Q1507.

## Q1509

> Keep the fixed size list: The settings box offers 640x480, 1280x720 and 1920x1080, and the spec says the same.
> Q1483 used my wrong wording, "the sizes the camera lists".

Recommendation: Yes. Keep the fixed list, and record that it replaces my wording of Q1483.

## Q1510

> No switch for the translation indicator: The only switch was in a dialog that was never shown. The indicator
> badge always shows, as it did before.

Recommendation: Yes, leave it.

## Q1511

> Accept the move-out lists, send the outside requests: The move-out pass added a "Not built, not verified, weak
> points" section to `specs/certify.md` and a not-verified list to `specs/preview.md`. Your move-out rule also
> turns some open-work items into requests to other repositories: skellyspecs (Q848 and the pin), freemocap and
> skellycertify (`opencv_checks`), and skellylogs (Q926). I have not sent those.

Recommendation: Yes. Keep the sections, and send each request to its session.

## Q1512

> Build the reason texts: Build ADR-22X5. The freemocap session relayed three of your answers:
> - `below-floor` reads "640 x 360";
> - freemocap keeps format 1.12.0 on its fork branch;
> - both packages release together when this build lands.
>
> Confirm those here, because I do not act on a relayed answer.

Recommendation: Yes. Build it with the ASCII "x", and coordinate the release with freemocap.
