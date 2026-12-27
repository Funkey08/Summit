"""The `trail` item of summit-pixel-layers/1 (docs/pixel-layers.md): the climb's route in art pixels plus a hiker
sprite, drawn by the app from the session's progress (PixelLayerScene). This file is the reference: `raster()` and
`draw_trail()` are what the Swift loader does, and `compose()` is pixlib.export.compose plus the trail item.

  add     put a trail item into every set of a layer folder (indices picked by nearest colour per set):
          python trail.py add DIR --route ROUTE.json [--after NAME] [--ahead]
          ROUTE.json = {"points": [[x, y, ..., progress], ...]} in art pixels (progress = last column, ascending),
          e.g. prototypes/pixel/set/rainier/route.json.
  render  compose one frame with the trail at a progress, as a 1280x820 PNG (x4), to compare with
          `summit-scene-snap --layers DIR --progress P`:
          python trail.py render DIR --hour-set noon --progress 0.4 --out x.png
Run from the repo root with `uv run --with pillow --with numpy python prototypes/pixel/export/trail.py ...`.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'set'))
from pixlib.export import apply_reflect  # noqa: E402

T = 255

# The hiker, 3 x 5 art px, feet at (1, 4): h head/hat (lamp at night), j jacket, k pack, l legs.
HIKER = ['.h.',
         'jjk',
         'jjk',
         '.l.',
         'l.l']


def _div(a, b):
    """Non-negative integer division (both arguments >= 0): the same in Python and Swift."""
    return a // b


def raster(points):
    """The trail's pixels in path order: [(x, y, progress)]. Consecutive points are joined by whole-pixel lines:
    n = max(|dx|, |dy|) steps, step j at x0 + sign(dx) * ((2|dx|j + n) div 2n) (same for y), progress interpolated
    linearly; a pixel equal to the previous one is skipped. Points are integers (the exporter rounds them)."""
    out = []
    for i, (x, y, q) in enumerate(points):
        if i == 0:
            out.append((x, y, q))
            continue
        x0, y0, q0 = points[i - 1]
        dx, dy = x - x0, y - y0
        n = max(abs(dx), abs(dy))
        for j in range(1, n + 1):
            px = x0 + (1 if dx > 0 else -1) * _div(2 * abs(dx) * j + n, 2 * n)
            py = y0 + (1 if dy > 0 else -1) * _div(2 * abs(dy) * j + n, 2 * n)
            pq = q0 + (q - q0) * j / n
            if (px, py) != out[-1][:2]:
                out.append((px, py, pq))
        if n == 0 and q > out[-1][2]:
            out[-1] = (out[-1][0], out[-1][1], q)
    return out


def draw_trail(img, it, setdir, progress, fi, cache):
    """Draw one trail item onto img (H x W indices) for a progress in 0...1 and loop frame fi."""
    H, W = img.shape
    path = cache.setdefault(('path', id(it)), raster([tuple(p) for p in it['points']]))
    on, off = it.get('dash', [1, 0])
    walked, ahead = it['walked'], it.get('ahead')
    mask = None
    if it.get('mask'):
        key = ('mask', it['mask'])
        if key not in cache:
            cache[key] = np.array(Image.open(os.path.join(setdir, it['mask']))).astype(np.int32)
        mask = cache[key]
    last = first = None
    for k, (x, y, q) in enumerate(path):
        if not (0 <= x < W and 0 <= y < H) or (mask is not None and mask[y, x] == T):
            continue                                   # off the canvas or hidden (behind nearer land)
        if first is None:
            first = (x, y)
        if q <= progress:
            ink = walked
            last = (x, y)
        elif ahead is not None and k % (on + off) < on:
            ink = ahead
        else:
            continue
        img[y, x] = ink
    hk = it.get('hiker')
    if not hk or first is None:
        return
    hx, hy = last if last is not None else first      # waits where the trail comes into view
    track = hk.get('track', [0])
    k = track[fi % len(track)]
    if k < 0:
        return
    key = ('sheet', hk['sheet'])
    if key not in cache:
        cache[key] = np.array(Image.open(os.path.join(setdir, hk['sheet']))).astype(np.int32)
    fw, fh = hk['frameWidth'], hk['frameHeight']
    ax, ay = hk['anchor']
    sheet = cache[key]
    for yy in range(fh):
        for xx in range(fw):
            v = int(sheet[yy, k * fw + xx])
            X, Y = hx - ax + xx, hy - ay + yy
            if v != T and 0 <= X < W and 0 <= Y < H:
                img[Y, X] = v


def compose(setdir, motion, fi, progress=None):
    """pixlib.export.compose plus the trail item (drawn only when a progress is given, as in the app)."""
    W, H = 320, 205
    img = np.zeros((H, W), dtype=np.int32)
    cache = {}

    def png(rel):
        if rel not in cache:
            cache[rel] = np.array(Image.open(os.path.join(setdir, rel))).astype(np.int32)
        return cache[rel]

    for it in motion['stack']:
        t = it['type']
        if t == 'layer':
            a = png(it['png'])
            m = a != T
            img[m] = a[m]
        elif t == 'sprite':
            k, x0, y0 = it['track'][fi % len(it['track'])]
            if k < 0:
                continue
            fw, fh = it['frameWidth'], it['frameHeight']
            c = png(it['sheet'])[:, k * fw:(k + 1) * fw]
            xa, ya, xb, yb = max(0, x0), max(0, y0), min(W, x0 + fw), min(H, y0 + fh)
            if xb <= xa or yb <= ya:
                continue
            sub = c[ya - y0:yb - y0, xa - x0:xb - x0]
            dst = img[ya:yb, xa:xb]
            m = sub != T
            dst[m] = sub[m]
        elif t == 'reflect':
            apply_reflect(img, it['axis'], it['lut'], it['fill'], it['shift'][fi % len(it['shift'])])
        elif t == 'trail':
            if progress is not None:
                draw_trail(img, it, setdir, progress, fi, cache)
    return img


def _rgb(h):
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def nearest(colors, target):
    return min(range(len(colors)), key=lambda i: sum((a - b) ** 2 for a, b in zip(_rgb(colors[i]), target)))


def nearest_warm(colors, target, fallback=None):
    """The walked line's ink: the nearest WARM palette colour (red clearly above green and blue) when the palette has
    one, so a palette without red (overcast Stanley) gets its lamp yellow rather than an olive that reads as ground.
    Without any warm colour, the nearest colour to `fallback` (at night the headlamp/moon yellow), else to target."""
    warm = [i for i, c in enumerate(colors) if _rgb(c)[0] - max(_rgb(c)[1], _rgb(c)[2]) >= 40]
    if not warm:
        return nearest(colors, fallback or target)
    return min(warm, key=lambda i: sum((a - b) ** 2 for a, b in zip(_rgb(colors[i]), target)))


def visible_mask(folder, pal, hide):
    """Where the route can be seen: per column, the rows above the first pixel (from the top) of a hiding ink
    (e.g. the near forest) in the default keyframe's frame 0. 0 = visible, 255 = hidden."""
    kname = pal['default']
    cols = pal['keyframes'][kname]['colors']
    sdir = os.path.join(folder, pal['keyframes'][kname]['set'])
    img = compose(sdir, json.load(open(os.path.join(sdir, 'motion.json'))), 0)
    hid = [i for i, c in enumerate(cols) if c.lower() in hide]
    H, W = img.shape
    m = np.full((H, W), T, dtype=np.uint8)
    isin = np.isin(img, hid)
    for x in range(W):
        ys = np.nonzero(isin[:, x])[0]
        top = int(ys[0]) if len(ys) else H
        m[:top, x] = 0
    return m


