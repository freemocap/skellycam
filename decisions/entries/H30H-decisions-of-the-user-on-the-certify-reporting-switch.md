# H30H — Decisions of the user on the certify reporting switch

**Status:** absorbed into [`specs/certify.md#227-the-reporting-switch-u-h30h`](../../specs/certify.md#227-the-reporting-switch-u-h30h), 2026-12-16 (commit to dom/shared-ui-package; was accepted, 2026-12-16 (user, in the FreeMoCap session, FreeMoCap ADR-3H7Y and ADR-F46B; brought by the coordinator session; the interface of items 2 and 3 agreed between the coordinator session and this lane)).

## Decision

1. **One switch.** One reporting switch hides the full benchmark and each way to send a report, in both apps. It is off
   by default. While it is off, the app offers no full benchmark, no Submit, no "save and issue form", no offer of the
   pending reports and no send at the start. The server refuses too: each `/certify/hand_in` route and both
   `/certify/full_benchmark` routes answer 409 with the code `reporting-off`.
2. **The rule.** Reporting is on when `relay.relay_url()` is not empty (`relay.reporting_enabled()`). The address comes
   from the environment variable `SKELLYCAM_CERTIFY_RELAY_URL` when it is set. An empty value means off. Else it comes
   from the git-ignored file `skellycam/certify_relay_url.txt`, which holds only the address. With no file, reporting
   is off.
3. **The address leaves the code.** `skellycam/certify_values.py` reads the file, as FreeMoCap
   `freemocap/certify_values.py` does (`RELAY_URL_FILE`, `_relay_url_from_file`). No tracked file holds the address.
   It is on through the local file on the machines of the user.
4. **What stays.** The switch does not change the first-start quick check (the start check), the check of a new camera
   model ("Check now") or the quick check of a GPU option of FreeMoCap.
5. **Not covered.** The switch does not change the command `skellycam certify` or `skellycam.certify('full')`. The
   report has no field for it.
6. **The state.** `CertifyState.reporting_enabled` gives the switch to the UI. Its default is false.
7. **The slot before the start check** (FreeMoCap ADR-F46B). FreeMoCap gives a section "Model files" before the start
   check through the app value `beforeStartCheck`. SkellyCam gives none.

## Reason

- Outside reviewers get a build from the source before the report server can take their reports. They must not see an
  option that files a report, or a long run with no use (FreeMoCap ADR-3H7Y).
- A clone has no address file, so a reviewer gets the correct build with no setup step. A developer with the file keeps
  all options.
- The server part is in the shared folder `skellycam/certify_app/`, so one switch covers both apps.

## Consequences

- An installer whose build has no repository variable `CERTIFY_RELAY_URL` has no full benchmark and no hand-in.
- A test of a hand-in route or of a full benchmark route sets `SKELLYCAM_CERTIFY_RELAY_URL` to a local address.

## Alternatives rejected

- A separate build flag: it can disagree with the address, for example "on" with no address (FreeMoCap ADR-3H7Y).
- Only the UI hides the options: an old page can still start a run or send a report (FreeMoCap ADR-3H7Y).
