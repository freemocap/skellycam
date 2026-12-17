# 2FCD — Decisions of the user after the standalone test, Q1234 to Q1236

**Status:** absorbed into [`specs/preview-4b.md#54-the-tile-for-each-camera`](../../specs/preview-4b.md#54-the-tile-for-each-camera), [`specs/preview-4b.md#56-the-grid-and-the-camera-list`](../../specs/preview-4b.md#56-the-grid-and-the-camera-list), [`specs/capture-timings.md#13-non-goals`](../../specs/capture-timings.md#13-non-goals), [`specs/capture-timings.md#54-steps-that-apply`](../../specs/capture-timings.md#54-steps-that-apply), 2026-12-08 (commit to dom/log-absorb; was accepted, 2026-12-08 (user, his list and his answers of 2026-12-08; commit to dom/native-jpeg)).

## Decision

The user tested the standalone app on 2026-12-08. He then gave this list, word for word:

> - Show a "Auto setting exposure..." overlay on each camera preview, do not dim the image while it happens, just add
>   a text box and overlay
> - Encode/decode times must show from the OpenCV back-end
> - A camera that fails to open should have a more prominent red error in the middle of preview window area with
>   Retry and Close buttons.
> - All camera previews must have an X at the top left to close them.
> - FPS figure must be on the bottom-right of the preview windows
> - On Windows, the Kiyo Pro is showing up as USB Video Device - can the real name be used instead and/or where does
>   that come from vs USB Video Device?
> - How is autofocus handled right now?

The supervisor asked these questions. Each is the question that the user saw, word for word, with its
recommendation.

> **Q1234** - **Real camera name in the UI**: Do I show the real name as a separate display name, picked in this
> order: the known-models table, then the product text the camera reports over USB, then the Windows name? The
> Windows name stays as the stored name, because the virtual-camera check, the recording and the UI's rename check
> use it.
>
> Recommendation: Yes. It is a label, read during detection without opening a camera. Because it runs inside
> detection, it gets a short design review before the build.

> **Q1235** - **Where the encode/decode times must show**: Which did you mean?
> - **(a)** The FreeMoCap metrics window does not show them when cameras run on OpenCV. Then the work is on the
>   FreeMoCap side, reading the two OpenCV steps skellycam already sends.
> - **(b)** The skellycam UI itself should get a timings panel. That reverses your Q577 non-goal; it is UI-only
>   work, since the values already exist.
>
> Recommendation: (a), if you saw this during the FreeMoCap end-to-end test: I pass the facts to freemocap-b9. If
> you meant the standalone UI, say (b) and I plan the panel.

> **Q1236** - **Real camera name in the UI (replaces Q1234)**: Do I show a separate display name taken from the
> camera's own USB product text, and fall back to the Windows name when that text cannot be read? The table stays
> what it is today, a certify list, and is not used for the UI label. The Windows name stays as the stored name.
>
> Recommendation: Yes. It fixes the Kiyo Pro, works for cameras nobody has listed, and needs no table upkeep. One
> visible side effect: the two Logitech cameras keep the names they show today, and the generic camera stays "USB
> Camera". It still gets a short design review because it runs inside detection.

The answers of the user, word for word:

- "Q1234 How did we get the real camera name to put into the known-models table in the first place? / Q1235 a"
- "Q1236 no, drop this and leave things as they are"

The rules:

1. **The four changes of the preview tiles.** Items 1, 3, 4 and 5 of the list are requests. The lane
   `dom/ui-preview-overlays` built them. Its choices wait in
   [ADR-D2P6](D2P6-choices-of-the-tile-controls-lane.md).
2. **Q1234 has no answer.** The user asked a question back. Q1236 replaced Q1234.
3. **Q1235, answer (a).** The times of the OpenCV source must show in the FreeMoCap metrics window. This is work
   of FreeMoCap. SkellyCam does not change: it sends the steps `opencv_retrieve` and `jpeg_encode` already
   (`OPENCV_STEPS` in `skellycam/core/capture_timings.py`). The non-goal of `specs/capture-timings.md` 1.3, "A
   display in skellycam-ui", stays.
4. **Q1236, answer no.** The UI does not get a separate display name of a camera. The UI shows the name that
   Media Foundation gives. The Kiyo Pro stays "USB Video Device". Do not ask this question again.
5. **Autofocus.** The last item is a question, not a request. No rule comes from it. The product reads the focus
   control and does not set it (`specs/windows-capture.md` 11.5, step 3c, not built).

## Reason

The list and the answers are the words of the user. The log must hold them, and it must hold that Q1234 has no
answer and that Q1236 is closed.

## Alternatives rejected

- A display name from the known-models table, then from the USB product text (Q1234). The user gave no answer to
  it.
- A display name from the USB product text (Q1236). The user said no.
- A timings panel in skellycam-ui (Q1235 b). The user chose (a).
