"""Gouache storybook renderer: shared drawing helpers (skia-python, anti-aliased vector shapes,
flat opaque tones, no outlines, no blur, no noise). Deterministic: all randomness is seeded."""
import json
import math
import random
from pathlib import Path

import skia

MOUNTAINS = Path('/Users/fmava/Code/Summit-polish/extension/data/mountains')


def col(h, a=None):
    h = h.lstrip('#')
    al = int(h[6:8], 16) if len(h) > 6 else 255
    if a is not None:
        al = int(a * 255)
    return skia.Color(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), al)


def mix(a, b, t):
    a = a.lstrip('#'); b = b.lstrip('#')
    ca = [int(a[i:i + 2], 16) for i in (0, 2, 4)]
    cb = [int(b[i:i + 2], 16) for i in (0, 2, 4)]
    return '#' + ''.join('%02x' % round(x + (y - x) * t) for x, y in zip(ca, cb))


def paint(c, a=None, stroke=None, cap=True):
    p = skia.Paint(AntiAlias=True, Color=col(c, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(stroke)
        if cap:
            p.setStrokeCap(skia.Paint.kRound_Cap)
            p.setStrokeJoin(skia.Paint.kRound_Join)
    return p


def path_of(pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def smooth_path(pts, close=True):
    """Catmull-Rom through pts as cubic beziers (hand-cut smooth edges)."""
    p = skia.Path()
    n = len(pts)
    p.moveTo(*pts[0])
    rng = range(n if close else n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (close or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (close or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        p.cubicTo(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if close:
        p.close()
    return p


def poly(cv, pts, c, a=None):
    cv.drawPath(path_of(pts), paint(c, a))


def spoly(cv, pts, c, a=None):
    cv.drawPath(smooth_path(pts), paint(c, a))


def circle(cv, x, y, r, c, a=None):
    cv.drawCircle(x, y, r, paint(c, a))


def rect(cv, x, y, w, h, c, a=None):
    cv.drawRect(skia.Rect.MakeXYWH(x, y, w, h), paint(c, a))


def rrect(cv, x, y, w, h, r, c, a=None):
    cv.drawRoundRect(skia.Rect.MakeXYWH(x, y, w, h), r, r, paint(c, a))


def oval(cv, x, y, rx, ry, c, a=None):
    cv.drawOval(skia.Rect.MakeLTRB(x - rx, y - ry, x + rx, y + ry), paint(c, a))


def line(cv, pts, c, w, a=None):
    cv.drawPath(path_of(pts, close=False), paint(c, a, stroke=w))


def curve(cv, pts, c, w, a=None):
    cv.drawPath(smooth_path(pts, close=False), paint(c, a, stroke=w))


def blade(cv, x, y, h, bend, w, c):
    """Tapered grass blade from (x,y) up by h, bending sideways by bend."""
    tip = (x + bend, y - h)
    mid = (x + bend * 0.35, y - h * 0.55)
    pts = [(x - w / 2, y), (mid[0] - w * 0.3, mid[1]), tip, (mid[0] + w * 0.3, mid[1]), (x + w / 2, y)]
    p = skia.Path()
    p.moveTo(*pts[0]); p.quadTo(*pts[1], *pts[2]); p.quadTo(*pts[3], *pts[4]); p.close()
    cv.drawPath(p, paint(c))


class Clip:
    def __init__(self, cv, path):
        self.cv, self.path = cv, path

    def __enter__(self):
        self.cv.save()
        self.cv.clipPath(self.path, skia.ClipOp.kIntersect, True)
        return self.cv

    def __exit__(self, *a):
        self.cv.restore()


def load_peak(pid):
    return json.loads((MOUNTAINS / f'{pid}.json').read_text())


def ridge_points(d, W, H, sx_frac, sy_frac, base_y, kx=None, layer=None):
    """Map the real ridge (1600x900 frame) to the canvas: summit at (sx_frac*W, sy_frac*H),
    the frame horizon at base_y. Returns list of (x,y)."""
    li = d['peakLayer'] if layer is None else layer
    r = d['layers'][li]['ridge']
    hz = d['projection']['horizonY']
    s = d['summit']
    ky = (base_y - sy_frac * H) / (hz - s['y'])
    kx = ky if kx is None else kx
    n = len(r)
    out = []
    for i, y in enumerate(r):
        x = i * 1600 / (n - 1)
        out.append((sx_frac * W + (x - s['x']) * kx, base_y - (hz - y) * ky))
    return out


def surface(w, h):
    return skia.Surface(w, h)


def save(surf, path):
    img = surf.makeImageSnapshot()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    img.save(str(path), skia.kPNG)


def R(seed):
    return random.Random(seed)


def sky_bands(cv, W, H, colors, bottom, seed=0, picks=None):
    """Stepped gouache sky: a few UNEVEN flat bands (not ruled stripes). Each edge is a long, slightly
    tilted wave of its own amplitude; band heights grow toward the horizon. `bottom` is the y where
    the last band ends (anything below it is covered by land)."""
    picks = picks or [0, 2, 4, len(colors) - 1]
    cs = [colors[i] for i in picks]
    rr = random.Random(seed)
    fr = [0.0, 0.30, 0.56, 0.80][:len(cs)]
    rect(cv, -20, -20, W + 40, H + 40, cs[-1])
    for i in range(len(cs) - 1, 0, -1):
        pass
    # paint from the top band down: each band is the area above its lower edge
    for i in range(len(cs) - 1, -1, -1):
        if i == len(cs) - 1:
            continue
        y0 = bottom * fr[i + 1]
        amp = rr.uniform(5, 11)
        wl = rr.uniform(380, 700)
        ph = rr.uniform(0, 6.28)
        tilt = rr.uniform(-0.025, 0.025)
        edge = [(x, y0 + amp * math.sin(x / wl * 6.28 + ph) + tilt * (x - W / 2)
                 + 3 * math.sin(x / 97 + ph * 2)) for x in range(-20, int(W) + 41, 16)]
        cv.drawPath(smooth_path([(-20, -30)] + edge + [(W + 40, -30)]), paint(cs[i]))
