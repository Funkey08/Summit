"""Motion kit for summit-looks/2: one-line helpers that give a layered scene life (docs/looks-format.md,
"Motion kit"). Every helper returns a list of sprite specs, ready for `LookExport.add_sprites(specs, z=...)`
(or one by one: `ex.add_sprite(**spec, z=...)`). All motion is periodic in the phase loop; every pixel is
hard-edged (no blur, no soft glow: alpha only fades whole dots/dashes in and out).

    from layers import LookExport
    from motion_kit import (sky_mask, stars_from_sky, windows_twinkle, water_glints, bird_flock, cloud_drift,
                            summit_plume, poster_cloud)
    ex.add_sprites(stars_from_sky(night_rgb, sky_mask(night_rgb), n=90, seed=3, moon=(2100, 220, 84)), z="back")
    ex.add_sprites(windows_twinkle([(x, y), ...]), z="town")              # the lit windows the art drew
    ex.add_sprites(water_glints(night_rgb, water, seed=5, along=(1840, 2080)), z="back")
    ex.add_sprites(bird_flock([(-80, 420), (900, 330), (2660, 380)], n=4, period=36), z="back")
    ex.add_sprites(cloud_drift(poster_cloud(520, 150, light, shade), y=170, period=72), z="back")
    ex.add_sprites(summit_plume((1440, 222), length=150, color=(244, 246, 250)), z="back")

Coordinates are canvas px (2560x1640 = the 1280x820 app frame @2x). Periods are multiples of 0.9 s so a
phase `loop` of 72 or 144 s divides them all and the 90 ms GIF previews loop exactly.
"""
import math

import numpy as np
from PIL import Image, ImageDraw

CANVAS_W, CANVAS_H = 2560, 1640


def _rgba(c, a=255):
    c = tuple(int(v) for v in c)
    return c[:3] + ((c[3],) if len(c) > 3 else (a,))


def _dot(size, color):
    im = Image.new("RGBA", (size, size), _rgba(color))
    return im


# ------------------------------------------------------------------------------------------------ masks

def sky_mask(rgb, tol=26, run=4):
    """Open sky as a boolean (H, W) mask: per column, rows from the top down to the first place where the colour
    leaves the sky's running colour by more than `tol` (sum of |dRGB|) for `run` rows in a row (so stars and thin
    specks do not end the sky). Good for flat poster skies; art builders with their own sky mask should pass it."""
    a = np.asarray(rgb.convert("RGB") if isinstance(rgb, Image.Image) else rgb, dtype=np.int32)[..., :3]
    H, W = a.shape[:2]
    m = np.zeros((H, W), bool)
    ref = a[0].astype(np.float64)
    bad = np.zeros(W, np.int32)
    end = np.full(W, H, np.int32)
    alive = np.ones(W, bool)
    for y in range(H):
        d = np.abs(a[y] - ref).sum(axis=1)
        far = d > tol
        bad = np.where(far, bad + 1, 0)
        stop = alive & (bad >= run)
        end[stop] = y - run + 1
        alive &= ~stop
        if not alive.any():
            break
        ok = alive & ~far
        ref[ok] = ref[ok] * 0.7 + a[y][ok] * 0.3
    for x in range(W):
        m[: end[x], x] = True
    return m


def _erode(mask, r):
    """Boolean erosion by a (2r+1) square (pure numpy)."""
    m = mask.copy()
    for _ in range(r):
        n = m.copy()
        n[1:] &= m[:-1]
        n[:-1] &= m[1:]
        n[:, 1:] &= m[:, :-1]
        n[:, :-1] &= m[:, 1:]
        m = n
    return m


# ------------------------------------------------------------------------------------------------ stars

