"""App trail export for terrain posters (format summit-trail/1).

For each peak: the data route (extension/data/mountains/<peak>.json `trail.points`, frame x, y in the app's
projection + elevation) is turned back into az / elevation angle / distance, placed on the ground (lat, lon),
and projected through THIS method's own camera (the peak script's Scene: fov, exaggeration, summit frame,
squash row map), so every point lands on the drawn slope. The mask is white where the route may show: the
mountain's own land (hit points within `radius` of the route), not water/sky, not painted over by the
peak's extras (foreground banks, motifs, forest bands, clouds).

Usage (always pass the night's paths):
  TERRAIN_OUT=<night>/renders/f-terrain TRAIL_MEDIA=<night>/media TRAIL_SCRATCH=<dir> \
  nice uv run --with numpy --with pillow --with scipy python trail_export.py fuji matterhorn ...
"""
import importlib
import json
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import terrain as T  # noqa: E402
from geo import destination, elevation_angle, inverse  # noqa: E402

REPO = os.path.normpath(os.path.join(HERE, "..", "..", ".."))
MEDIA = os.environ.get("TRAIL_MEDIA")
SCRATCH = os.environ.get("TRAIL_SCRATCH", "/Users/fmava/.hermes/cache/scratch/summit-night/T-terrain-1228/trail")
MODS = {"fuji": "fuji", "matterhorn": "matterhorn_ref", "kilimanjaro": "kilimanjaro", "everest": "everest",
        "ama-dablam": "ama_dablam", "table-mountain": "table_mountain", "half-dome": "half_dome",
        "rainier": "rainier", "denali": "denali", "aoraki": "aoraki", "mount-kenya": "mount_kenya", "teide": "teide",
        "kinabalu": "kinabalu", "observation-hill": "observation_hill", "victoria-peak": "victoria_peak",
        "diamond-head": "diamond_head", "grouse-mountain": "grouse_mountain"}
# per-peak mask radius around the route (m) and extras-diff threshold
RADIUS = {"default": 2500.0, "diamond-head": 120.0}   # Diamond Head: the trail runs inside the crater; only the
                                                     # rim stretch to Le'ahi is really seen from Waikiki
# Per-peak route rules (evening cycle 3, lead's mask rule: white only where the route really shows on the hero):
#  hide_below_t: every stretch before this route t is black (approaches that the cast puts over nearer ground,
#                icefall/valley haze at the frame foot); the line starts where the path comes into view.
#  show_from_t:  stretches from this t to the summit are white on the hero's own land even when the DEM cast
#                hides them (the final summit ridge on the skyline; the route itself is on the far side).
ROUTE = {"everest": {"hide_below_t": 0.92},        # SE ridge to the summit only (Cwm/icefall/col hidden)
         "ama-dablam": {"hide_below_t": "last_run"},  # SW ridge only; nothing over the near hills
         "denali": {"show_from_t": 0.94},          # summit ridge (Archdeacon's Tower -> summit) on the crest
         "half-dome": {"show_from_t": 0.985},      # summit lip; the cables face away from Glacier Point
         "mount-kenya": {"hide_below_t": 0.93},     # the moraine/scree climb to Lenana only, not the valley floor
         "diamond-head": {"hide_below_t": 0.814},  # T-3: rim stretch to Le'ahi only (inner-wall switchbacks knot)
         # the DEM smears the rock, so the gallery/Lion-terrace stairs project as a diagonal across the sheer
         # west face: show the boulder-garden climb and the summit plateau only
         "sigiriya": {"hide_t": [[0.53, 0.665]]}}
ACCENT = (0xff, 0x6b, 0x3d)


class Cap:
    pass


