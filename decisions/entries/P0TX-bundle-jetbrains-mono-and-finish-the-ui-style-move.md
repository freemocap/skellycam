# P0TX — Bundle JetBrains Mono and finish the move to the shared UI style

**Status:** absorbed into [`skellycam-ui/AGENTS.md#ui-rules`](../../skellycam-ui/AGENTS.md#ui-rules), [`AGENTS.md#ui-style`](../../AGENTS.md#ui-style), 2026-12-14 (commit to dom/ui-style-finish; was accepted, 2026-12-14 (user, Q1537, Q1538; items 4 to 6 are choices of the agent)).

## Decision

1. **Font (Q1537).** The app bundles JetBrains Mono, `@fontsource-variable/jetbrains-mono` `5.3.0`, as FreeMoCap
   does, with its licence in `skellycam-ui/public/licenses/`.
2. **Dialogs (Q1538).** `WelcomeModal` and `RecordingInterruptionModal` are on the shared dialog `Modal`.
3. **Tolerated findings (Q1538).** The findings of the UI style check that can be fixed are fixed. The baseline
   `skellycam-ui/ui-style-baseline.json` only goes down: it went from 23 to 14 findings.
4. **Data text (agent).** Each data text uses `--font-mono`, not a font list of its own.
5. **Hover header (agent).** The hover header of a camera tile uses `--color-surface-overlay`. Its black goes from
   65 % to 75 %, as in FreeMoCap.
6. **Room for the wider font (agent).** The dialog of a finished recording has the size `md`, not `sm`. The button of
   the recording folder shows a long path on two lines.

## Reason

[ADR-M8NG](M8NG-take-the-ui-style-system-from-freemocap.md) left the font, the two dialogs and the tolerated findings
as open work. This entry does all of it. The line of M8NG on the fallback to the system mono font is no longer true.

## Consequences

JetBrains Mono is about 9 % wider than Consolas, the old fallback on Windows. At the size `sm`, the table of a
finished recording was wider than its dialog.

These 14 findings stay:

- 5 inline styles: positions and sizes that the code calculates at run time (the log list, the camera settings box,
  the onboarding box).
- 5 literal colours: no token has the same value, or a test of the preview needs the exact value.
- 4 raw elements: the two buttons of the language switcher (a flag), the record button (a timer) and the legend line
  of the frame rate viewer. The shared parts have no place for these. FreeMoCap keeps the first three too.

## Alternatives rejected

- A shared component with a new variant for each of the 4 raw elements: FreeMoCap owns the shared parts, and each
  variant would have one user.
