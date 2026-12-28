"""Screen-printed poster renderer from real elevation data.

Ray-casts the cached DEM (tools/mountains) from the peak's real viewpoint,
one ray per image column (earth curvature + refraction via geo.elevation_angle),
then posterizes: a material (snow / rock / forest / grass / water) and a light
band (shadow / mid / lit, from the slope normal and a sun or moon direction)
and a haze step (distance quantized) per pixel become one integer label.
The label image is mode-filtered at 2x to remove speckle, mapped through a
flat palette, the lake takes a mirrored, tinted copy of the scene, and the
result is box-downsampled for clean edges.
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, "..", "..", "..", "tools", "mountains"))
sys.path.insert(0, TOOLS)

import dem as demmod  # noqa: E402
from geo import destination, elevation_angle, inverse, local_xy  # noqa: E402
from peaks import PEAKS  # noqa: E402
from scene import SnowModel  # noqa: E402

OUT = os.environ.get("TERRAIN_OUT", "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-terrain")

SNOW, ROCK, FOREST, GRASS, WATER = 0, 1, 2, 3, 4
NH = 4                     # haze steps
SKY0 = 200                 # sky labels SKY0 + band
WATER_L = 150


def fan_bbox(view, az_c, fov, dmax):
    az = np.linspace(az_c - fov / 2 - 2, az_c + fov / 2 + 2, 60)
    lats, lons = [view["lat"]], [view["lon"]]
    for dd in (dmax * 0.25, dmax * 0.5, dmax):
        la, lo = destination(view["lat"], view["lon"], az, dd)
        lats += list(la)
        lons += list(lo)
    pad = 0.01
    return (min(lats) - pad, min(lons) - pad / math.cos(math.radians(view["lat"])),
            max(lats) + pad, max(lons) + pad / math.cos(math.radians(view["lat"])))


class Scene:
    """Geometry shared by every time of day of one peak (DEM + ray cast)."""

    def __init__(self, pid, fov, exag, summit_x, summit_y, dmax_km=None, d0=8.0, log=print):
        cfg = PEAKS[pid]
        self.pid, self.cfg = pid, cfg
        self.view = cfg["view"]
        self.fov, self.exag = fov, exag
        self.summit_x, self.summit_y = summit_x, summit_y
        az_s, d_s = inverse(self.view["lat"], self.view["lon"], cfg["lat"], cfg["lon"])
        self.az_s, self.d_s = float(az_s), float(d_s)
        self.dmax = (dmax_km or cfg["bands"][-1]) * 1000.0
        self.d0 = d0
        self.norm_k = 0.009
        bbox = fan_bbox(self.view, self.az_s, fov + 8, self.dmax)
        self.D = demmod.build(cfg["dem"], bbox, log=log)
        self._lift(cfg, log)
        g = self.view.get("ground")
        if g is None:
            g = float(self.D(np.array([self.view["lat"]]), np.array([self.view["lon"]]))[0])
        self.h0 = g + self.view.get("eye", 1.7) + cfg.get("eye_lift", 0.0)
        w = cfg.get("water")
        self.lake = None
        if w:
            p = w["probe"]
            self.lake = float(self.D(np.array([p[0]]), np.array([p[1]]))[0])
        # true summit angle
        self.summit_h = float(cfg["elevation"])
        self.summit_ang = float(elevation_angle(self.summit_h, self.d_s, self.h0))
        log(f"  {pid}: summit az {self.az_s:.2f} d {self.d_s / 1000:.1f} km ang {self.summit_ang:.2f} deg, "
            f"eye {self.h0:.1f} m, lake {self.lake}")

    # ------------------------------------------------------------------
    def _summit(self, lat, lon, radius, step):
        n = int(radius / step)
        g = np.arange(-n, n + 1) * step
        X, Y = np.meshgrid(g, g)
        k = X * X + Y * Y <= radius * radius
        la = lat + Y[k] / 111195.0
        lo = lon + X[k] / (111195.0 * math.cos(math.radians(lat)))
        h = self.D(la, lo)
        i = int(np.argmax(h))
        return float(la[i]), float(lo[i]), float(h[i])

    def _lift(self, cfg, log):
        """Summit lift as in tools/mountains/build.py: raise a smeared DEM summit to the surveyed height."""
        if not cfg.get("lift", True):
            return
        s_lat, s_lon, s_h = self._summit(cfg["lat"], cfg["lon"], cfg.get("summit_search_m", 180.0), 4.0)
        deficit = cfg["elevation"] - s_h
        if abs(deficit) <= 8.0:
            return
        if cfg.get("lift_center") == "surveyed":
            c_lat, c_lon = cfg["lat"], cfg["lon"]
            deficit = cfg["elevation"] - float(self.D(np.array([c_lat]), np.array([c_lon]))[0])
        else:
            c_lat, c_lon = s_lat, s_lon
        lift = demmod.Lift(c_lat, c_lon, deficit, cfg.get("lift_sigma", 90.0))
        self.D.lifts.append(lift)
        for _ in range(6):
            s_lat, s_lon, s_h = self._summit(c_lat, c_lon, 150.0, 3.0)
            if abs(cfg["elevation"] - s_h) < 1.0:
                break
            lift.amount += cfg["elevation"] - s_h
        log(f"    summit lift {lift.amount:+.1f} m -> {s_h:.1f} m")

    # ------------------------------------------------------------------
    def cast(self, W, H, log=print):
        """Per-pixel hit distance, height, slope, aspect, lat/lon (NaN = sky)."""
        ppx = W / self.fov
        ppy = ppx * self.exag
        az_c = self.az_s - (self.summit_x - 0.5) * self.fov
        hy = self.summit_y * H + self.summit_ang * ppy
        self.ppx, self.ppy, self.hy, self.az_c = ppx, ppy, hy, az_c
        cols_az = az_c + (np.arange(W) + 0.5 - W / 2) / ppx
        rows_ang = (hy - (np.arange(H) + 0.5)) / ppy          # descending
        d = []
        cur = self.d0
        while cur < self.dmax:
            d.append(cur)
            cur += max(2.0, 0.0022 * cur)
        d = np.array(d + [self.dmax])
        dist = np.full((H, W), np.nan, np.float32)
        hh = np.full((H, W), np.nan, np.float32)
        neg = -rows_ang[::-1]                                  # ascending copy for searchsorted
        CH = 96
        for c0 in range(0, W, CH):
            az = cols_az[c0:c0 + CH]
            la, lo = destination(self.view["lat"], self.view["lon"], az[:, None], d[None, :])
            h = self.D(la, lo)
            a = elevation_angle(h, d[None, :], self.h0)
            cm = np.maximum.accumulate(a, axis=1)
            for j in range(len(az)):
                k = np.searchsorted(cm[j], rows_ang[::-1], side="left")[::-1]   # per row
                hit = k < len(d)
                kk = np.clip(k, 1, len(d) - 1)
                a0, a1 = a[j, kk - 1], a[j, kk]
                t = np.clip((rows_ang - a0) / np.maximum(a1 - a0, 1e-9), 0, 1)
                dd = d[kk - 1] + t * (d[kk] - d[kk - 1])
                h_ = h[j, kk - 1] + t * (h[j, kk] - h[j, kk - 1])
                dd[k == 0] = d[0]
                dist[hit, c0 + j] = dd[hit]
                hh[hit, c0 + j] = h_[hit]
            log(f"    cast cols {c0}-{c0 + len(az)} / {W}")
        del neg
        # normals at hit points, smoothed with distance
        slope = np.full((H, W), np.nan, np.float32)
        aspect = np.full((H, W), np.nan, np.float32)
        lat = np.full((H, W), np.nan, np.float64)
        lon = np.full((H, W), np.nan, np.float64)
        ys, xs = np.nonzero(~np.isnan(dist))
        N = len(ys)
        step = 400000
        for i in range(0, N, step):
            y, x = ys[i:i + step], xs[i:i + step]
            dd = dist[y, x].astype(np.float64)
            la, lo = destination(self.view["lat"], self.view["lon"], cols_az[x], dd)
            s = np.clip(self.norm_k * dd, 8.0, 300.0)
            dlat = s / 111195.0
            dlon = dlat / np.cos(np.radians(la))
            gx = (self.D(la, lo + dlon) - self.D(la, lo - dlon)) / (2 * s)
            gy = (self.D(la + dlat, lo) - self.D(la - dlat, lo)) / (2 * s)
            slope[y, x] = np.degrees(np.arctan(np.hypot(gx, gy)))
            aspect[y, x] = np.degrees(np.arctan2(-gx, -gy)) % 360
            lat[y, x], lon[y, x] = la, lo
        self.dist, self.h, self.slope, self.aspect, self.lat, self.lon = dist, hh, slope, aspect, lat, lon
        self.rows_ang = rows_ang
        self.W, self.H = W, H
        return self


# ----------------------------------------------------------------------
def materials(sc, m):
    """Material index per pixel from height, slope, distance and the peak's land rules."""
    H, W = sc.dist.shape
    mat = np.full((H, W), ROCK, np.int16)
    h, sl = sc.h, sc.slope
    terr = ~np.isnan(sc.dist)
    tl = m["treeline"]
    forest = (h < tl) & (sl < m.get("forest_slope", 40))
    mat[forest] = FOREST
    gr = (sl < m.get("grass_slope", 5)) & (h < m.get("grass_below", tl))
    if "grass_above" in m:
        gr |= (h >= m["grass_above"][0]) & (h < m["grass_above"][1]) & (sl < m["grass_above"][2])
    mat[gr] = GRASS
    if "forest_smooth" in m:
        # cycle 7: per-pixel slope tests leave the forest as map blotches with granite islands; smooth the
        # forest mask into a few large stands (box vote over k of the frame width), fill enclosed holes and
        # drop stands under min_area of the frame, so the forest reads as calm bands with one crisp edge
        from scipy import ndimage as ndi
        fs = m["forest_smooth"]
        fm = fs.get("mat", FOREST)                     # cycle 7: also usable for GRASS (fynbos) stands
        k = max(3, int(fs.get("k", 0.03) * W))
        f0 = mat == fm
        f = (ndi.uniform_filter(f0.astype(np.float32), k, mode="nearest") > fs.get("thr", 0.5)) & terr
        cap = tl + fs.get("over", 150) if fm == FOREST else fs.get("below")
        if cap is not None:
            f &= np.nan_to_num(h, nan=1e9) < cap
        if fs.get("open"):
            # cycle 9 (opt-in): a disk opening (radius `open` x width) removes thin tongues and hooked spurs of
            # the stand that the box vote leaves along ridges (Table Mountain's curled fynbos spur)
            r = fs["open"] * W
            core = ndi.distance_transform_edt(f) > r
            f = (ndi.distance_transform_edt(~core) <= r) & f
        f = ndi.binary_fill_holes(f) & terr
        comp, n = ndi.label(f)
        if n:
            sz = np.bincount(comp.ravel())
            sz[0] = 0
            f = (sz >= fs.get("min_area", 0.004) * H * W)[comp] & f
        mat[f0 & ~f] = ROCK
        mat[f] = fm
        print(f"    forest_smooth: {n} stands, forest {f0.mean():.3f} -> {f.mean():.3f} of frame")
    snow = m.get("snow")
    if snow:
        sm = SnowModel(snow, snow.get("seed", 1), sc.cfg["lat"], sc.cfg["lon"])
        ok = terr
        s = np.zeros((H, W), bool)
        hh = h[ok]
        if snow.get("radial"):
            # cycle 14 (opt-in): long radial gully stripes around a cone's summit (Fuji ref photos) instead of
            # round noise blobs: snow reaches lower along narrow, irregularly spaced fall lines
            rd = snow["radial"]
            x, y = local_xy(sc.lat[ok], sc.lon[ok], sc.cfg["lat"], sc.cfg["lon"])
            th = np.arctan2(x, y)
            rr = np.hypot(x, y)
            rng_r = np.random.default_rng(rd.get("seed", 3))
            ph = np.zeros_like(th)
            for kk in (3, 5, 8):
                ph = ph + rng_r.uniform(0.3, 0.8) * np.sin(kk * th + rng_r.uniform(0, 6.3))
            # a slow wobble with distance so the stripes are not ruler-straight
            ph = ph + rd.get("wobble", 0.35) * np.sin(rr / rd.get("wobble_m", 900.0))
            g = 0.5 + 0.5 * np.cos(rd.get("n", 44) * th + rd.get("twist", 2.2) * ph)
            g = g ** rd.get("sharp", 6.0)
            hh = hh + rd.get("amp", 380.0) * g
        s[ok] = sm.is_snow(sc.lat[ok], sc.lon[ok], hh, sl[ok], sc.aspect[ok])
        mat[s] = SNOW
    if "rock_above" in m:
        ra = m["rock_above"]
        mat[(np.nan_to_num(h, nan=0) > ra[0]) & (np.nan_to_num(sl, nan=0) > ra[1])] = ROCK
    if "grass_rock_below" in m:
        # cycle 18 (opt-in, Kilimanjaro): small steep rock patches low on the moorland read as stray purple
        # blotches; below this height rock becomes the moorland/grass material
        mat[(mat == ROCK) & (np.nan_to_num(h, nan=1e9) < m["grass_rock_below"])] = GRASS
    if "ribs" in m:
        # snow follows the real ground: gullies and flutes hold snow, convex ribs and aretes on steep ground
        # are bare rock (curvature from the DEM at a scale that grows with distance), instead of noise patches
        rb = m["ribs"]
        ok = terr & (h > rb.get("above", 0))
        la, lo, dd = sc.lat[ok], sc.lon[ok], sc.dist[ok].astype(np.float64)
        s = np.clip(rb.get("k", 0.004) * dd, rb.get("s_min", 25.0), rb.get("s_max", 160.0))
        dlat = s / 111195.0
        dlon = dlat / np.cos(np.radians(la))
        c = sc.D(la, lo)
        lap = (sc.D(la, lo + dlon) + sc.D(la, lo - dlon) + sc.D(la + dlat, lo) + sc.D(la - dlat, lo) - 4 * c) / (s * s)
        conv = -lap * 1000.0                                # > 0 on ribs (m per km^2 scale)
        print(f"    ribs: conv p25/50/75/90 {np.percentile(conv, [25, 50, 75, 90]).round(2)}")
        slk = sl[ok]
        rock = (slk > rb.get("slope_wall", 52)) | ((slk > rb.get("slope_rib", 34)) & (conv > rb.get("conv", 1.2)))
        snowy = h[ok] > rb.get("line", 5300)
        new = np.where(snowy, np.where(rock, ROCK, SNOW), mat[ok])
        mat[ok] = new
        if "rock_elong" in m:
            # rounded wall patches read as camouflage blobs: keep only rock regions on the snow that are long
            # and narrow (ribs, buttresses, wall strips); compact ones become snow (second-moment elongation)
            from scipy import ndimage as ndi
            snowy_all = terr & (np.nan_to_num(h, nan=0) > rb.get("line", 5300))
            rk = snowy_all & (mat == ROCK)
            comp, n = ndi.label(rk)
            if n:
                yy, xx = np.nonzero(rk)
                cid = comp[yy, xx]
                cnt = np.bincount(cid, minlength=n + 1).astype(np.float64)
                cnt[0] = 1
                mx, my = np.bincount(cid, xx, n + 1) / cnt, np.bincount(cid, yy, n + 1) / cnt
                dx, dy = xx - mx[cid], yy - my[cid]
                sxx = np.bincount(cid, dx * dx, n + 1) / cnt
                syy = np.bincount(cid, dy * dy, n + 1) / cnt
                sxy = np.bincount(cid, dx * dy, n + 1) / cnt
                tr, det = sxx + syy, sxx * syy - sxy * sxy
                disc = np.sqrt(np.maximum(tr * tr / 4 - det, 0))
                l1, l2 = tr / 2 + disc, np.maximum(tr / 2 - disc, 1e-6)
                elong = np.sqrt(l1 / l2)
                keep = elong >= m["rock_elong"]
                if m.get("rock_flat_deg"):
                    # cycle 16 (opt-in, Aoraki): a long rock sliver lying flat across a snow saddle reads as a
                    # floating strip; ribs fall down the face, so drop regions whose long axis is near horizontal
                    ang = np.degrees(0.5 * np.arctan2(2 * sxy, sxx - syy))
                    keep &= np.abs(ang) > m["rock_flat_deg"]
                keep[0] = False
                drop = rk & ~keep[comp]
                mat[drop] = SNOW
                print(f"    rock_elong: {n} rock regions, kept {int(keep[1:].sum())}")
        if "rock_runs" in m:
            # cycle 9 (opt-in): wide rounded rock patches on a snow dome read as stickers; keep only the middle
            # `keep` of every horizontal rock run above `above` m, so each patch narrows toward its fall line
            # and reads as a cleaver (its full height stays)
            rr = m["rock_runs"]
            rk = terr & (mat == ROCK) & (np.nan_to_num(h, nan=0) > rr["above"])
            for y in np.nonzero(rk.any(axis=1))[0]:
                row = rk[y]
                d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
                st, en = np.nonzero(d == 1)[0], np.nonzero(d == -1)[0]
                for a, b in zip(st, en):
                    w = b - a
                    if w < rr.get("min_w", 0.01) * W:
                        continue
                    cut = int(w * (1 - rr["keep"]) / 2)
                    mat[y, a:a + cut] = SNOW
                    mat[y, b - cut:b] = SNOW
        if "rock_above" in m:
            ra = m["rock_above"]
            mat[(np.nan_to_num(h, nan=0) > ra[0]) & (np.nan_to_num(sl, nan=0) > ra[1])] = ROCK
    if "snow_above" in m:
        # cycle 7: a summit dome under permanent ice (Rainier's Columbia Crest) stays white above a height on
        # slopes under a limit, whatever the rib rule said
        sa = m["snow_above"]
        mat[terr & (np.nan_to_num(h, nan=0) > sa[0]) & (np.nan_to_num(sl, nan=90) < sa[1])] = SNOW
    if sc.lake is not None:
        wat = terr & (np.abs(h - sc.lake) < m.get("lake_tol", 1.5)) & (sl < 2.5) & (sc.dist < m.get("lake_max_m", 4000))
        mat[wat] = WATER
    return mat


