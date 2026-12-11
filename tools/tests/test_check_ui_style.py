"""The UI keeps to the shared style system: tokens, shared components and the scale (decision UI-STYLE)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import check_ui_style as cus
import pytest

CONFIG = cus.Config(
    ui_roots=["app-ui/src"],
    exclude=["app-ui/src/player"],
    token_files=["app-ui/src/styles/color.css"],
    component_dir="app-ui/src/components/ui-components",
    literal_paths=["app-ui/src/flags"],
    font_sizes_px=["11", "12", "13"],
    radii_px=["4", "6", "8"],
    baseline="app-ui/ui-style-baseline.json",
)
DEFINED = {"--color-text-primary", "--gray-800", "--z-modal"}


def rules(path: str, text: str, config: cus.Config = CONFIG) -> list[str]:
    return [f.rule for f in cus.file_findings(path, text, config, DEFINED)]


def git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True)  # noqa: S603, S607


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    git(tmp_path, "init", "-q")
    git(tmp_path, "config", "user.email", "test@example.com")
    git(tmp_path, "config", "user.name", "Test")
    git(tmp_path, "config", "core.hooksPath", str(tmp_path / "no-hooks"))
    monkeypatch.chdir(tmp_path)
    return tmp_path


def write(root: Path, files: dict[str, str]) -> None:
    for name, text in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(text, encoding="utf-8")
    git(root, "add", *files)


KIT_TOML = """
[check_ui_style]
ui_roots = ["app-ui/src"]
token_files = ["app-ui/src/styles/color.css"]
component_dir = "app-ui/src/components/ui-components"
baseline = "app-ui/ui-style-baseline.json"
"""


@pytest.mark.parametrize(
    ("path", "text", "rule"),
    [
        ("app-ui/src/a.css", ".a { color: var(--color-missing); }", "undefined-token"),
        ("app-ui/src/a.css", ".a { color: #ff0000; }", "literal-colour"),
        ("app-ui/src/a.tsx", "const c = 'rgba(0, 0, 0, 0.5)';", "literal-colour"),
        ("app-ui/src/a.css", ".a { color: var(--gray-800); }", "ramp-token"),
        ("app-ui/src/a.css", ".a { z-index: 1000; }", "z-index"),
        ("app-ui/src/a.tsx", "<div style={{ zIndex: 999 }} />", "z-index"),
        ("app-ui/src/a.tsx", "<div style={{ gap: 4 }} />", "inline-style"),
        ("app-ui/src/a.tsx", "<button onClick={go}>Go</button>", "raw-element"),
        ("app-ui/src/a.tsx", '<input type="checkbox" />', "raw-element"),
        ("app-ui/src/a.tsx", '<div role="dialog">x</div>', "raw-element"),
        ("app-ui/src/a.tsx", "<svg viewBox='0 0 1 1' />", "raw-element"),
        ("app-ui/src/a.css", ".a { font-size: 12.5px; }", "off-scale"),
        ("app-ui/src/a.css", ".a { border-radius: 5px; }", "off-scale"),
        ("app-ui/src/a.tsx", "<p style={{ fontSize: 10 }} />", "off-scale"),
    ],
)
def test_each_rule_finds_its_case(path: str, text: str, rule: str) -> None:
    assert rule in rules(path, text)


@pytest.mark.parametrize(
    ("path", "text"),
    [
        ("app-ui/src/a.css", ".a { color: var(--color-text-primary); font-size: 12px; border-radius: 4px; }"),
        ("app-ui/src/a.css", ".a { z-index: var(--z-modal); }"),
        ("app-ui/src/a.css", "/* #ff0000 in a comment */ .a { color: var(--color-text-primary); }"),
        ("app-ui/src/a.tsx", "// <button> in a comment\nconst a = 1;"),
        ("app-ui/src/a.css", "#root { display: grid; }"),
        ("app-ui/src/a.tsx", "const id = `#${name}`;"),
        ("app-ui/src/styles/color.css", ":root { --gray-800: #222; --z-modal: 100; }"),
        ("app-ui/src/components/ui-components/ButtonSm.tsx", "<button style={{ gap: 4 }} />"),
        ("app-ui/src/flags/Flag.tsx", "const c = '#222';"),
    ],
)
def test_allowed_text_passes(path: str, text: str) -> None:
    assert rules(path, text) == []


def test_raw_elements_setting_limits_the_rule() -> None:
    config = cus.Config(**{**CONFIG.__dict__, "raw_elements": ["button"]})
    assert rules("app-ui/src/a.tsx", "<svg /><button />", config) == ["raw-element"]


def test_line_numbers_survive_block_comments() -> None:
    text = "/* one\ntwo\nthree */\n.a { color: #fff; }"
    assert [f.line for f in cus.file_findings("app-ui/src/a.css", text, CONFIG, DEFINED)] == [4]


def test_inline_style_key_defines_a_token(repo: Path) -> None:
    write(repo, {"app-ui/src/a.tsx": "<div style={{ '--progress': '4%' }} />"})
    assert "--progress" in cus.defined_tokens(repo, CONFIG, ["app-ui/src/a.tsx"])


def test_ratchet_allows_the_baseline_and_refuses_more() -> None:
    two = [cus.Finding("app-ui/src/a.tsx", n, "inline-style", "x") for n in (1, 2)]
    assert cus.judge(two, {"inline-style": {"app-ui/src/a.tsx": 2}}, strict=False) == ([], [])
    errors, _ = cus.judge(two, {"inline-style": {"app-ui/src/a.tsx": 1}}, strict=False)
    assert len(errors) == 2
    errors, _ = cus.judge(two, {"inline-style": {"app-ui/src/a.tsx": 2}}, strict=True)
    assert len(errors) == 2


def test_ratchet_asks_for_a_lower_baseline() -> None:
    one = [cus.Finding("app-ui/src/a.tsx", 1, "inline-style", "x")]
    errors, notes = cus.judge(one, {"inline-style": {"app-ui/src/a.tsx": 3}}, strict=False)
    assert errors == []
    assert "run --write-baseline" in notes[0]


def test_undefined_token_ignores_the_baseline() -> None:
    one = [cus.Finding("app-ui/src/a.css", 1, "undefined-token", "x")]
    errors, _ = cus.judge(one, {"undefined-token": {"app-ui/src/a.css": 5}}, strict=False)
    assert len(errors) == 1
    assert "undefined-token" not in cus.counts(one)


def test_copy_drift_finds_an_edited_copy(repo: Path) -> None:
    write(repo, {"app-ui/src/styles/color.css": ":root { --a: #000; }\n"})
    digest = hashlib.sha256(b":root { --a: #000; }\n").hexdigest()
    whole = hashlib.sha256(f"app-ui/src/styles/color.css\0{digest}\n".encode()).hexdigest()
    record = f'files = ["app-ui/src/styles/color.css"]\ntree_sha256 = "{whole}"\n'
    write(repo, {"app-ui/style-copy.toml": record})
    config = cus.Config(**{**CONFIG.__dict__, "copy_record": "app-ui/style-copy.toml"})
    assert cus.copy_findings(repo, config) == []
    (repo / "app-ui/src/styles/color.css").write_text(":root { --a: #111; }\n", encoding="utf-8")
    assert [f.rule for f in cus.copy_findings(repo, config)] == ["copy-drift"]


def test_main_writes_and_uses_the_baseline(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write(repo, {"kit.toml": KIT_TOML, "app-ui/src/a.tsx": "<div style={{ gap: 4 }} />\n"})
    assert cus.main(["--all"]) == 1
    assert cus.main(["--write-baseline"]) == 0
    assert json.loads((repo / "app-ui/ui-style-baseline.json").read_text()) == {"inline-style": {"app-ui/src/a.tsx": 1}}
    assert cus.main(["--all"]) == 0
    write(repo, {"app-ui/src/a.tsx": "<div style={{ gap: 4 }} />\n<div style={{ gap: 8 }} />\n"})
    assert cus.main(["app-ui/src/a.tsx"]) == 1
    assert "2 found, baseline 1" in capsys.readouterr().out


def test_kit_toml_fails_closed_on_an_unknown_key(repo: Path) -> None:
    write(repo, {"kit.toml": KIT_TOML + 'colour_files = ["x"]\n'})
    with pytest.raises(SystemExit, match="unknown keys"):
        cus.Config.load(repo)


def test_no_ui_roots_passes(repo: Path) -> None:
    write(repo, {"kit.toml": "[check_ui_style]\n"})
    assert cus.main(["--all"]) == 0


def test_exclude_patterns_skip_test_files() -> None:
    config = cus.Config(**{**CONFIG.__dict__, "exclude_patterns": ["*.test.tsx"]})
    assert not cus.is_ui_file("app-ui/src/a/Panel.test.tsx", config)
    assert cus.is_ui_file("app-ui/src/a/Panel.tsx", config)


@pytest.mark.parametrize(
    ("name", "ramp"),
    [("--gray-800", True), ("--warning-500-alpha-20", True), ("--warning-icon", False), ("--gray", False)],
)
def test_a_ramp_is_a_prefix_and_a_number(name: str, ramp: bool) -> None:
    assert cus.is_ramp(name, ["--gray-", "--warning-"]) is ramp


@pytest.mark.parametrize(
    ("line", "only"),
    [
        ("<div style={{'--tooltip-arrow': x}}>", True),
        ('<div style={{"--a": 1, "--b": 2}}>', True),
        ("<div style={{'--a': 1, width: 2}}>", False),
        ("<div style={{width: 2}}>", False),
    ],
)
def test_custom_properties_only(line: str, only: bool) -> None:
    assert cus.custom_properties_only(line) is only


def test_inline_custom_properties_pass() -> None:
    assert "inline-style" not in rules("app-ui/src/a/Bar.tsx", "<div style={{'--fill': `${p}%`}} />")