def stars_from_sky(night_rgb, sky_mask, n=80, seed=0, moon=None, margin=10, color=(255, 246, 222),
                   period=4.5, levels=((4, 1.0), (2, 0.85), (2, 0.55)), name="stars"):
    """Twinkling stars placed only in open night sky: never over land (sky_mask eroded by `margin` px), never under
    or beside the moon disc (`moon` = (cx, cy, r) canvas px; stars keep 2.2 r away). 1-2 px @2x... dots in
    `levels` = ((size px @2x, peak alpha), ...) brightness classes (default one bright 4 px @2x = 2 pt class and two
    small ones); each class is one twinkle sprite with its own per-star phases. Darker sky gets more stars
    (density follows 1 - luminance). Returns sprite specs for add_sprites.

    Example: ex.add_sprites(stars_from_sky(rgb, sky_mask(rgb), n=90, seed=3, moon=(2100, 220, 84)), z="back")"""
    a = np.asarray(night_rgb.convert("RGB") if isinstance(night_rgb, Image.Image) else night_rgb, dtype=np.float64)
    H, W = a.shape[:2]
    m = _erode(np.asarray(sky_mask, bool), margin)
    if moon is not None:
        cx, cy, r = moon
        yy, xx = np.mgrid[0:H, 0:W]
        m &= (xx - cx) ** 2 + (yy - cy) ** 2 > (2.2 * r) ** 2
    ys, xs = np.nonzero(m)
    if len(xs) == 0:
        return []
    lum = (a[ys, xs] @ np.array([0.299, 0.587, 0.114])) / 255.0
    wgt = np.clip(1.0 - lum, 0.05, 1.0) ** 2
    rng = np.random.default_rng(seed)
    pick = rng.choice(len(xs), size=min(n * 3, len(xs)), replace=False, p=wgt / wgt.sum())
    pts = []
    for i in pick:   # keep stars >= 28 px apart (no clumps)
        x, y = int(xs[i]), int(ys[i])
        if all((x - px) ** 2 + (y - py) ** 2 >= 28 ** 2 for px, py in pts):
            pts.append((x, y))
        if len(pts) >= n:
            break
    weights = [0.15, 0.35, 0.5][: len(levels)]
    out = []
    k = 0
    for li, (size, peak) in enumerate(levels):
        cnt = int(round(len(pts) * weights[li] / sum(weights)))
        sel = pts[k: k + cnt] if li < len(levels) - 1 else pts[k:]
        k += cnt
        if not sel:
            continue
        out.append(dict(name=f"{name}-{li}", image_or_frames=_dot(size, color),
                        motion={"type": "twinkle", "period": period, "min": round(0.25 * peak, 3),
                                "max": peak, "points": [[float(x), float(y), round(float(rng.uniform(0, 1)), 3) % 1.0]
                                                        for x, y in sel]}))
    return out


# ------------------------------------------------------------------------------------------------ town lights

def windows_twinkle(points, color=(255, 214, 128), size=4, flicker=0.18, seed=0, period=3.6, name="windows"):
    """Night town lights at the art builder's own `points` [(x, y), ...] (centres, canvas px; never guessed: a
    light needs a house under it at noon). Most stay steady (one static sprite of hard size-px squares); a
    `flicker` share fades between 45% and 100% on its own phase. Returns sprite specs.

    Example: ex.add_sprites(windows_twinkle([(452, 1092), (470, 1090), (1980, 1088)]), z="town")"""
    pts = [(float(x), float(y)) for x, y in points]
    if not pts:
        return []
    rng = np.random.default_rng(seed)
    fl = rng.random(len(pts)) < flicker
    out = []
    steady = [p for p, f in zip(pts, fl) if not f]
    if steady:
        x0 = int(math.floor(min(p[0] for p in steady) - size / 2))
        y0 = int(math.floor(min(p[1] for p in steady) - size / 2))
        x1 = int(math.ceil(max(p[0] for p in steady) + size / 2))
        y1 = int(math.ceil(max(p[1] for p in steady) + size / 2))
        im = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for x, y in steady:
            l, t = int(round(x - size / 2)) - x0, int(round(y - size / 2)) - y0
            d.rectangle((l, t, l + size - 1, t + size - 1), fill=_rgba(color))
        out.append(dict(name=f"{name}-steady", image_or_frames=im, motion={"type": "static", "x": x0, "y": y0}))
    flick = [p for p, f in zip(pts, fl) if f]
    if flick:
        out.append(dict(name=f"{name}-flicker", image_or_frames=_dot(size, color),
                        motion={"type": "twinkle", "period": period, "min": 0.45, "max": 1.0,
                                "points": [[x, y, round(float(rng.uniform(0, 1)), 3) % 1.0] for x, y in flick]}))
    return out


