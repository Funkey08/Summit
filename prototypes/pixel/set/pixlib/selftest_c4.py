"""Self-test for the cycle-4 helpers (run from prototypes/pixel/set):
    python -m pixlib.selftest_c4 [--half-dome half-dome.py] [--sheet out.png] [--night PNG ...]
"""
import importlib.util, json, os, sys, tempfile
import numpy as np

from . import canvas
from .canvas import W, H, rng
from .forest import drop_small, conifer_edge, bank_reflection
from .check import hairlines, night_values, land_skyline
from .export import export_scene, PHASES

FAILS = []


def ok(name, cond, extra=''):
    print(('ok   ' if cond else 'FAIL ') + name + (f'  {extra}' if extra else ''))
    if not cond:
        FAILS.append(name)


def main():
    args = sys.argv[1:]
    # drop_small: components under min_px gone, the rest untouched; equal to half-dome.py's own if given
    r = rng(5)
    m = r.random((H, W)) < 0.45
    d = drop_small(m, 12)
    ok('drop_small subset of mask', not (d & ~m).any())
    ok('drop_small removes crumbs', d.sum() < m.sum(), f'{m.sum()} -> {d.sum()}')
    if '--half-dome' in args:
        p = args[args.index('--half-dome') + 1]
        src = open(p).read()
        i = src.index('def drop_small')
        j = src.index('\ndef ', i + 10)
        ns = {'np': np}
        exec(src[i:j], ns)
        ok('drop_small == half-dome.py drop_small', np.array_equal(ns['drop_small'](m, 12), d))
    # conifer_edge: groups with gaps, varied heights, deterministic
    img = np.zeros((H, W), dtype=np.int16)
    tops = conifer_edge(img, 0, W, 120, 1, seed=3, lit=2)
    img2 = np.zeros((H, W), dtype=np.int16)
    tops2 = conifer_edge(img2, 0, W, 120, 1, seed=3, lit=2)
    ok('conifer_edge deterministic', np.array_equal(img, img2) and np.array_equal(tops, tops2))
    bare = (tops >= 120).sum()
    ok('conifer_edge leaves gaps', bare > 20, f'{bare} bare columns')
    hs = 120 - tops[tops < 120]
    ok('conifer_edge varied heights', len(np.unique(hs)) >= 4, f'heights {sorted(set(hs.tolist()))}')
    hl = hairlines(img, min_len=6)
    ok('conifer_edge no 6-px sticks', hl['v_strict'] == 0, str(hl))
    # bank_reflection: never above the waterline, ragged top
    img = np.zeros((H, W), dtype=np.int16)
    bm = bank_reflection(img, 180, 150, 4, rows=9)
    ok('bank_reflection below waterline', not bm[:151].any())
    topr = bm.argmax(axis=0)
    ok('bank_reflection ragged top', len(np.unique(topr)) >= 3, f'rows {sorted(set(topr.tolist()))}')
    # hairlines coords: lists agree with the counts
    a = np.zeros((H, W), dtype=np.int32)
    a[20:30, 50] = 1
    a[100, 10:30] = 2
    hl = hairlines(a, coords=True)
    ok('hairlines coords v', hl['v_list'] == [(50, 20, 10)] and hl['v_strict_list'] == [(50, 20, 10)], str(hl['v_list']))
    ok('hairlines coords h', hl['h_list'] == [(10, 100, 20)], str(hl['h_list']))
    ok('hairlines counts unchanged', hl['v_runs'] == len(hl['v_list']) and hl['h_runs'] == len(hl['h_list']))
    hl2 = hairlines(a[:, 40:], coords=True, region=None)
    hl3 = hairlines(a, coords=True, region=(40, 10, 80, 60))
    ok('hairlines coords region offset', hl3['v_list'] == [(50, 20, 10)], str(hl3['v_list']))
    # night_values: a synthetic night with 3 land bands vs one black mass
    rgb = np.zeros((H, W, 3), dtype=np.int32)
    rgb[:] = (20, 30, 60)
    ridge = 100 + (np.abs((np.arange(W) % 60) - 30) * 0.8).astype(int)     # a ragged (zigzag) skyline
    ys = np.arange(H)[:, None]
    rgb[(ys >= ridge[None, :])] = (90, 100, 120)
    rgb[140:170][(ys[140:170] >= ridge[None, :])] = (50, 55, 70)
    rgb[170:] = (15, 18, 22)
    nv = night_values(rgb)
    ok('night_values 3 steps', nv['steps'] == 3 and nv['far_L'] > nv['near_L'], str(nv))
    rgb[(ys >= ridge[None, :])] = (10, 10, 12)
    nv = night_values(rgb)
    ok('night_values black mass', nv['steps'] == 1 and nv['black_share'] > 0.9, str(nv))
    # export phases merge (no build: check the table logic through a tiny fake scene)

    class Fake:
        def __init__(self, arg):
            from .palette import NamedPalette
            self.P = NamedPalette({'a': 0}, [(0, 0, 0)])

        def frame(self, fi):
            return np.zeros((H, W), dtype=np.int16)

    try:
        with tempfile.TemporaryDirectory() as td:
            export_scene(Fake, {'noon': 'noon', 'night': 'night', 'dawn': 'dawn'}, td, 2,
                         phases={'dawn': 'dawn', 'goldenAM': 'dawn'})
            ph = json.load(open(os.path.join(td, 'palettes.json')))['phases']
            exp = {k: (v if v in ('noon', 'night') else 'noon') for k, v in PHASES.items()}
            exp.update(dawn='dawn', goldenAM='dawn')
            ok('export_scene phases merged', ph == exp, str(ph))
            try:
                export_scene(Fake, {'noon': 'noon'}, td, 2, phases={'dawn': 'dusk'}, check=False)
                ok('export_scene bad phase raises', False)
            except ValueError:
                ok('export_scene bad phase raises', True)
    except Exception as e:     # pragma: no cover
        ok('export_scene phases merged', False, repr(e))
    if '--night' in args:
        for p in args[args.index('--night') + 1:]:
            if p.startswith('--'):
                break
            print(os.path.basename(p), night_values(p))
    if '--sheet' in args:
        from PIL import Image
        out = args[args.index('--sheet') + 1]
        img = np.zeros((H, W), dtype=np.int16)
        img[120:] = 3
        conifer_edge(img, 0, W, 60, 1, seed=3, lit=2, fill=2)
        img[60:120] = np.where(img[60:120] == 0, 1, img[60:120])
        conifer_edge(img, 0, W, 150, 4, seed=8, height=(5, 11), width=5, lit=5, fill=3)
        img[150:] = np.where(img[150:] == 3, 4, img[150:])
        cols = np.array([(190, 205, 220), (40, 70, 55), (90, 120, 80), (160, 170, 140), (25, 40, 35), (60, 90, 60)])
        Image.fromarray(cols[img].astype(np.uint8)).resize((W * 4, H * 4), Image.NEAREST).save(out)
        print('sheet', out)
    print('FAILED: ' + ', '.join(FAILS) if FAILS else 'all ok')
    sys.exit(1 if FAILS else 0)


if __name__ == '__main__':
    main()
