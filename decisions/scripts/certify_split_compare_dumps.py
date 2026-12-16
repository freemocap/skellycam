"""The evidence of ADR-G7A8: compare the dumps of `certify_split_report_dump.py`. Give two runs of one tree (run1,
run2) and one run of the other tree (other). ADR-G7A8 used run1 and run2 after the split and other before it.

For each test call: the key names whose values differ between run1 and run2 are masked for that test only
(`created_utc`, `seconds`, measured numbers, ...). A list whose length differs between run1 and run2 makes the
call "flaky" (listed, read by hand). Each other byte must be equal between run1 and other.
Usage: python certify_split_compare_dumps.py <run1> <run2> <other>
"""
import json
import sys
from pathlib import Path


def load(folder):
    out = {}
    for path in Path(folder).glob("*.json"):
        entry = json.loads(path.read_text(encoding="utf-8"))
        if entry.get("report"):
            entry["report"] = json.loads(entry["report"])
        out[path.name] = entry
    return out


def differing(a, b, key=None, keys=None, lengths=None):
    """Collect the dict key names under which a and b differ; note list length differences."""
    if isinstance(a, dict) and isinstance(b, dict):
        for k in set(a) | set(b):
            if k not in a or k not in b:
                keys.add(k)
            else:
                differing(a[k], b[k], k, keys, lengths)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            lengths.add(key)
        for x, y in zip(a, b):
            differing(x, y, key, keys, lengths)
    elif a != b:
        keys.add(key)


def masked(value, keys):
    if isinstance(value, dict):
        return {k: "<masked>" if k in keys else masked(v, keys) for k, v in value.items()}
    if isinstance(value, list):
        return [masked(v, keys) for v in value]
    return value


def main(run1, run2, other):
    one, two, new = load(run1), load(run2), load(other)
    print(f"calls: run1 {len(one)}, run2 {len(two)}, other {len(new)}")
    missing = sorted(set(one) ^ set(new))
    if missing:
        print("calls only in one of run1/other:", *missing, sep="\n  ")
    mask_names, flaky, changed, equal = {}, [], [], 0
    for name in sorted(set(one) & set(new)):
        keys, lengths = set(), set()
        if name in two:
            differing(one[name], two[name], None, keys, lengths)
        else:
            flaky.append((name, "not in run2"))
        if lengths:
            flaky.append((name, f"list lengths differ under {sorted(map(str, lengths))}"))
        for k in keys:
            mask_names.setdefault(str(k), 0)
            mask_names[str(k)] += 1
        if masked(one[name], keys) != masked(new[name], keys):
            changed.append((name, sorted(map(str, keys))))
        else:
            equal += 1
    print(f"equal after the mask: {equal}")
    print("masked key names (count of calls):", json.dumps(dict(sorted(mask_names.items())), indent=None))
    print(f"flaky calls: {len(flaky)}")
    for name, why in flaky:
        print(f"  {name}: {why}")
    print(f"changed calls: {len(changed)}")
    for name, keys in changed:
        print(f"  {name} (mask {keys})")
    return 1 if changed or missing else 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
