"""The tests of git in a source checkout and the tree rule (specs/certify.md 3.5.16, T-CERT-186 to T-CERT-201 and
T-CERT-209 to T-CERT-214). No test reads git in the real work tree: "real git" is a temporary repository with a
clean git configuration (T-CERT-187). A fake `Popen` and a fake clock stand in for git in the other tests.
"""

import hashlib
import importlib
import json
import logging
import os
import subprocess
import sys
import threading
import time
import tomllib
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import psutil
import pytest

from skellycam.tests.capture.capture_session import capture_app
from skellycam.tests.certify.report_rules import assert_valid
from skellycam.tests.certify.test_certify import good, paths, product, run_with
from skellycam.tests.pace import bound, one_run

RUN = "skellycam.core.certify.run"
TREE = "skellycam.core.certify.source_tree"
REPO = Path(__file__).resolve().parents[3]
CASES = tomllib.loads((REPO / "certify-tree-rule-cases.toml").read_text(encoding="utf-8"))
SHARED = tomllib.loads((REPO / "certify-tree-rule.toml").read_text(encoding="utf-8"))["shared"]
COMMIT = "0123456789abcdef0123456789abcdef01234567"
OTHER = "fedcba9876543210fedcba9876543210fedcba98"
COMMON = ["--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false"]
BLOB = "ab" * 20
CALLS = [
    ["rev-parse", "--show-prefix", "HEAD"],
    ["ls-tree", "-z", "--full-tree", "HEAD", "--", "certify-tree-rule.toml"],
    ["cat-file", "blob", BLOB],
    ["ls-files", "-v", "-z", "--cached", "--others", "--exclude-per-directory=.gitignore"],
    ["-c", "core.fileMode=false", "-c", "diff.autoRefreshIndex=false", "diff", "HEAD", "--raw", "--numstat", "-z",
     "--no-renames", "--no-abbrev", "--ignore-submodules=none"],
    ["ls-files", "-z", "--others", "--ignored", "--exclude-per-directory=.gitignore", "--", "skellycam/", "shared/",
     ":(top,glob)*.py", ":(top,glob)*.pyc", ":(top,glob)*.pyd", ":(top,glob)*.so", ":(top,glob)*/__init__.py",
     ":(top,glob,icase)**/.gitignore"],
]
GITIGNORE = ("lib/\n*.py[cod]\n*.so\n__pycache__/\n*.log\n/skellycam/build_info.json\n/shadow.py\n/foo/\n/x.pth\n"
             "docs/*.py\n")


def tree():
    return importlib.import_module(TREE)


def rule_text(repo_version=3):
    """The kit block of the rule file of this repository, and a `[repo]` table with `repo_version`."""
    text = (REPO / "certify-tree-rule.toml").read_text(encoding="utf-8")
    block = text[text.index("# kit:certify-tree-rule"):text.index("# /kit") + len("# /kit\n")]
    return (block + f'\n[repo]\nversion = {repo_version}\ncode_roots = ["skellycam/", "shared/"]\nallowed = []\n'
                    'ignored_in_code = ["skellycam/build_info.json"]\n')


SHA = hashlib.sha256(rule_text(3).encode()).hexdigest()  # `package.tree_rule` of the rule file of `make_repo`


# ---------------------------------------------------------------------------
# T-CERT-186: the shared cases
# ---------------------------------------------------------------------------

def case_inputs(case):
    """(listing, changes, ignored, rule) of a case of the cases file, in the form of the git output."""
    listing = "".join(record + "\0" for record in case.get("listing", []))
    raw, numstat = [], []
    for change in case.get("changes", []):
        old_mode, new_mode = change.get("modes", ["100644", "100644"])
        old_id, new_id = ("1" * 40, "1" * 40) if change.get("same_id", False) else ("1" * 40, "0" * 40)
        raw.append(f":{old_mode} {new_mode} {old_id} {new_id} {change['status']}\0{change['path']}\0")
        if "numstat" in change:
            numstat.append(f"{change['numstat']}\t{change['path']}\0")
    ignored = "".join(path + "\0" for path in case.get("ignored", []))
    rule = None if case.get("rule", True) is False else {"shared": SHARED,
                                                         "repo": {**CASES["repo"], **case.get("repo", {})}}
    return listing, "".join(raw + numstat), ignored, rule


@pytest.mark.parametrize("case", CASES["case"], ids=[f"{i}-{c['name']}" for i, c in enumerate(CASES["case"])])
def test_t_cert_186_each_shared_case(case, monkeypatch, tmp_path):
    """T-CERT-186: each case of `certify-tree-rule-cases.toml` through `source_tree.judge`; a case with no rule file
    in the commit through `source_tree.read`, with a fake git whose call 1a gives no record (3.7)."""
    if case.get("rule") == "not-in-commit":
        assert case["expected"] == "no-rule"
        FakeGit(monkeypatch, [CLEAN[0], b""])
        assert tree().read(fake_root(tmp_path)) == (COMMIT, None, None, "no-rule", None)
        return
    assert tree().judge(*case_inputs(case)) is case["expected"]


def test_t_cert_186_the_cases_file_covers_each_row_of_the_spec():
    """The cases file has the 43 case names of the table of 3.5.16, and version 3."""
    names = {case["name"] for case in CASES["case"]}
    spec = (REPO / "specs" / "certify.md").read_text(encoding="utf-8")
    table = spec[spec.index("| Case | Call 2 | Call 3 | Call 4 |"):spec.index("**The rule version**")]
    rows = {line.split("`")[1] for line in table.splitlines()[2:] if line.startswith("| `")}
    assert len(rows) == 43 and names == rows, rows ^ names
    assert CASES["version"] == 3


# ---------------------------------------------------------------------------
# Real git (T-CERT-187)
# ---------------------------------------------------------------------------

