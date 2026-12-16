"""Evidence of ADR-PR43: the import cost of the places for the shared format tuples, and how beartype resolves the
annotation of a parameter whose type the module does not import.

Run: `uv run python decisions/scripts/measure_ring_layer_imports.py`. Each import time is one fresh interpreter
(5 runs). The beartype part builds a scratch package in a temporary folder.
"""
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

RUNS = 5
CASES = [  # (already loaded, then timed)
    ("skellycam.core.camera.capture.modes", "skellycam.core.types.type_overloads"),
    ("skellycam.core.camera.capture.modes", "skellycam.core.ipc.frame_ring"),
    ("skellycam.core.camera.capture.media_foundation.detect", "skellycam.core.types.type_overloads"),
    ("skellycam.core.camera.capture.media_foundation.detect", "skellycam.core.ipc.frame_ring"),
    ("skellycam.core.camera.capture.media_foundation.com", "skellycam.core.types.type_overloads"),
    ("skellycam.core.camera.capture.media_foundation.detect", "skellycam.core.camera.config.camera_config"),
    ("skellycam.core.camera.capture.media_foundation.com", "skellycam.core.camera.config.camera_config"),
]
TIMED = ("import importlib, sys, time; importlib.import_module(sys.argv[1]); t = time.perf_counter(); "
         "importlib.import_module(sys.argv[2]); print((time.perf_counter() - t) * 1000)")

PACKAGE = {
    "__init__.py": "from beartype.claw import beartype_this_package\nbeartype_this_package()\n",
    "b.py": "class B:\n    pass\n",
    "short.py": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    from pkg.b import B\n\n\n"
                "def f(x: 'B') -> int:\n    return 1\n",
    "qualified.py": "def f(x: 'pkg.b.B') -> int:\n    return 1\n",
}
PROBE = textwrap.dedent("""
    import importlib, sys
    module = importlib.import_module(sys.argv[1])
    import pkg.b
    for label, arg in (("right type", pkg.b.B()), ("wrong type", 3)):
        try:
            module.f(arg)
            print(sys.argv[1], label, "accepted")
        except Exception as error:
            print(sys.argv[1], label, type(error).__name__)
""")


def main() -> None:
    print(f"python {sys.version.split()[0]}")
    for before, timed in CASES:
        times = [float(subprocess.run([sys.executable, "-B", "-c", TIMED, before, timed], capture_output=True,
                                      text=True, check=True).stdout) for _ in range(RUNS)]
        print(f"{timed} after {before}: " + " ".join(f"{t:.1f}" for t in times) + " ms")
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "pkg").mkdir()
        for name, text in PACKAGE.items():
            (Path(folder) / "pkg" / name).write_text(text, encoding="utf-8")
        for module in ("pkg.short", "pkg.qualified"):
            print(subprocess.run([sys.executable, "-B", "-c", PROBE, module], capture_output=True, text=True,
                                 cwd=folder).stdout.strip())


if __name__ == "__main__":
    main()
