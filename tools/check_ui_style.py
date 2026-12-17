#!/usr/bin/env python3
"""Keep the UI on the shared style system: tokens, shared components and the scale (decision UI-STYLE).

Usage::

    python tools/check_ui_style.py [FILE ...]        # the given files, as the pre-commit hook gives them
    python tools/check_ui_style.py                   # the UI files that the commit adds or changes
    python tools/check_ui_style.py --all             # each tracked UI file
    python tools/check_ui_style.py --all --summary   # the count of each rule, for a report
    python tools/check_ui_style.py --write-baseline  # write the counts of today as the ratchet baseline
    python tools/check_ui_style.py --all --strict    # ignore the baseline: each finding is an error

The tool reads the CSS, TS and TSX files under the UI roots of the table ``[check_ui_style]`` of
``kit.toml``, except files that match ``exclude_patterns``, for example ``*.test.tsx``. It reports one line for each finding: ``path:line: rule: text``. The rules:

- ``undefined-token``: ``var(--name)`` and no CSS file of the UI roots defines ``--name``. A name that
  a script sets with ``setProperty`` or as a quoted key of an inline style counts as defined. Names that start with an item of
  ``runtime_tokens`` also count as defined.
- ``literal-colour``: a hex, ``rgb()``, ``rgba()``, ``hsl()`` or ``hsla()`` colour outside the token
  files and outside ``literal_paths``.
- ``ramp-token``: a ramp token, for example ``var(--gray-800)``, outside the token files. Use a
  semantic token. ``ramp_prefixes`` sets the ramps: a ramp step is a prefix, then a digit.
- ``raw-element``: in TSX outside ``component_dir`` and ``element_paths``: ``<button>``, ``<select>``,
  a checkbox ``<input>``, ``<dialog>``, ``role="dialog"``, ``role="switch"`` or an inline ``<svg>``.
  Use the shared component. ``raw_elements`` sets which of these the rule checks.
- ``z-index``: a number for ``z-index`` or ``zIndex`` outside the token files. Use a z-index token.
- ``inline-style``: ``style={{`` in TSX outside ``component_dir``. Use a class or a utility. A style
  that only sets CSS custom properties on its line, for example ``style={{'--bar-color': c}}``, passes:
  it hands a runtime value to a class.
- ``off-scale``: a ``font-size`` or ``border-radius`` in px that is not in ``font_sizes_px`` or
  ``radii_px``. An empty list turns off that part of the rule.
- ``copy-drift``: a file of the style copy that is not equal to its record ``copy_record``. Change
  the source repository, then copy again. The record has ``tree_sha256`` and ``files``.

The ratchet: when ``baseline`` names a JSON file, a file fails only when it has more findings of a
rule than the baseline gives for that file and rule. The tool prints a note when a count is lower:
then run ``--write-baseline`` and commit the lower counts. ``--strict`` ignores the baseline.
``undefined-token`` and ``copy-drift`` are not in the baseline. They are always errors.

Exit codes: 0 for a pass, 1 for a finding over the baseline, 2 for a usage error. Standard library
and the git CLI only.
"""

from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tomllib
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from kit_config import kit_values

KEYS = {
    "ui_roots": "list[str]",
    "exclude": "list[str]",
    "exclude_patterns": "list[str]",
    "token_files": "list[str]",
    "component_dir": "str",
    "literal_paths": "list[str]",
    "element_paths": "list[str]",
    "runtime_tokens": "list[str]",
    "ramp_prefixes": "list[str]",
    "raw_elements": "list[str]",
    "font_sizes_px": "list[str]",
    "radii_px": "list[str]",
    "baseline": "str",
    "copy_record": "str",
}
SUFFIXES = frozenset({".css", ".ts", ".tsx"})
ALWAYS_ERRORS = frozenset({"undefined-token", "copy-drift"})