def light(sc, sun_az, sun_alt):
    sl = np.radians(np.nan_to_num(sc.slope))
    asp = np.radians(np.nan_to_num(sc.aspect))           # downslope direction
    nx, ny, nz = np.sin(sl) * np.sin(asp), np.sin(sl) * np.cos(asp), np.cos(sl)
    a, e = math.radians(sun_az), math.radians(sun_alt)
    return nx * math.sin(a) * math.cos(e) + ny * math.cos(a) * math.cos(e) + nz * math.sin(e)


def _shade_clean_pass(ndi, sc_, terr, mat, tone, tv0, area0, H, W, to=1):
    """Compact regions of tone `tv0` on snow under `area0` of the frame (elongation < `elong`) -> mid tone;
    long strips (gullies, ribs, face edges) stay."""
    sh = terr & np.isin(mat, sc_.get("mats", [SNOW])) & (tone == tv0)
    comp, n = ndi.label(sh)
    if not n:
        return
    yy, xx = np.nonzero(sh)
    cid = comp[yy, xx]
    cnt = np.bincount(cid, minlength=n + 1).astype(np.float64)
    cnt[0] = 1
    mx, my = np.bincount(cid, xx, n + 1) / cnt, np.bincount(cid, yy, n + 1) / cnt
    dx, dy = xx - mx[cid], yy - my[cid]
    sxx, syy = np.bincount(cid, dx * dx, n + 1) / cnt, np.bincount(cid, dy * dy, n + 1) / cnt
    sxy = np.bincount(cid, dx * dy, n + 1) / cnt
    tr, det = sxx + syy, sxx * syy - sxy * sxy
    disc = np.sqrt(np.maximum(tr * tr / 4 - det, 0))
    elong = np.sqrt((tr / 2 + disc) / np.maximum(tr / 2 - disc, 1e-6))
    small = (cnt < area0 * H * W) & (elong < sc_.get("elong", 3.0))
    small[0] = False
    tone[sh & small[comp]] = to
    print(f"    shade_clean: tone {tv0}: {n} regions on snow, {int(small[1:].sum())} set to mid tone")


