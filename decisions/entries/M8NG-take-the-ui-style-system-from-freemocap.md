# M8NG — Take the UI style system from FreeMoCap, and check it with a ratchet

**Status:** superseded by [8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md), 2026-12-15 (commit to dom/shared-ui-package; was accepted, 2026-12-11 (owner; the
grilling of the review of Pooya's style system, Q1 to Q30)).

## Decision

1. **One system, made in FreeMoCap** (freemocap ADR-D3Z6). The tokens, utilities, icons and shared components of
   skellycam-ui come from freemocap-ui. FreeMoCap's `tools/style_copy.py` copies them and writes
   `skellycam-ui/style-copy.toml`. SkellyCam does not edit a listed file (Q1, Q2, Q17, Q29).
2. **One tooltip.** The popover `Tooltip` replaces the tooltip layer, `tooltip-place.ts` and
   `promptTooltip.tsx` (Q4, Q19).
3. **Status colours.** Error red, warning orange, info light teal, recording coral (Q16). The player
   tile reads them from the tokens with literal fallbacks (Q20, `specs/player.md` 8.4).
4. **Screens.** Own dialogs sit on `Modal` where they are dialogs; z-index values use the z tokens;
   colours use semantic tokens; sizes snap to the scale (Q5, Q6, Q8, Q18).
5. **Check.** `tools/check_ui_style.py` with `[check_ui_style]` of `kit.toml` and the baseline
   `skellycam-ui/ui-style-baseline.json`; the pre-commit hook, the CI step of
   `frontend-typecheck.yml` and the agent hook `tools/ui_style_hook.py` run it (Q13, Q30). The skill
   `ui-style-system` is in `.agents/skills/`; `.claude/skills/ui-style-system` is a link to it.

## Reason

New screens added literal colours, raw buttons and dialogs, z-index numbers and sizes off the scale,
and the tokens of SkellyCam and FreeMoCap split. No check found it.

## Consequences

- A UI change that adds a finding fails the commit hook and CI.
- The camera settings popover (`CameraGridSettingsModal`) stays a popover beside its gear. A move
  onto `Modal` would centre it behind a backdrop and change how a user switches cameras.
- The icon buttons keep 28px on the player tile (`icon-size-28`, now a shared size).
- `--font-mono` falls back to the system mono face until SkellyCam bundles JetBrains Mono.

## Evidence

The review and the grilling of 2026-12-11 (owner's copy).

## Alternatives rejected

- Two copies of the tokens kept by hand: they split within months.

## Not repeated

## Open work

- `WelcomeModal` and `RecordingInterruptionModal` onto `Modal`.
- The baselined findings: runtime geometry, the log level chips, the language switcher with flags,
  the playback speed popup, and five colours with no token yet.
- Bundle JetBrains Mono (a new npm package, which needs the owner).
