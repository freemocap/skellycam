"""The names, the check list, the summary item rule, the gate, the camera names and the local record of a certify
run of skellycam (specs/certify.md 2.5, 3, 9.4, 11.3). Pure functions: no camera, no process. The one read of the
system is the firmware product text of a camera (`firmware_text`, 9.4 rule 3), with no open of the camera, and the
read of the shipped list of known cameras.

The plan and the run use the same check list (`planned_checks`), so `total` of the plan is the count of the checks
that the run reports.
"""

import functools
import getpass
import hashlib
import json
import logging
import os
import platform
import re
import socket
import unicodedata
from pathlib import Path

from skellycam.core.camera.capture import camera_checks
from skellycam.core.device_detection import usb_connection
from skellycam.core.camera.capture.modes import at_floor, auto_rate

logger = logging.getLogger(__name__)

NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.:@-]{0,127}$")  # C 3.4
BACKENDS = {"Windows": "media-foundation", "Linux": "v4l2", "Darwin": "avfoundation"}
DEFAULT_BASE = (1280, 720, 30.0)  # 3.4 `<base>`; the plan uses it when the modes were not read

# The checks of one camera (3.4, 4.2 to 4.5), by the step of the run that gives them (4.1); quick leaves out
# FULL_ONLY.
DETECT = ("detect", "detect:mjpg-mode")
OPEN = ("opens", "rate", "modes:granted")  # `modes:granted` gets `:<base>`
AFTER_READY = ("native-jpeg:format", "native-jpeg:not-reencoded", "native-jpeg:source-equals-ring")
SETTINGS = ("settings-stick:readback", "settings-stick:holds", "settings-stick:image-effect")
AFTER_TAKE = ("native-jpeg:valid", "native-jpeg:size", "native-jpeg:ring-equals-mkv",
              "records:rows-complete", "records:blocks-decode", "records:gaps-explained")
# 3.6.1 [U Q593, Q902]: the six camera checks of full only; a quick run leaves them out (no row, not planned)
FULL_ONLY = ("native-jpeg:not-reencoded", "native-jpeg:source-equals-ring", "settings-stick:image-effect",
             "native-jpeg:size", "native-jpeg:ring-equals-mkv", "records:gaps-explained")
CLOCK = ("clock:base", "clock:before-arrival", "clock:near-arrival", "sequence", "time-gaps")  # 10.2, 10.6
FOCUS = ("auto-off:af", "control:autofocus")  # 5.4.1 [C8GP 1, 3]: full, the first unit of a model, before the close
SHARPNESS_FLOOR, SHARPNESS_RATIO_MIN = 100, 0.8  # 5.4.1, `details.limits`; not calibrated
FOCUS_SECONDS = 12  # 16 and 5.4.1 "Time": about 12 s for each model with the focus step
LIVE = "live-at-close"  # 3.6.2 [U Q646]: the last check of each camera [ADR-0Z6Q item 15]
QUICK_SYNC = "system:quick-sync"  # 3.6.2 [U Q879]: record-only, both levels, Windows, right after `detect`
CAMERA_LINKS = "system:camera-links"  # 3.6.2 [31CX 3]: record-only, both levels, Windows, after the Quick Sync check
# 3.6.2 [U Q1146, ADR-E30T]: the Quick Sync rate rows of full, each system: the cases in order, the rows of a case
QUICK_SYNC_RATE_CASES = (("YUY2", 1280, 720), ("NV12", 1280, 720), ("YUY2", 1920, 1080), ("NV12", 1920, 1080))
QUICK_SYNC_RATE_SUFFIXES = (("30", "@30"), ("60", "@60"), ("max", ":max"))  # (key of the product result, suffix)
QUICK_SYNC_LATE_MAX = 1  # `details.limits` `quick_sync_late_max`: not calibrated
QUICK_SYNC_RATE_SECONDS = 25  # the plan adds this to full (16)


def quick_sync_rate_names(case) -> list:
    """The three rows of one case of the rate check, in the order of `QUICK_SYNC_RATE_SUFFIXES`."""
    fmt, width, height = case
    return [f"system:quick-sync-rate:{fmt}:{width}x{height}{suffix}" for _, suffix in QUICK_SYNC_RATE_SUFFIXES]


QUICK_SYNC_RATE = tuple(name for case in QUICK_SYNC_RATE_CASES for name in quick_sync_rate_names(case))
# 3.6.2 [U Q6 of the new checks]: the CPU JPEG encode rate of a camera that sends YUY2 or NV12, the cases of the
# Quick Sync rate check; quick runs only the two 1080p rows at 30 fps
JPEG_ENCODE_RATE_CASES = QUICK_SYNC_RATE_CASES


def jpeg_encode_rate_names(case) -> list:
    """The three rows of one case of the CPU JPEG encode rate check, in the order of `QUICK_SYNC_RATE_SUFFIXES`."""
    fmt, width, height = case
    return [f"system:jpeg-encode-rate:{fmt}:{width}x{height}{suffix}" for _, suffix in QUICK_SYNC_RATE_SUFFIXES]


JPEG_ENCODE_RATE = tuple(name for case in JPEG_ENCODE_RATE_CASES for name in jpeg_encode_rate_names(case))
JPEG_ENCODE_RATE_QUICK = tuple(jpeg_encode_rate_names(case)[0] for case in JPEG_ENCODE_RATE_CASES
                               if case[1:] == (1920, 1080))
