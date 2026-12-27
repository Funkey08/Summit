"""Self-test of the cycle-3 pixlib helpers (run from prototypes/pixel/set):
    uv run --with pillow --with numpy python -m pixlib.selftest_c3 [--kili PATH_TO_kilimanjaro.py] [--kenya PATH] [--png P ...]
Checks that the lifted helpers reproduce the scene code they came from exactly, and that the new options
of paint_lake are neutral at their defaults. Prints one line per check; exits 1 on any failure."""
import argparse, importlib.util, math, sys
import numpy as np
from . import (W, H, rng, vnoise2, Palette, NamedPalette, make_lut, paint_lake, paint_sky, cloud_masses,
               hairlines, layer)

fails = []


def ok(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name, extra)
    if not cond:
        fails.append(name)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kili', default=None)
    ap.add_argument('--kenya', default=None)
    ap.add_argument('--png', nargs='*', default=[])
    a = ap.parse_args()

    # vnoise2: scalar == array, and == mount-kenya.py's vnoise2
    f = vnoise2(5)
    pts = [(x * 0.37, y * 0.29) for x in range(-20, 60, 3) for y in range(-10, 40, 3)]
    xs = np.array([p[0] for p in pts]); ys = np.array([p[1] for p in pts])
    arr = f(xs, ys)
    ok('vnoise2 scalar == array', all(f(x, y) == arr[i] for i, (x, y) in enumerate(pts)))
    ok('vnoise2 range', 0 <= arr.min() and arr.max() <= 1)
    if a.kenya:
        mk = load(a.kenya, 'mk_ref')
        g = mk.vnoise2(5)
        ok('vnoise2 == mount-kenya.vnoise2', all(g(x, y) == f(x, y) for x, y in pts))

    # cloud_masses == kilimanjaro.belt_masses
    if a.kili:
        kl = load(a.kili, 'kili_ref')
        for tod in kl.PAL:
            P = Palette(kl.PAL[tod], keep_apart=[{'rock', 'forest'}, {'ice', 'cloud'}])
            ref = kl.belt_masses(P)
            got = cloud_masses(P, 611, -14, W + 4, kl.BELT_BOT, [(54, 74), (252, 266)],
                               front=[(8, 22, 7), (96, 30, 8), (150, 18, 6), (205, 34, 8), (284, 26, 7)],
                               scraps=[(30, 131, 16, 5), (182, 135, 12, 4)])
            same = len(ref) == len(got) and all(
                r['x'] == g['x'] and r['y'] == g['y'] and r['ph'] == g['ph'] and r['depth'] == g['depth']
                and bool(r.get('scrap')) == bool(g.get('scrap')) and np.array_equal(r['spr'], g['spr'])
                for r, g in zip(ref, got))
            ok(f'cloud_masses == kilimanjaro.belt_masses ({tod})', same, f'{len(got)} masses')

    # a small generic palette for the lake / sky / adapter checks
    spec = dict(sky=['#9cc6e6', '#86b6de', '#71a4d4', '#5e93c8'], cloud=['#ffffff', '#e6edf5', '#c7d3e2', '#a9b8cc'],
                water=['#bcd6e6', '#8fb7cf', '#6f9db8', '#55849f', '#416c86', '#30546b', '#223f52'],
                snow=['#ffffff', '#e8eef5', '#c9d6e6'], rock=['#8a8178', '#6b625b', '#4f4843'],
                snag=['#e9dfcf', '#cbbfa9'], forest=['#3f5a3a', '#2c4229', '#1d2e1c'])
    P = Palette(spec)
    img = layer(); paint_sky(P, img, 120)
    img[90:120] = P('rock', 1); img[60:90, 100:200] = P('snow', 0)
    lut = make_lut(P, ['water', 'snow', 'rock', 'forest', 'snag'])
    up = img.copy()
    A = img.copy(); paint_lake(P, A, up, 120, lut, 3, 72)
    B = img.copy(); paint_lake(P, B, up, 120, lut, 3, 72, mirror_rows=[2 * 120 - y - 1 for y in range(120, H)])
    C = img.copy(); paint_lake(P, C, up, 120, lut, 3, 72, mirror_rows=lambda y: 2 * 120 - y - 1)
    ok('paint_lake mirror_rows (list) == default mirror', np.array_equal(A, B))
    ok('paint_lake mirror_rows (fn) == default mirror', np.array_equal(A, C))
    D = img.copy(); paint_lake(P, D, up, 120, lut, 3, 72, ripples=False, shimmer_grow=0)
    E = img.copy(); paint_lake(P, E, up, 120, lut, 3, 72, calm=999, shimmer_grow=0)
    ok('paint_lake ripples=False == no ripple rows', np.array_equal(D, E))
    ok('paint_lake ripples=False differs from rippled', not np.array_equal(A, D))
    lut_g = make_lut(P, ['water', 'snow', 'rock', 'forest', 'snag'], pale_guard=150)
    snag = set(P.ramp('snag'))
    ok('make_lut pale_guard: no snag in the mirror', not any(int(v) in snag for v in lut_g))
    lut_c = make_lut(P, None, cand=[i for r in ('water', 'snow', 'rock', 'forest') for i in P.ramp(r)])
    ok('make_lut cand == ramps without snag', np.array_equal(lut_c, make_lut(P, ['water', 'snow', 'rock', 'forest'])))
    # paint_sky clamp: no dither in the title rows even with a seam bound near calm
    s0 = layer(); paint_sky(P, s0, 115, calm=70)      # 4-step sky: a band bound at ~72 (seam reaches ~67)
    s1 = layer(); paint_sky(P, s1, 115, calm=70, clamp=True)
    iso = lambda s: int(((s[1:-1, 1:-1] != s[:-2, 1:-1]) & (s[1:-1, 1:-1] != s[2:, 1:-1])
                         & (s[1:-1, 1:-1] != s[1:-1, :-2]) & (s[1:-1, 1:-1] != s[1:-1, 2:]))[:69].sum())
    ok('paint_sky clamp=True: 0 isolated px in rows 1-69', iso(s1) == 0, f'(without clamp {iso(s0)})')
    ok('paint_sky clamp=True: rows >= 70 unchanged', np.array_equal(s0[70:], s1[70:]))

    # NamedPalette (matterhorn-style table)
    names = ['sky0', 'sky1', 'sky2', 'cl0', 'cl1', 'cl2', 'cl3', 'wa0', 'wa1', 'wa2', 'wa3', 'lamp']
    I = {n: i for i, n in enumerate(names)}
    cols = ['#2a5fae', '#3570bd', '#4383cb', '#ffffff', '#e4ecf5', '#c0cee1', '#9aaecb',
            '#6f9db1', '#3e7186', '#2a5466', '#1b3a48', '#ffd27a']
    PA = NamedPalette(I, cols, ramps={'cloud': ['cl0', 'cl1', 'cl2', 'cl3'], 'water': ['wa0', 'wa1', 'wa2', 'wa3']})
    ok('NamedPalette ramps', PA.ramp('sky') == [0, 1, 2] and PA('cloud', 2) == 5 and PA('lamp') == 11
       and PA.ramp('wa') == [7, 8, 9, 10] and PA.has('water') and not PA.has('glint'))
    im = layer(); paint_sky(PA, im, 60, calm=40)
    im[40:60] = PA('cl', 3)
    lt = make_lut(PA, ['water', 'cloud'], flatten={'cloud': 2})
    paint_lake(PA, im, im.copy(), 60, lt, 0, 72)
    ok('NamedPalette through paint_sky/make_lut/paint_lake (4-step water)', im.min() >= 0 and im.max() < len(cols))

    # hairlines: synthetic
    h = np.zeros((40, 40), dtype=np.int16)
    h[5:15, 10] = 1            # a 10-px stick
    h[20, 5:30] = 2            # a 25-px 1-row line
    h[25:28, 20:22] = 3        # a 2-px-wide block: not a hairline
    r = hairlines(h)
    ok('hairlines synthetic', r == dict(v_runs=1, v_px=10, h_runs=1, h_px=25, v_strict=1, h_strict=1), str(r))
    for p in a.png:
        print('     ', p, hairlines(p))
    if fails:
        sys.exit(1)


if __name__ == '__main__':
    main()
