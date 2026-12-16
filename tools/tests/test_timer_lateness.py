"""The timer step of `test.yml` (Q1660, ADR-KK62): `tools/timer_lateness.py` prints one Markdown table row with p50, p95
and the maximum lateness, and returns 0."""

import re

import timer_lateness


def test_the_summary_gives_p50_p95_and_the_maximum_of_the_lateness():
    text = timer_lateness.summary([float(v) for v in range(100)])
    assert "| 100 | 50.00 | 95.00 | 99.00 |" in text, text


def test_main_measures_the_waits_and_returns_0(capsys):
    assert timer_lateness.main(["5"]) == 0
    row = re.search(r"^\| 5 \| (-?[\d.]+) \| (-?[\d.]+) \| (-?[\d.]+) \|$", capsys.readouterr().out, re.M)
    assert row is not None
    p50, p95, top = map(float, row.groups())
    assert p50 <= p95 <= top
