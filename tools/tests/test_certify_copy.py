"""`tools/certify_copy.py`: the pulled copy of the two certify folders of FreeMoCap (T-CERT-330 to T-CERT-337,
`specs/certify.md` 22.1)."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

import certify_copy as cc

REPO_ROOT = Path(__file__).resolve().parents[2]
ENV = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t")
SERVER = "skellycam/certify_app"
UI = "skellycam-ui/src/certify-app"
LISTED = "skellycam-ui/src/components/ui-components/Modal.tsx"

SOURCE_FILES = {
    "freemocap/certify_app/__init__.py": b"",
    "freemocap/certify_app/app.py": b"import json\r\nfrom . import state\r\nimport fastapi\r\n",
    "freemocap/certify_app/state.py": b"from skellycam.core.types.type_overloads import SharedValue\n",
    "freemocap-ui/src/certify-app/texts.ts": b"export const TEXTS = {};\n",
    "freemocap-ui/src/certify-app/Dialog.tsx": (
        b"import React from 'react';\nimport {TEXTS} from './texts';\nimport './dialog.css';\n"
        b"import {Modal} from '@/components/ui-components/Modal';\n"
    ),
    "freemocap-ui/src/certify-app/dialog.css": b".a {}\n",
    "freemocap/other.py": b"not copied\n",
}


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], env=ENV, capture_output=True, check=True, text=True).stdout


def make_source(tmp_path: Path, files: dict[str, bytes] = SOURCE_FILES) -> Path:
    source = tmp_path / "freemocap"
    source.mkdir()
    git(source, "init", "-q")
    git(source, "config", "core.autocrlf", "false")
    commit(source, files)
    return source


def commit(source: Path, files: dict[str, bytes | None]) -> str:
    for path, data in files.items():
        target = source / path
        if data is None:
            target.unlink()
            continue
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
    git(source, "add", "-A")
    git(source, "commit", "-q", "-m", "x")
    return git(source, "rev-parse", "HEAD").strip()


def make_root(tmp_path: Path) -> Path:
    root = tmp_path / "skellycam"
    root.mkdir()
    git(root, "init", "-q")
    (root / ".gitignore").write_text("__pycache__/\n", encoding="utf-8")
    (root / "skellycam-ui").mkdir()
    (root / "skellycam-ui/style-copy.toml").write_text(f'commit = "0"\nfiles = [\n  "{LISTED}",\n]\n', encoding="utf-8")
    return root


@pytest.fixture()
def pulled(tmp_path: Path) -> tuple[Path, Path]:
    source, root = make_source(tmp_path), make_root(tmp_path)
    cc.pull(root, source)
    return root, source


def test_t_cert_330_pull_copies_the_committed_files_with_lf_and_writes_the_record(tmp_path: Path) -> None:
    source, root = make_source(tmp_path), make_root(tmp_path)
    (source / "freemocap/certify_app/state.py").write_bytes(b"uncommitted edit\n")
    cc.pull(root, source)
    assert (root / SERVER / "app.py").read_bytes() == b"import json\nfrom . import state\nimport fastapi\n"
    assert (root / SERVER / "state.py").read_bytes() == SOURCE_FILES["freemocap/certify_app/state.py"]
    assert (root / UI / "Dialog.tsx").is_file()
    assert not (root / "skellycam/other.py").exists()
    record = cc.read_record(root)
    assert record["commit"] == git(source, "rev-parse", "HEAD").strip()
    assert sorted(record["files"]) == sorted([f"{SERVER}/__init__.py", f"{SERVER}/app.py", f"{SERVER}/state.py",
                                              f"{UI}/texts.ts", f"{UI}/Dialog.tsx", f"{UI}/dialog.css"])
    assert record["files"][f"{SERVER}/app.py"] == cc.file_hash(b"import json\nfrom . import state\nimport fastapi\n")


def test_t_cert_331_check_passes_on_the_pulled_copy_with_crlf_and_with_pycache(pulled: tuple[Path, Path]) -> None:
    root, _ = pulled
    assert cc.check(root) == []
    (root / UI / "texts.ts").write_bytes(b"export const TEXTS = {};\r\n")
    assert cc.check(root) == []
    (root / SERVER / "__pycache__").mkdir()
    (root / SERVER / "__pycache__/app.cpython-313.pyc").write_bytes(b"\0")
    assert cc.check(root) == []


@pytest.mark.parametrize("change", ["edited", "added", "removed"])
def test_t_cert_332_check_fails_and_names_the_file(pulled: tuple[Path, Path], change: str) -> None:
    root, _ = pulled
    name = {"edited": f"{SERVER}/app.py", "added": f"{SERVER}/extra.py", "removed": f"{SERVER}/state.py"}[change]
    if change == "removed":
        (root / name).unlink()
    else:
        (root / name).write_bytes(b"import json\n# local edit\n")
    errors = cc.check(root)
    assert len(errors) == 1, errors
    assert name in errors[0]


def test_t_cert_332_check_fails_with_no_record(pulled: tuple[Path, Path]) -> None:
    root, _ = pulled
    (root / cc.RECORD).unlink()
    errors = cc.check(root)
    assert len(errors) == 1 and cc.RECORD in errors[0] and "tools/certify_copy.py pull" in errors[0]


def test_t_cert_333_python_boundary() -> None:
    bad = b"import skellytracker\nfrom freemocap.x import y\nimport requests\n"
    good = (b"from . import state\nimport json\nimport fastapi\n"
            b"from skellycam.core.types.type_overloads import SharedValue\n")
    errors = cc.boundary({f"{SERVER}/leak.py": bad, f"{SERVER}/fine.py": good}, set())
    assert len(errors) == 3, errors
    for module in ("skellytracker", "freemocap.x", "requests"):
        assert any(f"{SERVER}/leak.py" in e and module in e for e in errors), (module, errors)


def test_t_cert_334_ts_boundary() -> None:
    listed = {LISTED}
    bad = (b"import {useAppSelector} from '@/store';\nimport {x} from '@freemocap/client';\n"
           b"import {Other} from '@/components/ui-components/Other';\n")
    good = (b"import React from 'react';\nimport {TEXTS} from './texts';\n"
            b"import {Modal} from '@/components/ui-components/Modal';\n")
    files = {f"{UI}/Leak.tsx": bad, f"{UI}/Fine.tsx": good, f"{UI}/texts.ts": b"export const TEXTS = {};\n"}
    errors = cc.boundary(files, listed)
    assert len(errors) == 3, errors
    for spec in ("@/store", "@freemocap/client", "@/components/ui-components/Other"):
        assert any(f"{UI}/Leak.tsx" in e and spec in e for e in errors), (spec, errors)


def test_t_cert_335_a_second_pull_removes_a_file_that_the_source_removed(pulled: tuple[Path, Path]) -> None:
    root, source = pulled
    sha = commit(source, {"freemocap/certify_app/state.py": None,
                          "freemocap/certify_app/app.py": b"import json\nimport fastapi\n"})
    cc.pull(root, source)
    assert not (root / SERVER / "state.py").exists()
    record = cc.read_record(root)
    assert record["commit"] == sha and f"{SERVER}/state.py" not in record["files"]
    assert cc.check(root) == []


@pytest.mark.parametrize("argv", [[], ["other"], ["pull", "--source", "not-a-checkout"]])
def test_t_cert_336_a_usage_error_exits_2(tmp_path: Path, argv: list[str]) -> None:
    root = make_root(tmp_path)
    if argv[-1:] == ["not-a-checkout"]:
        argv = ["pull", "--source", str(tmp_path / "not-a-checkout")]
    assert cc.main(["certify_copy.py", *argv], root=root) == 2


def test_t_cert_336_exit_codes_of_check(pulled: tuple[Path, Path]) -> None:
    root, _ = pulled
    assert cc.main(["certify_copy.py", "check"], root=root) == 0
    (root / SERVER / "app.py").write_bytes(b"edited\n")
    assert cc.main(["certify_copy.py", "check"], root=root) == 1


def test_t_cert_337_the_copy_of_this_repository_passes_check() -> None:
    assert cc.check(REPO_ROOT) == []
