"""The certify report file: one Markdown file that merges module reports (skellycertify report format 1.13.0-alpha.3,
section 4).

`build_report_file()` is pure: the same module reports, note and app block give the same bytes, so the file the
person views is the file that is sent. It refuses a file that breaks privacy rules 1 to 11 of section 6, the rules
the relay checks, and a file that `private_value()`, the second guard, refuses (ADR-7E3C); `scrub_note()`
applies rules 12 and 13 to the person's note before the file is built, and `clean_note()` (rules 18 and 20) cleans
whatever note reaches `build_report_file()`. At hand-in, `build_shareable_report_file()` leaves out each module report
that these checks refuse alone and builds the file from the others (ADR-4ZPY).

The file declares 1.13.0-alpha.3, the format of its layout: the system list has `- Recording disk:` when a module has
`host.recording_disk`, and the component table also has a row for each `platform`, `codec` and `usb-controller` item
(format 1.13.0, 4.2 parts 3 and 6). Part 8 shows the text for the person of each reason code (`reason_text()`, format
1.12.0, 5.3 and 5.4; from 1.13.0 the package's template file). Each module report keeps its own schema id: a module of
an older 1.x report (one kept from an earlier version of a package) is a module the reader of major version 1 accepts (spec 8),
and the JSON block holds each report as its package wrote it.
"""

import getpass
import importlib.util
import json
import re
import socket
import textwrap
import tomllib
import unicodedata
from functools import cache
from pathlib import Path

from .app import current

SCHEMA = "skellycertify.report/1.13.0-alpha.3"  # the file declares the format of its Markdown layout (spec 4.1, 4.2)
NOTE_MAX_CHARS = 2000
DISK_KINDS = {"nvme": "NVMe", "ssd": "SSD", "hdd": "HDD", "usb": "USB disk", "network": "network disk"}  # format 1.13.0, 4.2
CREATED_UTC = re.compile(r"^(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})Z$")

# Privacy rules 1 to 11 (report-format.md section 6), as skellycertify relay/src/privacy.js checks them.
PATH_RE = re.compile(r"(?:\b[A-Za-z]:[\\/]|\\\\[^\\\s]|/(?:home|Users|root)/|~[\\/])", re.ASCII)
PRIVATE_KEYS = frozenset({"hostname", "host_name", "node", "user", "username", "user_name", "email", "serial",
                          "serial_number", "uuid", "mac", "mac_address", "bus_id", "pci_bus_id", "luid", "ip",
                          "ip_address"})
PCI_RE = re.compile(r"\b(?:[0-9a-fA-F]{4}:)?[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]\b", re.ASCII)
MAC_RE = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b", re.ASCII)
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?"
                      r"(?:\.[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?)*\.[A-Za-z]{2,}", re.ASCII)
MEDIA_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".mp4", ".avi", ".mkv", ".mov",
                    ".webm", ".wav", ".mp3", ".flac")
REASON_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
TRACEBACK = "Traceback (most recent call last)"
NOTE_PATH_RE = re.compile(PATH_RE.pattern + r"[^\s\"'|,;]*", re.ASCII)
# Rules 17, 18 and 20 as relay/src/privacy.js and issue.js state them (re.ASCII: JavaScript's \b and \d without `u`).
NOTE_KEPT = frozenset(" \n.,:;_+=()'%/?·-")  # rule 18, besides the Unicode categories L, M and N
LINK_RE = re.compile(r"://|www\.", re.ASCII | re.IGNORECASE)
MARKUP_RE = re.compile(r"(\])(?=[(:])|(:)(?=//)|(www)(?=\.)", re.ASCII | re.IGNORECASE)  # rule 17 less `<`
IPV4_PART = r"(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)"
IPV4_RE = re.compile(rf"\b(?:{IPV4_PART}\.){{3}}{IPV4_PART}\b", re.ASCII)
# the second guard (ADR-7E3C): private values of a module report that rules 1 to 11 let through.
DEVICE_ID_RE = re.compile(r"\b[A-Z0-9]+\\(?:VID|VEN)_[0-9A-F]{4}[^\\\s]*\\\S", re.ASCII | re.IGNORECASE)
LOCATION_RE = re.compile(r"\b(?:PCIROOT|USBROOT|ACPI)\(", re.ASCII | re.IGNORECASE)
HOME_RE = re.compile(r"/(?:home|users|root)/", re.ASCII | re.IGNORECASE)
# Four parts alone (not in a longer dotted run), the first 10 or more: `1.10.0.1` and `6.8.0.45` are versions here.
ADDRESS_RE = re.compile(rf"(?<![\w.])(?:[1-9]\d|1\d\d|2[0-4]\d|25[0-5])(?:\.{IPV4_PART}){{3}}(?!\w|\.\d)", re.ASCII)
NAME_INSIDE_MIN = 5  # a shorter name matches only as a whole word, as in the note scrub
NOT_PRIVATE_NAMES = frozenset({"localhost", "user", "admin", "administrator", "test", "runner", "runneradmin", "ubuntu",
                               "debian", "fedora", "raspberrypi"})


