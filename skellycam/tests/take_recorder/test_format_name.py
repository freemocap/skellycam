"""T-REC-52 and T-REC-53: the in-file name `skellyspecs` (specs/recorder.md, 6.5 to 6.7, 6.10 and 10 item 14;
ADR-CY2V, skellyspecs ADR-6PNN)."""

import json

from skellycam.tests.take_recorder.rec_api import MEDIA, OLD_FIELD, old_name_take, simple_take

RENAMED_TEXT = ("This take was recorded before the format was renamed to skellyspecs. Convert it with "
                "`python -m skellycam.core.take_recorder.convert_old_name <take folder>`, then open it again.")


def test_t_rec_52_each_file_carries_skellyspecs(tmp_path, runs):
    """T-REC-52 [SFF-702, SFF-742]: the first member of the manifest and of the capture info is `skellyspecs`;
    the first line of each sidecar is `# skellyspecs=video_timing`; no file of the take holds the old name."""
    run = simple_take(tmp_path / "take", runs, frames=5)
    for path, kind in ((run.folder / "recording_manifest.json", "recording_manifest"),
                       (run.folder / "take_info.json", "capture_info")):
        value = json.loads(path.read_bytes())
        assert next(iter(value.items())) == ("skellyspecs", kind), path.name
    sidecars = sorted((run.folder / MEDIA).glob("*.csv"))
    assert len(sidecars) == 2
    for path in sidecars:
        assert path.read_bytes().startswith(b"# skellyspecs=video_timing\n"), path.name
    files = [p for p in run.folder.rglob("*") if p.is_file()]
    assert [p.name for p in files if OLD_FIELD.encode() in p.read_bytes()] == []


def test_t_rec_53_playback_refuses_a_take_with_the_old_name(tmp_path, runs, monkeypatch):
    """T-REC-53 (10 item 14, 6.10): a take whose manifest has `skellyfileformat` is listed with `open_error`, the text
    of 10 item 14, and `needs_new_player: true`; a take of the new name has `open_error` null; the video list and a
    stream of the first give HTTP 409 with that text."""
    from fastapi import FastAPI
    from fastapi.testclient import TestClient

    from skellycam.api.http.playback.playback_router import playback_router

    run = old_name_take(tmp_path / "old_name", runs, monkeypatch)
    simple_take(tmp_path / "new_name", runs, frames=3)
    assert json.loads((run.folder / "recording_manifest.json").read_bytes())[OLD_FIELD] == "recording_manifest"
    app = FastAPI()
    app.include_router(playback_router, prefix="/skellycam")
    client = TestClient(app)
    params = {"recording_parent_directory": str(tmp_path)}
    listed = client.get("/skellycam/playback/recordings", params=params)
    assert listed.status_code == 200, listed.text
    entries = {entry["name"]: entry for entry in listed.json()}
    entry = entries["old_name"]
    assert set(entries) == {"old_name", "new_name"} and entry["open_error"] == RENAMED_TEXT
    assert entry["needs_new_player"] is True and entry["video_count"] == 2
    assert entries["new_name"]["open_error"] is None and entries["new_name"]["needs_new_player"] is True
    videos = client.get("/skellycam/playback/old_name/videos", params=params)
    assert videos.status_code == 409 and videos.json()["detail"] == RENAMED_TEXT, videos.text
    mkv = sorted((run.folder / MEDIA).glob("*.mkv"))[0].name
    stream = client.get(f"/skellycam/playback/old_name/videos/{mkv}", params=params)
    assert stream.status_code == 409 and stream.json()["detail"] == RENAMED_TEXT, stream.text