ELEMENTS = {
    "button": re.compile(r"<button\b"),
    "select": re.compile(r"<select\b"),
    "checkbox": re.compile(r"<input\b[^>]*type=[\"']checkbox[\"']", re.S),
    "dialog": re.compile(r"<dialog\b|role=[\"']dialog[\"']"),
    "switch": re.compile(r"role=[\"']switch[\"']"),
    "svg": re.compile(r"<svg\b"),
}
DEFINE = re.compile(r"(--[\w-]+)\s*:")
SET_PROPERTY = re.compile(r"setProperty\(\s*[\"'](--[\w-]+)[\"']|[\"'](--[\w-]+)[\"']\s*:")
USE = re.compile(r"var\(\s*(--[\w-]+)")
HEX = re.compile(r"(?<![\w&$/-])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])")
FUNC = re.compile(r"\b(?:rgba?|hsla?)\(\s*[\d.][^)]*\)")
Z_CSS = re.compile(r"z-index\s*:\s*-?\d")
Z_TS = re.compile(r"zIndex\s*:\s*['\"]?-?\d")
INLINE = re.compile(r"style=\{\{")
INLINE_KEY = re.compile(r"[{,]\s*(['\"]?[\w-]+['\"]?)\s*:")
FONT_CSS = re.compile(r"font-size\s*:\s*([\d.]+)px")
FONT_TS = re.compile(r"fontSize\s*:\s*['\"]?([\d.]+)(?:px)?['\"]?\s*[,}]")
RADIUS_CSS = re.compile(r"border-radius\s*:\s*([\d.]+)px")
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.S)


@dataclass
class Config:
    ui_roots: list[str] = field(default_factory=list)
    exclude: list[str] = field(default_factory=list)
    exclude_patterns: list[str] = field(default_factory=list)
    token_files: list[str] = field(default_factory=list)
    component_dir: str = ""
    literal_paths: list[str] = field(default_factory=list)
    element_paths: list[str] = field(default_factory=list)
    runtime_tokens: list[str] = field(default_factory=list)
    ramp_prefixes: list[str] = field(default_factory=lambda: ["--gray-", "--red-", "--green-", "--blue-", "--warning-"])
    raw_elements: list[str] = field(default_factory=lambda: sorted(ELEMENTS))
    font_sizes_px: list[str] = field(default_factory=list)
    radii_px: list[str] = field(default_factory=list)
    baseline: str = ""
    copy_record: str = ""

    @classmethod
    def load(cls, root: Path) -> Config:
        values = kit_values(root, "check_ui_style", KEYS)
        config = cls(**values)
        unknown = sorted(set(config.raw_elements) - set(ELEMENTS))
        if unknown:
            raise SystemExit(f"kit.toml [check_ui_style] raw_elements: unknown items: {', '.join(unknown)}")
        return config


@dataclass(frozen=True)
class Finding:
    path: str
    line: int
    rule: str
    text: str

    def __str__(self) -> str:
        return f"{self.path}:{self.line}: {self.rule}: {self.text}"


def under(path: str, prefixes: list[str]) -> bool:
    return any(path == p.rstrip("/") or path.startswith(p.rstrip("/") + "/") for p in prefixes if p)


def git(root: Path, *args: str) -> list[str]:
    exe = shutil.which("git")
    if exe is None:
        raise SystemExit("git is not on the PATH")
    out = subprocess.run([exe, "-C", str(root), *args], capture_output=True, check=True)  # noqa: S603
    return [n for n in out.stdout.decode("utf-8").split("\0") if n]


def is_ui_file(path: str, config: Config) -> bool:
    name = PurePosixPath(path).name
    return (
        PurePosixPath(path).suffix in SUFFIXES
        and under(path, config.ui_roots)
        and not under(path, config.exclude)
        and not any(fnmatch.fnmatchcase(name, pattern) for pattern in config.exclude_patterns)
    )


def is_ramp(name: str, prefixes: list[str]) -> bool:
    """A ramp step, for example ``--gray-800`` or ``--red-500-alpha-20``: a prefix, then a digit."""
    return any(name.startswith(p) and name[len(p):][:1].isdigit() for p in prefixes)


