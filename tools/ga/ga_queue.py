"""Shared peak queue for the Golden Age rebuild slots (lock-protected JSON claims).

usage:
  uv run -q python tools/ga/ga_queue.py show
  uv run -q python tools/ga/ga_queue.py claim <slot>              -> the slot's current peak, else the next open one, else NONE
  uv run -q python tools/ga/ga_queue.py set <peak> <status> [note]  (status: open | claimed | done | parked)
Queue file: <run dir>/tracks/G/queue.json (run dir: env GA_NIGHT, else ~/overnight-runs/summit/current-run.txt).
A slot never holds two peaks: claim returns the one it holds until it is set done.
"""
import datetime
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from runpaths import night  # noqa: E402

Q = os.path.join(night(), "tracks", "G", "queue.json")
LOCK = Q + ".lock"


def now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def locked(fn):
    for _ in range(600):
        try:
            os.mkdir(LOCK)
            break
        except FileExistsError:
            if time.time() - os.path.getmtime(LOCK) > 120:   # stale lock
                try:
                    os.rmdir(LOCK)
                except OSError:
                    pass
                continue
            time.sleep(0.5)
    try:
        q = json.load(open(Q))
        out = fn(q)
        tmp = Q + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(q, fh, indent=1)
        os.replace(tmp, Q)
        return out
    finally:
        os.rmdir(LOCK)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "show":
        for e in json.load(open(Q))["peaks"]:
            print(f'{e["peak"]:18s} {e["status"]:8s} {e.get("slot") or "":4s} {e.get("note") or ""}')
        return
    if cmd == "claim" and len(sys.argv) == 3:
        slot = sys.argv[2]

        def claim(q):
            for e in q["peaks"]:
                if e["status"] == "claimed" and e.get("slot") == slot:
                    return e["peak"]
            for e in q["peaks"]:
                if e["status"] == "open":
                    e.update(status="claimed", slot=slot, claimed_at=now())
                    return e["peak"]
            return "NONE"
        print(locked(claim))
        return
    if cmd == "set" and len(sys.argv) >= 4:
        peak, status = sys.argv[2], sys.argv[3]
        note = " ".join(sys.argv[4:]) or None

        def setit(q):
            for e in q["peaks"]:
                if e["peak"] == peak:
                    e["status"] = status
                    if note:
                        e["note"] = note
                    e[status + "_at"] = now()
                    return "ok"
            return "no such peak"
        print(locked(setit))
        return
    sys.exit(__doc__)


if __name__ == "__main__":
    main()
