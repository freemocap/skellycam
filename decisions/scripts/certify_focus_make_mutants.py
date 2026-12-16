"""ADR-B2R0: write the mutant list of the focus step for the code before the move (pre) or after it (post).

Usage (from the repository root):
python decisions/scripts/certify_focus_make_mutants.py pre|post <out.json> [--search] [ids...]
--search adds to each mutant a run of the three focus test files (the first batch of ADR-B2R0).
Each site is found by its text in the function that holds it, so that the same mutant applies to both forms.
"""
import json
import re
import sys
from pathlib import Path

form, out_path, only = sys.argv[1], sys.argv[2], set(sys.argv[3:]) - {"--search"}
SEARCH_ALL = "--search" in sys.argv[3:]
path = "skellycam/core/certify/session.py" if form == "pre" else "skellycam/core/certify/focus.py"
me = "self" if form == "pre" else "session"
lines = Path(path).read_text(encoding="utf-8").split("\n")
T = "skellycam/tests/certify/"
FILES = [T + "test_certify_focus.py", T + "test_certify_focus_faults.py", T + "test_certify_focus_stops.py"]
SEARCH = [[*FILES, "-n", "4", "--dist", "loadgroup", "-m", "not alone", "-x"], [*FILES, "-m", "alone", "-x"]]


def at(func, pattern, nth=1):
    """The 1-based line of the nth line in `func` that matches `pattern` (with `S` for self or session)."""
    start = next(i for i, line in enumerate(lines) if re.match(rf"\s*(async )?def {func}\(", line))
    indent = len(lines[start]) - len(lines[start].lstrip())
    end = start + 1
    while end < len(lines) and (not lines[end].strip() or len(lines[end]) - len(lines[end].lstrip()) > indent):
        end += 1
    if form == "post":  # a free function: 4 spaces less
        pattern = re.sub(r"^\^ {4}", "^", pattern)
    rx = re.compile(pattern.replace("S\\.", re.escape(me + ".")).replace("S.", re.escape(me + ".")))
    hits = [i for i in range(start, end) if rx.search(lines[i])]
    return hits[nth - 1] + 1


def M(id_, func, pattern, old, new, tests=(), nth=1, search=False):
    line = at(func, pattern, nth)
    old = old.replace("S.", me + ".")
    new = new.replace("S.", me + ".")
    runs = [[*(T + t for t in tests), "-x"]] if tests else []
    return dict(id=id_, file=path, line=line, old=old, new=new,
                runs=runs + (SEARCH if search or SEARCH_ALL else []), timeout=2400 if search or SEARCH_ALL else 120)


STOPPED = "S.focus_stopped = True"
mutants = [
    M("N5-no-windowed-discard", "focus_camera", r"S\.windowed\.discard\(label\)", "S.windowed.discard(label)", "pass"),
    M("N6-kill-set-false", "kill_set", r"return bool\(", 'bool(getattr(flag, "value", False))', "False",
      ["test_certify_focus_stops.py::test_t_cert_277_the_caller_dies_in_the_step[held-write]"]),
    M("N9-unanswered-write-timed-out", "focus_camera", r"S\.unanswered\.add\(label\)", "S.unanswered.add(label)", "pass",
      nth=1),
    M("N10-unanswered-af-open-failed", "focus_camera", r"S\.unanswered\.add\(label\)", "S.unanswered.add(label)",
      "pass", ["test_certify_focus_faults.py::test_t_cert_275_a_and_f_the_product_gives_up_on_the_write[a]"], nth=2),
    M("N11-unanswered-step5-timed-out", "focus_camera", r"S\.unanswered\.add\(label\)", "S.unanswered.add(label)",
      "pass", nth=3),
    M("N12-unanswered-step5-open-failed", "focus_camera", r"S\.unanswered\.add\(label\)", "S.unanswered.add(label)",
      "pass", ["test_certify_focus_faults.py::test_t_cert_275_a2_the_product_gives_up_on_step_5"], nth=4),
    M("N15a-no-raise-error-at-end", "focus_camera", r"^        if error is not None:$", "error is not None", "False",
      nth=1),
    M("N15b-no-raise-error-after-gone", "focus_camera", r"^                if error is not None:$", "error is not None",
      "False"),
    M("N15c-no-raise-error-after-scan-fails", "focus_camera", r"^                    raise error$", "raise error", "pass",
      ["test_certify_focus.py::test_t_cert_282_c_no_step_5_when_the_scan_after_the_write_raises"]),
    M("N17-no-gone-return-after-step-4", "focus_camera", r"^            if S\.gone\(unit\):$", "S.gone(unit)", "False",
      nth=1),
]
# N13: each `focus_stopped = True` of focus_camera, in order
predicted = {3: ["test_certify_focus_faults.py::test_t_cert_275_b_the_write_does_not_end"],
             4: ["test_certify_focus_faults.py::test_t_cert_275_a_and_f_the_product_gives_up_on_the_write[a]"],
             5: ["test_certify_focus.py::test_t_cert_282_step_5_after_a_read_back_that_stays_auto"],
             9: ["test_certify_focus_faults.py::test_t_cert_273_step_5_fails"]}
count = sum(1 for i in range(len(lines)) if lines[i].strip() == STOPPED.replace("S.", me + "."))
for n in range(1, count + 1):
    mutants.append(M(f"N13-{n}-focus-stopped", "focus_camera", re.escape(STOPPED).replace(r"S\.", "S."), STOPPED,
                     "pass", predicted.get(n, ()), nth=n))
if only:
    mutants = [m for m in mutants if any(m["id"] == x or m["id"].startswith(x + "-") for x in only)]
Path(out_path).write_text(json.dumps(mutants, indent=1), encoding="utf-8")
for m in mutants:
    print(m["id"], m["line"], repr(lines[m["line"] - 1].strip()), len(m["runs"]))
