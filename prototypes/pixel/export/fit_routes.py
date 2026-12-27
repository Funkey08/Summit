"""Cycle 7 (b-app-pixel): map the app route of a pixel set that was drawn by hand from the ridge data, generically.

The set's native skyline S(x) (first land row per column of its hero/land layer, or of the non-sky colours for
single-layer exports) is fitted against the app's skyline (the topmost of the data ridge layers) with
    x_app = a * x_native + b,   y_native = c * y_app + d
(grid search on a, b; trimmed least squares for c, d). The route's points go through the same map, the whole route
is shifted so its last point (the summit) sits on the native summit, points outside the frame are dropped, and the
mask (0 visible, 255 hidden) hides the route in the sky and below the mapped nearer ridges (layers after peakLayer).
Writes prototypes/pixel/set/<peak>/route.json and prototypes/pixel/export/masks/<peak>-trail-mask.png.

usage (repo root): python prototypes/pixel/export/fit_routes.py PEAK [--land NAME] [--sky-rows N] [--dx N] [--dy N]
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
WT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, HERE)
import trail as TR  # noqa: E402

W, H = 320, 205
T = 255


def native_land(setdir, land, sky_rows):
    sdir = os.path.join(setdir, 'noon')
    motion = json.load(open(os.path.join(sdir, 'motion.json')))
    names = [it['name'] for it in motion['stack']]
    if land and land in names:
        it = motion['stack'][names.index(land)]
        a = np.array(Image.open(os.path.join(sdir, it['png']))).astype(int)
        return a != T, 'layer ' + land
    img = TR.compose(sdir, motion, 0)
    sky = set(np.unique(img[:sky_rows, :]).tolist())
    return ~np.isin(img, list(sky)), 'colours (sky = rows < %d)' % sky_rows


def skyline(land):
    s = np.full(W, np.nan)
    for x in range(W):
        col = land[:, x]
        for y in range(1, H - 3):
            if col[y] and col[y + 1] and col[y + 2]:
                s[x] = y
                break
    return s


def ridge_fn(arr):
    r = np.array(arr, dtype=float)
    r[r <= 0.5] = np.nan
    xs = np.arange(len(r)) * (1600.0 / (len(r) - 1))

    def f(xa):
        v = np.interp(xa, xs, np.nan_to_num(r, nan=1e9))
        return np.where(v > 1e8, np.nan, v)
    return f


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('peak')
    ap.add_argument('--land', default=None)
    ap.add_argument('--sky-rows', type=int, default=12)
    ap.add_argument('--dx', type=float, default=0.0)
    ap.add_argument('--dy', type=float, default=0.0)
    ap.add_argument('--no-near', action='store_true', help='do not hide the route below the mapped nearer ridges')
    ap.add_argument('--summit', default=None, help='x,y: pin the route\'s last point here instead of fitting')
    ap.add_argument('--pin', default=None, help='i,x,y: also pin route point i here (similarity through both pins)')
    ap.add_argument('--scale', type=float, default=0.25, help='native px per app px with --summit and no --pin')
    ap.add_argument('--max-y', type=float, default=None, help='hide the route below this native row')
    ap.add_argument('--min-x', type=float, default=None, help='hide the route left of this native column')
    ap.add_argument('--rock-box', default=None, help='x0,y0,x1,y1: route visible only on colours found in this box')
    ap.add_argument('--sky-to', type=int, default=8, help='with --rock-box: colours in rows above this are sky, never visible')
    ap.add_argument('--allow-sky', action='store_true', help='do not hide the route where the frame shows the sky layer')
    o = ap.parse_args()
    if o.summit:
        return pinned(o)
    peak = o.peak
    d = json.load(open(os.path.join(WT, 'extension/data/mountains', peak + '.json')))
    layers = d['layers']
    pk = d.get('peakLayer', len(layers) - 1)
    fs = [ridge_fn(L['ridge']) for L in layers]
    setdir = os.path.join(WT, 'assets/pixel', peak + '-set')
    land, how = native_land(setdir, o.land, o.sky_rows)
    S = skyline(land)
    ok = ~np.isnan(S) & (S > 1)
    xn = np.arange(W) + 0.5

    def top(xa):
        v = np.vstack([f(xa) for f in fs])
        return np.nanmin(np.where(np.isnan(v), np.inf, v), axis=0)

    best = None
    for a in np.linspace(1.0, 6.5, 111):
        for b in np.arange(-300, 1500, 4.0):
            xa = a * xn + b
            inside = ok & (xa >= 0) & (xa <= 1600)
            if inside.sum() < 240:
                continue
            R = top(xa)
            m = inside & np.isfinite(R)
            if m.sum() < 240:
                continue
            A = np.vstack([R[m], np.ones(m.sum())]).T
            y = S[m]
            keep = np.ones(len(y), bool)
            for _ in range(3):
                c, dd = np.linalg.lstsq(A[keep], y[keep], rcond=None)[0]
                res = np.abs(A @ [c, dd] - y)
                keep = res <= np.percentile(res, 80)
            if not (0.5 <= c * a <= 2.6):
                continue
            score = float(np.mean(np.sort(res)[:int(len(res) * 0.8)]))
            if best is None or score < best[0]:
                best = (score, a, b, c, dd)
    score, a, b, c, dd = best
    print(peak, 'land from', how, '| fit a %.3f b %.0f c %.4f d %.1f (y-stretch %.2f) mean resid %.2f px'
          % (a, b, c, dd, c * a, score))
    pts = d['trail']['points']
    raw = [[(p[0] - b) / a, c * p[1] + dd] + list(p[2:]) for p in pts]
    # pin the summit onto the native skyline: nearest skyline minimum within 8 columns
    sx, sy = raw[-1][0], raw[-1][1]
    lo, hi = max(0, int(sx) - 8), min(W, int(sx) + 9)
    seg = np.where(np.isnan(S[lo:hi]), 1e9, S[lo:hi])
    tx = lo + int(np.argmin(seg))
    ddx, ddy = tx + 0.5 - sx + o.dx, S[tx] + 0.5 - sy + o.dy
    print('  summit mapped (%.1f, %.1f) -> native summit (%d, %d); shift (%.1f, %.1f)' % (sx, sy, tx, S[tx], ddx, ddy))
    out = last_run([[p[0] + ddx, p[1] + ddy] + p[2:] for p in raw])
    print('  points %d of %d (last run in frame); progress %.3f..%.3f' % (len(out), len(raw), out[0][-1], out[-1][-1]))
    # mask: hidden in the sky (above the skyline) and below the nearer data ridges mapped into the frame
    yy = np.arange(H)[:, None] + 0.5
    vis = (yy >= np.nan_to_num(S, nan=H)[None, :])
    if not o.no_near:
        xa = a * (xn - ddx) + b
        for L, f in zip(layers[pk + 1:], fs[pk + 1:]):
            r = f(xa)
            ny = np.where(np.isnan(r), np.inf, c * r + dd + ddy)
            vis &= yy < ny[None, :]
    save(o, out, vis, 'skyline fit a %.3f b %.0f c %.4f d %.1f, summit pinned' % (a, b, c, dd))


def last_run(pts):
    """The last continuous stretch of points inside the frame (the route's end), so no straight jumps across it."""
    out = []
    for p in reversed(pts):
        if 0 <= p[0] < W - 0.5 and 0 <= p[1] < H - 0.5:
            out.append([round(p[0], 2), round(p[1], 2)] + list(p[2:]))
        else:
            break
    return out[::-1]


def save(o, out, vis, how):
    if o.max_y is not None:
        vis = vis & (np.arange(H)[:, None] + 0.5 < o.max_y)
    if o.min_x is not None:
        vis = vis & (np.arange(W)[None, :] + 0.5 >= o.min_x)
    if o.rock_box:
        x0, y0, x1, y1 = map(int, o.rock_box.split(','))
        sdir = os.path.join(WT, 'assets/pixel', o.peak + '-set', 'noon')
        img = TR.compose(sdir, json.load(open(os.path.join(sdir, 'motion.json'))), 0)
        cols = np.setdiff1d(np.unique(img[y0:y1, x0:x1]), np.unique(img[:max(8, o.sky_to), :]))
        vis = vis & np.isin(img, cols)
        how += ', visible on the colours in box %s' % o.rock_box
    sdir = os.path.join(WT, 'assets/pixel', o.peak + '-set', 'noon')
    motion = json.load(open(os.path.join(sdir, 'motion.json')))
    sky_items = [it for it in motion['stack'] if it.get('name') == 'sky' and it.get('png')]
    if sky_items and not o.allow_sky:   # pm10: never over a pixel that shows the sky layer (lower sky bands, gaps)
        img = TR.compose(sdir, motion, 0)
        sl = np.array(Image.open(os.path.join(sdir, sky_items[0]['png']))).astype(int)
        vis = vis & ~((sl != T) & (img == sl))
        how += ', never on the sky layer'
    rp = os.path.join(WT, 'prototypes/pixel/set', o.peak, 'route.json')
    os.makedirs(os.path.dirname(rp), exist_ok=True)
    json.dump({'source': 'extension/data/mountains/%s.json trail.points, mapped by fit_routes.py (%s)' % (o.peak, how),
               'points': out}, open(rp, 'w'))
    md = os.path.join(HERE, 'masks')
    os.makedirs(md, exist_ok=True)
    Image.fromarray(np.where(vis, 0, 255).astype(np.uint8), 'L').save(os.path.join(md, o.peak + '-trail-mask.png'))
    print('  mask visible px', int(vis.sum()), '| route', rp)


def pinned(o):
    """Similarity map of the app route: last point -> --summit, and point i -> --pin (or a fixed --scale)."""
    d = json.load(open(os.path.join(WT, 'extension/data/mountains', o.peak + '.json')))
    pr = d['projection']
    asp = pr['pxPerDegX'] / pr['pxPerDegY']          # app y stretch -> true angles
    pts = d['trail']['points']
    z = [complex(p[0], -p[1] * asp) for p in pts]
    sx, sy = map(float, o.summit.split(','))
    q1 = complex(sx, -sy)
    if o.pin:
        i, px, py = o.pin.split(',')
        if i.startswith('alt'):
            i = min(range(len(pts)), key=lambda k: abs(pts[k][2] - float(i[3:])))
        i = int(i) % len(pts)
        q0 = complex(float(px), -float(py))
        s = (q1 - q0) / (z[-1] - z[i])
        how = 'pinned: last point at (%g, %g), point %d at (%s, %s)' % (sx, sy, i, px, py)
    else:
        s = complex(o.scale, 0)
        how = 'pinned: last point at (%g, %g), scale %g' % (sx, sy, o.scale)
    raw = []
    for p, zz in zip(pts, z):
        w = q1 + s * (zz - z[-1])
        raw.append([w.real, -w.imag] + list(p[2:]))
    out = last_run(raw)
    print(o.peak, how, '| scale %.3f rot %.1f deg | points %d of %d; progress %.3f..%.3f'
          % (abs(s), np.degrees(np.angle(s)), len(out), len(raw), out[0][-1], out[-1][-1]))
    save(o, out, np.ones((H, W), bool), how)


if __name__ == '__main__':
    main()
