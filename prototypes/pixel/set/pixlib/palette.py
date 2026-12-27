"""Palettes: named hue-shifted ramps per time-of-day keyframe, merged into one indexed palette (<= 48).

A *spec* is a dict name -> hex string or list of hex strings (a ramp, light -> dark). Keyframes are
specs per hour ('noon', 'night' at least; 'dawn'/'dusk' optional, or blend_spec(noon, night, t) with a
warm tint as a starting point). Palette(spec) dedupes, then merges the closest entries of DIFFERENT ramps
until it fits the target; two steps of one ramp never merge, protected accents never merge.
"""
import colorsys

PROTECT = {'sun', 'moon', 'win', 'lamp', 'hiker', 'star', 'glint', 'headlamp'}
TARGET = 48


def hexrgb(h):
    n = int(h[1:], 16)
    return (n >> 16 & 255, n >> 8 & 255, n & 255)


def rgbhex(c):
    return '#%02x%02x%02x' % tuple(int(max(0, min(255, round(v)))) for v in c)


def ramp_from(mid, n=4, light=0.16, hue=0.035, sat=0.06):
    """A hue-shifted ramp of n steps light -> dark around `mid` (hex).

    Each step toward light moves the hue toward yellow (warm), each step toward dark toward blue
    (cool) by `hue` turns, value by `light`, and saturation rises into the shadows by `sat`.
    """
    r, g, b = (v / 255 for v in hexrgb(mid))
    h, s, v = colorsys.rgb_to_hsv(r, g, b)
    out = []
    for i in range(n):
        k = (n - 1) / 2 - i          # + = lighter
        hh = h
        # rotate toward yellow (1/6) when lighter, toward blue (2/3) when darker
        target = 1 / 6 if k > 0 else 2 / 3
        d = ((target - h + 0.5) % 1) - 0.5
        hh = (h + max(-abs(d), min(abs(d), abs(k) * hue)) * (1 if d >= 0 else -1)) % 1
        ss = max(0, min(1, s - k * sat))
        vv = max(0, min(1, v + k * light))
        out.append(rgbhex([c * 255 for c in colorsys.hsv_to_rgb(hh, ss, vv)]))
    return out


def blend_spec(a, b, t, tint=None, tint_amt=0.0):
    """Blend two keyframe specs ramp by ramp (same keys and lengths): the dawn/dusk hook.

    tint: optional hex pulled in by tint_amt (e.g. '#ff9a5a' for a low warm sun). Accents keep a's value.
    """
    out = {}
    tc = hexrgb(tint) if tint else None
    for k, va in a.items():
        vb = b.get(k, va)
        la, lb = (va if isinstance(va, list) else [va]), (vb if isinstance(vb, list) else [vb])
        res = []
        for j, ca in enumerate(la):
            cb = lb[min(j, len(lb) - 1)]
            if k in PROTECT:
                res.append(ca)
                continue
            x, y = hexrgb(ca), hexrgb(cb)
            c = [x[i] + (y[i] - x[i]) * t for i in range(3)]
            if tc:
                c = [c[i] + (tc[i] - c[i]) * tint_amt for i in range(3)]
            res.append(rgbhex(c))
        out[k] = res if isinstance(va, list) else res[0]
    return out


