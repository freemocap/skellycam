"""T-REC-54 to T-REC-58: the converter of a take with the old in-file name (specs/recorder.md, 6.10;
ADR-CY2V Q1124).

Each old take comes from the old code path (`rec_api.old_name_take`). No test runs on a real recording.
"""

import hashlib
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path

from skellycam.tests.take_recorder import sidecar_check
from skellycam.tests.take_recorder.children import REPO_ROOT
from skellycam.tests.take_recorder.rec_api import MEDIA, OLD_FIELD, old_name_take, rec_module, tree
from skellycam.tests.take_recorder.test_take_level import INFO_MEMBERS, MANIFEST_MEMBERS, json_form_faults

NEW_FIELD = "skellyspecs"
MANIFEST = "recording_manifest.json"
INFO = "take_info.json"
OLD_AS_FIELD = re.compile(rb'"skellyfileformat"\s*:|(?:^|\n)# skellyfileformat=')  # a format field, not a value
MiB = 1 << 20


def convert(*args):
    """Run the command in this process: (exit code, report lines)."""
    lines = []
    code = rec_module("convert_old_name").main([str(a) for a in args], out=lines.append)
    return code, lines


def contents(folder):
    """{relative path: bytes} of each file of the take."""
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def expected_after(before, info=INFO):
    """Each file of an old take after the conversion of 6.10: the name, and the `sha256` of the capture info."""
    after = dict(before)
    after[info] = before[info].replace(b'"skellyfileformat"', b'"skellyspecs"', 1)
    for path, data in before.items():
        if path.endswith(".csv"):
            after[path] = data.replace(b"# skellyfileformat=", b"# skellyspecs=", 1)
    after[MANIFEST] = (before[MANIFEST].replace(b'"skellyfileformat"', b'"skellyspecs"', 1)
                       .replace(sha(before[info]).encode(), sha(after[info]).encode()))
    return after


