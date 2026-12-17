"""The build file of skellycam (specs/certify.md 3.5.2, 3.5.15 P7, 3.5.16) [ADR-0Z6Q items 6 and 16, ADR-056Z Q647].

Each build carries `skellycam/build_info.json`, `{"commit": "<40 hex>", "tree_modified": <bool>, "tree_rule":
"<version>"}`. The values come from git at build time, with calls 1, 1a, 2, 3 and 4 and the tree rule of 3.5.16 on
the source root (`judge`, a copy of the rule of `skellycam/core/certify/source_tree.py`: no file in `tools/` imports
the product; the shared cases of `certify-tree-rule-cases.toml` keep the two copies equal). A commit comes only from
the git work tree whose top is the source root; a source tree inside another repository gives none. A commit with no
rule file (call 1a gives no blob record) gives no value, and the tool then copies no file (3.7). With a rule file in
the commit and no valid rule file in the tree, `tree_modified` is true and `tree_rule` is null. The tool runs no
call 1b and writes no sha256. An installed or frozen run of skellycam reads the file and never runs git. A file with
the two keys `commit` and `tree_modified` (an older build) stays valid.

- `BuildPy` (the `build_py` command of setuptools) writes the file into the build folder of a wheel. With no git
  answer, it copies a valid file of the source tree: the file of an sdist. An editable install writes no file.
- `Sdist` (the `sdist` command) writes the file into the tree of the sdist. It reads git before setuptools makes
  the release tree inside the source root, so that new folder does not count as a change.
- `python tools/build_info.py --require` writes the file into the source tree, for the installer build of CI. It
  ends with exit code 1 when git gives no commit.

Each git call has a limit of 60 s. At the limit the tool kills git (`Popen.kill`; `psutil` is not in the build
environment, so a child of git can stay alive). An error of git, also a text that does not decode, gives "no commit
known". The build never fails for the file.
"""

import json
import os
import re
import subprocess
import sys
import tempfile
import tomllib
from pathlib import Path, PurePosixPath

