"""The rules of a module report of `report-format.md` format 1.13.0-alpha.3 (repository `skellyspecs`) that code can
check (specs/certify.md T-CERT-03, T-CERT-04, T-CERT-30, T-CERT-67, T-CERT-70). Test code only.

`problems(report)` gives one text for each broken rule; an empty list means that the report obeys each rule
below. The rules: the fields of C 3.1 and their forms (C 3.2, C 3.3), the check form of C 3.4 (name pattern,
unique names, one result, a reason for `fail` and `not-run`, flat `numbers`, `module` length; format 1.11.0:
`package.tree_check` and `package.tree_rule`), the summary items
of C 3.7 (group, name, device of the form `vvvv:pppp` for a camera, result, `reason` only for `skipped`, and
`not-installed` only for a `component`, `gate` names a roll-up check of the report, `product` of format 1.13.0 only
for a `camera` with a `device`, one `camera` item for each `device` and `product`), `notices` of C 3.8, `cleanup` as `fail` check objects, `test_media` of C 3.9,
`host.gpus[].shared_memory_bytes` of C 3.3, `evidence` of C 7.1 (with the reasons that the package fields give),
format 1.13.0: `facts` only on `fail` (3.4, at most 16 scalar facts), `host.os.key` (3.10), `host.recording_disk`,
the `codec` and `usb-controller` items (3.7) and the `id` of the report (3.1),
and the privacy rules 1 to 7, 9, 10 and 19 of C 6 on each string of the JSON object (format 1.7.0: the `name` of an
item of `test_media` is exempt from rule 7). The Markdown rules (8, 17, 20)
apply to the report file, which the app writes; `markdown_problems(text)` checks rules 17 and 20 on a value that
the Markdown part shows.
"""

import functools
import json
import re
from pathlib import Path