def labels(sc, style, m):
    H, W = sc.dist.shape
    lab = np.zeros((H, W), np.uint8)
    terr = ~np.isnan(sc.dist)
    mat = materials(sc, m)
    lam = light(sc, style["sun_az"], style["sun_alt"])
    tone = np.digitize(lam, style["tone_edges"]).astype(np.int16)  # 0 shadow,1 mid,2 lit
    if "shadow_below" in style:                            # dawn: only the high ground is sunlit
        # the earth-shadow line follows the ground (ribs catch light lower, gullies stay dark), not a ruler
        thr = np.full((H, W), float(style["shadow_below"]))
        amp = style.get("shadow_amp", 0.0)
        if amp:
            la, lo = np.nan_to_num(sc.lat), np.nan_to_num(sc.lon)
            k = 2 * math.pi / 0.004                        # ~400 m waves
            thr = thr + amp * (0.6 * np.sin(lo * k + 1.3) + 0.5 * np.cos(la * k * 1.37 + 0.4)
                               + 0.4 * np.sin((la + lo) * k * 2.3))
            thr = thr - amp * 0.9 * np.clip(lam - 0.5, 0, 1)    # east-facing ribs stay lit lower
        if style.get("shadow_tilt"):
            # cycle 7: from a viewpoint at the shadow height a level line reads as a ruler across the frame;
            # tilt it (metres from the left edge to the right) so the earth shadow climbs the walls on a slant
            thr = thr + style["shadow_tilt"] * (np.arange(W)[None, :] / W - 0.5)
        tone[np.nan_to_num(sc.h, nan=0) < thr] = 0
    if "tone_smooth" in m:
        # cycle 7: granite walls read as ragged light/shade patches; a box-vote over k of the frame width
        # merges them into a few clean faces (only on the listed materials)
        from scipy import ndimage as ndi
        ts = m["tone_smooth"]
        k = max(3, int(ts.get("k", 0.02) * W))
        sel = np.isin(mat, ts.get("mats", [ROCK])) & terr
        votes = np.stack([ndi.uniform_filter(((tone == v) & sel).astype(np.float32), k, mode="nearest")
                          for v in range(3)])
        tone[sel] = np.argmax(votes, axis=0).astype(np.int16)[sel]
    for mi, tv in m.get("flat_tone", {}).items():          # calm materials: one tone (no mottling)
        tone[mat == mi] = tv
    if "shade_clean" in m:
        # small rounded shadow patches on snow read as camouflage blobs: give compact shadow regions under
        # `area` (fraction of the frame) the mid tone, keep big shadowed faces and long gully strips
        from scipy import ndimage as ndi
        sc_ = m["shade_clean"]
        # cycle 6: optionally also compact LIT patches on snow (white blobs) -> mid tone, with their own area
        passes = [(0, sc_.get("area", 0.006))] + ([(2, sc_["lit_area"])] if "lit_area" in sc_ else [])
        for tv0, area0 in passes:
            _shade_clean_pass(ndi, sc_, terr, mat, tone, tv0, area0, H, W)
        if "mid_area" in sc_:
            # cycle 14 (opt-in): compact MID patches inside lit snow (round holes) -> lit tone
            _shade_clean_pass(ndi, sc_, terr, mat, tone, 1, sc_["mid_area"], H, W, to=2)
    hz = np.digitize(np.nan_to_num(sc.dist, nan=1e9), np.array(m["haze_km"]) * 1000.0).astype(np.int16)
    hz = np.clip(hz, 0, NH - 1)
    t = 1 + (mat * 3 + tone) * NH + hz
    lab[terr] = t[terr].astype(np.uint8)
    lab[terr & (mat == WATER)] = WATER_L
    # sky: a few bands of UNEQUAL height, measured from the skyline up (narrow at the skyline, the top
    # band wide and flat), so the sky reads as a designed WPA stencil and not as stripes
    skyline = np.full(W, sc.rows_ang[-1])
    has = terr.any(axis=0)
    top_terr = np.argmax(terr, axis=0)
    skyline[has] = sc.rows_ang[top_terr[has]]
    a_lo = float(np.percentile(skyline, 3))                # the lowest open sky (the true horizon side)
    a_top = float(sc.rows_ang[0])
    fr = np.array(sky_frac(style))
    edges = a_lo + fr * (a_top - a_lo)
    band = np.digitize(sc.rows_ang, edges)
    sky = np.broadcast_to((SKY0 + band)[:, None], (H, W))
    lab[~terr] = sky[~terr]
    return lab


