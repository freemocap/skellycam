# 99EA — A camera model is unchecked again only on a new platform

**Status:** absorbed into [`specs/certify.md#25-checked-camera-models-and-the-local-record-u-a`](../../specs/certify.md#25-checked-camera-models-and-the-local-record-u-a), [`specs/certify.md#112-the-data-file-u`](../../specs/certify.md#112-the-data-file-u), [`specs/certify.md#114-the-prompt-for-a-new-platform-or-camera-a`](../../specs/certify.md#114-the-prompt-for-a-new-platform-or-camera-a), [`specs/certify.md#206-public-calls-for-freemocap-q790-q792`](../../specs/certify.md#206-public-calls-for-freemocap-q790-q792), [`specs/certify.md#232-not-verified`](../../specs/certify.md#232-not-verified), 2026-12-16 (commit to dom/absorb-entries; was accepted, 2026-12-15 (user, Q1634; commit to dom/accept-entries); was proposed, 2026-12-14 (agent, from
the answers of the user of 2026-12-14)). Items 1 and 2 are answers of the user. The user answered Q1595 "yes" on
2026-12-15, word for word: "Native capture on Linux and macOS after an OS update ... No, keep native capture per
kernel. ... The cost is one certify prompt after each Linux kernel update, and macOS only changes on a major
version." Thus the first rule of item 5 is a decision of the user: the local pass of 11.3 keeps the OS key of 11.2
(J83M rule 6). The user accepted items 3 to 10 by Q1634, word for word: "Q1566, Q1560 and the first rule of item 5
(Q1595) are yours. The lane chose items 3–10 (platform key = host.os.key; new rows get `platform` and keep `os_key`;
the rest of item 5; old rows with no `platform` count by OS name on Windows and macOS; app prompt at first detection
of a new platform; plan and run use the real platform with no new argument; the report writes the same key in
host.os.key, format 1.13.0; skellycam.platform_key() gives the key to FreeMoCap). Yes: accept items 3–10 and mark
99EA accepted." The user answered "Q1628 to Q1636 yes" on 2026-12-15.

## Decision

1. **Decision of the user, Q1566 (2026-12-14): yes.** The question, word for word: "When to check a model again:
   Only for a new main system version, such as Windows 11 to 12, macOS 15 to 16 or Ubuntu 24.04 to 26.04. That's
   the same "platform" rule as the lock (Q1560). Yearly Windows updates and new Linux kernels would no longer reset
   it. If such an update breaks a camera, the app won't ask by itself, but anyone can still run the check." This
   changes the first answer of item 4 of
   [ADR-BVK7](BVK7-certify-rulings-of-the-user-one-test-one-row.md) ("A new OS version makes each model unchecked
   again"). Each other rule of ADR-BVK7 stays.
2. **Decision of the user, Q1560 (2026-12-14): yes.** "The platform is the OS, its main version and the processor
   type. Examples: Windows 11, macOS 15, Ubuntu 24.04; x86_64, arm64. A regular system update, for example Windows
   11 25H2 to 26H2, is the same platform." An existing record that has the same platform counts.

Items 3 to 10 are choices of the agent. The user accepted them by Q1634.

3. The platform key is the OS key of the certify contract (`host.os.key`, report-format 3.10 of skellyspecs):
   `windows-11-x86_64`, `macos-15-arm64`, `ubuntu-24.04-x86_64`, `arch-rolling-x86_64`. The contract makes the
   Windows version from the build number (`11` from build 22000), so Windows Server 2025 is `windows-11`. A Linux
   distribution with no `VERSION_ID` is `rolling`. An unknown processor type, or a part that cannot be read, gives
   no key. `camera_checks.current_platform()` makes it. skellycam had no writer of `host.os.key` before, so this
   is its one implementation. The processor type is `platform.machine()`, as in `_os_key` of
   `skellytracker/certification.py`. On Windows, CPython 3.13 reads the processor of the system through WMI, so an
   x64 Python on Windows on Arm gives `arm64`; on macOS, a Python under Rosetta 2 gives `x86_64`. Both are not
   verified.
4. Each new row of `camera_checks.json` gets the field `platform`. It keeps `os_key`. When the key is null (for
   example on a 32-bit Arm Linux), the row has no `platform`. Such a row uses the rule of item 6. Thus the model is
   not unchecked at each start. The file format stays 1. The replace key of a row does not change.
5. Only `checked` (the pop-up and `details.unchecked`) uses the platform. The local pass of 11.3 keeps the OS key
   of 11.2 ([ADR-J83M](J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md)
   rule 6), and the choice of a route from `controls` keeps it too. The shipped file (11.2) and `details.os_key` of
   the report keep the OS key of 11.2.
6. A row with no `platform` counts on Windows and macOS when the text of its `os_key` before the first space
   equals that of the OS key of this system. Thus a Windows row `11 26H2` counts on each Windows 11 feature version.
   A macOS row counts on the same major version. A Linux row (backend `v4l2`) always counts, because a new kernel
   must not reset it (Q1566). The risk: after an upgrade of the distribution, an old Linux row still counts, and the
   person does not get the pop-up for that model one time. An old row has no processor type. It counts for the
   processor type of this system, because the record is in the home folder of one machine.
7. The app prompt of `specs/certify.md` 11.4 comes at the first detection of a new platform, not of a new OS key.
8. The real platform of this system is used in a run and a plan. `plan()` and `run()` get no new argument; a test
   replaces `current_platform`.
9. The report writes the same key in `host.os.key` (a field of format 1.13.0). So a certify report of Linux or
   macOS gives the key of that system, and the key is not verified there until such a report
   ([`specs/certify.md` 23.2](../../specs/certify.md#232-not-verified)).
10. `skellycam.platform_key()` gives the key to freemocap
    ([`specs/certify.md` 20.6](../../specs/certify.md#206-public-calls-for-freemocap-q790-q792) item 5), so the start
    check of freemocap and the record of checked models use one value.

[`specs/certify.md` 2.5](../../specs/certify.md#25-checked-camera-models-and-the-local-record-u-a),
[20.6](../../specs/certify.md#206-public-calls-for-freemocap-q790-q792) and
[11.4](../../specs/certify.md#114-the-prompt-for-a-new-platform-or-camera-a) state the rules.

## Reason

- The user wants no time spent on checks that are not necessary.
- The contract already has this key, and the start lock of freemocap (Q1560) uses the same rule.
- Item 5: the turn-on of native capture on Linux and macOS is a decision of the user per kernel (J83M rule 6), and
  `uvcvideo` changes by kernel. Q1566 is about the pop-up check of a model only.
- Item 6: no user gets a new unchecked model where the old row can tell the platform (Q1560).

## Consequences

- A broken camera after a regular update gets no automatic check. The certify page still runs it.
- A missed pop-up, one time: an old Linux row after an upgrade of the distribution, and an old macOS row after a
  move of the home folder from an Intel Mac to an Apple silicon Mac.

## Alternatives rejected

- A Windows key `11` from `platform.release()`: a second form of the contract key, other on Windows Server.
- Change `os_key` of the record to the platform key: then `os_key` would have two forms in one spec, and the
  local pass of J83M rule 6 would lose the kernel.
- A null key that never matches, so that each model is unchecked on such a system: the pop-up would then come at
  each start of the app for each model, and the check would never end it.
- Count an old row only when it holds the processor type: no old row holds it (`abi` is the width of the process),
  so each model would be unchecked one time, against Q1560.
