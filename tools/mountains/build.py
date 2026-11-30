"""Build Summit's real-mountain data: extension/data/mountains/<id>.json and catalog.json.

    cd tools/mountains
    uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python build.py
    uv run ... python build.py fuji matterhorn        # just some peaks (catalog keeps the others)

Every peak is a config in PEAKS (peaks.py): viewpoint, frame, distance bands,
elevation sources, snow, water, route legs, camps and in-game clock. The
output follows docs/mountain-schema.md exactly; validate.py checks it.

Clock hours in the output are local apparent solar time, because the
renderer's sun model (extension/lib/sky.js) reads them that way. Clock entries
in the configs are civil (wall-clock) times from route descriptions and are
converted with the time-zone offset, the longitude and the equation of time.
"""
import argparse
import datetime
import json
import math
import os
import re
import sys
import time

import numpy as np

import dem as demmod
import fetch
import scene
import sun
import trail
from geo import destination, elevation_angle, inverse, local_xy
from peaks import ATTRIBUTION, BIOMES, BROKEN, DURATIONS, PEAKS, REGIONS

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
OUT_DIR = os.path.join(ROOT, "extension", "data", "mountains")
CATALOG = os.path.join(ROOT, "extension", "data", "catalog.json")
REPORT_JSON = os.path.join(HERE, "build_report.json")
REPORT_MD = os.path.join(HERE, "build_report.md")
REPORT_DIR = os.path.join(HERE, "reports")      # one report per peak, merged by --index

MAX_POINTS = 380
LIFT_MIN_M = 8.0            # summits further than this from the surveyed height get a lift


def log(*a):
    print(*a, flush=True)


# --------------------------------------------------------------------------
# small helpers


def r1(v):
    return float(round(float(v), 1))


def fan_bbox(view, az_c, fov, dmax, extra=()):
    """Lat/lon box around the ray fan (plus extra points), padded."""
    az = np.linspace(az_c - fov / 2 - 2, az_c + fov / 2 + 2, 60)
    lats, lons = [view["lat"]], [view["lon"]]
    for dd in (dmax * 0.25, dmax * 0.5, dmax):
        la, lo = destination(view["lat"], view["lon"], az, dd)
        lats += list(la)
        lons += list(lo)
    for p in extra:
        lats.append(p[0])
        lons.append(p[1])
    pad = 0.01
    return (min(lats) - pad, min(lons) - pad / math.cos(math.radians(view["lat"])),
            max(lats) + pad, max(lons) + pad / math.cos(math.radians(view["lat"])))


def find_summit(dem, lat, lon, radius=180.0, step=4.0):
    """Highest DEM point within `radius` metres of (lat, lon)."""
    n = int(radius / step)
    g = np.arange(-n, n + 1) * step
    X, Y = np.meshgrid(g, g)
    m = X * X + Y * Y <= radius * radius
    dlat = Y[m] / 111195.0
    dlon = X[m] / (111195.0 * math.cos(math.radians(lat)))
    la, lo = lat + dlat, lon + dlon
    h = dem(la, lo)
    i = int(np.argmax(h))
    return float(la[i]), float(lo[i]), float(h[i])


def civil_to_solar(hour, lon, tz, mmdd):
    """Wall-clock hour -> local apparent solar hour (equation of time included)."""
    n = sun.day_of_year(mmdd)
    b = math.radians(360.0 / 365.0 * (n - 81))
    eot_min = 9.87 * math.sin(2 * b) - 7.53 * math.cos(b) - 1.5 * math.sin(b)
    return hour - tz + lon / 15.0 + eot_min / 60.0


