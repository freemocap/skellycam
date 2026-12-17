# VV21 — Choices of the ring warning and bundled font lane

**Status:** accepted, 2026-12-09 (user, Q1392; commit to dom/decisions-q1382; was proposed, 2026-12-03 (agent of the
lane `dom/ui-follow-1`)).

## Decision

The user decided on 2026-12-03 that the UI shows the warning `ring_not_closed` (Q1170 item 2) and that "a lane
bundles a pinned copy of Inter in the app (check licence and size)" (Q1171). Q1172 lets the lane raise the minimum
sidebar width by a few pixels if a whole "Cam nn" no longer fits. The lane made these choices:

1. **The warning goes in the warning line of the camera list.** This is the polite live region (`role="status"`)
   under the header that shows the line of a group with no spare place
   ([ADR-6YX0](6YX0-choices-of-the-tick-to-open-lane.md)). No new component. The line shows one sentence for each
   camera that the warning names, after the sentences of a group with no spare place.
2. **The wording** (key `ringNotClosed`): "{{label}}: SkellyCam could not free the memory of its old frames. The
   camera is not affected. Restart SkellyCam to free that memory." `{{label}}` is the label form
   "Camera <n> · <name>" (`cameraLabel`). A camera with no row shows its ID. The UI does not show the text of the
   server ("The frame ring of camera <id> did not close: <error>"): "frame ring" and the error class mean nothing to
   a user. The server log keeps that text. The words "memory" and "restart" come from `host-api.md` 6: the old
   block stays while a handle is open (Windows) or until the app exits (Linux), and the camera opens again under a
   new ring name.
3. **When the line changes.** The user answered the question of this item with Q1174 on 2026-12-04
   ([ADR-ZBR3](ZBR3-decision-of-the-user-after-a-ring-fails-to-close.md)): the warning stays until a restart or a lost
   server. A later apply answer adds its cameras and never clears the line
   ([ADR-W5TP](W5TP-choices-of-the-ring-close-ui-lane.md) item 5). A lost server clears it. A close of all cameras, a tick and a detection do not clear it. After a ring
   failure the memory is still held, and the server answers Close All with HTTP 500 (`host-api.md` 6, Q1152), so a
   line that a close cleared would be false. The store keeps the camera IDs in `ringNote` of the cameras slice.
   `ringNotClosedIds` of `camera-updates.ts` takes them from the answer, each one time, in order.
4. **The font route: the npm package `@fontsource-variable/inter` at exactly `5.3.0`**, a dev dependency, as React
   and the other packages that Vite bundles. `styles/font.css` imports its `opsz.css` and `opsz-italic.css`. These
   give the faces that the old Google Fonts link asked for: normal and italic, `opsz` 14 to 32, `wght` 100 to 900,
   with the same seven subsets (Latin, Latin extended, Cyrillic, Cyrillic extended, Greek, Greek extended,
   Vietnamese), each with its `unicode-range`. The family name of the package is `Inter Variable`; `reset.css` names
   it first. The lane kept all seven subsets because the UI has Russian, Ukrainian, Serbian, Greek and Vietnamese
   texts. No vendored font file is in git.
5. **The licence** is the SIL Open Font License 1.1 (package `license` field and its `LICENSE` file, "Copyright 2016
   The Inter Project Authors"). The OFL lets the app bundle the font. It asks that each copy carries the copyright
   notice and the licence. The lane puts the `LICENSE` file of the package, unchanged, in
   `skellycam-ui/public/licenses/Inter-OFL.txt`, so that each build has it in `dist/`.
6. **The size.** The build gets 14 `.woff2` files, 710,640 bytes (694 KiB) in all. A page loads only the subsets
   that its text uses. The installer and the git repository get no other file from the package.
7. **The test of no font host** is T-REQ-157, in the ui-browser suite: no file of the harness build names
   `fonts.googleapis.com` or `fonts.gstatic.com`, the build has `.woff2` files, each face of Inter is `loaded`, and
   no resource entry of the page goes to a font host. The scan of the build is the proof that does not depend on the
   network of the test machine.
8. **The sidebar minimum stays 160 px** (`SIDEBAR_MIN_PX`). With the bundled font, each T-REQ-129 test passes,
   also a whole "Cam nn" and "Cam nnn" at the minimum, so the lane did not use the room of Q1172.

## Reason

1. The warning line already holds the apply warnings that a user must act on, and it is a live region that stays
   mounted. A second line would split one kind of message.
2. The npm route pins the font by version and lock-file hash, with no binary files in git. Its files are the files of
   Google Fonts, so the widths stay the same.

## Evidence

- Failing first (2026-12-03, before the code): T-REQ-155 `ringNotClosedIds is not a function`; T-REQ-156 the warning
  line empty; T-REQ-157 the built `renderer/assets/*.css` names a font host. After the code: all three pass.
  The failing-first run used three lower IDs. The lane gave the tests new IDs before the review, because the
  branch `dom/hung-camera` already holds those IDs.
- Size: the 14 `.woff2` files of `dist-player-harness` after `vite build -c vite.player-harness.config.ts`
  (Vite 8.3.8), 710,640 bytes.

## Alternatives rejected

- Vendored `.woff2` files in `src/`: the same bytes, but 694 KiB of binary files in git, and an update is a manual
  copy.
- Only the Latin subsets: smaller (422 KiB), but a Cyrillic, Greek or Vietnamese text would then fall back to
  another font.
- A tooltip with the server text on the warning line: the line has no other tooltip, and the log already has it.

## Open work

See [open-work.md](../open-work.md).
