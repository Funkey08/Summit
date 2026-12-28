"""detail_c_jp: Japan items for the detail_c library (Track T builder C, 2026-12-28 pm, Fuji from Lake Kawaguchi).

Same rules as detail_c: many jittered sub-shapes, 3-5 tones of one ramp, sun-side light (`lit` -1 = from the left),
a contact shadow, a moonlit night variant through `Inks(night=True)`; smallest mark 3 app px, strokes >= 2 app px.
Items: Japanese house (grey-tiled hip-and-gable roof with ridge tiles and upswept corners, white plaster, dark timber,
small framed windows, three-quarter view, eave shadow), torii, cherry (clouds of blossom clusters on dark branch
lines), Japanese red pine (flat layered pads on a leaning red trunk), broadleaf / maple crowns of many clumps,
reeds (susuki plumes), willow, rowboat with rower, field strip.
"""
import math

import numpy as np

from . import detail_c as D
from .detail_c import S_MIN, band, blob, ground_shadow, mix, poly, taper

D.DAY.update(
    plaster=[(176, 172, 168), (214, 208, 196), (240, 234, 220), (252, 248, 238)],
    timber=[(40, 30, 30), (64, 46, 40), (94, 68, 54)],
    tile=[(58, 62, 78), (84, 90, 104), (118, 124, 136), (156, 160, 168)],
    vermilion=[(140, 36, 30), (196, 58, 38), (232, 92, 56), (246, 136, 90)],
    blossom=[(196, 120, 150), (230, 158, 182), (248, 196, 210), (255, 228, 234)],
    branch=[(52, 36, 40), (78, 54, 56)],
    pinebark=[(98, 44, 34), (150, 70, 46), (196, 108, 70)],
    pine=[(22, 50, 44), (34, 72, 50), (58, 100, 58), (96, 132, 68)],
    broad=[(32, 70, 44), (52, 98, 52), (88, 132, 62), (136, 166, 80)],
    maple=[(132, 36, 32), (188, 62, 40), (226, 110, 54), (246, 162, 86)],
    willow=[(64, 98, 50), (100, 134, 60), (150, 172, 84)],
    reed=[(96, 96, 56), (140, 132, 76), (190, 176, 118), (232, 222, 182)],
    boat=[(60, 40, 34), (102, 70, 50), (150, 110, 76)],
    field=[(96, 138, 64), (132, 166, 76), (168, 186, 96), (120, 150, 70)],
)


def _lit_win(night, frac):
    return (lambda rng: night and rng.random() < frac)


