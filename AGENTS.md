# SkellyCam — Agent Guidance

Follow the containing workspace's `AGENTS.md` for Git policy, code comments policy, and continuity/skills.

## Ownership

SkellyCam owns standalone camera capture, configuration, synchronization, recording, and camera streaming (Python + Rust backend + `skellycam-ui`). It must remain independently usable and **never** import `freemocap`, `skellytracker`, or `skellyforge` (including in tests).

## Key invariants

- **Frame-rate quantization:** Hardware drivers quantize frame intervals (e.g. a 60 fps request may read back as 60.0002 fps). Reuse `frame_rates_equal` in `camera_config.py` for nominal rate equality, validate genuine mixed rates (such as 60 vs 59.94) separately, and include negotiated readbacks from heterogeneous devices in group startup tests.
- **Stable client controls:** Follow the workspace's stable-control recovery rule—a failed command is diagnostic only and never turns a normal action into a saved retry or blocks a fresh command; current server observations supersede stale client state after failure or reconnect.
- **Manager/interface boundary:** Preserve shared camera-group abstractions ([docs/camera-group-tasks.md](docs/camera-group-tasks.md)) instead of duplicating group tasks inside each backend.

## Entry points

- Backend selection & Rust build: [RUST-BACKEND-DEVELOPMENT.md](RUST-BACKEND-DEVELOPMENT.md), `skellycam-rust/`
- Camera groups: `skellycam/core/camera_group/`
- Recording completion & timing: `skellycam/core/recorders/`, `skellycam/core/timestamps/`
- Setup & commands: [README.md](README.md) and `pyproject.toml` (inspect task bodies before running; hardware-dependent checks require live cameras)
- Source attribution: [CITATIONS.md](CITATIONS.md)
