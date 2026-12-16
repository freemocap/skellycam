"""The check rows of a certify report: their form, the reasons of the rows with no result, the computed rows and the
summary items (specs/certify.md 3.4, 3.6.1, 11.3; 3.7 of the format)."""

from skellycam.core.certify import catalog


STOPS = {"cancelled": "cancelled", "abandoned": "cancelled", "over-budget": "over-budget"}  # stop: reason
HELD = 0.99  # 3.7 "USB controller": a camera held its rate in the take of the group at 99 % of its mode rate or more
CAPACITY_MAX = 8  # 3.7 "USB controller": at most 8 loads in `capacity`


def _stalled(rows, units) -> set:
    """The labels of the session cameras with a row `fail` `stalled` (G770: a stall counts as a wedge for the block)."""
    return {unit.label for unit in units for name, row in rows.items() if row is not None
            and name.startswith(unit.label + ":") and row["result"] == "fail" and row["reason"] == "stalled"}


def _unit_of(name, units):
    return next((unit.label for unit in units if name.startswith(unit.label + ":")), None)


def _running(driven, units, touched) -> set:
    """N2: the labels of the cameras with a step running at the stop: the cameras of `pending` (all for a group check),
    each label still in a window of the auto focus step, and each touched label after a refused `begin` in a window
    (5.4.1 item 5). None after a clean end."""
    if driven is None or driven.clean:
        return set()
    out = {label for name in driven.pending for label in ([_unit_of(name, units)] if _unit_of(name, units) else
                                                          [unit.label for unit in units])}
    return out | driven.windows | (set(touched) if driven.refused else set())


def _blame(rows, modules, driven, units, exit_code):
    """A crash, a time-out or output that is not a result (`bad-output`) in the session. A crash is a fault of the
    session, never of a camera: each running check is `not-run` `crashed`, with `exit_code`. At a time-out or a
    `bad-output` the running check is `fail` only when the checks that ran belong to one camera (or to the group) and
    are not the open (the one apply for all cameras); else none is blamed."""
    pending = [name for name in driven.pending if rows.get(name) is None]
    if not pending and driven.current is not None and rows.get(driven.current) is None:
        pending = [driven.current]
    cause = driven.error or driven.stop
    open_names = {name for unit in units if unit.base is not None
                  for name in catalog.camera_names(unit.label, unit.base, "quick", False)["open"]}
    opening = any(name in open_names for name in pending)
    numbers = {"exit_code": exit_code}  # 3.5.3: on each `crashed` row, also `null`
    if driven.stop in ("timed-out", "bad-output") and not opening and len(
            {_unit_of(name, units) for name in pending}) == 1:
        rows[pending[0]] = _row(pending[0], "fail", cause, modules.get(pending[0]),
                                **(numbers if driven.stop == "timed-out" and exit_code is not None else {}))
    for name in pending:  # T-CERT-78 (3.6): `exit_code` on each `crashed` row
        if rows.get(name) is None:
            rows[name] = _row(name, "not-run", cause, modules.get(name), **(numbers if cause == "crashed" else {}))


def _row(name, result, reason=None, module=None, **numbers) -> dict:
    out = dict(name=name, result=result, reason=reason)
    if module is not None:
        out["module"] = module
    if numbers:
        out["numbers"] = numbers
    return out


def _fill(rows, modules, context, level, stop, prior, skip):
    """Each planned check with no result: the stop cause (C 2.4, 4.1), or the reason that the session gave for its
    camera (`prior-failure`, `camera-in-use`, ...). A check with no code is not planned (3.6.1). Returns the names
    that it filled."""
    filled = set()
    for name in rows:
        if rows[name] is not None or name in skip:
            continue
        unit_label = next((c["label"] for c in context.units if name.startswith(c["label"] + ":")), None)
        if stop in STOPS:
            reason = STOPS[stop]
        elif unit_label in prior:
            reason = prior[unit_label]
        elif name.startswith("group:") and "group" in prior:
            reason = prior["group"]
        else:
            reason = "prior-check-failed"
        rows[name] = _row(name, "not-run", reason, modules.get(name))
        filled.add(name)
    return filled


NOT_REACHED = ("prior-check-failed", "prior-failure", "camera-in-use", "no-mjpg-mode", "cancelled", "over-budget",
               "interrupted")  # 3.6.1: the reasons of a camera that cannot go on


def _not_reached(rows, context, named, filled) -> None:
    """3.6.1: the filled rows of a camera (`_fill` wrote them; no step gave a result) with a reason of a camera that
    could not go on (NOT_REACHED) and that no progress message named give one row `<label>:not-reached` in their
    place, wherever they stand [ADR-0Z6Q item 11]: `not-run`, the reason of the first of them, the `module` of the
    camera and `numbers.checks`. The row stands at the place of the last of them, so after a fail row that caused
    them. A check that a progress message
    named, and a row that the session gave, keep their own rows. A check counts as named when the run announced it,
    also with no progress callable [ADR-0Z6Q item 13]."""
    tails = {}
    for camera in context.units:
        tail = [name for name in rows if name.startswith(camera["label"] + ":") and name in filled
                and name not in named and rows[name]["result"] == "not-run" and rows[name]["reason"] in NOT_REACHED]
        if tail:
            tails[tail[-1]] = (camera["label"], tail)
    if not tails:
        return
    merged = {}
    gone = {name for _, tail in tails.values() for name in tail}
    for name, r in rows.items():
        if name in tails:
            label, tail = tails[name]
            first = rows[tail[0]]  # the reason of the first check that the row stands for
            merged[f"{label}:not-reached"] = _row(f"{label}:not-reached", "not-run", first["reason"],
                                                  first.get("module"), checks=len(tail))
        if name not in gone:
            merged[name] = r
    rows.clear()
    rows.update(merged)