# ---------------------------------------------------------------------------------------------- buildings
def jhouse(dr, x, y, s, inks, rng, lit=-1, ground=None, frac=0.7, storeys=None):
    """Japanese house, three-quarter view: the long front (lit) faces the viewer, the short end recedes right
    (shade). White plaster panels between dark timber posts and a timber sill/band, small framed windows,
    an irimoya roof: a hipped lower skirt, a small gable on top, ridge tiles with upswept ends, tile courses,
    deep eaves with a cool shadow band under them."""
    st = storeys or (2 if rng.random() < 0.45 else 1)
    w = s
    dp = s * rng.uniform(0.45, 0.6)
    rx, ry = dp * 0.6, -dp * 0.24
    hw = s * (0.34 if st == 1 else 0.6)
    pl, tb, tl = inks.ramp("plaster"), inks.ramp("timber"), inks.ramp("tile")
    if ground is not None:
        ground_shadow(dr, x + w * 0.55 + rx * 0.4, y + 2, (w + rx) * 1.2, ground, lit, h=max(6, hw * 0.22))
    xl, xr = x, x + w
    yt = y - hw
    # end wall (shade) and front wall (lit plaster)
    poly(dr, [(xr, y), (xr + rx, y + ry), (xr + rx, yt + ry), (xr, yt)], pl[0])
    poly(dr, [(xl, y), (xr, y), (xr, yt), (xl, yt)], pl[2])
    # timber frame: sill, mid band (two storeys), posts
    sill = max(4.0, hw * 0.12)
    poly(dr, [(xl, y), (xr, y), (xr + rx, y + ry), (xr + rx, y + ry - sill), (xr, y - sill), (xl, y - sill)], tb[1])
    if st == 2:
        ym = y - hw * 0.5
        band(dr, (xl, ym), (xr, ym), max(4.0, hw * 0.07), tb[1])
        band(dr, (xr, ym), (xr + rx, ym + ry), max(4.0, hw * 0.07), tb[0])
    npost = max(2, int(w / max(14.0, s * 0.22)))
    for i in range(npost + 1):
        px = xl + w * i / npost
        band(dr, (px, y), (px, yt), max(4.0, s * 0.035), tb[0] if i else tb[1])
    band(dr, (xr + rx, y + ry), (xr + rx, yt + ry), max(4.0, s * 0.03), tb[0])
    # windows / door: small framed openings, lit 60-80 % at night
    lw = _lit_win(inks.night, frac)
    rows = [y - hw * 0.62] if st == 1 else [y - hw * 0.3, y - hw * 0.76]
    fw = max(8.0, w * 0.11)
    fh = max(8.0, hw * (0.28 if st == 1 else 0.16))
    wins = []
    for ri, wy in enumerate(rows):
        for i in range(npost):
            if rng.random() < 0.55:
                continue
            fx = xl + w * (i + 0.5) / npost - fw / 2
            if ri == 0 and i == 0:                       # sliding door at the first bay
                poly(dr, [(fx - 2, y - sill), (fx + fw + 2, y - sill), (fx + fw + 2, y - hw * 0.45),
                          (fx - 2, y - hw * 0.45)], tb[2])
                continue
            poly(dr, [(fx - 3, wy - fh / 2 - 3), (fx + fw + 3, wy - fh / 2 - 3), (fx + fw + 3, wy + fh / 2 + 3),
                      (fx - 3, wy + fh / 2 + 3)], tb[1])
            c = D.WINDOW_LIT if lw(rng) else inks.ink("window")
            poly(dr, [(fx, wy - fh / 2), (fx + fw, wy - fh / 2), (fx + fw, wy + fh / 2), (fx, wy + fh / 2)], c)
            wins.append((fx, wy))
    # roof: hipped skirt (front plane lit, end hip in shade) + small gable + ridge with upswept ends
    o = max(6.0, s * 0.1)
    rh = s * 0.3
    el, er = (xl - o, yt + o * 0.35), (xr + o, yt + o * 0.35)
    erb = (xr + o + rx, yt + o * 0.35 + ry)
    ridge_l = (xl + w * 0.2, yt - rh)
    ridge_r = (xr - w * 0.08 + rx * 0.5, yt - rh + ry * 0.5)
    # eave shadow on the walls
    poly(dr, [(xl, yt), (xr, yt), (xr + rx, yt + ry), (xr + rx, yt + ry + max(5, hw * 0.16)),
              (xr, yt + max(5, hw * 0.16)), (xl, yt + max(5, hw * 0.16))], mix(pl[0], (30, 36, 70), 0.45))
    # end hip (shade)
    poly(dr, [er, erb, ridge_r], tl[0])
    # front plane (mid/lit), with upswept outer corners
    lift = o * 0.5
    front = [(el[0] - o * 0.3, el[1] - lift), el, er, (er[0] + o * 0.3, er[1] - lift * 0.6), ridge_r, ridge_l]
    poly(dr, front, tl[1])
    # sun-side lit half of the front plane
    poly(dr, [el, ((el[0] + er[0]) / 2, el[1]), ((ridge_l[0] + ridge_r[0]) / 2, (ridge_l[1] + ridge_r[1]) / 2), ridge_l]
         if lit < 0 else [((el[0] + er[0]) / 2, el[1]), er, ridge_r, ((ridge_l[0] + ridge_r[0]) / 2, ridge_l[1])], tl[2])
    # tile courses (rows of grooves) across the front plane
    for i in range(1, 4):
        f = i / 4
        p0 = (el[0] + (ridge_l[0] - el[0]) * f, el[1] + (ridge_l[1] - el[1]) * f)
        p1 = (er[0] + (ridge_r[0] - er[0]) * f, er[1] + (ridge_r[1] - er[1]) * f)
        band(dr, p0, p1, max(4.0, rh * 0.06), tl[0])
    # small gable (irimoya) at the left end: a dark triangle with a lit barge board
    gx = ridge_l[0]
    gtop = (gx, ridge_l[1] - rh * 0.28)
    poly(dr, [(gx - w * 0.1, ridge_l[1] + rh * 0.18), gtop, (gx + w * 0.06, ridge_l[1] + rh * 0.12)], tb[0])
    band(dr, (gx - w * 0.12, ridge_l[1] + rh * 0.2), gtop, max(4.0, o * 0.3), tl[3])
    # ridge tiles: a thick band with upswept ends (onigawara)
    rt = max(5.0, s * 0.05)
    band(dr, gtop, ridge_r, rt, tl[0])
    band(dr, (gtop[0], gtop[1] - rt * 0.4), (ridge_r[0], ridge_r[1] - rt * 0.4), max(4.0, rt * 0.45), tl[3])
    poly(dr, [(gtop[0] - rt, gtop[1] + rt * 0.3), (gtop[0] - rt * 0.6, gtop[1] - rt * 1.4), (gtop[0] + rt * 0.4, gtop[1])],
         tl[0])
    poly(dr, [(ridge_r[0] + rt, ridge_r[1] + rt * 0.3), (ridge_r[0] + rt * 0.7, ridge_r[1] - rt * 1.4),
              (ridge_r[0] - rt * 0.4, ridge_r[1])], tl[0])
    # eave lip: lit edge along the front eave
    band(dr, (el[0] - o * 0.3, el[1] - lift), (er[0] + o * 0.3, er[1] - lift * 0.6), max(4.0, o * 0.35), tl[3])
    return wins