class ReportFileError(ValueError):
    """The file cannot be made: `code` is `bad-note`, `bad-module`, `privacy-rule` (`rule` holds the rule number) or
    `private-data`. For the last two, `detail` is a sentence for the person that names the report (or the note), the
    place and the kind, never the value."""

    def __init__(self, code: str, detail: str, rule: int | None = None):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.rule = rule


def _host_names() -> list[str]:
    """This host's user name, host name and the first label of a dotted host name, the longest first."""
    names = set()
    for read in (getpass.getuser, socket.gethostname):
        try:
            name = read()
        except Exception:  # an unreadable name cannot be in a text through this host
            continue
        names.update((name, name.split(".")[0]) if read is socket.gethostname else (name,))
    return sorted((name for name in names if name), key=len, reverse=True)


def scrub_note(note: str | None) -> str | None:
    """The note with paths as `<path>` and this host's user and host names as `<private>` (rules 12 and 13)."""
    if note is None or not note.strip():
        return None
    note = NOTE_PATH_RE.sub("<path>", note.strip().replace("\r\n", "\n").replace("\r", "\n"))
    for name in _host_names():
        note = re.sub(rf"(?<!\w){re.escape(name)}(?!\w)", "<private>", note, flags=re.IGNORECASE)
    return note


def _private_kind():
    """The test of the second guard (ADR-7E3C): `kind(text, key)` gives the kind of private value in `text`, or
    None."""
    names = [rf"(?<!\w){re.escape(name)}(?!\w)" if len(name) < NAME_INSIDE_MIN else re.escape(name)
             for name in _host_names() if name.lower() not in NOT_PRIVATE_NAMES]
    names_re = re.compile("|".join(names), re.IGNORECASE) if names else None

    def kind(text: str, key: str) -> str | None:
        if names_re and names_re.search(text):
            return "this system's user name or host name"
        if DEVICE_ID_RE.search(text):
            return "a Windows device instance id"
        if LOCATION_RE.search(text):
            return "a device location path"
        if HOME_RE.search(text):
            return "a home folder path"
        if "version" not in key.lower() and ADDRESS_RE.search(text):
            return "an IPv4 address"
        return None
    return kind


def _report_name(module: object, index: int) -> str:
    """"The <package> report", or "Module report <n>" when the package name is not a plain name or is private."""
    package = module.get("package") if isinstance(module, dict) else None
    name = package.get("name") if isinstance(package, dict) else None
    plain = isinstance(name, str) and REASON_RE.match(name) and not _private_kind()(name, "")
    return f"The {name} report" if plain else f"Module report {index + 1}"


def private_value(modules: list[dict]) -> str | None:
    """The sentence for the first key or string value of a module report that the second guard refuses, or None
    (ADR-7E3C). It refuses this host's user or host name (case ignored; also inside a longer word when the name has at
    least `NAME_INSIDE_MIN` characters, else as a whole word; never a name of `NOT_PRIVATE_NAMES`), a Windows device
    instance id with its instance part, a device location path, a home folder path in any case, and an IPv4 address
    (`ADDRESS_RE`, not in the value of a key that holds `version`). The sentence names the report and the place, never
    the value. It never changes a report: the file of another package's report is refused, not rewritten."""
    kind = _private_kind()

    def walk(value: object, where: str, key: str) -> tuple[str, str] | None:
        if isinstance(value, str):
            found = kind(value, key)
            return (where, found) if found else None
        if isinstance(value, list):
            return next(filter(None, (walk(item, f"{where}[{index}]", key) for index, item in enumerate(value))), None)
        if isinstance(value, dict):
            for name, child in value.items():
                if found := kind(str(name), ""):  # the key is not quoted: its parent is the place
                    return f"a key of {where or 'the report'}", found
                if hit := walk(child, f"{where}.{name}" if where else str(name), str(name)):
                    return hit
        return None

    for index, module in enumerate(modules):
        if hit := walk(module, "", ""):
            return (f"{_report_name(module, index)} holds {hit[1]} at {hit[0]}. {current().display_name} does not share it, because "
                    "the report becomes a public issue. The report stays on this system.")
    return None