JPEG_ENCODE_IMPLEMENTATION = "libjpeg-turbo"  # the codec item of the CPU encode (report-format.md 3.7, "Codec")
QUICK_SYNC_IMPLEMENTATION = "qsv"
JPEG_ENCODE_RATE_QUICK_SECONDS = 4  # [new checks Q6]: the two 1080p rows of quick, about 3 s, and the start of the child
JPEG_ENCODE_RATE_SECONDS = 16  # full: the three rows of the four cases
QUICK_BUDGET_SECONDS = 30 + JPEG_ENCODE_RATE_QUICK_SECONDS  # 4.1: the budget of quick grows by the encode rate rows
DISK_SECONDS = 35  # full: `system:disk`, 20 s and 10 s of writes and the set-up
RECORDING_SPACE = "system:recording-space"
DISK = "system:disk"
USB_CONTROLLER_NAME = "USB controller"  # report-format.md 3.7: the `name` of a `usb-controller` item
TAKE = tuple(f"group:take:{c}" for c in ("finished", "csv-rows", "no-missing", "frame-count", "rate"))
# with the retry alone of 4.2; the quick checks of 3.6.11 and 3.6.12 (Q822)
QUICK_NOT_BUILT = ("group:open", "system:memory", "system:camera-access", "group:in-step",
                   "report:rules")
QUICK_CAMERA_NOT_BUILT = ("records:mkv-opens",)  # 3.6.12 (i), both levels
SELF_QUICK = ("self:hang-100ms:gap", "self:hang-100ms:hard-end")  # 7: not built in this step
# The camera block of `full` (5, 8.2, 10.2) that is not built, without the checks of a mode above `<base>`.
FULL_CAMERA_NOT_BUILT = (
    "identity:stable", "identity:unique", "controls", "controls:exposure-scale",
    "exposure:{base}", "exposure:{base}:readback", "settings-stick:each-open", "auto-exposure:searched:{base}",
    "auto-exposure:holds-rate:{base}", "control:gain", "control:focus", "auto-off:ae",
    "auto-off:ae-stays", "group-open", "timestamps", "in-use", "cycles", "bursts")  # Q624: no `timings`, four controls
CAMERA_NOT_BUILT = {"v4l2": ("usb3-trial",), "avfoundation": ("usb3-trial",)}  # 3.6.13: full, Linux and macOS
FULL_NOT_BUILT = (
    "group:take-30:finished", "group:take-30:rate", "group:contention",  # Q598: two take rows
    "system:usb",  # Q624a, b
    "group:cycles", "group:restore-after-kill", "group:take-again", "group:preview-during-take", "system:power",
    "system:timer",  # 3.6.11, 3.6.12
    "self:crash-take:finishes", "self:crash-take:equal-rows", "self:crash-take:others-record",
    "self:server-gone:ends", "self:server-gone:files-finished", "self:server-gone:source-closed",
    "self:stall:take-error", "self:stall:others-finished", "self:stall:stalled-failed", "self:stall:no-healthy-dead",
    "self:idle-cpu", "self:ring:torn", "self:ring:lapped", "self:scale-3", "self:scale-12",  # Q624f
    "group:take-60:finished", "group:take-60:rate")
SYSTEM_NOT_BUILT = {"media-foundation": ("system:camera-apps",), "v4l2": ("system:kernel",),
                    "avfoundation": ("system:video-effects",)}  # `system:camera-access` is in quick (Q624m)
GATE_STEPS = ("opens", "mode", "rate", "native-jpeg", "timestamps", "sequence", "records", "no-hang")
HANG_REASONS = ("hung", "crashed", "stalled")  # the reasons that fail `<model>:gate:no-hang` (3.6.1 B1)

# The item groups of 3.4: Open, Rate and Records decide `fail`.
FATAL = ("opens", "rate", "modes:granted", "records:rows-complete", "records:blocks-decode", "records:gaps-explained",
         LIVE)
ITEM = FATAL + SETTINGS + ("native-jpeg:format", "native-jpeg:not-reencoded", "native-jpeg:valid",
                           "native-jpeg:size", "native-jpeg:ring-equals-mkv", "native-jpeg:source-equals-ring")

NOTICE_CODES = ("camera-wedged", "camera-not-restored", "camera-focus-off")
DARK_LUMA, BRIGHT_LUMA = 24, 230  # 4.6, 4.3; not calibrated
TIME_UNIT_RATIO, UNITLESS_RATIO = 0.85, 0.97  # 4.3; not calibrated
UNITLESS = ("ev", "native", "native-data")  # 10.2: the exposure routes with no time unit
# Each reason code that this code can give (T-CERT-30); each one is in skellycam/REASON_CODES.md.
REASON_CODES = (
    "timed-out", "crashed", "bad-output", "hung-at-exit", "cancelled", "not-built", "no-version", "no-commit",
    "modified-tree", "tree-not-checked", "raised", "cameras-busy", "over-budget", "backend-missing", "no-camera", "same-model",
    "ring-lapped",
    "no-mjpg-mode", "camera-in-use", "hung", "rate-low", "rate-high", "too-dark", "too-bright", "readback-differs",
    "setting-reverted", "no-image-effect", "no-native-jpeg", "jpeg-damaged", "jpeg-size-differs", "mode-not-granted",
    "take-not-finished", "take-error", "rows-differ", "missing-rows", "gaps-unexplained", "group-rate-off",
    "too-few-frames", "frame-not-decodable", "fat-disk", "disk-stall", "write-error", "clock-base-differs",
    "clock-unknown", "sample-after-arrival", "sample-too-early", "sequence-unreliable", "no-sequence", "has-sequence", "frame-gaps",
    "gate-check-failed", "gate-check-not-run", "no-manual-exposure", "prior-failure", "prior-check-failed",
    "camera-wedged", "camera-not-restored", "not-deleted", "no-frame", "no-quick-sync", "frames-late",
    "disk-slow", "disk-full", "usb-controller-limit",  # `system:disk` and the `usb-controller` item (3.6.2)
    # the product failure codes of unix-capture.md 4.6.3 that a failed open gives as its reason
    "not-found", "no-access", "no-permission", "usb-bandwidth", "no-mode", "below-floor", "open-failed",
    "first-frame-timeout", "not-ready", "control-failed", "device-removed", "stalled",
    "previous-process-alive", "stream-error", "format-changed", "start-method-fork",
    # 5.4.1: the auto focus step
    "auto-not-off", "control-absent", "no-auto-focus", "auto-off-as-found", "focus-not-settable", "no-focus-value",
    "too-little-detail", "focus-step-stopped", "focus-before-unknown")
