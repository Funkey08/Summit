"""Paper-cut diorama renderer: flat card sheets with crisp edges and hard offset shadows (no blur).

Design space is 1280x820 (the app crop). Pieces are polygons in design coordinates; the
renderer supersamples, draws each piece's hard shadow (offset down-right, translucent, one
mask per piece so overlapping parts never double-darken) and then its flat fill, and
Lanczos-downsamples. Deterministic (seeded random only).
"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

DATA = "/Users/fmava/Code/Summit-polish/extension/data/mountains"
W, H = 1280, 820


def hexc(s):
    s = s.lstrip("#")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


class Scene:
    def __init__(self, shadow=(20, 24, 48), shadow_alpha=95):
        self.pieces = []
        self.shadow = shadow
        self.shadow_alpha = shadow_alpha

    def add(self, polys, color, sh=0.0, alpha=None, sha=None):
        """polys: one polygon or a list of polygons (lists of (x, y)). sh: shadow offset in design px."""
        if polys and isinstance(polys[0][0], (int, float, np.number)):
            polys = [polys]
        polys = [p for p in polys if len(p) >= 3]
        if not polys:
            return
        self.pieces.append((polys, hexc(color) if isinstance(color, str) else color, sh, alpha, sha))

    def render(self, out, size=(W, H), ss=3, crop_top=0.0):
        k = size[0] / W * ss
        cw, ch = size[0] * ss, size[1] * ss
        img = Image.new("RGB", (cw, ch), self.pieces[0][1] if self.pieces else (255, 255, 255))
        dr = ImageDraw.Draw(img)
        oy = crop_top

        def tr(p, dx=0.0, dy=0.0):
            return [((x + dx) * k, (y + dy - oy) * k) for x, y in p]

        for polys, color, sh, alpha, sha in self.pieces:
            if sh > 0:
                pts = [tr(p, sh, sh * 1.15) for p in polys]
                xs = [x for p in pts for x, _ in p]
                ys = [y for p in pts for _, y in p]
                x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
                x1, y1 = min(cw, int(max(xs)) + 2), min(ch, int(max(ys)) + 2)
                if x1 > x0 and y1 > y0:
                    m = Image.new("L", (x1 - x0, y1 - y0), 0)
                    md = ImageDraw.Draw(m)
                    for p in pts:
                        md.polygon([(x - x0, y - y0) for x, y in p], fill=self.shadow_alpha if sha is None else sha)
                    img.paste(Image.new("RGB", m.size, self.shadow), (x0, y0), m)
            if alpha is not None:
                pts = [tr(p) for p in polys]
                xs = [x for p in pts for x, _ in p]
                ys = [y for p in pts for _, y in p]
                x0, y0 = max(0, int(min(xs)) - 1), max(0, int(min(ys)) - 1)
                x1, y1 = min(cw, int(max(xs)) + 2), min(ch, int(max(ys)) + 2)
                if x1 > x0 and y1 > y0:
                    m = Image.new("L", (x1 - x0, y1 - y0), 0)
                    md = ImageDraw.Draw(m)
                    for p in pts:
                        md.polygon([(x - x0, y - y0) for x, y in p], fill=alpha)
                    img.paste(Image.new("RGB", m.size, color), (x0, y0), m)
            else:
                for p in polys:
                    dr.polygon(tr(p), fill=color)
        img = img.resize(size, Image.LANCZOS)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        img.save(out, optimize=True)
        return img


# ---------- geometry helpers ----------

def circle(cx, cy, r, n=72, ry=None):
    ry = r if ry is None else ry
    return [(cx + r * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n)) for i in range(n)]


def scallop(cx, cy, r, ry, lobes=8, phase=0.0, n=144, depth=0.09):
    """Scalloped (lobed) cut edge, e.g. a maple or broadleaf canopy cut with round bites."""
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        k = 1 - depth + depth * abs(math.sin(lobes * a / 2 + phase))
        pts.append((cx + r * k * math.cos(a), cy + ry * k * math.sin(a)))
    return pts


def crescent(cx, cy, r, off=0.45, n=90):
    """Lit crescent: outer circle minus a circle shifted to the upper-left (lit side right/below)."""
    pts = []
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n  # right half of outer circle
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    # inner terminator: half-ellipse back up
    for i in range(n + 1):
        a = math.pi / 2 - math.pi * i / n
        pts.append((cx + r * off * math.cos(a), cy + r * math.sin(a)))
    return pts


def rect(x0, y0, x1, y1):
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def band(xs, top, bottom):
    """Polygon between a top curve and a bottom (curve or scalar)."""
    if np.isscalar(bottom):
        bottom = np.full_like(xs, bottom, dtype=float)
    return list(zip(xs, top)) + list(zip(xs[::-1], bottom[::-1]))


def wavy(x0, x1, y, amp, waves, phase=0.0, n=200, seed=0):
    xs = np.linspace(x0, x1, n)
    rnd = random.Random(seed)
    ys = np.full(n, float(y))
    for j in range(3):
        f = waves * (1 + j * 1.7)
        ph = phase + rnd.random() * 6.28
        ys += amp / (1 + j * 1.6) * np.sin(2 * math.pi * f * (xs - x0) / (x1 - x0) + ph)
    return xs, ys


def cloud(cx, cy, w, h, seed=0, n=5):
    """Flat-bottomed cut-paper cloud: a row of bumps over a flat base."""
    rnd = random.Random(seed)
    pts = [(cx - w / 2, cy)]
    bumps = []
    for i in range(n):
        t = (i + 0.5) / n
        bx = cx - w / 2 + t * w
        bh = h * (0.55 + 0.45 * math.sin(math.pi * t)) * (0.85 + 0.3 * rnd.random())
        bumps.append((bx, bh))
    xs = np.linspace(cx - w / 2, cx + w / 2, 160)
    for x in xs:
        y = cy
        for bx, bh in bumps:
            rw = w / n * 0.85
            d = (x - bx) / rw
            if abs(d) < 1:
                y = min(y, cy - bh * math.sqrt(1 - d * d))
        pts.append((x, y))
    pts.append((cx + w / 2, cy))
    return pts


# ---------- mountain data ----------

def load_peak(pid):
    with open(os.path.join(DATA, pid + ".json")) as f:
        return json.load(f)


def ridge_design(peak, li, sx=0.911, ox=-89.0, sy=0.911, base=600.0, stretch=1.0, xshift=0.0, n=401):
    """Ridge of layer li mapped to design coords; vertical stretch about `base` to make the hero bigger."""
    r = np.array(peak["layers"][li]["ridge"], dtype=float)
    xs = np.linspace(0, 1600, len(r)) * sx + ox + xshift
    ys = r * sy
    ys = base - (base - ys) * stretch
    return xs, ys


def resample(xs, ys, x0=-20, x1=W + 20, n=600):
    nx = np.linspace(x0, x1, n)
    return nx, np.interp(nx, xs, ys)
