# script-purpose: local-study (the close time of each camera after a cancelled start of its camera group, ADR-BE76)
"""The evidence of the close times of ADR-BE76. Real cameras: it opens each camera that it names. Run it in a worktree
of the branch that it measures, under the exclusive test lock, as
`uv run python measure_cancelled_start_close.py C930e C922 generic C930e+C922 "Kiyo Pro"`.

For each group of labels it starts the camera group, cancels the start after 0.1, 0.8, 1.6 and 2.6 s, prints the
close facts of the product (`t_close_ms`, `restore_ok`), then opens the same cameras again and closes them. It stops at
the first wedge or failed check. Each print is one JSON line.
"""
import asyncio, json, sys, time
import pytest


async def cancelled_start(app, configs, delay):
    manager, out = app.manager, {"delay": delay}
    task = asyncio.ensure_future(manager.create_or_update_camera_group(configs))
    t0 = time.monotonic()
    while not (manager.camera_groups and app.registry.alive_workers):
        assert not task.done() and time.monotonic() < t0 + 60, f"no start: {task}"
        await asyncio.sleep(0.005)
    group = next(iter(manager.camera_groups.values()))
    await asyncio.sleep(delay)
    out["done_before_cancel"] = task.done()
    out["state_at_cancel"] = {c: s.state for c, s in group.cameras.orchestrator.camera_statuses.items() if c in configs}
    t1 = time.monotonic()
    task.cancel()
    try:
        await task
        out["caller"] = "returned"
    except asyncio.CancelledError:
        out["caller"] = "cancelled"
    out["cancel_to_return_s"] = round(time.monotonic() - t1, 2)
    out["groups_left"] = len(manager.camera_groups)
    out["workers_left"] = len(app.registry.alive_workers)
    return out, group


def main(labels_list):
    from skellycam.tests.capture import capture_hardware as hw
    for labels in labels_list:
        patch = pytest.MonkeyPatch()
        try:
            with hw.hardware_app(patch, workers="process") as app:
                ids = {label: app.camera_id(label) for label in labels}
                configs = {cid: app.config(cid) for cid in ids.values()}
                for delay in (0.1, 0.8, 1.6, 2.6):
                    out, group = app.client.portal.call(cancelled_start, app, configs, delay)
                    out["cameras"] = labels
                    diagnostics = {label: group.diagnostics(cid) or {} for label, cid in ids.items()}
                    out["close"] = {label: {k: d.get(k) for k in ("t_close_ms", "restore_ok", "fail_code")} for label, d in diagnostics.items()}
                    bad = []
                    if not out["done_before_cancel"] and (out["caller"], out["groups_left"], out["workers_left"]) != ("cancelled", 0, 0):
                        bad.append("the cancel left something")
                    out["restore"] = {}
                    for label, cid in ids.items():
                        if hw.wedged(diagnostics=diagnostics[label]):
                            bad.append(f"WEDGE {label}")
                        elif diagnostics[label].get("t_close_ms") is not None and not out["done_before_cancel"]:
                            out["restore"][label] = hw.check_restore("cancel-start", label, cid, diagnostics[label])
                    print(json.dumps(out), flush=True)
                    if bad or hw.STOPPED:
                        print("STOP", bad, hw.STOPPED, flush=True); return 1
                    if out["done_before_cancel"]:
                        hw.close_and_check(app, labels[0], "cancel-start", ids[labels[0]]); continue
                    t = time.monotonic()
                    response = app.apply(configs)
                    for cid in configs:
                        app.wait_state(cid, "ready", "failed", "too_slow", "dead")
                    again = {label: app.status(cid)["state"] for label, cid in ids.items()}
                    codes = {label: (app.status(cid).get("failure") or {}).get("code") for label, cid in ids.items()}
                    wedge = [label for label, cid in ids.items() if hw.wedged(status=app.status(cid))]
                    _, restored = hw.close_and_check(app, labels[0], "cancel-start", ids[labels[0]])
                    closed = {label: {k: (app.manager.diagnostics().get(cid) or {}).get(k) for k in ("t_close_ms", "restore_ok")} for label, cid in ids.items()}
                    print(json.dumps({"reopen": again, "codes": codes, "http": response.status_code, "s": round(time.monotonic() - t, 2), "restore": restored, "closed": closed}), flush=True)
                    if wedge or hw.STOPPED or response.status_code != 200:
                        print("STOP", wedge, hw.STOPPED, response.text[:300], flush=True); return 1
        finally:
            patch.undo()
    print("ALL-DONE", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main([group.split("+") for group in sys.argv[1:]]))
