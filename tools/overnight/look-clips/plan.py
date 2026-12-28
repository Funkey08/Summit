#!/usr/bin/env python3
"""Track M slot 2 (c4): per look/peak/hour pick a seamless clip spec from layers.json.
usage: python3 plan.py <look> <hour> <peak,peak,...>   -> prints look:peak:hour:spec:kind per line
kind = loop (80 x 90 ms real-time, every non-drift period divides 7.2 s and drifts are slow enough)
     | timelapse (80 frames over the whole loop)
"""
import json, sys, os
WT = "/Users/fmava/Code/summit-night/2026-12-28-M-2"


def periods(look, peak, hour):
    p = f"{WT}/assets/looks/{look}/{peak}/layers.json"
    if not os.path.exists(p):
        return None
    d = json.load(open(p))
    key = f"h{int(hour):02d}.00"
    ph = d["phases"].get(key)
    if ph is None:
        return None
    out = []
    for s in ph.get("sprites", []):
        m = s.get("motion", {})
        out.append((m.get("type"), float(m.get("period", 0) or 0), s.get("name")))
    return ph.get("loop"), out


def spec(look, peak, hour):
    r = periods(look, peak, hour)
    if r is None:
        return None
    loop, ps = r
    # c5: a drift whose period does not divide 7.2 s also breaks a 7.2 s loop (c4 Rucu Pichincha noon: the cloud
    # moved on, seam 1862 vs max 480), so it forces a time-lapse too. Real-time loops use the span form
    # 80,11.111,0,7.2 (t = i * 0.09 s exactly, same frames as live 90 ms capture without clock jitter: c3/c4 near-miss
    # seams like Grouse 1026 vs 993 came from live timing).
    bad = [(t, p, n) for t, p, n in ps if p and abs(7.2 / p - round(7.2 / p)) > 1e-6]
    # c5: start half a loop in: the clip still covers exactly one loop; at start 0 the seam step often landed on the
    # loop's busiest step and failed by a few px (Grouse 452, Hallasan 5048), while the same step inside the clip is ordinary
    if not bad:
        return "80,11.111111111111,3.6,7.2", "loop", bad
    return f"80,11.111111111111,{loop / 2:g},{loop:g}", "timelapse", bad


if __name__ == "__main__":
    look, hour, peaks = sys.argv[1], sys.argv[2], sys.argv[3].split(",")
    for p in peaks:
        s = spec(look, p, hour)
        if s is None:
            print(f"# {look} {p} h{hour}: no layers phase", file=sys.stderr)
            continue
        print(f"{look}:{p}:{hour}:{s[0]}:{s[1]}")
        if s[2]:
            print(f"#   {p} h{hour} non-7.2 periods: {s[2]}", file=sys.stderr)
