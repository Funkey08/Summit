"""Canvas: 320x205 index arrays, x4 export, Bayer matrix, deterministic noise."""
import os
import numpy as np
from PIL import Image

W, H, SCALE = 320, 205, 4          # 320x205 art pixels -> 1280x820 app crop
FPS = 12                           # motion at 12 fps or less, whole pixels only

BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16
BY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]   # BY[y, x] in (0, 1): ordered-dither threshold


def rng(seed):
    """Deterministic numpy generator (fix every seed in a scene)."""
    return np.random.default_rng(seed)


def vnoise(seed, n=512):
    """1-D smooth value noise f(x) in 0..1 (periodic with period n)."""
    p = rng(seed).random(n)

    def f(x):
        x = np.asarray(x, dtype=float)
        i = np.floor(x).astype(int)
        t = x - i
        u = t * t * (3 - 2 * t)
        return p[i % n] + (p[(i + 1) % n] - p[i % n]) * u
    return f


def vnoise2(seed, n=64):
    """2-D value noise f(x, y) in 0..1 (random n x n grid, smoothstep bilinear, periodic with period n).
    Use for ground/wall patches (tussock, bog, gravel, lichen): n(x) + n(y) gives plaid bands and
    n(x/a + y*b) diagonal streaks. Scalars or numpy arrays (same values either way; lifted from
    mount-kenya.py, values identical)."""
    g = rng(seed).random((n, n))

    def f(x, y):
        x = np.asarray(x, dtype=float)
        y = np.asarray(y, dtype=float)
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        tx, ty = x - xi, y - yi
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a, b = g[yi % n, xi % n], g[yi % n, (xi + 1) % n]
        c, d = g[(yi + 1) % n, xi % n], g[(yi + 1) % n, (xi + 1) % n]
        v = (a + (b - a) * tx) * (1 - ty) + (c + (d - c) * tx) * ty
        return float(v) if np.ndim(v) == 0 else v
    return f


def layer(fill=-1):
    """A new H x W index layer (-1 = transparent)."""
    return np.full((H, W), fill, dtype=np.int16)


def put(img, x, y, c):
    """Set one pixel if inside the canvas (x, y may be floats; rounded down)."""
    x, y = int(x), int(y)
    if 0 <= x < W and 0 <= y < H:
        img[y, x] = c


def stamp(img, src, mask=None):
    """Copy the opaque pixels of layer `src` onto img (optionally only where mask is False)."""
    m = src >= 0
    if mask is not None:
        m &= ~mask
    img[m] = src[m]


compose = stamp


def despeckle(img, mask=None, passes=1):
    """Replace every isolated pixel (different from all 4 neighbours) by its most common neighbour colour,
    optionally only where mask is true. Removes single-pixel speckle left by noise-driven shading without
    touching edges, lines or 2+ pixel features. In place; returns the number of pixels changed."""
    changed = 0
    for _ in range(passes):
        f = img
        c = f[1:-1, 1:-1]
        nb = np.stack([f[:-2, 1:-1], f[2:, 1:-1], f[1:-1, :-2], f[1:-1, 2:]])
        iso = (c >= 0) & (nb != c).all(0) & (nb >= 0).all(0)
        if mask is not None:
            iso &= mask[1:-1, 1:-1].astype(bool)
        ys, xs = np.nonzero(iso)
        for y, x in zip(ys, xs):
            v, n = np.unique(nb[:, y, x], return_counts=True)
            img[y + 1, x + 1] = v[n.argmax()]
        changed += len(ys)
    return changed


def widen_hairlines(img, mask=None, min_len=6, side=1):
    """Widen every strict 1-px vertical line (both neighbours one colour, >= min_len rows) to 2 px by copying it
    onto its `side` neighbour (+1 right, -1 left), only where mask is true. For fall-line gullies/ribs that
    converge to 1 px near a summit, snags, scratches. In place; returns the number of pixels changed. Never
    run it on layers with deliberate 1-px features (poles, masts, flag strings)."""
    a = img
    Hh, Ww = a.shape
    v = np.zeros(a.shape, dtype=bool)
    v[:, 1:-1] = (a[:, 1:-1] != a[:, :-2]) & (a[:, 1:-1] != a[:, 2:]) & (a[:, :-2] == a[:, 2:]) & (a[:, 1:-1] >= 0)
    if mask is not None:
        v &= mask.astype(bool)
    changed = 0
    for x in range(1, Ww - 1):
        y = 0
        while y < Hh:
            if v[y, x]:
                y0 = y
                while y < Hh and v[y, x]:
                    y += 1
                if y - y0 >= min_len and 0 <= x + side < Ww:
                    seg = slice(y0, y)
                    ok = a[seg, x + side] >= 0
                    a[seg, x + side] = np.where(ok, a[seg, x], a[seg, x + side])
                    changed += int(ok.sum())
            y += 1
    return changed


def to_pimage(P, img, scale=SCALE):
    """Indexed PIL image ('P' mode) with the scene palette, scaled nearest-neighbour."""
    assert img.min() >= 0, 'transparent pixel left in a frame'
    im = Image.fromarray(img.astype(np.uint8), 'P')
    flat = [v for c in P.cols for v in c]
    im.putpalette(flat + [0] * (768 - len(flat)))
    return im.resize((img.shape[1] * scale, img.shape[0] * scale), Image.NEAREST) if scale != 1 else im


def save_still(P, img, out_dir, peak, hour):
    """Write <peak>-h<hour>-app.png (1280x820 RGB) and <peak>-h<hour>-native.png (320x205). Returns paths."""
    os.makedirs(out_dir, exist_ok=True)
    app = os.path.join(out_dir, f'{peak}-h{hour}-app.png')
    nat = os.path.join(out_dir, f'{peak}-h{hour}-native.png')
    to_pimage(P, img).convert('RGB').save(app)
    to_pimage(P, img, 1).convert('RGB').save(nat)
    return app, nat
