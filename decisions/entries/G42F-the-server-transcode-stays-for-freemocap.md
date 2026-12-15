# G42F — The server transcode stays for FreeMoCap, with its own tests

**Status:** proposed, 2026-12-14 (agent). The user approved the lane on 2026-12-14 (Q1574): "correct the spec row to
say FreeMoCap's product uses browser_stream.py, so it stays", with a Python test and a browser test. The items below
are choices of the agent.

## Decision

1. `skellycam/core/recorders/videos/browser_stream.py` stays. The later "code" PR of
   [`specs/player-legacy.md` 5.2](../../specs/player-legacy.md#52-what-goes-and-when-agent-12-q800-a-agent-53) does
   not remove it. Q1574 changes this part of Q685 ([ADR-8EBK](8EBK-answers-of-the-owner-q685-q688-q697-q698-q700.md)).
2. SkellyCam tests the two behaviours that FreeMoCap uses, as T-LEG-82 and T-LEG-83 of
   [`specs/player-legacy.md` 13.3](../../specs/player-legacy.md#133-test-list):
   - T-LEG-82 (pytest): a B-frame H.264 source, streamed from 0 s and from 0.25 s, gives each frame in display order
     from frame `round(start * 30)`, with the first time stamp 0.
   - T-LEG-83 (Playwright, in `npm run test:player:browser`): the fragments play through Media Source Extensions in the
     Electron of the player harness.
3. One writer makes the video of both tests: `write_numbered_bframes` in
   `skellycam/tests/playback/browser_stream_server.py`. It writes the picture of FreeMoCap's
   `freemocap-ui/e2e/fixtures/create_decoder_fixture.py` into a temporary folder at test time. No video goes into git.
4. The harness page gets `window.harness.allowServerOrigin`. The test allows only the port that the test server bound,
   in the page and in the main process.

## Reason

- FreeMoCap's route `/{recording_id}/videos/{video_id}/browser` in `freemocap/api/http/playback/playback_router.py`
  imports `browser_stream.py` ([playback_router.py line 18](https://github.com/freemocap/freemocap/blob/c4b0f86734b90c3b5500dc4f47a77fd586d338ec/freemocap/api/http/playback/playback_router.py#L18), on FreeMoCap `development`, not yet on its default branch
  `main`). The old row said "only tests use it". That was true only for SkellyCam.
- Before this entry, only FreeMoCap's `freemocap-ui/e2e/browser-stream.spec.ts` tested these two behaviours. A change
  in SkellyCam could break FreeMoCap with no failed SkellyCam test.
- The writer in the server module lets the browser test make the video with one `python -c` call. The command line of
  the server stays as FreeMoCap calls it.

## Alternatives rejected

- A copy of FreeMoCap's `.test-artifacts` fixture file: a video file must not go into git (`AGENTS.md` section 8).
- A new script module for the writer: one more file, with no other user.