@pytest.fixture
def clean_git(monkeypatch, tmp_path):
    """T-CERT-187: `HOME` and `XDG_CONFIG_HOME` in a temporary folder, no system configuration, an empty global
    configuration and no other `GIT_` variable."""
    for name in list(os.environ):
        if name.upper().startswith("GIT_"):
            monkeypatch.delenv(name)
    home = tmp_path / "home"
    home.mkdir()
    (tmp_path / "global.gitconfig").write_bytes(b"")
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setenv("XDG_CONFIG_HOME", str(home / ".config"))
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(tmp_path / "global.gitconfig"))
    return tmp_path


def git(root, *args, check=True):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t")
    result = subprocess.run(["git", *args], cwd=root, env=env, capture_output=True, check=False)
    assert not check or result.returncode == 0, result.stderr.decode(errors="replace")
    return result.stdout.decode().strip()


def write(root, files):
    for name, content in files.items():
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content if isinstance(content, bytes) else content.encode())


def make_repo(root, attributes=True, rule=True):
    """A source root with a package folder `skellycam/`, a folder `shared/`, the kit line-ends block, a rule file
    (`[shared]` version 2, `[repo]` version 3) and one commit. Returns the commit."""
    files = {"skellycam/__init__.py": "", "skellycam/a.py": "a = 1\nb = 2\n", "skellycam/b.py": "c = 3\n",
             "skellycam/x.bin": b"\x00\x01\x02\x03", "shared/s.txt": "s\n", "README.md": "r\n", "docs/a.md": "a\n",
             "uv.lock": "u\n", "skellycam-ui/package-lock.json": "{}\n", "skellycam-docs/package-lock.json": "{}\n",
             ".gitignore": GITIGNORE}
    if attributes:
        files[".gitattributes"] = "* text=auto eol=lf\n"
    if rule:
        files["certify-tree-rule.toml"] = rule_text(3)
    write(root, files)
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "a")
    return git(root, "rev-parse", "HEAD")


def restore(root):
    git(root, "reset", "-q", "--hard")
    git(root, "clean", "-q", "-fdx")


def modified(root):
    commit, value, rule, word, sha = tree().read(root)
    assert word == "git" and commit is not None, (commit, value, rule, word, sha)
    return value


@pytest.fixture
def repo(clean_git):
    root = clean_git / "src"
    root.mkdir()
    return root, make_repo(root)


def test_t_cert_187_a_clean_checkout(repo):
    """T-CERT-187: the commit of HEAD, `false`, `"2.3"`, `git` and the sha256 of the committed rule file; a stale
    build file beside changes nothing."""
    root, head = repo
    stale = write_build(root / "skellycam" / "build_info.json", commit=OTHER, tree_modified=True)
    run = product(RUN)
    assert run.build_values(stale) == (head, False, "2.3", "git", SHA)
    assert not {"no-commit", "modified-tree"} & set(run.evidence_reasons("2.0.0", head, False, "git", []))


def test_t_cert_188_changes(repo):
    """T-CERT-188: one change at a time from the clean checkout."""
    root, _ = repo

    def edit(name):
        return lambda: (root / name).write_bytes((root / name).read_bytes() + b"x\n")

    def new(name):
        return lambda: write(root, {name: "n\n"})
    changes = [("skellycam/a.py", edit("skellycam/a.py"), True), ("README.md", edit("README.md"), False),
               ("delete docs/a.md", lambda: (root / "docs" / "a.md").unlink(), False),
               ("notes.txt", new("notes.txt"), True), ("NOTES.md", new("NOTES.md"), False),
               ("skellycam/new.py", new("skellycam/new.py"), True), ("uv.lock", edit("uv.lock"), True),
               ("ui lock", edit("skellycam-ui/package-lock.json"), True),
               ("docs lock", edit("skellycam-docs/package-lock.json"), False),
               (".gitignore", edit(".gitignore"), True),
               ("move a doc into the code", lambda: git(root, "mv", "docs/a.md", "skellycam/a_doc.md"), True)]
    for name, change, expected in changes:
        change()
        assert modified(root) is expected, name
        restore(root)
        assert modified(root) is False, name


def test_t_cert_189_ignored_files(repo):
    """T-CERT-189: the ignored files in the code roots and the importable files in the source root."""
    root, _ = repo
    cases = [("skellycam/x.pyd", True), ("skellycam/lib/new.py", True), ("shared/x.so", True),
             ("skellycam/__pycache__/a.pyc", False), ("skellycam/run.log", False),
             ("skellycam/build_info.json", False), ("shadow.py", True), ("a.pyc", True), ("a.pyd", True),
             ("a.so", True), ("foo/__init__.py", True), ("x.pth", False), ("docs/x.py", False)]
    for name, expected in cases:
        write(root, {name: "x\n"})
        assert git(root, "status", "--porcelain") == "", f"{name} must be ignored by the .gitignore of the test"
        assert modified(root) is expected, name
        restore(root)