def shore_bank(img, color, top_frac, seed, tuft_color=None, tufts=True, lip=None, heads=None):
    """Flat near-shore bank along the bottom edge with grass/reed tufts (poster foreground).

    The bank is a gently undulating polygon; tufts are clusters of thin
    tapered blades. Drawn at render scale, anti-aliased by the downsample.
    """
    W, H = img.size
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    xs = np.linspace(0, W, 64)
    ph = rng.uniform(0, 6.28, 3)
    y = H * top_frac + H * 0.012 * (np.sin(xs / W * 5.1 + ph[0]) + 0.6 * np.sin(xs / W * 11.3 + ph[1])
                                     + 0.8 * (xs / W - 0.5))
    pts = [(0, H + 2)] + [(float(a), float(b)) for a, b in zip(xs, y)] + [(W, H + 2)]
    if lip:
        dr.polygon([(px, py - H * 0.006) for px, py in pts], fill=lip)
    dr.polygon(pts, fill=color)
    if tufts:
        tc = tuft_color or color
        n = int(W / 26)
        for _ in range(n):
            x0 = rng.uniform(0, W)
            base = float(np.interp(x0, xs, y)) + H * 0.01
            hgt = H * rng.uniform(0.02, 0.05) * (1.4 if rng.random() < 0.2 else 1.0)
            for _b in range(rng.integers(5, 11)):
                lean = rng.normal(0, 0.35) + 0.15
                wb = H * 0.0035 * rng.uniform(0.6, 1.2)
                hb = hgt * rng.uniform(0.55, 1.0)
                xb = x0 + rng.normal(0, H * 0.008)
                tip = (xb + lean * hb, base - hb)
                dr.polygon([(xb - wb, base), (xb + wb, base), tip], fill=tc)
                if heads and rng.random() < 0.12:
                    r = H * 0.0042 * rng.uniform(0.8, 1.25)
                    dr.ellipse([tip[0] - r, tip[1] - r, tip[0] + r, tip[1] + r], fill=heads)
    return img


