"""The build file of the certify report (specs/certify.md 3.5.2, 3.5.15 P7, 3.5.16, T-CERT-134, T-CERT-202 to
T-CERT-205 and T-CERT-208; ADR-0Z6Q items 6 and 16)."""

import json
import os
import subprocess
import tomllib
from pathlib import Path, PurePosixPath

import build_info
import pytest

COMMIT = "0123456789abcdef0123456789abcdef01234567"
REPO = Path(build_info.__file__).resolve().parents[1]
CASES = tomllib.loads((REPO / "certify-tree-rule-cases.toml").read_text(encoding="utf-8"))
RULE = tomllib.loads((REPO / "certify-tree-rule.toml").read_text(encoding="utf-8"))
COMMON = ["--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false"]
CALLS = [
    ["rev-parse", "--show-prefix", "HEAD"],
    ["ls-tree", "-z", "--full-tree", "HEAD", "--", "certify-tree-rule.toml"],
    ["ls-files", "-v", "-z", "--cached", "--others", "--exclude-per-directory=.gitignore"],
    ["-c", "core.fileMode=false", "-c", "diff.autoRefreshIndex=false", "diff", "HEAD", "--raw", "--numstat", "-z",
     "--no-renames", "--no-abbrev", "--ignore-submodules=none"],
    ["ls-files", "-z", "--others", "--ignored", "--exclude-per-directory=.gitignore", "--", "skellycam/", "shared/",
     ":(top,glob)*.py", ":(top,glob)*.pyc", ":(top,glob)*.pyd", ":(top,glob)*.so", ":(top,glob)*/__init__.py",
     ":(top,glob,icase)**/.gitignore"],
]


def rule_text(repo_version=3):
    text = (REPO / "certify-tree-rule.toml").read_text(encoding="utf-8")
    block = text[text.index("# kit:certify-tree-rule"):text.index("# /kit") + len("# /kit\n")]
    return (block + f'\n[repo]\nversion = {repo_version}\ncode_roots = ["skellycam/", "shared/"]\nallowed = []\n'
                    'ignored_in_code = ["skellycam/build_info.json"]\n')


class Fake:
    """A fake `Popen` of the git calls: `answers` are the bytes of each call (exit code 0), a pair (bytes, code),
    or "hang" (the wait raises `TimeoutExpired`)."""

    def __init__(self, *answers):
        self.answers, self.calls, self.waits, self.killed = list(answers), [], [], []

    def __call__(self, args, **options):
        fake = self
        self.calls.append((args, options))
        answer = self.answers[len(self.calls) - 1]

        class Process:
            def wait(self, timeout=None):
                fake.waits.append(timeout)
                if answer == "hang":
                    raise subprocess.TimeoutExpired(args, timeout)
                return answer[1] if isinstance(answer, tuple) else 0

            def kill(self):
                fake.killed.append(args)
        if answer != "hang":
            options["stdout"].write(answer[0] if isinstance(answer, tuple) else answer)
        return Process()


RECORD = b"100644 blob " + b"ab" * 20 + b"\tcertify-tree-rule.toml\0"  # call 1a: the commit holds the rule file


def answers(listing=b"", prefix=b""):
    """A clean read with `listing` added to call 2."""
    return Fake(prefix + b"\n" + COMMIT.encode() + b"\n", RECORD, b"H skellycam/a.py\0" + listing, b"", b"")


def no_git(args, **options):
    raise FileNotFoundError("git")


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


def real_git(folder, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t", GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t")
    return subprocess.run(["git", *args], cwd=folder, env=env, check=True, capture_output=True)


def repository(folder, rule=True):
    """A source root with a rule file (`[shared]` version 2, `[repo]` version 3), the kit line-ends block and one
    commit. Returns the commit."""
    folder.mkdir(parents=True, exist_ok=True)
    real_git(folder, "init", "-q")
    files = {"a.txt": b"a", "skellycam/a.py": b"a = 1\n", ".gitattributes": b"* text=auto eol=lf\n",
             ".gitignore": b"*.py[cod]\n"}
    if rule:
        files["certify-tree-rule.toml"] = rule_text(3).encode()
    for name, content in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_bytes(content)
    real_git(folder, "add", "-A")
    real_git(folder, "commit", "-q", "-m", "a")
    return real_git(folder, "rev-parse", "HEAD").stdout.decode().strip()


