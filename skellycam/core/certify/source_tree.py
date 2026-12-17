"""Git in a source checkout and the tree rule of certify (specs/certify.md 3.5.16).

`read(root)` gives the commit, `tree_modified`, the rule version, the word of `details.tree_read` and the sha256 of
the committed rule file (`package.tree_rule`, 3.7) of the source root `root`. It runs at most six git calls with one
deadline of 10 s. At the deadline it kills the process tree of the call. It never raises because of git, and only
the commit, one boolean, the rule version, one word and the sha256 leave it.
`judge` is the tree rule. `tools/build_info.py` has its own copy of the rule (no file in `tools/` imports the
product); the shared cases of `certify-tree-rule-cases.toml` keep the two copies equal.
"""

import contextlib
import hashlib
import os
import re
import subprocess
import tempfile
import time
import tomllib
from pathlib import Path, PurePosixPath

import psutil

GIT = ["git"]  # the test seam of T-CERT-209
CLOCK = time.monotonic  # the test seam of T-CERT-198
DEADLINE_S = 10.0
KILL_WAIT_S = 1.0
RULE_FILE = "certify-tree-rule.toml"
COMMIT = re.compile(r"[0-9a-f]{40}")
BLOB = re.compile(r"[0-7]{6} blob ([0-9a-f]{40}|[0-9a-f]{64})\t" + re.escape(RULE_FILE) + "\0")  # a record of call 1a
COMMON = ["--no-optional-locks", "--no-replace-objects", "-c", "core.fsmonitor=false"]
KEEP = {"GIT_CONFIG_GLOBAL", "GIT_CONFIG_SYSTEM", "GIT_CONFIG_NOSYSTEM"}
ROOT_PATTERNS = [":(top,glob)*.py", ":(top,glob)*.pyc", ":(top,glob)*.pyd", ":(top,glob)*.so",
                 ":(top,glob)*/__init__.py"]
IGNORE_FILES = ":(top,glob,icase)**/.gitignore"  # rule 9 [U Q1212]: an ignored untracked `.gitignore`, not in call 2
FILE_MODES = {"100644", "100755"}
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


class _NoAnswer(Exception):
    """A git call gave no answer; the argument is the word of `details.tree_read`."""


def calls(code_roots) -> list:
    """The argument lists of calls 1, 2, 3 and 4, after the common start. Calls 1a and 1b are in `read`."""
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


def _kill_tree(process):
    """Kill the process tree of a call, children first, then wait at most `KILL_WAIT_S` for it."""
    try:
        parent = psutil.Process(process.pid)
        tree = parent.children(recursive=True) + [parent]
    except (psutil.Error, ValueError):
        tree = []
    for member in tree:
        with contextlib.suppress(psutil.Error):
            member.kill()
    with contextlib.suppress(OSError):
        process.kill()
    end = time.monotonic() + KILL_WAIT_S
    with contextlib.suppress(psutil.Error):
        psutil.wait_procs(tree, timeout=KILL_WAIT_S)
    with contextlib.suppress(subprocess.TimeoutExpired):
        process.wait(max(0.0, end - time.monotonic()))


def _call(root, args, deadline) -> bytes:
    left = deadline - CLOCK()
    if left <= 0:
        raise _NoAnswer("git-timed-out")
    try:
        out, err = tempfile.TemporaryFile(), tempfile.TemporaryFile()
    except OSError:
        raise _NoAnswer("git-failed")
    try:
        try:
            process = subprocess.Popen([*GIT, *COMMON, *args], cwd=root, stdin=subprocess.DEVNULL, stdout=out,
                                       stderr=err, env=_env(), creationflags=NO_WINDOW)
        except OSError:
            raise _NoAnswer("no-git")
        try:
            code = process.wait(timeout=left)
        except subprocess.TimeoutExpired:
            _kill_tree(process)
            raise _NoAnswer("git-timed-out")
        if code != 0:
            raise _NoAnswer("git-failed")
        out.seek(0)
        return out.read()
    finally:
        for file in (out, err):
            with contextlib.suppress(OSError):
                file.close()


def _strings(table, key) -> bool:
    value = table.get(key)
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def load_rule(root) -> dict | None:
    """The rule file of `root`, or None when it is missing, does not parse or has another form."""
    try:
        return parse_rule((Path(root) / RULE_FILE).read_bytes())
    except OSError:
        return None


def parse_rule(content: bytes) -> dict | None:
    """The rule of the bytes of a rule file, or None when they do not parse or have another form."""
    try:
        data = tomllib.loads(content.decode("utf-8"))
        shared, repo = data["shared"], data["repo"]
    except (ValueError, KeyError, TypeError):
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


def read(root) -> tuple:
    """(commit, tree_modified, tree_rule, tree_read, rule_sha256) of the source root `root`. `tree_rule` is the rule
    version of `details.tree_rule`; `rule_sha256` is `package.tree_rule` (3.7)."""
    deadline = CLOCK() + DEADLINE_S

    def text(args):
        return _call(root, args, deadline).decode("utf-8", errors="replace")
    try:
        lines = text(calls([])[0]).splitlines()
        if len(lines) != 2 or lines[0] or not COMMIT.fullmatch(lines[1]):
            return None, None, None, "not-top", None
        commit = lines[1]
        blob = BLOB.fullmatch(text(["ls-tree", "-z", "--full-tree", "HEAD", "--", RULE_FILE]))  # call 1a
        if not blob:  # rule 7: no record, or a folder or a submodule at the path, is no rule file in the commit
            return commit, None, None, "no-rule", None
        committed = _call(root, ["cat-file", "blob", blob[1]], deadline)  # call 1b
        sha = hashlib.sha256(committed).hexdigest() if parse_rule(committed) is not None else None
        rule = load_rule(root)
        if rule is None:
            return commit, True, None, "git", sha
        listing, changes, ignored = (text(args) for args in calls(rule["repo"]["code_roots"])[1:])
        version = f"{rule['shared']['version']}.{rule['repo']['version']}"
        return commit, judge(listing, changes, ignored, rule), version, "git", sha
    except _NoAnswer as answer:
        return None, None, None, answer.args[0], None