def _no_ipv4(text: str) -> str:
    """Each IPv4-looking string (rule 20) with its dots as spaces, again until none is left (`1.2.3.4.5.6.7`)."""
    while (spaced := IPV4_RE.sub(lambda match: match.group().replace(".", " "), text)) != text:
        text = spaced
    return text


def clean_note(note: str | None) -> str | None:
    """A clean note (rule 18): each character the relay does not keep as a space, then each `://` and `www.` removed
    until none is left; then no IPv4-looking string (rule 20). The UI mirrors it as `cleanNote` (shared test cases)."""
    if note is None:
        return None
    note = "".join(c if c in NOTE_KEPT or unicodedata.category(c)[0] in "LMN" else " " for c in note)
    while LINK_RE.search(note):
        note = LINK_RE.sub("", note)
    return _no_ipv4(note)


def _string_rule(text: str, media_name: bool = False) -> int:
    """The lowest rule that one string breaks, or 0. `media_name`: the `name` of a `test_media` item, exempt from rule 7
    (format 1.7.0, 3.9)."""
    if PATH_RE.search(text):
        return 1
    if PCI_RE.search(text):
        return 3
    if MAC_RE.search(text):
        return 4
    if EMAIL_RE.search(text):
        return 5
    if len(text) > NOTE_MAX_CHARS:
        return 6
    if not media_name and text.lower().endswith(MEDIA_EXTENSIONS):
        return 7
    if TRACEBACK in text:
        return 10
    return 0


RULE_KINDS = {1: "a file path", 2: "a field for a host name, user name, email, serial number, hardware id or network address",
              3: "a PCI bus address", 4: "a MAC address", 5: "an email address",
              6: f"a text of more than {NOTE_MAX_CHARS} characters", 7: "a media file name", 8: "an image link",
              9: "a reason that is not a short code", 10: "a Python traceback",
              11: f"a note of more than {NOTE_MAX_CHARS} characters"}
SUMMARY_PART = "the summary part"  # the place of a hit in the Markdown lines
MODULE_PLACE = re.compile(r"^(a key of )?modules\[(\d+)\]\.?")


def _privacy_hit(markdown_lines: list[str], data: dict) -> tuple[int, str] | None:
    """The lowest privacy rule (1 to 11) that the file breaks, as the relay computes it, and the first place that breaks
    it (`modules[1].summary[2].name`, `a key of modules[0].details`, `note` or `SUMMARY_PART`), or None. A place never
    holds a key that breaks a rule or the second guard: below such a key the place stops at `a key of <parent>`."""
    found = []
    private = _private_kind()
    # The items directly in the `test_media` list of a module, as the relay finds them (by identity, not by value).
    media_items = {id(item) for module in data.get("modules") or () if isinstance(module, dict)
                   and isinstance(module.get("test_media"), list) for item in module["test_media"]}

    def walk(value: object, where: str, fixed: bool = False) -> None:
        if isinstance(value, str):
            found.append((_string_rule(value), where))
        elif isinstance(value, list):
            for index, item in enumerate(value):
                walk(item, where if fixed else f"{where}[{index}]", fixed)
        elif isinstance(value, dict):
            for key, child in value.items():
                rule = _string_rule(key)
                hidden = fixed or bool(rule) or bool(private(key, ""))
                place = (where if fixed else f"a key of {where or 'the report'}") if hidden \
                    else f"{where}.{key}" if where else key
                found.append((2, place) if key.lower() in PRIVATE_KEYS else (rule, place))
                if key == "reason" and child is not None and not (isinstance(child, str) and REASON_RE.match(child)):
                    found.append((9, place))
                if key == "name" and isinstance(child, str) and id(value) in media_items:
                    found.append((_string_rule(child, media_name=True), place))
                else:
                    walk(child, place, hidden)

    walk(data, "")
    for index, module in enumerate(data.get("modules") or ()):
        reasons = (module.get("evidence") or {}).get("reasons") if isinstance(module, dict) else None
        if isinstance(reasons, list) and not all(isinstance(r, str) and REASON_RE.match(r) for r in reasons):
            found.append((9, f"modules[{index}].evidence.reasons"))
    note = data.get("note")
    if not (note is None or (isinstance(note, str) and len(note) <= NOTE_MAX_CHARS)):
        found.append((11, "note"))
    for line in markdown_lines:
        found.append((_string_rule(line), SUMMARY_PART))
        if "![" in line:
            found.append((8, SUMMARY_PART))
    return min((hit for hit in found if hit[0]), key=lambda hit: hit[0], default=None)