def rdp(points, eps):
    """Ramer-Douglas-Peucker on an (n, k) array; returns kept indices."""
    n = len(points)
    keep = np.zeros(n, dtype=bool)
    keep[0] = keep[-1] = True
    stack = [(0, n - 1)]
    while stack:
        a, b = stack.pop()
        if b - a < 2:
            continue
        pa, pb = points[a], points[b]
        seg = pb - pa
        L2 = float(seg @ seg)
        mid = points[a + 1:b]
        if L2 == 0:
            dist = np.linalg.norm(mid - pa, axis=1)
        else:
            t = np.clip((mid - pa) @ seg / L2, 0, 1)
            dist = np.linalg.norm(mid - (pa + t[:, None] * seg), axis=1)
        k = int(np.argmax(dist))
        if dist[k] > eps:
            keep[a + 1 + k] = True
            stack.append((a, a + 1 + k))
            stack.append((a + 1 + k, b))
    return np.nonzero(keep)[0]


def clean_runs(vis, min_len):
    """Flip visibility runs shorter than min_len samples to their neighbours' value."""
    v = vis.copy()
    for _ in range(3):
        runs = []
        s = 0
        for i in range(1, len(v) + 1):
            if i == len(v) or v[i] != v[s]:
                runs.append((s, i))
                s = i
        changed = False
        for k, (a, b) in enumerate(runs):
            if b - a < min_len and 0 < k < len(runs) - 1:
                v[a:b] = 1 - v[a]
                changed = True
        if not changed:
            break
    return v


def read_gpx(path):
    txt = open(path, encoding="utf-8").read()
    pts = re.findall(r'<trkpt[^>]*lat="([-\d.]+)"[^>]*lon="([-\d.]+)"[^>]*>(?:\s*<ele>([-\d.]+)</ele>)?', txt)
    lat = np.array([float(p[0]) for p in pts])
    lon = np.array([float(p[1]) for p in pts])
    ele = np.array([float(p[2]) if p[2] else np.nan for p in pts])
    return lat, lon, ele


# --------------------------------------------------------------------------
# route


def build_trail_geometry(cfg, places):
    """Concatenate the route legs into one polyline. Returns lat, lon, kinds, notes."""
    legs = cfg["legs"]
    osm = None
    if any(k == "osm" for k, _ in legs):
        osm = trail.fetch_area(cfg["route_bbox"])
    lat_all, lon_all, kinds_all, notes = [], [], [], []
    for kind, spec in legs:
        if kind in ("osm", "line"):
            la, lo, nt, kd = trail.build_route([(kind, spec)], places, osm=osm, prefer=cfg.get("prefer"),
                                               avoid=cfg.get("avoid"), snap_tol=cfg.get("snap_tol", 250.0), log=log)
            notes += nt
        elif kind == "gpx":
            path = fetch.cache_path("gpx", os.path.basename(spec["url"]))
            fetch.download(spec["url"], path)
            gla, glo, gele = read_gpx(path)
            # ascent only: from the point nearest `from` (searched before the highest point, so a
            # round-trip track never matches its descent) to the highest point (or nearest `to`)
            imax = int(np.nanargmax(gele))
            _, d0 = inverse(gla[:imax + 1], glo[:imax + 1], *places_pt(spec["from"], places))
            i0 = int(np.argmin(d0))
            if "to" in spec:
                _, d1 = inverse(gla[i0:imax + 1], glo[i0:imax + 1], *places_pt(spec["to"], places))
                i1 = i0 + int(np.argmin(d1))
            else:
                i1 = imax
            la, lo = gla[i0:i1 + 1], glo[i0:i1 + 1]
            # thin GPS jitter: keep points at least 8 m apart
            keep = [0]
            for i in range(1, len(la)):
                _, dd = inverse(la[keep[-1]], lo[keep[-1]], la[i], lo[i])
                if dd >= 8.0:
                    keep.append(i)
            la, lo = la[keep], lo[keep]
            kd = ["gpx"] * len(la)
            notes.append(f"GPX {os.path.basename(path)} points {i0}..{i1} ({len(la)} kept)")
        else:
            raise ValueError(kind)
        la, lo = list(la), list(lo)
        if lat_all:
            _, gap = inverse(lat_all[-1], lon_all[-1], la[0], lo[0])
            if gap < 1:
                la, lo, kd = la[1:], lo[1:], kd[1:]
            elif gap > 300:
                log(f"    warning: {gap:.0f} m gap between route legs")
        lat_all += la
        lon_all += lo
        kinds_all += list(kd)
    return np.array(lat_all), np.array(lon_all), kinds_all, notes


