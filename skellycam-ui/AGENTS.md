# Instructions for `skellycam-ui/`

The root `AGENTS.md` also applies: [root `AGENTS.md`](../AGENTS.md).
This file holds only the UI rules of this module.

## UI rules

The section "UI style" of the [root `AGENTS.md`](../AGENTS.md#ui-style) applies. Load the skill
`ui-style-system`.
The shared style is the package `@skellycam/style` in `packages/style`. FreeMoCap imports it. A change
there changes both apps.

- Colours: Skull colours are the colour layer. Use the semantic tokens of `packages/style/styles/color.css`.
  `.accent` is the teal primary action. Status colours: error red, warning orange, info light teal,
  recording coral. Do not use yellow.
- Fonts: Inter (`--font-sans`) for each control. JetBrains Mono (`--font-mono`) for data only:
  numbers in tables, logs and timings. The app bundles the two fonts (`src/styles/font.css`). Their
  licences are in `public/licenses/`.
- Scale: type 11, 12 or 13px (headings 14, 16 or 20px). Corners 4, 6, 8 or 12px, or 999px for a
  pill; 1 or 2px only for a mark of 12px or less. Use the utilities of `utilities.css` for gaps
  and padding.
- Controls: ButtonSm, IconButton, Checkbox, ToggleComponent, SegmentedControl, ValueSelector,
  NameDropdownSelector, TextSelector, DropdownButton. Do not write a raw control in a screen.
- Tooltips: use `Tooltip`. It uses TooltipSurface and the top layer. Do not copy tooltip markup.
- Dialogs: use `Modal` and the z-index tokens. Do not make an overlay in a screen. In a row of
  buttons, put the action or next button at the right and the less important buttons at its left.
- Errors on a surface: use `Callout` with the `error` tone.
- Tables: `.data-table`. Chips and badges: `.chip`.
- Charts: the series colours are `--chart-camera-1` to `--chart-camera-10`.
- Disabled: dim a control by colour to a contrast of at least 4.5:1. Do not dim it with `opacity`.
- Names: PascalCase for component files, kebab-case for CSS files, other modules and classes.
  Icons: the class `name-icon` and the file `name_icon.svg`. Rename a file only when you change it.
- `packages/player/tile/tile.ts` reads the colour tokens of the host app and keeps literal fallbacks
  (`specs/player.md` 8.4), because FreeMoCap and other hosts show the same tile.
