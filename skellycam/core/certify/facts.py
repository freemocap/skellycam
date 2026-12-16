"""The failure facts of a check row (report-format.md 3.4, 5.8 rules 3 and 9 and 5.9 of skellycertify, format
1.13.0-alpha.3, ADR-9BCA).

A check with the result `fail`, or a check with a reason (also `not-run` and `record-only`), writes the facts of its
failure in `facts`, not in `numbers`. The run gives each row with the values that its failure path has, in
`numbers`. `with_facts` then moves them into `facts` with the names of the word list of skellyspecs
(`failure-facts.toml`). A row with no reason and a result other than `fail` keeps its `numbers`.

A reason code is lower case only and is never the class name of an exception (5.8 rule 3). A row whose reason is a
class name gets the common code `raised`, and the class name goes in the fact `error`.

These are the moves:

- `exit_code` stays `exit_code`.
- `failure` (the class name of an error) becomes `error`.
- `stage`, `call` and `failed_index` keep their names.
- `native_code` becomes `hresult` when `native_domain` is `hresult` (as the unsigned 32-bit value), `errno` when it
  is `errno`, else `code`. `native_domain` goes away.

A value that does not have the form of its fact stays in `numbers`. A camera check that fails also gets the fact
`controller` and the fact `hub_depth` of its camera, when the run knows them (report-format.md 3.7, "USB
controller").
"""

import re

WORD = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,79}$")  # 5.9: the type `word`
CLASS_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,79}$")  # 5.9: the type `class-name`
REASON = re.compile(r"^[a-z0-9][a-z0-9-]{0,79}$")  # 5.2: the form of a reason code (ADR-9BCA)
RAISED = "raised"  # 5.3: the common code of an error that has no code of the package
SYMBOL = re.compile(r"^[A-Za-z_][A-Za-z0-9_.:]{0,79}$")
USB_CONTROLLER = re.compile(r"^(?:[0-9a-f]{4}:[0-9a-f]{4}|Apple[A-Za-z0-9]{1,40})$")
INT64 = (-(2 ** 63), 2 ** 63 - 1)
MAX_FACTS = 16


def _integer(value) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and INT64[0] <= value <= INT64[1]


def _index(value) -> bool:
    return _integer(value) and value >= 0


def _uint32(value) -> bool:
    return _integer(value) and 0 <= value <= 0xFFFFFFFF


def _word(value) -> bool:
    return isinstance(value, str) and WORD.fullmatch(value) is not None


def _class_name(value) -> bool:
    return isinstance(value, str) and CLASS_NAME.fullmatch(value) is not None


def _symbol(value) -> bool:
    return isinstance(value, str) and SYMBOL.fullmatch(value) is not None


def _controller(value) -> bool:
    return isinstance(value, str) and USB_CONTROLLER.fullmatch(value) is not None


# The facts that this package writes, with the check of the type of failure-facts.toml.
FACT_TYPES = {"error": _class_name, "hresult": _uint32, "errno": _integer, "code": _integer, "exit_code": _integer,
              "stage": _word, "call": _symbol, "failed_index": _index, "controller": _controller,
              "hub_depth": _index}
MOVED = {"exit_code": "exit_code", "failure": "error", "stage": "stage", "call": "call",
         "failed_index": "failed_index"}  # the key in `numbers` and the name of its fact


def _native(numbers) -> tuple:
    """(the fact name, the value) of `native_code` with `native_domain`."""
    value, domain = numbers.get("native_code"), numbers.get("native_domain")
    if domain == "hresult" and _integer(value):
        return "hresult", value & 0xFFFFFFFF
    return ("errno" if domain == "errno" else "code"), value


def with_facts(row: dict, place=None) -> dict:
    """The row with a fixed reason code and with `facts` (for `fail` and for a row with a reason). `place` is the
    `UsbPlace` of the camera of the row, or None; only a row with the result `fail` gets its facts."""
    reason = row.get("reason")
    if row.get("result") != "fail" and reason is None:
        return row
    numbers = dict(row.get("numbers") or {})
    facts = {k: v for k, v in (row.get("facts") or {}).items() if k in FACT_TYPES and FACT_TYPES[k](v)}
    out = dict(row)
    if isinstance(reason, str) and not REASON.fullmatch(reason):  # 5.8 rule 3: a class name is not a reason code
        out["reason"] = RAISED
        if _class_name(reason) and "error" not in facts and numbers.get("failure") in (None, reason):
            numbers["failure"] = reason
    for key, name in MOVED.items():
        if key in numbers and FACT_TYPES[name](numbers[key]):
            facts[name] = numbers.pop(key)
        elif key in numbers and numbers[key] is None:  # a fact with no value is not written
            numbers.pop(key)
    if "native_code" in numbers:
        name, value = _native(numbers)
        if FACT_TYPES[name](value):
            facts[name] = value
            numbers.pop("native_code")
            numbers.pop("native_domain", None)
    if place is not None and row.get("result") == "fail":
        for name in ("controller", "hub_depth"):
            value = getattr(place, name, None)
            if FACT_TYPES[name](value):
                facts[name] = value
    out = {k: v for k, v in out.items() if k not in ("numbers", "facts")}
    if numbers:
        out["numbers"] = numbers
    if facts:
        out["facts"] = dict(list(facts.items())[:MAX_FACTS])
    return out
