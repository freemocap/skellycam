"""The mutant runner of ADR-B2R0. Run each mutant of a JSON list: replace one product text, run pytest, restore the file. Run from the repository root.

Usage: python decisions/scripts/certify_focus_mutants.py <mutants.json> <log dir>
Each mutant: {"id", "file", "old", "new", "test"} or {..., "runs": [[pytest args...], ...]}, and an optional "line"
(1-based: `old` is replaced on that line only) and "timeout" (seconds, default 120). The runs go in order and stop at
the first run that fails. The output of each run goes to <log dir>/mutant-<id>[-<n>].log, and the summary lists the
FAILED lines of the log.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

mutants = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
logs = Path(sys.argv[2])
summary_path = logs / f"{Path(sys.argv[1]).stem}-summary.txt"
summary_path.write_text("", encoding="utf-8")


def mutate(m, text):
    if "edits" in m:  # several line edits, from the last line up so that the line numbers stay right
        for edit in sorted(m["edits"], key=lambda e: -e["line"]):
            text = mutate(edit | {"id": m["id"]}, text)
        return text
    if "line" in m:
        lines = text.split("\n")
        index = m["line"] - 1
        assert lines[index].count(m["old"]) == 1, f"{m['id']}: the old text is not on line {m['line']}"
        lines[index] = lines[index].replace(m["old"], m["new"])
        return "\n".join(lines)
    assert text.count(m["old"]) == 1, f"{m['id']}: the old text is not there exactly once"
    return text.replace(m["old"], m["new"])


for m in mutants:
    path = Path(m.get("file") or m["edits"][0]["file"])
    original = path.read_bytes()
    mutated = mutate(m, original.decode("utf-8"))
    path = Path(m.get("file") or m["edits"][0]["file"])
    runs = m.get("runs") or [[m["test"]]]
    results = []
    try:
        path.write_bytes(mutated.encode("utf-8"))
        for n, args in enumerate(runs):
            log = logs / (f"mutant-{m['id']}.log" if len(runs) == 1 else f"mutant-{m['id']}-{n}.log")
            with open(log, "w", encoding="utf-8") as out:
                proc = subprocess.Popen(["uv", "run", "pytest", *args, "-p", "no:cacheprovider", "-q", "-rf"],
                                        stdout=out, stderr=subprocess.STDOUT)
                try:
                    code = proc.wait(timeout=m.get("timeout", 120))
                except subprocess.TimeoutExpired:
                    subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)], capture_output=True)
                    code = "timeout"
            text = log.read_text(encoding="utf-8", errors="replace")
            failed = sorted(set(re.findall(r"^FAILED (\S+)", text, re.M)))
            tail = [line for line in text.splitlines() if re.search(r"\d+ (passed|failed)", line)][-1:]
            results.append(f"  run {n} exit {code} {tail} log {log.name}" + "".join(f"\n    FAILED {f}" for f in failed))
            if code != 0:
                break
    finally:
        path.write_bytes(original)
    line = f"{m['id']}: {'KILLED' if code != 0 else 'SURVIVED'}\n" + "\n".join(results)
    print(line, flush=True)
    with open(summary_path, "a", encoding="utf-8") as summary:
        summary.write(line + "\n")
