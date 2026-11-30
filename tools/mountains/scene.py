"""Ray-casting a real viewpoint into the 1600 x 900 design frame.

Projection: x is linear in azimuth (pxPerDegX = 1600 / fov), y is linear in
apparent elevation angle (pxPerDegY, which may exceed pxPerDegX: vertical
exaggeration). The renderer uses the same mapping, so trail points, ridges
and the summit all line up.

Layers are distance bands. A fixed band edge would slice straight through a
slope and draw a fake contour line, so every edge is "soft": per column it
moves (within a window) to the lowest point of the angle profile, i.e. to the
valley between two crests, and the choice is median-smoothed across columns.
"""
import math

import numpy as np

from geo import destination, elevation_angle, inverse, local_xy, wrap180

FRAME_W, FRAME_H = 1600, 900
NCOL = 401                      # ridge samples at x = i * 4
SUB = 4                         # ray-cast sub-columns per ridge sample (max-pooled)


class Projection:
    def __init__(self, az, fov, ppy, horizon_y):
        self.az = az % 360
        self.fov = fov
        self.ppx = FRAME_W / fov
        self.ppy = ppy
        self.horizon_y = horizon_y

    @property
    def exaggeration(self):
        return self.ppy / self.ppx

    def x(self, az):
        return FRAME_W / 2 + wrap180(np.asarray(az) - self.az) * self.ppx

    def y(self, ang):
        return self.horizon_y - np.asarray(ang) * self.ppy

    def az_of_x(self, x):
        return (self.az + (np.asarray(x) - FRAME_W / 2) / self.ppx) % 360

    def to_json(self):
        return {"azimuth": round(self.az, 2), "fov": round(self.fov, 2), "pxPerDegX": round(self.ppx, 3),
                "pxPerDegY": round(self.ppy, 3), "horizonY": round(self.horizon_y, 1)}


def ray_distances(d0, dmax, step_min, step_frac, fine=None):
    """Sample distances along a ray: max(step_min, step_frac * d), or fine[2]
    inside the fine window (fine = (d_from, d_to, step))."""
    d, cur = [], float(d0)
    while cur < dmax:
        d.append(cur)
        st = max(step_min, step_frac * cur)
        if fine is not None and fine[0] <= cur <= fine[1]:
            st = min(st, fine[2])
        cur += st
    d.append(dmax)
    return np.array(d)


class SnowModel:
    """Snow where the ground is high enough *and* not too steep.

    The snowline varies smoothly in space (a few long-wavelength sinusoids,
    deterministic per peak), rises on sun-facing slopes, and rises further
    with slope until rock faces steeper than `slope_max` never hold snow.
    """

    def __init__(self, cfg, seed, lat0, lon0):
        self.cfg = cfg
        self.lat0, self.lon0 = lat0, lon0
        rng = np.random.default_rng(seed)
        wl = cfg.get("wavelength_m", 1500.0)
        n = 5
        self.th = rng.uniform(0, 2 * math.pi, n)
        self.k = 2 * math.pi / (wl * rng.uniform(0.6, 1.6, n))
        self.ph = rng.uniform(0, 2 * math.pi, n)

    def noise(self, lat, lon):
        x, y = local_xy(lat, lon, self.lat0, self.lon0)
        s = np.zeros(np.shape(x))
        for th, k, ph in zip(self.th, self.k, self.ph):
            s = s + np.sin(k * (x * math.cos(th) + y * math.sin(th)) + ph)
        return s / math.sqrt(len(self.th) / 2)        # roughly unit variance

    def is_snow(self, lat, lon, h, slope, aspect):
        c = self.cfg
        line = c["line"] + c.get("amp", 100.0) * self.noise(lat, lon)
        sun_az = c.get("sun_az")                      # direction the sun comes from at noon
        if sun_az is not None:
            line = line + c.get("aspect_m", 0.0) * np.cos(np.radians(aspect - sun_az))
        lo, hi = c.get("slope_lo", 30.0), c.get("slope_max", 50.0)
        line = line + np.clip(slope - lo, 0, None) * c.get("slope_m_per_deg", 40.0)
        return (h > line) & (slope < hi)


def slope_aspect(dem, lat, lon, scale_m):
    """Slope (deg) and downslope aspect (deg from north) by central differences at scale_m."""
    dlat = scale_m / 111195.0
    dlon = dlat / np.cos(np.radians(lat))
    he = dem(lat, lon + dlon)
    hw = dem(lat, lon - dlon)
    hn = dem(lat + dlat, lon)
    hs = dem(lat - dlat, lon)
    gx = (he - hw) / (2 * scale_m)
    gy = (hn - hs) / (2 * scale_m)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    aspect = np.degrees(np.arctan2(-gx, -gy)) % 360
    return slope, aspect


