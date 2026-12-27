"""Export a pixlib scene to the app's layer format `summit-pixel-layers/1` (docs/pixel-layers.md on branch
night/2026-12-27/b-app-pixel). The app (PixelLayerScene) only composes these files; no Swift per mountain.

How it works: the exporter runs the scene's own frame(fi) for every loop frame with a recorder switched on.
The scene marks its stage boundaries with `mark(name, img)` ("everything drawn since the last mark is stage
`name`"); `paint_lake` marks its mirror itself (`mark_reflect`). For each stage the recorder keeps the
pixels it changed in each frame. A stage whose writes are the same in every frame becomes a static layer
(`layers/<name>.png`); otherwise a sprite sheet (writes cropped to their union box, identical frames stored
once, one track entry per loop frame, shortened to its period). The mirror becomes a `reflect` item (axis,
lut, fill, per-frame row shifts) and whatever the lake paints on top of the pure mirror (ripples, the
broken waterline) a sprite after it. Exact for any motion the scene draws: `check_set` recomposes every
frame from the written files and compares with frame(fi).

Opt in (a mountain script):
    from pixlib import mark                    # no-op unless the exporter is recording
    def frame(self, fi):
        img = self.sky.copy(); mark('sky', img)
        ...stars...;            mark('stars', img)
        stamp(img, self.hero);  mark('hero', img)
        ...                     (paint_lake marks the mirror itself)
        return img
    # and an --export DIR flag in main():  export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night':
    #     'night'}, DIR, NF, FRAME_MS, check=True)
Stage names: sky, far, hero, mid, near, water, foreground (+ anything else, unique per frame, same order every
frame). Unmarked drawing at the end of frame() is exported as a stage named 'top'.

Index rules: palettes hold <= 48 colours, so index 255 (transparent in the files) is always free; -1 in a
pixlib layer is written as 255. Each time of day is its own layer set with its own index layout: noon and
night frames differ in what is drawn (stars, lights, boats), so they cannot share layers; keyframes that only
recolour one drawing (a future dawn on the noon drawing) can share a set and switch ink by ink (`sweep`).
"""
import json, os
import numpy as np
from PIL import Image
from .canvas import W, H

FORMAT = 'summit-pixel-layers/1'
T = 255                       # transparent index in every exported PNG
_SENT = -32768                # 'nothing drawn yet' while recording
_REC = None
PHASES = {'night': 'night', 'blue': 'night', 'dawn': 'noon', 'goldenAM': 'noon', 'day': 'noon',
          'goldenPM': 'noon', 'dusk': 'noon'}


def mark(name, img):
    """Stage boundary: everything drawn on img since the previous mark is stage `name`. No-op unless recording."""
    if _REC is not None:
        _REC.mark(name, img)


def mark_reflect(name, img, axis, lut, fill, shift):
    """The water mirror is about to be painted on img (called by paint_lake). No-op unless recording."""
    if _REC is not None:
        _REC.reflect(name, img, axis, lut, fill, shift)


def apply_reflect(img, axis, lut, fill, shift):
    """The format's `reflect` item on an index canvas (in place): rows axis..H-1 mirror rows above, rolled."""
    upper = img.copy()
    lut = np.asarray(lut)
    for y in range(axis, H):
        src = 2 * axis - y - 1
        img[y] = fill if src < 0 else lut[np.roll(upper[src], shift[y - axis])]
    return img


class _Recorder:
    def __init__(self):
        self.events = []
        self.prev = np.full((H, W), _SENT, dtype=np.int32)

    def _diff(self, img):
        a = np.asarray(img, dtype=np.int32)
        ch = a != self.prev
        out = np.where(ch, a, -1).astype(np.int32)
        self.prev = a.copy()
        return out

    def mark(self, name, img):
        self.events.append(('seg', name, self._diff(img)))

    def reflect(self, name, img, axis, lut, fill, shift):
        a = np.asarray(img, dtype=np.int32)
        if (a != self.prev).any():                 # unmarked drawing before the mirror
            self.events.append(('seg', f'{name}-upper', self._diff(img)))
        self.events.append(('reflect', name, dict(axis=int(axis), lut=[int(v) for v in lut], fill=int(fill),
                                                  shift=[int(s) for s in shift])))
        m = apply_reflect(a.copy(), axis, lut, fill, shift)
        self.prev = m.astype(np.int32)
        self._after_reflect = name

    def finish(self, img):
        a = np.asarray(img, dtype=np.int32)
        if (a != self.prev).any():
            self.events.append(('seg', 'top', self._diff(img)))


