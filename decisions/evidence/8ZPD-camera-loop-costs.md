# 8ZPD — the cost of the camera loop forms and of one loop pass

Evidence of [ADR-8ZPD](../entries/8ZPD-choices-of-the-camera-loop-review-lane.md). One Windows 11 machine, with other
work on it; [NV] on other systems.

## The code forms

Tool: [`measure_camera_loop_forms.py`](../scripts/measure_camera_loop_forms.py), Python 3.13.18, beartype 0.23.1.
Two runs of the script, each 9 repeats of 200 000 calls. ns per call: the best and the median of the repeats; the two
runs are both given.

| Form | Run 1 | Run 2 |
|---|---|---|
| nothing | 18.7, 19.0 | 19.2, 19.5 |
| a bracket of the loop, switch off (`if on:` twice) | 38.7, 39.0 | 40.0, 42.2 |
| a `StepSet.bracket` context manager, switch off | 241.3, 242.4 | 244.9, 250.1 |
| the frame facts as locals | 51.9, 52.7 | 53.3, 53.8 |
| as a tuple | 56.9, 58.2 | 57.8, 58.6 |
| as a frozen dataclass (`JpegFrame`) | 520.4, 527.4 | 525.1, 529.6 |
| as a frozen dataclass with slots | 518.7, 522.8 | 529.4, 547.4 |
| as a plain slotted class | 127.5, 128.5 | 128.4, 129.3 |
| the hash test inline | 29.5, 29.9 | 29.3, 29.8 |
| the hash test as a call of a collaborator | 155.4, 156.3 | 158.7, 162.2 |
| `self.take_writer` | 20.4, 20.6 | 20.9, 22.2 |
| `self.take.writer` | 21.4, 21.8 | 22.2, 22.6 |

The beartype check of the dataclass is active in each run (a wrong type raises).

## One pass of the loop

Tool: [`measure_camera_loop_pass.py`](../scripts/measure_camera_loop_pass.py), Python 3.13.18. A real `CameraLoop`
of `loop_harness.make_loop` with a `ScriptSource` (MJPG, no camera). Three runs of the script; each case 30 rounds of
3000 passes. ns per pass: the median, the best and the worst round.

| Code | Timing | Run 1 | Run 2 | Run 3 |
|---|---|---|---|---|
| Before (`491745619`) | off | 14 856, 14 415, 21 238 | 14 823, 14 501, 20 361 | 15 013, 14 343, 21 653 |
| Before (`491745619`) | on | 21 473, 20 243, 25 311 | 21 236, 20 482, 29 203 | 21 653, 20 155, 29 213 |

### Before and after, interleaved

Tool: the same script with the three more cases, Python 3.13.18. Base: `git archive` of `491745619`; after: `git
archive` of `d4d28b1cd`; each first on `PYTHONPATH` (a probe printed the module path of each copy). Five runs of each
side, base and after one after the other, in one exclusive slot of the test lock; each case 30 rounds of 3000 passes
(`bgr on`: 1000). ns per pass: the range of the best round over the five runs, the median of those five best rounds,
and the range of the round medians.

| Case | Base: best rounds | After: best rounds | After - base (median of the best rounds) | Round medians, base / after |
|---|---|---|---|---|
| MJPG, timing off | 14 550 to 14 719 | 14 521 to 14 727 | +79 (+0.5 %) | 15 964 to 19 178 / 15 905 to 16 629 |
| MJPG, timing on | 20 544 to 21 263 | 20 758 to 21 067 | +98 (+0.5 %) | 22 265 to 24 153 / 22 126 to 23 190 |
| take, timing off | 17 901 to 18 134 | 17 915 to 18 427 | +293 (+1.6 %) | 20 450 to 23 459 / 19 422 to 25 227 |
| decode stage, timing off | 17 096 to 17 874 | 17 315 to 19 716 | -28 (-0.2 %) | 20 124 to 22 533 / 18 568 to 24 621 |
| BGR, timing on | 33 251 to 35 947 | 33 105 to 33 727 | -83 (-0.2 %) | 36 126 to 43 711 / 34 946 to 46 044 |

The worst rounds are 21 000 to 72 000 ns on both sides.

What it shows: no change of more than about 2 % of a pass. In each case the ranges of the best rounds of the two
sides overlap. The spread of the best round over the five runs of one side is 170 to 720 ns (MJPG), 230 to 510 ns
(take) and 620 to 2 700 ns (decode stage, BGR). So the smallest change that this bench can see is about 200 ns
(1 % of a pass) for MJPG with the timings off, and more for each other case.

What it cannot show: the cost of the lane itself. That cost is a few attribute reads and one call on each frame,
about 1 to 20 ns (the form table above), below the resolution. The take case +293 ns is within the spread of its
best rounds. The bench has no camera, no real writer I/O, no ring of shared memory and no second process.
