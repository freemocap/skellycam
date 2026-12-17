"""T-REC-52: the in-file name `skellyspecs` (specs/recorder.md, 6.5 to 6.7; ADR-CY2V, skellyspecs ADR-6PNN)."""

import json

from skellycam.tests.take_recorder.rec_api import MEDIA, simple_take


def test_t_rec_52_each_file_carries_skellyspecs(tmp_path, runs):
    """T-REC-52 [SFF-702, SFF-742]: the first member of the manifest and of the capture info is `skellyspecs`;
    the first line of each sidecar is `# skellyspecs=video_timing`."""
    run = simple_take(tmp_path / "take", runs, frames=5)
    for path, kind in ((run.folder / "recording_manifest.json", "recording_manifest"),
                       (run.folder / "take_info.json", "capture_info")):
        value = json.loads(path.read_bytes())
        assert next(iter(value.items())) == ("skellyspecs", kind), path.name
    sidecars = sorted((run.folder / MEDIA).glob("*.csv"))
    assert len(sidecars) == 2
    for path in sidecars:
        assert path.read_bytes().startswith(b"# skellyspecs=video_timing\n"), path.name
