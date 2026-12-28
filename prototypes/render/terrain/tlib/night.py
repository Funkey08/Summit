"""Designed nights (STYLE.md sec. 9): lamps, window glows and headlamps; values helper.

The night palette comes from terrain.moonlit_indigo (house night) or palettes.RAMPS['night']; land keeps >= 3
value steps (far lightest, near darkest but not black), moonlit snow the brightest land value.
"""
import numpy as np
from PIL import ImageDraw

from . import grain

WINDOW = (255, 210, 132)
LAMP = (255, 228, 170)
GLOW = (66, 54, 84)


def glows(img, rects, glow=GLOW, k=1.8):
    """A soft-edged (flat, stepped) glow plate behind each lit window rect, drawn BEFORE re-stamping windows."""
    dr = ImageDraw.Draw(img)
    for (a, b, c, d) in rects:
        cx, cy = (a + c) / 2, (b + d) / 2
        r = max(c - a, d - b) * k
        dr.ellipse([cx - r, cy - r * 0.8, cx + r, cy + r * 0.8], fill=glow)
        dr.rectangle([a, b, c, d], fill=WINDOW)


def lamp(img, x, yb, h, post=(20, 20, 40), light=LAMP, glow=GLOW):
    """A street lamp: post >= 2 app px, a lit head with a flat glow disc."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    pw = max(s, h * 0.04)
    dr.rectangle([x - pw, yb - h, x + pw, yb], fill=post)
    r = max(2 * s, h * 0.1)
    dr.ellipse([x - r * 2.2, yb - h - r * 2.2, x + r * 2.2, yb - h + r * 2.2], fill=glow)
    dr.ellipse([x - r, yb - h - r, x + r, yb - h + r], fill=light)
    return (x, yb - h)


def headlamps(layer, pts, colour=(255, 246, 214)):
    """A file of climbers' headlamps along a route (points in canvas px) into a motion layer (kind 'blink')."""
    s = grain.scale_of(layer)
    dr = ImageDraw.Draw(layer)
    for (x, y) in pts:
        dr.ellipse([x - 2.4 * s, y - 2.4 * s, x + 2.4 * s, y + 2.4 * s], fill=(120, 110, 140, 150))
        dr.ellipse([x - 1.1 * s, y - 1.1 * s, x + 1.1 * s, y + 1.1 * s], fill=tuple(colour) + (255,))


def lit_fraction(n_lit, n_total):
    return n_lit / max(1, n_total)
