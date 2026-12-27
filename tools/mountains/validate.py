"""Check every shipped mountain file against docs/mountain-schema.md.

    cd tools/mountains && python3 validate.py          # stdlib only, no numpy needed
    python3 validate.py path/to/one.json ...           # just some files

Exits non-zero (and lists every problem) when any invariant or layout target
fails. The summit-height rule for real peaks is checked against
build_report.json, which build.py writes next to this file.
"""
import json
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
DATA = os.path.join(ROOT, "extension", "data")
REPORT = os.path.join(HERE, "build_report.json")
REPORT_DIR = os.path.join(HERE, "reports")
# Product rules shared with build.py (peaks/__init__.py is stdlib-only).
sys.path.insert(0, HERE)
from peaks import BIOMES, DURATIONS, REGIONS  # noqa: E402

SOURCES = {"OpenStreetMap", "waypoints"}
N = 401
W, H = 1600, 900


def finite(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


class Checker:
    def __init__(self, label):
        self.label = label
        self.errors = []

    def check(self, cond, msg):
        if not cond:
            self.errors.append(msg)
        return cond


def validate_mountain(m, fname=None, report=None):
    c = Checker(fname or m.get("id", "?"))
    ck = c.check
    ck(m.get("schema") == 1, "schema must be 1")
    mid = m.get("id")
    ck(isinstance(mid, str) and re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", mid or "") is not None, "id must be kebab-case")
    if fname:
        ck(os.path.basename(fname) == f"{mid}.json", f"file name must be {mid}.json")
    for k in ("name", "country"):
        ck(isinstance(m.get(k), str) and m[k], f"{k} must be a non-empty string")
    ck(isinstance(m.get("countryCode"), str) and re.fullmatch(r"[A-Z]{2}", m["countryCode"]) is not None,
       "countryCode must be an ISO 3166-1 alpha-2 code")
    # a fictional peak (drawn by hand, no elevation data: Death Mountain) says so with "fictional": true,
    # lives in region "Fictional" and has no survey to check its summit against
    fictional = m.get("fictional") is True
    ck(m.get("region") in (REGIONS + ("Fictional",) if fictional else REGIONS), f"region {m.get('region')!r} not allowed")
    if fictional:
        ck(isinstance(m.get("source"), str) and m["source"], "a fictional peak must say what it was drawn from (source)")
    ck(m.get("biome") in BIOMES, f"biome {m.get('biome')!r} not allowed")
    ck(m.get("custom") is False, "custom must be false for shipped peaks")
    ck(finite(m.get("lat")) and -90 <= m["lat"] <= 90, "lat out of range")
    ck(finite(m.get("lon")) and -180 <= m["lon"] <= 180, "lon out of range")
    ck(finite(m.get("elevation")) and m["elevation"] > 0, "elevation must be positive")
    ck(m.get("minutes") in DURATIONS, f"minutes must be one of {DURATIONS}")

    v = m.get("view") or {}
    ck(isinstance(v.get("name"), str) and v["name"], "view.name missing")
    for k in ("lat", "lon", "elevation", "distanceKm"):
        ck(finite(v.get(k)), f"view.{k} must be a finite number")

    p = m.get("projection") or {}
    for k in ("azimuth", "fov", "pxPerDegX", "pxPerDegY", "horizonY"):
        ck(finite(p.get(k)), f"projection.{k} must be a finite number")
    if all(finite(p.get(k)) for k in ("fov", "pxPerDegX", "pxPerDegY", "horizonY")):
        ck(abs(p["pxPerDegX"] - W / p["fov"]) < 0.02, "projection.pxPerDegX must equal 1600 / fov")
        ex = p["pxPerDegY"] / p["pxPerDegX"]
        ck(1.0 - 1e-6 <= ex <= 2.2 + 1e-6, f"vertical exaggeration {ex:.2f} outside 1.0..2.2")
        ck(600 <= p["horizonY"] <= 700, f"horizonY {p['horizonY']} outside 600..700")

    layers = m.get("layers")
    ok_layers = ck(isinstance(layers, list) and 3 <= len(layers) <= 5, "layers must hold 3 to 5 entries")
    if ok_layers:
        for i, L in enumerate(layers):
            r = L.get("ridge")
            if ck(isinstance(r, list) and len(r) == N, f"layers[{i}].ridge must have exactly {N} entries"):
                ck(all(finite(y) for y in r), f"layers[{i}].ridge has non-finite values")
                ck(all(-1e-6 <= y <= H + 1e-6 for y in r if finite(y)), f"layers[{i}].ridge leaves the 0..900 frame")
            km = L.get("km")
            ck(isinstance(km, list) and len(km) == 2 and all(finite(k) for k in km) and km[0] < km[1],
               f"layers[{i}].km must be [near, far] km")
        kms = [L.get("km") for L in layers]
        if all(isinstance(k, list) and len(k) == 2 for k in kms):
            ck(all(kms[i][0] >= kms[i + 1][1] - 1e-9 for i in range(len(kms) - 1)), "layers must run far to near")
    pl = m.get("peakLayer")
    ok_pl = ck(isinstance(pl, int) and ok_layers and 0 <= pl < len(layers), "peakLayer must index layers")

    s = m.get("summit") or {}
    ok_s = ck(finite(s.get("x")) and finite(s.get("y")), "summit.x / summit.y must be finite")
    if ok_s:
        ck(560 <= s["x"] <= 1040, f"summit.x {s['x']} outside the 560..1040 layout target")
        ck(230 <= s["y"] <= 320, f"summit.y {s['y']} outside the 230..320 layout target")
    if ok_s and ok_pl and all(finite(y) for y in layers[pl]["ridge"]):
        ck(abs(min(layers[pl]["ridge"]) - s["y"]) <= 20,
           f"peak layer ridge minimum {min(layers[pl]['ridge']):.1f} is more than 20 units from summit.y {s['y']}")
    if ok_layers and all(isinstance(L.get("ridge"), list) and len(L["ridge"]) == N for L in layers):
        near = layers[-1]["ridge"]
        # the nearest layer's fill must reach the bottom edge across the whole width (the renderer
        # closes every ridge to y = 900), and every column must hold terrain: no sky at the bottom
        ck(all(y <= H for y in near), "nearest layer must reach the bottom edge (ridge <= 900)")
        ck(any(y < H - 1 for y in near), "nearest layer never enters the frame")
        cover = [min(L["ridge"][i] for L in layers) for i in range(N)]
        ck(all(y < H for y in cover), "some column has no terrain at all (sky would show at the bottom)")

    snow = m.get("snow")
    if snow is not None:
        lo = snow.get("lower") if isinstance(snow, dict) else None
        if ck(isinstance(lo, list) and len(lo) == N, f"snow.lower must have exactly {N} entries"):
            ck(all(y is None or finite(y) for y in lo), "snow.lower entries must be null or finite")
            if ok_pl:
                ridge = layers[pl]["ridge"]
                ck(all(y is None or y >= ridge[i] - 0.5 for i, y in enumerate(lo)),
                   "snow.lower must sit at or below the peak ridge")
    water = m.get("water")
    if water is not None:
        ck(isinstance(water, dict) and finite(water.get("y")) and 0 < water["y"] < H, "water.y must be inside the frame")

    t = m.get("trail") or {}
    ck(isinstance(t.get("name"), str) and t["name"], "trail.name missing")
    ck(t.get("source") in SOURCES, f"trail.source {t.get('source')!r} must be OpenStreetMap or waypoints")
    pts = t.get("points")
    ok_pts = ck(isinstance(pts, list) and 120 <= len(pts) <= 400, "trail must have 120 to 400 points")
    if ok_pts:
        good = all(isinstance(q, list) and len(q) == 5 and all(finite(x) for x in q) and q[3] in (0, 1) for q in pts)
        ok_pts = ck(good, "every trail point must be [x, y, elevation, visible 0|1, t], all finite")
    if ok_pts:
        ts = [q[4] for q in pts]
        ck(ts[0] == 0, "trail t must start at 0")
        ck(ts[-1] == 1, "trail t must end at 1")
        ck(all(b >= a for a, b in zip(ts, ts[1:])), "trail t must never decrease")
        if ok_s:
            d = math.hypot(pts[-1][0] - s["x"], pts[-1][1] - s["y"])
            ck(d <= 25, f"last trail point is {d:.1f} units from the summit (max 25)")
        if finite(m.get("elevation")):
            ck(abs(pts[-1][2] - m["elevation"]) <= 0.015 * m["elevation"], "trail must end within 1.5 % of elevation")
    camps = t.get("camps")
    ok_c = ck(isinstance(camps, list) and len(camps) >= 1, "trail.camps must list at least the trailhead")
    if ok_c:
        ck(all(isinstance(cp.get("name"), str) and finite(cp.get("elevation")) and finite(cp.get("t")) for cp in camps),
           "every camp needs name, elevation and t")
        ck(camps[0].get("t") == 0, "first camp must have t = 0")
        cts = [cp.get("t", 0) for cp in camps]
        ck(all(0 <= x <= 1 for x in cts) and all(b >= a for a, b in zip(cts, cts[1:])),
           "camp t values must be in 0..1 and non-decreasing")
        if ok_pts and finite(camps[0].get("elevation")):
            e0, c0 = pts[0][2], camps[0]["elevation"]
            ck(abs(e0 - c0) <= max(60.0, 0.05 * c0),
               f"trail starts at {e0} m, too far from the first camp's {c0} m")
    clock = t.get("clock")
    if ck(isinstance(clock, list) and len(clock) >= 2 and all(isinstance(k, list) and len(k) == 2 and
                                                                all(finite(x) for x in k) for k in clock),
          "trail.clock must be a list of [t, hour] pairs"):
        ck(clock[0][0] == 0 and clock[-1][0] == 1, "clock must start at t = 0 and end at t = 1")
        ck(all(b[0] >= a[0] for a, b in zip(clock, clock[1:])), "clock t must be non-decreasing")
        ck(all(b[1] >= a[1] for a, b in zip(clock, clock[1:])), "clock hours must be non-decreasing")
        ck(clock[0][1] >= 0, "clock hours must be non-negative")
    date = t.get("date")
    ok_date = isinstance(date, str) and re.fullmatch(r"(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])", date) is not None
    ck(ok_date, "trail.date must be MM-DD")
    ck(isinstance(m.get("attribution"), list) and len(m["attribution"]) > 0, "attribution must list the data sources")

    # real peaks: summit height in the data within 1.5 % of the surveyed height, or a recorded correction
    if report is not None and mid in report:
        r = report[mid]
        raw_ok = abs(r["summit_raw"] - m["elevation"]) <= 0.015 * m["elevation"]
        ck(raw_ok or r.get("lift"), f"summit in data {r['summit_raw']:.0f} m vs {m['elevation']} m and no correction recorded")
        ck(abs(r["summit_data"] - m["elevation"]) <= 0.015 * m["elevation"],
           f"corrected summit {r['summit_data']:.0f} m still more than 1.5 % from {m['elevation']} m")
    elif report is not None and not fictional:
        c.errors.append("no report in tools/mountains/reports/ (summit height check)")
    return c.errors


def validate_catalog(cat, mountains):
    errs = []
    if cat.get("schema") != 1:
        errs.append("catalog schema must be 1")
    entries = cat.get("mountains")
    if not isinstance(entries, list) or not entries:
        return errs + ["catalog.mountains must be a non-empty list"]
    keys = ("id", "name", "country", "countryCode", "region", "lat", "lon", "elevation", "minutes", "trail", "startElevation",
            "biome", "view", "clockStart", "clockEnd")
    ids = [e.get("id") for e in entries]
    if len(set(ids)) != len(ids):
        errs.append("catalog ids must be unique")
    for e in entries:
        pid = e.get("id")
        missing = [k for k in keys if k not in e]
        if missing:
            errs.append(f"catalog {pid}: missing {', '.join(missing)}")
        m = mountains.get(pid)
        if m is None:
            errs.append(f"catalog {pid}: no mountains/{pid}.json")
            continue
        same = {"name": m["name"], "country": m["country"], "countryCode": m["countryCode"], "region": m["region"], "lat": m["lat"], "lon": m["lon"],
                "elevation": m["elevation"], "minutes": m["minutes"], "trail": m["trail"]["name"],
                "biome": m["biome"], "view": m["view"]["name"], "clockStart": m["trail"]["clock"][0][1],
                "clockEnd": m["trail"]["clock"][-1][1]}
        for k, val in same.items():
            if e.get(k) != val:
                errs.append(f"catalog {pid}: {k} {e.get(k)!r} differs from the mountain file ({val!r})")
        if finite(e.get("startElevation")):
            c0 = m["trail"]["camps"][0]["elevation"]
            if abs(e["startElevation"] - c0) > 1:
                errs.append(f"catalog {pid}: startElevation {e['startElevation']} differs from the first camp {c0}")
    for pid in mountains:
        if pid not in ids:
            errs.append(f"mountains/{pid}.json is not listed in catalog.json")
    return errs


def main():
    files = sys.argv[1:]
    report = None
    if os.path.isdir(REPORT_DIR):
        report = {}
        for name in os.listdir(REPORT_DIR):
            if name.endswith(".json"):
                with open(os.path.join(REPORT_DIR, name), encoding="utf-8") as f:
                    r = json.load(f)
                report[r["id"]] = r
    else:
        print("note: tools/mountains/reports/ not found; skipping the summit-height check")
    if not files:
        mdir = os.path.join(DATA, "mountains")
        files = sorted(os.path.join(mdir, f) for f in os.listdir(mdir) if f.endswith(".json"))
    bad = 0
    mountains = {}
    for path in files:
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        mountains[m.get("id")] = m
        errs = validate_mountain(m, path, report)
        kb = os.path.getsize(path) / 1024
        if kb > 80:
            errs.append(f"file is {kb:.0f} KB (keep under about 80 KB)")
        status = "ok" if not errs else "FAIL"
        print(f"{status:4s} {os.path.relpath(path, ROOT)} ({kb:.1f} KB)")
        for e in errs:
            print(f"     - {e}")
        bad += bool(errs)
    if len(sys.argv) == 1:
        cpath = os.path.join(DATA, "catalog.json")
        if not os.path.exists(cpath):
            print("FAIL extension/data/catalog.json missing")
            bad += 1
        else:
            with open(cpath, encoding="utf-8") as f:
                errs = validate_catalog(json.load(f), mountains)
            print(f"{'ok' if not errs else 'FAIL':4s} extension/data/catalog.json")
            for e in errs:
                print(f"     - {e}")
            bad += bool(errs)
    if bad:
        print(f"\n{bad} file(s) failed validation")
        sys.exit(1)
    print("\nall files valid")


if __name__ == "__main__":
    main()
