"""Terrain: ridge loading from extension/data/mountains/<id>.json, hero shading, far value bands."""
import json, math, os
import numpy as np
from .canvas import W, H, SCALE, BAYER, vnoise, despeckle

_REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))


class Mountain:
    """The app's view of a peak, mapped to native art pixels.

    The data frame is 1600x900; the app shows a 1280x820 crop of it scaled by K = 820/900. By default the
    crop is centred (as the board Fuji). summit_frac=0.66 instead shifts the crop so the summit lands at
    66 % of the width (the block look's framing); ridges are clamped at the frame edges if the shift runs
    past them.

    Attributes: ridges (list of 320-float arrays, native y of each layer, far -> near), sx, sy (summit),
    water_y (native row of the water/horizon if any), horizon_y, data (raw json), trail [(x, y, vis, p)].
    elev_at_y(y, ridge_floor) gives an approximate elevation (m) on the hero face for zoning.
    """

    def __init__(self, peak_id, repo=None, summit_frac=None):
        repo = repo or _REPO
        self.data = D = json.load(open(os.path.join(repo, 'extension/data/mountains', f'{peak_id}.json')))
        self.K = K = 820 / 900
        if summit_frac is None:
            self.ox = (1600 * K - 1280) / 2
        else:
            self.ox = D['summit']['x'] * K - summit_frac * 1280
        self.ridges = [self.resample(l['ridge']) for l in D['layers']]
        self.peak_layer = D.get('peakLayer', 2)
        self.sx, self.sy = self.to_native(D['summit']['x'], D['summit']['y'])
        wy = (D.get('water') or {}).get('y')
        self.water_y = int(round(wy * K / SCALE)) if wy else None
        self.horizon_y = D['projection']['horizonY'] * K / SCALE
        self.elevation = D.get('elevation', 3000)
        tr = (D.get('trail') or {}).get('points', [])
        self.trail = [(*self.to_native(p[0], p[1]), p[3] if len(p) > 3 else 1, p[4] if len(p) > 4 else 0)
                      for p in tr]

    def to_native(self, X, Y):
        return (X * self.K - self.ox) / SCALE, Y * self.K / SCALE

    def resample(self, r):
        out = np.zeros(W)
        n = len(r) - 1
        for x in range(W):
            X = ((x + 0.5) * SCALE + self.ox) / self.K
            f = min(n - 1e-3, max(0, X / (1600 / n)))
            i = int(f)
            out[x] = (r[i] + (r[i + 1] - r[i]) * (f - i)) * self.K / SCALE
        return out

    @property
    def hero(self):
        return self.ridges[self.peak_layer]

    def elev_at_y(self, y, base_elev, base_y=None):
        """Linear elevation on the hero face: summit row = peak elevation, base_y = base_elev."""
        base_y = self.horizon_y if base_y is None else base_y
        return base_elev + (base_y - y) / (base_y - self.sy) * (self.elevation - base_elev)

    def trail_point(self, p):
        tr = self.trail
        for i in range(1, len(tr)):
            if tr[i][3] >= p:
                ax, ay, _, ap = tr[i - 1]
                bx, by, _, bp = tr[i]
                f = (p - ap) / max(1e-6, bp - ap)
                return ax + (bx - ax) * f, ay + (by - ay) * f
        return tr[-1][0], tr[-1][1]