# ------------------------------------------------------------------------------------------------ water

def water_glints(rgb, water_mask, seed=0, along=None, frames=3, fps=10.0 / 3.0, density=0.0035, lift=0.55,
                 tint=(255, 244, 214), core=None, name="glints"):
    """A `frames` sprite of short, hard-edged horizontal glints that shimmer on water: each of `frames` frames
    (3-4, at ~3 fps: default 3 frames, period 0.9 s) scatters sparse 2 px-tall dashes on fine, irregular rows,
    confined to `water_mask` (bool H x W). `along` = (x0, x1) keeps them to a sun/moon column (dashes densest and
    longest near the column's middle, sparse edge glints at its sides); without it they spread over the whole
    water. A dash's colour is its own water pixel lifted `lift` toward `tint`. `core` = (x0, x1) optionally adds a
    narrow continuous core strip (1 dash per row) for a moon path drawn by the kit alone. Returns sprite specs.

    Example: ex.add_sprites(water_glints(night_rgb, lake_mask, seed=5, along=(1840, 2080)), z="back")"""
    a = np.asarray(rgb.convert("RGB") if isinstance(rgb, Image.Image) else rgb, dtype=np.float64)
    wm = np.asarray(water_mask, bool)
    H, W = wm.shape
    ys, xs = np.nonzero(wm)
    if len(xs) == 0:
        return []
    if along is not None:
        x0, x1 = along
    else:
        x0, x1 = int(xs.min()), int(xs.max()) + 1
    y0, y1 = int(ys.min()), int(ys.max()) + 1
    bx0, bx1 = max(0, int(x0) - 24), min(W, int(x1) + 24)
    rng = np.random.default_rng(seed)
    tint = np.array(tint, np.float64)
    ims = []
    mid, half = (x0 + x1) / 2.0, max(1.0, (x1 - x0) / 2.0)
    for f in range(frames):
        im = np.zeros((y1 - y0, bx1 - bx0, 4), np.uint8)
        y = y0 + int(rng.integers(0, 4))
        while y < y1 - 1:
            depth = (y - y0) / max(1, y1 - y0)            # further down = nearer = a bit longer, more
            nrow = rng.poisson(max(0.2, density * (x1 - x0) * (0.6 + 0.8 * depth)))
            for _ in range(nrow):
                if along is not None:
                    off = rng.normal(0, 0.55) * half          # densest at the column's middle
                    cx = mid + off
                else:
                    cx = rng.uniform(x0, x1)
                near_mid = max(0.0, 1.0 - abs(cx - mid) / half) if along is not None else 0.7
                L = int(round(4 + (10 + 18 * depth) * near_mid * rng.uniform(0.4, 1.0)))
                l, r = int(round(cx - L / 2)), int(round(cx + L / 2))
                l, r = max(l, bx0), min(r, bx1)
                if r - l < 3:
                    continue
                for yy in (y, y + 1):                          # 2 px @2x = 1 pt tall, hard edges
                    if yy >= y1:
                        continue
                    seg = wm[yy, l:r]
                    if not seg.all():                          # whole dash on water, or none
                        continue
                    c = a[yy, l:r] * (1 - lift) + tint * lift
                    im[yy - y0, l - bx0: r - bx0, :3] = np.clip(c, 0, 255).astype(np.uint8)
                    im[yy - y0, l - bx0: r - bx0, 3] = 255
            y += int(rng.integers(5, 13)) if along is not None else int(rng.integers(7, 19))   # irregular rows
        if core is not None:
            cx0, cx1 = core
            for yy in range(y0, y1, 2):
                if (yy - y0) // 2 % 3 == f % 3:
                    continue
                w = int(round((cx1 - cx0) * (0.5 + 0.5 * (yy - y0) / max(1, y1 - y0))))
                c0 = int(round((cx0 + cx1) / 2 - w / 2 + rng.integers(-2, 3)))
                seg = slice(max(bx0, c0), min(bx1, c0 + w))
                ok = wm[yy, seg]
                cols = np.arange(seg.start, seg.stop)[ok]
                if len(cols):
                    c = a[yy, cols] * (1 - lift) + tint * lift
                    im[yy - y0, cols - bx0, :3] = np.clip(c, 0, 255).astype(np.uint8)
                    im[yy - y0, cols - bx0, 3] = 255
        ims.append(Image.fromarray(im, "RGBA"))
    period = frames / float(fps)
    return [dict(name=name, image_or_frames=ims,
                 motion={"type": "frames", "x": bx0, "y": y0, "fps": float(fps),
                         "period": period})]