# 10.8 [U Q1065 to Q1076]: the block of the OpenCV source
OPENCV_DETECT = "opencv:detect"
OPENCV_RATE = ("opencv-rate:auto", "opencv-rate:sweep", "opencv-rate:chosen")
OPENCV_CONTROLS = "opencv-controls"
OPENCV_SECONDS = 40  # 10.8: the plan adds this for each camera of the block
KIYO_PRO = "1532:0e05"  # 8.1: last
# 9.4 rule 2: the personal-device words, tested in this order, and their class texts (rule 16 of C 6)
APPLE_CLASSES = (("ipad", "iPad used as camera"), ("iphone", "iPhone used as camera"),
                 ("continuity", "iPhone used as camera"), ("macbook", "Mac built-in camera"),
                 ("imac", "Mac built-in camera"), ("mac", "Mac built-in camera"), ("facetime", "Mac built-in camera"))
PHONE_CLASSES = ("iPhone used as camera", "iPad used as camera")  # 10.8 [U Q1076]: the controls row
RISK = ("The full run opens each camera many times and at each of its modes. A camera can stop answering until it is "
        "unplugged and plugged in again. The run puts back the settings of each camera at the end.")
RISK_FOCUS = ("The full run turns off the auto focus of each camera for a few seconds and turns it on again. If a camera "
              "stops answering at that moment, its auto focus can stay off until you press Auto in SkellyCam or replug "
              "the camera.")  # 5.4.1 [C8GP 17]
RISK_MACOS = ("The last part of the full run sends direct USB requests to each camera model and can make a camera stop "
              "until it is replugged.")


def system_backend() -> str:
    return BACKENDS.get(platform.system(), "v4l2")


def device_key(device) -> str | None:
    """`vvvv:pppp`, or None with no USB ids (3.4)."""
    if device.vendor_id is None or device.product_id is None:
        return None
    return f"{device.vendor_id:04x}:{device.product_id:04x}"


def product_mark(product: str | None) -> str:
    """3.1 [skellyspecs ADR-ABF7]: `-<h>`, the first 6 hex digits of the SHA-256 of the UTF-8 of the product text,
    or "" for `null`. Six hex digits with a hyphen before them are not a serial number by rule 6 of C 6."""
    return f"-{hashlib.sha256(product.encode('utf-8')).hexdigest()[:6]}" if product else ""


def model_name(backend: str, vendor_id: int | None, product_id: int | None, product: str | None = None) -> str:
    """`cam.<backend>.<vid>-<pid>[-<h>]` (3.1): `<h>` marks the product text of the model [skellyspecs ADR-ABF7]."""
    ids = "nousb-nousb" if vendor_id is None or product_id is None else f"{vendor_id:04x}-{product_id:04x}"
    return f"cam.{backend}.{ids}{product_mark(product) if vendor_id is not None and product_id is not None else ''}"


def label(backend: str, vendor_id: int | None, product_id: int | None, n: int, product: str | None = None) -> str:
    return f"{model_name(backend, vendor_id, product_id, product)}.{n}"


def model_of(label_: str) -> str:
    """The model part of a camera label: the label with no `.<n>` (3.1)."""
    return label_.rsplit(".", 1)[0]


def camera_units(devices, backend: str, private_terms) -> list:
    """(label, device, product) of each real camera, `<n>` for each model in the detection order (3.1). The model is
    the USB id and the product text (`model_product`) [skellyspecs ADR-ABF7]."""
    out, counts = [], {}
    for device in devices:
        if device.virtual:
            continue
        product = model_product(device, private_terms)
        model = model_name(backend, device.vendor_id, device.product_id, product)
        out.append((f"{model}.{counts.get(model, 0)}", device, product))
        counts[model] = counts.get(model, 0) + 1
    return out


def mode_name(width: int, height: int, rate: float) -> str:
    """`<w>x<h>@<rate>`, the rate rounded as the mode list rounds it (3.1)."""
    return f"{width}x{height}@{round(rate, 2):g}"