def capture(pid):
    """Run the peak's own main() for the noon app image only, capturing the scene proxy, labels and extras."""
    cap = Cap()
    cap.done = False
    orig = T.render
    sq_orig = T.squash_land

    def squash(lab, sc, ya_frac, c, flood=False):
        H = lab.shape[0]
        wat = lab == T.WATER_L
        rows = np.nonzero(wat.mean(axis=1) > 0.5)[0]
        idx = np.arange(H)
        if len(rows):
            yw = int(rows.min())
            ya = int(ya_frac * H)
            L = yw - ya
            Lc = int(round(L * c))
            delta = L - Lc
            y = np.arange(H)
            mid = (y >= ya) & (y < ya + Lc)
            idx[mid] = ya + ((y[mid] - ya) / c).astype(int)
            ins = (y >= ya + Lc) & (y < ya + Lc + delta)
            idx[ins] = yw + 1
            idx = np.clip(idx, 0, H - 1)
        cap.idx = idx
        return sq_orig(lab, sc, ya_frac, c, flood)

    def render(sc, style, m, out_size, ss, path, extras=None, log=print):
        if cap.done or "-h12.00-app" not in path:
            return None
        cap.done = True
        cap.sc0 = sc
        cap.idx = None
        cap.ss = ss
        cap.out_size = out_size

        def ex(img, scp, lab, ss_):
            cap.before = np.asarray(img).copy()
            cap.scp, cap.lab = scp, lab.copy()
            out = extras(img.copy(), scp, lab, ss_) if extras else img
            cap.after = np.asarray(out).copy()
            if getattr(scp, "paint_base", None) is not None:   # c22: a whole-land repaint is land, not a motif
                cap.before = scp.paint_base
            return out
        os.makedirs(SCRATCH, exist_ok=True)
        return orig(sc, style, m, out_size, ss, os.path.join(SCRATCH, f"{pid}-noon.png"), ex, log)

    T.render = render
    T.squash_land = squash
    os.environ["TRAIL_CAPTURE"] = "1"                    # tlib.motion.save: no manifests from the replay
    modname = MODS.get(pid, pid.replace("-", "_"))      # night 12-28: new peaks need no MODS entry
    mod = importlib.import_module(modname)
    sys.argv = [modname, "app"]
    try:
        mod.main()
    finally:
        T.render = orig
        T.squash_land = sq_orig
    return cap


def route_ground(pid, sc):
    """Data route (frame px in the app projection) -> lat, lon, h, t."""
    data = json.load(open(os.path.join(REPO, "extension", "data", "mountains", f"{pid}.json")))
    pr = data["projection"]
    pts = np.array(data["trail"]["points"], np.float64)
    x, y, h, t = pts[:, 0], pts[:, 1], pts[:, 2], pts[:, 4]
    az = (pr["azimuth"] + (x - 800.0) / pr["pxPerDegX"]) % 360
    ang = (pr["horizonY"] - y) / pr["pxPerDegY"]
    v = data.get("view", {})
    vlat, vlon = v.get("lat", sc.view["lat"]), v.get("lon", sc.view["lon"])
    # distance along the ray where a point at height h shows at angle ang (fine log grid, nearest match)
    dg = np.geomspace(50.0, 150000.0, 4000)
    lat = np.zeros(len(x))
    lon = np.zeros(len(x))
    dist = np.zeros(len(x))
    # T-2 (opt-in): a scene that lifts its eye for the poster (observation_hill eye_lift) keeps the data's eye
    # for turning the data route's angles back into ground points
    h0 = getattr(sc, "data_h0", sc.h0)
    for i in range(len(x)):
        a = elevation_angle(h[i], dg, h0)
        j = int(np.argmin(np.abs(a - ang[i])))
        dist[i] = dg[j]
    la, lo = destination(vlat, vlon, az, dist)
    return np.asarray(la), np.asarray(lo), h, t


def project(sc, idx, lat, lon, h):
    """Through the terrain camera: full-cast px (x, y before squash, y after squash), distance."""
    az, d = inverse(sc.view["lat"], sc.view["lon"], lat, lon)
    az, d = np.asarray(az, np.float64), np.asarray(d, np.float64)
    hs = np.asarray(sc.D(lat, lon), np.float64)          # the drawn surface (lifts, NearFlat) under the point
    hs = np.where(np.abs(hs - h) < 400, hs, h)
    ang = np.asarray(elevation_angle(hs, d, sc.h0))
    X = sc.W / 2 + ((az - sc.az_c + 180) % 360 - 180) * sc.ppx - 0.5
    Y0 = sc.hy - ang * sc.ppy - 0.5
    Y = Y0.copy()
    if idx is not None:                                   # squash: output row whose source row is Y0
        for i, y0 in enumerate(Y0):
            k = np.nonzero(idx >= y0)[0]
            Y[i] = k[0] if len(k) else y0
    return X, Y, Y0, d


def warp_mask(scp, m):
    """c22: a peak that stretches its crown upward (kinabalu) moves the mask's crown rows the same way."""
    cw = getattr(scp, "crown_warp", None)
    if cw is None:
        return m
    crown, ctop, cbot, wtop = cw
    out = m.copy()
    for x in np.nonzero(wtop >= 0)[0]:
        top, bot, nt = ctop[x], cbot[x], wtop[x]
        ys = np.arange(nt, bot + 1)
        sy = bot - (bot - ys) * (bot - top) / max(1, bot - nt)
        sy = np.clip(np.round(sy).astype(int), top, bot)
        ok = crown[sy, x]
        out[ys[ok], x] = m[sy[ok], x]
    return out


