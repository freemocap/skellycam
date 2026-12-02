"""The converter of a take with the old in-file name `skellyfileformat` (specs/recorder.md 6.10; ADR-CY2V, Q1124).

    python -m skellycam.core.take_recorder.convert_old_name [--dry-run] <take folder> ...

It renames the first member of each JSON file at the root and the first header key of each sidecar to
`skellyspecs`, and updates the manifest `sha256` of each changed file that matched before (SFF-723). It does not
read the media files. Each write is a whole-file write under the lock (6.8); the manifest is written last.
"""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from skellycam.core.take_recorder import folder_files

OLD = "skellyfileformat"
NEW = folder_files.FORMAT_FIELD
OLD_KEY, NEW_KEY = f'"{OLD}"'.encode(), f'"{NEW}"'.encode()
OLD_LINE, NEW_LINE = f"# {OLD}=".encode(), f"# {NEW}=".encode()
MANIFEST = folder_files.MANIFEST_NAME
SKIPPED = {".mkv", ".m4a", ".tmp"}  # the media are not read (no name in them); a reader ignores `.tmp` (SFF-790)
LOCK_TIMEOUT_S = 10.0
OBJECT_START = re.compile(rb"\s*\{\s*")


class Refused(Exception):
    """The folder is not a take with the old name, or it holds a file that this converter cannot change."""


def _swap_first_member(data: bytes, old: bytes, new: bytes) -> bytes | None:
    """`data` with its first member name `old` replaced by `new`, or None when the JSON object does not start with
    `old` or when the result is not the same JSON with only that name changed."""
    start = OBJECT_START.match(data)
    if start is None or not data.startswith(old, start.end()):
        return None
    result = data[:start.end()] + new + data[start.end() + len(old):]
    try:
        before, after = json.loads(data, object_pairs_hook=list), json.loads(result, object_pairs_hook=list)
    except ValueError:
        return None
    same = after[0] == (new.decode().strip('"'), before[0][1]) and after[1:] == before[1:]
    return result if same else None


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _plan(folder: Path) -> tuple[dict[str, bytes], list[str]]:
    """The new bytes of each file to change ({relative path: bytes}) and the report lines."""
    if not folder.is_dir():
        raise Refused("not a folder")
    if not (folder / MANIFEST).is_file():
        raise Refused(f"no {MANIFEST}")
    try:
        manifest = json.loads((folder / MANIFEST).read_bytes().decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise Refused("the manifest does not parse") from None
    first = next(iter(manifest.items()), None) if isinstance(manifest, dict) else None
    if first not in ((OLD, "recording_manifest"), (NEW, "recording_manifest")):
        raise Refused("not a take of this format")

    changes, notes, seen = {}, {}, set()
    for path in sorted(p for p in folder.rglob("*") if p.is_file()):
        rel = path.relative_to(folder).as_posix()
        if path.suffix.lower() in SKIPPED or rel == folder_files.LOCK_NAME:
            continue
        data = path.read_bytes()
        seen.add(rel)
        new = None
        if path.parent == folder and path.suffix == ".json":
            new = _swap_first_member(data, OLD_KEY, NEW_KEY)
            note = f"first member {OLD} -> {NEW}"
        elif path.parent == folder / folder_files.MEDIA and path.suffix == ".csv" and data.startswith(OLD_LINE):
            new, note = NEW_LINE + data[len(OLD_LINE):], f"first line # {OLD}= -> # {NEW}="  # a row CRC covers its row only
        if new is not None:
            changes[rel], notes[rel] = new, [note]
        elif OLD.encode() in data:
            raise Refused(f"{rel} holds {OLD}")

    # SFF-723: the sha256 of a changed file. "Before" is the old form of the file, also after a crashed run.
    text = changes.get(MANIFEST, (folder / MANIFEST).read_bytes())
    for item in manifest.get("files") or []:
        rel, stored = (item.get("path"), item.get("sha256")) if isinstance(item, dict) else (None, None)
        if rel == MANIFEST or not isinstance(rel, str) or not isinstance(stored, str) or rel not in seen:
            continue  # only a file of the scan above: never a path out of the take
        current = (folder / rel).read_bytes()
        before = current if rel in changes else _swap_first_member(current, NEW_KEY, OLD_KEY)
        if before is None:
            continue  # a file that this converter does not change
        after = changes.get(rel, current)
        if stored == _sha(after):
            continue
        if stored == _sha(before):
            text = text.replace(f'"{stored}"'.encode(), f'"{_sha(after)}"'.encode(), 1)
            notes.setdefault(MANIFEST, []).append(f"sha256 of {rel} updated")
        else:
            notes.setdefault(MANIFEST, []).append(f"sha256 of {rel} did not match before; kept")
    if text != (folder / MANIFEST).read_bytes():
        changes[MANIFEST] = text
    lines = [f"{rel}: {'; '.join(notes[rel])}" for rel in sorted(notes)]
    return changes, lines


def convert_take(folder, *, dry_run: bool = False) -> tuple[str, list[str]]:
    """Convert one take (6.10): the status and the report lines of its files. Raises Refused or OSError."""
    folder = Path(folder)
    if dry_run:
        changes, lines = _plan(folder)
        return ("would convert" if changes else "already converted"), lines
    _plan(folder)  # refuse before the lock file is made
    lock = folder / folder_files.LOCK_NAME
    lock.touch(exist_ok=True)  # SFF-789: an empty file; skellycam makes it at the take start
    with folder_files.take_lock(lock, LOCK_TIMEOUT_S):
        changes, lines = _plan(folder)
        for rel in sorted(changes, key=lambda r: (r == MANIFEST, r)):  # the manifest last
            folder_files.write_whole(folder / rel, changes[rel], LOCK_TIMEOUT_S)
    return ("converted" if changes else "already converted"), lines


def main(argv=None, out=print) -> int:
    parser = argparse.ArgumentParser(prog="python -m skellycam.core.take_recorder.convert_old_name",
                                     description="Rename skellyfileformat to skellyspecs in each file of a take "
                                                 "(specs/recorder.md 6.10).")
    parser.add_argument("--dry-run", action="store_true", help="list the changes and write nothing")
    parser.add_argument("folders", nargs="+", type=Path, metavar="take_folder")
    args = parser.parse_args(argv)
    code = 0
    for folder in args.folders:
        try:
            status, lines = convert_take(folder, dry_run=args.dry_run)
        except Refused as error:
            status, lines, code = f"refused: {error}", [], 1
        except OSError as error:
            status, lines, code = f"failed: {error}", [], 1
        out(f"{folder}: {status}")
        for line in lines:
            out(f"  {line}")
    return code


if __name__ == "__main__":
    sys.exit(main())