@pytest.mark.parametrize("listing, modified", [(b"", False), (b"? skellycam/app.py\0", True)])
def test_the_build_file_holds_the_commit_and_the_tree_state(tmp_path, listing, modified):
    (tmp_path / "certify-tree-rule.toml").write_text(rule_text(3), encoding="utf-8")
    path = build_info.write(tmp_path / "lib", tmp_path, popen=answers(listing))
    assert path == tmp_path / "lib" / "skellycam" / "build_info.json"
    assert json.loads(path.read_text(encoding="utf-8")) == {"commit": COMMIT, "tree_modified": modified,
                                                            "tree_rule": "2.3"}


def test_no_git_answer_writes_no_file(tmp_path):
    assert build_info.write(tmp_path / "lib", tmp_path, popen=no_git) is None
    assert not (tmp_path / "lib").exists()
    assert build_info.write(tmp_path / "lib", tmp_path, popen=Fake(b"\nHEAD\n")) is None


def test_a_name_that_does_not_decode_never_fails_the_build(tmp_path, clean_git):
    """M3 of the review: an untracked file with a name that is not ASCII, with `core.quotepath` false; bytes that
    do not decode."""
    commit = repository(tmp_path / "repo")
    real_git(tmp_path / "repo", "config", "core.quotepath", "false")
    (tmp_path / "repo" / "LŁodz.txt").write_text("x", encoding="utf-8")
    assert build_info.build_info(tmp_path / "repo") == {"commit": commit, "tree_modified": True, "tree_rule": "2.3"}
    assert build_info.build_info(tmp_path, popen=Fake(b"\xff\xfe\n")) is None


def test_a_source_tree_inside_another_repository_gives_no_commit(tmp_path, clean_git):
    """M4 of the review: `git rev-parse` walks up to a parent repository; only the top of the work tree counts."""
    repository(tmp_path / "outer")
    inner = tmp_path / "outer" / "vendored" / "skellycam-2.0.0"
    inner.mkdir(parents=True)
    assert build_info.build_info(inner) is None
    assert build_info.write(tmp_path / "lib", inner) is None


def test_a_wheel_from_an_sdist_copies_the_file_of_the_sdist(tmp_path):
    """Q647: the sdist carries the file; with no git answer the wheel copies it; a damaged file is not copied."""
    source = tmp_path / "sdist"
    (source / "skellycam").mkdir(parents=True)
    (source / "skellycam" / "build_info.json").write_text(json.dumps({"commit": COMMIT, "tree_modified": False}),
                                                          encoding="utf-8")
    path = build_info.write(tmp_path / "lib", source, popen=no_git)
    assert json.loads(path.read_text(encoding="utf-8")) == {"commit": COMMIT, "tree_modified": False,
                                                            "tree_rule": None}
    (source / "skellycam" / "build_info.json").write_text('{"commit": "x", "tree_modified": false}', encoding="utf-8")
    assert build_info.write(tmp_path / "other", source, popen=no_git) is None


def test_a_write_that_fails_gives_no_file_and_no_error(tmp_path):
    blocked = tmp_path / "lib"
    blocked.write_text("a file where the folder must be", encoding="utf-8")
    assert build_info.write(blocked, tmp_path, popen=answers()) is None


def test_the_build_commands_call_write(monkeypatch, tmp_path):
    """`BuildPy.run` writes into the build folder, and not for an editable install."""
    pytest.importorskip("setuptools")
    from setuptools.dist import Distribution
    calls = []
    monkeypatch.setattr(build_info, "write", lambda target, root, run=None: calls.append((Path(target), root)))
    monkeypatch.setattr(build_info._build_py, "run", lambda self: None)
    monkeypatch.setattr(build_info._sdist, "make_release_tree", lambda self, base_dir, files: None)
    command = build_info.BuildPy(Distribution())
    command.build_lib = str(tmp_path / "lib")
    command.run()
    assert calls == [(tmp_path / "lib", build_info.ROOT)]
    command.editable_mode = True
    command.run()
    assert len(calls) == 1