def warp_y(scp, X, Y):
    cw = getattr(scp, "crown_warp", None)
    if cw is None:
        return Y
    crown, ctop, cbot, wtop = cw
    Y = Y.copy()
    for i in range(len(X)):
        x = int(round(X[i]))
        if 0 <= x < len(wtop) and wtop[x] >= 0 and ctop[x] - 2 <= Y[i] <= cbot[x]:
            top, bot, nt = ctop[x], cbot[x], wtop[x]
            Y[i] = bot - (bot - Y[i]) * (bot - nt) / max(1, bot - top)
    return Y


def mask_of(cap, lat, lon, d, vis, radius):
    from scipy.ndimage import binary_opening
    from scipy.spatial import cKDTree
    scp, lab = cap.scp, cap.lab
    H, W = lab.shape
    land = (lab < T.SKY0) & (lab != T.WATER_L) & ~np.isnan(scp.dist)
    lat0 = float(np.mean(lat))
    k = 111195.0
    c = math.cos(math.radians(lat0))
    tree = cKDTree(np.c_[lat * k, lon * k * c])
    m = np.zeros((H, W), bool)
    ys, xs = np.nonzero(land)
    q = np.c_[scp.lat[ys, xs] * k, scp.lon[ys, xs] * k * c]
    q = np.nan_to_num(q, nan=1e12)
    dd, _ = tree.query(q, distance_upper_bound=radius)
    m[ys[np.isfinite(dd)], xs[np.isfinite(dd)]] = True
    m = warp_mask(scp, m)
    painted = np.abs(cap.after.astype(np.int16) - cap.before.astype(np.int16)).max(axis=2) > 6
    m &= ~painted
    m = binary_opening(m, iterations=2)
    img = Image.fromarray((m * 255).astype(np.uint8), "L").resize(cap.out_size, Image.BOX)
    hero = Image.fromarray((land * 255).astype(np.uint8), "L").resize(cap.out_size, Image.BOX)
    mask_of.hero = np.asarray(hero) >= 250              # the drawn land (no sky, water), shrunk 1 px
    return img.point(lambda v: 255 if v >= 128 else 0)


def check_image(pid, noon_path, pts, mask, out):
    base = Image.open(noon_path).convert("RGB")
    W, H = base.size
    line = Image.new("RGB", (W, H), ACCENT)
    lm = Image.new("L", (W, H), 0)
    dr = ImageDraw.Draw(lm)
    xy = [(p[0], p[1]) for p in pts]
    dr.line(xy, fill=255, width=4, joint="curve")
    lm_m = Image.fromarray((np.asarray(lm) & np.asarray(mask)).astype(np.uint8), "L")
    # faint dotted ghost of the hidden part so the check shows where the route is cut
    ghost = Image.new("L", (W, H), 0)
    dg = ImageDraw.Draw(ghost)
    for i, (x, y) in enumerate(xy):
        if i % 2 == 0:
            dg.ellipse([x - 1.5, y - 1.5, x + 1.5, y + 1.5], fill=110)
    out_img = Image.composite(Image.new("RGB", (W, H), (255, 255, 255)), base, ghost)
    out_img = Image.composite(line, out_img, lm_m)
    out_img.save(out)