def base_mode(device) -> tuple | None:
    """`<base>` of 3.4: 1280x720 at the floor, else the largest MJPG size below it in area with a rate at the floor;
    None for a camera with neither. With no mode list read, the default (the plan)."""
    sizes = {(m.width, m.height): [r for r in m.framerates if at_floor(r)] for m in device.supported_modes}
    sizes = {size: rates for size, rates in sizes.items() if rates}
    if not device.modes_read and not sizes:
        return DEFAULT_BASE
    if (1280, 720) in sizes:
        return (1280, 720, auto_rate(sizes[(1280, 720)]))
    below = [size for size in sizes if size[0] * size[1] < 1280 * 720]
    if not below:
        return None
    size = max(below, key=lambda s: s[0] * s[1])
    return (*size, auto_rate(sizes[size]))


def granted_name(base) -> str:
    return f"modes:granted:{mode_name(*base)}" if base else "modes:granted"


def camera_names(unit_label: str, base, level: str, unix: bool, focus: bool = True) -> dict:
    """The check names of one camera by step (4.1): {step: [name, ...]}. `focus`: False for a second unit of a
    model, which gets no focus row (5.4.1)."""
    open_names = [f"{unit_label}:opens", f"{unit_label}:rate", f"{unit_label}:{granted_name(base)}"]
    names = {
        "detect": [f"{unit_label}:{c}" for c in DETECT],
        "open": open_names,
        "ready": [f"{unit_label}:{c}" for c in AFTER_READY],
        "settings": [f"{unit_label}:{c}" for c in SETTINGS],
        "take": [f"{unit_label}:{c}" for c in AFTER_TAKE],
        "clock": [f"{unit_label}:{c}" for c in CLOCK] if unix or level == "full" else [],
        # 5.4.1 [C8GP 3, 4]: the source of Linux and macOS (OpenCV) takes no focus write
        "focus": [f"{unit_label}:{c}" for c in FOCUS] if focus and level == "full" and not unix else [],
        "close": [f"{unit_label}:{LIVE}"],
    }
    if level != "full":  # 3.6.1 [U Q902]
        names = {step: [n for n in group if _suffix(n, unit_label) not in FULL_ONLY] for step, group in names.items()}
    return names


def focus_order(units: list, last=()) -> list:
    """5.4.1 [U Q1471; C8GP 3]: the labels of the cameras of the focus step: the first unit of each model, in the order
    of the run, with each label of `last` (a Kiyo Pro) at the end."""
    seen, out = set(), []
    for lab in units:
        if model_of(lab) not in seen:
            seen.add(model_of(lab))
            out.append(lab)
    return sorted(out, key=lambda lab: lab in last)


def planned_checks(level: str, units: list, backend: str, last=()) -> list:
    """(name, module) of each check of the run that has code, in the order of the report. `units`: (label, base,
    module) of each camera to check, in the detection order. A check with no code is not planned and gives no row: it
    is in `not_built` (3.6.1). A check of the camera block of `full` for a second unit of a model gives no row
    either (no `same-model`). `last`: the labels of the Kiyo Pros, whose focus rows come last (5.4.1)."""
    unix = backend != "media-foundation"
    stepped = focus_order([lab for lab, _, _ in units], last)
    by_unit = [(lab, module, camera_names(lab, base, level, unix, lab in stepped)) for lab, base, module in units]
    models = {}
    for lab, _, module in units:
        models.setdefault(model_of(lab), module)
    out = [("detect", None)]
    if backend == "media-foundation":  # 3.6.2 [U Q879]: the row stays on this source only
        out += [(QUICK_SYNC, None), (CAMERA_LINKS, None)]
    if level == "full":  # 3.6.2 [U Q1146]: each system
        out += [(name, None) for name in QUICK_SYNC_RATE]
    out += [(name, None) for name in (JPEG_ENCODE_RATE if level == "full" else JPEG_ENCODE_RATE_QUICK)]
    out += [(RECORDING_SPACE, None)]
    for step in ("detect", "open", "ready", "settings"):
        out += [(name, module) for _, module, names in by_unit for name in names[step]]
    if units:
        out += [(name, None) for name in TAKE]
    for step in ("take", "clock"):
        out += [(name, module) for _, module, names in by_unit for name in names[step]]
    focus = {lab: (module, names["focus"]) for lab, module, names in by_unit}
    out += [(name, focus[lab][0]) for lab in stepped for name in focus[lab][1]]
    out += [(name, module) for _, module, names in by_unit for name in names["close"]]
    if level == "full" and units:  # 6.2 [U Q612, Q2 of the new checks]: after the cameras, from their JPEG sizes
        out += [(DISK, None)]
    out += [(f"{model}:units", module) for model, module in models.items()]
    if level == "full":
        out += [(f"{model}:gate{step}", module) for model, module in models.items()
                for step in [f":{s}" for s in GATE_STEPS] + [""]]
    return out


def not_built(level: str, units: list, backend: str) -> dict:
    """3.6.3 `details.not_built`: the names of the checks with no code, `camera` without `<label>:` and with `base`
    for the mode of `<base>`, `run` the group, system and self checks; each name one time, sorted."""
    run = set(QUICK_NOT_BUILT + SELF_QUICK) if units else set()
    camera = set(QUICK_CAMERA_NOT_BUILT) if units else set()
    if level == "full":
        run.update(FULL_NOT_BUILT + SYSTEM_NOT_BUILT.get(backend, ()))
        for _, base, _ in units:
            camera.update(c.format(base="base") for c in FULL_CAMERA_NOT_BUILT + CAMERA_NOT_BUILT.get(backend, ())
                          if base or "{base}" not in c)
    return {"camera": sorted(camera), "run": sorted(run)}