def paint_hero(P, img, mask, M, bottom, zones, light='back', seed=7, base_elev=0, ridge=None,
               fingers=700, rough=1.0, clean=2):
    """Shade the hero mountain between its ridge and row `bottom`.

    zones: list of (ramp_name, min_elev_m, edge_jitter_m) from the top down, e.g.
        [('snow', 2700, 260), ('rock', 2300, 200), ('forest', -1e9, 0)].
    The first zone is the snow cap: it runs down gullies as fingers (up to `fingers` m below its line),
    broken along their length, never into the last zone. Gullies fan out radially from above the summit.
    light: 'left' / 'right' = that face lit (sun side), 'back' = backlit (ribs lit, gullies shaded,
    no hard split). Each zone ramp should have 4 steps: lit, body, shade, deep.
    mask (H x W uint8) is set where the mountain is drawn.
    """
    gul, gul2, edge = vnoise(seed), vnoise(seed + 6), vnoise(seed + 22)
    ridge = M.hero if ridge is None else ridge
    ramps = [(P.ramp(z[0]), z[1], z[2]) for z in zones]
    snow_ramp, snow_line, snow_jit = ramps[0]
    floor_line = ramps[-2][1] if len(ramps) > 2 else snow_line - fingers
    for x in range(W):
        top = int(math.ceil(ridge[x] - 0.5))
        for y in range(max(0, top), bottom):
            mask[y, x] = 1
            th = math.atan2(x + 0.5 - M.sx, y + 0.5 - (M.sy - 18))
            g = gul(th * 40 + 3) * 0.65 + gul2(th * 95) * 0.35
            rad = math.hypot(x + 0.5 - M.sx, y + 0.5 - M.sy)
            g = g + (edge(rad * 0.35 + th * 30) - 0.5) * 0.28 * rough
            e = M.elev_at_y(y + 0.5, base_elev)
            if light == 'back':
                lit = (g + (0.07 if x + 0.5 >= M.sx else 0.0)) > 0.47
            else:
                side = (x + 0.5 < M.sx) == (light == 'left')
                lit = (g > 0.62) if not side else (g > 0.3)
            dr = y - ridge[x]
            line = snow_line + (edge(x * 0.21) - 0.5) * snow_jit
            finger = max(0.0, 0.46 - g) / 0.46
            sl = max(floor_line + 80, line - finger ** 1.3 * fingers)
            if e > sl:
                if e > M.elevation - 230 and g < 0.4:
                    g = 0.4
                if g < 0.30 and e < M.elevation - 270:
                    c = snow_ramp[2] if lit else snow_ramp[3]
                elif g < 0.40:
                    c = snow_ramp[1] if lit else snow_ramp[2]
                else:
                    c = snow_ramp[0] if lit else snow_ramp[1]
                if dr < 1.0:
                    c = snow_ramp[0]
                img[y, x] = c
                continue
            for zi, (rp, zl, zj) in enumerate(ramps[1:], 1):
                if e > zl + (edge(x * 0.3 + 50 * zi) - 0.5) * zj or zi == len(ramps) - 1:
                    k = 0 if lit else 1
                    if g < 0.33:
                        k += 1
                    nxt = ramps[zi + 1][1] if zi + 1 < len(ramps) else zl - 400
                    if e < (zl + nxt) / 2 + (edge(x * 0.45 + 300 * zi) - 0.5) * 120:
                        k += 1
                    c = rp[min(len(rp) - 1, k)]
                    if dr < 1.0:
                        c = rp[0]
                    img[y, x] = c
                    break
    if clean:                       # no single-pixel speckle from the noise-driven shading (STYLE 6)
        despeckle(img, mask, passes=clean)


def paint_band(P, img, ridge, bottom, ramp, seed=53, bump=1.2, dither_rows=6, mask=None):
    """A far value band (hills, forest, haze) from a ridge down to `bottom`: lit crest row, body, and a
    darker foot; the crest is roughened by crown bumps. Dither only inside the band's body, never on its
    crest edge. Returns the integer top row per column."""
    rp = P.ramp(ramp)
    nz = vnoise(seed)
    tops = np.zeros(W, dtype=int)
    for x in range(W):
        b = bump * math.sin(x * 0.9 + nz(x * 0.3) * 4) + (nz(x * 0.5 + 9) - 0.5) * 2 * bump
        t = int(round(ridge[x] + b))
        tops[x] = t
        for y in range(max(0, t), bottom):
            d = y - t
            k = 0 if d < 1 else 1 if d < dither_rows else 2 if d < dither_rows * 2 else 3
            # dither only in a 2-row seam where the body meets the foot (never on the crest, never speckle)
            if k == 1 and d >= dither_rows - 2 and BAYER[y & 3][x & 3] > 0.5:
                k = 2
            img[y, x] = rp[min(len(rp) - 1, k)]
            if mask is not None:
                mask[y, x] = 1
    return tops