def main():
    peaks = sys.argv[1:]
    for pid in peaks:
        cap = capture(pid)
        sc = cap.scp
        sc0 = cap.sc0
        lat, lon, h, t = route_ground(pid, sc0)
        X, Y, Y0, d = project(sc0, cap.idx, lat, lon, h)
        Yw = warp_y(sc, X, Y)
        # visibility vs the drawn cast (before squash): hidden if the cast hits nearer ground at that pixel
        xi = np.clip(np.round(X).astype(int), 0, sc0.W - 1)
        yi = np.clip(np.round(Y0).astype(int), 0, sc0.H - 1)
        hit = sc0.dist[yi, xi]
        inside = (X >= 0) & (X < sc0.W) & (Y0 >= 0) & (Y0 < sc0.H)
        vis = inside & ~np.isnan(hit) & (hit >= d - np.maximum(250.0, 0.04 * d))
        f = cap.out_size[0] / sc0.W
        pts = [[round(float(x * f + 0.5 * f - 0.5), 1), round(float(y * f + 0.5 * f - 0.5), 1), round(float(tt), 4)]
               for x, y, tt in zip(X, Yw, t)]
        rad = RADIUS.get(pid, RADIUS["default"])
        mask = mask_of(cap, lat, lon, d, vis, rad)
        # stretches the cast hides (behind a nearer ridge of the same massif, e.g. Everest's Western Cwm behind
        # Nuptse) lie on that nearer face in the image: black out a corridor along them, keeping the visible ones
        Wo, Ho = cap.out_size
        hid = Image.new("L", (Wo, Ho), 0)
        shw = Image.new("L", (Wo, Ho), 0)
        dh, ds = ImageDraw.Draw(hid), ImageDraw.Draw(shw)
        for i in range(len(pts) - 1):
            seg = [tuple(pts[i][:2]), tuple(pts[i + 1][:2])]
            if vis[i] and vis[i + 1]:
                ds.line(seg, fill=255, width=7)
            else:
                dh.line(seg, fill=255, width=13)
        cut = (np.asarray(hid) > 0) & ~(np.asarray(shw) > 0)
        mask = Image.fromarray(np.where(cut, 0, np.asarray(mask)).astype(np.uint8), "L")
        rule = ROUTE.get(pid, {})
        if rule:
            m_now = np.asarray(mask) > 0
            onm = [0 <= p[0] < Wo and 0 <= p[1] < Ho and m_now[int(p[1]), int(p[0])] for p in pts]
            lo = rule.get("hide_below_t")
            if lo == "last_run":                           # start of the visible run that reaches the summit
                j = len(pts) - 1
                while j > 0 and onm[j - 1]:
                    j -= 1
                lo = pts[j][2] if onm[-1] else None
            arr = np.asarray(mask).copy()
            if lo is not None:
                blk = Image.new("L", (Wo, Ho), 0)
                db = ImageDraw.Draw(blk)
                for i in range(len(pts) - 1):
                    if pts[i + 1][2] <= lo + 1e-9 or pts[i][2] < lo - 1e-9:
                        db.line([tuple(pts[i][:2]), tuple(pts[i + 1][:2])], fill=255, width=17)
                keep = Image.new("L", (Wo, Ho), 0)
                dk = ImageDraw.Draw(keep)
                for i in range(len(pts) - 1):
                    if pts[i][2] >= lo - 1e-9 and onm[i] and onm[i + 1]:
                        dk.line([tuple(pts[i][:2]), tuple(pts[i + 1][:2])], fill=255, width=5)
                arr[(np.asarray(blk) > 0) & ~(np.asarray(keep) > 0)] = 0
            for a, b in rule.get("hide_t", []):           # T-5 c1: hide a middle stretch (sheer face crossings)
                blk = Image.new("L", (Wo, Ho), 0)
                db = ImageDraw.Draw(blk)
                keep = Image.new("L", (Wo, Ho), 0)
                dk = ImageDraw.Draw(keep)
                for i in range(len(pts) - 1):
                    seg = [tuple(pts[i][:2]), tuple(pts[i + 1][:2])]
                    if pts[i][2] >= a and pts[i + 1][2] <= b:
                        db.line(seg, fill=255, width=17)
                    elif onm[i] and onm[i + 1]:
                        dk.line(seg, fill=255, width=5)
                arr[(np.asarray(blk) > 0) & ~(np.asarray(keep) > 0)] = 0
            hi = rule.get("show_from_t")
            if hi is not None:
                sh = Image.new("L", (Wo, Ho), 0)
                dsh = ImageDraw.Draw(sh)
                for i in range(len(pts) - 1):
                    if pts[i][2] >= hi:
                        dsh.line([tuple(pts[i][:2]), tuple(pts[i + 1][:2])], fill=255, width=9)
                arr[(np.asarray(sh) > 0) & mask_of.hero] = 255
            mask = Image.fromarray(arr.astype(np.uint8), "L")
        os.makedirs(T.OUT, exist_ok=True)
        jp = os.path.join(T.OUT, f"{pid}-trail.json")
        json.dump({"format": "summit-trail/1", "points": pts}, open(jp, "w"))
        mp = os.path.join(T.OUT, f"{pid}-trail-mask.png")
        mask.save(mp)
        m_arr = np.asarray(mask)
        on = [m_arr[int(min(819, max(0, p[1]))), int(min(1279, max(0, p[0])))] > 0
              if 0 <= p[0] < 1280 and 0 <= p[1] < 820 else False for p in pts]
        noon = os.path.join(T.OUT, f"{pid}-h12.00-app.png")
        chk = os.path.join(MEDIA or SCRATCH, f"f-terrain-trail-{pid}.png")
        check_image(pid, noon, pts, mask, chk)
        night = os.path.join(T.OUT, f"{pid}-h21.00-app.png")
        if os.path.exists(night):
            check_image(pid, night, pts, mask, chk.replace(".png", "-night.png"))
        stats = {"peak": pid, "points": len(pts), "in_frame": int(inside.sum()), "visible_cast": int(vis.sum()),
                 "in_mask": int(sum(on)), "summit_px": pts[-1][:2], "start_px": pts[0][:2],
                 "mask_white_frac": round(float((m_arr > 0).mean()), 4)}
        print("STATS", json.dumps(stats))
        with open(os.path.join(SCRATCH, "trail-stats.jsonl"), "a") as fh:
            fh.write(json.dumps(stats) + "\n")


if __name__ == "__main__":
    main()