class Palette:
    """One indexed palette. P('snow', 0) -> index; P.ramp('snow') -> [indices light -> dark].

    keep_apart: list of sets of ramp names that must never share an entry (e.g. {'rock', 'forest'}).
    P.cols: list of RGB tuples; P.merged: merge log; P.raw_entries: count before merging.
    """

    def __init__(self, spec, target=TARGET, protect=PROTECT, keep_apart=()):
        self.cols, self.idx = [], {}
        keys = []
        for k, v in spec.items():
            for j, c in enumerate(v if isinstance(v, list) else [v]):
                rgb = hexrgb(c)
                if rgb not in self.cols:
                    self.cols.append(rgb)
                    keys.append(set())
                i = self.cols.index(rgb)
                keys[i].add(k)
                self.idx[(k, j)] = i
        self.raw_entries = len(self.cols)
        alive = list(range(len(self.cols)))
        remap = {i: i for i in alive}
        self.merged = []
        while len(alive) > target:
            best = None
            for a in range(len(alive)):
                i = alive[a]
                if keys[i] & protect:
                    continue
                for b in range(a + 1, len(alive)):
                    j = alive[b]
                    if keys[j] & protect or keys[i] & keys[j]:
                        continue
                    if any((keys[i] | keys[j]) >= s for s in keep_apart):
                        continue
                    ci, cj = self.cols[i], self.cols[j]
                    d = 2 * (ci[0] - cj[0]) ** 2 + 4 * (ci[1] - cj[1]) ** 2 + 3 * (ci[2] - cj[2]) ** 2
                    if best is None or d < best[0]:
                        best = (d, i, j)
            if best is None:
                break
            d, i, j = best
            self.merged.append(('/'.join(sorted(keys[j])), rgbhex(self.cols[j]),
                                '/'.join(sorted(keys[i])), rgbhex(self.cols[i]), round(d ** 0.5 / 3, 1)))
            keys[i] |= keys[j]
            alive.remove(j)
            for k2, v2 in remap.items():
                if v2 == j:
                    remap[k2] = i
        order = {old: new for new, old in enumerate(alive)}
        self.cols = [self.cols[i] for i in alive]
        self.idx = {k: order[remap[v]] for k, v in self.idx.items()}

    def __call__(self, k, j=0):
        return self.idx[(k, j)]

    def has(self, k):
        return (k, 0) in self.idx

    def ramp(self, k):
        n = 0
        while (k, n) in self.idx:
            n += 1
        return [self.idx[(k, j)] for j in range(n)]

    def nearest(self, rgb, among=None):
        """Index of the palette colour closest to rgb (optionally among a list of indices)."""
        cand = among if among is not None else range(len(self.cols))
        return min(cand, key=lambda i: sum((self.cols[i][q] - rgb[q]) ** 2 for q in range(3)))


class NamedPalette:
    """Adapter for scenes with their own FIXED named palette (no merging), so every pixlib helper (paint_sky,
    cloud_sprite, make_lut(flatten=...), paint_lake, despeckle, headlamp, ...) can draw into it.

        I = {'sky0': 0, 'sky1': 1, ..., 'wa0': 20, ...}    # the scene's name -> index table
        cols = [(r, g, b), ...]                            # index -> RGB (or hex strings)
        PA = NamedPalette(I, cols, ramps={'water': ['wa0', 'wa1', 'wa2', 'wa3']})
        PA('lamp'); PA('sky', 2); PA.ramp('cloud'); PA.has('glint')

    ramps: {pixlib ramp name: [scene names light -> dark]}. With auto=True, every family of names
    '<stem><digit>' (sky0..sky4, cl0..cl3) is also a ramp under its stem ('sky', 'cl'); explicit ramps
    win. A plain scene name is a one-step ramp. Water ramps may be shorter than pixlib's 7 steps (paint_lake
    then uses the last step for its dark tone). Replaces the per-scene `_PA` classes (matterhorn, aoraki)."""

    def __init__(self, index, cols, ramps=None, auto=True):
        import re
        self.index = dict(index)
        self.cols = [hexrgb(c) if isinstance(c, str) else tuple(int(v) for v in c) for c in cols]
        self.ramps = {}
        if auto:
            fam = {}
            for name in self.index:
                m = re.fullmatch(r'(.*?[A-Za-z_])(\d+)', name)
                if m:
                    fam.setdefault(m.group(1), []).append((int(m.group(2)), name))
            for stem, items in fam.items():
                self.ramps[stem] = [n for _, n in sorted(items)]
        for k, v in (ramps or {}).items():
            self.ramps[k] = list(v)

    def __call__(self, name, k=0):
        if name in self.ramps:
            return self.index[self.ramps[name][k]]
        if k:
            raise KeyError(f'{name} is not a ramp')
        return self.index[name]

    def has(self, name):
        return name in self.index or name in self.ramps

    def ramp(self, name):
        if name in self.ramps:
            return [self.index[n] for n in self.ramps[name]]
        return [self.index[name]] if name in self.index else []

    def nearest(self, rgb, among=None):
        cand = among if among is not None else range(len(self.cols))
        return min(cand, key=lambda i: sum((self.cols[i][q] - rgb[q]) ** 2 for q in range(3)))
