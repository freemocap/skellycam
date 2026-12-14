# PAV7 — Choices of the camera model by USB id and product text in certify

**Status:** proposed, 2026-12-14 (agent, from the request of the user of 2026-12-14). Items 8 and 9 are answers of
the user of 2026-12-14.
**Depends on:** skellyspecs ABF7 (accepted on 2026-12-14), https://github.com/domisjustanumber/skellyspecs/blob/e91e1214546b89960811382ffa7cd4492c5beada/certify-reports/decisions/entries/ABF7-format-1-13-0-camera-model-by-usb-id-and-product-text.md

## Decision

Items 1 to 7 and 10 are proposed choices of the agent.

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
   has the product `null` (item 8 gives the exception). `camera_checks.mark_devices` takes a function
   `product(device)` from its caller.
5. `SCHEMA` is `skellycertify.report/1.13.0-alpha.1`. A `camera` summary item has `product`. The plan gives
   `product` in `details.cameras`, `details.unchecked` and `details.opencv.cameras`.
6. The skip of the OpenCV block after a wedge still compares the USB id alone.
7. The autouse fixture of the certify tests gives each test the product text `null`. T-CERT-300 to T-CERT-304 and
   T-CERT-320 to T-CERT-322 give product texts.
8. **Decision of the user, Q1552 (2026-12-14): yes.** A `known-bad` or "can hang" (`wedge-risk`) evidence row that
   gives only a USB id applies to every camera with that id. A `verified` row still needs the exact match.
   [`specs/certify.md` 11.2](../../specs/certify.md#112-the-data-file-u) states the rule.
9. **Decision of the user, Q1553 (2026-12-14): yes.** Reports say 1.13.0-alpha.1. They move to 1.13.0-alpha.2 when
   skellycam also writes the failure facts.
10. When an exact `verified` row and a `known-bad` row with no `product` both exist, the state is `known-bad`.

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
- Item 8: with no such rule, a row with the USB id alone gives `unknown` for the Razer Kiyo Pro and for the generic camera `4c4a:4a55`, because the
  real cameras have a product text. A warning that covers too many cameras is the safe side. A `verified` state that
  covers too many cameras is not.
- Item 9: 1.13.0-alpha.2 adds the failure facts in `facts`
  ([skellyspecs ADR-P5TB](https://github.com/domisjustanumber/skellyspecs/blob/e91e1214546b89960811382ffa7cd4492c5beada/certify-reports/decisions/entries/P5TB-format-1-13-0-failure-facts.md)).
  skellycam writes them in `numbers`. The report of this build holds no other field that alpha.2 adds.
- Item 10: the words of Q1552 are "every camera with that id", and the result is the safe side. A maintainer who
  wants to limit the `known-bad` row to one model gives it a `product`.
- The older tests check other rules. A product text `null` keeps their labels and their models.

## Consequences

- A model with a product text shows as not checked one time after the change, because its older record row has no
  `product`.
- The detection of the server on Windows reads the firmware text of each camera one more time.
- The longest check name grows from 75 to 80 characters. The limit of the contract is 128.
- The report uses a pre-release schema until a program release writes 1.13.0.
- No code reads `limits` of the evidence file. The code that shows them must obey item 8.

## Evidence

The product texts of the example rows of `specs/certify.md` 11.2, read from the USB device descriptors (`iProduct`) of
the lab cameras on Windows on 2026-11-11, one run: `046d:085c` "C922 Pro Stream Webcam", `1532:0e05` "Razer Kiyo Pro",
`4c4a:4a55` "USB Composite Device". The filter of 9.4 keeps each text. The run is in the research data of branch
`dom/research`.

## Alternatives rejected

- The product text itself in the label. It can hold spaces and other characters that the pattern of a check name
  refuses.
- A number for each product text in the order of detection. The number of one model would change with the cameras
  that are plugged in.
- A product text with no private terms for the record key. The record and the report would then give one model two
  keys.

## Open work

[open-work.md](../open-work.md)