def running_median(v, k):
    if k <= 1:
        return v.copy()
    h = k // 2
    p = np.concatenate([np.full(h, v[0]), v, np.full(h, v[-1])])
    win = np.lib.stride_tricks.sliding_window_view(p, k)
    return np.median(win, axis=1)


def raycast(dem, view_lat, view_lon, h0, proj, bands_m, step_min=10.0, step_frac=0.0015, fine=None,
            soft=0.25, smooth_split=41, split_mode="global", peak_band=None, snow=None, slope_scale=40.0, snow_gap_px=4.0,
            chunk=64, log=print):
    """Cast 1604 sub-column rays.

    Band edges are soft (see the module docstring); split_mode "global" picks one edge
    distance per band for the whole frame, "column" picks one per column (median-smoothed).

    Returns dict with
      best      (nbands, 1604) max elevation angle per band
      snow_low  (1604,) screen y of the snow cap's lower edge on the peak band (NaN = none)
      splits    (nbands + 1, 1604) per-column sample index of each band edge
      d         sample distances
    Sub-column c sits at x = c - 1.5, so ridge sample i (x = 4i) max-pools
    sub-columns 4i .. 4i+3 (x in [4i-1.5, 4i+1.5]).
    """
    xs = np.arange(NCOL * SUB) - 1.5
    az = proj.az_of_x(xs)
    d = ray_distances(bands_m[0], bands_m[-1], step_min, step_frac, fine)
    nd, nc = len(d), len(xs)
    nb = len(bands_m) - 1
    log(f"    ray-cast {nc} columns x {nd} distances ({nc * nd / 1e6:.1f} M samples)")
    ang = np.empty((nc, nd), dtype=np.float32)
    hh = np.empty((nc, nd), dtype=np.float32)
    for c0 in range(0, nc, chunk):
        lat, lon = destination(view_lat, view_lon, az[c0:c0 + chunk, None], d[None, :])
        h = dem(lat, lon)
        hh[c0:c0 + chunk] = h
        ang[c0:c0 + chunk] = elevation_angle(h, d[None, :], h0)

    # soft band edges: move each edge to the angle minimum (valley) inside its window
    softs = soft if isinstance(soft, (list, tuple)) else [soft] * (nb - 1)
    splits = np.zeros((nb + 1, nc), dtype=np.int64)
    splits[nb] = nd
    nominal = [int(np.searchsorted(d, b)) for b in bands_m]
    for k in range(1, nb):
        w = softs[k - 1]
        lo = int(np.searchsorted(d, bands_m[k] * (1 - w)))
        hi = int(np.searchsorted(d, bands_m[k] * (1 + w)))
        lo = max(lo, nominal[k - 1] + 2)
        hi = min(max(hi, lo + 1), nominal[k + 1] - 2)
        if w <= 0 or hi <= lo:
            splits[k] = nominal[k]
            continue
        seg = ang[:, lo:hi + 1]
        if split_mode == "column":
            s = lo + np.argmin(seg, axis=1)
            splits[k] = np.round(running_median(s.astype(float), smooth_split)).astype(np.int64)
        else:
            # one distance for the whole frame: where the terrain sits, on average, lowest above
            # each column's own valley floor. Per-column choices can flip a ridge between two
            # bands from one column to the next and leave a rectangular step in both layers.
            excess = seg - seg.min(axis=1, keepdims=True)
            splits[k] = lo + int(np.argmin(excess.mean(axis=0)))
    for k in range(1, nb + 1):
        splits[k] = np.maximum(splits[k], splits[k - 1] + 1)
    idx = np.arange(nd)[None, :]
    best = np.full((nb, nc), -90.0)
    arg = np.zeros((nb, nc), dtype=np.int64)
    for b in range(nb):
        m = (idx >= splits[b][:, None]) & (idx < splits[b + 1][:, None])
        a = np.where(m, ang, -90.0)
        arg[b] = a.argmax(axis=1)
        best[b] = a.max(axis=1)

    snow_low = np.full(nc, np.nan)
    if snow is not None and peak_band is not None:
        yy_all = proj.y(ang)
        s0, s1 = splits[peak_band], splits[peak_band + 1]
        cols, sams = [], []
        for c in range(nc):
            j0, j1 = int(s0[c]), int(s1[c])
            ap = ang[c, j0:j1]
            if len(ap) == 0:
                continue
            runmax = np.maximum.accumulate(ap)
            vis = np.nonzero(ap >= runmax - 1e-6)[0]
            cols.append(np.full(len(vis), c))
            sams.append(j0 + vis)
        cols = np.concatenate(cols)
        sams = np.concatenate(sams)
        la, lo = destination(view_lat, view_lon, az[cols], d[sams])
        hp = hh[cols, sams].astype(np.float64)
        sl, asp = slope_aspect(dem, la, lo, slope_scale)
        sn_all = snow.is_snow(la, lo, hp, sl, asp)
        yy_v = yy_all[cols, sams]
        bounds = np.searchsorted(cols, np.arange(nc + 1))
        for c in range(nc):
            a, b = bounds[c], bounds[c + 1]
            if b <= a:
                continue
            sn, yy = sn_all[a:b], yy_v[a:b]
            order = np.arange(b - a)[::-1]             # top of the screen first
            lower, gap0 = None, None
            ytop = yy[order[0]]
            for k in order:
                y = yy[k]
                if sn[k]:
                    lower, gap0 = y, None
                else:
                    if gap0 is None:
                        gap0 = y if lower is not None else ytop
                    if y - gap0 > snow_gap_px:
                        break
            if lower is not None:
                snow_low[c] = lower
    return {"best": best, "arg": arg, "snow_low": snow_low, "splits": splits, "d": d, "ang": ang, "h": hh}