FILE = Path("skellycam") / "build_info.json"
ROOT = Path(__file__).resolve().parents[1]
COMMIT = re.compile(r"[0-9a-f]{40}")
RULE_FILE = "certify-tree-rule.toml"
BLOB = re.compile(r"[0-7]{6} blob ([0-9a-f]{40}|[0-9a-f]{64})\t" + re.escape(RULE_FILE) + "\0")  # a record of call 1a
TREE_RULE = re.compile(r"[1-9][0-9]*\.[1-9][0-9]*")
LIMIT_S = 60
COMMON = ["--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false"]
KEEP = {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"}
ROOT_PATTERNS = [":(top,glob)*.py", ":(top,glob)*.pyc", ":(top,glob)*.pyd", ":(top,glob)*.so",
                 ":(top,glob)*/__init__.py"]
IGNORE_FILES = ":(top,glob,icase)**/.gitignore"  # rule 9 [U Q1212]: an ignored untracked `.gitignore`, not in call 2
FILE_MODES = {"100644", "100755"}


def calls(code_roots) -> list:
    """The argument lists of the four calls of 3.5.16, after the common start."""
    return [["rev-parse", "--show-prefix", "HEAD"],
            ["ls-files", "-v", "-z", "--cached", "--others", "--exclude-per-directory=.gitignore"],
            ["-c", "core.fileMode=false", "-c", "diff.autoRefreshIndex=false", "diff", "HEAD", "--raw", "--numstat",
             "-z", "--no-renames", "--no-abbrev", "--ignore-submodules=none"],
            ["ls-files", "-z", "--others", "--ignored", "--exclude-per-directory=.gitignore", "--", *code_roots,
             *ROOT_PATTERNS, IGNORE_FILES]]


def _env() -> dict:
    env = {name: value for name, value in os.environ.items()
           if not name.upper().startswith("GIT_") or name.upper() in KEEP}
    env["GIT_TERMINAL_PROMPT"] = "0"
    return env


def _git(popen, root, args) -> str:
    """The output of one call; an exception when git gives no answer."""
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as err:
        process = popen(["git", *COMMON, *args], cwd=root, stdin=subprocess.DEVNULL, stdout=out, stderr=err,
                        env=_env(), creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        try:
            code = process.wait(timeout=LIMIT_S)
        except subprocess.TimeoutExpired:
            process.kill()
            raise
        if code != 0:
            raise subprocess.CalledProcessError(code, args)
        out.seek(0)
        return out.read().decode("utf-8", errors="replace")


def _strings(table, key) -> bool:
    value = table.get(key)
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def load_rule(root) -> dict | None:
    """The rule file of `root`, or None when it is missing, does not parse or has another form."""
    try:
        data = tomllib.loads((Path(root) / RULE_FILE).read_text(encoding="utf-8"))
        shared, repo = data["shared"], data["repo"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    tables = ((shared, ("allowed", "ignored_in_code")), (repo, ("code_roots", "allowed", "ignored_in_code")))
    for table, keys in tables:
        if not isinstance(table, dict) or type(table.get("version")) is not int or table["version"] < 1 \
                or not all(_strings(table, key) for key in keys):
            return None
    if "code" in repo and not _strings(repo, "code"):
        return None
    return data


def _matches(path, patterns) -> bool:
    path = PurePosixPath(path.rstrip("/"))
    return any(path.full_match(pattern, case_sensitive=False) for pattern in patterns)


def _mode_only(raw, added, deleted) -> bool:
    if raw is None or len(raw) != 5:
        return False
    old_mode, new_mode, old_id, new_id, status = raw
    return (status == "M" and old_mode != new_mode and {old_mode, new_mode} <= FILE_MODES
            and ((added, deleted) == ("0", "0") or (old_id == new_id and old_id.strip("0") != "")))


def judge(listing: str, changes: str, ignored: str, rule: dict | None) -> bool:
    """The tree rule of 3.5.16: True when one path is class A. `listing`, `changes` and `ignored` are the outputs
    of calls 2, 3 and 4."""
    if rule is None:
        return True
    shared, repo = rule["shared"], rule["repo"]
    code = repo.get("code", [])

    def class_a(path, patterns):
        return path.rstrip("/").casefold() == RULE_FILE or _matches(path, code) or not _matches(path, patterns)
    allowed = shared["allowed"] + repo["allowed"]
    for record in filter(None, listing.split("\0")):
        tag, path = record[:1], record[2:]
        if tag in ("M", "S") or tag.islower() or (tag == "?" and class_a(path, allowed)):
            return True
    fields, raw, numstat, index = changes.split("\0"), {}, [], 0
    while index < len(fields):
        field = fields[index]
        if field.startswith(":"):
            path = fields[index + 1] if index + 1 < len(fields) else ""
            raw[path] = field[1:].split(" ")
            index += 2
            continue
        if field:
            parts = field.split("\t", 2)
            if len(parts) != 3:
                return True  # a record of another form counts
            numstat.append(parts)
        index += 1
    for added, deleted, path in numstat:
        if not _mode_only(raw.get(path), added, deleted) and class_a(path, allowed):
            return True
    in_code = shared["ignored_in_code"] + repo["ignored_in_code"]
    return any(class_a(path, allowed if PurePosixPath(path).name.casefold() == ".gitignore" else in_code)
               for path in filter(None, ignored.split("\0")))


def build_info(root, popen=subprocess.Popen) -> dict | bool | None:
    """The commit, the tree state and the rule version of the git work tree whose top is `root`. None when git gives
    no answer; False when git answers and the commit holds no rule file (3.7): then `write` copies no file."""
    try:
        lines = _git(popen, root, calls([])[0]).splitlines()
        if len(lines) != 2 or lines[0] or not COMMIT.fullmatch(lines[1]):
            return None
        if not BLOB.fullmatch(_git(popen, root, ["ls-tree", "-z", "--full-tree", "HEAD", "--", RULE_FILE])):  # 1a
            return False  # 3.7: no rule file in the commit (no record, a folder or a submodule) is no value
        rule = load_rule(root)
        if rule is None:
            return {"commit": lines[1], "tree_modified": True, "tree_rule": None}
        listing, changes, ignored = (_git(popen, root, args) for args in calls(rule["repo"]["code_roots"])[1:])
        return {"commit": lines[1], "tree_modified": judge(listing, changes, ignored, rule),
                "tree_rule": f"{rule['shared']['version']}.{rule['repo']['version']}"}
    except Exception:
        return None


def read(path) -> dict | None:
    """A valid build file, with `tree_rule` null for an older file of two keys, or None."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None
    if not (isinstance(data, dict) and {"commit", "tree_modified"} <= set(data)
            <= {"commit", "tree_modified", "tree_rule"}):
        return None
    rule = data.get("tree_rule")
    if (isinstance(data["commit"], str) and COMMIT.fullmatch(data["commit"]) and isinstance(data["tree_modified"], bool)
            and (rule is None or (isinstance(rule, str) and TREE_RULE.fullmatch(rule)))):
        return {"commit": data["commit"], "tree_modified": data["tree_modified"], "tree_rule": rule}
    return None


def write(target, root, popen=subprocess.Popen, info=None) -> Path | None:
    """Write the build file into `target`: `info`, else from git in `root`, else from a valid file of `root`.
    Returns its path, or None with no value. It never raises."""
    try:
        info = info or build_info(root, popen)
        if info is None:  # no git answer: the file of an sdist
            info = read(Path(root) / FILE)
        if not info:
            return None
        path = Path(target) / FILE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(info), encoding="utf-8")
        return path
    except Exception:
        return None


try:
    from setuptools.command.build_py import build_py as _build_py
    from setuptools.command.sdist import sdist as _sdist
except ImportError:  # the doc checks run without setuptools
    _build_py = _sdist = object


class BuildPy(_build_py):
    def run(self):
        super().run()
        if not getattr(self, "editable_mode", False):
            write(self.build_lib, ROOT)


class Sdist(_sdist):
    def make_release_tree(self, base_dir, files):
        # the release tree is inside the source root: read the tree state before setuptools makes it
        info = build_info(ROOT)
        super().make_release_tree(base_dir, files)
        write(base_dir, ROOT, info=info)


def main(argv=None) -> int:
    """`--require`: the installer build of CI; no commit is an error."""
    args = sys.argv[1:] if argv is None else argv
    info = build_info(ROOT)
    if not info:
        print("build_info: git gives no commit, or the commit holds no rule file", file=sys.stderr)
        return 1 if "--require" in args else 0
    path = write(ROOT, ROOT)
    print(f"build_info: {FILE.as_posix()} with commit {info['commit']}, tree_modified {info['tree_modified']}, "
          f"tree_rule {info['tree_rule']}")
    return 0 if path is not None else 1


if __name__ == "__main__":
    sys.exit(main())