def record_frame(sc, fi):
    """Run sc.frame(fi) with the recorder on; returns (frame, events)."""
    global _REC
    _REC = _Recorder()
    try:
        img = sc.frame(fi)
        _REC.finish(img)
        ev = _REC.events
    finally:
        _REC = None
    # name each post-reflect stage after the mirror '<water>-detail' unless the scene marked it itself
    return img, ev


def save_indexed(path, arr, cols):
    im = Image.fromarray(np.asarray(arr).astype(np.uint8), 'P')
    flat = []
    for c in cols:
        flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(path, optimize=False)


def _period(track, nf):
    for per in range(1, nf + 1):
        if nf % per == 0 and all(track[i] == track[i % per] for i in range(nf)):
            return track[:per]
    return track


def build_set(sc, setdir, nf, frame_ms=90):
    """Record nf loop frames of scene `sc` (with .P and .frame(fi)), write one layer set into setdir and
    return its motion dict. Asserts the in-memory recomposition equals frame(fi) for every frame."""
    P = sc.P
    assert len(P.cols) < T, 'palette must leave index 255 free'
    os.makedirs(os.path.join(setdir, 'layers'), exist_ok=True)
    os.makedirs(os.path.join(setdir, 'sprites'), exist_ok=True)
    frames, evs = [], []
    for fi in range(nf):
        img, ev = record_frame(sc, fi)
        frames.append(np.asarray(img).copy())
        evs.append(ev)
    plan = [(e[0], e[1]) for e in evs[0]]
    for fi, ev in enumerate(evs):
        assert [(e[0], e[1]) for e in ev] == plan, f'stage order differs at frame {fi}: mark() the same stages'
    names = [p[1] for p in plan]
    assert len(set(names)) == len(names), f'stage names must be unique per frame: {names}'
    stack = []
    for j, (kind, name) in enumerate(plan):
        if kind == 'reflect':
            refl = [evs[fi][j][2] for fi in range(nf)]
            r0 = refl[0]
            for r in refl:
                assert r['axis'] == r0['axis'] and r['lut'] == r0['lut'] and r['fill'] == r0['fill'], \
                    'reflect axis/lut/fill must be the same in every frame'
            shifts = _period([r['shift'] for r in refl], nf)
            stack.append({'type': 'reflect', 'name': name, 'axis': r0['axis'], 'fill': r0['fill'],
                          'lut': r0['lut'], 'shift': shifts})
            continue
        fr = [evs[fi][j][2] for fi in range(nf)]
        used = np.zeros((H, W), bool)
        for a in fr:
            used |= a >= 0
        if not used.any():
            continue
        if all((a == fr[0]).all() for a in fr):            # static layer
            lay = np.where(fr[0] >= 0, fr[0], T)
            path = f'layers/{name}.png'
            save_indexed(os.path.join(setdir, path), lay, P.cols)
            stack.append({'type': 'layer', 'name': name, 'png': path})
            continue
        ys, xs = np.nonzero(used)
        y0, y1, x0, x1 = int(ys.min()), int(ys.max()) + 1, int(xs.min()), int(xs.max()) + 1
        uniq, keys, track = [], {}, []
        for a in fr:
            c = a[y0:y1, x0:x1]
            if not (c >= 0).any():
                track.append([-1, 0, 0])
                continue
            k = c.tobytes()
            if k not in keys:
                keys[k] = len(uniq)
                uniq.append(np.where(c >= 0, c, T))
            track.append([keys[k], x0, y0])
        track = _period(track, nf)
        sheet = np.concatenate(uniq, axis=1)
        path = f'sprites/{name}.png'
        save_indexed(os.path.join(setdir, path), sheet, P.cols)
        stack.append({'type': 'sprite', 'name': name, 'sheet': path, 'frameWidth': x1 - x0, 'frameHeight': y1 - y0,
                      'frames': len(uniq), 'track': track})
    motion = {'fps': round(1000.0 / frame_ms, 6), 'frameMs': frame_ms, 'loopFrames': nf, 'cycles': [],
              'stack': stack}
    json.dump(motion, open(os.path.join(setdir, 'motion.json'), 'w'), separators=(',', ':'))
    return motion, frames