def clumped_tufts(img, color, top_frac, seed, n_clumps=14):
    """Cycle 13 (auditor: 'a uniform row of near-identical spiky tufts along one line'): grass in clumps of very
    different size and height with open gaps between them, some set lower (nearer) and taller. Call after
    shore_bank(..., tufts=False) with the same top_frac and seed so the tufts stand on the bank's own line."""
    W, H = img.size
    rng = np.random.default_rng(seed)
    xs = np.linspace(0, W, 64)
    ph = rng.uniform(0, 6.28, 3)                          # same draw order as shore_bank -> same bank line
    y = H * top_frac + H * 0.012 * (np.sin(xs / W * 5.1 + ph[0]) + 0.6 * np.sin(xs / W * 11.3 + ph[1])
                                     + 0.8 * (xs / W - 0.5))
    dr = ImageDraw.Draw(img)
    r2 = np.random.default_rng(seed + 1000)
    cx = np.sort(r2.uniform(-0.02, 1.02, n_clumps))
    for c in cx:
        width = W * r2.choice([r2.uniform(0.01, 0.025), r2.uniform(0.03, 0.06), r2.uniform(0.07, 0.11)], p=[0.4, 0.4, 0.2])
        near = r2.uniform(0, 1)
        hmax = H * (0.025 + 0.045 * near) * r2.uniform(0.8, 1.2)
        nb = int(width / (H * 0.0045)) + 3
        for _b in range(nb):
            u = r2.uniform(-1, 1)
            x0 = c * W + u * width / 2
            base = float(np.interp(x0, xs, y)) + H * (0.008 + 0.02 * near)
            hb = hmax * (1 - 0.55 * abs(u)) * r2.uniform(0.5, 1.0)      # taller in the clump's middle
            lean = (r2.normal(0, 0.3) + 0.4 * u) * hb * 0.4
            wb = H * 0.0035 * r2.uniform(0.6, 1.2)
            dr.polygon([(x0 - wb, base), (x0 + wb, base), (x0 + lean, base - hb)], fill=color)
    return img


def despeckle(lab, min_area):
    """Replace every connected region smaller than min_area px by its nearest large neighbour."""
    from scipy import ndimage
    small = np.zeros(lab.shape, bool)
    for v in np.unique(lab):
        comp, n = ndimage.label(lab == v)
        if n == 0:
            continue
        sizes = np.bincount(comp.ravel())
        sizes[0] = min_area
        small |= sizes[comp] < min_area
    if not small.any():
        return lab
    idx = ndimage.distance_transform_edt(small, return_distances=False, return_indices=True)
    return lab[idx[0], idx[1]]


def mode_clean(lab, size):
    im = Image.fromarray(lab, "L")
    im = im.filter(ImageFilter.ModeFilter(size))
    return np.asarray(im).copy()


def mix(c, d, t):
    return tuple(int(round(c[i] * (1 - t) + d[i] * t)) for i in range(3))


def sky_frac(style):
    """Band edges as fractions of the sky height above the skyline: night 3 bands, day 4."""
    return style.get("sky_frac", [0.10, 0.30] if style.get("stars") else [0.07, 0.19, 0.40])


def sky_colours(style):
    """The few sky inks (skyline first). Picked from the style's 8-step ramp unless given."""
    if "sky_inks" in style:
        return style["sky_inks"]
    nb = len(sky_frac(style)) + 1
    pick = style.get("sky_pick", [0, 2, 4, 6] if nb == 4 else [1, 4, 7])
    return [style["sky"][i] for i in pick]


def sky_gradient(sc, style, lab, ss=2.0):
    """One smooth sky per image (cycle 4: the stepped WPA bands read as unfinished stripes).

    Returns an (H, W, 3) float sky: the sky inks as stops from the lowest open skyline (0) to the frame top
    (1), joined by a monotone cubic so there are no kinks (Mach bands) at the stops, plus an optional soft
    moon glow. Dithered later with +-1 LSB noise so 8-bit steps never show."""
    from scipy.interpolate import PchipInterpolator
    H, W = lab.shape
    sky = lab >= SKY0
    has = (~sky).any(axis=0)
    top_terr = np.argmax(~sky, axis=0)
    skyline = np.full(W, float(sc.rows_ang[-1]))
    skyline[has] = sc.rows_ang[top_terr[has]]
    a_lo = float(np.percentile(skyline, 3))
    a_top = float(sc.rows_ang[0])
    inks = np.array(style.get("sky_grad") or sky_colours(style), np.float64)
    if "sky_stops" in style:
        pos = list(style["sky_stops"])
    else:
        fr = list(sky_frac(style))
        pos = [0.0] + [(fr[i] + fr[i + 1]) / 2 for i in range(len(fr) - 1)] + [1.0]
        if len(pos) != len(inks):
            pos = list(np.linspace(0, 1, len(inks)) ** 1.5)
    t = np.clip((np.asarray(sc.rows_ang, np.float64) - a_lo) / max(1e-6, a_top - a_lo), 0, 1)
    rows = PchipInterpolator(np.array(pos), inks, axis=0)(t)          # (H, 3)
    out = np.broadcast_to(rows[:, None, :], (H, W, 3)).astype(np.float32).copy()
    if style.get("moon") and style.get("moon_glow", True):
        mx, my_ = moon_screen(sc, style)
        R = style["moon"][2] * ss
        yy, xx = np.ogrid[:H, :W]
        d = np.sqrt((xx - mx) ** 2 + (yy - my_) ** 2) / max(1.0, R)
        g = np.exp(-np.maximum(d - 1.0, 0) / style.get("glow_r", 9.0)) * style.get("glow_amt", 0.55)
        gc = np.array(style.get("glow_col", style.get("moon_halo", (90, 90, 140))), np.float32)
        out = out * (1 - g[..., None]) + gc * g[..., None]
        if style.get("halo2"):                         # a tight pale halo ring hugging the disc
            h2 = style["halo2"]
            g2 = np.exp(-np.maximum(d - 1.0, 0) / h2["r"]) * h2["amt"]
            c2 = np.array(h2["col"], np.float32)
            out = out * (1 - g2[..., None]) + c2 * g2[..., None]
    return out


def dither(rgb, seed=1, amp=1.0):
    """Triangular +-amp LSB noise (fixed seed) so smooth gradients never band at 8 bit."""
    rng = np.random.default_rng(seed)
    n = (rng.random(rgb.shape[:2], np.float32) - rng.random(rgb.shape[:2], np.float32)) * amp
    return rgb + n[..., None]


