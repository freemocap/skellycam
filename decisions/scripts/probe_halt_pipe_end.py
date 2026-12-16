"""The evidence of the halt pipe of ADR-BE76. No camera. Run: uv run python probe_halt_pipe_end.py

A spawn child holds the read end of a one-way pipe, as the OpenCV probe child does. It prints what `poll()` of that
end gives at the start, after the parent sends `None`, and after the parent closes its end with no send, and what
a `recv()` then gives.
"""

import multiprocessing
import sys


def child(halt, out, case):
    out.send(("start", halt.poll(0)))
    out.send(("ready", None))
    for _ in range(50):
        try:
            if halt.poll(0.1):
                try:
                    then = f"recv {halt.recv()!r}"
                except (OSError, EOFError) as error:
                    then = f"recv {type(error).__name__}"
                out.send((case, "poll true", then))
                return
        except (OSError, EOFError) as error:
            out.send((case, type(error).__name__))
            return
    out.send((case, "no halt in 5 s"))


def main():
    context = multiprocessing.get_context("spawn")
    for case in ("send", "close"):
        halt, halt_sender = context.Pipe(duplex=False)
        result, out = context.Pipe(duplex=False)
        process = context.Process(target=child, args=(halt, out, case))
        process.start()
        halt.close()
        out.close()
        start, ready = result.recv(), result.recv()
        if case == "send":
            halt_sender.send(None)
        halt_sender.close()
        print(sys.version.split()[0], start, ready[0], result.recv(), flush=True)
        process.join(10)


if __name__ == "__main__":
    main()