def in_the_dark(result: tuple, luma) -> tuple:
    """4.6 [Q773]: a light-dependent check that fails while the mean grey value is below DARK_LUMA is `not-run`
    `too-dark`. A pass stays `pass`. With no brightness (no frame) the result stays."""
    if result[0] == "fail" and luma is not None and luma < DARK_LUMA:
        return ("not-run", "too-dark")
    return result


def image_effect(luma_m7, luma_m8, exposure_unit) -> tuple:
    """4.3, 4.6 [Q773, Q819]: (result, reason) of `settings-stick:image-effect`. No frame at -7 or -8 is `no-frame`;
    the image gets darker by the limit of the route, else a fail that `too-bright` (above BRIGHT_LUMA at -7) or
    `too-dark` (below DARK_LUMA) replaces."""
    if luma_m7 is None or luma_m8 is None:
        return ("not-run", "no-frame")
    limit = UNITLESS_RATIO if exposure_unit in UNITLESS else TIME_UNIT_RATIO
    if luma_m7 > 0 and round(luma_m8 / luma_m7, 3) < limit:  # the rounded `luma_ratio` of the report
        return ("pass", None)
    if luma_m7 > BRIGHT_LUMA:  # Q819: as the dark rule, `too-bright` replaces only a fail
        return ("not-run", "too-bright")
    return in_the_dark(("fail", "no-image-effect"), luma_m7)