def compose(setdir, motion, fi):
    """Reference compositor for the format (what the Swift PixelLayerScene does), from the files on disk."""
    img = np.zeros((H, W), dtype=np.int32)
    cache = {}

    def png(rel):
        if rel not in cache:
            cache[rel] = np.array(Image.open(os.path.join(setdir, rel))).astype(np.int32)
        return cache[rel]

    for it in motion['stack']:
        if it['type'] == 'layer':
            a = png(it['png'])
            m = a != T
            img[m] = a[m]
        elif it['type'] == 'sprite':
            k, x0, y0 = it['track'][fi % len(it['track'])]
            if k < 0:
                continue
            fw, fh = it['frameWidth'], it['frameHeight']
            c = png(it['sheet'])[:, k * fw:(k + 1) * fw]
            xa, ya = max(0, x0), max(0, y0)
            xb, yb = min(W, x0 + fw), min(H, y0 + fh)
            if xb <= xa or yb <= ya:
                continue
            sub = c[ya - y0:yb - y0, xa - x0:xb - x0]
            dst = img[ya:yb, xa:xb]
            m = sub != T
            dst[m] = sub[m]
        elif it['type'] == 'reflect':
            apply_reflect(img, it['axis'], it['lut'], it['fill'], it['shift'][fi % len(it['shift'])])
    return img


def check_set(setdir, frames):
    """Recompose every loop frame from the files; returns the total number of differing pixels (must be 0)."""
    motion = json.load(open(os.path.join(setdir, 'motion.json')))
    return int(sum(int((compose(setdir, motion, fi) != f).sum()) for fi, f in enumerate(frames)))


def folder_bytes(path):
    return sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(path) for f in fs)


def export_scene(make_scene, sets, out, nf, frame_ms=90, phases=None, default='noon', check=True):
    """Export one mountain: sets = {set/keyframe name: argument for make_scene} (e.g. {'noon': 'noon',
    'night': 'night'}); writes <out>/palettes.json and one folder per set. With check, recomposes every
    frame from the files. Returns {set: differing pixels} (all 0 when exact).
    phases: overrides for the app phase -> set table, merged over the default (PHASES, each phase mapped to
    its set when that set exists, else `default`): e.g. Rainier's dawn still, phases={'dawn': 'dawn',
    'goldenAM': 'dawn'}. Unknown phase names or sets raise (a typo would otherwise ship silently)."""
    os.makedirs(out, exist_ok=True)
    table = {k: (v if v in sets else default) for k, v in PHASES.items()}
    for k, v in (phases or {}).items():
        if k not in PHASES:
            raise ValueError(f'unknown phase {k!r}; phases are {sorted(PHASES)}')
        if v not in sets:
            raise ValueError(f'phase {k!r} -> {v!r}: no such set (sets: {sorted(sets)})')
        table[k] = v
    keyframes, result = {}, {}
    for name, arg in sets.items():
        sc = make_scene(arg)
        setdir = os.path.join(out, name)
        motion, frames = build_set(sc, setdir, nf, frame_ms)
        keyframes[name] = {'set': name, 'colors': ['%02x%02x%02x' % tuple(int(v) for v in c) for c in sc.P.cols]}
        if check:
            result[name] = check_set(setdir, frames)
            for fi, f in enumerate(frames):
                assert np.array_equal(f, sc.frame(fi)), f'frame() not deterministic at {fi}'
    pal = {'format': FORMAT, 'width': W, 'height': H, 'transparent': T, 'default': default,
           'keyframes': keyframes, 'phases': table,
           'sweep': None}
    json.dump(pal, open(os.path.join(out, 'palettes.json'), 'w'), indent=1)
    return result