def moonlit(style, **over):
    """Cycle 4 house night (poster notes sec. 5, Hasui ex-9 / Yoshida ex-12): a blue-teal moonlit palette
    instead of the day tinted violet. Moonlit snow is the lightest value (cool off-white, never #fff),
    shadow snow is the sky's hue a step down, rock and forest near-black blue, one warm accent (windows)."""
    if NIGHT_DESIGN == "indigo":
        return moonlit_indigo(style, **over)
    s = dict(style)
    # more of the moon-side faces take the lit snow ink (the moonlit snow is the night's lightest value)
    s["tone_edges"] = [min(style["tone_edges"][0], 0.42), min(style["tone_edges"][1], 0.72)]
    s.update(
        sky=[(64, 90, 112), (52, 78, 102), (40, 64, 92), (32, 54, 82), (24, 42, 70), (20, 34, 60),
             (16, 28, 52), (14, 24, 46)],
        sky_grad=[(66, 92, 114), (40, 64, 92), (22, 40, 66), (13, 24, 45)], sky_stops=[0.0, 0.12, 0.42, 1.0],
        haze=(56, 80, 104), star=(236, 238, 226),
        moon_col=(246, 242, 222), moon_halo=(84, 112, 136), glow_col=(92, 122, 146), glow_amt=0.5, glow_r=7.0,
        water=(22, 38, 58), ripple=(150, 172, 190),
        bank=(8, 14, 22), tuft=(16, 26, 36), heads=(120, 140, 158),
        tree=(8, 14, 20), crest=(10, 16, 24), crest_lit=(22, 32, 44), string=(8, 12, 20),
    )
    pal = dict(snow=[(86, 108, 136), (150, 172, 192), (214, 226, 232)],
               rock=[(24, 34, 50), (36, 50, 68), (54, 72, 92)],
               forest=[(12, 20, 28), (16, 26, 36), (22, 34, 46)],
               grass=[(20, 32, 40), (28, 42, 52), (38, 54, 64)])
    s["pal"] = {k: pal[k] for k in style["pal"]}
    if "cloud" in style:
        cl = [(176, 194, 206), (124, 146, 166), (92, 112, 136)]
        s["cloud"] = cl[:len(style["cloud"])]
    if "field" in style:
        s["field"] = [(32, 46, 56), (24, 36, 46), (18, 28, 38)][:len(style["field"])]
    if "flags" in style:
        s["flags"] = [(46, 64, 92), (96, 110, 124), (80, 58, 70), (44, 70, 72), (100, 92, 78)]
    if "lights" in style:
        sp = style["lights"]
        s["lights"] = [dict(x, glow=(46, 56, 64)) for x in sp] if isinstance(sp, list) else dict(sp, glow=(46, 56, 64))
    s.update(over)
    return s


NIGHT_DESIGN = os.environ.get("TERRAIN_NIGHT", "indigo")   # "teal" = the cycle-4..13 night


def moonlit_indigo(style, **over):
    """Cycle 14 night poster (blind reviews: the teal-grey night lost 0-12 as "a darkened day"). A deliberate
    indigo-to-violet sky with a lighter violet band at the horizon, a moon ~1.7x larger with a soft halo,
    moon-facing snow the lightest value (near white, cool), shade snow and faces a deep saturated blue,
    rock and forest violet-black, and warm lit windows as the one accent."""
    s = dict(style)
    s["tone_edges"] = [min(style["tone_edges"][0], 0.40), min(style["tone_edges"][1], 0.70)]
    s.update(
        sky=[(84, 84, 156), (68, 68, 142), (54, 54, 126), (42, 42, 108), (32, 32, 92), (26, 26, 78),
             (20, 20, 64), (16, 16, 52)],
        sky_grad=[(92, 88, 160), (56, 54, 128), (30, 30, 88), (15, 15, 48)], sky_stops=[0.0, 0.10, 0.40, 1.0],
        haze=(72, 72, 142), star=(252, 248, 228), n_stars=max(110, style.get("n_stars", 90)),
        moon_col=(252, 246, 222), moon_halo=(96, 94, 168), glow_col=(124, 120, 196), glow_amt=0.6, glow_r=4.5,
        halo2=dict(col=(176, 172, 226), amt=0.42, r=0.55),
        water=(28, 30, 82), ripple=(170, 172, 230),
        bank=(10, 10, 30), tuft=(20, 22, 48), heads=(140, 140, 196),
        tree=(10, 10, 28), crest=(12, 12, 34), crest_lit=(30, 32, 66), string=(10, 10, 28),
    )
    if style.get("moon"):
        az, alt, r = style["moon"]
        s["moon"] = (az, alt, r * style.get("moon_scale", 1.7))
    pal = dict(snow=[(96, 104, 182), (184, 190, 236), (238, 240, 252)],
               rock=[(30, 30, 72), (46, 46, 96), (72, 74, 130)],
               forest=[(14, 16, 42), (20, 24, 54), (28, 32, 68)],
               grass=[(20, 24, 52), (28, 32, 64), (40, 44, 82)])
    s["pal"] = {k: pal[k] for k in style["pal"]}
    if "cloud" in style:
        cl = [(188, 190, 232), (134, 136, 200), (96, 98, 164)]
        s["cloud"] = cl[:len(style["cloud"])]
    if "field" in style:
        s["field"] = [(36, 40, 76), (28, 30, 62), (20, 22, 50)][:len(style["field"])]
    if "flags" in style:
        s["flags"] = [(52, 64, 120), (104, 106, 140), (92, 58, 84), (48, 74, 96), (108, 96, 90)]
    if "lights" in style:
        sp = style["lights"]
        s["lights"] = [dict(x, glow=(66, 54, 84)) for x in sp] if isinstance(sp, list) else dict(sp, glow=(66, 54, 84))
    s.update(over)
    return s


def build_lut(style):
    lut = np.zeros((256, 3), np.uint8)
    pal = style["pal"]
    for mat_i, key in enumerate(["snow", "rock", "forest", "grass", "water"]):
        tones = pal.get(key, pal["rock"])
        for tone in range(3):
            for hz in range(NH):
                amt = style["haze_amt"][hz] * (style.get("snow_haze", 0.5) if key == "snow" else 1.0)
                c = mix(tones[tone], style["haze"], amt)
                lut[1 + (mat_i * 3 + tone) * NH + hz] = c
    for i, c in enumerate(sky_colours(style)):
        lut[SKY0 + i] = c
    lut[WATER_L] = style.get("water", (0, 0, 0))
    return lut


def moon_screen(sc, style):
    """Moon centre in render pixels (moon_xy composition override, else from its azimuth/altitude)."""
    W, H = sc.W, sc.H
    maz, malt, _mr = style["moon"]
    mx = W / 2 + ((maz - sc.az_c + 180) % 360 - 180) * sc.ppx
    my_ = sc.hy - malt * sc.ppy
    if "moon_xy" in style:
        mx, my_ = style["moon_xy"][0] * W, style["moon_xy"][1] * H
    return mx, my_


