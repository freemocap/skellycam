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
