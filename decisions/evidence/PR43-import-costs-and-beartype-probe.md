# PR43 — import costs and the beartype probe

Evidence of [ADR-PR43](../entries/PR43-the-decode-stage-and-the-libjpeg-limit-leave-the-ring-package.md).

Tool: [`measure_ring_layer_imports.py`](../scripts/measure_ring_layer_imports.py), Python 3.13.18, beartype 0.23.1,
OpenCV 5.1.0, one run of the script, 5 fresh interpreters for each time. One Windows 11 machine; [NV] on other
systems.

| Import, after the module already loaded | ms (5 runs) |
|---|---|
| `type_overloads` after `capture.modes` | 6.3 to 8.3 |
| `ipc.frame_ring` after `capture.modes` | 73.3 to 84.6 |
| `type_overloads` after `media_foundation.detect` | 0.0 |
| `ipc.frame_ring` after `media_foundation.detect` | 43.0 to 45.9 |
| `type_overloads` after `media_foundation.com` | 6.7 to 7.1 |
| `camera_config` after `media_foundation.detect` | 17.2 to 17.8 |
| `camera_config` after `media_foundation.com` | 44.8 to 48.7 |

beartype, a parameter annotated with a type that the module does not import at run time:

- The short name (`x: "B"`, `B` imported only under `TYPE_CHECKING`): each call raises
  `BeartypeCallHintPep484ForwardRefStrException`.
- The fully qualified string (`x: "pkg.b.B"`, no import): the right type passes, a wrong type raises
  `BeartypeCallHintParamViolation`.