def places_pt(p, places):
    if isinstance(p, str):
        return places[p][0], places[p][1]
    return p[0], p[1]


# --------------------------------------------------------------------------
# one peak


def build_peak(pid, cfg, out_dir=OUT_DIR):
    t_start = time.time()
    log(f"\n=== {pid}: {cfg['name']}")
    view = cfg["view"]
    fr = cfg["frame"]
    places = cfg.get("places", {})
    report = {"id": pid, "name": cfg["name"], "notes": []}

    # 1. geometry needed for the DEM extent
    az_s0, d_s0 = inverse(view["lat"], view["lon"], cfg["lat"], cfg["lon"])
    az_s0, d_s0 = float(az_s0), float(d_s0)
    dmax = cfg["bands"][-1] * 1000.0
    rb = cfg["route_bbox"]
    bbox = fan_bbox(view, az_s0, fr["fov"] + 8, dmax, extra=[(rb[0], rb[1]), (rb[2], rb[3])])

    # 2. elevation model
    D = demmod.build(cfg["dem"], bbox, log=log)
    report["dem"] = [g.name for g in D.grids]

    # 3. summit check and correction
    s_lat, s_lon, s_h = find_summit(D, cfg["lat"], cfg["lon"], cfg.get("summit_search_m", 180.0))
    report["summit_raw"] = s_h
    report["summit_source"] = D.source_at(s_lat, s_lon)
    if report["summit_source"] == "sea level fill":
        sys.exit(f"{pid}: no elevation data covers the summit ({cfg['lat']}, {cfg['lon']}); "
                 "add a DEM source for this area instead of building a flat mountain")
    _, off = inverse(cfg["lat"], cfg["lon"], s_lat, s_lon)
    log(f"    summit in data: {s_h:.1f} m ({report['summit_source']}), surveyed {cfg['elevation']} m, "
        f"{float(off):.0f} m from the surveyed position")
    deficit = cfg["elevation"] - s_h
    report["lift"] = None
    if abs(deficit) > LIFT_MIN_M and cfg.get("lift", True):
        sigma = cfg.get("lift_sigma", 90.0)
        if cfg.get("lift_center") == "surveyed":
            # the data's summit is smeared or misplaced: raise the surveyed position itself
            c_lat, c_lon = cfg["lat"], cfg["lon"]
            deficit = cfg["elevation"] - float(D(np.array([c_lat]), np.array([c_lon]))[0])
        else:
            c_lat, c_lon = s_lat, s_lon
        lift = demmod.Lift(c_lat, c_lon, deficit, sigma)
        D.lifts.append(lift)
        for _ in range(6):                       # settle the lifted maximum on the surveyed height
            s_lat, s_lon, s_h = find_summit(D, c_lat, c_lon, 150.0, 3.0)
            if abs(cfg["elevation"] - s_h) < 1.0:
                break
            lift.amount += cfg["elevation"] - s_h
        deficit = lift.amount
        report["lift"] = {"amount": round(deficit, 1), "sigma_m": sigma}
        log(f"    summit lift {deficit:+.1f} m (sigma {sigma:.0f} m) -> {s_h:.1f} m")
    report["summit_data"] = s_h

    # 4. observer
    g0 = float(D(np.array([view["lat"]]), np.array([view["lon"]]))[0])
    water = cfg.get("water")
    if water is not None:
        level = water.get("level")
        if level is None:
            wp = water.get("probe") or (view["lat"], view["lon"])
            level = float(D(np.array([wp[0]]), np.array([wp[1]]))[0])
        water["level_used"] = level
        g0 = max(g0, level)
    ground = view.get("ground", g0)
    h0 = ground + view.get("eye", 2.0)
    report["view_ground"] = ground
    log(f"    observer ground {ground:.0f} m (DEM {g0:.0f} m), eye {h0:.0f} m")

    # 5. projection: summit at (summit_x, summit_y)
    az_s, d_s = inverse(view["lat"], view["lon"], s_lat, s_lon)
    az_s, d_s = float(az_s), float(d_s)
    a_s = float(elevation_angle(s_h, d_s, h0))
    fov = fr["fov"]
    ppx = scene.FRAME_W / fov
    ppy = (fr["horizon_y"] - fr["summit_y"]) / a_s
    az_c = az_s - (fr["summit_x"] - scene.FRAME_W / 2) / ppx
    proj = scene.Projection(az_c, fov, ppy, fr["horizon_y"])
    log(f"    summit {d_s / 1000:.2f} km at azimuth {az_s:.2f}, elevation angle {a_s:.2f} deg; "
        f"fov {fov}, exaggeration {proj.exaggeration:.2f}")
    if not 1.0 <= proj.exaggeration <= 2.2:
        log(f"    WARNING exaggeration {proj.exaggeration:.2f} outside 1.0..2.2")

    # 6. ray-cast
    bands_m = [b * 1000.0 for b in cfg["bands"]]
    pb = int(np.searchsorted(bands_m, d_s) - 1)
    snow_model = None
    if cfg.get("snow"):
        snow_model = scene.SnowModel(cfg["snow"], cfg["snow"].get("seed", 7), s_lat, s_lon)
    fine = cfg.get("fine")
    if fine is None:
        fine = (max(bands_m[pb], d_s - 4000), min(bands_m[pb + 1], d_s + 3000), cfg.get("fine_step", 8.0))
    rc = scene.raycast(D, view["lat"], view["lon"], h0, proj, bands_m,
                       step_min=cfg.get("step_min", 10.0), step_frac=cfg.get("step_frac", 0.0015), fine=fine,
                       soft=cfg.get("soft", 0.25), smooth_split=cfg.get("smooth_split", 41),
                       split_mode=cfg.get("split_mode", "global"), peak_band=pb,
                       snow=snow_model, slope_scale=cfg.get("slope_scale", 40.0),
                       snow_gap_px=cfg.get("snow_gap_px", 4.0), log=log)
    layers = []
    ridges_sub = []
    for b in range(len(bands_m) - 1):
        ysub = proj.y(rc["best"][b])
        ridges_sub.append(ysub)
        ridge = np.clip(scene.pool_ridge(ysub), 0.0, scene.FRAME_H)
        layers.append({"km": [cfg["bands"][b], cfg["bands"][b + 1]], "ridge": [r1(v) for v in ridge]})
    peak_ridge = np.array(layers[pb]["ridge"])
    # the schema orders layers FAR to NEAR (the renderer paints them in order)
    layers = layers[::-1]
    peak_layer_index = len(layers) - 1 - pb

    # 7. summit and snow
    sx = float(proj.x(az_s))
    sy = float(proj.y(a_s))
    snow = None
    if snow_model is not None:
        lower = scene.pool_snow(peak_ridge, rc["snow_low"], ridges_sub[pb],
                                min_depth=cfg.get("snow_min_depth", 1.5), smooth=cfg.get("snow_smooth", 2))
        lower = np.minimum(lower, scene.FRAME_H)
        if np.any(~np.isnan(lower)):
            snow = {"lower": [None if np.isnan(v) else r1(v) for v in lower]}
    report["snow_columns"] = 0 if snow is None else sum(v is not None for v in snow["lower"])

    # 8. water
    water_out = None
    if water is not None:
        probe_az = water.get("probe_az", az_s)
        Dw, angw = scene.water_line(D, view["lat"], view["lon"], h0, probe_az, water["level_used"],
                                    max_m=water.get("max_m", 30000.0), tol=water.get("tol", 1.5))
        wy = float(proj.y(angw)) + water.get("y_offset", 0.0)
        water_out = {"y": r1(wy)}
        report["water"] = f"{water.get('kind', 'lake')} at {water['level_used']:.0f} m, far shore {Dw / 1000:.2f} km"
        log(f"    water: level {water['level_used']:.1f} m, far shore {Dw:.0f} m -> y {wy:.1f}")

    # 9. trail
    lat, lon, kinds, notes = build_trail_geometry(cfg, places)
    report["route_notes"] = notes
    lat, lon, kinds = trail.densify(lat, lon, 10.0, kinds)
    # finish exactly on the data summit
    lat = np.append(lat, s_lat)
    lon = np.append(lon, s_lon)
    kinds.append(kinds[-1])
    h = D(lat, lon)
    h = scene.running_median(h, 5)
    h[-1] = cfg["elevation"]
    tx, ty, taz, td, tang = scene.project(view["lat"], view["lon"], h0, proj, lat, lon, h)
    vis = scene.visibility(D, view["lat"], view["lon"], h0, lat, lon, h)
    vis = clean_runs(vis, cfg.get("vis_min_run", 8))
    # 3D length -> t
    _, seg = inverse(lat[:-1], lon[:-1], lat[1:], lon[1:])
    seg3 = np.sqrt(seg ** 2 + np.diff(h) ** 2)
    cum = np.concatenate([[0.0], np.cumsum(seg3)])
    total = float(cum[-1])
    t = cum / total
    report["trail_km"] = total / 1000.0
    # simplify in screen space (+ elevation and t so neither is distorted), keep visibility changes
    feats = np.stack([tx, ty, (h - h.min()) / max(1.0, h.max() - h.min()) * 200.0, t * 400.0], axis=1)
    must = set([0, len(t) - 1])
    for i in range(1, len(vis)):
        if vis[i] != vis[i - 1]:
            must.add(i - 1)
            must.add(i)
    eps = 0.6
    while True:
        keep = set(rdp(feats, eps).tolist()) | must
        idx = np.array(sorted(keep))
        # no gap longer than 1.2 % of the trail, so the hiker never cuts a long corner in t
        extra = []
        for a, b in zip(idx[:-1], idx[1:]):
            n = int(math.ceil((t[b] - t[a]) / 0.012))
            for k in range(1, n):
                extra.append(int(np.searchsorted(t, t[a] + (t[b] - t[a]) * k / n)))
        idx = np.array(sorted(keep | set(extra)))
        if len(idx) <= MAX_POINTS or eps > 50:
            break
        eps *= 1.25
    if len(idx) < 120:
        # pad to the schema minimum with evenly spaced t samples
        add = np.searchsorted(t, np.linspace(0, 1, 140)[1:-1])
        idx = np.array(sorted(set(idx.tolist()) | set(add.tolist())))
    points = []
    for i in idx:
        points.append([r1(tx[i]), r1(ty[i]), int(round(float(h[i]))), int(vis[i]), round(float(t[i]), 5)])
    points[0][4] = 0.0
    points[-1] = [r1(sx), r1(sy), int(cfg["elevation"]), int(vis[-1]), 1.0]
    for k in range(1, len(points)):
        if points[k][4] < points[k - 1][4]:
            points[k][4] = points[k - 1][4]
    report["trail_points"] = len(points)
    report["visible_fraction"] = float(np.sum(seg3 * vis[1:]) / total)
    report["in_frame_fraction"] = float(np.sum(seg3 * ((tx[1:] >= 0) & (tx[1:] <= 1600) & (ty[1:] >= 0) & (ty[1:] <= 900))) / total)
    src_kinds = set(kinds)
    trail_source = "OpenStreetMap" if src_kinds == {"osm"} else "waypoints"
    report["trail_source"] = trail_source
    report["leg_kinds"] = sorted(src_kinds)
    osm_len = float(np.sum(seg3[[k == "osm" for k in kinds[1:]]]))
    report["osm_fraction"] = osm_len / total
    log(f"    trail {total / 1000:.1f} km, {len(points)} points, visible {report['visible_fraction'] * 100:.0f}%, "
        f"in frame {report['in_frame_fraction'] * 100:.0f}%, OSM {report['osm_fraction'] * 100:.0f}%")

    # 10. camps
    camps = []
    i_prev = 0
    for name, where, elev in cfg["camps"]:
        if where == "summit":
            i = len(lat) - 1
        elif isinstance(where, str) and where.startswith("@elev:"):
            target = float(where.split(":")[1])
            above = np.nonzero(h[i_prev:] >= target)[0]
            i = i_prev + int(above[0]) if len(above) else len(lat) - 1
            report["notes"].append(f"camp {name}: placed where the route first reaches {target:.0f} m")
        else:
            pla, plo = places_pt(where, places)
            _, dd = inverse(pla, plo, lat[i_prev:], lon[i_prev:])
            i = i_prev + int(np.argmin(dd))
            if float(dd.min()) > 400:
                log(f"    warning: camp {name} is {float(dd.min()):.0f} m from the route")
            report["notes"].append(f"camp {name}: {float(dd.min()):.0f} m from route")
        tt = 0.0 if not camps else round(float(t[i]), 4)
        e = elev if elev is not None else int(round(float(h[i]), -1))
        camps.append({"name": name, "elevation": int(e), "t": tt})
        i_prev = i
    camps[0]["t"] = 0.0
    camp_t = {c["name"]: c["t"] for c in camps}

    # 11. clock
    date = cfg["date"]
    clock = []
    for where, hour in cfg["clock"]:
        if isinstance(where, (int, float)):
            tt = float(where)
        elif isinstance(where, tuple):
            tt = camp_t[where[0]] + where[1]
        else:
            tt = camp_t[where]
        if isinstance(hour, str):
            hh = sun.resolve(hour, cfg["lat"], date)
        else:
            hh = civil_to_solar(hour, cfg["lon"], cfg["tz"], date)
        clock.append([round(min(1.0, tt), 4), round(hh, 2)])
    clock[0][0] = 0.0
    clock[-1][0] = 1.0

    # 12. assemble
    attribution = [ATTRIBUTION[k] for k in cfg["attribution"]]
    m = {
        "schema": 1,
        "id": pid,
        "name": cfg["name"],
    }
    if cfg.get("localName"):
        m["localName"] = cfg["localName"]
    m.update({
        "country": cfg["country"],
        "countryCode": cfg["country_code"],
        "region": cfg["region"],
        "lat": cfg["lat"],
        "lon": cfg["lon"],
        "elevation": cfg["elevation"],
        "minutes": cfg["minutes"],
        "biome": cfg["biome"],
        "custom": False,
        "view": {"name": view["name"], "lat": view["lat"], "lon": view["lon"],
                 "elevation": int(round(ground)), "distanceKm": round(d_s / 1000.0, 1)},
        "projection": proj.to_json(),
        "layers": layers,
        "peakLayer": peak_layer_index,
        "snow": snow,
        "water": water_out,
        "summit": {"x": r1(sx), "y": r1(sy)},
        "trail": {"name": cfg["trail_name"], "source": trail_source, "points": points,
                  "camps": camps, "clock": clock, "date": date},
        "attribution": attribution,
    })
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, pid + ".json")
    atomic_write(path, json.dumps(m, ensure_ascii=False, separators=(",", ":")))
    size = os.path.getsize(path)
    report.update({
        "file_kb": size / 1024.0,
        "summit_xy": [sx, sy],
        "peak_ridge_min": float(np.min(peak_ridge)),
        "projection": proj.to_json(),
        "exaggeration": proj.exaggeration,
        "view": view["name"],
        "distance_km": d_s / 1000.0,
        "elevation": cfg["elevation"],
        "start_elevation": cfg["start_elevation"],
        "trail_start_elevation": points[0][2],
        "camps": camps,
        "clock": clock,
        "seconds": time.time() - t_start,
        "trail_sources": cfg.get("trail_sources", []),
        "dem_note": cfg.get("dem_note", ""),
    })
    log(f"    wrote {os.path.relpath(path, ROOT)} ({size / 1024:.1f} KB); summit ({sx:.0f}, {sy:.0f}), "
        f"peak ridge min {np.min(peak_ridge):.1f}; {time.time() - t_start:.0f} s")
    return m, report


