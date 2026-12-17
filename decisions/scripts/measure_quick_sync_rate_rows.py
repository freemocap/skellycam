"""ADR-E30T evidence: the real Quick Sync rate rows through run._quick_sync_rate of certify; no camera, no file.

Run: uv run python decisions/scripts/measure_quick_sync_rate_rows.py
"""
import json
import time

from skellycam.core.certify import catalog, run

if __name__ == "__main__":
    rows = {name: None for name in catalog.QUICK_SYNC_RATE}
    t0 = time.monotonic()
    stop = run._quick_sync_rate(rows, run._Stops(None, None))
    print(json.dumps(dict(stop=stop, seconds=round(time.monotonic() - t0, 1), rows=rows), indent=1))