def _unit_rows(rows, unit_label):
    return {name: r for name, r in rows.items() if name.startswith(unit_label + ":") and r is not None}


def _selected(context, model):
    return [c for c in context.models[model]["units"] if c.get("selected")]


def _computed_rows(rows, context, level, reporter):
    """`<model>:units` (3.4) and, in full, the gate of 11.3: computed checks, each with its progress message (9.6)."""
    for model, m in context.models.items():
        name = f"{model}:units"
        if name not in rows:
            continue
        units = _selected(context, model)
        reporter.send("running", rows, step=name)
        opens = [rows.get(f"{c['label']}:opens") or {} for c in units]
        rows[name] = _row(name, "record-only", None, m["module"], units=len(m["units"]),
                          units_tested=sum(1 for r in opens if r.get("result") in ("pass", "fail")),
                          units_busy=sum(1 for r in opens if r.get("reason") == "camera-in-use"))
        if level != "full":
            continue
        for gate_row in catalog.gate_rows(model, [_unit_rows(rows, c["label"]) for c in units], m["module"]):
            reporter.send("running", rows, step=gate_row["name"])
            rows[gate_row["name"]] = gate_row


def _summary(rows, context, level, unix) -> list:
    """One `camera` item for each model (3.4), with the private key `_model` that the record uses."""
    items = []
    for model, m in context.models.items():
        item = dict(group="camera", name=m["module"], device=m["device"], product=m["product"], _model=model)
        if model in context.reviewed:
            items.append(dict(item, result="skipped", reason="reviewed"))
            continue
        units = _selected(context, model)
        if not units:
            continue
        item["result"] = catalog.item_result([_unit_rows(rows, c["label"]) for c in units], unix=unix)
        if item["result"] == "skipped":
            item["reason"] = "busy"
        if level == "full":
            item["gate"] = f"{model}:gate"
        items.append(item)
    return items


def _mode(base) -> str:
    width, height, rate = base
    return f"{width}x{height}@{round(float(rate), 3):g}/MJPG"


def _usb_controller_items(rows, units, places, take_fps) -> list:
    """3.7 "USB controller" [new checks Q5]: one item for each controller with a camera in the take of the group.
    The load is the take of the group: all the cameras of the controller at their modes. A camera held its rate
    alone when its rate check passed, and together when its rate in the take is 99 % of its mode rate or more.
    `pass`: each camera of the controller held its rate together. `fail`: each held its rate alone but not each
    together, so the controller is the limit. `partial`: each other case, for example a camera that cannot hold its
    rate alone. One `capacity` entry for each mode in the load, with the count of cameras at that mode."""
    groups = {}
    for unit in units:
        controller = getattr(places.get(unit.label), "controller", None)
        if controller is not None and unit.base is not None and take_fps.get(unit.label) is not None:
            groups.setdefault(controller, []).append(unit)
    items = []
    for controller, members in groups.items():
        alone = all((rows.get(f"{u.label}:rate") or {}).get("result") == "pass" for u in members)
        together = all(take_fps[u.label] >= HELD * u.base[2] for u in members)
        by_mode = {}
        for unit in members:
            by_mode.setdefault(_mode(unit.base), []).append(take_fps[unit.label])
        capacity = [dict(cameras=len(fps), mode=mode, fps_held=round(max(0.0, min(fps)), 1))
                    for mode, fps in by_mode.items()][:CAPACITY_MAX]
        items.append(dict(group="usb-controller", name=catalog.USB_CONTROLLER_NAME, device=controller,
                          result="pass" if together else "fail" if alone else "partial", capacity=capacity))
    return items


def _codec_items(rows) -> list:
    """3.7 "Codec" [new checks Q6]: the item of the CPU JPEG encode (`libjpeg-turbo`, on no device), from its paced
    rows (`@30` and `@60`): `pass` when each judged row passed, `fail` when none passed, else `partial`. No item when
    no paced row was judged. The Quick Sync encode gives no item yet: its `device` must be a GPU of `host.gpus`, and
    skellycam does not write `host.gpus`."""
    names = [name for case in catalog.JPEG_ENCODE_RATE_CASES for name in catalog.jpeg_encode_rate_names(case)[:2]]
    results = [rows[name]["result"] for name in names if rows.get(name) and rows[name]["result"] in ("pass", "fail")]
    if not results:
        return []
    result = "pass" if all(r == "pass" for r in results) else "fail" if "pass" not in results else "partial"
    return [dict(group="codec", name="JPEG encode", device=None, codec="jpeg", direction="encode",
                 implementation=catalog.JPEG_ENCODE_IMPLEMENTATION, result=result)]