def assert_reads_as_new(folder, frames, info_name=INFO):
    """The checks of a newly written take: T-REC-14 and T-REC-17 members and JSON form, T-REC-52, the strict
    sidecar read, and the playback router of T-REC-49 (a take of the new format)."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from skellycam.api.http.playback.playback_router import NEEDS_NEW_PLAYER, playback_router

    manifest = json.loads((folder / MANIFEST).read_bytes())
    info = json.loads((folder / info_name).read_bytes())
    assert list(manifest) == MANIFEST_MEMBERS and manifest[NEW_FIELD] == "recording_manifest"
    assert list(info) == INFO_MEMBERS and info[NEW_FIELD] == "capture_info"
    assert manifest["files"][0]["sha256"] == sha((folder / info_name).read_bytes())
    assert json_form_faults(folder / MANIFEST) == [] and json_form_faults(folder / info_name) == []
    sidecars = sorted((folder / MEDIA).glob("*.csv"))
    assert len(sidecars) == 2
    for path in sidecars:
        read = sidecar_check.read(path)
        assert read.header_order == list(sidecar_check.HEADER_KEYS) and read.header[NEW_FIELD] == "video_timing"
        assert read.bad_row is None and read.end is not None and len(read.rows) == frames
    assert [p for p, data in contents(folder).items() if OLD_AS_FIELD.search(data)] == []
    app = FastAPI()
    app.include_router(playback_router, prefix="/skellycam")
    videos = TestClient(app).get(f"/skellycam/playback/{folder.name}/videos",
                                 params={"recording_parent_directory": str(folder.parent)})
    assert videos.status_code == 409 and videos.json()["detail"] == NEEDS_NEW_PLAYER, videos.text


def changed_paths(lines):
    """The relative paths of the file lines of a report block (`  <path>: <change>`)."""
    return sorted(line.strip().split(": ", 1)[0] for line in lines[1:])


def test_t_rec_54_convert_a_take_with_the_old_name(tmp_path, runs, monkeypatch):
    """T-REC-54 (6.10): each JSON and CSV file differs only in the name, the manifest also in the `sha256` of
    the capture info (the SHA-256 of the new file); the camera files do not change; the take passes the checks of
    a new take; the report says `converted` and names each changed file."""
    folder = old_name_take(tmp_path / "take", runs, monkeypatch).folder
    before = contents(folder)
    assert json.loads(before[MANIFEST])[OLD_FIELD] == "recording_manifest"
    code, lines = convert(folder)
    assert code == 0, lines
    assert lines[0] == f"{folder}: converted", lines
    csvs = [p for p in before if p.endswith(".csv")]
    assert changed_paths(lines) == sorted([MANIFEST, INFO, *csvs]), lines
    after = contents(folder)
    assert after == expected_after(before), "only the name and the sha256 of the capture info change"
    assert [p for p in before if p.endswith(".mkv")] and all(after[p] == before[p] for p in before if p.endswith(".mkv"))
    assert_reads_as_new(folder, frames=20)


def test_t_rec_55_dry_run_second_run_and_a_crash(tmp_path, runs, monkeypatch):
    """T-REC-55 (6.10): the dry run lists the files and changes nothing (also as the `python -m` command); a
    second run says `already converted` and changes nothing; a run that stops before the manifest write leaves
    the manifest old, and the next run completes the conversion with the `sha256` of the new capture info."""
    folder = old_name_take(tmp_path / "take", runs, monkeypatch).folder
    before, names = contents(folder), tree(folder)
    code, lines = convert("--dry-run", folder)
    assert code == 0 and lines[0] == f"{folder}: would convert", lines
    assert changed_paths(lines) == sorted([MANIFEST, INFO, *(p for p in before if p.endswith(".csv"))]), lines
    assert contents(folder) == before and tree(folder) == names, "a dry run writes nothing"
    command = [sys.executable, "-m", "skellycam.core.take_recorder.convert_old_name", "--dry-run", str(folder)]
    run = subprocess.run(command, cwd=REPO_ROOT, capture_output=True, text=True, check=False, timeout=120)  # noqa: S603
    assert run.returncode == 0 and run.stdout.splitlines()[0] == f"{folder}: would convert", run.stdout + run.stderr
    assert contents(folder) == before and tree(folder) == names
    assert convert(folder)[0] == 0
    converted, names = contents(folder), tree(folder)
    code, lines = convert(folder)
    assert code == 0 and lines == [f"{folder}: already converted"], lines
    assert contents(folder) == converted and tree(folder) == names, "a second run changes nothing"

    crashed = old_name_take(tmp_path / "crashed", runs, monkeypatch).folder
    old = contents(crashed)
    folder_files = rec_module("folder_files")
    real = folder_files.write_whole

    def stop_at_the_manifest(path, data, timeout_s):
        if path.name == MANIFEST:
            raise OSError("the power went off")
        real(path, data, timeout_s)

    with monkeypatch.context() as patch:
        patch.setattr(folder_files, "write_whole", stop_at_the_manifest)
        code, lines = convert(crashed)
    assert code == 1 and lines[0].startswith(f"{crashed}: failed: "), lines
    middle = contents(crashed)
    assert middle[MANIFEST] == old[MANIFEST] and middle[INFO] != old[INFO], "the manifest is written last"
    code, lines = convert(crashed)
    assert code == 0 and lines[0] == f"{crashed}: converted" and changed_paths(lines) == [MANIFEST], lines
    assert contents(crashed) == expected_after(old)
    assert_reads_as_new(crashed, frames=20)


def test_t_rec_56_refusals_and_a_stale_sha(tmp_path, runs, monkeypatch):
    """T-REC-56 (6.10): a missing folder, no manifest, a manifest that does not parse, a manifest of another
    kind, an old take with a journal whose header has the member `skellyfileformat` and an old take whose capture
    info is read-only are refused, with exit code 1 and no file changed; an old take whose `sha256` did not match
    converts, keeps that `sha256` and names it."""
    missing = tmp_path / "missing"
    empty = tmp_path / "empty"
    empty.mkdir()
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / MANIFEST).write_bytes(b'{"skellyfileformat": "recording_manifest", ')
    other = tmp_path / "other"
    other.mkdir()
    (other / MANIFEST).write_bytes(json.dumps({OLD_FIELD: "capture_info", "take_uuid": "0" * 32}).encode())
    journal = old_name_take(tmp_path / "journal", runs, monkeypatch).folder
    (journal / "take_realtime_journal.bin").write_bytes(b'{"skellyfileformat": "realtime_journal"}\n\x00\x01')
    readonly = old_name_take(tmp_path / "readonly", runs, monkeypatch).folder
    stale = old_name_take(tmp_path / "stale", runs, monkeypatch).folder
    stale_sha = sha((stale / INFO).read_bytes())
    (stale / MANIFEST).write_bytes((stale / MANIFEST).read_bytes().replace(stale_sha.encode(), b"0" * 64))
    folders = [missing, empty, broken, other, journal, readonly, stale]
    before = {f: contents(f) if f.is_dir() else None for f in folders}
    stale_before = before[stale]

    os.chmod(readonly / INFO, stat.S_IREAD)
    try:
        code, lines = convert(*folders)
    finally:
        os.chmod(readonly / INFO, stat.S_IREAD | stat.S_IWRITE)
    assert code == 1, lines
    heads = {line.split(": ", 1)[0]: line.split(": ", 1)[1] for line in lines if not line.startswith(" ")}
    reasons = {missing: ["not a folder"], empty: ["no recording_manifest.json"], broken: ["does not parse"],
               other: ["not a take"], journal: ["take_realtime_journal.bin"], readonly: [INFO, "read-only"]}
    for folder, words in reasons.items():
        head = heads[str(folder)]
        assert head.startswith("refused: ") and all(w in head for w in words), (folder.name, head)
        assert (contents(folder) if folder.is_dir() else None) == before[folder], f"{folder.name} did not change"
    assert heads[str(stale)] == "converted", lines
    after = contents(stale)
    assert json.loads(after[MANIFEST])["files"][0]["sha256"] == "0" * 64, "a sha256 that did not match stays"
    expected = expected_after(stale_before)  # its manifest holds no sha of the old capture info to replace
    assert after == expected
    assert any(line.startswith(f"  {MANIFEST}: ") and "did not match" in line and INFO in line for line in lines), lines


def test_t_rec_57_a_take_named_with_the_old_text(tmp_path, runs, monkeypatch):
    """T-REC-57 (6.10): the recording name and the folder name hold `skellyfileformat`, so the manifest holds it in
    values. The first run converts; the second run and a dry run say `already converted`, exit 0, and change
    nothing; a take of that name whose run stops after its first file write ends as a full conversion."""
    name = "skellyfileformat_take"
    info = f"{name}_info.json"
    folder = old_name_take(tmp_path / name, runs, monkeypatch, name=name).folder
    old = contents(folder)
    assert json.loads(old[MANIFEST])["recording_name"] == name
    code, lines = convert(folder)
    assert code == 0 and lines[0] == f"{folder}: converted", lines
    assert contents(folder) == expected_after(old, info)
    converted, names = contents(folder), tree(folder)
    for args in ((folder,), ("--dry-run", folder)):
        code, lines = convert(*args)
        assert code == 0 and lines == [f"{folder}: already converted"], (args, lines)
    assert contents(folder) == converted and tree(folder) == names, "a second run changes nothing"
    assert_reads_as_new(folder, frames=20, info_name=info)

    crashed = old_name_take(tmp_path / f"{name}_2", runs, monkeypatch, name=name).folder
    old = contents(crashed)
    folder_files = rec_module("folder_files")
    real, written = folder_files.write_whole, []

    def stop_after_one_file(path, data, timeout_s):
        if written:
            raise OSError("the power went off")
        written.append(path)
        real(path, data, timeout_s)

    with monkeypatch.context() as patch:
        patch.setattr(folder_files, "write_whole", stop_after_one_file)
        code, lines = convert(crashed)
    assert code == 1 and lines[0].startswith(f"{crashed}: failed: "), lines
    middle = contents(crashed)
    assert sum(middle[p] != old[p] for p in old) == 1 and middle[MANIFEST] == old[MANIFEST], "one file is new"
    code, lines = convert(crashed)
    assert code == 0 and lines[0] == f"{crashed}: converted", lines
    assert contents(crashed) == expected_after(old, info)
    assert convert(crashed) == (0, [f"{crashed}: already converted"])


def test_t_rec_58_lock_file_and_large_files(tmp_path, runs, monkeypatch):
    """T-REC-58 (6.10): a run on a converted take needs no lock; it and a run that does not get the lock do not
    change the lock file;
    a 3 MiB file with the field `"skellyfileformat":` across a 1 MiB boundary makes the take refused, one with the
    text only in a value does not; no large file is read whole."""
    module = rec_module("convert_old_name")
    folder_files = rec_module("folder_files")

    def lock_state(take):
        state = (take / ".processing.lock").stat()
        return state.st_size, state.st_mtime_ns

    converted = old_name_take(tmp_path / "converted", runs, monkeypatch).folder
    assert convert(converted)[0] == 0
    before = lock_state(converted)
    assert convert(converted) == (0, [f"{converted}: already converted"])
    assert lock_state(converted) == before, "a run with no change does not touch the lock file"
    with folder_files.take_lock(converted / ".processing.lock", 1.0):
        assert convert(converted) == (0, [f"{converted}: already converted"]), "a run with no change needs no lock"

    held = old_name_take(tmp_path / "held", runs, monkeypatch).folder
    before, old = lock_state(held), contents(held)
    monkeypatch.setattr(module, "LOCK_TIMEOUT_S", 0.2)
    with folder_files.take_lock(held / ".processing.lock", 1.0):
        code, lines = convert(held)
    assert code == 1 and lines[0].startswith(f"{held}: failed: "), lines
    assert lock_state(held) == before and contents(held) == old, "a run that does not get the lock changes nothing"

    field, value = bytearray(3 * MiB), bytearray(3 * MiB)
    field[MiB - 8:MiB + 13] = b'"skellyfileformat": 1'
    value[MiB - 30:MiB + 2] = b'{"name": "skellyfileformat", "x"'
    big = old_name_take(tmp_path / "big", runs, monkeypatch).folder
    (big / "extra.npy").write_bytes(field)
    plain = old_name_take(tmp_path / "plain", runs, monkeypatch).folder
    (plain / "extra.npy").write_bytes(value)
    real_open = open

    class PartsOnly:
        """A handle of a large file that refuses a whole read: the search must read in parts."""

        def __init__(self, handle):
            self.handle = handle

        def read(self, size=-1):
            if size is None or size < 0 or size > MiB:
                raise MemoryError("the converter read a large file whole")
            return self.handle.read(size)

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.handle.close()

    def open_large_in_parts(path, *args, **kwargs):
        handle = real_open(path, *args, **kwargs)
        return PartsOnly(handle) if Path(path).name == "extra.npy" else handle

    whole_read = Path.read_bytes

    def no_whole_read_of_a_large_file(path):
        if path.name == "extra.npy":
            raise MemoryError("the converter read a large file whole")
        return whole_read(path)

    with monkeypatch.context() as patch:
        patch.setattr(Path, "read_bytes", no_whole_read_of_a_large_file)
        patch.setattr(module, "open", open_large_in_parts, raising=False)
        code, lines = convert(big, plain)
    heads = {line.split(": ", 1)[0]: line.split(": ", 1)[1] for line in lines if not line.startswith(" ")}
    assert code == 1 and heads[str(big)].startswith("refused: ") and "extra.npy" in heads[str(big)], lines
    assert heads[str(plain)] == "converted", lines
    assert (plain / "extra.npy").read_bytes() == bytes(value)