def privacy_rule(markdown_lines: list[str], data: dict) -> int:
    """The lowest privacy rule (1 to 11) that the file breaks, or 0, as the relay computes it."""
    hit = _privacy_hit(markdown_lines, data)
    return hit[0] if hit else 0


def _privacy_refusal(hit: tuple[int, str], modules: list[dict]) -> ReportFileError:
    """The `privacy-rule` refusal of `hit`, with a sentence that names the report (or the note), the place and the kind
    of content, never the value."""
    rule, place = hit
    kind, tail = RULE_KINDS[rule], f"The relay does not accept it (privacy rule {rule})"
    if match := MODULE_PLACE.match(place):
        index = int(match.group(2))
        where = f"at {match.group(1) or ''}{place[match.end():] or 'the report'}"
        return ReportFileError("privacy-rule", f"{_report_name(modules[index], index)} holds {kind} {where}. {tail}, "
                                               "so the report stays on this system.", rule)
    if place == SUMMARY_PART and len(modules) == 1:
        return ReportFileError("privacy-rule", f"{_report_name(modules[0], 0)} holds {kind} in its summary part. "
                                               f"{tail}, so the report stays on this system.", rule)
    if place == "note":
        return ReportFileError("privacy-rule", f"The note holds {kind}. {tail}.", rule)
    where = "in its summary part" if place == SUMMARY_PART else f"at {place}"
    return ReportFileError("privacy-rule", f"The report file holds {kind} {where}. {tail}.", rule)


def _harmless(line: str) -> str:
    """Markdown text that rules 17 and 20 accept: `](`, `]:`, `://` and `www.` split by a space, and an IPv4-looking
    string (a four-part version, say) with spaces for dots. Only the readable part changes; the JSON keeps each value."""
    return _no_ipv4(MARKUP_RE.sub(r"\1\2\3 ", line))


def _cell(value: object) -> str:
    """One table cell or value of a line: one line, a `|` escaped, no `<` or `>` (rule 17: `<private>` shows as
    `private`), harmless."""
    return _harmless(" ".join(str("" if value is None else value).split()).replace("|", "\\|").replace("<", "").replace(">", ""))


def _row(cells: list[str]) -> str:
    return "|" + "|".join(f" {cell} " if cell else " " for cell in cells) + "|"


# Part 8 (format 1.12.0): the texts of the common codes of a check or a section (5.3); `None` is a note for the team,
# which gives no row. A copy of the contract's table: a test compares it with the skellycertify checkout when present.
COMMON_TEXTS = {"timed-out": "The check took longer than its time limit.", "crashed": "The check stopped with an error.",
                "raised": "The check stopped with an unexpected error.",  # from 1.13.0 (skellyspecs ADR-9BCA)
                "bad-output": "The check gave a result that cannot be read.",
                "hung-at-exit": "The check did not close after it finished.",
                "cancelled": "The run was cancelled before this check ended.", "gpu-busy": "Another task used the GPU.",
                "cameras-busy": "Another app used the cameras.", "interrupted": "The run stopped before it ended.",
                "not-selected": "This check was not selected for the run.", "not-built": None,
                "over-budget": "The time limit of the run ended before this check."}
NO_TEXT = "did not pass a check"  # a code with no text (format 1.12.0, 4.2 part 8)
TEXT_MAX_CHARS = 200
TEAM_NOTE = "A note for the team"  # a text cell that starts so marks the code as a note for the team (as 5.3 does)
EXCEPTION_CODE = re.compile(r"^[A-Z][A-Za-z0-9_]*$")  # an exception class name as the code; the app's codes are lower case
PACKAGE_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")  # a top-level import name: `find_spec` runs no package code