def torii(dr, x, y, s, inks, rng, lit=-1, ground=None):
    """A torii: two vermilion pillars on black feet, the nuki beam, the kasagi top beam in black with upswept
    ends over a vermilion shimaki, the gakuzuka strut; lit on the sun side, cast shadow."""
    vm, tb = inks.ramp("vermilion"), inks.ramp("timber")
    w = s
    h = s * 0.95
    pw = max(5.0, s * 0.075)
    if ground is not None:
        ground_shadow(dr, x + w / 2, y + 2, w * 1.3, ground, lit, h=max(5, s * 0.06))
    for px in (x + w * 0.12, x + w * 0.88):
        taper(dr, (px, y), (px + (w * 0.02 if px < x + w / 2 else -w * 0.02), y - h), pw * 1.1, pw * 0.9, vm[1])
        band(dr, (px + lit * pw * 0.25, y), (px + lit * pw * 0.25, y - h * 0.95), max(4.0, pw * 0.35), vm[3])
        band(dr, (px - lit * pw * 0.3, y), (px - lit * pw * 0.3, y - h * 0.95), max(4.0, pw * 0.3), vm[0])
        poly(dr, [(px - pw * 0.75, y + 2), (px + pw * 0.75, y + 2), (px + pw * 0.65, y - h * 0.1), (px - pw * 0.65, y - h * 0.1)],
             tb[0])
    ny = y - h * 0.72
    poly(dr, [(x - w * 0.02, ny), (x + w * 1.02, ny), (x + w * 1.02, ny + pw * 0.9), (x - w * 0.02, ny + pw * 0.9)], vm[1])
    band(dr, (x - w * 0.02, ny + 2), (x + w * 1.02, ny + 2), 4.0, vm[3])
    band(dr, (x + w / 2, ny), (x + w / 2, y - h * 0.9), max(4.0, pw * 0.7), vm[0])
    sy = y - h * 0.9
    poly(dr, [(x - w * 0.06, sy), (x + w * 1.06, sy), (x + w * 1.06, sy - pw * 0.8), (x - w * 0.06, sy - pw * 0.8)], vm[1])
    ky = sy - pw * 0.8
    kas = [(x - w * 0.16, ky - pw * 1.3), (x - w * 0.08, ky), (x + w * 1.08, ky), (x + w * 1.16, ky - pw * 1.3),
           (x + w * 1.1, ky - pw * 1.75), (x + w * 0.5, ky - pw * 1.2), (x - w * 0.1, ky - pw * 1.75)]
    poly(dr, kas, tb[0])
    band(dr, (x - w * 0.1, ky - pw * 1.6), (x + w * 0.5, ky - pw * 1.1), 4.0, tb[2])