def test_t_cert_190_settings_and_personal_excludes(repo, clean_git):
    """T-CERT-190 [U Q1201]: settings of the repository change nothing; a personal ignore line hides no file
    outside the code roots; `.venv/` with its own `.gitignore` stays class B."""
    root, _ = repo
    marker = clean_git / "marker.txt"
    script = clean_git / "marker.sh"
    script.write_bytes(f"#!/bin/sh\necho x > '{marker.as_posix()}'\n".encode())
    script.chmod(0o755)
    excludes = clean_git / "excludes"
    excludes.write_bytes(b"*.py\n")

    def config(*pairs):
        def apply():
            for key, value in pairs:
                git(root, "config", key, value)
        return apply

    def info_exclude(text):
        return lambda: write(root, {".git/info/exclude": text})
    settings = [("showUntrackedFiles", config(("status.showUntrackedFiles", "no"))),
                ("excludesFile", config(("core.excludesFile", excludes.as_posix()))),
                ("info/exclude", info_exclude("*.py\n")),
                ("ignoreSubmodules", config(("diff.ignoreSubmodules", "all"))),
                ("autoRefreshIndex", config(("diff.autoRefreshIndex", "true"))),
                ("quotepath", config(("core.quotepath", "false"))),
                ("fsmonitor and external", config(("core.fsmonitor", script.as_posix()),
                                                  ("diff.external", script.as_posix())))]
    for name, apply in settings:
        apply()
        write(root, {"skellycam/new.py": "n\n"})
        assert modified(root) is True, name
        (root / "skellycam" / "new.py").unlink()
        assert modified(root) is False, name
        assert not marker.exists(), name
        for section in ("status", "diff"):
            git(root, "config", "--local", "--remove-section", section, check=False)
        for key in ("core.excludesFile", "core.quotepath", "core.fsmonitor"):
            git(root, "config", "--local", "--unset", key, check=False)
        write(root, {".git/info/exclude": ""})
    excludes.write_bytes(b"notes.txt\nuv.toml\n")
    for name in ("notes.txt", "uv.toml"):
        for hide in (config(("core.excludesFile", excludes.as_posix())), info_exclude("notes.txt\nuv.toml\n")):
            hide()
            write(root, {name: "x\n"})
            assert git(root, "status", "--porcelain") == "", name
            assert modified(root) is True, name  # Q1201: a personal ignore line hides nothing
            restore(root)
            git(root, "config", "--local", "--unset", "core.excludesFile", check=False)
            write(root, {".git/info/exclude": ""})
    write(root, {".venv/.gitignore": "*\n", ".venv/a.py": "x\n"})
    assert modified(root) is False


def test_t_cert_217_an_untracked_gitignore(repo):
    """T-CERT-217 [U Q1212]: an untracked `.gitignore` is class A unless `allowed` matches its path, also when it
    ignores itself; the files that it hides need no read."""
    root, _ = repo
    cases = [({"tools/.gitignore": "*\n", "tools/new.py": "x\n"}, True),
             ({"tools/.gitignore": "new.py\n", "tools/new.py": "x\n"}, True),
             ({"tools/.GITIGNORE": "*\n", "tools/new.py": "x\n"}, True),
             ({"skellycam-ui/src/.gitignore": "*\n", "skellycam-ui/src/new.js": "x\n"}, True),
             ({"skellycam/.gitignore": "*\n", "skellycam/new.py": "x\n"}, True),
             ({"lib/sub/.gitignore": "*\n"}, True),
             ({"docs/x/.gitignore": "*\n", "docs/x/b.md": "x\n"}, False),
             ({".venv/.gitignore": "*\n", ".venv/a.py": "x\n"}, False),
             # the marker of `uv build` in its output folder; the folder itself stays class A
             ({"dist/.gitignore": "*\n", "dist/skellycam-1-py3-none-any.whl": "x\n"}, False),
             ({"dist/new.py": "x\n"}, True),
             ({"skellycam/dist/.gitignore": "*\n"}, True)]
    for files, expected in cases:
        write(root, files)
        assert modified(root) is expected, files
        restore(root)
        assert modified(root) is False, files
    git(root, "rm", "-q", "--cached", ".gitignore")  # the root `.gitignore` becomes untracked
    git(root, "commit", "-q", "-m", "no root .gitignore")
    assert modified(root) is True, "untracked root .gitignore"
    write(root, {".gitignore": "*\n"})
    assert modified(root) is True, "untracked root .gitignore that ignores itself"


def test_t_cert_191_line_ends_and_mode_bits(repo, clean_git):
    """T-CERT-191 [U Q1194, Q1198]: a line-ends-only copy is not a change; a mode change never counts; a change of
    content counts, also with a mode change."""
    root, _ = repo
    crlf = b"a = 1\r\nb = 2\r\n"
    for value in ("false", "true", "input"):
        git(root, "config", "core.autocrlf", value)
        write(root, {"skellycam/a.py": crlf})
        assert modified(root) is False, value
        write(root, {"skellycam/a.py": b"a = 9\r\nb = 2\r\n"})
        assert modified(root) is True, value
        restore(root)
    git(root, "config", "core.autocrlf", "false")
    write(root, {"skellycam/a.py": crlf})
    git(root, "add", "skellycam/a.py")
    assert modified(root) is False, "staged"
    restore(root)
    assert modified(root) is False, "restored"
    if os.name == "posix":  # Windows has no exec bit in the work tree
        git(root, "config", "core.fileMode", "true")
        (root / "skellycam" / "a.py").chmod(0o755)
        assert modified(root) is False, "chmod"
        restore(root)
    for name in ("skellycam/a.py", "skellycam/x.bin"):
        git(root, "update-index", "--chmod=+x", name)
        assert modified(root) is False, name
        restore(root)
    git(root, "update-index", "--chmod=+x", "skellycam/a.py")
    write(root, {"skellycam/a.py": "a = 9\nb = 2\n"})
    assert modified(root) is True, "text change and mode"
    restore(root)
    git(root, "update-index", "--chmod=+x", "skellycam/x.bin")
    write(root, {"skellycam/x.bin": b"\x00\x01\x02\x04"})
    assert modified(root) is True, "binary change and mode"
    restore(root)
    write(root, {"skellycam/empty.py": b""})
    git(root, "add", "skellycam/empty.py")
    assert modified(root) is True, "empty file staged as new"
    plain = clean_git / "plain"
    plain.mkdir()
    make_repo(plain, attributes=False)
    git(plain, "config", "core.autocrlf", "false")
    write(plain, {"skellycam/a.py": crlf})
    assert modified(plain) is True, "no attribute"


