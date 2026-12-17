"""T-REC-37: the conformance subset of skellyspecs (specs/recorder.md, section 12.3).

The test exports `pyproject.toml` and `recording-files/tests/conformance/` of the pinned commit from
a checkout of the skellyspecs repository with `git archive` into `tmp_path`. It does not change that
checkout. It runs the test functions that use the fixture `writer` and not `reader` (`sff_select.py`),
with the adapter `sff_adapter.py`, and compares each result with the hand-written table
`sff_expected.py`. A second function checks that `test.yml` and `recorder.yml` check out the same commit.

The checkout is `../skellyspecs` next to this repository, or the folder in `SKELLYSPECS_DIR` (the CI
job sets it). When neither holds the pinned commit, the test is skipped with the reason.
"""

import io
import os
import re
import subprocess
import sys
import tarfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

from skellycam.tests.take_recorder.children import REPO_ROOT
from skellycam.tests.take_recorder.sff_expected import EXPECTED, SFF_COMMIT

CONFORMANCE = "recording-files/tests/conformance"  # the folder of the runnable tests at the pinned commit
WORKFLOWS = REPO_ROOT / ".github" / "workflows"

HOW = ("clone the skellyspecs repository next to this repository (`../skellyspecs`), or set "
       f"SKELLYSPECS_DIR to a checkout of it, with commit {SFF_COMMIT} in its history")


def checkout():
    """The skellyspecs checkout that holds the pinned commit, or None."""
    candidates = [os.environ.get("SKELLYSPECS_DIR", ""), str(REPO_ROOT.parent / "skellyspecs")]
    for candidate in filter(None, candidates):
        folder = Path(candidate)
        if not folder.is_dir():
            continue
        found = subprocess.run(["git", "-C", str(folder), "cat-file", "-e", f"{SFF_COMMIT}^{{commit}}"],  # noqa: S607
                               capture_output=True, check=False)
        if found.returncode == 0:
            return folder
    return None


def export(folder, target):
    data = subprocess.run(["git", "-C", str(folder), "archive", "--format=tar", SFF_COMMIT, "pyproject.toml",  # noqa: S607
                           CONFORMANCE], capture_output=True, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        archive.extractall(target, filter="data")


def outcomes(junit):
    """{test name: "pass" | "fail" | "skip"} from a JUnit XML report."""
    results = {}
    for case in ET.parse(junit).getroot().iter("testcase"):
        tags = {child.tag for child in case}
        results[case.get("name")] = "fail" if tags & {"failure", "error"} else "skip" if "skipped" in tags else "pass"
    return results


def expected_for(name):
    for pattern, result, reason in EXPECTED:
        if re.fullmatch(re.escape(pattern).replace(r"\*", ".*"), name):
            return pattern, result, reason
    return None


def test_t_rec_37_conformance_subset(tmp_path):
    """T-REC-37 (12.3, agent 28): run the conformance subset of skellyspecs at commit
    cf6dcc23b87952e7bdb1ed3be785b93f7b8dd8bd through `sff_adapter.py`. The results are exactly the
    expected results of 12.3: each listed test passes, fails or is skipped as listed, each collected
    test is listed, and each row of the table matches a collected test."""
    folder = checkout()
    if folder is None:
        pytest.skip(f"the pinned skellyspecs checkout is not available: {HOW}")
    root = tmp_path / "skellyspecs"
    export(folder, root)
    junit = tmp_path / "conformance.xml"
    path = os.pathsep.join(filter(None, [str(REPO_ROOT), os.environ.get("PYTHONPATH", "")]))
    env = dict(os.environ, SKELLYSPECS_ADAPTER="skellycam.tests.take_recorder.sff_adapter", PYTHONPATH=path)
    command = [sys.executable, "-m", "pytest", str(root / CONFORMANCE), "-p",
               "skellycam.tests.take_recorder.sff_select", "-p", "no:cacheprovider", "--rootdir", str(root), "-c",
               str(root / "pyproject.toml"), f"--junitxml={junit}", "-q", "-o", "junit_family=xunit2"]
    run = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True, check=False, timeout=1800)  # noqa: S603
    assert junit.is_file(), f"the conformance run wrote no report:\n{run.stdout[-3000:]}\n{run.stderr[-3000:]}"
    results = outcomes(junit)
    assert results, f"no conformance test was collected:\n{run.stdout[-3000:]}"
    faults, matched = [], set()
    for name, result in sorted(results.items()):
        row = expected_for(name)
        if row is None:
            faults.append(f"{name}: {result}, but section 12.3 does not list it")
            continue
        matched.add(row[0])
        if result != row[1]:
            faults.append(f"{name}: {result}, expected {row[1]}" + (f" ({row[2]})" if row[2] else ""))
    for pattern, _, _ in EXPECTED:
        if pattern not in matched:
            faults.append(f"{pattern}: listed in 12.3, but not collected")
    assert faults == [], "\n".join(faults) + f"\n\n{run.stdout[-3000:]}"


@pytest.mark.parametrize("workflow", ["test.yml", "recorder.yml"])
def test_t_rec_37_workflow_pin(workflow):
    """T-REC-37 (12.3): each checkout of the format in the workflow is `domisjustanumber/skellyspecs` at the
    pinned commit of `sff_expected.py`, and `SKELLYSPECS_DIR` names the folder of that checkout."""
    text = (WORKFLOWS / workflow).read_text(encoding="utf-8")
    assert re.search(rf"^\s*SKELLYSPECS_COMMIT: {SFF_COMMIT}\s*$", text, re.M), "the workflow pins the commit of 12.3"
    assert re.search(r"^\s*SKELLYSPECS_DIR: \$\{\{ github.workspace \}\}/\.skellyspecs\s*$", text, re.M)
    repositories = re.findall(r"^\s*repository: (\S+)\s*$", text, re.M)
    assert repositories and set(repositories) == {"domisjustanumber/skellyspecs"}, repositories
    assert len(re.findall(r"^\s*ref: \$\{\{ env.SKELLYSPECS_COMMIT \}\}\s*$", text, re.M)) == len(repositories)
    assert len(re.findall(r"^\s*path: \.skellyspecs\s*$", text, re.M)) == len(repositories)