def seconds_estimate(level: str, cameras: int, models: int, focus_models: int = 0) -> int:
    """4.7 for quick (0 with no camera to check); 16 for full, with `focus_models` the models with the focus step."""
    if level == "quick":
        return min(QUICK_BUDGET_SECONDS, -(-(80 + cameras) // 4) + 10 + JPEG_ENCODE_RATE_QUICK_SECONDS) if cameras else 0
    return (265 + QUICK_SYNC_RATE_SECONDS + JPEG_ENCODE_RATE_SECONDS + DISK_SECONDS + 100 * models
            + FOCUS_SECONDS * focus_models)


# ----- the block of the OpenCV source (10.8) -----

def apple_class(name: str | None) -> str | None:
    """9.4 rule 2: the class text of a name with an Apple device word as a whole word (a run of letters or a run of
    digits, after NFKC and case folding), else None."""
    folded = unicodedata.normalize("NFKC", name or "").casefold()
    # both forms of step 2: a direction control splits a word, and with the control removed the word is whole
    words = {word for form in (folded, folded.translate(_DIRECTION)) for word in re.findall(r"[^\W\d_]+|\d+", form)}
    return next((text for word, text in APPLE_CLASSES if word in words), None)


def opencv_units(devices, private_terms=(), keep=None) -> list:
    """10.8 [U Q1074]: the cameras of the block in run order: the first unit of each model with USB ids and each unit
    with no USB ids, no virtual camera, the Kiyo Pro last. `keep(label, device)` (the option `cameras`, 2.4) leaves
    out each other camera before that choice; the labels count each camera. Each is {label, device, name, kind};
    `kind` is `phone` for an iPhone or an iPad used as a camera (the controls row), else `rate`."""
    out, counts, seen = [], {}, set()
    for device in devices:
        if device.virtual:
            continue
        product = model_product(device, private_terms)
        model = model_name("opencv", device.vendor_id, device.product_id, product)
        n = counts.get(model, 0)
        counts[model] = n + 1
        key = device_key(device)
        if (keep is not None and not keep(f"{model}.{n}", device)) or (key is not None and model in seen):
            continue
        seen.add(model)
        name = camera_name(device, private_terms, detection_apple=True)
        out.append(dict(label=f"{model}.{n}", device=device, name=name, product=product,
                        kind="phone" if name in PHONE_CLASSES else "rate"))
    return sorted(out, key=lambda unit: kiyo_pro(unit["device"]))


def kiyo_pro(device) -> bool:
    """8.1: the Kiyo Pro by its USB id, or with no USB ids by the words `Kiyo Pro` in its name."""
    key = device_key(device)
    return key == KIYO_PRO or (key is None and "kiyo pro" in " ".join((device.name or "").casefold().split()))


def opencv_names(unit_label: str, kind: str) -> list:
    """The rows of one camera of the block (10.8): the rate rows and the controls row (Q1082), or for an iPhone or an
    iPad only the controls row (Q1076)."""
    return [f"{unit_label}:{c}" for c in (OPENCV_CONTROLS,) if kind == "phone"] or [
        f"{unit_label}:{c}" for c in OPENCV_RATE + (OPENCV_CONTROLS,)]


# ----- the summary item and the gate (3.3, 3.4, 11.3) -----

def _label_of(unit: dict) -> str:
    """The label of the rows of one unit (a label holds no `:`; 3.1)."""
    return next(iter(unit)).split(":", 1)[0]


def _not_reached(unit: dict) -> dict | None:
    return unit.get(f"{_label_of(unit)}:not-reached")


def _suffix(name: str, unit_label: str) -> str:
    return name[len(unit_label) + 1:]


def _base_granted(unit: dict) -> str | None:
    """The name of the `modes:granted` check of `<base>`: the first one of the unit (the rows are in plan order)."""
    return next((name for name in unit if ":modes:granted" in name), None)


def _group(name: str, unit_label: str, unit: dict) -> str:
    """The item group of a check: only the mode check of `<base>` is in `modes:granted` (3.4, 11.3)."""
    return "modes:granted" if name == _base_granted(unit) else _suffix(name, unit_label)


def gaps_explained(gaps: int, replaced: int) -> bool:
    """4.5: each gap of the source frame numbers needs a replaced frame. The replaced count comes from a window that
    holds each row of the take and some frames more, so the rule is "not more gaps than replaced frames"."""
    return gaps <= replaced


def _ok(row: dict, unit: dict, unit_label: str) -> bool:
    """`pass`; the one not-run of the sequence pair counts as passed when the other check of the pair passed."""
    if row["result"] == "pass":
        return True
    suffix = _suffix(row["name"], unit_label)
    other = {"sequence": "time-gaps", "time-gaps": "sequence"}.get(suffix)
    expected = {"sequence": "no-sequence", "time-gaps": "has-sequence"}.get(suffix)
    if other and row["result"] == "not-run" and row["reason"] == expected:
        partner = unit.get(f"{unit_label}:{other}")
        return partner is not None and partner["result"] == "pass"
    return False


def item_result(units: list, unix: bool = False) -> str:
    """The summary item of a model from the rows of its units ({name: row} each), by the four rules of 3.4."""
    groups = set(ITEM) | (set(CLOCK) if unix else set())

    def busy(unit):
        row = unit.get(f"{_label_of(unit)}:opens") or {}
        return row.get("result") == "not-run" and row.get("reason") == "camera-in-use"

    if all(busy(unit) for unit in units):
        return "skipped"
    for unit in units:
        lab = _label_of(unit)
        if not busy(unit) and any(row["result"] == "fail" and _group(name, lab, unit) in FATAL
                                  for name, row in unit.items()):
            return "fail"
    for unit in units:
        lab = _label_of(unit)
        if busy(unit) or _not_reached(unit) is not None:  # 3.6.1: checks of the groups that did not run
            return "partial"
        for name, row in unit.items():
            if _group(name, lab, unit) in groups and not _ok(row, unit, lab):
                return "partial"
    return "pass"


def _roll_up(name: str, required: list, module: str | None) -> dict:
    if required and all(row["result"] == "pass" for row in required):
        return dict(name=name, result="pass", reason=None, module=module)
    if any(row["result"] == "fail" for row in required):
        return dict(name=name, result="fail", reason="gate-check-failed", module=module)
    return dict(name=name, result="not-run", reason="gate-check-not-run", module=module)


def gate_rows(model: str, units: list, module: str | None) -> list:
    """The roll-up checks of 11.3 for one model, from the rows of its units, and the ordinary check `no-hang`."""
    ran = [u for u in units if (u.get(f"{_label_of(u)}:opens") or {}).get("result") in ("pass", "fail")] or units

    def required(unit, step):
        lab = _label_of(unit)
        pick = {"opens": ("opens",), "mode": ("modes:granted",), "rate": ("rate",),
                "native-jpeg": tuple(c for c in ITEM if c.startswith("native-jpeg:")),
                "timestamps": CLOCK[:3], "records": tuple(c for c in FATAL if c.startswith("records:")) + (LIVE,)}.get(step)
        if step == "timestamps":  # Q585 of the user [Z7F3]: a source that cannot tell its clock needs the two others
            base = unit.get(f"{lab}:clock:base")
            pick = CLOCK[1:3] if base is not None and base["reason"] == "clock-unknown" else CLOCK[:3]
        if step == "sequence":
            sequence = unit.get(f"{lab}:sequence")
            pick = ("time-gaps",) if sequence is None or sequence["reason"] == "no-sequence" else ("sequence",)
        out = [row for name, row in unit.items() if _group(name, lab, unit) in pick]
        missing = _base_granted(unit) is None if step == "mode" else any(f"{lab}:{c}" not in unit for c in pick)
        if missing and _not_reached(unit) is not None:  # 3.6.1: a required check is in the `not-reached` row
            out.append(_not_reached(unit))
        return out

    rows = [_roll_up(f"{model}:gate:{step}", [row for unit in ran for row in required(unit, step)], module)
            for step in GATE_STEPS[:-1]]
    # 3.6.1 B1: each `fail` row of the model; a `device-removed` row does not fail it (the person removed the camera)
    hang = next((row["reason"] for unit in units for row in unit.values()
                 if row["result"] == "fail" and row["reason"] in HANG_REASONS), None)
    rows.append(dict(name=f"{model}:gate:no-hang", result="fail" if hang else "pass", reason=hang, module=module))
    rows.append(_roll_up(f"{model}:gate", rows, module))
    return rows


# ----- the local record camera_checks.json (2.5) -----

ROW_FIELDS = ("device", "backend", "os_key", "abi", "level", "item", "skellycam", "date")


def writes_row(item: str, opens_results: list) -> bool:
    """2.5: `pass` or `fail`, or `partial` with at least one unit whose `opens` judged."""
    return item in ("pass", "fail") or (item == "partial" and any(r in ("pass", "fail") for r in opens_results))


def control_result(readback: str, holds: str, image: dict) -> str | None:
    """2.5: `works`, `unproven` (the image check did not run), `no` (a check failed), or None (not judged)."""
    if "fail" in (readback, holds, image["result"]):
        return "no"
    if readback == holds == "pass":
        return "works" if image["result"] == "pass" else "unproven" if image["reason"] not in (
            "prior-check-failed", "prior-failure", "cancelled", "over-budget", "not-built") else None
    return None


RECORD_KEY = ("device", "product", "backend", "os_key", "abi", "level")  # 2.5: `product` absent is `null`


def record_row(device, backend, os_key, abi, level, item, version, date, gate, controls, product=None,
               platform_key=None) -> dict:
    row = dict(device=device, backend=backend, os_key=os_key, abi=abi, level=level, item=item, skellycam=version,
               date=date)
    if product is not None:  # 2.5 [skellyspecs ADR-ABF7]: a row with no `product` has the product `null`
        row["product"] = product
    if platform_key is not None:  # 2.5 [ADR-99EA]: a system with no platform key writes none
        row["platform"] = platform_key
    if level == "full":
        row["gate"] = gate
    if controls:
        row["controls"] = controls
    return row


def write_record(path: Path, rows: list) -> None:
    """Replace the rows of the same key (device, product, backend, OS key, ABI, level); keep the other good rows. A
    damaged file or a row with a missing field counts as no row; a row with no `product` has the product `null`
    (2.5)."""
    path = Path(path)
    keys = {tuple(row.get(f) for f in RECORD_KEY) for row in rows}
    kept = [row for row in camera_checks.read_rows(path)
            if all(isinstance(row.get(f), str) for f in ROW_FIELDS)
            and isinstance(row.get("product"), (str, type(None)))
            and tuple(row.get(f) for f in RECORD_KEY) not in keys]
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    try:
        temporary.write_text(json.dumps({"format": 1, "rows": kept + list(rows)}, indent=1), encoding="utf-8")
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


# ----- camera names (9.4) -----

NO_USB_ID = "Camera (no USB id)"  # rule 4
KNOWN_CAMERAS = Path(__file__).resolve().parents[1] / "camera" / "known_cameras.json"  # rule 1
_DIRECTION = dict.fromkeys((0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)))  # filter step 2
# step 2 [U Q1203]: Default_Ignorable_Code_Point of DerivedCoreProperties.txt, Unicode 15.1 (the version of
# `unicodedata` of Python 3.13); the standard library has no such property. A text that holds one after the removal
# of the direction controls is refused: most are Cf or Cn and step 2 refuses them already; this adds the variation
# selectors, CGJ, the Mongolian selectors, the Khmer inherent vowels and the Hangul fillers.
_IGNORABLE = ((0x00AD, 0x00AD), (0x034F, 0x034F), (0x061C, 0x061C), (0x115F, 0x1160), (0x17B4, 0x17B5),
              (0x180B, 0x180F), (0x200B, 0x200F), (0x202A, 0x202E), (0x2060, 0x206F), (0x3164, 0x3164),
              (0xFE00, 0xFE0F), (0xFEFF, 0xFEFF), (0xFFA0, 0xFFA0), (0xFFF0, 0xFFF8), (0x1BCA0, 0x1BCA3),
              (0x1D173, 0x1D17A), (0xE0000, 0xE0FFF))
_APOSTROPHES = {0x2019: "'", 0x02BC: "'"}  # step 5 [U Q1202 for U+2019; U+02BC: ADR-51AH]
_SIGNS = set(" .,:;_+=()'%/?·-")  # step 3: the set that the relay keeps (C 6 rule 18)
_REFUSED = re.compile("|".join((  # step 8: the ASCII patterns of C 6 rules 1, 3, 4, 5, 7, 17, 20
    r"\b[A-Za-z]:[\\/]|\\\\[^\\\s]|/(?:home|Users|root)/|~[\\/]",
    r"\b(?:[0-9a-fA-F]{4}:)?[0-9a-fA-F]{2}:[0-9a-fA-F]{2}\.[0-7]\b",
    r"\b(?:[0-9A-Fa-f]{2}[:-]){5}[0-9A-Fa-f]{2}\b",
    r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}",
    r"(?i:\.(?:jpg|jpeg|png|bmp|tif|tiff|webp|mp4|avi|mkv|mov|webm|wav|mp3|flac))$",
    r"<|\]\(|\]:|://|(?i:www\.)",
    r"\b(?:(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\.){3}(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)\b",
    # the device paths, device instance ids and location paths that rule 1 does not catch [ADR-51AH]
    r"(?i:/(?:dev|mnt|media|volumes|users|run|tmp|var|private|proc|sys)/)",
    r"(?i:\b(?:usb|pci|hid|swd|root|acpi|usbstor)\\|\b(?:pciroot|usbroot|acpi)\(|\bvid_[0-9a-f]{4})")))


