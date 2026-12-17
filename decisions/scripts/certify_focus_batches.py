"""The mutant batches of ADR-B2R0 after the first one. Run from the repository root:
python decisions/scripts/certify_focus_batches.py <batch> <out dir>

- pre-predicted (code before the move): the mutants with a predicted existing test, each with that test only. It
  writes pre-shared.json, and pre-excl.json for the tests with the marker `alone`.
- gap-pre, gap-post: the mutants that no existing test killed or ran, against test_certify_focus_step.py. It writes
  gap-<form>.json.
- post (code after the move): the killed mutants of the old code with the same tests, and the mutants N1 to N4, N7,
  N8, N14, N16 and N18 to N20 of the design review. It writes post-shared.json and post-excl.json.
- new-gaps (code after the move): N3, N18 and N20 against T-CERT-400 to T-CERT-402. It writes new-gaps.json.

Each file goes to certify_focus_mutants.py. The first batch is certify_focus_make_mutants.py pre <out> --search.
"""
import json
import subprocess
import sys
from pathlib import Path

here, batch, out = Path(__file__).parent, sys.argv[1], Path(sys.argv[2])
T = "skellycam/tests/certify/"
FOCUS, SESSION = "skellycam/core/certify/focus.py", "skellycam/core/certify/session.py"
STEP = T + "test_certify_focus_step.py"
GAPS = ["N6", "N5", "N9", "N11", "N15a", "N15b", "N17", "N13-1", "N13-2", "N13-7", "N13-10"]
PREDICTED = ["N6", "N10", "N12", "N13-3", "N13-4", "N13-5", "N13-9", "N15c"]
ALONE = ("N6-", "N10-", "N13-3-", "N13-4-")  # their predicted test has the marker `alone`
F = "test_certify_focus.py::"
FA = "test_certify_focus_faults.py::"
ST = "test_certify_focus_stops.py::"


def make(form, ids, prefix):
    tmp = out / f"all-{form}.json"
    subprocess.run([sys.executable, str(here / "certify_focus_make_mutants.py"), form, str(tmp), *ids], check=True)
    mutants = json.loads(tmp.read_text(encoding="utf-8"))
    for m in mutants:
        m["id"] = prefix + m["id"]
    return mutants


def gaps(form):
    mutants = make(form, GAPS, f"{form}-")
    for m in mutants:
        m["runs"], m["timeout"] = [[STEP, "-x"]], 120
    return mutants


def line_of(lines, text, nth=1):
    hits = [i + 1 for i, line in enumerate(lines) if line == text]
    assert len(hits) >= nth, text
    return hits[nth - 1]


def run(*nodes):
    return [[*(n if n.startswith("skellycam/") else T + n for n in nodes), "-x"]]


def one(id_, file, lines, text, new, nodes, old=None):
    return dict(id=f"post-{id_}", file=file, line=line_of(lines, text), old=old or text.strip(), new=new,
                runs=run(*nodes), timeout=120)


