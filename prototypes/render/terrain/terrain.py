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

OUT = "/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-terrain"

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
        g = self.view.get("ground")
        if g is None:
            g = float(self.D(np.array([self.view["lat"]]), np.array([self.view["lon"]]))[0])
        self.h0 = g + self.view.get("eye", 1.7)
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
    snow = m.get("snow")
    if snow:
        sm = SnowModel(snow, snow.get("seed", 1), sc.cfg["lat"], sc.cfg["lon"])
        ok = terr
        s = np.zeros((H, W), bool)
        s[ok] = sm.is_snow(sc.lat[ok], sc.lon[ok], h[ok], sl[ok], sc.aspect[ok])
        mat[s] = SNOW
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


def labels(sc, style, m):
    H, W = sc.dist.shape
    lab = np.zeros((H, W), np.uint8)
    terr = ~np.isnan(sc.dist)
    mat = materials(sc, m)
    lam = light(sc, style["sun_az"], style["sun_alt"])
    tone = np.digitize(lam, style["tone_edges"]).astype(np.int16)  # 0 shadow,1 mid,2 lit
    if "shadow_below" in style:                            # dawn: only the high ground is sunlit
        tone[np.nan_to_num(sc.h, nan=0) < style["shadow_below"]] = 0
    hz = np.digitize(np.nan_to_num(sc.dist, nan=1e9), np.array(m["haze_km"]) * 1000.0).astype(np.int16)
    hz = np.clip(hz, 0, NH - 1)
    t = 1 + (mat * 3 + tone) * NH + hz
    lab[terr] = t[terr].astype(np.uint8)
    lab[terr & (mat == WATER)] = WATER_L
    # sky bands by angle above the horizon
    edges = np.array(style["sky_edges"])                   # degrees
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
    for i, c in enumerate(style["sky"]):
        lut[SKY0 + i] = c
    lut[WATER_L] = style.get("water", (0, 0, 0))
    return lut


def render(sc, style, m, out_size, ss, path, extras=None, log=print):
    lab = labels(sc, style, m)
    lab = mode_clean(lab, m.get("mode", 5) if ss >= 2 else 3)
    lab = mode_clean(lab, 3)
    lab = despeckle(lab, int(m.get("min_area", 260) * ss * ss / 4))
    lut = build_lut(style)
    rgb = lut[lab].astype(np.float32)
    H, W = lab.shape
    # lake: mirrored scene about the lake's horizon, tinted and darkened
    wat = lab == WATER_L
    if wat.any():
        ang_lake = elevation_angle(sc.lake, 1e5, sc.h0)  # far lake level, ~horizon dip
        my = sc.hy - ang_lake * sc.ppy
        ys, xs = np.nonzero(wat)
        yr = np.clip(np.round(2 * my - ys).astype(int), 0, H - 1)
        src = rgb[yr, xs]
        src_lab = lab[yr, xs]
        top = np.full(W, H - 1)
        np.minimum.at(top, xs, ys)
        shore = rgb[np.clip(top[xs] - 2, 0, H - 1), xs]
        src = np.where((src_lab == WATER_L)[:, None], shore, src)
        wt = np.array(style["water"], np.float32)
        refl = src * (1 - style["water_mix"]) + wt * style["water_mix"]
        rgb[ys, xs] = refl * style.get("water_dark", 0.92)
        # flat ripple strokes: a few horizontal light lines in the water
        rng = np.random.default_rng(7)
        rip = np.zeros((H, W), bool)
        y_top = int(ys.min())
        for _ in range(int(W / 60)):
            yy = rng.integers(y_top + 2, H - 2)
            depth = (yy - y_top) / max(1, H - y_top)
            ln = int(W * rng.uniform(0.02, 0.07) * (0.4 + depth))
            xx = rng.integers(0, W - ln)
            th = max(1, int(ss * (0.6 + 1.4 * depth)))
            rip[yy:yy + th, xx:xx + ln] = True
        rip &= wat
        rgb[rip] = rgb[rip] * 0.6 + np.array(style["ripple"], np.float32) * 0.4
    img = Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")
    dr = ImageDraw.Draw(img)
    sky = lab >= SKY0
    if style.get("stars"):
        rng = np.random.default_rng(11)
        n = int(W * H / 4200)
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
        R = mr * ss
        dr.ellipse([mx - R * 1.9, my_ - R * 1.9, mx + R * 1.9, my_ + R * 1.9], fill=style["moon_halo"])
        dr.ellipse([mx - R, my_ - R, mx + R, my_ + R], fill=style["moon_col"])
        # re-stamp terrain over the halo so the moon sits behind the mountain
        arr = np.asarray(img).copy()
        base = np.clip(rgb, 0, 255).astype(np.uint8)
        arr[~sky] = base[~sky]
        img = Image.fromarray(arr, "RGB")
    if extras:
        img = extras(img, sc, lab, ss)
    img = img.resize(out_size, Image.LANCZOS, reducing_gap=None) if img.size != out_size else img
    img.save(path)
    log(f"  wrote {path}")
    return img
