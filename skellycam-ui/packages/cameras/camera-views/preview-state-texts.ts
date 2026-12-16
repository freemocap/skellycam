// A pure function, so that the Node unit tests load it (specs/preview-4b.md 5.4).
import type {TileTexts} from '@skellycam/player';

/** The state texts that the preview gives each tile (5.4): no label for `ready`; while the display is paused, "Paused"
 * in place of `ready`, `starting`, `waiting` and `checking`. A problem state and `recording` keep their text: the
 * server goes on with them while the display pauses. `adjusting` has no label, also while paused: the search box of
 * `CameraGridCell` is its one text
 * ([ADR-G46F](../../../../decisions/entries/G46F-choices-of-the-tile-style-lane.md),
 * [ADR-QT64](../../../../decisions/entries/QT64-choices-of-the-stop-answer-lane.md)). */
export function previewStateTexts(paused: boolean, words: {paused: string; starting: string; waiting: string; checking: string}): Partial<TileTexts> {
    const p = paused ? words.paused : null;
    return {ready: p ?? '', starting: p ?? words.starting, waiting: p ?? words.waiting, checking: p ?? words.checking, adjusting: ''};
}