def extras():
    """The mutants of the design review on the moved code, each with its predicted existing test."""
    focus = Path(FOCUS).read_text(encoding="utf-8").split("\n")
    session = Path(SESSION).read_text(encoding="utf-8").split("\n")
    # N8 must hit the `return False` of focus_apply: it is the first `        return False` of focus.py
    assert focus[line_of(focus, "        return False") - 4].strip().startswith("ended, _ = await asyncio.wait")
    return {
        "N3": one("N3-write-after-a-refused-begin", FOCUS, focus,
                  "    session.begin(af)  # a refusal raises `Stopped`: no write",
                  "try:\n        session.begin(af)\n    except Stopped:\n        pass",
                  [ST + "test_t_cert_284_a_cancel_in_the_progress_call_of_the_write"],
                  old="session.begin(af)  # a refusal raises `Stopped`: no write"),
        "N14": one("N14-no-scan-before-step-5", FOCUS, focus, "                session.scan([unit])", "pass",
                   [F + "test_t_cert_282_c_no_step_5_when_the_scan_after_the_write_raises"]),
        "N16": one("N16-no-control-read-wait", FOCUS, focus,
                   "                await asyncio.to_thread(time.sleep, CONTROL_READ_S)  # a failed set publishes nothing (cap 11.4)",
                   "pass  #", [FA + "test_t_cert_292_step_5_reads_the_status_after_one_periodic_read"],
                   old="await asyncio.to_thread(time.sleep, CONTROL_READ_S)  #"),
        "N18": one("N18-no-scan-of-the-other-cameras", FOCUS, focus,
                   "    session.scan([u for u in session.live if u is not unit])", "pass",
                   [F + "test_t_cert_280_another_camera_stalls_in_the_step"]),
        "N19": dict(id="post-N19-focus-step-bound-at-import", runs=run(F + "test_t_cert_279_cameras_that_failed_earlier"),
                    timeout=120, edits=[
                        dict(file=SESSION, line=line_of(session, "        from skellycam.core.certify import focus  # a top import would be a cycle"),
                             old="from skellycam.core.certify import focus",
                             new="from skellycam.core.certify.focus import focus_step"),
                        dict(file=SESSION, line=line_of(session, "            await focus.focus_step(self)  # 5.4.1: inside the window of `live-at-close`; its message comes after the step"),
                             old="focus.focus_step(self)", new="focus_step(self)")]),
        "N1": one("N1-no-catch-of-a-refused-autofocus-begin", FOCUS, focus, "        except Stopped:",
                  "except ZeroDivisionError:", [ST + "test_t_cert_276_a_stop_cause_while_the_write_is_held[cancel]"],
                  old="except Stopped:"),
        "N2": one("N2-stopped-of-opencv-rate", FOCUS, focus,
                  "from skellycam.core.certify.session import NO_WATCH, Stopped, row",
                  "from skellycam.core.certify.session import NO_WATCH, row\nfrom skellycam.core.certify.opencv_rate import Stopped",
                  [ST + "test_t_cert_276_a_stop_cause_while_the_write_is_held[cancel]"]),
        "N4": one("N4-no-windowed-add", FOCUS, focus, "    session.windowed.add(label)", "pass",
                  [FA + "test_t_cert_275_b_the_write_does_not_end"]),
        "N7": one("N7-no-applies-append", FOCUS, focus, "        session.applies.append(task)", "pass",
                  [FA + "test_t_cert_275_b_the_write_does_not_end"]),
        "N8": one("N8-apply-true-at-the-limit", FOCUS, focus, "        return False", "return True",
                  [FA + "test_t_cert_275_b_the_write_does_not_end"]),
        "N20": dict(id="post-N20-focus-close-before-the-release-loop",
                    runs=run(FA + "test_t_cert_275_a_and_f_the_product_gives_up_on_the_write[a]"), timeout=120, edits=[
                        dict(file=SESSION, line=line_of(session, "        focus.focus_close(self, group)"),
                             old="focus.focus_close(self, group)", new="pass"),
                        dict(file=SESSION, line=line_of(session, "        for unit in self.touched:  # also a camera that left the group before the take: its last dict is here"),
                             old="for unit in self.touched:",
                             new="focus.focus_close(self, group)\n        for unit in self.touched:")]),
    }


def write(name, mutants):
    (out / name).write_text(json.dumps(mutants, indent=1), encoding="utf-8")
    for m in mutants:
        print(name, m["id"], m.get("line") or [e["line"] for e in m["edits"]], m["runs"][0][0].split("::")[-1])


if batch == "pre-predicted":
    pred = make("pre", PREDICTED, "")
    write("pre-shared.json", [m for m in pred if not m["id"].startswith(ALONE)])
    write("pre-excl.json", [m for m in pred if m["id"].startswith(ALONE)])
elif batch in ("gap-pre", "gap-post"):
    write(f"{batch}.json", gaps(batch[4:]))
elif batch == "post":
    pred = make("post", [x for x in PREDICTED if x != "N6"], "post-")
    alone = [m for m in pred if m["id"].startswith(tuple("post-" + a for a in ALONE))]
    extra = extras()
    write("post-shared.json", gaps("post") + [m for m in pred if m not in alone]
          + [extra[k] for k in ("N3", "N14", "N16", "N18", "N19")])
    write("post-excl.json", alone + [extra[k] for k in ("N1", "N2", "N4", "N7", "N8", "N20")])
elif batch == "new-gaps":
    extra = extras()
    tests = {"N3": "test_t_cert_400_a_refused_begin_of_the_write_makes_no_write",
             "N18": "test_t_cert_401_each_step_scans_the_other_cameras",
             "N20": "test_t_cert_402_a_camera_that_hung_at_the_write_is_wedged_not_not_restored"}
    write("new-gaps.json", [extra[k] | dict(id=extra[k]["id"] + "-new", runs=run(f"{STEP}::{t}"))
                            for k, t in tests.items()])
else:
    sys.exit(f"unknown batch {batch}")
