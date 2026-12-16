"""The evidence of ADR-B2R0, item 1: a normalised comparison of the moved focus code. It compares the old methods of
`Session` (git <rev>:session.py) with the free functions of focus.py in the working tree. Run from the repository
root: python decisions/scripts/certify_focus_compare.py <rev>, with <rev> the commit before the move.

The normal form of an old body: `self.<moved name>(` becomes `<moved name>(session, ` (or `(session)`), each other
`self.` becomes `session.`, and the def line takes `session` for `self`. Then all whitespace goes. Each moved body,
helper and constant must then be equal. Also: the lines that the move added to session.py.
"""
import ast
import re
import subprocess
import sys
from pathlib import Path

rev = sys.argv[1]
old_text = subprocess.run(["git", "show", f"{rev}:skellycam/core/certify/session.py"], capture_output=True,
                          text=True, encoding="utf-8", check=True).stdout
new_text = Path("skellycam/core/certify/focus.py").read_text(encoding="utf-8")
MOVED = ["focus_step", "kill_set", "focus_status", "step_scan", "next_frames", "measure", "focus_apply",
         "focus_camera", "focus_close"]
HELPERS = ["gray_eighth", "four_digits", "focus_read_true"]


def source(text, node):
    return "\n".join(text.split("\n")[node.lineno - 1 - len(node.decorator_list):node.end_lineno])


def squash(text):
    return re.sub(r"\s+", "", text)


old_tree, new_tree = ast.parse(old_text), ast.parse(new_text)
session_class = next(n for n in old_tree.body if isinstance(n, ast.ClassDef) and n.name == "Session")
old_methods = {n.name: n for n in session_class.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
old_funcs = {n.name: n for n in old_tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
new_funcs = {n.name: n for n in new_tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
bad = 0
for name in MOVED:
    body = source(old_text, old_methods[name])
    for moved in MOVED:
        body = re.sub(rf"\bself\.{moved}\(\)", f"{moved}(session)", body)
        body = re.sub(rf"\bself\.{moved}\(", f"{moved}(session, ", body)
    body = re.sub(rf"def {name}\(self", f"def {name}(session", body)
    body = re.sub(r"\bself\.", "session.", body)
    same = squash(body) == squash(source(new_text, new_funcs[name]))
    bad += not same
    print(f"{name}: {'same' if same else 'DIFFERENT'}")
for name in HELPERS:
    same = source(old_text, old_funcs[name]) == source(new_text, new_funcs[name])
    bad += not same
    print(f"{name}: {'same' if same else 'DIFFERENT'} (exact)")
const = [line for line in old_text.split("\n") if re.match(r"(FOCUS_|CONTROL_READ_S|# 5\.4\.1, the auto focus step)", line)]
same = all(line in new_text.split("\n") for line in const) and len(const) == 6
bad += not same
print(f"constants ({len(const)} lines): {'same' if same else 'DIFFERENT'} (exact)")
extra = [n for n in new_funcs if n not in MOVED + HELPERS]
print("other functions in focus.py:", extra or "none")
bad += bool(extra)
added = subprocess.run(["git", "diff", "-U0", rev, "--", "skellycam/core/certify/session.py"], capture_output=True,
                       text=True, encoding="utf-8", check=True).stdout
plus = [line for line in added.split("\n") if line.startswith("+") and not line.startswith("+++")]
print("lines added to session.py:")
print("\n".join(plus))
print("RESULT:", "ok" if bad == 0 else f"{bad} differences")