def test_an_sdist_from_a_clean_checkout_says_the_tree_is_not_modified(monkeypatch, tmp_path, clean_git):
    """P2-M1 of the review: the release tree of the sdist is inside the source root, so the tree state is read
    before setuptools makes it. Real git; an untracked folder that comes after the read changes nothing."""
    pytest.importorskip("setuptools")
    from setuptools.dist import Distribution
    commit = repository(tmp_path / "repo")
    base = tmp_path / "repo" / "skellycam-2.0.0a6"

    def release_tree(self, base_dir, files):
        Path(base_dir).mkdir(parents=True)
        (Path(base_dir) / "PKG-INFO").write_text("x", encoding="utf-8")
    monkeypatch.setattr(build_info, "ROOT", tmp_path / "repo")
    monkeypatch.setattr(build_info._sdist, "make_release_tree", release_tree)
    build_info.Sdist(Distribution()).make_release_tree(str(base), [])
    assert json.loads((base / "skellycam" / "build_info.json").read_text(encoding="utf-8")) == {
        "commit": commit, "tree_modified": False, "tree_rule": "2.3"}


def test_the_commands_are_wired_in_pyproject():
    commands = tomllib.loads((REPO / "pyproject.toml").read_text(encoding="utf-8"))["tool"]["setuptools"]["cmdclass"]
    assert commands == {"build_py": "tools.build_info.BuildPy", "sdist": "tools.build_info.Sdist"}
    assert build_info.BuildPy.__name__ == "BuildPy" and build_info.Sdist.__name__ == "Sdist"


def test_the_installer_build_carries_the_file():
    """Q647: the CI step writes the file before a step changes the tree, and `skellycam.spec` puts it in `datas`."""
    spec = (REPO / "skellycam.spec").read_text(encoding="utf-8")
    assert "datas.append((build_file, 'skellycam'))" in spec
    workflow = (REPO / ".github" / "workflows" / "build-installers-pyinstaller.yml").read_text(encoding="utf-8")
    step = workflow.index("python tools/build_info.py --require")
    assert step < workflow.index("- name: Write build info") < workflow.index("pyinstaller ./skellycam.spec")
    ignored = subprocess.run(["git", "check-ignore", "-q", "skellycam/build_info.json"], cwd=REPO)
    assert ignored.returncode == 0, "the build file must be ignored, or it makes the tree modified"


def test_require_ends_with_an_error_when_git_gives_no_commit(monkeypatch):
    for value in (None, False):  # False: the commit holds no rule file (3.7)
        monkeypatch.setattr(build_info, "build_info", lambda root, run=None: value)
        assert build_info.main(["--require"]) == 1
        assert build_info.main([]) == 0


# ---------------------------------------------------------------------------
# 3.5.16: the tree rule in the build tool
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
    rule = None if case.get("rule", True) is False else {"shared": RULE["shared"],
                                                         "repo": {**CASES["repo"], **case.get("repo", {})}}
    return listing, "".join(raw + numstat), ignored, rule


@pytest.mark.parametrize("case", CASES["case"], ids=[f"{i}-{c['name']}" for i, c in enumerate(CASES["case"])])
def test_t_cert_202_each_shared_case(case, tmp_path):
    """T-CERT-202: each case of T-CERT-186 through `build_info.judge` gives the same expected value; a case with no
    rule file in the commit gives no value through `build_info.build_info` (3.7)."""
    if case.get("rule") == "not-in-commit":
        assert case["expected"] == "no-rule"
        (tmp_path / "certify-tree-rule.toml").write_text(rule_text(3), encoding="utf-8")
        fake = Fake(b"\n" + COMMIT.encode() + b"\n", b"")
        assert build_info.build_info(tmp_path, popen=fake) is False
        assert len(fake.calls) == 2
        return
    assert build_info.judge(*case_inputs(case)) is case["expected"]