# --------------------------------------------------------------------------
# catalog and report


def atomic_write(path, text):
    """Write via a per-process temp file, so parallel builds never see half a file."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(text)
    os.replace(tmp, path)


def check_config(pid, cfg):
    """Product rules every config must meet before the slow build starts."""
    errs = []
    if cfg.get("minutes") not in DURATIONS:
        errs.append(f"minutes {cfg.get('minutes')!r} must be one of {DURATIONS}")
    if not re.fullmatch(r"[A-Z]{2}", str(cfg.get("country_code", ""))):
        errs.append("country_code must be an ISO 3166-1 alpha-2 code such as 'NP' ('AQ' for Antarctica)")
    if cfg.get("biome") not in BIOMES:
        errs.append(f"biome {cfg.get('biome')!r} must be one of {BIOMES}")
    if cfg.get("region") not in REGIONS:
        errs.append(f"region {cfg.get('region')!r} must be one of {REGIONS}")
    missing = [k for k in cfg.get("attribution", []) if k not in ATTRIBUTION]
    if missing:
        errs.append(f"attribution keys not defined: {missing}")
    if errs:
        sys.exit(f"{pid}: " + "; ".join(errs))


def save_report(rep):
    atomic_write(os.path.join(REPORT_DIR, rep["id"] + ".json"),
                 json.dumps(rep, indent=1, ensure_ascii=False, default=float))


def load_reports():
    out = {}
    if os.path.isdir(REPORT_DIR):
        for name in sorted(os.listdir(REPORT_DIR)):
            if name.endswith(".json"):
                with open(os.path.join(REPORT_DIR, name), encoding="utf-8") as f:
                    r = json.load(f)
                out[r["id"]] = r
    return out


def write_catalog():
    entries = []
    for pid, cfg in PEAKS.items():
        path = os.path.join(OUT_DIR, pid + ".json")
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        e = {"id": m["id"], "name": m["name"]}
        if m.get("localName"):
            e["localName"] = m["localName"]
        e.update({
            "country": m["country"], "countryCode": m["countryCode"], "region": m["region"],
            "lat": m["lat"], "lon": m["lon"], "elevation": m["elevation"], "minutes": m["minutes"],
            "trail": m["trail"]["name"], "startElevation": cfg["start_elevation"], "biome": m["biome"],
            "view": m["view"]["name"], "clockStart": m["trail"]["clock"][0][1],
            "clockEnd": m["trail"]["clock"][-1][1],
        })
        entries.append(e)
    entries.sort(key=lambda e: (e["minutes"], e["elevation"]))
    atomic_write(CATALOG, json.dumps({"schema": 1, "mountains": entries}, ensure_ascii=False, indent=2) + "\n")
    log(f"\nwrote {os.path.relpath(CATALOG, ROOT)} ({len(entries)} peaks)")


def write_report():
    old = load_reports()
    atomic_write(REPORT_JSON, json.dumps(old, indent=1, ensure_ascii=False, default=float))
    rows = [old[p] for p in PEAKS if p in old]
    L = ["# Mountain data build report", "",
         f"Generated by `tools/mountains/build.py` on {datetime.date.today().isoformat()}. "
         "Heights in metres. *Visible* is the share of the trail (by 3D length) in line of sight from the "
         "viewpoint; *in frame* is the share inside the 1600 x 900 design frame.", "",
         "| Peak | DEM source at summit | Summit in data (raw) | Surveyed | Correction | Summit shipped | "
         "Trail source | Points | Trail km | Visible | In frame | File |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        lift = "none" if not r.get("lift") else f"lift {r['lift']['amount']:+.0f} m, sigma {r['lift']['sigma_m']:.0f} m"
        L.append(f"| {r['name']} | {r['summit_source']} | {r['summit_raw']:.0f} | {r['elevation']} | {lift} | "
                 f"{r['summit_data']:.0f} | {r['trail_source']} ({'+'.join(r['leg_kinds'])}, OSM {r['osm_fraction'] * 100:.0f}%) | "
                 f"{r['trail_points']} | {r['trail_km']:.1f} | {r['visible_fraction'] * 100:.0f}% | "
                 f"{r['in_frame_fraction'] * 100:.0f}% | {r['file_kb']:.1f} KB |")
    L += ["", "## Per peak", ""]
    for r in rows:
        p = r["projection"]
        L += [f"### {r['name']}", "",
              f"- View: {r['view']}, ground {r['view_ground']:.0f} m, summit {r['distance_km']:.1f} km away.",
              f"- Projection: azimuth {p['azimuth']}, fov {p['fov']}, horizon y {p['horizonY']}, "
              f"vertical exaggeration {r['exaggeration']:.2f}. Summit at ({r['summit_xy'][0]:.0f}, {r['summit_xy'][1]:.0f}); "
              f"peak-layer ridge minimum {r['peak_ridge_min']:.1f}.",
              f"- Elevation sources (priority order): {', '.join(r['dem'])}. {r.get('dem_note', '')}",
              f"- Summit: {r['summit_raw']:.1f} m in the data against {r['elevation']} m surveyed; "
              + ("no correction." if not r.get("lift") else
                 f"lifted {r['lift']['amount']:+.1f} m with a Gaussian falloff (sigma {r['lift']['sigma_m']:.0f} m), "
                 f"now {r['summit_data']:.1f} m."),
              f"- Snow columns: {r['snow_columns']} of 401." + (f" Water: {r['water']}." if r.get("water") else ""),
              f"- Trail: {r['trail_km']:.1f} km, {r['trail_points']} points, starts at {r['trail_start_elevation']} m "
              f"(catalog start {r['start_elevation']} m).",
              "- Trail sources: " + "; ".join(r.get("trail_sources", [])),
              "- Camps: " + ", ".join(f"{c['name']} ({c['elevation']} m, t {c['t']})" for c in r["camps"]),
              "- Clock (solar hours): " + ", ".join(f"[{c[0]}, {c[1]}]" for c in r["clock"]),
              ""]
    atomic_write(REPORT_MD, "\n".join(L))
    log(f"wrote {os.path.relpath(REPORT_MD, ROOT)}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("peaks", nargs="*", help="peak ids (default: all)")
    ap.add_argument("--out", default=OUT_DIR)
    ap.add_argument("--no-index", action="store_true",
                    help="write only these peaks' own files (mountain JSON and report); use for parallel builds")
    ap.add_argument("--index", action="store_true",
                    help="build nothing; regenerate catalog.json and the merged report from the files on disk")
    args = ap.parse_args()
    if not args.index:
        ids = args.peaks or list(PEAKS)
        for pid in ids:
            if pid not in PEAKS:
                broken = f" (modules that failed to import: {BROKEN})" if BROKEN else ""
                sys.exit(f"unknown peak {pid}{broken}")
            check_config(pid, PEAKS[pid])
        for pid in ids:
            _, rep = build_peak(pid, PEAKS[pid], args.out)
            if args.out == OUT_DIR:
                save_report(rep)
    if args.out == OUT_DIR and not args.no_index:
        write_catalog()
        write_report()


if __name__ == "__main__":
    main()