def test_t_cert_192_other_checkouts(repo, clean_git):
    """T-CERT-192: a worktree, a shallow clone and a detached HEAD each give the commit of their own HEAD."""
    root, head = repo
    write(root, {"docs/b.md": "b\n"})
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "b")
    second = git(root, "rev-parse", "HEAD")
    git(root, "worktree", "add", "-q", "--detach", str(clean_git / "wt"), head)
    assert tree().read(clean_git / "wt") == (head, False, "2.3", "git", SHA)
    git(clean_git, "clone", "-q", "--depth", "1", root.as_uri(), "shallow")
    assert tree().read(clean_git / "shallow") == (second, False, "2.3", "git", SHA)
    git(root, "checkout", "-q", "--detach", head)
    assert tree().read(root) == (head, False, "2.3", "git", SHA)


def test_t_cert_193_not_the_top_and_no_commit(clean_git):
    """T-CERT-193 [U Q1195]: a source root inside another repository gives `not-top`, never the commit of the other
    repository; a repository with no commit gives `git-failed`."""
    outer = clean_git / "outer"
    outer.mkdir()
    make_repo(outer)
    inner = outer / "vendored" / "src"
    (inner / ".git").mkdir(parents=True)
    (inner / "skellycam").mkdir()
    assert tree().read(inner) == (None, None, None, "not-top", None)
    empty = clean_git / "empty"
    empty.mkdir()
    git(empty, "init", "-q")
    assert tree().read(empty) == (None, None, None, "git-failed", None)


@pytest.fixture
def count_calls(monkeypatch):
    calls = []
    source_tree = tree()
    real = source_tree.subprocess.Popen

    class Spy(real):
        def __init__(self, args, *rest, **options):
            calls.append(args)
            super().__init__(args, *rest, **options)
    monkeypatch.setattr(source_tree, "subprocess", SimpleNamespace(
        Popen=Spy, DEVNULL=subprocess.DEVNULL, TimeoutExpired=subprocess.TimeoutExpired))
    return calls


def test_t_cert_194_the_rule_file(repo, count_calls):
    """T-CERT-194: no valid rule file gives `null` and `true`, also with a clean tree, and only calls 1, 1a and 1b
    run; a changed rule file that allows itself gives `true`; a commit with no rule file gives `null`, `null` and
    `no-rule`, and only calls 1 and 1a run (3.7)."""
    root, head = repo
    rule = root / "certify-tree-rule.toml"
    bad = {"none": None, "does not parse": "[shared\n", "version is a string": rule_text(3).replace(
        "version = 2", 'version = "2"', 1)}
    for name, text in bad.items():
        for notes in (False, True):
            restore(root)
            if text is None:
                rule.unlink()
            else:
                rule.write_text(text, encoding="utf-8")
            if notes:
                write(root, {"NOTES.md": "n\n"})
            count_calls.clear()
            assert tree().read(root) == (head, True, None, "git", SHA), (name, notes)
            assert len(count_calls) == 3, (name, notes, count_calls)
    restore(root)
    rule.write_text(rule_text(3).replace("allowed = []", 'allowed = ["certify-tree-rule.toml"]'), encoding="utf-8")
    count_calls.clear()
    assert tree().read(root) == (head, True, "2.3", "git", SHA)
    assert len(count_calls) == 6
    restore(root)
    git(root, "rm", "-q", "certify-tree-rule.toml")
    git(root, "commit", "-q", "-m", "no rule")
    no_rule = git(root, "rev-parse", "HEAD")
    for name in ("no file in the tree", "a valid file in the tree"):
        count_calls.clear()
        assert tree().read(root) == (no_rule, None, None, "no-rule", None), name
        assert len(count_calls) == 2, (name, count_calls)
        rule.write_text(rule_text(3), encoding="utf-8")


def test_t_cert_194_a_committed_rule_file_that_is_not_valid(clean_git):
    """T-CERT-194 (3.7): a commit whose rule file does not parse gives `true` and no sha256, also when the tree holds
    the same bytes."""
    root = clean_git / "broken"
    root.mkdir()
    make_repo(root, rule=False)
    write(root, {"certify-tree-rule.toml": "[shared\n"})
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "broken rule")
    assert tree().read(root) == (git(root, "rev-parse", "HEAD"), True, None, "git", None)


def test_t_cert_194_a_record_that_is_not_a_blob(monkeypatch, tmp_path):
    """T-CERT-194 (3.5.16 rule 7): a folder or a submodule at the path of the rule file in the commit is no rule file:
    `null`, `null` and `no-rule`, and only calls 1 and 1a run."""
    root = fake_root(tmp_path)
    for record in (f"040000 tree {BLOB}\tcertify-tree-rule.toml\0", f"160000 commit {BLOB}\tcertify-tree-rule.toml\0"):
        with monkeypatch.context() as patch:
            fake = FakeGit(patch, [CLEAN[0], record.encode()])
            assert tree().read(root) == (COMMIT, None, None, "no-rule", None), record
        assert len(fake.calls) == 2, record


def test_t_cert_195_the_index_does_not_change(repo):
    """T-CERT-195: a stat-dirty file and a CRLF copy; the read writes nothing in `.git/index`."""
    root, _ = repo
    future = time.time() + 3600
    os.utime(root / "skellycam" / "a.py", (future, future))
    write(root, {"skellycam/b.py": b"c = 3\r\n"})
    index = root / ".git" / "index"
    before = (index.read_bytes(), index.stat().st_mtime_ns)
    assert modified(root) is False
    assert (index.read_bytes(), index.stat().st_mtime_ns) == before


# ---------------------------------------------------------------------------
# A fake git (T-CERT-196 to T-CERT-198)
# ---------------------------------------------------------------------------

CLEAN = [b"\n" + COMMIT.encode() + b"\n", f"100644 blob {BLOB}\tcertify-tree-rule.toml\0".encode(),
         rule_text(3).encode(), b"H skellycam/a.py\0", b"", b""]