# ---------------------------------------------------------------------------------------------- trees
def _crown_clusters(dr, cx, cy, rx, ry, n, ramp, rng, lit, rmin, flat=False, gaps=0.0):
    """A crown as many clumps: dark undersides first, then mid, then lit caps on the sun side."""
    cl = []
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r = math.sqrt(rng.random())
        px, py = cx + math.cos(a) * rx * r, cy + math.sin(a) * ry * r * (0.7 if flat else 1.0)
        rr = max(rmin, (rx + ry) * 0.5 * rng.uniform(0.22, 0.36))
        cl.append((py, px, rr))
    cl.sort()
    for py, px, rr in cl:
        if rng.random() < gaps:
            continue
        poly(dr, blob(px + rr * 0.1, py + rr * 0.18, rr, rr * 0.82, 9, rng, 0.22), ramp[0])
    for py, px, rr in cl:
        poly(dr, blob(px, py, rr * 0.86, rr * 0.7, 9, rng, 0.22), ramp[1])
    for py, px, rr in cl:
        side = (px - cx) * -lit / max(1.0, rx) - (py - cy) / max(1.0, ry)
        if side > -0.2 and rr * 0.55 >= S_MIN:
            poly(dr, blob(px + lit * rr * 0.22, py - rr * 0.22, rr * 0.55, rr * 0.42, 8, rng, 0.22), ramp[2])
        if side > 0.5 and len(ramp) > 3 and rr * 0.3 >= S_MIN:
            poly(dr, blob(px + lit * rr * 0.35, py - rr * 0.35, rr * 0.3, rr * 0.24, 7, rng, 0.2), ramp[3])


def _branches(dr, x, y, h, spread, col, col2, rng, n=5, w0=None):
    """A forked trunk with n branch lines toward the crown; returns the branch tips."""
    w0 = w0 or max(6.0, h * 0.07)
    top = (x + rng.normal(0, h * 0.04), y - h * 0.45)
    taper(dr, (x, y), top, w0, w0 * 0.7, col)
    band(dr, (x - w0 * 0.25, y), (top[0] - w0 * 0.2, top[1]), max(4.0, w0 * 0.3), col2)
    tips = []
    for i in range(n):
        t = (i + 0.5) / n - 0.5
        tip = (top[0] + t * spread * 2 + rng.normal(0, spread * 0.1), top[1] - h * rng.uniform(0.25, 0.5) * (1 - abs(t)))
        mid = ((top[0] + tip[0]) / 2 + rng.normal(0, spread * 0.06), (top[1] + tip[1]) / 2)
        taper(dr, top, mid, w0 * 0.6, w0 * 0.4, col)
        taper(dr, mid, tip, w0 * 0.4, max(4.0, w0 * 0.22), col)
        tips.append(tip)
    return top, tips


