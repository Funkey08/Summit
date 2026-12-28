"""Water (STYLE.md sec. 6): broken waterline, glints, night light streaks. The mirror itself is terrain.render's
(refl_k / refl_fit / squash). These draw what sits on top, each into a layer that can be marked for motion.
"""
import numpy as np
from PIL import ImageDraw

from . import grain


def shore_rows(wat):
    """Top water row per column (-1 where a column has no water)."""
    has = wat.any(axis=0)
    top = np.argmax(wat, axis=0)
    top[~has] = -1
    return top


def waterline(layer, wat, lit_ink, dark_ink, seed=3, calm=0.35):
    """A BROKEN waterline: short sky-lit runs and the shore's dark reflection elsewhere (never one ruled line).
    Runs are >= 6 app px long, 2 app px tall; `calm` = share of the shore that gets a lit run."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(layer)
    dr = ImageDraw.Draw(layer)
    top = shore_rows(wat)
    W = len(top)
    x = 0
    while x < W:
        run = int(rng.uniform(6, 40) * s)
        if top[x] >= 0:
            ink = lit_ink if rng.random() < calm else dark_ink
            y = top[x] + 1
            dr.rectangle([x, y, min(W - 1, x + run), y + 2 * s - 1], fill=tuple(ink) + (255,))
        x += run + int(rng.uniform(4, 30) * s)


def glints(layer, wat, centre_x, colour, n=40, spread=0.12, seed=5, depth=(0.0, 1.0)):
    """Fixed glint dashes under the sun/moon (blink in the app: kind 'glint'), widening toward the viewer.
    Dashes 4-14 app px long x 2 px tall, never a dense ladder."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(layer)
    H, W = wat.shape
    dr = ImageDraw.Draw(layer)
    rows = np.nonzero(wat.any(axis=1))[0]
    if not len(rows):
        return
    y0, y1 = rows.min(), rows.max()
    for _ in range(n):
        t = rng.uniform(*depth)
        y = int(y0 + (y1 - y0) * t)
        x = int(centre_x + rng.normal(0, W * spread * (0.3 + t)))
        ln = int(rng.uniform(4, 14) * s * (0.5 + t))
        if 0 <= x < W and wat[y, min(W - 1, x)] and wat[y, min(W - 1, x + ln)]:
            dr.rectangle([x, y, x + ln, y + 2 * s - 1], fill=tuple(colour) + (int(140 + 100 * rng.random()),))


def streaks(layer, wat, lights, colour, seed=7, length=0.6):
    """Night: a broken vertical light streak under each lit window/lamp that is above the water.
    lights = list of (x, y) canvas px. Streak = staggered 2-app-px dashes fading downward."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(layer)
    H, W = wat.shape
    dr = ImageDraw.Draw(layer)
    top = shore_rows(wat)
    for (x, y) in lights:
        xi = int(np.clip(x, 0, W - 1))
        if top[xi] < 0 or top[xi] < y:
            continue
        ys = top[xi] + 2 * s
        yl = ys + (H - ys) * length * rng.uniform(0.4, 1.0)
        yy = ys
        while yy < yl:
            a = int(220 * (1 - (yy - ys) / max(1, yl - ys)))
            w = s * rng.uniform(1.5, 3.0)
            dr.rectangle([x - w + rng.normal(0, s), yy, x + w, yy + 2 * s - 1], fill=tuple(colour) + (a,))
            yy += 3 * s * rng.uniform(1.0, 1.8)
