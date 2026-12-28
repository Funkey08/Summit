"""Mount Rainier from Reflection Lakes in the poster grammar (t-details-a, cycle 4).

Land, framing (fov 56), lake mirror, forest squeeze and night come from last night's rainier.py (imported, its
extras unused). What changes is everything the extras drew, redrawn after real posters (Berann's forest marks
along the land's rows, lit where the surface faces the sun; WPA flat inks; Cardinaux's dark framing trees with
their detail in the edge) and the place (references/rainier/notes.md, _culture/notes.md: subalpine fir and
mountain hemlock spires, Paradise meadows of lupine, magenta paintbrush, avalanche lily and bistort, heather):
- the conifer wall across the lake as stands of narrow spires in rows, graded by distance (small at the crest,
  big at the shore), runs lit on sun-facing slopes (DEM normal), the shadow ink showing through as shade, gaps and
  gullies, a ragged crest of three size classes with snags and openings (not an even comb);
- the near shore as a subalpine meadow bank: heather and grass tone patches, flower drifts of 2-tone lenses,
  boulders seated with tufts, a shore trail with a photographer at a tripod, a black-tailed deer;
- framing subalpine firs as dark Cardinaux silhouettes with drooping, articulated branch tiers;
- the mountain: a lit step on the sun side of the cleavers' rock (DEM normal), no new strokes.
Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python rainier_a.py app
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rainier as R  # noqa: E402
import terrain as T  # noqa: E402
from tlib import grain  # noqa: E402
from tlib import detail_a as D  # noqa: E402

L_SUN = -1          # sun from the south-west, the view looks NNW: light from the left, shade side to the right

INK = dict(
    noon=dict(lit=(70, 118, 66), haze=(150, 178, 196),
              meadow=[(58, 94, 48), (80, 118, 56), (104, 140, 64)], heather=(120, 80, 104),
              lupine=[(84, 70, 160), (130, 112, 206)], brush=[(170, 42, 70), (222, 70, 110)],
              lily=[(214, 214, 196), (248, 246, 232)], wet=(26, 44, 38), path=[(150, 132, 100), (184, 166, 126)],
              rock=[(70, 70, 78), (112, 110, 112), (158, 154, 146)], fir=[(10, 26, 22), (22, 44, 34), (44, 72, 48)],
              deer=[(92, 62, 40), (138, 98, 62), (186, 150, 108)], jacket=(196, 58, 40), skin=(206, 160, 120),
              dark=(30, 30, 34), lamp=None),
    night=dict(lit=(40, 52, 92), haze=(56, 80, 104),
               meadow=[(22, 28, 50), (30, 38, 66), (44, 54, 90)], heather=(44, 38, 72),
               lupine=[(44, 40, 96), (64, 60, 128)], brush=[(64, 34, 70), (92, 52, 96)],
               lily=[(110, 116, 160), (150, 156, 200)], wet=(10, 14, 26), path=[(40, 44, 70), (58, 62, 94)],
               rock=[(16, 18, 34), (34, 38, 66), (70, 76, 116)], fir=[(14, 18, 34), (26, 32, 58), (44, 52, 90)],
               deer=[(20, 20, 38), (30, 30, 54), (50, 52, 86)], jacket=(60, 36, 60), skin=(60, 56, 80),
               dark=(10, 10, 20), lamp=(255, 214, 140)),
)


def _p(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


def vnoise(H, W, cell, seed):
    """2-D value noise (grid + smoothstep bilinear)."""
    rng = np.random.default_rng(seed)
    gh, gw = H // cell + 2, W // cell + 2
    g = rng.random((gh, gw)).astype(np.float32)
    y = np.arange(H) / cell
    x = np.arange(W) / cell
    y0, x0 = y.astype(int), x.astype(int)
    fy, fx = y - y0, x - x0
    fy, fx = fy * fy * (3 - 2 * fy), fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]
    b = g[y0][:, x0 + 1]
    c = g[y0 + 1][:, x0]
    d = g[y0 + 1][:, x0 + 1]
    return (a * (1 - fx) + b * fx) * (1 - fy)[:, None] + (c * (1 - fx) + d * fx) * fy[:, None]


# ---------------------------------------------------------------- trees
def fir(dr, x, yb, h, ramp, rng, s=2.0, lit=True):
    """A subalpine fir / hemlock for the framing edge (Cardinaux): a narrow spire of drooping branch tiers whose
    tips hang below each tier line, ragged spire, the sun side's tips in the mid ink, the body near-black.
    ramp = [dark, mid, lit]."""
    w = h * rng.uniform(0.2, 0.26)
    tiers = int(np.clip(h / (9 * s), 5, 22))
    tw = max(2.0 * s, h * 0.018)
    dr.rectangle([x - tw, yb - h * 0.12, x + tw, yb], fill=ramp[0])
    for k in range(tiers):
        f = k / tiers
        yt = yb - h * (0.08 + 0.86 * f)
        th = h * 0.92 / tiers * 1.7
        ww = w * (1 - f) ** 0.85 * rng.uniform(0.75, 1.2) + 2.5 * s
        lo, ro = ww * rng.uniform(0.7, 1.15), ww * rng.uniform(0.7, 1.15)
        pts = [(x - lo, yt + th * 0.18), (x - lo - 3.0 * s, yt + th * 0.1), (x - lo * 0.6, yt - th * 0.15),
               (x - lo * 0.25, yt - th * 0.55), (x, yt - th),
               (x + ro * 0.25, yt - th * 0.55), (x + ro * 0.6, yt - th * 0.15), (x + ro + 3.0 * s, yt + th * 0.1),
               (x + ro, yt + th * 0.18), (x + ro * 0.45, yt + th * 0.04), (x, yt + th * 0.1),
               (x - lo * 0.45, yt + th * 0.04)]
        _p(dr, pts, ramp[0])
        if lit and ww > 10 * s:                             # sun-side branch tips (left), broad lit planes
            _p(dr, [(x - lo * 0.25, yt - th * 0.5), (x - lo * 0.6, yt - th * 0.12), (x - lo - 2.0 * s, yt + th * 0.1),
                    (x - lo * 0.5, yt + th * 0.04)], ramp[1])
            if ww > 22 * s and rng.random() < 0.6:
                _p(dr, [(x - lo * 0.45, yt - th * 0.25), (x - lo * 0.72, yt - th * 0.05), (x - lo * 0.95, yt + th * 0.08),
                        (x - lo * 0.55, yt + th * 0.04)], ramp[2])
    _p(dr, [(x - 2.0 * s, yb - h * 0.93), (x, yb - h * 1.03), (x + 2.0 * s, yb - h * 0.93)], ramp[0])


def wall_stands(img, sc, lab, style, tod, s):
    """The conifer wall as Berann stands of spires along rows, graded by distance, lit by the DEM normal."""
    W, H = img.size
    I = INK[tod]
    land = (lab > 0) & (lab < T.SKY0) & (lab != T.WATER_L)
    matl = np.where(land, ((lab.astype(np.int32) - 1) // T.NH) // 3, -1)
    fo = matl == T.FOREST
    if not fo.any():
        return img
    has = fo.any(axis=0)
    top = np.where(has, np.argmax(fo, axis=0), H)
    bot = np.where(has, H - 1 - np.argmax(fo[::-1], axis=0), 0)
    wat = lab == T.WATER_L
    yt0 = float(np.percentile(top[has], 10))
    ysh = float(np.median(bot[has]))
    a = np.asarray(img.convert("RGB"))
    base = tuple(int(v) for v in np.median(a[fo], axis=0))
    nt = tod == "night"
    shadow = tuple(int(c * 0.78) for c in base)
    mid_d = D.mix(base, I["lit"], 0.35)
    lit = I["lit"]
    # the shadow ink under the stands: the whole wall one step darker
    a2 = a.copy()
    a2[fo] = shadow
    img = Image.fromarray(a2)
    dr = ImageDraw.Draw(img)
    nl = T.light(sc, style["sun_az"], style["sun_alt"])
    if nl.shape != (H, W):
        nl = np.zeros((H, W), np.float32)
    p = np.percentile(nl[fo], [40, 72])
    cls = np.where(nl > p[1], 2, np.where(nl > p[0], 1, 0))
    rng = np.random.default_rng(7)
    # fall-line gullies: a few narrow dark lanes from the shore up part of the wall (leaning with the slope)
    gl = [(rng.uniform(0.03, 0.97) * W, rng.uniform(0.25, 0.75), s * rng.uniform(5, 10)) for _ in range(11)]

    def in_gully(x, t):
        for gx, gt, gw in gl:
            if t > gt and abs(x - (gx + (t - gt) * 40 * s)) < gw * (0.6 + (t - gt) * 1.2):
                return True
        return False

    def hpx(y):
        t = float(np.clip((y - yt0) / max(1.0, ysh - yt0), 0, 1))
        return s * (12.0 + 20.0 * t ** 1.2), t

    pre = np.asarray(img.convert("RGB")).copy()
    y = yt0 + 6 * s
    while y < ysh + 2 * s:
        h, t = hpx(y)
        far = round((1 - t) * 2) / 2                         # three depth steps (fewer inks)
        cm = D.mix(mid_d, I["haze"], 0.2 * far) if not nt else mid_d
        cl = D.mix(lit, I["haze"], 0.26 * far) if not nt else lit
        cs = D.mix(base, I["haze"], 0.1 * far) if not nt else base
        w = h * 0.5
        x = rng.uniform(0, w)
        while x < W:
            xi = int(min(W - 1, x))
            yi = int(y)
            yi = int(min(yi, bot[xi] - 1)) if has[xi] else yi
            if yi >= H or not fo[yi, xi] or in_gully(x, t):
                x += w * rng.uniform(0.8, 1.6)
                continue
            run = int(rng.integers(3, 10))
            c = cls[yi, xi]
            body = cl if c == 2 else (cm if c == 1 else cs)
            spires_ = []
            xx = x
            for k in range(run):
                xk = int(min(W - 1, xx))
                if xk >= W - 1 or not fo[int(min(H - 1, yi, bot[xk] - 1)), xk] or in_gully(xx, t):
                    break
                spires_.append((xx, h * rng.uniform(0.8, 1.3)))
                xx += w * rng.uniform(0.55, 0.8)
            if not spires_:
                x += w
                continue
            yb_ = y + h * 0.4
            outline = [(spires_[0][0] - w * 0.6, yb_)]       # one serrated silhouette per run (no loose dots)
            for (sx_, hh) in spires_:
                ww = hh * 0.26
                outline += [(sx_ - ww, yb_ - hh * 0.4), (sx_ - ww * 0.45, yb_ - hh * 0.72),
                            (sx_, yb_ - hh), (sx_ + ww * 0.45, yb_ - hh * 0.72), (sx_ + ww, yb_ - hh * 0.4)]
            outline.append((spires_[-1][0] + w * 0.6, yb_))
            _p(dr, outline, body)
            if h >= 20 * s and c >= 1:                        # shade side of each bigger spire (right)
                for (sx_, hh) in spires_:
                    ww = hh * 0.26
                    _p(dr, [(sx_, yb_ - hh), (sx_ + ww * 0.45, yb_ - hh * 0.72), (sx_ + ww, yb_ - hh * 0.4),
                            (sx_ + ww * 1.05, yb_ - hh * 0.05), (sx_ + ww * 0.15, yb_ - hh * 0.1)],
                       cs if c == 2 else shadow)
            x = spires_[-1][0] + w * rng.uniform(0.7, 1.7)
        y += h * 0.5
    # the shore rows reach the waterline; whatever spills below the forest's foot goes back to the water
    a_ = np.asarray(img.convert("RGB")).copy()
    below = np.arange(H)[:, None] > np.where(has, bot, H)[None, :]
    a_[below] = pre[below]
    img = Image.fromarray(a_)
    dr = ImageDraw.Draw(img)
    # merge slivers between overlapping rows (designed shapes only)
    from PIL import ImageFilter
    rws = np.nonzero(fo.any(axis=1))[0]
    y0_, y1_ = int(rws.min()), int(rws.max()) + 1
    crop = img.crop((0, y0_, W, y1_)).filter(ImageFilter.ModeFilter(5))
    a3 = np.array(img.convert("RGB"))
    a3[y0_:y1_][fo[y0_:y1_]] = np.asarray(crop.convert("RGB"))[fo[y0_:y1_]]
    img = Image.fromarray(a3)
    dr = ImageDraw.Draw(img)
    # ragged crest: three size classes, clustered, snags and openings (not an even comb)
    x = 0.0
    while x < W:
        xi = int(x)
        if has[xi] and top[xi] < H * 0.8:
            cl_n = int(rng.integers(2, 8))
            cls_h = rng.choice([1.0, 1.6, 2.5], p=[0.5, 0.35, 0.15])
            for k in range(cl_n):
                xk = int(min(W - 1, x))
                if not has[xk]:
                    break
                y0 = top[xk] + 5 * s
                hh = s * 11.0 * cls_h * rng.uniform(0.75, 1.25)
                ww = hh * rng.uniform(0.15, 0.22)
                col = D.mix(cs, I["haze"], 0.1) if not nt else cs
                if rng.random() < 0.06:                     # a snag: bare grey spike
                    _p(dr, [(x - 1.5 * s, y0), (x, y0 - hh * 1.1), (x + 1.5 * s, y0)], col)
                else:
                    _p(dr, [(x - ww * 1.2, y0), (x - ww * 0.8, y0 - hh * 0.35), (x - ww * 0.4, y0 - hh * 0.62),
                            (x - ww * 0.15, y0 - hh * 0.85), (x, y0 - hh), (x + ww * 0.2, y0 - hh * 0.8),
                            (x + ww * 0.5, y0 - hh * 0.55), (x + ww * 0.9, y0 - hh * 0.3), (x + ww * 1.2, y0)], col)
                x += ww * rng.uniform(1.4, 2.4)
            x += s * rng.uniform(4, 30) * (1 if rng.random() < 0.7 else 2.5)
        else:
            x += s * 4
    return img


# ---------------------------------------------------------------- the near shore
def bank_meadow(img, sc, lab, style, tod, s):
    """A Paradise subalpine meadow bank: undulating lip with a wet dark edge, meadow body with heather and grass
    tone patches (2-D noise, never dots), flower drifts, a shore trail, boulders with tufts."""
    W, H = img.size
    I = INK[tod]
    nt = tod == "night"
    rng = np.random.default_rng(21)
    xs = np.linspace(0, W, 90)
    ph = rng.uniform(0, 6.28, 3)
    ytop = H * 0.892 + H * 0.010 * (np.sin(xs / W * 4.3 + ph[0]) + 0.7 * np.sin(xs / W * 9.7 + ph[1])) \
        - H * 0.012 * np.exp(-((xs / W - 0.16) / 0.12) ** 2) - H * 0.008 * np.exp(-((xs / W - 0.8) / 0.1) ** 2)
    dr = ImageDraw.Draw(img)
    pts = [(0, H + 2)] + list(zip(xs, ytop)) + [(W, H + 2)]
    _p(dr, [(px, py - 2.5 * s) for px, py in pts], I["wet"])
    _p(dr, [(px, py + 1.5 * s) for px, py in pts], I["meadow"][1])
    # tone patches: heather (dark-pink) and grass (light/dark) by 2-D noise, x stretched along the contour
    a = np.array(img.convert("RGB"))
    yy = np.arange(H)[:, None]
    bank = yy > np.interp(np.arange(W), xs, ytop)[None, :] + 1.5 * s
    n1 = vnoise(H, W // 3 + 1, int(14 * s), 3)
    n1 = np.repeat(n1, 3, axis=1)[:, :W]
    n2 = vnoise(H, W // 3 + 1, int(10 * s), 4)
    n2 = np.repeat(n2, 3, axis=1)[:, :W]
    foot = yy > 0.935 * H
    a[bank & (n1 < 0.3)] = I["meadow"][0]
    a[bank & (n1 > 0.76) & ~foot] = I["meadow"][2]
    a[bank & (n2 > 0.8) & (n1 >= 0.3) & ~foot] = I["heather"]
    a[bank & foot & (n1 < 0.55)] = I["meadow"][0]
    img = Image.fromarray(a)
    dr = ImageDraw.Draw(img)
    # shore trail: a pale band along the bank, tapering at both ends
    tx = np.linspace(0.30 * W, 0.98 * W, 60)
    ty = np.interp(tx, xs, ytop) + H * 0.018 + H * 0.004 * np.sin(tx / W * 7)
    hw = s * (2.2 + 1.2 * np.sin(np.linspace(0, math.pi, 60)))
    _p(dr, list(zip(tx, ty - hw)) + list(zip(tx[::-1], (ty + hw)[::-1])), I["path"][0])
    _p(dr, list(zip(tx, ty - hw)) + list(zip(tx[::-1], (ty - hw * 0.1)[::-1])), I["path"][1])
    # flower drifts: lenses of 2 tones along the contour, 3 sizes, nearer = bigger
    drifts = []
    for k in range(34):
        cx = rng.uniform(0.02, 0.98) * W
        y0 = float(np.interp(cx, xs, ytop))
        cy = y0 + rng.uniform(0.15, 1.0) ** 1.3 * (0.955 * H - y0)
        kind = rng.choice(["lupine", "lupine", "lupine", "brush", "lily"])
        drifts.append((cy, cx, kind))
    drifts.sort()
    for cy, cx, kind in drifts:
        t = float(np.clip((cy - 0.88 * H) / (0.08 * H), 0, 1))
        sp = s * (10 + 18 * t) * rng.uniform(0.7, 1.4)
        ramp = I[kind]
        # a drift: a low leaf mat, then upright flower heads (lupine/paintbrush spikes, lily nodding cups),
        # each head >= 3 app px wide in two tones (shade side, lit side)
        dr.ellipse([cx - sp * 1.2, cy - sp * 0.12, cx + sp * 1.2, cy + sp * 0.16], fill=I["meadow"][0])
        for j in range(int(rng.integers(4, 9))):
            x = cx + rng.normal(0, sp * 0.55)
            y = cy + rng.normal(0, sp * 0.08)
            hw_ = max(1.8 * s, sp * rng.uniform(0.1, 0.16))
            hh = sp * rng.uniform(0.45, 0.8) * (0.6 if kind == "lily" else 1.0)
            if kind == "lily":
                dr.ellipse([x - hw_ * 1.3, y - hh, x + hw_ * 1.3, y - hh * 0.35], fill=ramp[0])
                dr.ellipse([x - hw_ * 1.3, y - hh, x + hw_ * 0.3, y - hh * 0.5], fill=ramp[1])
            else:
                _p(dr, [(x - hw_, y), (x - hw_ * 0.7, y - hh * 0.6), (x, y - hh), (x + hw_ * 0.7, y - hh * 0.6),
                        (x + hw_, y)], ramp[0])
                if hw_ >= 2.2 * s:
                    _p(dr, [(x - hw_, y), (x - hw_ * 0.7, y - hh * 0.6), (x, y - hh), (x, y)], ramp[1])
    # boulders seated with tufts
    for bx, bw, sd in ((0.215, 62, 3), (0.262, 34, 4), (0.72, 48, 5), (0.548, 26, 6)):
        x = bx * W
        y = float(np.interp(x, xs, ytop)) + H * 0.03
        D.boulder(img, x, y, bw * s, I["rock"], sun="left", seed=sd, ground=I["meadow"][0], tuft=I["meadow"][2],
                  lichen=None if nt else (176, 164, 96))
    # tufts along the lip (living top edge), never in the frame foot
    for k in range(40):
        x = rng.uniform(0, W)
        y = float(np.interp(x, xs, ytop)) + s * rng.uniform(2, 10)
        D.grass_tuft(dr, x, y, s * rng.uniform(6, 11), I["meadow"][2] if rng.random() < 0.6 else I["meadow"][0], rng)
    return img, xs, ytop, (tx, ty)


def deer(dr, x, yb, h, ramp, facing=1, head_down=False):
    """A black-tailed deer: barrel body, lit back, neck and head (ears), four legs (2 app px+), dark tail."""
    f = facing
    bw, bh = h * 0.95, h * 0.34
    by = yb - h * 0.62
    lw = max(4.0, h * 0.07)
    for lx in (-0.36, -0.22, 0.24, 0.36):
        _p(dr, [(x + lx * bw - lw / 2, by), (x + lx * bw + lw / 2, by), (x + lx * bw + lw / 2 + f * 1, yb),
                (x + lx * bw - lw / 2 + f * 1, yb)], ramp[0])
    dr.ellipse([x - bw / 2, by - bh / 2, x + bw / 2, by + bh / 2], fill=ramp[1])
    dr.ellipse([x - bw * 0.42, by - bh / 2, x + bw * 0.3, by - bh * 0.05], fill=ramp[2])
    nx = x + f * bw * 0.4
    if head_down:
        hx, hy = x + f * bw * 0.62, yb - h * 0.25
    else:
        hx, hy = x + f * bw * 0.55, by - h * 0.48
    _p(dr, [(nx - lw, by - bh * 0.3), (nx + lw, by), (hx + lw * 0.6, hy + lw), (hx - lw * 0.6, hy)], ramp[1])
    dr.ellipse([hx - h * 0.1, hy - h * 0.07, hx + h * 0.12, hy + h * 0.08], fill=ramp[1])
    _p(dr, [(hx + f * h * 0.08, hy - h * 0.02), (hx + f * h * 0.2, hy + h * 0.04), (hx + f * h * 0.08, hy + h * 0.08)],
       ramp[0])
    for ex in (-0.06, 0.02):
        _p(dr, [(hx + ex * h - lw * 0.5, hy - h * 0.04), (hx + ex * h - f * h * 0.08, hy - h * 0.2),
                (hx + ex * h + lw * 0.6, hy - h * 0.05)], ramp[0])
    _p(dr, [(x - f * bw * 0.5, by - bh * 0.3), (x - f * bw * 0.62, by - bh * 0.1), (x - f * bw * 0.5, by + bh * 0.1)],
       ramp[0])


def photographer(dr, x, yb, h, I, s, night=False):
    """A photographer on the shore trail at a tripod, facing the mountain (back to us): legs, red jacket, head,
    camera on a tripod (legs 2 app px); at night a headlamp."""
    lw = max(2.2 * s, h * 0.09)
    _p(dr, [(x - h * 0.12, yb), (x - h * 0.06, yb - h * 0.45), (x + h * 0.06, yb - h * 0.45), (x + h * 0.12, yb)], I["dark"])
    _p(dr, [(x - h * 0.15, yb - h * 0.42), (x - h * 0.12, yb - h * 0.78), (x + h * 0.12, yb - h * 0.78),
            (x + h * 0.15, yb - h * 0.42)], I["jacket"])
    dr.ellipse([x - h * 0.09, yb - h * 0.98, x + h * 0.09, yb - h * 0.78], fill=I["skin"] if not night else I["dark"])
    dr.ellipse([x - h * 0.1, yb - h * 1.0, x + h * 0.1, yb - h * 0.88], fill=I["dark"])       # beanie
    tx = x - h * 0.32
    for dx in (-0.12, 0.0, 0.12):
        _p(dr, [(tx - lw / 2, yb - h * 0.62), (tx + lw / 2, yb - h * 0.62), (tx + dx * h + lw / 2, yb),
                (tx + dx * h - lw / 2, yb)], I["dark"])
    dr.rectangle([tx - h * 0.09, yb - h * 0.76, tx + h * 0.09, yb - h * 0.62], fill=I["dark"])
    _p(dr, [(x - h * 0.12, yb - h * 0.7), (tx + h * 0.06, yb - h * 0.7), (tx + h * 0.06, yb - h * 0.64),
            (x - h * 0.12, yb - h * 0.62)], I["jacket"])
    if night and I["lamp"]:
        dr.ellipse([x - 2.0 * s, yb - h * 0.97, x + 2.0 * s, yb - h * 0.9], fill=I["lamp"])


def framing(img, tod, s):
    """Cardinaux's dark framing trees: two fir groups at the edges with articulated branch tiers."""
    W, H = img.size
    I = INK[tod]
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(97)
    for fx, fh in ((0.022, 0.62), (0.068, 0.44), (0.105, 0.27), (0.968, 0.56), (0.925, 0.34)):
        fir(dr, fx * W, H * 1.01, fh * H, I["fir"], rng, s=s, lit=True)
    return img