def cherry(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0):
    """Cherry in bloom: a dark forked trunk, branch lines spreading, a cloud of many blossom clusters in 4 pinks
    (shade pink underneath, lit cream-pink caps on the sun side), gaps where the dark branches show through."""
    bl = D.hazed(inks, inks.ramp("blossom"), t)
    br = D.hazed(inks, inks.ramp("branch"), t)
    if ground is not None:
        ground_shadow(dr, x, y + 2, h * 0.9, ground, lit, h=max(5, h * 0.06))
    spread = h * 0.45
    top, tips = _branches(dr, x, y, h, spread, br[0], br[1], rng, int(rng.integers(4, 7)))
    rmin = S_MIN * 0.9
    for tx, ty in tips:
        _crown_clusters(dr, tx, ty, h * 0.2, h * 0.14, max(4, int(h / 12)), bl, rng, lit, rmin, gaps=0.08)
    _crown_clusters(dr, top[0], top[1] - h * 0.28, spread * 0.9, h * 0.2, max(6, int(h / 7)), bl, rng, lit, rmin,
                    flat=True, gaps=0.25)
    # a few branch ends crossing in front of the blossom
    for tx, ty in tips[:3]:
        if h > 60 and False:
            band(dr, ((top[0] + tx) / 2, (top[1] + ty) / 2 + h * 0.03), (tx, ty + h * 0.05), max(4.0, h * 0.02), br[0])


def broadleaf(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0, kind="broad"):
    """Broadleaf or maple: a trunk with branches showing in gaps, a domed crown of many clumps."""
    rp = D.hazed(inks, inks.ramp(kind), t)
    tk = D.hazed(inks, inks.ramp("trunk"), t)
    if ground is not None:
        ground_shadow(dr, x, y + 2, h * 0.75, ground, lit, h=max(5, h * 0.06))
    top, tips = _branches(dr, x, y, h, h * 0.25, tk[0], tk[1], rng, 3, w0=max(5.0, h * 0.06))
    _crown_clusters(dr, x, y - h * 0.64, h * 0.36, h * 0.3, max(5, int(h / 6)), rp, rng, lit, S_MIN * 0.9, gaps=0.12)