def machine_terms() -> tuple:
    """Step 10 of 9.4: the user name and the host name of this machine, the private terms of a run and of the
    detection."""
    terms = []
    for get in (getpass.getuser, socket.gethostname):
        try:
            terms.append(get())
        except Exception:  # a missing fact must not break the detection or certify
            pass
    return tuple(terms)


def known_key(key: str, product: str | None) -> str:
    """Rule 1 [skellyspecs ADR-ABF7]: the key of the shipped list for a USB id and a product text:
    `vvvv:pppp|<product>`. A filtered product text never holds `|` (step 3)."""
    return f"{key}|{product}"


def known_entry(key: str | None, product: str | None) -> dict:
    """Rule 1: the entry of the USB id and the product text, else the entry of the USB id alone, else {}."""
    if key is None:
        return {}
    cameras = known_cameras()
    return (cameras.get(known_key(key, product)) if product else None) or cameras.get(key) or {}


@functools.cache
def known_cameras() -> dict:
    """Rule 1: `{vvvv:pppp or vvvv:pppp|<product>: {name, usb3_capable}}` of the shipped list (T-CERT-100 checks the
    file). A missing, damaged or wrongly formed file gives no list, so each camera gets the name of rule 2, 3 or 4, and one log line
    with no path [ADR-51AH]."""
    try:
        cameras = json.loads(KNOWN_CAMERAS.read_text(encoding="utf-8"))["cameras"]
        if not isinstance(cameras, dict) or not all(
                isinstance(entry, dict) and isinstance(entry.get("name"), str) for entry in cameras.values()):
            raise ValueError("not the form of certify.md 9.4")
        return cameras
    except (OSError, ValueError, KeyError, TypeError) as error:  # json.JSONDecodeError is a ValueError
        logger.warning(f"certify: the list of known cameras was not read ({type(error).__name__}); no list names")
        return {}