def custom_properties_only(line: str) -> bool:
    """``style={{'--bar': value}}``: an inline style that only hands runtime values to CSS custom properties."""
    start = INLINE.search(line)
    if start is None:
        return False
    body = line[start.end():]
    keys = INLINE_KEY.findall("{" + body)
    return bool(keys) and all(k.strip("'\"").startswith("--") for k in keys)


def strip_comments(text: str, suffix: str) -> str:
    """Remove comments. Keep the line ends, so that the line numbers stay correct."""
    text = BLOCK_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)
    if suffix != ".css":
        text = "\n".join("" if line.lstrip().startswith("//") else line for line in text.split("\n"))
    return text


def read(root: Path, path: str) -> str:
    file = root / path
    return file.read_text(encoding="utf-8", errors="replace") if file.is_file() else ""


def defined_tokens(root: Path, config: Config, files: list[str]) -> set[str]:
    names: set[str] = set()
    for path in files:
        text = strip_comments(read(root, path), PurePosixPath(path).suffix)
        if path.endswith(".css"):
            names.update(DEFINE.findall(text))
        names.update(n for pair in SET_PROPERTY.findall(text) for n in pair if n)
    return names


def file_findings(path: str, text: str, config: Config, defined: set[str]) -> list[Finding]:
    suffix = PurePosixPath(path).suffix
    text = strip_comments(text, suffix)
    token_file = path in config.token_files
    in_components = under(path, [config.component_dir])
    out: list[Finding] = []

    def add(line: int, rule: str, message: str) -> None:
        out.append(Finding(path, line, rule, message))

    for number, line in enumerate(text.split("\n"), 1):
        for name in USE.findall(line):
            if name not in defined and not any(name.startswith(p) for p in config.runtime_tokens):
                add(number, "undefined-token", f"{name} is not defined")
        if not token_file:
            if not under(path, config.literal_paths):
                colour_part = line.split(":", 1)[1] if suffix == ".css" and ":" in line else ("" if suffix == ".css" else line)
                for match in HEX.findall(colour_part) + FUNC.findall(colour_part):
                    add(number, "literal-colour", f"{match.strip()}: use a colour token")
            for name in USE.findall(line):
                if is_ramp(name, config.ramp_prefixes):
                    add(number, "ramp-token", f"{name}: use a semantic token")
            if (Z_CSS if suffix == ".css" else Z_TS).search(line):
                add(number, "z-index", "use a z-index token")
        if suffix == ".css":
            for size in FONT_CSS.findall(line):
                if config.font_sizes_px and size not in config.font_sizes_px:
                    add(number, "off-scale", f"font-size {size}px is not on the scale {', '.join(config.font_sizes_px)}")
            for size in RADIUS_CSS.findall(line):
                if config.radii_px and size not in config.radii_px:
                    add(number, "off-scale", f"border-radius {size}px is not on the scale {', '.join(config.radii_px)}")
        else:
            for size in FONT_TS.findall(line):
                if config.font_sizes_px and size not in config.font_sizes_px:
                    add(number, "off-scale", f"fontSize {size} is not on the scale {', '.join(config.font_sizes_px)}")
        if suffix == ".tsx" and not in_components:
            if INLINE.search(line) and not custom_properties_only(line):
                add(number, "inline-style", "use a class or a utility")
    if suffix == ".tsx" and not in_components and not under(path, config.element_paths):
        for kind in config.raw_elements:
            for match in ELEMENTS[kind].finditer(text):
                add(text.count("\n", 0, match.start()) + 1, "raw-element", f"raw {kind}: use the shared component")
    return out


def tree_hash(root: Path, files: list[str]) -> str:
    whole = hashlib.sha256()
    for path in sorted(files):
        data = (root / path).read_bytes().replace(b"\r\n", b"\n") if (root / path).is_file() else b""
        whole.update(f"{path}\0{hashlib.sha256(data).hexdigest()}\n".encode())
    return whole.hexdigest()