def redpine(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0, lean=None, bold=False):
    """Japanese red pine: a leaning, kinked red-brown trunk (lit side orange), flat layered pads of needles
    (dark undersides, lit flat tops) on short limbs, the topmost pad small. bold=True (the near hero pine): a
    thicker kinked trunk and deeper cloud-pads of many tufts, lit tops and shaded undersides."""
    bk = D.hazed(inks, inks.ramp("pinebark"), t)
    pn = D.hazed(inks, inks.ramp("pine"), t)
    lean = rng.uniform(-0.25, 0.25) if lean is None else lean
    if ground is not None:
        ground_shadow(dr, x, y + 2, h * 0.6, ground, lit, h=max(5, h * 0.05))
    pts = [(x, y)]
    for i in range(1, 5):
        f = i / 4
        kink = (h * 0.05 * (1 if i % 2 else -1)) if bold else 0.0
        pts.append((x + lean * h * f + kink + rng.normal(0, h * 0.025), y - h * 0.9 * f))
    w0 = max(6.0, h * (0.1 if bold else 0.06))
    for i in range(4):
        wa, wb = w0 * (1 - i * 0.2), w0 * (1 - (i + 1) * 0.2)
        taper(dr, pts[i], pts[i + 1], wa, max(4.0, wb), bk[1])
        if wa > 7:
            band(dr, (pts[i][0] + lit * wa * 0.22, pts[i][1]), (pts[i + 1][0] + lit * wb * 0.22, pts[i + 1][1]),
                 max(4.0, wa * 0.35), bk[2])
    npad = int(rng.integers(3, 6)) + (3 if h > 150 else 0)
    for k in range(npad):
        f = 0.45 + 0.55 * k / max(1, npad - 1)
        i = min(3, int(f * 4))
        u = f * 4 - i
        bx = pts[i][0] + (pts[min(4, i + 1)][0] - pts[i][0]) * u
        by = pts[i][1] + (pts[min(4, i + 1)][1] - pts[i][1]) * u
        side = 1 if k % 2 else -1
        pw = h * (0.24 - 0.12 * f) * rng.uniform(0.8, 1.2)
        px = bx + side * pw * 0.45
        taper(dr, (bx, by), (px, by - h * 0.02), max(4.0, w0 * 0.45), 4.0, bk[0])
        ph = max(S_MIN * 1.2, pw * (0.5 if bold else 0.34))
        # a pad = several overlapping needle tufts (ragged, not a disc): dark undersides, mid body, lit flat tops
        m = max(3, int(pw / 14)) + (3 if bold else 0)
        tufts = [(px + pw * (i / (m - 1) - 0.5) * 1.5 + rng.normal(0, pw * 0.08),
                  by - ph * rng.uniform(0.1, 0.5) - (ph * 0.5 * math.sin(math.pi * i / (m - 1)) if bold else 0),
                  pw * rng.uniform(0.3, 0.45)) for i in range(m)]
        dep = 0.6 if bold else 0.36
        for tx, ty, tw in tufts:
            poly(dr, blob(tx, ty, tw, tw * dep, 11, rng, 0.3), pn[0])
        for tx, ty, tw in tufts:
            poly(dr, blob(tx + lit * tw * 0.08, ty - tw * 0.14, tw * 0.86, tw * 0.24, 10, rng, 0.25), pn[1])
        for tx, ty, tw in tufts:
            if tw * 0.14 >= S_MIN * 0.5 and (tx - px) * -lit > -tw:
                poly(dr, blob(tx + lit * tw * 0.2, ty - tw * 0.24, tw * 0.55, tw * 0.13, 9, rng, 0.2), pn[2])
        for tx, ty, tw in tufts[:2] if lit < 0 else tufts[-2:]:
            if tw * 0.1 >= S_MIN * 0.5:
                poly(dr, blob(tx + lit * tw * 0.35, ty - tw * 0.28, tw * 0.25, tw * 0.09, 7, rng, 0.2), pn[3])


def willow(dr, x, y, h, inks, rng, lit=-1, ground=None, t=0.0):
    """Weeping willow: a short dark trunk, a rounded head from which tapering streamers hang to near the ground."""
    wl = D.hazed(inks, inks.ramp("willow"), t)
    tk = D.hazed(inks, inks.ramp("trunk"), t)
    if ground is not None:
        ground_shadow(dr, x, y + 2, h * 0.7, ground, lit, h=max(5, h * 0.05))
    taper(dr, (x, y), (x + h * 0.04, y - h * 0.6), max(6.0, h * 0.07), max(4.0, h * 0.04), tk[0])
    cx, cy = x + h * 0.04, y - h * 0.72
    n = max(7, int(h / 8))
    for i in range(n):
        u = (i + 0.5) / n - 0.5
        sx = cx + u * h * 0.7
        L = h * rng.uniform(0.35, 0.62) * (1 - abs(u) * 0.6)
        c = wl[2] if u * -lit > 0.1 else (wl[0] if abs(u) < 0.12 else wl[1])
        taper(dr, (sx, cy - h * 0.05), (sx + u * h * 0.12, cy + L), max(5.0, h * 0.06), 4.0, c)
    _crown_clusters(dr, cx, cy - h * 0.06, h * 0.32, h * 0.14, max(4, int(h / 10)), wl + [wl[2]], rng, lit, S_MIN,
                    flat=True)