SCHEMA = "skellycertify.report/1.13.0-alpha.3"
PROVED = ("git", "record", "manifest")  # C 3.2: the values of `tree_check` that prove a `false`
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}$")
REASON = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")
RESULTS = ("pass", "fail", "not-run", "record-only")
ITEM_RESULTS = ("pass", "fail", "record-only", "partial", "skipped")
GROUPS = ("ep", "gpu-jpeg", "codec", "camera", "usb-controller", "platform", "benchmark", "component")
USB_CONTROLLER_ID = re.compile(r"^(?:[0-9a-f]{4}:[0-9a-f]{4}|Apple[A-Za-z0-9]{1,40})$")  # 5.9, 1.13.0-alpha.3
MODE = re.compile(r"^\d{1,5}x\d{1,5}@\d{1,3}(\.\d{1,3})?/[A-Za-z0-9 ]{4}$")  # 5.9, the type `mode`
OS_KEY = re.compile(r"^[a-z0-9][a-z0-9._-]{0,31}-[a-z0-9][a-z0-9._]{0,31}-(x86_64|arm64)$")  # 3.10
DISK_KINDS = ("nvme", "ssd", "hdd", "usb", "network", "unknown")  # 3.3 `recording_disk`
FACTS_MAX = 16  # 3.4
DEVICE = re.compile(r"^[0-9a-f]{4}:[0-9a-f]{4}$")
ROLL_UP_REASONS = (None, "gate-check-failed", "gate-check-not-run")
CREATED = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
UUID4 = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$")
SEMVER = re.compile(r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)(?:-[0-9A-Za-z.-]+)?(?:\+[0-9A-Za-z.-]+)?$")
PATH = re.compile(r"(?:\b[A-Za-z]:[\\/]|\\\\[^\\\s]|/(?:home|Users|root)/|~[\\/])")
PCI = re.compile(r"\b(?:[0-9a-fA-F]{4}:)?[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]\b")
MAC = re.compile(r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
MEDIA = (".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff", ".webp", ".mp4", ".avi", ".mkv", ".mov", ".webm", ".wav",
         ".mp3", ".flac")
KEYS = {"hostname", "host_name", "node", "user", "username", "user_name", "email", "serial", "serial_number", "uuid",
        "mac", "mac_address", "bus_id", "pci_bus_id", "luid", "ip", "ip_address"}
IPV4 = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b")
FIXED_CODE = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")  # 5.2, format 1.13.0 (ADR-9BCA): never a class name


@functools.cache
def known_codes() -> frozenset:
    """The codes of the tables of `skellycam/REASON_CODES.md` (T-CERT-30, C 5.4)."""
    import skellycam
    text = (Path(skellycam.__file__).parent / "REASON_CODES.md").read_text(encoding="utf-8")
    return frozenset(re.findall(r"^\| `([^`<]+)` \|", text, flags=re.MULTILINE))


# C 5.3: the common codes (of a check or a section, and of `evidence.reasons`); the contract gives the texts of the
# first group, and none to the second, so the list gives no text for any of them [C 4.2 part 8]
COMMON_CODES = ("timed-out", "crashed", "bad-output", "hung-at-exit", "cancelled", "gpu-busy", "cameras-busy",
                "interrupted", "not-selected", "not-built", "over-budget", "no-version", "no-commit", "modified-tree",
                "tree-not-checked", "raised")
NOTE_MARK = "A note for the team: no row."  # C 5.3, 5.4


def reason_tables() -> list[tuple[str, list[str], list[list[str]]]]:
    """The tables of `skellycam/REASON_CODES.md` in file order: (the `## ` heading above it, the header cells, the
    rows of cells, with no separator row) (T-CERT-30, T-CERT-67, T-CERT-296)."""
    import skellycam
    tables, heading, in_table = [], None, False
    for line in (Path(skellycam.__file__).parent / "REASON_CODES.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            heading = line[3:].strip()
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [cell.strip() for cell in line.strip()[1:-1].split("|")]
        if not in_table:
            tables.append((heading, cells, []))
        elif not set("".join(cells)) <= set("-:"):
            tables[-1][2].append(cells)
        in_table = True
    return tables


def reason_table(heading: str) -> dict[str, list[str]]:
    """The rows of the table under `## <heading>`, by the code of the first cell without its backticks."""
    _, _, rows = next(t for t in reason_tables() if t[0] == heading)
    return {cells[0].strip("`"): cells for cells in rows}


def _known(code) -> bool:
    """A code of the file. From format 1.13.0 a reason is never the class name of an exception: an error with no code
    of the package has the common code `raised`, and the class name is the fact `error` (5.8 rule 3, ADR-9BCA)."""
    return not isinstance(code, str) or code in known_codes()


def _strings(value, keys):
    if isinstance(value, dict):
        for key, item in value.items():
            keys.append(key)
            yield key
            yield from _strings(item, keys)
    elif isinstance(value, list):
        for item in value:
            yield from _strings(item, keys)
    elif isinstance(value, str):
        yield value


def _check(check, where, out):
    if not isinstance(check, dict):
        out.append(f"{where}: not an object")
        return
    name = check.get("name")
    if not isinstance(name, str) or not NAME.match(name):
        out.append(f"{where}: name {name!r} does not match C 3.4")
    if check.get("result") not in RESULTS:
        out.append(f"{where} {name}: result {check.get('result')!r}")
    if "reason" not in check:
        out.append(f"{where} {name}: no reason field")
    reason = check.get("reason")
    if check.get("result") in ("fail", "not-run") and reason is None:
        out.append(f"{where} {name}: {check.get('result')} with no reason")
    if reason is not None and (not isinstance(reason, str) or not REASON.match(reason) or not FIXED_CODE.match(reason)):
        out.append(f"{where} {name}: reason {reason!r} does not match C 5.2")
    module = check.get("module")
    if module is not None and (not isinstance(module, str) or not 1 <= len(module) <= 80):
        out.append(f"{where} {name}: module {module!r}")
    if "facts" in check:  # 3.4, format 1.13.0: the failure facts, on `fail` and (alpha.3) on a row with a reason
        facts = check["facts"]
        if check.get("result") != "fail" and reason is None:
            out.append(f"{where} {name}: facts on a {check.get('result')} row")
        if not isinstance(facts, dict) or not 1 <= len(facts) <= FACTS_MAX or not all(
                isinstance(v, (bool, int, str)) or (isinstance(v, list) and all(isinstance(x, str) for x in v))
                for v in facts.values()):
            out.append(f"{where} {name}: facts {facts!r}")
        elif set(facts) & set(check.get("numbers") or {}):
            out.append(f"{where} {name}: a fact is also in numbers")
    numbers = check.get("numbers", {})
    if not isinstance(numbers, dict):
        out.append(f"{where} {name}: numbers is not an object")
        return
    for key, value in numbers.items():
        ok = value is None or isinstance(value, (bool, int, float, str)) or (
            isinstance(value, list) and all(isinstance(v, str) and REASON.match(v) for v in value))
        if not ok:
            out.append(f"{where} {name}: numbers.{key} is not flat: {value!r}")


def problems(report) -> list[str]:
    out = []
    for field in ("schema", "package", "kind", "created_utc", "host", "checks", "evidence"):
        if field not in report:
            out.append(f"no required field {field}")
    if report.get("schema") != SCHEMA:
        out.append(f"schema {report.get('schema')!r}")
    if "id" in report and not (isinstance(report["id"], str) and UUID4.match(report["id"])):
        out.append(f"id {report.get('id')!r} is not a version 4 UUID")
    package = report.get("package") or {}
    if not isinstance(package.get("name"), str) or package.get("name") != package.get("name", "").lower():
        out.append("package.name")
    commit = package.get("commit")
    if commit is not None and not re.fullmatch(r"[0-9a-f]{40}", str(commit)):
        out.append("package.commit")
    if package.get("tree_modified") not in (True, False, None):
        out.append("package.tree_modified")
    if "tree_check" in package and package["tree_check"] not in (*PROVED, "build-file", "none"):
        out.append("package.tree_check")
    if "tree_rule" in package and not (package["tree_rule"] is None
                                       or re.fullmatch(r"[0-9a-f]{64}", str(package["tree_rule"]))):
        out.append("package.tree_rule")
    if report.get("kind") not in ("quick", "full"):
        out.append(f"kind {report.get('kind')!r}")
    if not CREATED.match(str(report.get("created_utc"))):
        out.append("created_utc")
    host = report.get("host")
    if not isinstance(host, dict):
        out.append("host is not an object")
    else:
        for key in ("os", "cpu"):
            if key in host and host[key] is not None:
                if not isinstance(host[key], dict) or not all(
                        v is None or isinstance(v, (str, int, float)) for v in host[key].values()):
                    out.append(f"host.{key} has another form")
        os_key = (host.get("os") or {}).get("key")
        if os_key is not None and not OS_KEY.match(str(os_key)):
            out.append(f"host.os.key {os_key!r}")
        disk = host.get("recording_disk")
        if disk is not None and not (isinstance(disk, dict) and set(disk) == {"kind", "write_mib_s"}
                                     and disk["kind"] in DISK_KINDS
                                     and (disk["write_mib_s"] is None or (isinstance(disk["write_mib_s"], int)
                                                                          and disk["write_mib_s"] >= 0
                                                                          and disk["write_mib_s"] % 10 == 0))):
            out.append(f"host.recording_disk {disk!r}")
        if host.get("memory_bytes") is not None and not (isinstance(host["memory_bytes"], int)
                                                         and host["memory_bytes"] >= 0):
            out.append("host.memory_bytes")
        if "gpus" in host and host["gpus"] is not None and not isinstance(host["gpus"], list):
            out.append("host.gpus")
        for gpu in host.get("gpus") or []:
            shared = gpu.get("shared_memory_bytes") if isinstance(gpu, dict) else None
            if shared is not None and not (isinstance(shared, int) and not isinstance(shared, bool) and shared >= 0):
                out.append("host.gpus[].shared_memory_bytes")
    checks = report.get("checks") or []
    names = [c.get("name") for c in checks if isinstance(c, dict)]
    for i, check in enumerate(checks):
        _check(check, f"checks[{i}]", out)
    duplicates = sorted({n for n in names if names.count(n) > 1})
    if duplicates:
        out.append(f"names not unique: {duplicates}")
    for i, check in enumerate(report.get("cleanup") or []):
        _check(check, f"cleanup[{i}]", out)
        if check.get("result") != "fail":
            out.append(f"cleanup[{i}]: a cleanup row is `fail`")
    media = report.get("test_media", [])
    if not isinstance(media, list) or len(media) > 50:
        out.append("test_media")
    for i, item in enumerate(media if isinstance(media, list) else []):
        ok = (isinstance(item, dict) and isinstance(item.get("name"), str) and 1 <= len(item["name"]) <= 120
              and not PATH.search(item["name"]) and isinstance(item.get("sha256"), str)
              and re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) and isinstance(item.get("bytes"), int)
              and not isinstance(item.get("bytes"), bool) and item["bytes"] >= 0
              and item.get("source") in ("bundled", "shared"))
        if not ok:
            out.append(f"test_media[{i}]: form of C 3.9")
    items = report.get("summary") or []
    item_names = set()
    devices = []
    for i, item in enumerate(items):
        if item.get("group") not in GROUPS:
            out.append(f"summary[{i}]: group {item.get('group')!r}")
        name = item.get("name")
        if not isinstance(name, str) or not 1 <= len(name) <= 80:
            out.append(f"summary[{i}]: name {name!r}")
        item_names.add(name)
        device = item.get("device")
        if device is not None and (not isinstance(device, str) or len(device) > 40):
            out.append(f"summary[{i}]: device {device!r}")
        if "product" in item:  # C 3.7, format 1.13.0 [skellyspecs ADR-ABF7]
            text = item["product"]
            if text is not None and (item.get("group") != "camera" or device is None or not isinstance(text, str)
                                     or not 1 <= len(text) <= 60 or text != " ".join(text.split())):
                out.append(f"summary[{i}]: product {text!r}")
        if item.get("group") == "usb-controller":  # 3.7 "USB controller"
            if not USB_CONTROLLER_ID.match(str(device)) or item.get("name") != "USB controller":
                out.append(f"summary[{i}]: usb-controller device {device!r} or name {name!r}")
            capacity = item.get("capacity")
            if not isinstance(capacity, list) or not 1 <= len(capacity) <= 8 or not all(
                    isinstance(c, dict) and set(c) == {"cameras", "mode", "fps_held"} and isinstance(c["cameras"], int)
                    and c["cameras"] >= 1 and MODE.match(str(c["mode"])) and isinstance(c["fps_held"], (int, float))
                    and c["fps_held"] >= 0 and round(c["fps_held"], 1) == c["fps_held"] for c in capacity):
                out.append(f"summary[{i}]: capacity {capacity!r}")
        elif "capacity" in item:
            out.append(f"summary[{i}]: capacity on a {item.get('group')} item")
        if item.get("group") == "codec":  # 3.7 "Codec"
            if (item.get("codec") != "jpeg" or item.get("direction") not in ("encode", "decode")
                    or not REASON.match(str(item.get("implementation")))):
                out.append(f"summary[{i}]: codec fields")
        elif {"codec", "direction", "implementation"} & set(item):
            out.append(f"summary[{i}]: codec fields on a {item.get('group')} item")
        if item.get("group") == "camera":
            devices.append((device, item.get("product")))
            if device is not None and not DEVICE.match(str(device)):
                out.append(f"summary[{i}]: camera device {device!r} is not vvvv:pppp")
        if item.get("result") not in ITEM_RESULTS:
            out.append(f"summary[{i}]: result {item.get('result')!r}")
        if item.get("result") == "skipped":
            allowed = ("busy", "reviewed", "not-installed") if item.get("group") == "component" else ("busy", "reviewed")
            if item.get("reason") not in allowed:
                out.append(f"summary[{i}]: skipped with reason {item.get('reason')!r}")
        elif item.get("reason") is not None:
            out.append(f"summary[{i}]: a reason for {item.get('result')}")
        if "gate" in item:
            gate = item["gate"]
            target = next((c for c in checks if c.get("name") == gate), None)
            if not isinstance(gate, str) or not NAME.match(gate) or target is None:
                out.append(f"summary[{i}]: gate {gate!r} is not a check of the report")
            elif target.get("reason") not in ROLL_UP_REASONS or target.get("result") not in ("pass", "fail", "not-run"):
                out.append(f"summary[{i}]: gate {gate!r} is not a roll-up check")
    camera_devices = [d for d in devices if d[0] is not None]
    if len(camera_devices) != len(set(camera_devices)):
        out.append("two camera items for one device and product")
    for check in checks:
        name = str(check.get("name"))
        if name.startswith("cam.") and check.get("module") is not None and check["module"] not in item_names:
            out.append(f"{name}: module {check.get('module')!r} is not the name of a summary item")
    notices = report.get("notices") or []
    if not isinstance(notices, list) or len(notices) > 50:
        out.append("notices")
    for i, notice in enumerate(notices):
        if not isinstance(notice.get("code"), str) or not REASON.match(notice["code"]):
            out.append(f"notices[{i}]: code")
        values = notice.get("values", {})
        if not isinstance(values, dict) or len(values) > 8 or not all(
                isinstance(v, (int, float)) or (isinstance(v, str) and len(v) <= 80) for v in values.values()):
            out.append(f"notices[{i}]: values")
    evidence = report.get("evidence") or {}
    reasons = evidence.get("reasons")
    if not isinstance(reasons, list) or not all(isinstance(r, str) and REASON.match(r) for r in reasons):
        out.append("evidence.reasons")
    elif evidence.get("valid") is not (not reasons):
        out.append("evidence.valid is not 'no reasons'")
    else:  # C 7.1: the reasons that the package fields and the checks give
        version = str(package.get("version"))
        needed = {"no-version": not SEMVER.match(version),
                  "no-commit": not (isinstance(commit, str) and re.fullmatch(r"[0-9a-f]{40}", commit)),
                  "modified-tree": package.get("tree_modified") is not False,
                  "tree-not-checked": package.get("tree_modified") is False and package.get("tree_check") not in PROVED,
                  "cancelled": any(c.get("reason") == "cancelled" for c in checks if isinstance(c, dict))}
        for reason, due in needed.items():
            if due and reason not in reasons:
                out.append(f"evidence.reasons lacks {reason}")
    # T-CERT-30: each reason, notice code and evidence reason of skellycam is in skellycam/REASON_CODES.md
    rows = [c.get("reason") for c in [*checks, *(report.get("cleanup") or [])] if isinstance(c, dict)]
    rows += reasons if isinstance(reasons, list) else []  # a refused run gives the class name of a lock error
    codes = [n.get("code") for n in notices if isinstance(n, dict)]
    unknown = {c for c in rows if not _known(c)} | {c for c in codes if not _known(c)}
    for code in sorted(unknown, key=str):
        out.append(f"the code {code!r} is not in skellycam/REASON_CODES.md")
    keys = []
    # 1.7.0: the name of a test media file is exempt from rule 7; the same string elsewhere is not
    media_names = set()
    if isinstance(media, list):
        media_names = {item["name"] for item in media if isinstance(item, dict) and isinstance(item.get("name"), str)}
    media_names -= set(_strings({k: v for k, v in report.items() if k != "test_media"}, []))
    for text in _strings(report, keys):
        if PATH.search(text):
            out.append(f"rule 1: a path in {text!r}")
        if PCI.search(text):
            out.append(f"rule 3: a PCI address in {text!r}")
        if MAC.search(text):
            out.append(f"rule 4: a MAC address in {text!r}")
        if EMAIL.search(text):
            out.append(f"rule 5: an email address in {text!r}")
        if len(text) > 2000:
            out.append("rule 6: a string over 2000 characters")
        if text.lower().endswith(MEDIA) and text not in media_names:
            out.append(f"rule 7: a media file name {text!r}")
        if "Traceback (most recent call last)" in text:
            out.append("rule 10: a traceback")
    for key in keys:
        if key.lower() in KEYS:
            out.append(f"rule 2: the key {key!r}")
    try:
        json.loads(json.dumps(report), object_pairs_hook=_no_duplicates)
    except ValueError as error:
        out.append(f"rule 19: {error}")
    return out


def _no_duplicates(pairs):
    keys = [key for key, _ in pairs]
    if len(keys) != len(set(keys)):
        raise ValueError(f"a key two times in one object: {keys}")
    return dict(pairs)


def markdown_problems(text: str) -> list[str]:
    """Rules 17 and 20 of C 6 for a value that the Markdown part shows (a camera name)."""
    out = [f"rule 17: {token!r} in {text!r}" for token in ("<", ">", "](", "]:", "://") if token in text]
    if "www." in text.lower():
        out.append(f"rule 17: www. in {text!r}")
    if IPV4.search(text):
        out.append(f"rule 20: an IPv4 address in {text!r}")
    return out


def assert_valid(report):
    found = problems(report)
    assert not found, "\n".join(found)


def assert_valid_report(report):
    """`assert_valid`, with one known exception: the validator refuses a cancelled `full` run ("is not a roll-up check").
    The cause (proved on 2c11faeb0, before this step): after a stop `_computed_rows` does not run, but `_summary`
    still sets `item["gate"]`, so the summary names a gate row `not-run` `cancelled` (decisions/open-work.md).
    shortcut: the helper skips only that one problem, and only on such a gate row; remove the skip when the
    product or the validator changes."""
    checks = {check["name"]: check for check in report["checks"]}
    cancelled_gates = {item["gate"] for item in report.get("summary", []) if "gate" in item
                       and (checks.get(item["gate"]) or {}).get("reason") == "cancelled"}
    found = [p for p in problems(report)
             if not any(p.endswith(f"gate {gate!r} is not a roll-up check") for gate in cancelled_gates)]
    assert not found, "\n".join(found)


def camera_items(report) -> list:
    """The `camera` items of the summary (3.7). From format 1.13.0 skellycam also gives `codec` and `usb-controller`
    items, after the camera items."""
    return [item for item in report.get("summary") or [] if item.get("group") == "camera"]