def add(folder, route, after, with_ahead, hide=None, mask_png=None, drop=()):
    pal = json.load(open(os.path.join(folder, 'palettes.json')))
    pts = json.load(open(route))['points']
    mask = visible_mask(folder, pal, [h.lower() for h in hide]) if hide else None
    if mask_png:
        mask = np.array(Image.open(mask_png)).astype(np.uint8)
    points = []
    for p in pts:
        q = [int(np.floor(p[0] + 0.5)), int(np.floor(p[1] + 0.5)), round(float(p[-1]), 5)]
        if points and points[-1][:2] == q[:2]:
            points[-1][2] = q[2]
        else:
            points.append(q)
    sets = sorted({k['set'] for k in pal['keyframes'].values()})
    for s in sets:
        kname = s if s in pal['keyframes'] else next(n for n, k in pal['keyframes'].items() if k['set'] == s)
        cols = pal['keyframes'][kname]['colors']
        night = kname == 'night'
        ink = {
            'j': nearest(cols, (196, 52, 48)),                 # red jacket
            'k': nearest(cols, (36, 34, 40)),                  # dark pack
            'l': nearest(cols, (40, 40, 52)),                  # dark legs
            'h': nearest(cols, (255, 214, 122)) if night else nearest(cols, (52, 44, 44)),   # headlamp at night
        }
        sheet = np.full((len(HIKER), len(HIKER[0])), T, dtype=np.uint8)
        for y, row in enumerate(HIKER):
            for x, c in enumerate(row):
                if c != '.':
                    sheet[y, x] = ink[c]
        sdir = os.path.join(folder, s)
        os.makedirs(os.path.join(sdir, 'sprites'), exist_ok=True)
        im = Image.fromarray(sheet, 'P')
        flat = [v for c in cols for v in _rgb(c)]
        im.putpalette(flat + [0] * (768 - len(flat)))
        im.save(os.path.join(sdir, 'sprites', 'hiker.png'))
        item = {'type': 'trail', 'name': 'trail', 'points': points,
                'walked': nearest_warm(cols, (255, 150, 70) if night else (232, 86, 60),
                                       (255, 214, 122) if night else None),
                'ahead': (nearest(cols, (110, 118, 150)) if with_ahead else None), 'dash': [1, 2],
                'hiker': {'sheet': 'sprites/hiker.png', 'frameWidth': 3, 'frameHeight': 5, 'frames': 1,
                          'anchor': [1, 4], 'track': [0]}}
        if mask is not None:
            mi = Image.fromarray(mask, 'P')
            mi.putpalette([255, 255, 255] + [0] * 765)
            mi.save(os.path.join(sdir, 'layers', 'trail-mask.png'))
            item['mask'] = 'layers/trail-mask.png'
        mpath = os.path.join(sdir, 'motion.json')
        motion = json.load(open(mpath))
        stack = [it for it in motion['stack'] if it['type'] != 'trail' and it['name'] not in drop]
        names = [it['name'] for it in stack]
        at = names.index(after) + 1 if after in names else len(stack)
        stack.insert(at, item)
        motion['stack'] = stack
        json.dump(motion, open(mpath, 'w'), separators=(',', ':'))
        print(s, 'trail after', stack[at - 1]['name'] if at else '-', 'pixels', len(raster([tuple(p) for p in points])),
              'walked', item['walked'], 'ahead', item['ahead'], 'hiker', ink)