def text_ok(text: object) -> bool:
    """A text for the person that part 8 can show (format 5.4): at most 200 characters, only the characters of rule 18
    (no line feed) and no `://` or `www.`: so rule 17 holds, as rule 18 allows no `<` and no `]`."""
    return isinstance(text, str) and 0 < len(text) <= TEXT_MAX_CHARS and not LINK_RE.search(text) and all(
        c in NOTE_KEPT and c != "\n" or unicodedata.category(c)[0] in "LMN" for c in text)


def code_texts(path: Path) -> dict[str, str | None]:
    """The texts for the person of a package's list of reason codes (format 5.4): the rows of each Markdown table whose
    header has the cells `Code` and `Text for the person`. A text that starts with `TEAM_NOTE` gives `None`. A form of a
    code (`ep-<code>`) and a text that `text_ok()` refuses are left out, so they show `NO_TEXT`. No file gives `{}`."""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return {}
    texts, columns = {}, None
    for line in lines:
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")] if line.lstrip().startswith("|") else None
        if cells is None:
            columns = None
        elif "Code" in cells and "Text for the person" in cells:
            columns = cells.index("Code"), cells.index("Text for the person")
        elif columns and len(cells) > max(columns) and REASON_RE.match(code := cells[columns[0]].strip("`")):
            text = cells[columns[1]]
            if text.startswith(TEAM_NOTE):
                texts[code] = None
            elif text_ok(text):
                texts[code] = text
    return texts


TEMPLATE_FILE = "certify-templates.toml"  # format 1.13.0, 5.4: the package's template file is its list of codes


def template_texts(path: Path, package: str) -> dict[str, str | None] | None:
    """The texts for the person of a package's template file (format 1.13.0, 5.4; skellyspecs `failure-text.md`): the
    `text` of each entry of `codes`, `None` for an entry with a `team_note`. A text that `text_ok()` refuses is left
    out, so it shows `NO_TEXT`. None when the file is absent, cannot be read or names another package."""
    try:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
        return None
    codes = data.get("codes")
    if data.get("package") != package or not isinstance(codes, dict):
        return None
    texts = {}
    for code, entry in codes.items():
        if not (isinstance(entry, dict) and REASON_RE.match(code)):
            continue
        if "team_note" in entry:
            texts[code] = None
        elif text_ok(entry.get("text")):
            texts[code] = entry["text"]
    return texts


@cache
def package_texts(name: str) -> dict[str, str | None]:
    """The texts of the package that owns a code: the app's own texts (`CertifyApp.own_reason_texts`), else the
    package's template file `certify-templates.toml` in its package folder or the folder above it (its repository in a
    source tree), else its `<package folder>/REASON_CODES.md` (format 1.12.0; skellytracker, skellycam). Read once, so the
    file the person views is the file that is sent. A package that is not installed, or a list with no texts yet, gives `{}`."""
    app = current()
    if name == app.name:
        return {code: text for code, text in app.own_reason_texts.items() if text is None or text_ok(text)}
    if not PACKAGE_NAME.match(name):
        return {}
    try:
        spec = importlib.util.find_spec(name)
    except (ImportError, ValueError):
        return {}
    folders = list(spec.submodule_search_locations or ()) if spec else []
    if not folders:
        return {}
    for folder in (Path(folders[0]), Path(folders[0]).parent):
        texts = template_texts(folder / TEMPLATE_FILE, name)
        if texts is not None:
            return texts
    return code_texts(Path(folders[0]) / "REASON_CODES.md")


def reason_text(package: object, code: object) -> str | None:
    """The `Reason` cell of part 8 (format 1.12.0): the text of a common code (5.3), else the text of the package that
    owns the code (5.4), else `NO_TEXT`; `None` for a note for the team (no row). The app writes `reason-lost` into
    the report of another package (`crash_record.py`), so the app's text applies to it. An exception class name as a
    code of the app has the app's `exception_text` (owner, Q325)."""
    if code in COMMON_TEXTS:
        return COMMON_TEXTS[code]
    app = current()
    owner = app.name if code == "reason-lost" else package
    texts = package_texts(owner) if isinstance(owner, str) else {}
    if code in texts:
        return texts[code]
    if owner == app.name and isinstance(code, str) and EXCEPTION_CODE.match(code):
        return app.exception_text
    return NO_TEXT


SKIPPED = {"busy": "skipped (busy)", "reviewed": "skipped (already reviewed)", "not-installed": "skipped (not installed)",
           "declined": "skipped (declined)"}  # `declined`: format 1.9.0


