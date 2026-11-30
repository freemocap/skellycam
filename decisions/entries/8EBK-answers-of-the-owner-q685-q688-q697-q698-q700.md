# 8EBK — Answers of the owner to Q685, Q688, Q697, Q698 and Q700 on the playback of FreeMoCap v1 recordings

**Status:** absorbed into [`specs/player-legacy.md#13-out-of-scope`](../../specs/player-legacy.md#13-out-of-scope),
[`specs/player-legacy.md#31-the-rule`](../../specs/player-legacy.md#31-the-rule),
[`specs/player-legacy.md#41-the-rule`](../../specs/player-legacy.md#41-the-rule),
[`specs/player-legacy.md#51-the-rule`](../../specs/player-legacy.md#51-the-rule),
[`specs/player-legacy.md#63-cameras-with-different-frame-counts-q700-yes`](../../specs/player-legacy.md#63-cameras-with-different-frame-counts-q700-yes),
[`specs/player-legacy.md#74-many-cameras-q700-yes`](../../specs/player-legacy.md#74-many-cameras-q700-yes),
[`specs/player-legacy.md#94-how-the-ui-gets-the-built-files-q697-yes`](../../specs/player-legacy.md#94-how-the-ui-gets-the-built-files-q697-yes),
[`specs/player-legacy.md#106-the-dependabotyml-of-today-later-q700-yes-q802-yes`](../../specs/player-legacy.md#106-the-dependabotyml-of-today-later-q700-yes-q802-yes),
[`specs/player-legacy.md#131-test-media-q698-yes-q712-yes-agent-36`](../../specs/player-legacy.md#131-test-media-q698-yes-q712-yes-agent-36),
2026-11-30 (commit to dom/kit-rule-answers; was accepted, 2026-11-24 (user; the coordinator asked the questions and
relayed the answers)).

## Decision

The words of the owner on 2026-11-24: "Q688, Q685, Q697, Q698, Q700 yes". The questions that he
answered:

1. **Q688.** "Add the server route (token, allowed folders only, no folder from a request), and keep
   the Electron direct path for now?"
2. **Q685.** "v1 plays in the canvas player, and a later PR removes the old `<video>` player and the
   server transcode code?"
3. **Q697.** "The 2.4 MB decoder is built by CI from the pinned recipe and packaged with the UI?"
   Context added by the coordinator when he relayed the question, not in the quote: "not committed".
4. **Q698.** "CI downloads the official FreeMoCap sample data, checked by checksum and never
   committed. The treadmill take is used only on your machine?"
5. **Q700.** "HEVC refused until a real sample exists; playback length is the smallest frame count of
   the cameras, with a warning; no annotated videos in this step; a warning above 16 cameras; repair
   the Dependabot npm folder?"

## Reason

The answers of the owner.