# ---------------------------------------------------------------------------------------------- ground / water
def reeds(dr, x, y, s, inks, rng, lit=-1, n=None, plumes=True):
    """A reed / susuki clump: arched tapered blades in 3 tones, a few stems with pale feathery plumes."""
    rd = inks.ramp("reed")
    n = n or int(rng.integers(6, 11))
    for i in range(n):
        u = (i + 0.5) / n - 0.5
        L = s * rng.uniform(0.6, 1.0) * (1 - abs(u) * 0.4)
        bend = u * s * 0.5 + rng.normal(0, s * 0.05)
        mid = (x + u * s * 0.15 + bend * 0.4, y - L * 0.55)
        tip = (x + u * s * 0.15 + bend, y - L)
        c = rd[2] if u * -lit > 0.1 else (rd[0] if abs(u) < 0.15 else rd[1])
        w = max(5.0, s * 0.07)
        poly(dr, [(x + u * w - w / 2, y), mid, tip, (mid[0] + w * 0.35, mid[1]), (x + u * w + w / 2, y)], c)
    if plumes:
        for k in range(int(rng.integers(2, 4))):
            hx = x + rng.normal(0, s * 0.15)
            top = (hx + rng.normal(0, s * 0.12), y - s * rng.uniform(1.0, 1.3))
            band(dr, (hx, y), top, 4.0, rd[1])
            pl = max(S_MIN, s * 0.11)
            ang = rng.uniform(-0.6, 0.6)
            p2 = (top[0] + math.sin(ang) * pl * 2.2, top[1] + math.cos(ang) * pl * 0.6)
            taper(dr, top, p2, pl * 1.1, pl * 0.5, rd[3])
            taper(dr, (top[0] - lit * 2, top[1] + 2), p2, pl * 0.6, 4.0, rd[2])


def rowboat(dr, x, y, s, inks, rng, lit=-1, rower=True, water=None):
    """A small wooden rowboat in three-quarter view with a seated rower and a broken wake."""
    bt = inks.ramp("boat")
    if water is not None:
        sh = mix(water, (10, 20, 40), 0.35)
        poly(dr, blob(x + s * 0.05, y + s * 0.05, s * 0.62, s * 0.06 + 3, 12, rng, 0.1), sh)
    hull = [(x - s * 0.5, y - s * 0.16), (x + s * 0.42, y - s * 0.12), (x + s * 0.55, y - s * 0.2), (x + s * 0.32, y),
            (x - s * 0.38, y)]
    poly(dr, hull, bt[0])
    band(dr, (x - s * 0.48, y - s * 0.15), (x + s * 0.5, y - s * 0.16), max(4.0, s * 0.05), bt[2])
    if rower:
        jk = inks.ramp("jacket")
        poly(dr, blob(x - s * 0.05, y - s * 0.3, s * 0.1, s * 0.14, 8, rng, 0.12), jk[int(rng.integers(0, 3))])
        poly(dr, blob(x - s * 0.05, y - s * 0.48, s * 0.06, s * 0.06, 7, rng, 0.1), inks.ink("skin"))
        band(dr, (x - s * 0.3, y + s * 0.02), (x + s * 0.12, y - s * 0.3), max(4.0, s * 0.03), bt[1])
    if water is not None:
        lt = mix(water, (240, 244, 240), 0.5)
        for k in range(3):
            wx = x - s * (0.65 + 0.28 * k)
            band(dr, (wx - s * 0.12, y + 2 + k * 2), (wx + s * 0.1, y + 2 + k * 2), 4.0, lt)


def field_strip(dr, pts, ramp, rng, rows=True):
    """A field plot (polygon in perspective) with a darker furrow/row texture along its long axis."""
    poly(dr, pts, ramp[1])
    if rows and len(pts) == 4:
        (a, b, c, d) = pts
        n = int(rng.integers(2, 4))
        for i in range(1, n + 1):
            f = i / (n + 1)
            p0 = (a[0] + (d[0] - a[0]) * f, a[1] + (d[1] - a[1]) * f)
            p1 = (b[0] + (c[0] - b[0]) * f, b[1] + (c[1] - b[1]) * f)
            band(dr, p0, p1, 4.0, ramp[0])
