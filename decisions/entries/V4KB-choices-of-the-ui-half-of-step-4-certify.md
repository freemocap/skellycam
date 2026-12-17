# V4KB — Choices of the UI half of step 4 (certify) of the shared packages

**Status:** proposed, 2026-12-16 (agent of the lane `dom/certify-package-ui`, the UI half of step 4 of
[ADR-8YD2](8YD2-decisions-of-the-user-on-the-shared-packages.md) and the UI part of
[ADR-H30H](H30H-decisions-of-the-user-on-the-certify-reporting-switch.md); choices under the rule of the user for a
choice that the answers do not cover, FreeMoCap ADR-9KFC, Q28).

## Decision

1. With reporting off, the Certification button loses only its count of reports to file. The progress of a running
   check, the "camera not checked" mark and `@ <host>` stay.
2. `npm run test:certify` runs the package tests: a `.test.ts` file runs with Node by its real path, and a
   `.test.tsx` file runs from a Vite SSR bundle in the ignored `skellycam-ui/dist-certify-tests/`. `player.yml` runs
   it, and the row `skellycam-ui/**` of the "When to run" table of `AGENTS.md` and `tools/select_tests.py` name it.
3. The harness page of the switch is in the app (`src/components/certification/tests/harness/certify/`). It builds
   its FreeMoCap-form host itself, so the package has no `./tests/*` export.
4. The FreeMoCap-only names of the moved UI tests (`Certification`, `pairLabel`) are in
   `packages/certify/tests/unit/freemocap-values.ts`. `clean-note-cases.json` is in `packages/certify/tests/unit/`,
   and the Python test of `cleanNote` reads that one file.
5. `certification()` of `test-apps.tsx` gives `reporting_enabled: true`.
6. The generated wire types of the package (`specs/shared-packages.md` 8.4) are not built. `specs/shared-packages.md`
   11.1 holds this.

## Reason

- 1: the start check and "Check now" stay with reporting off (ADR-H30H), and the mark and the progress belong to them.
  "No suffix" in FreeMoCap ADR-3H7Y is the wording of the coordinator session, not of the user. On 2026-12-16 that
  session said that it meant the count of reports to file, which the FreeMoCap spec calls the suffix.
- 2: the Node test runner cannot run a `.tsx` file with type stripping alone.
- 3: the page mounts the real SkellyCam glue, which is app code, not package code.
- 4: one case file keeps the TypeScript and the Python tests of `cleanNote` equal.
- 5: the moved tests then keep testing the parts that show.
- 6: `skellycam/api/server_contract.py` gives `certification` as `dict[str, Any]` and has no certify route bodies.

## Alternatives rejected

- 1: no suffix at all. It would remove the mark of "Check now", which stays.
- 2: Vitest. It is a new dependency.
- 4: a copy of the cases in the Python test. Two copies can drift.
