"""People, animals, boats, birds, flags, smoke (STYLE.md sec. 8). Poster scale: living things may be drawn
bigger than true (people 5-14 app px tall in the near band only), always standing on something, lit side toward
the sun. Each returns nothing; moving ones should be drawn into a motion layer by the caller.
"""
import numpy as np
from PIL import ImageDraw

from . import grain


def _poly(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


def person(img, x, yb, h, coat, skin=(214, 170, 140), legs=(50, 46, 60), pack=None, face=1):
    """A walker: legs, coat, head, optional pack (hiker). h canvas px (>= 5 app px)."""
    dr = ImageDraw.Draw(img)
    w = h * 0.32
    dr.rectangle([x - w * 0.45, yb - h * 0.42, x - w * 0.05, yb], fill=legs)
    dr.rectangle([x + w * 0.05, yb - h * 0.42, x + w * 0.45, yb - h * 0.02], fill=legs)
    dr.rectangle([x - w * 0.55, yb - h * 0.8, x + w * 0.55, yb - h * 0.38], fill=coat)
    r = h * 0.12
    dr.ellipse([x - r, yb - h - r * 0.2, x + r, yb - h * 0.78], fill=skin)
    if pack:
        dr.rectangle([x - face * w * 0.95, yb - h * 0.82, x - face * w * 0.45, yb - h * 0.45], fill=pack)


def cow(img, x, yb, h, body, patch=None, face=1):
    """Alpine cow (Hérens black / brown Swiss), side view."""
    dr = ImageDraw.Draw(img)
    L = h * 1.5
    dr.rectangle([x - L / 2, yb - h * 0.85, x + L / 2, yb - h * 0.4], fill=body)
    for lx in (-0.42, -0.28, 0.3, 0.42):
        dr.rectangle([x + lx * L - h * 0.06, yb - h * 0.45, x + lx * L + h * 0.06, yb], fill=body)
    hx = x + face * L * 0.55
    dr.rectangle([hx - h * 0.16, yb - h * 0.95, hx + h * 0.16, yb - h * 0.6], fill=body)
    if patch:
        dr.rectangle([x - L * 0.15, yb - h * 0.85, x + L * 0.12, yb - h * 0.55], fill=patch)


def sheep(img, x, yb, h, wool, face_col, face=1):
    dr = ImageDraw.Draw(img)
    dr.ellipse([x - h * 0.75, yb - h, x + h * 0.75, yb - h * 0.3], fill=wool)
    dr.rectangle([x - h * 0.45, yb - h * 0.4, x - h * 0.3, yb], fill=face_col)
    dr.rectangle([x + h * 0.3, yb - h * 0.4, x + h * 0.45, yb], fill=face_col)
    dr.ellipse([x + face * h * 0.6 - h * 0.2, yb - h * 0.95, x + face * h * 0.6 + h * 0.2, yb - h * 0.6], fill=face_col)


def bird(img, x, y, span, ink):
    """A soaring bird: a shallow M of two tapered wings (>= 6 app px span, 2 px thick)."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    t = max(2 * s, span * 0.12)
    _poly(dr, [(x - span / 2, y - span * 0.12), (x, y + t * 0.6), (x, y + t * 1.4), (x - span / 2, y)], ink)
    _poly(dr, [(x + span / 2, y - span * 0.12), (x, y + t * 0.6), (x, y + t * 1.4), (x + span / 2, y)], ink)


def rowboat(img, x, yw, w, hull, inside, oar=None):
    """A small boat sitting ON the water line yw: dark hull row + shadow row."""
    dr = ImageDraw.Draw(img)
    h = w * 0.22
    _poly(dr, [(x - w / 2, yw - h), (x + w / 2, yw - h), (x + w * 0.4, yw), (x - w * 0.4, yw)], hull)
    dr.rectangle([x - w * 0.42, yw - h, x + w * 0.42, yw - h * 0.7], fill=inside)
    dr.rectangle([x - w * 0.45, yw, x + w * 0.45, yw + h * 0.35], fill=tuple(int(c * 0.6) for c in hull))


def flag(img, x, yb, h, colours, pole=(70, 70, 80)):
    """A clean rectangular flag (flat stripes, no emoji): pole >= 2 app px, cloth 1.5:1."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    pw = max(grain.MIN_STROKE * s / 2, h * 0.03)
    dr.rectangle([x - pw, yb - h, x + pw, yb], fill=pole)
    fh = h * 0.28
    fw = fh * 1.5
    n = len(colours)
    for i, c in enumerate(colours):
        dr.rectangle([x + pw, yb - h + fh * i / n, x + pw + fw, yb - h + fh * (i + 1) / n], fill=c)


def smoke(layer, x, y, h, ink, seed=1):
    """A chimney smoke wisp into an RGBA layer: 4-6 lobes rising and leaning, fading."""
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(layer)
    for i in range(5):
        t = i / 4
        r = h * (0.08 + 0.1 * t)
        cx, cy = x + h * 0.35 * t ** 1.4, y - h * t
        dr.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=tuple(ink) + (int(200 * (1 - 0.7 * t)),))