def draw_lights(img, sc, lab, ss, spec):
    """Lit windows / headlamps: small warm specks in a few irregular clusters on gentle low ground.

    spec: n (total), clusters, dmin/dmax (m), hmax (m), slope_max (deg), xmin/xmax (frac), radius (render px),
    colour, seed, line (optional: list of (x, y) fractions for a headlamp file along a path)."""
    W, H = img.size
    rng = np.random.default_rng(spec.get("seed", 3))
    terr = (lab >= 1) & (lab < WATER_L)
    d = np.nan_to_num(sc.dist, nan=1e12)
    h = np.nan_to_num(sc.h, nan=1e9)
    ok = terr & (d > spec.get("dmin", 0)) & (d < spec.get("dmax", 1e12)) & (h < spec.get("hmax", 1e9)) \
        & (np.nan_to_num(sc.slope, nan=90) < spec.get("slope_max", 12))
    x0, x1 = int(spec.get("xmin", 0) * W), int(spec.get("xmax", 1) * W)
    ok[:, :x0] = False
    ok[:, x1:] = False
    # keep a margin from the region edge so no speck touches the sky or water
    from scipy import ndimage
    ok = ndimage.binary_erosion(ok, iterations=int(3 * ss))
    ys, xs = np.nonzero(ok)
    dr = ImageDraw.Draw(img)
    col, glow = spec.get("colour", (255, 214, 140)), spec.get("glow")
    pts = []
    if len(ys) and spec.get("clusters", 5) > 0:
        nc = spec.get("clusters", 5)
        cidx = rng.choice(len(ys), size=min(nc, len(ys)), replace=False)
        per = rng.dirichlet(np.ones(len(cidx)) * 1.5) * spec.get("n", 30)
        rad = spec.get("radius", 30) * ss
        for ci, k in zip(cidx, per):
            cy, cx = ys[ci], xs[ci]
            near = np.nonzero((np.abs(ys - cy) < rad * 0.35) & (np.abs(xs - cx) < rad))[0]
            if not len(near):
                continue
            for j in rng.choice(near, size=min(len(near), max(1, int(round(k)))), replace=False):
                pts.append((xs[j], ys[j]))
    for fx, fy in spec.get("line", []):
        pts.append((fx * W, fy * H))
    for fx, fy, n, rx in spec.get("groups", []):        # hand-placed villages (fractions of the frame)
        for _ in range(n):
            pts.append(((fx + rng.normal(0, rx * 0.5)) * W, (fy + rng.normal(0, rx * 0.12)) * H))
    for x, y in pts:
        w_ = ss * rng.uniform(0.9, 1.6)
        h_ = ss * rng.uniform(0.8, 1.2)
        if glow:
            dr.ellipse([x - w_ * 2.2, y - h_ * 2.2, x + w_ * 2.2, y + h_ * 2.2], fill=glow)
        dr.rectangle([x - w_, y - h_, x + w_, y + h_], fill=col)
    return img


def squash_land(lab, sc, ya_frac, c, flood=False):
    """Poster licence for lake scenes: squeeze the land between the mountain's foot (ya_frac*H) and the
    lake's far shore by c, and give the freed rows to the lake. Returns the new labels and a scene proxy
    whose per-pixel arrays follow the same row map (lights and the mirror stay consistent)."""
    import types
    H, W = lab.shape
    wat = lab == WATER_L
    rows = np.nonzero(wat.mean(axis=1) > 0.5)[0]
    if not len(rows):
        return lab, sc
    yw = int(rows.min())
    ya = int(ya_frac * H)
    L = yw - ya
    Lc = int(round(L * c))
    delta = L - Lc
    idx = np.arange(H)
    y = np.arange(H)
    mid = (y >= ya) & (y < ya + Lc)
    idx[mid] = ya + ((y[mid] - ya) / c).astype(int)
    ins = (y >= ya + Lc) & (y < ya + Lc + delta)
    idx[ins] = yw + 1
    rest = y >= ya + Lc + delta
    idx[rest] = y[rest]
    idx = np.clip(idx, 0, H - 1)
    p = types.SimpleNamespace(**sc.__dict__)
    for a in ("dist", "h", "slope", "aspect", "lat", "lon"):
        setattr(p, a, getattr(sc, a)[idx])
    out = lab[idx]
    out[ins] = WATER_L                                   # the freed rows are open water in every column
    if flood:                                            # near-shore slivers under the lake become water too
        out[rest] = np.where(out[rest] < SKY0, WATER_L, out[rest])
    return out, p


