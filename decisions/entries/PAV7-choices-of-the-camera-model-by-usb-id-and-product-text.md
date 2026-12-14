# PAV7 — Choices of the camera model by USB id and product text in certify

**Status:** proposed, 2026-12-14 (agent, from the request of the user of 2026-12-14).
**Depends on:** skellyspecs ABF7 (proposed on 2026-12-14), branch `agent/camera-model-identity`, not pushed

## Decision

1. The camera model of certify is the USB id and the product text together. The product text is the firmware
   product text of [`specs/certify.md` 9.4](../../specs/certify.md#94-privacy-and-camera-names-u-a) rule 3 after
   the filter of 9.4, or `null` (`catalog.model_product`). It is `null` for a camera with no USB id, for a text
   with a personal-device word, for a text that cannot be read and for a refused text.
2. The label of a model with a product text gets the mark `-<h>`: the first 6 lower-case hex digits of the SHA-256
   of the UTF-8 of the text. The label is `cam.<backend>.<vid>-<pid>-<h>.<n>`. A model with no product text keeps
   the label `cam.<backend>.<vid>-<pid>.<n>`.
3. A key of the list of known cameras is `vvvv:pppp` or `vvvv:pppp|<product text>`. The entry of the USB id and the
   text comes first.
4. A row of the local record and a `cameras` row of the evidence file can hold `product`. A row with no `product`
   has the product `null`. `camera_checks.mark_devices` takes a function `product(device)` from its caller.
5. `SCHEMA` is `skellycertify.report/1.13.0-alpha.2`. A `camera` summary item has `product`. The plan gives
   `product` in `details.cameras`, `details.unchecked` and `details.opencv.cameras`.
6. The skip of the OpenCV block after a wedge still compares the USB id alone.
7. The autouse fixture of the certify tests gives each test the product text `null`. T-CERT-300 to T-CERT-304 give
   product texts.

## Reason

- The user asked on 2026-12-14 that skellycertify and the camera calibrations identify a camera the same way, with
  the naming of the calibration submission plan: the USB id and the filtered firmware product text.
- Many cameras of different makes share one generic USB id. A key of the USB id alone mixes their results.
- The mark keeps each check name inside the pattern of the contract and holds no product text, so a label has no
  space and no character that the pattern refuses. Six hex digits after a hyphen are not a serial number by 9.4
  step 6.
- The detection of the server and a certify run must give one model the same key. Both use the same filter and the
  user name and host name of the machine as private terms.
- A wedged camera must not let the OpenCV block open a camera that can be the same unit. The USB id alone is the
  safe side.
- The older tests check other rules. A product text `null` keeps their labels and their models.

## Consequences

- A model with a product text shows as not checked one time after the change, because its older record row has no
  `product`.
- The detection of the server on Windows reads the firmware text of each camera one more time.
- The longest check name grows from 75 to 80 characters. The limit of the contract is 128.
- The report uses a pre-release schema until skellyspecs accepts ABF7 and releases 1.13.0.

## Alternatives rejected

- The product text itself in the label. It can hold spaces and other characters that the pattern of a check name
  refuses.
- A number for each product text in the order of detection. The number of one model would change with the cameras
  that are plugged in.
- A product text with no private terms for the record key. The record and the report would then give one model two
  keys.

## Open work

[open-work.md](../open-work.md)