def render(folder, setname, progress, fi, out):
    pal = json.load(open(os.path.join(folder, 'palettes.json')))
    kname = setname if setname in pal['keyframes'] else next(n for n, k in pal['keyframes'].items() if k['set'] == setname)
    cols = pal['keyframes'][kname]['colors']
    sdir = os.path.join(folder, pal['keyframes'][kname]['set'])
    img = compose(sdir, json.load(open(os.path.join(sdir, 'motion.json'))), fi, progress)
    rgb = np.array([_rgb(c) for c in cols] + [(0, 0, 0)] * (256 - len(cols)), dtype=np.uint8)[img]
    Image.fromarray(rgb, 'RGB').resize((1280, 820), Image.NEAREST).save(out)
    print('wrote', out)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['add', 'render'])
    ap.add_argument('folder')
    ap.add_argument('--route')
    ap.add_argument('--after', default='land')
    ap.add_argument('--ahead', action='store_true', help='also draw the part still to climb, dashed')
    ap.add_argument('--hide', default='', help='comma-separated hex inks (default keyframe) that hide the route below them')
    ap.add_argument('--mask', default=None, help='a ready visibility mask PNG (0 visible, 255 hidden), copied into each set')
    ap.add_argument('--drop', default='', help='comma-separated stack items to remove (e.g. a baked trail layer)')
    ap.add_argument('--hour-set', default='noon')
    ap.add_argument('--progress', type=float, default=0.4)
    ap.add_argument('--frame', type=int, default=0)
    ap.add_argument('--out')
    a = ap.parse_args()
    if a.cmd == 'add':
        add(a.folder, a.route, a.after, a.ahead, [h for h in a.hide.split(',') if h], a.mask,
            [d for d in a.drop.split(',') if d])
    else:
        render(a.folder, a.hour_set, a.progress, a.frame, a.out)


if __name__ == '__main__':
    main()