class FakeGit:
    """A fake `Popen` of the git calls. Each answer is the bytes of call n with exit code 0, a pair (bytes, code),
    an exception that the start raises, or "hang" (the wait raises `TimeoutExpired`). The fake clock moves `step`
    seconds at each wait."""

    def __init__(self, monkeypatch, answers, step=0.0):
        self.answers, self.step, self.calls, self.waits, self.killed, self.now = list(answers), step, [], [], [], 0.0
        source_tree = tree()
        fake = self

        class Process:
            pid = -1

            def __init__(self, args, **options):
                fake.calls.append((args, options))
                answer = fake.answers[len(fake.calls) - 1]
                if isinstance(answer, BaseException):
                    raise answer
                self.args = args
                self.out, self.code = (answer, 0) if isinstance(answer, bytes) else (b"", None) if answer == "hang" \
                    else answer
                options["stdout"].write(self.out)
                options["stderr"].write(b"fatal: detected dubious ownership in repository" if self.code else b"")

            def wait(self, timeout=None):
                fake.waits.append(timeout)
                fake.now += fake.step
                if self.code is None:
                    raise subprocess.TimeoutExpired(self.args, timeout)
                return self.code

            def kill(self):
                fake.killed.append(self)
        monkeypatch.setattr(source_tree, "subprocess", SimpleNamespace(
            Popen=Process, DEVNULL=subprocess.DEVNULL, TimeoutExpired=subprocess.TimeoutExpired))
        monkeypatch.setattr(source_tree, "CLOCK", lambda: fake.now)
        monkeypatch.setattr(source_tree, "_kill_tree", lambda process: fake.killed.append(process))


def fake_root(tmp_path, rule=True):
    root = tmp_path / "src"
    root.mkdir()
    if rule:
        (root / "certify-tree-rule.toml").write_text(rule_text(3), encoding="utf-8")
    return root


def test_t_cert_196_a_name_that_does_not_decode(monkeypatch, tmp_path, clean_git):
    """T-CERT-196: the bytes `? skellycam/\\xff.py` of call 2; a name that is not ASCII with `core.quotepath=false`;
    on Linux, a real file name with the byte 0xff."""
    root = fake_root(tmp_path)
    with monkeypatch.context() as patch:
        FakeGit(patch, [*CLEAN[:3], b"? skellycam/\xff.py\0", b"", b""])
        assert tree().read(root) == (COMMIT, True, "2.3", "git", SHA)
    real = clean_git / "real"
    real.mkdir()
    make_repo(real)
    git(real, "config", "core.quotepath", "false")
    write(real, {"skellycam/Łódź.py": "x\n"})
    assert modified(real) is True
    restore(real)
    if sys.platform.startswith("linux"):  # macOS and Windows refuse a name that is not UTF-8
        (real / "skellycam").joinpath(os.fsdecode(b"\xff.py")).write_bytes(b"x\n")
        assert modified(real) is True


def test_t_cert_197_failures(monkeypatch, tmp_path, caplog):
    """T-CERT-197 [U Q1195]: each failure gives `null` values and its word; no text of git is in a log record."""
    caplog.set_level(logging.DEBUG)
    root = fake_root(tmp_path)
    cases = [([FileNotFoundError("git")], "no-git"), ([(b"", 128)], "git-failed"), (["hang"], "git-timed-out"),
             ([b"\n" + COMMIT[:39].encode() + b"\n"], "not-top"), ([b"junk\n"], "not-top"),
             ([b"sub/\n" + COMMIT.encode() + b"\n"], "not-top"), ([*CLEAN[:5], (b"", 1)], "git-failed"),
             ([*CLEAN[:2], (b"", 1)], "git-failed")]
    for answers, word in cases:
        with monkeypatch.context() as patch:
            fake = FakeGit(patch, answers)
            assert tree().read(root) == (None, None, None, word, None), answers
            assert len(fake.killed) == (1 if word == "git-timed-out" else 0), answers
    assert "dubious" not in caplog.text


def test_t_cert_198_the_form_of_the_calls(monkeypatch, tmp_path):
    """T-CERT-198: the six argument lists, the start options, the environment and the shared deadline."""
    names = ["GIT_DIR", "GIT_INDEX_FILE", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0",
             "GIT_CONFIG_VALUE_0", "GIT_ATTR_SOURCE", "GIT_REPLACE_REF_BASE"]
    for name in names:
        monkeypatch.setenv(name, "x")
    kept = {"GIT_CONFIG_GLOBAL": "g", "GIT_CONFIG_SYSTEM": "s", "GIT_CONFIG_NOSYSTEM": "1"}
    for name, value in kept.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("SKELLYCAM_TEST_OTHER", "stays")
    root = fake_root(tmp_path)
    with monkeypatch.context() as patch:
        fake = FakeGit(patch, CLEAN, step=1.5)
        assert tree().read(root) == (COMMIT, False, "2.3", "git", SHA)
    assert [args for args, _ in fake.calls] == [["git", *COMMON, *call] for call in CALLS]
    for _, options in fake.calls:
        assert not options.get("shell") and options["stdin"] == subprocess.DEVNULL
        assert hasattr(options["stdout"], "fileno") and hasattr(options["stderr"], "fileno")
        assert options["cwd"] == root
        assert options["creationflags"] == getattr(subprocess, "CREATE_NO_WINDOW", 0)
        env = options["env"]
        assert not [n for n in env if n.upper().startswith("GIT_") and n.upper() not in {*kept, "GIT_TERMINAL_PROMPT"}]
        assert {n: env[n] for n in kept} == kept and env["GIT_TERMINAL_PROMPT"] == "0"
        assert env["SKELLYCAM_TEST_OTHER"] == "stays"
    assert fake.waits == [10.0, 8.5, 7.0, 5.5, 4.0, 2.5]
    with monkeypatch.context() as patch:
        fake = FakeGit(patch, CLEAN, step=4.0)
        assert tree().read(root) == (None, None, None, "git-timed-out", None)
    assert fake.waits == [10.0, 6.0, 2.0] and len(fake.calls) == 3