def _result(item: dict) -> str:
    """The display of a summary item's result (spec 4.2): `record` for `record-only`, `skipped (<why>)` for `skipped`."""
    result = item.get("result")
    if result == "skipped":
        return SKIPPED.get(item.get("reason"), "skipped")
    return "record" if result == "record-only" else _cell(result)


def _figure(value: object) -> str:
    """A benchmark number with one decimal place."""
    return f"{value:.1f}" if isinstance(value, (int, float)) and not isinstance(value, bool) else _cell(value)


def gpu_display_name(name: object) -> str:
    """A GPU name for the Markdown only (spec 4.2 display names): `NVIDIA GeForce RTX 3070` -> `NVIDIA RTX 3070`."""
    return _cell(re.sub(r"\((?i:R|TM)\)|\b(?:GeForce|Radeon|Arc|Graphics|GPU|Series)\b", " ", str(name or "")))


def cpu_display_name(name: object) -> str:
    """A CPU name for the Markdown only: no (R), (TM), generation prefix, clock speed or core-count suffix."""
    return _cell(re.sub(r"\((?i:R|TM)\)|\b\d+(?:st|nd|rd|th) Gen\b|\b(?:CPU )?@ ?[\d.]+ ?GHz|\b\d+-Core Processor\b",
                        " ", str(name or "")))


def os_display_name(label: object) -> str:
    """`os.label` without the edition words `Home` and `Pro`."""
    return _cell(re.sub(r"\b(?:Home|Pro)\b", " ", str(label or "")))


def _gb(size: object) -> str:
    return f"{round(size / 2**30)} GB" if isinstance(size, int) and size >= 2**30 else ""


def _disk(disk: dict) -> str:
    """`host.recording_disk` for the Markdown (format 1.13.0, 4.2 display names): `NVMe, 1450 MiB/s`, or the kind alone."""
    speed = disk.get("write_mib_s")
    kind = DISK_KINDS.get(disk.get("kind"), "unknown")
    return f"{kind}, {speed} MiB/s" if isinstance(speed, int) and not isinstance(speed, bool) else kind


def _host_lines(hosts: list[dict]) -> list[str]:
    """The one system list of the file (spec 4.2 item 3): each value from the first host that has its key."""
    os_label = next((host["os"]["label"] for host in hosts if (host.get("os") or {}).get("label")), None)
    cpu = next((host["cpu"]["name"] for host in hosts if (host.get("cpu") or {}).get("name")), None)
    ram = next((_gb(host["memory_bytes"]) for host in hosts if _gb(host.get("memory_bytes"))), None)
    disk = next((_disk(host["recording_disk"]) for host in hosts if isinstance(host.get("recording_disk"), dict)), None)
    return [line for line in (os_label and f"- OS: {os_display_name(os_label)}", cpu and f"- CPU: {cpu_display_name(cpu)}",
                              ram and f"- RAM: {ram}", disk and f"- Recording disk: {disk}") if line]


def _gpu_cell(gpu: dict) -> str:
    return " ".join(filter(None, (gpu_display_name(gpu.get("name")), _gb(gpu.get("vram_bytes")))))


def incomplete(module: dict) -> bool:
    """The module's run did not end: its evidence reasons hold `cancelled` or `interrupted` (spec 4.2 part 2)."""
    reasons = (module.get("evidence") or {}).get("reasons") or ()
    return "cancelled" in reasons or "interrupted" in reasons