def copy_findings(root: Path, config: Config) -> list[Finding]:
    if not config.copy_record:
        return []
    record_path = root / config.copy_record
    if not record_path.is_file():
        return [Finding(config.copy_record, 1, "copy-drift", "the copy record is missing; copy the style again")]
    record = tomllib.loads(record_path.read_text(encoding="utf-8"))
    files = record.get("files", [])
    missing = [f for f in files if not (root / f).is_file()]
    if missing:
        return [Finding(f, 1, "copy-drift", "a file of the style copy is missing") for f in missing]
    if tree_hash(root, files) != record.get("tree_sha256"):
        return [
            Finding(config.copy_record, 1, "copy-drift",
                    "a file of the style copy changed; change the source repository and copy again")
        ]
    return []


def load_baseline(root: Path, config: Config) -> dict[str, dict[str, int]]:
    if not config.baseline or not (root / config.baseline).is_file():
        return {}
    return json.loads((root / config.baseline).read_text(encoding="utf-8"))


def counts(findings: list[Finding]) -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for (rule, path), n in sorted(Counter((f.rule, f.path) for f in findings).items()):
        if rule not in ALWAYS_ERRORS:
            out[rule][path] = n
    return dict(out)


def judge(findings: list[Finding], baseline: dict[str, dict[str, int]], strict: bool) -> tuple[list[str], list[str]]:
    """The error lines and the notes."""
    errors: list[str] = []
    notes: list[str] = []
    found = Counter((f.rule, f.path) for f in findings)
    scanned = {f.path for f in findings}
    for f in findings:
        allowed = 0 if strict or f.rule in ALWAYS_ERRORS else baseline.get(f.rule, {}).get(f.path, 0)
        if found[(f.rule, f.path)] > allowed:
            errors.append(f"{f}  ({found[(f.rule, f.path)]} found, baseline {allowed})")
    if not strict:
        for rule, by_path in baseline.items():
            for path, allowed in by_path.items():
                if path in scanned and found[(rule, path)] < allowed:
                    notes.append(f"{path}: {rule} is down to {found[(rule, path)]} from {allowed}; run --write-baseline")
    return errors, notes


def check(root: Path, config: Config, paths: list[str]) -> list[Finding]:
    all_ui = [p for p in git(root, "ls-files", "-z") if is_ui_file(p, config)]
    defined = defined_tokens(root, config, sorted(set(all_ui) | set(paths)))
    findings: list[Finding] = []
    for path in sorted(set(paths)):
        if is_ui_file(path, config):
            findings.extend(file_findings(path, read(root, path), config, defined))
    return findings + copy_findings(root, config)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("files", nargs="*")
    parser.add_argument("--all", action="store_true", help="check each tracked UI file")
    parser.add_argument("--strict", action="store_true", help="ignore the ratchet baseline")
    parser.add_argument("--summary", action="store_true", help="print the count of each rule")
    parser.add_argument("--write-baseline", action="store_true", help="write the counts of today as the baseline")
    args = parser.parse_args(argv)
    root = Path(git(Path.cwd(), "rev-parse", "--show-toplevel")[0].strip())
    config = Config.load(root)
    if not config.ui_roots:
        print("check_ui_style: no ui_roots in [check_ui_style] of kit.toml; nothing to check")
        return 0
    if args.all or args.write_baseline:
        paths = git(root, "ls-files", "-z")
    elif args.files:
        paths = [Path(f).resolve().relative_to(root).as_posix() if Path(f).is_absolute() else f for f in args.files]
    else:
        paths = git(root, "diff", "--cached", "--name-only", "--diff-filter=ACMRT", "-z")
    findings = check(root, config, paths)
    if args.write_baseline:
        if not config.baseline:
            print("check_ui_style: set baseline in [check_ui_style] of kit.toml first", file=sys.stderr)
            return 2
        (root / config.baseline).write_text(json.dumps(counts(findings), indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"check_ui_style: wrote {config.baseline}")
        return 0
    if args.summary:
        for rule, n in sorted(Counter(f.rule for f in findings).items()):
            print(f"{rule}: {n} in {len({f.path for f in findings if f.rule == rule})} files")
    errors, notes = judge(findings, load_baseline(root, config), args.strict)
    for note in notes:
        print(f"note: {note}")
    for error in errors:
        print(error)
    if errors:
        print("check_ui_style: read the ui-style-system skill before you fix these findings", file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
