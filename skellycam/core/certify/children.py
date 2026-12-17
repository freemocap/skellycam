"""The targets of the child processes of a certify run that can hold a camera (specs/certify.md 9.3.1, ADR-BRH4).

A console Ctrl-C (or Ctrl-Break) reaches each process of the console. Only the caller decides a stop, through the
`cancel` of the contract (rule 6). Thus each target ignores `SIGINT` and, on Windows, `SIGBREAK` as its first
statement (rule 1). This module imports only the standard library at its top, and the arguments of each child are
plain data and the source factory (rule 7.1): the start window before the first statement stays short. The work
of each child is in `session_host.py`, `phase_g.py` or `opencv_block.py`, which the target imports after the ignore.
"""

import signal


def _ignore_ctrl_c() -> None:
    signal.signal(signal.SIGINT, signal.SIG_IGN)
    if hasattr(signal, "SIGBREAK"):  # Windows: Ctrl-Break reaches each process of the group too
        signal.signal(signal.SIGBREAK, signal.SIG_IGN)


def _session_child(events, acks, units, work, level, unix, source_factory) -> None:
    """The session child (2.1): `units` is a tuple of plain dicts (`session_host.plain_unit`)."""
    _ignore_ctrl_c()
    from skellycam.core.certify import session_host
    session_host.session_in_child(events, acks, units, work, level, unix, source_factory)


def _recheck_child(source_factory, camera_id, index, base, before, sender) -> None:
    """The phase G child of one camera (8.3): `ready` before the first call of the source factory (rule 7.2), then
    the state, or `replug` when the open or a control call fails."""
    _ignore_ctrl_c()
    sender.send("ready")
    try:
        from skellycam.core.certify import phase_g
        sender.send(phase_g.recheck_in_child(source_factory, camera_id, index, base, before))
    except BaseException:
        sender.send("replug")


def _opencv_child(factory, camera_id, index, base, kind, backend, sender, halt) -> None:
    """The probe child of one camera of the OpenCV block (10.8). `halt`: the read end of the halt pipe (9.3)."""
    _ignore_ctrl_c()
    from skellycam.core.certify import opencv_block
    opencv_block.opencv_in_child(factory, camera_id, index, base, kind, backend, sender, halt)