def test_t_cert_202_no_rule_file_in_the_commit_copies_no_build_file(tmp_path):
    """T-CERT-202 (3.7): git answers and the commit holds no rule file, or a folder or a submodule at its path: no
    value, and `write` does not copy the build file of the source tree, which can be of another commit."""
    (tmp_path / "skellycam").mkdir()
    (tmp_path / "skellycam" / "build_info.json").write_text(json.dumps({"commit": "f" * 40, "tree_modified": False}),
                                                            encoding="utf-8")
    for record in (b"", b"040000 tree " + b"ab" * 20 + b"\tcertify-tree-rule.toml\0",
                   b"160000 commit " + b"ab" * 20 + b"\tcertify-tree-rule.toml\0"):
        call1 = b"\n" + COMMIT.encode() + b"\n"
        assert build_info.build_info(tmp_path, popen=Fake(call1, record)) is False, record
        assert build_info.write(tmp_path / "lib", tmp_path, popen=Fake(call1, record)) is None, record
        assert not (tmp_path / "lib").exists(), record


def test_t_cert_203_real_git(tmp_path, clean_git):
    """T-CERT-203 [U Q1183, Q1193, Q1194, Q1199]: `build_info` and `write` on a temporary source root."""
    root = tmp_path / "repo"
    commit = repository(root)

    def state():
        return build_info.build_info(root)

    def reset():
        real_git(root, "reset", "-q", "--hard")
        real_git(root, "clean", "-q", "-fdx")
    path = build_info.write(tmp_path / "lib", root)
    assert json.loads(path.read_text(encoding="utf-8")) == {"commit": commit, "tree_modified": False,
                                                            "tree_rule": "2.3"}
    for name, expected in (("NOTES.md", False), ("notes.txt", True), ("skellycam/x.pyd", True),
                           ("tools/.gitignore", True), ("docs/.gitignore", False),
                           ("dist/.gitignore", False)):  # T-CERT-217; `uv build` writes `dist/.gitignore`
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("*\n" if name.endswith(".gitignore") else "x\n", encoding="utf-8")
        assert state()["tree_modified"] is expected, name
        reset()
    real_git(root, "config", "status.showUntrackedFiles", "no")
    (root / "skellycam" / "new.py").write_text("x\n", encoding="utf-8")
    assert state()["tree_modified"] is True, "showUntrackedFiles"
    reset()
    real_git(root, "config", "--unset", "status.showUntrackedFiles")
    (root / "skellycam" / "a.py").write_bytes(b"a = 1\r\n")
    assert state()["tree_modified"] is False, "CRLF copy"
    reset()
    real_git(root, "update-index", "--assume-unchanged", "skellycam/a.py")
    (root / "skellycam" / "a.py").write_bytes(b"a = 2\n")
    assert state()["tree_modified"] is True, "assume-unchanged"
    real_git(root, "update-index", "--no-assume-unchanged", "skellycam/a.py")
    reset()
    (root / "certify-tree-rule.toml").unlink()
    (root / "NOTES.md").write_text("x\n", encoding="utf-8")
    assert state() == {"commit": commit, "tree_modified": True, "tree_rule": None}
    reset()
    real_git(root, "rm", "-q", "certify-tree-rule.toml")
    real_git(root, "commit", "-q", "-m", "no rule")
    assert state() is False, "no rule file in the commit"
    assert build_info.write(tmp_path / "no-rule", root) is None


def test_t_cert_204_the_forms_of_the_build_file(tmp_path):
    """T-CERT-204, the tool part: two keys (an older build) and three keys are valid; a fourth key or a `tree_rule`
    that is not `<integer>.<integer>` is not."""
    forms = [({}, None), ({"tree_rule": "1.2"}, "1.2"), ({"tree_rule": None}, None),
             ({"tree_rule": "1.2", "extra": 1}, False), ({"tree_rule": "1"}, False), ({"tree_rule": "a.b"}, False)]
    for index, (more, rule) in enumerate(forms):
        path = tmp_path / f"{index}.json"
        path.write_text(json.dumps({"commit": COMMIT, "tree_modified": False, **more}), encoding="utf-8")
        expected = None if rule is False else {"commit": COMMIT, "tree_modified": False, "tree_rule": rule}
        assert build_info.read(path) == expected, more


