# P1MS — No relay address means certify is off

**Status:** absorbed into [`specs/certify.md#251-the-gate-of-an-unchecked-model-u-q1603-q1604-q1615-p`](../../specs/certify.md#251-the-gate-of-an-unchecked-model-u-q1603-q1604-q1615-p), [`specs/certify.md#224-the-ui-p`](../../specs/certify.md#224-the-ui-p), [`specs/certify.md#225-build-1-the-live-view-the-lock-and-the-records-p`](../../specs/certify.md#225-build-1-the-live-view-the-lock-and-the-records-p), [`specs/certify.md#227-the-reporting-switch-u-h30h`](../../specs/certify.md#227-the-reporting-switch-u-h30h), [`specs/shared-packages.md#51-skellycamstyle-p-5`](../../specs/shared-packages.md#51-skellycamstyle-p-5), [`specs/shared-packages.md#54-skellycamcertify-u-8-p-8-s4-1-s4-2-s4-7-s4-8`](../../specs/shared-packages.md#54-skellycamcertify-u-8-p-8-s4-1-s4-2-s4-7-s4-8), [`skellycam-ui/AGENTS.md#ui-rules`](../../skellycam-ui/AGENTS.md#ui-rules), 2026-12-17 (commit to dom/accept-p1ms-8y9n; was accepted, 2026-12-17 (the user, in the supervising session; commit to dom/accept-p1ms-8y9n); was proposed, 2026-12-17 (the user, through the FreeMoCap session; the entry is filled by an agent)).

## Decision

1. With no relay address (the environment variable, then `certify_relay_url.txt`), `reporting_enabled()` is false and certify is off. This is one switch.
2. `start_check_needed()` without `full` returns false while certify is off, so `start_required` never locks the cameras, real-time processing or post-hoc processing. With an address, nothing changes.
3. The SkellyCam app keeps `ask_unchecked` false while certify is off. FreeMoCap sets its own.
4. `POST /certify/start_check` answers 409 `reporting-off`, as the full-benchmark routes do. The command line and Python `certify()` do not change.
5. `CertificationButton` renders nothing while `reportingOn(certification)` is false, also before the first state arrives.
6. `CertifyAppValues.dialogSize` (`'md'` default, or `'lg'`) sets the size of `CertificationDialog`.
7. In a row of dialog buttons, the action or next button is at the right and the less important buttons are at its left. `FullBenchmarkConsent` and the footer of `CameraGridSettingsModal` follow it.
8. `NameDropdownSelector` takes options as `string` or `{value, label, iconClass?, iconLabel?}`. It has the keyboard use of a native select, and its list is a portal that a scrolling dialog body cannot cut off. Escape closes only the list.

## Reason

A build with no relay has no place to send a report, so a start check that locks the app has no use. FreeMoCap replaces a native select with `NameDropdownSelector`, so it needs the same keyboard use.

## Consequences

Tests that need the lock set a relay address. The rule of item 7 is in `skellycam-ui/AGENTS.md`.

## Open work

None.
