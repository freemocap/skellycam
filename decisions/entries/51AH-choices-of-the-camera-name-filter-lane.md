# 51AH — Choices of the camera-name filter lane

**Status:** absorbed into [`specs/certify.md#94-privacy-and-camera-names-u-a`](../../specs/certify.md#94-privacy-and-camera-names-u-a), 2026-12-08 (commit to dom/speed-f8-near; was proposed, accepted 2026-12-08 by the user as a group, Q1320, [ADR-JHK0](JHK0-decisions-of-the-user-of-2026-12-08-q1243-q1252-and-q1261.md) rule 6).

## Decision

The user decided Q1197 ([ADR-XM55](XM55-decision-of-the-user-build-the-camera-name-filter-next.md)) and Q1202 to
Q1205 ([ADR-4P4M](4P4M-decisions-of-the-user-on-the-camera-name-filter-q1202-to-q1205.md)).
[`specs/certify.md`](../../specs/certify.md) 9.4 is built. The agent chose these points:

1. **The forms that step 8 adds (Q1204 keeps them):** a device path (`/dev/`, `/mnt/`, `/media/`, `/Volumes/`,
   `/users/`, `/run/`, `/tmp/`, `/var/`, `/private/`, `/proc/`, `/sys/`, any case), a Windows device instance id
   (`USB\`, `PCI\`, `HID\`, `SWD\`, `ROOT\`, `ACPI\`, `USBSTOR\`, `VID_vvvv`) and a location path (`PCIROOT(`,
   `USBROOT(`, `ACPI(`).
2. **Step 2 (Q1203):** the ranges of `Default_Ignorable_Code_Point` of `DerivedCoreProperties.txt`, Unicode 15.1, as
   an explicit list: the standard library has no such property.
3. **Step 5:** U+02BC counts as `'`, as U+2019 does (Q1202).
4. **Spaces** are joined again and removed at the ends after steps 5, 6 and 7.
5. **A word of steps 9 and 10** is a run of letters, marks and numbers, so `HD Camera A1` keeps the user name `a`
   out (T-CERT-94). Rule 2 keeps its own word.
6. **The firmware text.** Windows: `DEVPKEY_Device_BusReportedDeviceDesc` of the USB device (the parent of an
   `&MI_` interface). Linux: `product` of the first folder above the video interface with `idProduct`. macOS: `USB
   Product Name` of the `IOUSBHostDevice` of the location ID. A text that cannot be read gives `Camera vvvv:pppp`.
7. **One place:** `catalog.camera_name`. The OpenCV block tests the Apple words of the detection name first (10.8).
8. **The record key** is the raw display name; one row for each raw name with the item of the one model
   `nousb-nousb` (T-CERT-127).
9. **The list of known cameras** loads one time. A missing, damaged or wrongly formed file gives no list and one log
   line with no path. Its checker is in the test. `pyproject.toml` (package data) and `skellycam.spec` (`datas`,
   as for `build_info.json`) ship it.
10. **Tests:** the seam `catalog.firmware_text`; autouse fixtures give a fake its detection name as its firmware
    text and give no terms of the machine.
11. **The check `<label>:firmware-text`** of 9.4 is specified, not built.
12. **Not built:** `name_usb` and `details.cameras` (T-CERT-95); T-CERT-146, which needs the contract file in the
    tests.

## Reason

1. 9.4 forbids these forms; the patterns of the contract miss them. 2. An explicit list with its source is exact.
3. U+02BC is the same mark in some fonts. 4. A name has no double space. 5. The rule needs `A1` as one word.
6. The iProduct string is on the USB device. 7. One function cannot give two names. 8. One fixed key would merge
the cameras (2.5). 9. A bad shipped file must not stop certify or log the install path. 10. No test reads a real
device or name. 11. The read is not verified on hardware. 12. A separate, larger build.

## Consequences

- An earlier row keyed `nousb:<cleaned name>` matches only when it equals the raw name. Else the camera is
  unchecked one time; the old row stays (2.5 has no migration).
- Known limits, not fixed (placeholders only): a person's name that is not the user name; a serial under 8
  characters or with a separator; a user name of 1 or 2 code points inside a CJK run; accent and Turkish `i` forms
  (`Jurgen` for `Jürgen`, `İ`); the user name split across words (`Some One`); other separators in the host name
  (`box 42`, `box_42`); a word all in a look-alike script; forms with no pattern (a hub chain, a dotted MAC
  `001a.2b3c.4d5e`, IPv6, `name(at)example.com`); Android phone names; a Japanese word of kana and kanji is refused.
  The rule cost grows with the square of the text, but step 7 keeps the result short and the firmware text of USB
  is at most 126 characters. The Windows CfgMgr calls have no time bound, as in `usb_link`.

## Alternatives rejected

- The filter on the display name of the OS: 9.4 forbids it.
- A refusal of a separated serial: it would remove model names.

## Open work

[open-work.md](../open-work.md)
