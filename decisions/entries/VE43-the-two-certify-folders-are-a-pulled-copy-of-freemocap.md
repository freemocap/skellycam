# VE43 — The two certify folders are a pulled copy of FreeMoCap

**Status:** absorbed into [`specs/certify.md#221-the-copy-of-the-shared-certify-folders-u-q1569`](../../specs/certify.md#221-the-copy-of-the-shared-certify-folders-u-q1569), [`specs/certify.md#222-the-values-of-skellycam-skellycamcertify_valuespy-p`](../../specs/certify.md#222-the-values-of-skellycam-skellycamcertify_valuespy-p), [`AGENTS.md#certify-screens`](../../AGENTS.md#certify-screens), [`AGENTS.md#4-project-rules`](../../AGENTS.md#4-project-rules), 2026-12-16 (commit to dom/absorb-entries; was accepted, 2026-12-15 (user, Q1569, and the words of the user "use a copy script to copy the process in")).

## Decision

1. `skellycam/certify_app/` and `skellycam-ui/src/certify-app/` are copies of `freemocap/certify_app/` and
   `freemocap-ui/src/certify-app/` of FreeMoCap. FreeMoCap owns the original (FreeMoCap ADR-3EPR, at FreeMoCap commit
   `739425f26b3a3e1e25f591f426e906d0d96b2e50`).
2. SkellyCam pulls the copy with `tools/certify_copy.py pull`. `certify-copy.toml` pins the FreeMoCap commit and the
   SHA-256 of each copied file.
3. Nobody edits a copied file or `certify-copy.toml` in SkellyCam. A change goes to FreeMoCap first, then a new pull
   brings it.
4. `tools/certify_copy.py check` fails on an edited, added or missing file, on a missing record, and on an import
   outside the boundary of FreeMoCap ADR-3EPR. `uv run pytest tools/tests` runs it.
5. SkellyCam gives its own values in `skellycam/certify_values.py`. No file of SkellyCam imports `freemocap`
   (AGENTS.md section 4 stays true).
6. The user wants the copy and the build on their own branch, with a design review first, and pictures and a try-out
   for the user before the merge (Q1569).

The rules are in [`specs/certify.md` 22.1](../../specs/certify.md#221-the-copy-of-the-shared-certify-folders-u-q1569)
and in the section "Certify screens" of [`AGENTS.md`](../../AGENTS.md#certify-screens).

## Reason

The user: "We need a UI flow for Certifying SkellyCam when running standalone via the UI. Do not import fremocap, use
a copy script to copy the process in." One original serves two apps. The receiver pulls, so neither repository waits
for the other.

## Consequences

- A change of the certify screens needs a FreeMoCap commit first.
- A new FreeMoCap commit comes into SkellyCam only by a pull. The pull can change `INTERFACE_VERSION` of the copy;
  T-CERT-338 then fails, and the lane reads the change before it edits `skellycam/certify_values.py`.

## Alternatives rejected

- FreeMoCap pushes the copy, as `tools/style_copy.py` of FreeMoCap does: FreeMoCap ADR-3EPR rejected it.
- A published package: a publication step that the user does not want now.
- `check` compares the copy with the HEAD of the FreeMoCap checkout: the branch of that checkout is not a choice of
  SkellyCam, so the tests of SkellyCam would depend on another checkout. The pin is the contract.
