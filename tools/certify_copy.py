#!/usr/bin/env python3
"""Keep the copy of the two certify folders of FreeMoCap equal to its pinned FreeMoCap commit.

Usage::

    python tools/certify_copy.py check                        # the copy against certify-copy.toml
    python tools/certify_copy.py pull [REF] [--source PATH]   # take the folders of PATH at REF (default HEAD)

FreeMoCap holds the original of ``freemocap/certify_app/`` and ``freemocap-ui/src/certify-app/``. Do not edit a
copied file here: change it in FreeMoCap first, then run ``pull`` (``specs/certify.md`` 22.1).

``pull`` reads only committed content of the FreeMoCap checkout (default ``../freemocap``), with ``git ls-tree`` and
``git cat-file``. It replaces the two folders and writes ``certify-copy.toml``: the FreeMoCap commit and the SHA-256 of
each copied file, with CRLF read as LF.

``check`` fails when a copied file is edited, added or missing, when the record is missing, or when a copied file
imports outside the boundary of FreeMoCap ADR-3EPR. It reads only the files that git tracks or does not ignore, so
``__pycache__`` is not part of the copy. It does not compare the copy with the FreeMoCap checkout: the pin is the
contract.

Exit codes: 0 for a pass, 1 for a failure, 2 for a usage error. Standard library and the git CLI only.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path, PurePosixPath

SOURCES = (
    ("freemocap/certify_app", "skellycam/certify_app"),
    ("freemocap-ui/src/certify-app", "skellycam-ui/src/certify-app"),
)
RECORD = "certify-copy.toml"
# shortcut: the certify copy imports these paths until step 4 of specs/shared-packages.md; then this set goes.
STYLE_SHORTCUTS = frozenset(
    f"skellycam-ui/src/components/ui-components/{name}.ts"
    for name in ("ButtonSm", "Callout", "Checkbox", "Modal", "SubactionHeader")
)
PULL = "uv run python tools/certify_copy.py pull --source <FreeMoCap checkout>"
PYTHON_ALLOWED = frozenset({"fastapi", "pydantic", "httpx", "psutil", "skellycam"})
TS_PACKAGES = frozenset({"react", "react-dom", "clsx"})
ALIAS = ("@/", "skellycam-ui/src/")
IMPORT = re.compile(
    r"^\s*import\b[^'\"]*['\"]([^'\"]+)['\"]|^\s*export\b[^'\"]*\bfrom\s*['\"]([^'\"]+)['\"]", re.MULTILINE
)
GIT = shutil.which("git") or "git"


class CopyError(Exception):
    """A failure. The message tells what to do."""


class UsageError(CopyError):
    """A wrong command line or a source that is not a git checkout."""


def git(repo: Path, *args: str, stdin: bytes | None = None) -> bytes:
    out = subprocess.run([GIT, "-C", str(repo), *args], input=stdin, capture_output=True, check=False)  # noqa: S603
    if out.returncode != 0:
        raise CopyError(f"git {' '.join(args)} in {repo.name}: {out.stderr.decode(errors='replace').strip()}")
    return out.stdout


def file_hash(data: bytes) -> str:
    return hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest()


def committed(repo: Path, ref: str) -> tuple[str, dict[str, bytes]]:
    """The full commit SHA of ``ref`` and the files of SOURCES at it, by their path in this repository."""
    sha = git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}").decode().strip()
    paths, blobs = [], []
    for source, target in SOURCES:
        rows = [r for r in git(repo, "ls-tree", "-r", "-z", sha, "--", source).split(b"\0") if r]
        if not rows:
            raise CopyError(f"{repo.name} has no {source}/ at {sha[:12]}")
        for row in rows:
            meta, path = row.split(b"\t", 1)
            paths.append(target + path.decode()[len(source) :])
            blobs.append(meta.split()[2])
    out = git(repo, "cat-file", "--batch", stdin=b"\n".join(blobs) + b"\n")
    files, at = {}, 0
    for path in paths:
        header_end = out.index(b"\n", at)
        size = int(out[at:header_end].split()[2])
        files[path] = out[header_end + 1 : header_end + 1 + size].replace(b"\r\n", b"\n")
        at = header_end + 1 + size + 1
    return sha, files


def local(root: Path) -> dict[str, bytes]:
    """The files of the two folders that git tracks or does not ignore, and that exist."""
    listed = git(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--",
                 *(target for _, target in SOURCES))
    paths = sorted({p.decode() for p in listed.split(b"\0") if p})
    return {p: (root / p).read_bytes() for p in paths if (root / p).is_file()}


def read_record(root: Path) -> dict:
    return tomllib.loads((root / RECORD).read_text(encoding="utf-8"))


def python_boundary(path: str, data: bytes) -> list[str]:
    errors = []
    for node in ast.walk(ast.parse(data, path)):
        if isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            modules = [] if node.level else [node.module or ""]
        else:
            continue
        for module in modules:
            top = module.split(".")[0]
            if top not in sys.stdlib_module_names and top not in PYTHON_ALLOWED:
                errors.append(f"certify copy: {path}:{node.lineno} imports {module}, which is outside the boundary")
    return errors


def ts_boundary(path: str, data: bytes, copied: set[str], listed: set[str]) -> list[str]:
    errors = []
    for match in IMPORT.finditer(data.decode("utf-8", errors="replace")):
        spec = match.group(1) or match.group(2)
        if spec.startswith("."):
            parts: list[str] = []
            for part in PurePosixPath(path).parent.joinpath(spec).parts:
                if part == "..":
                    parts.pop()
                elif part != ".":
                    parts.append(part)
            ok = "/".join(parts) in copied
        elif spec.startswith(ALIAS[0]):
            ok = ALIAS[1] + spec[len(ALIAS[0]) :] in listed
        else:
            ok = ("/".join(spec.split("/")[:2]) if spec.startswith("@") else spec.split("/")[0]) in TS_PACKAGES
        if not ok:
            errors.append(f"certify copy: {path} imports {spec}, which is outside the boundary")
    return errors


def boundary(files: dict[str, bytes], listed: set[str]) -> list[str]:
    """The imports of the copied files that leave the boundary. ``listed``: the app files that the copy may import."""

    def stems(paths: set[str]) -> set[str]:
        return paths | {PurePosixPath(p).with_suffix("").as_posix() for p in paths}

    copied, listed = stems(set(files)), stems(listed)
    errors = []
    for path, data in sorted(files.items()):
        suffix = PurePosixPath(path).suffix
        if suffix == ".py":
            errors += python_boundary(path, data)
        elif suffix in {".ts", ".tsx"}:
            errors += ts_boundary(path, data, copied, listed)
    return errors


def pull(root: Path, source_repo: Path, ref: str = "HEAD") -> list[str]:
    if not (source_repo / ".git").exists():
        raise UsageError(f"certify copy: no FreeMoCap checkout at {source_repo}")
    sha, files = committed(source_repo, ref)
    for _, target in SOURCES:
        if (root / target).exists():
            shutil.rmtree(root / target)
    for path, data in files.items():
        (root / path).parent.mkdir(parents=True, exist_ok=True)
        (root / path).write_bytes(data)
    lines = [f'"{path}" = "{file_hash(files[path])}"' for path in sorted(files)]
    (root / RECORD).write_text(
        "# Written by tools/certify_copy.py pull. Do not edit it.\n"
        f'commit = "{sha}"\n\n[files]\n' + "\n".join(lines) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return [f"certify copy: copied {len(files)} files of FreeMoCap {sha[:12]}"] + boundary(files, STYLE_SHORTCUTS)


def check(root: Path) -> list[str]:
    """The errors. An empty list is a pass."""
    if not (root / RECORD).is_file():
        return [f"certify copy: no {RECORD}; run: {PULL}"]
    record = read_record(root).get("files", {})
    files = local(root)
    errors = []
    for path in sorted(set(record) | set(files)):
        if path not in files:
            errors.append(f"certify copy: {path} is missing; run: {PULL}")
        elif path not in record:
            errors.append(f"certify copy: {path} is not a file of the copy. Do not add a file here: add it in FreeMoCap")
        elif file_hash(files[path]) != record[path]:
            errors.append(f"certify copy: {path} is not the pinned file. Do not edit the copy: change FreeMoCap first,"
                          f" then run: {PULL}")
    return errors + boundary(files, STYLE_SHORTCUTS)


def main(argv: list[str], root: Path | None = None) -> int:
    parser = argparse.ArgumentParser(prog="certify_copy.py", description=__doc__.split("\n\n")[0])
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("check")
    pull_parser = commands.add_parser("pull")
    pull_parser.add_argument("ref", nargs="?", default="HEAD")
    pull_parser.add_argument("--source", type=Path, default=None)
    try:
        args = parser.parse_args(argv[1:])
    except SystemExit as error:
        return 2 if error.code else 0
    root = root or Path(__file__).resolve().parents[1]
    try:
        if args.command == "pull":
            messages = pull(root, args.source or root.parent / "freemocap", args.ref)
            print("\n".join(messages))
            return 1 if len(messages) > 1 else 0
        errors = check(root)
        print("\n".join(errors) or "certify copy: the copy is equal to its record")
        return 1 if errors else 0
    except UsageError as error:
        print(error)
        return 2
    except CopyError as error:
        print(error)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
