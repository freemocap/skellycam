// No imports: the node unit test loads this file directly.

/** "<r> fps" with at most 2 decimals and no trailing zero (player.md 8.4, player-legacy.md 6.4) [Q1057, Q1058]. */
export const fpsText = (fps: number): string => `${Number(fps.toFixed(2))} fps`;
