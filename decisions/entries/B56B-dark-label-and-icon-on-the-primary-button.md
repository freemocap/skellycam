# B56B — Dark label and icon on the primary button

**Status:** absorbed into [`specs/shared-packages.md#51-skellycamstyle`](../../specs/shared-packages.md#51-skellycamstyle-p-5), 2026-12-16 (user, Q1700; branch `dom/shared-ui-package`).

## Decision

1. The class `.primary` of `@skellycam/style` (`styles/button-sm.css`) draws its label and its icon in
   `--color-on-primary`, as the class `.accent` does. Its loader icon has no fill.
2. The fill of `.primary` does not change.

## Reason

The fill of `.primary` is `--color-text-primary`, a light colour. Its label also used `--color-text-primary`, and its
icon used the default light icon colour. Thus the text of "Connect Cameras" and "Update Cameras" was light on a
light fill, and a user could not read it. The user said: "yes, make the button label and icon dark".

## Consequences

- Each `ButtonSm` with `buttonType="primary"` in SkellyCam and in FreeMoCap shows a dark label and a dark icon.
- FreeMoCap gets the change at its next update of `@skellycam/style`.

## Alternatives rejected

- A darker fill with the light label. This changes the look of the main action more than the user asked.