def _markdown(modules: list[dict], note: str | None, app: dict | None, created: str) -> list[str]:
    """The Markdown part before `## Data`: the short summary for a person (spec 4.2 parts 1 to 9)."""
    def run(module: dict) -> str:
        package = module.get("package") or {}
        return f"{_cell(package.get('name'))} {_cell(package.get('version'))} · {_cell(module.get('kind'))} run"

    def validity(module: dict) -> str:
        evidence = module.get("evidence") or {}
        reasons = evidence.get("reasons") or ()
        unfinished = "incomplete · " if incomplete(module) else ""
        if evidence.get("valid"):
            return unfinished + "valid as evidence"
        return unfinished + "not valid as evidence: " + ", ".join(_cell(reason) for reason in reasons)

    def when(time: str) -> str:
        return f"{time[:10]} {time[11:16]} UTC"

    lines = ["# Certify report", ""]
    if app is None and len(modules) == 1:
        lines += [f"{run(modules[0])} · {when(modules[0]['created_utc'])} · {validity(modules[0])}", ""]
    else:
        lines += [" · ".join(([f"{_cell(app.get('name'))} {_cell(app.get('version'))}"] if app else []) + [when(created)]),
                  "", *(f"- {run(module)} · {validity(module)}" for module in modules), ""]
    hosts = [module.get("host") or {} for module in modules]
    lines += [*_host_lines(hosts), ""]
    # The writer prints the summary items; it never computes them from checks (spec 3.7).
    items = [(index, item) for index, module in enumerate(modules) for item in module.get("summary") or ()
             if isinstance(item, dict)]
    def gpu_of(index: int, item: dict) -> str:  # the GPU of the same module report whose id is `device`; `-` for none
        device = item.get("device")
        gpus = {gpu.get("id"): gpu for gpu in hosts[index].get("gpus") or ()}
        return _gpu_cell(gpus.get(device, {"name": device})) if device else "-"

    eps = []
    for index, item in items:
        if item.get("group") != "ep":
            continue
        cell = gpu_of(index, item)
        eps.append(_row([cell, _cell(item.get("name")), _result(item)]))
        eps += [_row([cell, f"{_cell(item.get('name'))} GPU decode", _result(decode)])
                for other, decode in items if other == index and decode.get("group") == "gpu-jpeg"
                and (decode.get("name"), decode.get("device")) == (item.get("name"), item.get("device"))]
    named = {item.get("device") for _, item in items if item.get("group") == "ep"}
    unchecked = {}  # spec 4.2 item 4: one `not checked` row for each GPU id of the file that no `ep` item names
    for host in hosts:
        for gpu in host.get("gpus") or ():
            if gpu.get("id") not in named:
                unchecked.setdefault(gpu.get("id"), _row([_gpu_cell(gpu), "", "not checked"]))
    eps += unchecked.values()
    if eps:
        lines += ["| GPU | Module | Result |", "|---|---|---|", *eps, ""]
    benchmarks = [_row([gpu_of(index, item), _cell(item.get("name")), _cell(item.get("stage")), _figure(item.get("ms_per_frame")),
                        _figure(item.get("fps"))]) for index, item in items if item.get("group") == "benchmark"]
    if benchmarks:
        lines += ["| GPU | Module | Stage | ms/frame set | Frame sets/s |", "|---|---|---|---|---|", *benchmarks, ""]
    def component_cell(index: int, item: dict) -> str:  # format 1.13.0, 4.2 part 6
        if item.get("group") == "usb-controller":
            return f"USB controller {_cell(item.get('device'))}"
        if item.get("group") == "codec" and item.get("device"):
            return f"{_cell(item.get('name'))} on {gpu_of(index, item)}"
        return _cell(item.get("name"))

    components = [_row([component_cell(index, item), _result(item)]) for index, item in items
                  if item.get("group") in ("component", "platform", "codec", "usb-controller")]
    if components:  # spec 4.2 part 6
        lines += ["| Module | Result |", "|---|---|", *components, ""]
    cameras = [_row([_cell(item.get("name")), _result(item)]) for _, item in items if item.get("group") == "camera"]
    lines += ["| Camera | Result |", "|---|---|", *cameras, ""] if cameras else ["Cameras: not checked on this system.", ""]
    # Spec 4.2 part 8: each failed check, each not-run check whose `module` names a partial or failed item of its module
    # report (not every check that cannot run here), then each failed section with no check of its own. A note for the
    # team gives no row, and identical rows are one row (format 1.12.0).
    rows = {}
    for index, module in enumerate(modules):
        package = (module.get("package") or {}).get("name")
        name = _cell(package)
        open_items = {item.get("name") for other, item in items if other == index and item.get("result") in ("partial", "fail")}
        checks = [check for check in module.get("checks") or () if isinstance(check, dict)]
        with_checks = {check.get("section") for check in checks}
        for row in [*(check for check in checks if check.get("result") == "fail"
                      or (check.get("result") == "not-run" and check.get("module") in open_items)),
                    *(section for section in module.get("sections") or ()
                      if isinstance(section, dict) and section.get("result") == "fail" and section.get("id") not in with_checks)]:
            if (text := reason_text(package, row.get("reason"))) is not None:
                rows.setdefault(_row([name, _cell(row.get("module")), _cell(text)]))
    if rows:
        lines += ["Checks that did not pass:", "", "| Package | Module | Reason |", "|---|---|---|", *rows, ""]
    if note is not None:
        # A clean note's one Markdown character, `_`, escaped so it shows as typed; wrapped under the 2000-character rule.
        quoted = [chunk.replace("_", "\\_") for line in note.split("\n") for chunk in textwrap.wrap(line, 900) or [""]]
        # Harmless again: the escape or a wrap can put a word boundary next to a number of the note.
        lines += ["Note of the person:", "", *(_harmless(f"> {line}".rstrip()) for line in quoted), ""]
    return lines[:-1]