def pool_ridge(y_sub):
    """Max-pool (min y) sub-columns into the 401 ridge samples, keeping summits sharp."""
    return y_sub.reshape(NCOL, SUB).min(axis=1)


def pool_snow(ridge, low_sub, ridge_sub, min_depth=1.5, smooth=2, taper=3):
    """Snow lower edge for the 401 ridge samples: median depth over the
    sub-columns, a 3-wide median against single-column spikes, a light
    triangular blur, and tapered ends so each snow patch closes to a point."""
    depth_sub = np.where(np.isnan(low_sub), 0.0, np.maximum(low_sub - ridge_sub, 0.0)).reshape(NCOL, SUB)
    depth = np.median(depth_sub, axis=1)
    padded = np.concatenate([[depth[0]], depth, [depth[-1]]])
    depth = np.median(np.stack([padded[:-2], padded[1:-1], padded[2:]]), axis=0)
    if smooth > 0:
        k = np.concatenate([np.arange(1, smooth + 2), np.arange(smooth, 0, -1)]).astype(float)
        k /= k.sum()
        on = depth >= min_depth
        blurred = np.convolve(np.pad(depth, smooth, mode="edge"), k, mode="valid")
        depth = np.where(on, blurred, 0.0)
    on = depth >= min_depth
    if taper > 0 and on.any():
        # distance (in samples) to the nearest snow-free column, capped at taper
        dist = np.full(NCOL, taper, dtype=float)
        edge = np.nonzero(~on)[0]
        if len(edge):
            ii = np.arange(NCOL)
            nearest = np.min(np.abs(ii[:, None] - edge[None, :]), axis=1)
            dist = np.minimum(nearest, taper)
        depth = depth * np.clip(dist / taper, 0, 1) ** 0.7
    lower = ridge + depth
    lower[depth < min_depth] = np.nan
    return lower


def project(view_lat, view_lon, h0, proj, lat, lon, h):
    az, d = inverse(view_lat, view_lon, lat, lon)
    ang = elevation_angle(h, d, h0)
    return proj.x(az), proj.y(ang), az, d, ang


def visibility(dem, view_lat, view_lon, h0, lat, lon, h, eye=1.7, k=900):
    """1 where a trail point (plus a hiker's height) is in line of sight from the viewpoint."""
    az, d = inverse(view_lat, view_lon, lat, lon)
    target = elevation_angle(np.asarray(h) + eye, d, h0)
    vis = np.ones(len(d), dtype=int)
    f = (np.arange(1, k + 1) / (k + 1))[None, :]
    for c0 in range(0, len(d), 64):
        dd = d[c0:c0 + 64, None]
        s = dd * f
        la, lo = destination(view_lat, view_lon, az[c0:c0 + 64, None], s)
        hs = dem(la, lo)
        ang = elevation_angle(hs, s, h0)
        margin = np.maximum(60.0, 0.012 * dd)
        tol = np.degrees(4.0 / dd)
        blocked = (ang > target[c0:c0 + 64, None] + tol) & (s < dd - margin)
        vis[c0:c0 + 64] = (~blocked.any(axis=1)).astype(int)
    return vis


def water_line(dem, view_lat, view_lon, h0, az, level, max_m=30000.0, tol=1.5):
    """Distance to the far shore along `az`: first point that rises clearly above the water."""
    s = np.arange(5.0, max_m, 5.0)
    la, lo = destination(view_lat, view_lon, az, s)
    h = dem(la, lo)
    above = np.nonzero(h > level + tol)[0]
    wet = np.nonzero(np.abs(h - level) < tol)[0]
    if len(wet) == 0:
        raise RuntimeError("no water found along the water probe azimuth")
    after = above[above > wet[0]]
    D = s[after[0]] if len(after) else max_m
    return D, elevation_angle(level, D, h0)