def firmware_text(device) -> str | None:
    """Rule 3: the product text in the firmware of the camera (iProduct), read with no open; None when it cannot be
    read. The display name of the OS is never read here."""
    return usb_connection.usb_product_text(device.path)


def model_product(device, private_terms=()) -> str | None:
    """The product text of the camera model (3.1, 3.4) [skellyspecs ADR-ABF7]: the firmware text after the filter of
    9.4, or None with no USB id, for a text with an Apple word (rule 2), for a text that cannot be read and for a
    refused text."""
    key = device_key(device)
    text = firmware_text(device) if key else None
    if not text or apple_class(text):
        return None
    name = name_filter(text, key, private_terms)
    return None if name == f"Camera {key}" else name


def camera_name(device, private_terms, detection_apple=False) -> str:
    """9.4: the name of a camera in each output of a run and a plan; the first rule that applies, in the order of the
    sources of rule 16 of C 6 [U Q1428]. With `detection_apple` (the OpenCV block, 10.8) rule 2 also tests the name
    of the detection, so a phone with no USB id gets its class before rule 4. Rule 1 takes the entry of the USB id
    and the product text first [skellyspecs ADR-ABF7]."""
    key = device_key(device)
    listed = known_entry(key, model_product(device, private_terms) if key else None).get("name")
    if listed:
        return listed
    text = firmware_text(device) if key else None
    apple = apple_class(text) or (apple_class(device.name) if detection_apple else None)
    return apple or (NO_USB_ID if key is None else name_filter(text, key, private_terms))


def _words(text: str) -> list:
    """The words of steps 9 and 10: each run of letters, marks and numbers."""
    return "".join(c if unicodedata.category(c)[0] in "LMN" else " " for c in text).split()


def name_filter(text: str | None, key: str, private_terms) -> str:
    """The filter of 9.4 (steps 1 to 11) on a firmware text: the filtered text, or `Camera vvvv:pppp`. Steps 3 to 6
    run on two forms of the text: the direction controls as spaces (rule 16 of C 6) and the direction controls removed.
    When the two results differ in more than spaces, before the cut of step 7, the text is refused [U Q1463]. Else
    steps 7 to 11 run on both forms, a refusal of either form refuses, and the name is the form of rule 16."""
    refused = f"Camera {key}"
    if not text:
        return refused
    spaced = unicodedata.normalize("NFKC", text)  # 1
    raw = spaced.translate(_DIRECTION)  # 2: removed, for the refusals of steps 2, 8 and 10
    if any(unicodedata.category(c) in ("Cf", "Cc", "Co", "Cs", "Cn")
           or any(low <= ord(c) <= high for low, high in _IGNORABLE) for c in raw):  # 2
        return refused
    if _REFUSED.search(raw):  # 8: also on the text before step 3, which turns `<`, `\`, `@` and `~` into spaces
        return refused
    terms = [t for t in (unicodedata.normalize("NFKC", term or "").casefold().strip() for term in private_terms) if t]
    if any(len(term) >= 3 and term in raw.casefold() for term in terms):  # 10, on the raw string
        return refused
    cleaned = [_clean(form) for form in (spaced, raw)]  # 2: a direction control is a space, or nothing
    if "".join(cleaned[0].split()) != "".join(cleaned[1].split()):  # 2: a control changed a step [U Q1463]
        return refused
    names = [_finish(name, terms) for name in cleaned]
    return refused if None in names else names[0]


def _clean(form: str) -> str:
    """Steps 3 to 6 of 9.4 on one form of the text."""
    name = "".join(c if unicodedata.category(c)[0] in "LMN" or c in _SIGNS else " "
                   for c in form.translate(_APOSTROPHES))  # 3 (the apostrophes of step 5 first)
    name = re.sub(r"^.*?'s ", "", " ".join(name.split()), count=1)  # 4, 5
    name = re.sub(r"[^\W_]{8,}", lambda m: "" if sum(c.isdigit() for c in m[0]) >= 4 else m[0], name)  # 6
    return " ".join(re.sub(r"\(\s*\)", "", name).split())


def _finish(name: str, terms: list) -> str | None:
    """Steps 7 to 11 of 9.4 on one form of the text: the name, or None for a refusal."""
    if len(name) > 60:  # 7: the cut moves back to the start of a base character with marks
        cut = 60
        while cut and unicodedata.category(name[cut])[0] == "M":
            cut -= 1
        name = name[:cut].strip()
    if _REFUSED.search(name):  # 8
        return None
    for word in _words(name):  # 9: the script of a letter is the first word of its Unicode name
        if len({unicodedata.name(c, "").split(" ")[0] for c in word if unicodedata.category(c)[0] == "L"}) > 1:
            return None
    folded, whole = name.casefold(), _words(name.casefold())
    if any((len(term) >= 3 and term in folded) or term in whole for term in terms):  # 10
        return None
    return name or None  # 11