# ------------------------------------------------------------------------------------------------ birds

def bird_frames(span=26, color=(40, 38, 46)):
    """Two angular wing-beat frames of a far bird (hard polygons): wings up (a shallow V) and wings down."""
    h = max(8, span // 2)
    out = []
    for up in (True, False):
        im = Image.new("RGBA", (span, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        c, mid = span / 2.0, h / 2.0
        tip = 1 if up else h - 2
        body = mid + (1 if up else -1)
        t = max(2, span // 10)
        d.polygon([(0, tip), (c, body), (span - 1, tip), (span - 1, tip + t), (c, body + t), (0, tip + t)],
                  fill=_rgba(color))
        out.append(im)
    return out


def bird_flock(path_points, n=4, period=36.0, span=26, color=(40, 38, 46), seed=0, beat_fps=10.0 / 3.0,
               name="bird"):
    """A small flock (n = 3-5) flying along `path_points` [(x, y), ...] (canvas px; start and end OFF-screen so
    the flock leaves before it re-enters at the loop seam) once per `period` s, wings beating with 2 angular
    frames. Each bird is the same path shifted into a loose V and slightly out of step. Returns sprite specs.

    Example: ex.add_sprites(bird_flock([(-80, 420), (900, 330), (2660, 380)], n=4, period=36), z="back")"""
    rng = np.random.default_rng(seed)
    out = []
    pts = [(float(x), float(y)) for x, y in path_points]
    total = sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(pts, pts[1:]))
    beat = 2.0 / beat_fps                      # one up+down cycle
    k = max(1, int(round(period / beat)))      # period x fps a whole multiple of 2 frames
    fps = 2.0 * k / period
    for i in range(n):
        side = (i + 1) // 2 * (1 if i % 2 else -1)
        dx = -abs(side) * span * 1.7 + rng.uniform(-4, 4)
        dy = side * span * 0.9 + rng.uniform(-3, 3)
        phase = round(float(dx / total) % 1.0, 5) % 1.0 if total else 0.0   # behind the leader on the path
        fr = bird_frames(int(span * rng.uniform(0.85, 1.1)) // 2 * 2, color)
        if i % 2:
            fr = fr[::-1]                      # half the flock beats in counter-step
        out.append(dict(name=f"{name}-{i}", image_or_frames=fr,
                        motion={"type": "path", "period": float(period), "fps": fps,
                                "phase": phase,
                                "points": [[round(x, 1), round(y + dy, 1)] for x, y in pts]}))
    return out


# ------------------------------------------------------------------------------------------------ clouds

def poster_cloud(w, h, light, shade, seed=0, lobes=6):
    """A hard-edged poster cloud sprite (RGBA, cropped): a shaded mass of ellipses under lit lobes, flat foot."""
    rng = np.random.default_rng(seed)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    foot = h * 0.86
    rs = []
    for i in range(lobes):
        cx = w * (0.14 + 0.72 * i / (lobes - 1)) + rng.uniform(-8, 8)
        r = h * (0.22 + 0.2 * math.sin(math.pi * (i + 0.5) / lobes)) * rng.uniform(0.85, 1.05)
        rs.append((cx, r))
    for cx, r in rs:
        d.ellipse((cx - r * 1.25, foot - 2 * r, cx + r * 1.25, foot), fill=_rgba(shade))
    for cx, r in rs:
        d.ellipse((cx - r * 1.2 - 6, foot - 2 * r - 6, cx + r * 1.2 - 14, foot - 18), fill=_rgba(light))
    d.rectangle((0, foot, w, h), fill=(0, 0, 0, 0))
    return im.crop(im.getchannel("A").getbbox())


def cloud_drift(cloud_rgba, y, period, canvas_w=CANVAS_W, start=0.0, direction=1, alpha=1.0, name="cloud"):
    """A cloud that drifts across the whole canvas and wraps seamlessly: it leaves one side exactly as its copy
    enters the other (span = canvas_w + sprite width), so the loop has no seam. `start` (0..1) = where along its
    trip it is at t = 0; direction -1 drifts right-to-left. Returns sprite specs.

    Example: ex.add_sprites(cloud_drift(poster_cloud(520, 150, light, shade, seed=1), y=170, period=72), z="back")"""
    im = cloud_rgba if isinstance(cloud_rgba, Image.Image) else Image.fromarray(np.asarray(cloud_rgba, np.uint8))
    w = im.size[0]
    span = float(canvas_w + w)
    v = direction * span / float(period)
    x = -w + start * span if direction > 0 else canvas_w - start * span
    return [dict(name=name, image_or_frames=im, alpha=alpha,
                 motion={"type": "drift", "x": round(x, 3), "y": float(y), "vx": round(v, 6),
                         "period": float(period)})]


# ------------------------------------------------------------------------------------------------ plume

def summit_plume(summit, length=150, height=None, color=(244, 246, 250), shade=None, direction=1, period=7.2,
                 amp=0.06, seed=0, name="plume"):
    """A small hard-edged snow plume blown off the summit (canvas px `summit` = the tip (x, y)): a long, low wedge
    of 2-3 angular tongues (lit over a shaded under-tongue), leaning downwind (`direction` 1 = to the right), that
    breathes (scale 1 +- amp about the summit end). Returns sprite specs.

    Example: ex.add_sprites(summit_plume((1440, 222), length=150), z="back")"""
    rng = np.random.default_rng(seed)
    L = int(length)
    H = int(height or max(18, L * 0.22))
    shade = shade or tuple(int(c * 0.86) for c in color[:3])
    im = Image.new("RGBA", (L, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    top = H * 0.25
    for k, (col, dy, lf) in enumerate(((shade, H * 0.28, 0.82), (color, 0.0, 1.0))):
        pts = [(0, top + dy + 2)]
        nt = 3
        for j in range(1, nt + 1):
            xj = L * lf * j / nt
            yj = top + dy + (H - top - dy) * 0.12 * j + rng.uniform(-2, 2)
            pts.append((xj * 0.82, yj - 3))
            pts.append((xj, yj + H * 0.08))
        pts.append((L * lf * 0.55, top + dy + H * 0.42))
        pts.append((0, top + dy + H * 0.3))
        d.polygon([(min(L - 1, max(0, x)), min(H - 1, max(0, y))) for x, y in pts], fill=_rgba(col))
    if direction < 0:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    bb = im.getchannel("A").getbbox()
    im = im.crop(bb)
    sx, sy = summit
    ax = 0.0 if direction > 0 else 1.0
    x = sx - ax * im.size[0]
    y = sy - (top + 2 - bb[1])
    return [dict(name=name, image_or_frames=im,
                 motion={"type": "breathe", "x": round(x, 2), "y": round(y, 2), "amp": amp, "anchor": [ax, 0.2],
                         "period": float(period)})]
