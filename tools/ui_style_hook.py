#!/usr/bin/env python3
"""Run the UI style check after an agent edits a UI file (decision UI-STYLE).

Usage: a Claude Code ``PostToolUse`` hook for the tools ``Edit``, ``MultiEdit`` and ``Write``. Add
this entry to ``.claude/settings.json`` of the repository::

    {"hooks": {"PostToolUse": [{"matcher": "Edit|MultiEdit|Write",
        "hooks": [{"type": "command", "command": "uv run python tools/ui_style_hook.py"}]}]}}

Claude Code gives the tool call as JSON on standard input. When the edited file is a UI file of
``[check_ui_style]`` in ``kit.toml``, the hook runs ``tools/check_ui_style.py`` on that file only,
with the ratchet baseline. When the file has a finding over the baseline, the hook writes the
findings and the name of the skill to standard error and exits 2. Claude Code then gives that text
to the agent, so that the agent fixes the file before it goes on. The edit itself stays.

The hook does nothing for another file, for a repository with no ``ui_roots``, or when the input is
not a tool call that it knows. It never stops the session for its own fault: it then exits 0.
Exit codes: 0 for a pass, 2 for a finding. Standard library only.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_ui_style as cus  # noqa: E402

SKILL = ".agents/skills/ui-style-system/SKILL.md"


def edited_path(event: dict, root: Path) -> str | None:
    if event.get("tool_name") not in {"Edit", "MultiEdit", "Write"}:
        return None
    raw = (event.get("tool_input") or {}).get("file_path")
    if not raw:
        return None
    path = Path(raw)
    if not path.is_absolute():
        path = Path(event.get("cwd") or root) / path
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return None


def run(event: dict, root: Path) -> tuple[int, str]:
    config = cus.Config.load(root)
    path = edited_path(event, root)
    if path is None or not config.ui_roots or not cus.is_ui_file(path, config):
        return 0, ""
    errors, _ = cus.judge(cus.check(root, config, [path]), cus.load_baseline(root, config), strict=False)
    if not errors:
        return 0, ""
    lines = [f"UI style check: {path} has findings over the baseline.", *errors]
    lines.append(f"Read {SKILL} and use the shared tokens and components. Then edit the file again.")
    return 2, "\n".join(lines)


def main() -> int:
    try:
        event = json.load(sys.stdin)
        root = Path(os.environ.get("CLAUDE_PROJECT_DIR") or Path(__file__).resolve().parents[1])
        code, text = run(event, root)
    except (OSError, ValueError, SystemExit) as fault:  # a fault of the hook must not stop the session
        print(f"ui_style_hook: skipped: {fault}", file=sys.stderr)
        return 0
    if text:
        print(text, file=sys.stderr)
    return code


if __name__ == "__main__":
    sys.exit(main())