# ---------------------------------------------------------------------------
# The source of the values and the report (T-CERT-199 to T-CERT-201, T-CERT-210)
# ---------------------------------------------------------------------------

def write_build(path, **content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content), encoding="utf-8")
    return path


@pytest.fixture
def no_git_call(monkeypatch):
    """A spy on `subprocess.run` and `subprocess.Popen` that fails the test on a git call."""
    real_run, real_popen = subprocess.run, subprocess.Popen

    def guard(args):
        assert "git" not in str(args).lower(), args

    def run(args, *rest, **options):
        guard(args)
        return real_run(args, *rest, **options)

    class Popen(real_popen):
        def __init__(self, args, *rest, **options):
            guard(args)
            super().__init__(args, *rest, **options)
    monkeypatch.setattr(subprocess, "run", run)
    monkeypatch.setattr(subprocess, "Popen", Popen)


def test_t_cert_199_a_frozen_or_installed_build_reads_only_the_build_file(monkeypatch, tmp_path, no_git_call):
    """T-CERT-199 [U Q1178]: a frozen run, also with a `.git` folder beside, and an installed package read only the
    build file; no git call."""
    run = product(RUN)
    frozen = write_build(tmp_path / "frozen" / "skellycam" / "build_info.json", commit=COMMIT, tree_modified=False)
    (tmp_path / "frozen" / ".git").mkdir()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    assert run.build_values(frozen) == (COMMIT, False, None, "build-file", None)
    monkeypatch.delattr(sys, "frozen")
    installed = write_build(tmp_path / "installed" / "skellycam" / "build_info.json", commit=COMMIT,
                            tree_modified=False, tree_rule="1.2")
    assert run.build_values(installed) == (COMMIT, False, "1.2", "build-file", None)
    missing = tmp_path / "none" / "skellycam" / "build_info.json"
    assert run.build_values(missing) == (None, None, None, "build-file", None)
    assert {"no-commit", "modified-tree"} <= set(run.evidence_reasons("2.0.0", None, None, "none", []))


def test_t_cert_204_the_forms_of_the_build_file(tmp_path):
    """T-CERT-204, the product part: two keys (an older build) and three keys are valid; a fourth key or a
    `tree_rule` that is not `<integer>.<integer>` is not."""
    read = product(RUN).read_build_info
    forms = [({}, (COMMIT, False, None)), ({"tree_rule": "1.2"}, (COMMIT, False, "1.2")),
             ({"tree_rule": None}, (COMMIT, False, None)), ({"tree_rule": "1.2", "extra": 1}, (None, None, None)),
             ({"tree_rule": "1"}, (None, None, None)), ({"tree_rule": "a.b"}, (None, None, None)),
             ({"tree_rule": 1.2}, (None, None, None))]
    for index, (more, expected) in enumerate(forms):
        path = write_build(tmp_path / f"{index}.json", commit=COMMIT, tree_modified=False, **more)
        assert read(path) == expected, more


def source_checkout(monkeypatch, tmp_path):
    """A source checkout for a run: `.git` beside the package folder, a rule file, and `BUILD_INFO` there."""
    root = fake_root(tmp_path)
    (root / ".git").mkdir()
    monkeypatch.setattr(product(RUN), "BUILD_INFO", root / "skellycam" / "build_info.json")
    return root


@pytest.mark.parametrize("changed", [False, True])
def test_t_cert_200_the_report_fields(monkeypatch, tmp_path, changed):
    """T-CERT-200 [U Q1186, Q1193]: `package` has its four keys and `tree_check` and `tree_rule` (3.7);
    `details.tree_rule` and `details.tree_read`; no path or count of a class in the report; `modified-tree` only
    with `true`."""
    source_checkout(monkeypatch, tmp_path)
    listing = b"H skellycam/a.py\0" + (b"? skellycam/new_module.py\0" if changed else b"")
    with capture_app(monkeypatch, [good()]) as app:
        FakeGit(monkeypatch, [*CLEAN[:3], listing, b"", b""])
        report = run_with(app, tmp_path)
    assert_valid(report)
    assert report["package"] == {"name": "skellycam", "version": report["package"]["version"], "commit": COMMIT,
                                 "tree_modified": changed, "tree_check": "git", "tree_rule": SHA}
    assert report["details"]["tree_rule"] == "2.3" and report["details"]["tree_read"] == "git"
    text = json.dumps(report)
    assert "new_module" not in text and "skellycam/a.py" not in text
    reasons = report["evidence"]["reasons"]
    assert ("modified-tree" in reasons) is changed and "no-commit" not in reasons


def quick_no_camera(tmp_path, **options):
    (tmp_path / "recordings").mkdir(parents=True, exist_ok=True)
    return product(RUN).run("quick", devices=[], **paths(tmp_path), **options)


def test_t_cert_201_no_cached_value(monkeypatch, repo):
    """T-CERT-201: two reports in one process; the second sees the new file."""
    root, head = repo
    monkeypatch.setattr(product(RUN), "BUILD_INFO", root / "skellycam" / "build_info.json")
    first = quick_no_camera(root.parent / "first")
    write(root, {"skellycam/new.py": "n\n"})
    second = quick_no_camera(root.parent / "second")
    assert (first["package"]["commit"], first["package"]["tree_modified"]) == (head, False)
    assert (second["package"]["commit"], second["package"]["tree_modified"]) == (head, True)


