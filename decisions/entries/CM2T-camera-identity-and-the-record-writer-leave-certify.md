# CM2T — Camera identity and the record writer leave certify

**Status:** absorbed into [`specs/certify.md#94-privacy-and-camera-names-u-a`](../../specs/certify.md#94-privacy-and-camera-names-u-a), [`specs/certify.md#13-what-the-product-is-missing`](../../specs/certify.md#13-what-the-product-is-missing), [`specs/certify.md#17-test-list-of-the-certify-code`](../../specs/certify.md#17-test-list-of-the-certify-code), [`specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list`](../../specs/host-api.md#71-names-that-stay-for-freemocap-until-the-full-list), [`tools/tests/test_product_imports_no_certify.py`](../../tools/tests/test_product_imports_no_certify.py), 2026-12-16 (commit to dom/review-entries; was accepted, 2026-12-16 (user, CR27); was proposed, 2026-12-15 (agent of the lane `dom/review-identity`; finding 2 "Layering" of the code review of `dom/native-jpeg`; the supervisor accepted the design review)).

## Decision

1. **Camera identity is in `skellycam/core/camera/identity.py`.** These names move from
   `skellycam/core/certify/catalog.py` with no change to their code: `BACKENDS`, `system_backend`, `device_key`,
   `product_mark`, `model_name`, `label`, `model_of`, `camera_units`, `APPLE_CLASSES`, `apple_class`, and the whole
   camera-name block of `specs/certify.md` 9.4 (`machine_terms`, `known_key`, `known_entry`, `known_cameras`,
   `KNOWN_CAMERAS`, `NO_USB_ID`, `firmware_text`, `model_product`, `camera_name`, `name_filter` and their helpers).
   The label form `cam.<backend>.<vid>-<pid>[-<h>].<n>`, the names and the signatures do not change. Only the path
   expression of `KNOWN_CAMERAS` is new; it gives the same file.
2. **The writer of the record is in `camera_checks.py`, beside its reader.** `write_record`, `record_row`,
   `RECORD_KEY` and `ROW_FIELDS` move from `catalog.py`. Thus `camera_checks.py` now writes a file. Only certify
   (`run.py`) calls the writer. The manager and the detection never call it.
3. **No product module outside `skellycam/core/certify/` imports it.** The exceptions are the entry points that start
   certify on purpose, and only inside a function: `skellycam/__init__.py`, `skellycam/__main__.py` and
   `skellycam/certify_values.py` (branch `dom/certify-ui`). `tools/tests/test_product_imports_no_certify.py` checks
   this rule. It resolves relative imports. It does not find `importlib.import_module` or `__import__`.
4. **`catalog` keeps two names for FreeMoCap.** `catalog.device_key` and `catalog.system_backend` are the functions
   of `identity`. FreeMoCap's `freemocap/tests/test_unchecked_cameras.py` calls them through `catalog`.
   `test_certify_gate.py` asserts that they are the same objects. A test patches a moved name only on `identity` (or
   `camera_checks`): a patch on the copy in `catalog` reaches no code.
5. **The log line of a bad list of known cameras** keeps its text. Its logger is now `skellycam.core.camera.identity`.
   No spec names the logger, and no handler or filter keys on it.

## Reason

The gate of unchecked models (`camera_group_manager.py`) and the detection of Windows
(`detect_cameras_devices.py`) imported certify for camera identity. The main process then depended on the certify
package. The review asked for the reader and the writer of the record in one module. The move of the writer is not
needed for the layering: neither the manager nor the detection calls it. It puts `RECORD_KEY` beside the key logic
of the reader, so a key change is in one file.

## Consequences

- The gate and its failures do not change: the reader, `mark_devices`, `_gate` and `_refused` do not move.
- `skellycam/certify_app/**` is a copy that FreeMoCap owns. A later pull that adds a certify import there fails the
  check of item 3 and needs an exception here.

## Alternatives rejected

- Re-export each moved name in `catalog`: a stale test patch on `catalog` would then pass and reach no code.
- Leave the writer in `catalog` (fewer lines): the review of the user's branch asks for the reader and the writer in
  one module.