def mountain_steps(img, sc, lab, style, s):
    """A lit step on the sun side of the cleavers' rock: rock pixels whose DEM normal faces the sun take a lighter
    ink (only compact, large regions; smoothed so no specks or slashes)."""
    from scipy import ndimage as ndi
    W, H = img.size
    land = (lab > 0) & (lab < T.SKY0) & (lab != T.WATER_L)
    matl = np.where(land, ((lab.astype(np.int32) - 1) // T.NH) // 3, -1)
    rock = matl == T.ROCK
    if not rock.any():
        return img
    nl = T.light(sc, style["sun_az"], style["sun_alt"])
    if nl.shape != (H, W):
        return img
    nl = ndi.uniform_filter(np.nan_to_num(nl), int(9 * s))
    p = np.percentile(nl[rock], 60)
    m = rock & (nl > p)
    m = ndi.binary_opening(m, np.ones((int(4 * s), int(4 * s)), bool))
    lb, n = ndi.label(m)
    if n:
        sz = ndi.sum(np.ones_like(lb), lb, np.arange(1, n + 1))
        m = np.isin(lb, np.nonzero(sz >= 120 * s * s)[0] + 1)
    q = np.percentile(nl[rock], 22)                    # c4: a shade step on the cleavers' turned-away faces
    sh = rock & (nl < q)
    sh = ndi.binary_opening(sh, np.ones((int(4 * s), int(4 * s)), bool))
    lb, n = ndi.label(sh)
    if n:
        sz = ndi.sum(np.ones_like(lb), lb, np.arange(1, n + 1))
        sh = np.isin(lb, np.nonzero(sz >= 120 * s * s)[0] + 1)
    a = np.array(img.convert("RGB")).astype(np.float32)
    a[m] = a[m] * 0.68 + np.array((238, 214, 196), np.float32) * 0.32
    a[sh] = a[sh] * 0.75 + np.array((58, 42, 70), np.float32) * 0.25
    # c4: one shade step on the glaciers' turned-away faces (broad, smoothed, large pieces only: no blobs)
    snow = matl == T.SNOW
    if snow.any():
        nl2 = ndi.uniform_filter(nl, int(13 * s))
        q2 = np.percentile(nl2[snow], 26)
        gs = snow & (nl2 < q2)
        gs = ndi.binary_opening(gs, np.ones((int(6 * s), int(6 * s)), bool))
        lb, n = ndi.label(gs)
        if n:
            sz = ndi.sum(np.ones_like(lb), lb, np.arange(1, n + 1))
            gs = np.isin(lb, np.nonzero(sz >= 500 * s * s)[0] + 1)
        a[gs] = a[gs] * 0.86 + np.array((120, 140, 196), np.float32) * 0.14
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


def mirror_stands(img, lab, tod, s):
    """The lake carries the stands: the flat forest reflection takes a 2-tone mirror of the new wall (source rows
    above the shore squeezed to the reflection band), lit stands one teal step lighter. Two inks only."""
    W, H = img.size
    a = np.array(img.convert("RGB"))
    land = (lab > 0) & (lab < T.SKY0) & (lab != T.WATER_L)
    matl = np.where(land, ((lab.astype(np.int32) - 1) // T.NH) // 3, -1)
    fo = matl == T.FOREST
    wat = lab == T.WATER_L
    has = fo.any(axis=0)
    if not has.any():
        return img
    top = np.where(has, np.argmax(fo, axis=0), H)
    bot = np.where(has, H - 1 - np.argmax(fo[::-1], axis=0), 0)
    ysh = int(np.median(bot[has]))
    rc = np.median(a[ysh + 6:ysh + 16][wat[ysh + 6:ysh + 16]], axis=0)
    band = wat & (np.abs(a.astype(np.int16) - rc.astype(np.int16)).sum(axis=2) < 14)
    band[:ysh] = False
    lum = a.astype(np.float32).mean(axis=2)
    wl = lum[fo]
    thr = np.percentile(wl, 70) if len(wl) else 0
    light = tuple(int(c) for c in (rc * 0.78 + np.array((120, 160, 150) if tod == "noon" else (60, 76, 110)) * 0.22))
    out = a.copy()
    for x in range(W):
        if not has[x]:
            continue
        col = np.nonzero(band[:, x])[0]
        if not len(col):
            continue
        y0 = int(col.min())
        run = col[col - y0 == np.arange(len(col))]
        hb = len(run)
        hw_ = max(1, bot[x] - top[x])
        for y in run:
            sy = int(bot[x] - (y - y0) / max(1, hb) * hw_)
            if 0 <= sy < H and fo[sy, x] and lum[sy, x] > thr:
                out[y, x] = light
    return Image.fromarray(out)


def print_pass(path, iters=3, protect_rgb=None, boxes=((510, 690, 610, 770), (750, 680, 840, 770))):
    """Screen-print clean-up at app size (STYLE 17.4): one-ink islands under 9 px (check.py's specks: anti-aliased
    spire tips, fir tier points) take the ink of their nearest non-speck neighbour of the 5x5 mode ink."""
    import check as C
    from PIL import ImageFilter
    a = np.array(Image.open(path).convert("RGB"))
    H, W, _ = a.shape
    for _ in range(iters):
        sk = C.skyline(a)
        land = np.arange(H)[:, None] >= sk[None, :]
        key, keep, nink = C.inks_of(a, land)
        small, n, idx = C.specks_map(a, land, key, keep)
        from scipy import ndimage as ndi
        for v in np.unique(idx[land]):                  # carpet marks too: one-ink islands inside a 5x5 box
            if v == 0:
                continue
            comp, k = ndi.label(idx == v)
            for i, sl in enumerate(ndi.find_objects(comp)):
                if sl is not None and sl[0].stop - sl[0].start < 6 and sl[1].stop - sl[1].start < 6:
                    small[sl] |= comp[sl] == i + 1
        small &= land
        for (bx0, by0, bx1, by1) in (boxes or []):
            small[by0:by1, bx0:bx1] = False
        if protect_rgb is not None:
            small &= np.abs(a.astype(np.int16) - np.array(protect_rgb, np.int16)).sum(axis=2) > 60
        idx2 = idx.copy()
        idx2[small] = 0
        todo = small
        out = a.copy()
        done = np.zeros((H, W), bool)
        for r in (1, 2, 3):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dy), abs(dx)) != r:
                        continue
                    sh_i = np.roll(np.roll(idx2, dy, 0), dx, 1)
                    sh_a = np.roll(np.roll(a, dy, 0), dx, 1)
                    ok = todo & ~done & (sh_i > 0)
                    out[ok] = sh_a[ok]
                    done |= ok
        a = out
    Image.fromarray(a).save(path)


def extras(style, tod):
    def f(img, sc, lab, ss):
        s = grain.scale_of(img)
        # c5 (audit: the mountain coarser than the meadow): Berann's calm fine detail from the DEM first (lit rib
        # crests, gully shade steps, sparse strata on the cleavers), then the broad cleaver/glacier steps
        from tlib import hero_a
        img = hero_a.hero_detail(img, sc, lab, style, box=(0.03, 0.22, 0.98, 0.45), dmin=5000.0, seed=11, snow_lit=True, min_app=80, rib_q=(18.0, 80.0), log=print)   # larger pieces: no pale flecks
        img = mountain_steps(img, sc, lab, style, s)
        img = wall_stands(img, sc, lab, style, tod, s)
        img = mirror_stands(img, lab, tod, s)
        img, xs, ytop, trail = bank_meadow(img, sc, lab, style, tod, s)
        W, H = img.size
        dr = ImageDraw.Draw(img)
        I = INK[tod]
        tx, ty = trail
        if tod == "noon":
            x = 0.43 * W
            deer(dr, x, float(np.interp(x, xs, ytop)) + H * 0.016, 40 * s, I["deer"], facing=-1, head_down=True)
        x = 0.62 * W
        photographer(dr, x, float(np.interp(x, tx, ty)) + 1.5 * s, 46 * s, I, s, night=tod == "night")
        img = framing(img, tod, s)
        return img
    return f


def main():
    t0 = time.time()
    sc = T.Scene("rainier", fov=56.0, exag=1.0, summit_x=0.50, summit_y=0.27, dmax_km=30, d0=150.0)
    sc.cast(2560, 1640)
    T.render(sc, R.DAY, R.LAND, (1280, 820), 2, f"{T.OUT}/rainier-h12.00-app.png", extras(R.DAY, "noon"))
    print_pass(f"{T.OUT}/rainier-h12.00-app.png")
    T.render(sc, R.NIGHT, R.LAND, (1280, 820), 2, f"{T.OUT}/rainier-h21.00-app.png", extras(R.NIGHT, "night"))
    print_pass(f"{T.OUT}/rainier-h21.00-app.png", protect_rgb=INK["night"]["lamp"])
    print(f"app done {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