def test_t_cert_210_the_budget_a_cancel_and_an_abandon(monkeypatch, tmp_path):
    """T-CERT-210: the read is outside the budget; a cancel or an abandon gives no git call and `skipped`. The budget
    runs have a fake camera: a quick run with no camera writes no rows [U Q1458], so it has no row to compare."""
    source_checkout(monkeypatch, tmp_path)

    def quick_one_camera(patch, folder):
        folder.mkdir(parents=True)
        with capture_app(patch, [good()]) as app:
            return run_with(app, folder, budget_s=0.0)

    with monkeypatch.context() as patch:
        FakeGit(patch, CLEAN)
        spent = quick_one_camera(patch, tmp_path / "a")
    with monkeypatch.context() as patch:
        patch.setattr(product(RUN), "BUILD_INFO", tmp_path / "installed" / "skellycam" / "build_info.json")
        baseline = quick_one_camera(patch, tmp_path / "b")
    assert (spent["package"]["commit"], spent["package"]["tree_modified"]) == (COMMIT, False)
    assert spent["details"]["tree_read"] == "git"
    assert set(spent["evidence"]["reasons"]) == set(baseline["evidence"]["reasons"]) - {"no-commit", "modified-tree"}
    stopped = [c["name"] for c in baseline["checks"] if c.get("reason") == "over-budget"]
    assert stopped  # the compare below has rows
    assert [c["name"] for c in spent["checks"] if c.get("reason") == "over-budget"] == stopped
    for stop in ("cancel", "abandon"):
        event = threading.Event()
        event.set()
        with monkeypatch.context() as patch:
            fake = FakeGit(patch, [])
            report = quick_no_camera(tmp_path / stop, **{stop: event})
        assert fake.calls == [], stop
        assert (report["package"]["commit"], report["package"]["tree_modified"]) == (None, None), stop
        assert (report["details"]["tree_rule"], report["details"]["tree_read"]) == (None, "skipped"), stop
        assert "tree_rule" not in report["package"], stop  # 3.7: git did not read the commit


def test_t_cert_263_format_1_11_0(monkeypatch, tmp_path):
    """T-CERT-263 (3.7): the schema id, `tree_check`, `tree_rule` and `tree-not-checked` for each source of the
    values; `setups` in the plan and as an option; `memory_bytes` in whole MiB."""
    run = product(RUN)
    source_checkout(monkeypatch, tmp_path)
    sources = [("git clean", CLEAN, ("git", SHA, False)),
               ("git changed", [*CLEAN[:3], b"? skellycam/new.py\0", b"", b""], ("git", SHA, True)),
               ("no rule in the commit", [CLEAN[0], b""], ("none", None, None))]
    for name, answers, (check, sha, value) in sources:
        with monkeypatch.context() as patch:
            FakeGit(patch, answers)
            report = quick_no_camera(tmp_path / name.replace(" ", "-"))
        assert_valid(report)
        package, reasons = report["package"], report["evidence"]["reasons"]
        assert report["schema"] == "skellycertify.report/1.13.0-alpha.3", name
        assert (package["tree_modified"], package["tree_check"], package["tree_rule"]) == (value, check, sha), name
        assert "tree-not-checked" not in reasons, name
        assert ("modified-tree" in reasons) is (value is not False), name
    assert report["details"]["tree_read"] == "no-rule"
    failures = [("no-git", [FileNotFoundError("git")]), ("git-failed", [(b"", 128)]),
                ("git-timed-out", ["hang"]), ("not-top", [b"junk\n"])]
    for word, answers in failures:  # 3.7: git did not read the commit, so no `tree_rule`
        with monkeypatch.context() as patch:
            FakeGit(patch, answers)
            report = quick_no_camera(tmp_path / word)
        assert report["details"]["tree_read"] == word
        assert report["package"]["tree_check"] == "none" and "tree_rule" not in report["package"], word
    installed = tmp_path / "installed" / "skellycam" / "build_info.json"
    for name, build, (check, value) in (("build file false", True, ("build-file", False)),
                                        ("no build file", False, ("none", None))):
        if build:
            write_build(installed, commit=COMMIT, tree_modified=False, tree_rule="2.3")
        else:
            installed.unlink()
        monkeypatch.setattr(run, "BUILD_INFO", installed)
        report = quick_no_camera(tmp_path / name.replace(" ", "-"))
        assert_valid(report)
        package, reasons = report["package"], report["evidence"]["reasons"]
        assert (package["tree_modified"], package["tree_check"]) == (value, check), name
        assert "tree_rule" not in package, name
        assert ("tree-not-checked" in reasons) is build, name
    plan = run.plan("quick", devices=[])
    assert plan["setups"] == []
    seen = []
    monkeypatch.setattr(run, "run", lambda level, *args, **options: seen.append(("run", options)) or {})
    monkeypatch.setattr(run, "plan", lambda level, *args, **options: seen.append(("plan", options)) or {})
    product("skellycam").certify("quick", setups=["x"])
    product("skellycam").certify_plan("quick", setups=["x"])
    assert [kind for kind, _ in seen] == ["run", "plan"] and all("setups" not in options for _, options in seen)
    total = 16 * 1048576 + 12345
    monkeypatch.setattr(run.psutil, "virtual_memory", lambda: SimpleNamespace(total=total))
    memory = run._host()["memory_bytes"]
    assert memory % 1048576 == 0 and memory <= total and total - memory < 1048576


# ---------------------------------------------------------------------------
# T-CERT-209: a real process tree past the deadline
# ---------------------------------------------------------------------------

FAKE_GIT = """import os, subprocess, sys, time
role = os.environ.get("FAKE_GIT_ROLE", "git")
with open(os.environ["FAKE_GIT_PIDS"], "a", encoding="utf-8") as ids:
    ids.write(f"{os.getpid()}\\n")
if role != "grandchild":
    env = dict(os.environ, FAKE_GIT_ROLE="child" if role == "git" else "grandchild")
    subprocess.Popen([sys.executable, __file__], env=env, stdin=subprocess.DEVNULL, stdout=sys.stdout,
                     stderr=sys.stderr)
time.sleep(30)
"""


def alive(pid):
    try:
        return psutil.Process(pid).status() != psutil.STATUS_ZOMBIE
    except psutil.Error:
        return False