def _json_text(data: dict) -> str:
    """The data block: `json.dumps(data, indent=1)`, except that each item of the `checks` list of each module report is
    on one line (spec 4.2, "The lines of the data block", format 1.10.0)."""
    def dump(value: object, depth: int, key: str | None = None) -> str:
        pad, end = " " * (depth + 1), "\n" + " " * depth
        if isinstance(value, dict) and value:
            return "{\n" + ",\n".join(f"{pad}{json.dumps(name, ensure_ascii=False)}: {dump(child, depth + 1, name)}"
                                      for name, child in value.items()) + end + "}"
        if isinstance(value, list) and value:
            one_line = key == "checks" and depth == 3  # the report (0), `modules` (1), a module (2), its `checks` (3)
            return "[\n" + ",\n".join(pad + (json.dumps(item, ensure_ascii=False) if one_line else dump(item, depth + 1))
                                      for item in value) + end + "]"
        return json.dumps(value, ensure_ascii=False)
    return dump(data, 0)


def build_report_file(modules: list[dict], note: str | None, app: dict | None) -> tuple[str, bytes]:
    """The file name and the UTF-8 bytes of the report file (section 4.2) that holds `modules` in their order.

    The name and the time line use the earliest `created_utc` of the modules. A module with no `summary` gives no row
    to the GPU, benchmark, component or camera table (spec 3.7).
    """
    if not modules:
        raise ReportFileError("bad-module", "a report file holds at least one module report")
    note = clean_note(note)  # whatever a client sent, the file holds a clean note; only its length is refused
    if note is not None and len(note) > NOTE_MAX_CHARS:
        raise ReportFileError("bad-note", f"the note has more than {NOTE_MAX_CHARS} characters")
    times = [module.get("created_utc") for module in modules]
    if not all(isinstance(time, str) and CREATED_UTC.match(time) for time in times):
        raise ReportFileError("bad-module", "each module report needs created_utc as YYYY-MM-DDTHH:MM:SSZ")
    created = min(times)
    lines = _markdown(modules, note, app, created)
    data = {"schema": SCHEMA, "app": app, "modules": modules, "note": note}
    if hit := _privacy_hit(lines, data):
        raise _privacy_refusal(hit, modules)
    if found := private_value(modules):
        raise ReportFileError("private-data", found)
    text = _json_text(data)
    fence = "`" * max(3, 1 + max((len(run) for run in re.findall(r"`+", text)), default=0))
    lines += ["", "## Data", "", f"{fence}json", text, fence]
    year, month, day, hour, minute, second = CREATED_UTC.match(created).groups()
    return f"certify-report-{year}{month}{day}T{hour}{minute}{second}Z.md", ("\n".join(lines) + "\n").encode("utf-8")


def build_shareable_report_file(modules: list[dict], note: str | None, app: dict | None) \
        -> tuple[str, bytes, list[tuple[int, ReportFileError]]]:
    """`build_report_file()` of the module reports that can be shared, and the index and refusal of each one left out
    (ADR-4ZPY). A module report that alone breaks privacy rules 1 to 11 or the second guard stays on this system; the
    others make the file. It is refused as a whole when each module report is left out (the detail holds each reason),
    and as before for the note, the `app` block or a rule of the whole file. Pure, as `build_report_file()` is."""
    left_out = []
    for index, module in enumerate(modules):
        try:
            build_report_file([module], None, None)
        except ReportFileError as error:
            if error.code not in ("privacy-rule", "private-data"):
                raise
            left_out.append((index, error))
    if modules and len(left_out) == len(modules):
        first = left_out[0][1]
        raise ReportFileError(first.code, " ".join(error.detail for _, error in left_out), first.rule)
    gone = {index for index, _ in left_out}
    return (*build_report_file([module for index, module in enumerate(modules) if index not in gone], note, app),
            left_out)