def render(sc, style, m, out_size, ss, path, extras=None, log=print):
    if style.get("moon_light") and style.get("moon"):
        # designed night: the face turned toward the moon is the lit one (moon-side light, not noon's)
        mx, _ = moon_screen(sc, style)
        # a moon at the frame edge is ~80 deg off the view axis (side light), so the moon-side face is lit
        off = (mx / sc.W - sc.summit_x) / 0.5 * style.get("moon_spread", 80.0)
        style = dict(style, sun_az=float(sc.az_s + off))
        log(f"    moon light from az {style['sun_az']:.0f}")
    lab = labels(sc, style, m)
    if m.get("squash"):
        lab, sc = squash_land(lab, sc, *m["squash"])
    lab = mode_clean(lab, m.get("mode", 5) if ss >= 2 else 3)
    lab = mode_clean(lab, 3)
    lab = despeckle(lab, int(m.get("min_area", 260) * ss * ss / 4))
    lut = build_lut(style)
    rgb = lut[lab].astype(np.float32)
    H, W = lab.shape
    sky0 = lab >= SKY0
    if style.get("sky_smooth", True):                   # cycle 4: one smooth dithered sky, no stripes
        rgb[sky0] = sky_gradient(sc, style, lab, ss)[sky0]
    # lake: mirrored scene about the lake's horizon, tinted and darkened
    wat = lab == WATER_L
    if wat.any():
        ang_lake = elevation_angle(sc.lake, 1e5, sc.h0)  # far lake level, ~horizon dip
        my = sc.hy - ang_lake * sc.ppy
        ys, xs = np.nonzero(wat)
        k = m.get("refl_k", 1.0)
        top = np.full(W, H - 1)
        np.minimum.at(top, xs, ys)
        if m.get("refl_fit"):
            # poster mirror about the far shore line (each column's top water row): the water from the shore
            # down to refl_fit*H shows the whole scene up to just above the summit (the cone's mirror)
            s_row = sc.hy - sc.summit_ang * sc.ppy
            ax = float(np.median(top[top < H - 1])) if (top < H - 1).any() else my
            k = (ax - (s_row - 0.03 * H)) / max(1.0, m["refl_fit"] * H - ax)
            my = ax
        yr = np.clip(np.round(my - (ys - my) * k).astype(int), 0, H - 1)
        src = rgb[yr, xs]
        src_lab = lab[yr, xs]
        shore_col = rgb[np.clip(top - 2, 0, H - 1), np.arange(W)]
        # smooth the shore colour along x so single dark columns do not streak down the water
        from scipy.ndimage import median_filter
        shore_col = median_filter(shore_col, size=(int(61 * ss), 1), mode="nearest")
        shore = shore_col[xs]
        src = np.where((src_lab == WATER_L)[:, None], shore, src)
        wt = np.array(style["water"], np.float32)
        refl = src * (1 - style["water_mix"]) + wt * style["water_mix"]
        rgb[ys, xs] = refl * style.get("water_dark", 0.92)
        # flat ripple strokes: a few horizontal light lines in the water
        rng = np.random.default_rng(7)
        rip = np.zeros((H, W), bool)
        y_top = int(ys.min())
        for _ in range(int(W / style.get("ripple_every", 60))):
            yy = rng.integers(y_top + 2, H - 2)
            depth = (yy - y_top) / max(1, H - y_top)
            ln = int(W * rng.uniform(0.02, 0.07) * (0.4 + depth))
            xx = rng.integers(0, W - ln)
            th = max(1, int(ss * (0.6 + 1.4 * depth)))
            rip[yy:yy + th, xx:xx + ln] = True
        rip &= wat
        rgb[rip] = rgb[rip] * 0.6 + np.array(style["ripple"], np.float32) * 0.4
    if style.get("sky_smooth", True):
        grad = sky0 | (lab == WATER_L)
        rgb[grad] = dither(rgb, seed=1, amp=1.0)[grad]
    img = Image.fromarray(np.clip(np.round(rgb), 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)
    sky = lab >= SKY0
    if style.get("stars"):
        rng = np.random.default_rng(11)
        n = style.get("n_stars", 90)                       # few, small (poster notes: 20-80 on 1280x820)
        xs = rng.integers(0, W, n)
        ys = (rng.random(n) ** 1.6 * H * 0.75).astype(int)
        br = rng.random(n)
        for x, y, b in zip(xs, ys, br):
            r = ss * (0.5 + 0.9 * b ** 3)
            if not sky[min(H - 1, int(y + r + 1)), x] or not sky[max(0, int(y - r - 1)), x]:
                continue
            c = mix(style["sky"][-1], style["star"], 0.45 + 0.55 * b)
            dr.ellipse([x - r, y - r, x + r, y + r], fill=c)
    if style.get("moon"):
        maz, malt, mr = style["moon"]
        mx = W / 2 + ((maz - sc.az_c + 180) % 360 - 180) * sc.ppx
        my_ = sc.hy - malt * sc.ppy
        if "moon_xy" in style:                             # composition: keep the moon out of the title zone
            mx, my_ = style["moon_xy"][0] * W, style["moon_xy"][1] * H
        R = mr * ss
        if not (style.get("sky_smooth", True) and style.get("moon_glow", True)):
            dr.ellipse([mx - R * 1.9, my_ - R * 1.9, mx + R * 1.9, my_ + R * 1.9], fill=style["moon_halo"])
        dr.ellipse([mx - R, my_ - R, mx + R, my_ + R], fill=style["moon_col"])
        # re-stamp terrain over the halo so the moon sits behind the mountain
        arr = np.asarray(img).copy()
        base = np.clip(rgb, 0, 255).astype(np.uint8)
        arr[~sky] = base[~sky]
        img = Image.fromarray(arr, "RGB")
        # moon path on the water: short horizontal light strokes under the moon, widening toward us
        wat = lab == WATER_L
        if wat.any() and style.get("moon_path", True):
            rng = np.random.default_rng(5)
            dr = ImageDraw.Draw(img)
            ys_w = np.nonzero(wat[:, int(np.clip(mx, 0, W - 1))])[0]
            if len(ys_w) and style.get("moon_path_style", "broken") == "broken":
                # cycle 10 (blind reviews marked down "moon glitter as a ladder of separate bars"): ONE continuous
                # path that tapers toward the horizon and breaks into short staggered dashes at its edges: every
                # row is filled (no regular gaps), each row of dashes shifted by a random offset so no grid shows
                y0, y1 = int(ys_w.min()), int(ys_w.max())
                cell_h = max(2, int(round(1.5 * ss)))
                cell_w = max(4, int(R * 0.45))
                arr = np.asarray(img).astype(np.float32)
                col = np.array(mix(style["water"], style["moon_col"], 0.55), np.float32)
                xs_all = np.arange(W, dtype=np.float32)
                for yy in range(y0 + 1, y1 + 1, cell_h):
                    dpt = (yy - y0) / max(1, y1 - y0)
                    half = R * (0.4 + 3.2 * dpt)
                    xc = mx + R * 0.25 * math.sin(yy / (6.0 * ss) + 0.7)
                    shift = rng.uniform(0, cell_w)
                    cells = np.floor((xs_all - xc + shift) / cell_w).astype(np.int64)
                    ru = rng.random(int(cells.max() - cells.min()) + 2)[cells - cells.min()]
                    dx = np.abs(xs_all - xc) / half
                    keep = (ru < np.clip(1.05 - dx, 0, 0.92)) & (dx < 1.0)
                    for r in range(yy, min(yy + cell_h, y1 + 1)):
                        m = keep & wat[r]
                        arr[r, m] = arr[r, m] * 0.45 + col * 0.55
                img = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
            elif len(ys_w) and style.get("moon_path_style") == "shimmer":
                # cycle 17: the dense path read as a white conifer standing in the lake at thumbnail size: a very
                # faint, BROAD shimmer instead: sparse thin dashes scattered wide under the moon (spread grows
                # toward us), low opacity, so no vertical column forms
                y0, y1 = int(ys_w.min()), int(ys_w.max())
                arr = np.asarray(img).astype(np.float32)
                col = np.array(style["moon_col"], np.float32)
                a = style.get("shimmer_alpha", 0.2)
                step = max(2, int(round(2.2 * ss)))
                th = max(1, int(round(0.9 * ss)))
                for yy in range(y0 + 2, y1 - th, step):
                    dpt = (yy - y0) / max(1, y1 - y0)
                    spread = R * (3.0 + 7.0 * dpt)
                    for _ in range(rng.poisson(0.9)):
                        xc = mx + rng.normal(0, spread)
                        half = R * rng.uniform(0.25, 0.9) * (0.6 + 0.8 * dpt)
                        fall = math.exp(-0.5 * ((xc - mx) / spread) ** 2)
                        xa, xb = int(max(0, xc - half)), int(min(W - 1, xc + half))
                        if xb <= xa:
                            continue
                        blk = arr[yy:yy + th, xa:xb]
                        m = wat[yy:yy + th, xa:xb]
                        k = a * (0.5 + 0.5 * fall)
                        blk[m] = blk[m] * (1 - k) + col * k
                img = Image.fromarray(np.clip(np.round(arr), 0, 255).astype(np.uint8), "RGB")
            elif len(ys_w):
                y0, y1 = int(ys_w.min()), int(ys_w.max())
                for yy in range(y0 + 2, y1, max(2, int(3 * ss))):
                    if rng.random() < 0.45:
                        continue
                    dpt = (yy - y0) / max(1, y1 - y0)
                    half = R * (0.6 + 2.2 * dpt) * rng.uniform(0.4, 1.0)
                    xc = mx + rng.normal(0, R * 0.4)
                    xa, xb = int(max(0, xc - half)), int(min(W - 1, xc + half))
                    if wat[yy, xa:xb].mean() > 0.9 if xb > xa else False:
                        dr.rectangle([xa, yy, xb, yy + max(1, int(ss * 0.8))],
                                     fill=mix(style["water"], style["moon_col"], 0.55))
    if style.get("lights"):
        specs = style["lights"] if isinstance(style["lights"], list) else [style["lights"]]
        for spec in specs:
            if not spec.get("after"):
                img = draw_lights(img, sc, lab, ss, spec)
    if extras:
        img = extras(img, sc, lab, ss)
    if style.get("lights"):                              # lights over the extras' foreground (fields, banks)
        for spec in specs:
            if spec.get("after"):
                img = draw_lights(img, sc, lab, ss, spec)
    img = img.resize(out_size, Image.LANCZOS, reducing_gap=None) if img.size != out_size else img
    img.save(path)
    log(f"  wrote {path}")
    return img
