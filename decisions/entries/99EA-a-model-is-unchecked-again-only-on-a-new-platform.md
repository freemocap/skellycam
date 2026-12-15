# 99EA — A camera model is unchecked again only on a new platform

**Status:** proposed, 2026-12-14 (agent, from the answers of the user of 2026-12-14). Items 1 and 2 are answers of
the user.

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

Items 3 to 8 are proposed choices of the agent.

3. The platform key is the OS key of the certify contract (`host.os.key`, report-format 3.10 of skellyspecs):
   `windows-11-x86_64`, `macos-15-arm64`, `ubuntu-24.04-x86_64`, `arch-rolling-x86_64`. The contract makes the
   Windows version from the build number (`11` from build 22000), so Windows Server 2025 is `windows-11`. A Linux
   distribution with no `VERSION_ID` is `rolling`. An unknown processor type, or a part that cannot be read, gives
   no key. `camera_checks.current_platform()` makes it.
4. Each new row of `camera_checks.json` gets the field `platform`, and keeps `os_key`. A row has no `platform` when
   the key is null. The format number of the file stays 1, and the replace key of a row stays (device, product,
   backend, OS key, ABI, level).
5. Only `checked` (the pop-up and `details.unchecked`) uses the platform. The local pass of 11.3 keeps the OS key
   of 11.2 ([ADR-J83M](J83M-decisions-of-the-user-on-the-order-of-work-and-on-native-capture-on-linux-and-macos.md)
   rule 6), and the choice of a route from `controls` keeps it too. The shipped file (11.2) and `details.os_key` of
   the report keep the OS key of 11.2.
6. A row with no `platform` counts when the text of its `os_key` before the first space equals that of the OS key
   of this system. A Windows row `11 26H2` thus counts on each Windows 11 feature version, and a macOS row on the
   same major version. A Linux row holds only the kernel version, so it counts only on the same kernel: after a new
   kernel the model is unchecked one time. An old row has no processor type, so it counts for the processor type of
   this system.
7. The app prompt of `specs/certify.md` 11.4 comes at the first detection of a new platform, not of a new OS key.
8. The real platform of this system is used in a run and a plan. `plan()` and `run()` get no new argument; a test
   replaces `current_platform`.
9. The report writes the same key in `host.os.key` (a field of format 1.13.0). So a certify report of Linux or
   macOS gives the key of that system, and the key is not verified there until such a report
   ([`specs/certify.md` 22.2](../../specs/certify.md#222-not-verified)).

[`specs/certify.md` 2.5](../../specs/certify.md#25-checked-camera-models-and-the-local-record-u-a) and
[11.4](../../specs/certify.md#114-the-prompt-for-a-new-os-version-or-camera-a) state the rules.

## Reason

- The user wants no time spent on checks that are not necessary. A regular update seldom changes the UVC driver of
  Windows or macOS, and the person can run the check at any time.
- The contract already has a key of the OS, its main version and the processor type. The start lock of freemocap
  (Q1560) uses the same platform rule, so one key gives one meaning in both apps.
- Item 5: the turn-on of native capture on Linux and macOS is a decision of the user per kernel (J83M rule 6), and
  `uvcvideo` changes by kernel. Q1566 is about the pop-up check of a model only.
- Item 6: no user gets a new unchecked model where the old row can tell the platform (Q1560).

## Consequences

- A broken camera after a regular update gets no automatic check. The certify page still runs it.
- On Linux, an old row of the same kernel but another distribution version counts one time. This is rare and gives
  a missed pop-up only.
- An old macOS row counts after a move of the home folder from an Intel Mac to an Apple silicon Mac, because an old
  row has no processor type.

## Alternatives rejected

- A Windows key `11` from `platform.release()`, as the brief of the lane proposed: the contract key already exists,
  and a second form of the same key would differ on Windows Server.
- Change `os_key` of the record to the platform key: then `os_key` would have two forms in one spec, and the
  local pass of J83M rule 6 would lose the kernel.
- Count each old row as unchecked one time: Q1560 asks that no user gets a new unchecked state where it can be
  avoided.

## Open work

See [open-work.md](../open-work.md).