def test_t_cert_205_the_rule_file_and_the_line_ends_of_this_repository():
    """T-CERT-205 [U Q1187, Q1194]: the rule file of this repository and the kit line-ends block."""
    shared, repo = RULE["shared"], RULE["repo"]
    for table, keys in ((shared, ("allowed", "ignored_in_code")), (repo, ("code_roots", "allowed", "ignored_in_code"))):
        assert type(table["version"]) is int and table["version"] >= 1
        for key in keys:
            assert isinstance(table[key], list) and all(isinstance(item, str) for item in table[key]), key
    code = repo.get("code", [])
    assert isinstance(code, list) and all(isinstance(item, str) for item in code)
    for root in repo["code_roots"]:
        assert (REPO / root).is_dir(), root
    assert "skellycam/build_info.json" in repo["ignored_in_code"]
    probes = ["a.py", "a.pyc", "a.pyd", "a.so", "foo/__init__.py"]
    code = ["skellycam/a.py", "skellycam/a/b/c.py", "shared/a.py", "pyproject.toml", "uv.lock",
            "skellycam-ui/package-lock.json", "tools/a.py", *probes]

    def matches(path, patterns):
        return [p for p in patterns if PurePosixPath(path).full_match(p, case_sensitive=False)]
    for path in code:
        assert not matches(path, shared["allowed"] + repo["allowed"]), path
    for path in probes:
        assert not matches(path, shared["ignored_in_code"] + repo["ignored_in_code"]), path
    attributes = (REPO / ".gitattributes").read_text(encoding="utf-8")
    block = attributes[attributes.index("# kit:line-ends"):attributes.index("# /kit")]
    assert "* text=auto eol=lf" in block.splitlines()


def test_t_cert_208_the_form_of_the_calls(monkeypatch, tmp_path):
    """T-CERT-208: the five argument lists (no call 1b), the environment rule, a limit of 60 s for each call, output files; at a
    time-out the tool kills git and gives no value."""
    for name in ("GIT_DIR", "GIT_INDEX_FILE", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0",
                 "GIT_CONFIG_VALUE_0", "GIT_ATTR_SOURCE", "GIT_REPLACE_REF_BASE"):
        monkeypatch.setenv(name, "x")
    kept = {"GIT_CONFIG_GLOBAL": "g", "GIT_CONFIG_SYSTEM": "s", "GIT_CONFIG_NOSYSTEM": "1"}
    for name, value in kept.items():
        monkeypatch.setenv(name, value)
    monkeypatch.setenv("SKELLYCAM_TEST_OTHER", "stays")
    (tmp_path / "certify-tree-rule.toml").write_text(rule_text(3), encoding="utf-8")
    fake = answers()
    assert build_info.build_info(tmp_path, popen=fake) == {"commit": COMMIT, "tree_modified": False,
                                                           "tree_rule": "2.3"}
    assert [args for args, _ in fake.calls] == [["git", *COMMON, *call] for call in CALLS]
    assert fake.waits == [60, 60, 60, 60, 60]
    for _, options in fake.calls:
        assert not options.get("shell") and options["stdin"] == subprocess.DEVNULL
        assert hasattr(options["stdout"], "fileno") and hasattr(options["stderr"], "fileno")
        assert options["creationflags"] == getattr(subprocess, "CREATE_NO_WINDOW", 0)
        env = options["env"]
        assert not [n for n in env if n.upper().startswith("GIT_") and n.upper() not in {*kept, "GIT_TERMINAL_PROMPT"}]
        assert {n: env[n] for n in kept} == kept and env["GIT_TERMINAL_PROMPT"] == "0"
        assert env["SKELLYCAM_TEST_OTHER"] == "stays"
    hung = Fake(b"\n" + COMMIT.encode() + b"\n", "hang")
    assert build_info.build_info(tmp_path, popen=hung) is None
    assert len(hung.killed) == 1