def kill_run(tmp_path):
    """The read with a fake git that starts a child, the child a grandchild; all three keep the output file open and
    sleep 30 s. Returns data only (`one_run`)."""
    source_tree = tree()
    script, ids = tmp_path / "fake_git.py", tmp_path / "ids.txt"
    script.write_text(FAKE_GIT, encoding="utf-8")
    root = fake_root(tmp_path)
    try:
        with mock.patch.object(source_tree, "GIT", [sys.executable, str(script)]), \
                mock.patch.dict(os.environ, {"FAKE_GIT_PIDS": str(ids)}):
            t0 = time.monotonic()
            answer = source_tree.read(root)
            seconds = time.monotonic() - t0
        pids = [int(line) for line in ids.read_text(encoding="utf-8").split()]
        t1 = time.monotonic()
        while any(alive(pid) for pid in pids) and time.monotonic() - t1 < 10.0:
            time.sleep(0.02)
        return dict(answer=answer, seconds=seconds, pids=pids, gone_after=time.monotonic() - t1,
                    left=[pid for pid in pids if alive(pid)])
    finally:
        for pid in [int(line) for line in ids.read_text(encoding="utf-8").split()] if ids.exists() else []:
            try:
                psutil.Process(pid).kill()
            except psutil.Error:
                pass


@pytest.mark.alone  # Q1584: shares one run with its `pace` twin
@pytest.mark.certify_slow
def test_t_cert_209_the_killed_tree_is_gone(tmp_path):
    """T-CERT-209: `git-timed-out`; the fake, its child and its grandchild all end. A build that kills only the
    direct children of git fails this test."""
    result = one_run("t-cert-209", lambda: kill_run(tmp_path))
    assert result["answer"] == (None, None, None, "git-timed-out", None)
    assert len(result["pids"]) == 3 and result["left"] == [], result


@pytest.mark.pace
def test_t_cert_209_the_read_and_the_kill_end_within_their_bounds(tmp_path):
    """T-CERT-209: the read returns within 10 s plus 2 s, and no process of the tree is alive 1 s after it."""
    result = one_run("t-cert-209", lambda: kill_run(tmp_path))
    assert result["seconds"] <= bound(10.0, 12.0), result
    assert result["gone_after"] <= bound(0.0, 1.0), result


# ---------------------------------------------------------------------------
# T-CERT-211 to T-CERT-214
# ---------------------------------------------------------------------------

def test_t_cert_211_marked_files_and_a_sparse_checkout(repo):
    """T-CERT-211 [U Q1199]: a marked file gives `true`, also with no edit; a sparse checkout gives `true`; its
    repair gives `false`."""
    root, _ = repo
    git(root, "update-index", "--assume-unchanged", "skellycam/a.py")
    write(root, {"skellycam/a.py": "a = 9\nb = 2\n"})
    assert git(root, "status", "--porcelain") == ""
    assert modified(root) is True, "assume-unchanged"
    git(root, "update-index", "--no-assume-unchanged", "skellycam/a.py")
    restore(root)
    git(root, "update-index", "--skip-worktree", "skellycam/b.py")
    assert modified(root) is True, "skip-worktree"
    git(root, "update-index", "--no-skip-worktree", "skellycam/b.py")
    restore(root)
    assert modified(root) is False, "marks removed"
    git(root, "sparse-checkout", "set", "docs")
    assert modified(root) is True, "sparse checkout"
    git(root, "sparse-checkout", "disable")
    git(root, "restore", ".")
    assert modified(root) is False, "sparse checkout repaired"


def test_t_cert_212_a_submodule(repo, clean_git):
    """T-CERT-212 [U Q1198]: a submodule with a change counts, also with `diff.ignoreSubmodules=all`."""
    root, _ = repo
    sub = clean_git / "sub"
    sub.mkdir()
    write(sub, {"s.txt": "s\n"})
    git(sub, "init", "-q")
    git(sub, "add", "-A")
    git(sub, "commit", "-q", "-m", "s")
    # not `lib/`: the `.gitignore` of the test repository ignores it, and `submodule add` refuses an ignored path
    git(root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", sub.as_uri(), "vendor/sub")
    git(root, "commit", "-q", "-m", "sub")
    assert modified(root) is False, "clean"
    for name, change in (("untracked", lambda: write(root, {"vendor/sub/new.txt": "n\n"})),
                         ("changed", lambda: write(root, {"vendor/sub/s.txt": "t\n"}))):
        change()
        assert modified(root) is True, name
        git(root, "config", "diff.ignoreSubmodules", "all")
        assert modified(root) is True, f"{name} with diff.ignoreSubmodules=all"
        git(root, "config", "--unset", "diff.ignoreSubmodules")
        git(root / "vendor" / "sub", "reset", "-q", "--hard")
        git(root / "vendor" / "sub", "clean", "-q", "-fdx")


def test_t_cert_213_a_replace_reference(repo):
    """T-CERT-213: a replace reference that maps the committed object to the new content hides nothing."""
    root, _ = repo
    old = git(root, "rev-parse", "HEAD:skellycam/a.py")
    write(root, {"skellycam/a.py": "a = 9\nb = 2\n"})
    new = git(root, "hash-object", "-w", "skellycam/a.py")
    git(root, "replace", old, new)
    assert modified(root) is True


def test_t_cert_214_an_unmerged_entry(repo):
    """T-CERT-214 [U Q1183]: a merge that stops with a conflict in `docs/a.md` gives `true`."""
    root, _ = repo
    base = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    git(root, "checkout", "-q", "-b", "other")
    write(root, {"docs/a.md": "other\n"})
    git(root, "commit", "-q", "-am", "other")
    git(root, "checkout", "-q", base)
    write(root, {"docs/a.md": "mine\n"})
    git(root, "commit", "-q", "-am", "mine")
    git(root, "merge", "-q", "other", check=False)
    assert "docs/a.md" in git(root, "diff", "--name-only", "--diff-filter=U")
    assert modified(root) is True
