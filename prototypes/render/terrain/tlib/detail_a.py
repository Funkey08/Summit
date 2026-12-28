"""Detail kit A: plants, rocks, buildings and ground drawn after the grammar of real posters and relief panoramas.

Sources looked at (2x crops): Heinrich Berann, NPS North Cascades and Denali panoramas (Wikimedia Commons);
Emil Cardinaux, Zermatt (1908, references/_poster/ex-1.jpg) and Chur-Arosa-Bahn (1915). Grammar written down:

- FORESTS (Berann, Cardinaux Arosa): never a slab. Countless small spires, each a narrow triangle split down
  the middle: sun side a lit sliver (warm, light), shade side dark (cool); the stand's own ground shows between
  them in the dark ink. Spires stand on rows that follow the slope (offset per row, ragged top), size shrinks
  with distance; far stands become a vertical hatch of tiny teeth with low contrast (lit/shade merge to mid).
  Near trees (Cardinaux's framing row) are full silhouettes: tiers of drooping branch masses, a ragged spire, the
  trunk showing below, a contact shadow.
- ROCK (Berann): lit strata/ledges follow the contours (true DEM elevation), broken into segments; each ledge
  is a pale lit lip over a dark shadow band; gullies run down the fall line in the dark ink. Near: wide, far apart;
  far: fine and low contrast.
- SCREE: stones graded by size down the slope (small up, big at the foot), each a lit top + shade side.
- BOULDERS: faceted (lit top plane, lit sun face, shaded far face), a crack, a cast shadow on the ground to the
  shade side, grass tufts at the foot.
- CHALETS (Cardinaux, Valais photos): three-quarter view, gable front lit, side wall shaded; white masonry base,
  dark larch-timber upper storeys with plank lines; grey stone-slab roof with slab rows and a deep eave casting a
  shadow band on the wall; small dark windows with pale frames; chimney with a cap.
- GROUND: near grass is tufts (small V/flame marks in the shade ink) over the meadow ink plus drifts of flower
  heads (gentian blue, alpenrose pink on dark shrub cushions, cottongrass white); middle: tone patches; far: calm.
Every mark >= 3x3 app px (6 canvas px at ss=2); no hairlines (strokes >= 2 app px).
"""
import numpy as np
from PIL import Image, ImageDraw

from . import grain


def _poly(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


# ------------------------------------------------------------------------------------------------ trees
def conifer(dr, x, yb, h, ramp, sun="left", rng=None, s=1.0, kind="larch", shadow=None):
    """A near conifer (larch/Arolla pine): tiers of drooping branch masses, ragged spire, trunk, contact shadow.
    ramp = [dark, mid, light]."""
    rng = rng or np.random.default_rng(int(x * 13 + yb * 7) % 2**31)
    dark, mid, light = ramp[0], ramp[1], ramp[2]
    L = -1 if sun == "left" else 1            # direction of the shade side (away from the sun)
    w = h * (0.40 if kind == "larch" else 0.48)
    if shadow is not None:                    # contact/cast shadow on the ground toward the shade side
        dr.ellipse([x - w * 0.35 - L * w * 0.25, yb - h * 0.05, x + w * 0.35 - L * w * 0.25 + (-L) * w * 0.5, yb + h * 0.05],
                   fill=shadow)
    tw = max(1.6 * s, h * 0.04)
    dr.rectangle([x - tw, yb - h * 0.22, x + tw, yb], fill=dark)
    tiers = int(np.clip(round(h / (5.5 * s)), 3, 7))
    for k in range(tiers):
        f = k / tiers
        yt = yb - h * (0.14 + 0.86 * f)               # tier bottom (droops)
        th = h * 0.86 / tiers * 1.55
        ww = w * 0.5 * (1 - 0.82 * f) * rng.uniform(0.85, 1.15)
        lo, ro = ww * rng.uniform(0.85, 1.1), ww * rng.uniform(0.85, 1.1)
        # drooping branch mass: a wide flat triangle whose tips hang below the tier line
        pts = [(x - lo, yt + th * 0.12), (x - lo * 0.55, yt - th * 0.25), (x, yt - th),
               (x + ro * 0.55, yt - th * 0.25), (x + ro, yt + th * 0.12), (x + ro * 0.3, yt - th * 0.05),
               (x, yt + th * 0.05), (x - lo * 0.3, yt - th * 0.05)]
        _poly(dr, pts, mid)
        # shade half (away from sun), cool dark
        sh = [(x, yt - th), (x - L * ro * 0.55 * -1 if L > 0 else x - lo * 0.55, yt - th * 0.25)]
        if L > 0:   # shade on the right
            _poly(dr, [(x, yt - th), (x + ro * 0.55, yt - th * 0.25), (x + ro, yt + th * 0.12), (x + ro * 0.3, yt - th * 0.05),
                       (x + ww * 0.05, yt + th * 0.03)], dark)
            _poly(dr, [(x - lo * 0.1, yt - th * 0.8), (x - lo * 0.55, yt - th * 0.25), (x - lo * 0.85, yt + th * 0.02),
                       (x - lo * 0.4, yt - th * 0.25)], light)
        else:
            _poly(dr, [(x, yt - th), (x - lo * 0.55, yt - th * 0.25), (x - lo, yt + th * 0.12), (x - lo * 0.3, yt - th * 0.05),
                       (x - ww * 0.05, yt + th * 0.03)], dark)
            _poly(dr, [(x + ro * 0.1, yt - th * 0.8), (x + ro * 0.55, yt - th * 0.25), (x + ro * 0.85, yt + th * 0.02),
                       (x + ro * 0.4, yt - th * 0.25)], light)
    # ragged spire tip
    _poly(dr, [(x - max(1.5 * s, w * 0.06), yb - h * 0.9), (x, yb - h * 1.04), (x + max(1.5 * s, w * 0.06), yb - h * 0.9)], dark)


def spire(dr, x, yb, h, dark, mid, light, L, s):
    """A small far/middle tree: narrow triangle, lit sliver on the sun side, dark shade side."""
    w = max(3.0 * s, h * 0.36)
    _poly(dr, [(x - w / 2, yb), (x, yb - h), (x + w / 2, yb)], mid)
    if L > 0:
        _poly(dr, [(x, yb - h), (x + w / 2, yb), (x + w * 0.05, yb)], dark)
        if light is not None and h > 7 * s:
            _poly(dr, [(x - w * 0.05, yb - h * 0.85), (x - w * 0.42, yb - h * 0.12), (x - w * 0.2, yb - h * 0.12)], light)
    else:
        _poly(dr, [(x, yb - h), (x - w / 2, yb), (x - w * 0.05, yb)], dark)
        if light is not None and h > 7 * s:
            _poly(dr, [(x + w * 0.05, yb - h * 0.85), (x + w * 0.42, yb - h * 0.12), (x + w * 0.2, yb - h * 0.12)], light)


def forest_texture(img, mask, dist, ppy, ramp, sun="left", seed=5, tree_m=14.0, min_h=6.0, max_h=26.0, fade_km=(2.0, 9.0),
                   haze=None):
    """Berann stands: countless spires on the forest mask, rows following the slope, sized by distance.
    mask: canvas bool (forest); dist: canvas metres; ppy: px per radian. tree_m: tree height in metres."""
    H, W = mask.shape
    s = grain.scale_of(img)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    L = 1 if sun == "left" else -1
    d = np.nan_to_num(dist, nan=1e9)
    hpx = np.clip(tree_m * ppy / np.maximum(d, 1.0), min_h * s, max_h * s)
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return img
    # jittered grid by local spacing: walk rows of the canvas in steps of the local tree height * 0.35
    order = np.argsort(ys)
    ys, xs = ys[order], xs[order]
    pts = []
    y = int(ys.min())
    ymax = int(ys.max())
    while y <= ymax:
        row = np.nonzero(mask[y])[0]
        if len(row):
            hrow = float(np.median(hpx[y, row]))
            step = hrow * 0.42
            x = row[0] + rng.uniform(0, step)
            while x < row[-1]:
                xi = int(x)
                if mask[y, xi]:
                    pts.append((x + rng.normal(0, step * 0.12), y, hpx[y, xi]))
                x += step * rng.uniform(0.8, 1.25)
            y += max(int(2 * s), int(hrow * 0.33))
        else:
            y += int(2 * s)
    for (x, y, h) in pts:
        dk = d[int(y), int(np.clip(x, 0, W - 1))]
        far = float(np.clip((dk / 1000.0 - fade_km[0]) / (fade_km[1] - fade_km[0]), 0, 1))
        dark = ramp[0]
        mid = mix(ramp[1], ramp[0], 0.15)
        light = mix(ramp[2], ramp[1], far * 0.8)
        if haze is not None:
            dark, mid, light = (mix(c, haze, far * 0.35) for c in (dark, mid, light))
        hh = h * rng.uniform(0.8, 1.2)
        spire(dr, x, y + hh * 0.35, hh, dark, mid, light if far < 0.85 else None, L, s)
    return img


# ------------------------------------------------------------------------------------------------ rock
def strata(img, mask, elev, dist, ppy, inks, seed=3, stride_px=(14.0, 6.0), near_far_m=(300.0, 3500.0), keep=0.5,
           tilt=0.22, fade=0.55, strength=1.0, lip_rgb=(255, 236, 206)):
    """Lit ledges on rock: contours of the real DEM elevation, broken into segments, a pale lip over a dark band.
    inks = (shadow, lip). stride_px: the screen spacing near/far (canvas px)."""
    H, W = mask.shape
    s = grain.scale_of(img)
    rng = np.random.default_rng(seed)
    d = np.nan_to_num(dist, nan=1e9)
    t = np.clip((d - near_far_m[0]) / (near_far_m[1] - near_far_m[0]), 0, 1)
    stride = stride_px[0] * (1 - t) + stride_px[1] * t
    sp_m = stride * d / ppy                                    # metres per ledge so the screen stride holds
    e = np.nan_to_num(elev, nan=0.0)
    # contour coordinate. The near Riffelhorn is pressed flat in the cast (NearFlat), so its DEM contours are
    # noise; the ledges run in SCREEN space along the rock's dip (tilt), warped slowly, with a small share of the
    # true elevation so they still bend with the land.
    yy, xx = np.mgrid[0:H, 0:W]
    ph = rng.uniform(0, 6.28, 4)
    from scipy import ndimage as ndi
    st_s = ndi.uniform_filter(np.where(mask, stride, np.nanmedian(stride[mask]) if mask.any() else 20.0), 61)
    warp = 0.22 * np.sin(xx / (70 * s) + ph[0]) + 0.12 * np.sin(xx / (29 * s) + yy / (90 * s) + ph[1])
    es = ndi.uniform_filter(e, 9)
    u = (yy - tilt * xx) / st_s + warp + 0.04 * es / np.maximum(ndi.uniform_filter(sp_m, 31), 0.5)
    fr = u - np.floor(u)
    band = np.floor(u).astype(np.int64)
    # segment breaks: per ledge a 1-D noise along x decides which stretches exist
    seg = np.sin(xx / (31 * s) + band * 1.7 + ph[2]) * 0.6 + np.sin(xx / (13 * s) + band * 3.1 + ph[3]) * 0.4
    on = seg > (1 - 2 * keep)
    sh = mask & on & (fr < 0.22)
    lip = mask & on & (fr >= 0.22) & (fr < 0.50)
    import os
    if os.environ.get("DA_DEBUG"):
        print("  strata mask", int(mask.sum()), "sh", int(sh.sum()), "lip", int(lip.sum()),
              "sp_m pct", np.percentile(sp_m[mask], [5, 50, 95]) if mask.any() else "",
              "e range", np.percentile(e[mask], [5, 50, 95]) if mask.any() else "")
    from scipy import ndimage as ndi
    out = []
    for m in (sh, lip):
        m = ndi.binary_opening(m, structure=np.ones((int(2 * s), int(2 * s)), bool))   # no hairlines
        lab, n = ndi.label(m)
        if n:
            sz = ndi.sum(np.ones_like(lab), lab, index=np.arange(1, n + 1))
            keep_ids = np.nonzero(sz >= 16 * s * s)[0] + 1
            m = np.isin(lab, keep_ids)
        out.append(m)
    a = np.array(img.convert("RGB"))
    if inks is None:      # relative inks: the ledge shadow a cool step darker, the lip a warm step lighter
        f = a.astype(np.float32)
        m0, m1 = out[0], out[1] & ~out[0]
        k = (1.0 - fade * t)[..., None] * strength       # contrast fades with distance (Berann: far = fine, low)
        dark_t = np.array([30, 30, 60], np.float32)
        lip_t = np.array(lip_rgb, np.float32)
        f[m0] = f[m0] * (1 - 0.30 * k[m0]) + dark_t * 0.18 * k[m0]
        f[m1] = f[m1] * (1 - 0.30 * k[m1]) + lip_t * 0.30 * k[m1]
        return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))
    a[out[0]] = inks[0]
    a[out[1] & ~out[0]] = inks[1]
    return Image.fromarray(a)


def scree(img, x0, x1, y_top, y_bot, ramp, sun="left", seed=4, size=(3.0, 9.0), n=60, ok=None):
    """Stones graded by size down a slope: small near y_top, big near y_bot. ramp = [dark, mid, light]."""
    s = grain.scale_of(img)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    for _ in range(n):
        t = rng.random() ** 0.7
        y = y_top + (y_bot - y_top) * t
        x = rng.uniform(x0, x1)
        if ok is not None and not ok(x, y):
            continue
        w = s * (size[0] + (size[1] - size[0]) * t) * rng.uniform(0.75, 1.25)
        stone(dr, x, y, w, ramp, sun, rng)


def stone(dr, x, y, w, ramp, sun, rng):
    h = w * rng.uniform(0.5, 0.7)
    L = 1 if sun == "left" else -1
    _poly(dr, [(x - w / 2, y), (x - w * 0.35, y - h * 0.8), (x + w * 0.15, y - h), (x + w / 2, y - h * 0.4), (x + w * 0.45, y)], ramp[1])
    top = [(x - w * 0.35, y - h * 0.8), (x + w * 0.15, y - h), (x + w * 0.3, y - h * 0.7), (x - w * 0.15, y - h * 0.55)]
    _poly(dr, top, ramp[2])
    if L > 0:
        _poly(dr, [(x + w * 0.3, y - h * 0.7), (x + w / 2, y - h * 0.4), (x + w * 0.45, y), (x + w * 0.1, y)], ramp[0])
    else:
        _poly(dr, [(x - w * 0.15, y - h * 0.55), (x - w / 2, y), (x - w * 0.1, y), (x - w * 0.35, y - h * 0.8)], ramp[0])


def boulder(img, x, yb, w, ramp, sun="left", seed=1, ground=None, tuft=None, lichen=None):
    """A faceted, seated boulder: lit top plane, lit sun face, shade face, crack, cast shadow, tufts at the foot.
    ramp = [dark, mid, light] (cool shadow, warm light)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    dr = ImageDraw.Draw(img)
    L = 1 if sun == "left" else -1                  # +1: shade to the right
    h = w * rng.uniform(0.5, 0.68)
    if ground is not None:                          # cast shadow on the ground toward the shade side
        _poly(dr, [(x - w * 0.3 * L, yb), (x + L * w * 0.75, yb - h * 0.05), (x + L * w * 0.85, yb + h * 0.12),
                   (x, yb + h * 0.16)], ground)
    k = rng.uniform(-0.1, 0.1)
    p = dict(bl=(x - w / 2, yb), ml=(x - w * 0.46, yb - h * 0.55), tl=(x - w * (0.22 + k), yb - h),
             tr=(x + w * (0.22 - k), yb - h * 0.94), mr=(x + w / 2, yb - h * 0.45), br=(x + w * 0.46, yb),
             c=(x + w * 0.08 * L, yb - h * 0.62), cb=(x + w * 0.12 * L, yb))
    _poly(dr, [p["bl"], p["ml"], p["tl"], p["tr"], p["mr"], p["br"]], ramp[1])
    # top plane (lit)
    _poly(dr, [p["ml"], p["tl"], p["tr"], p["c"]], ramp[2])
    # shade face
    if L > 0:
        _poly(dr, [p["c"], p["tr"], p["mr"], p["br"], p["cb"]], ramp[0])
    else:
        _poly(dr, [p["c"], p["ml"], p["bl"], p["cb"]], ramp[0])
    # a crack across the lit face (>= 2 app px wide)
    cw = max(2 * s, w * 0.035)
    cx = x - L * w * 0.18
    dr.line([(cx, yb - h * 0.6), (cx + L * w * 0.06, yb - h * 0.35), (cx - L * w * 0.02, yb - h * 0.12)], fill=ramp[0],
            width=int(round(cw)))
    if lichen is not None and w > 18 * s:
        r = max(2 * s, w * 0.06)
        lx, ly = x - L * w * 0.1, yb - h * 0.82
        dr.ellipse([lx - r * 1.4, ly - r * 0.6, lx + r * 1.4, ly + r * 0.6], fill=lichen)
    if tuft is not None:
        for _ in range(int(rng.integers(3, 6))):
            tx = x + rng.uniform(-0.6, 0.6) * w
            grass_tuft(dr, tx, yb + rng.uniform(0, 0.08) * h, max(5 * s, w * rng.uniform(0.14, 0.24)), tuft, rng)


def grass_tuft(dr, x, yb, h, ink, rng):
    """A tuft: 3 flame blades fanning up (filled triangles, no hairlines)."""
    for a in (-0.55, 0.0, 0.5):
        a2 = a + rng.uniform(-0.15, 0.15)
        bw = max(1.6, h * 0.16)
        _poly(dr, [(x - bw + a2 * h * 0.2, yb), (x + a2 * h * 0.55, yb - h * rng.uniform(0.75, 1.0)), (x + bw + a2 * h * 0.2, yb)], ink)


def meadow(img, mask, y_far, y_near, inks, seed=7, flowers=None, density=1.0, shrub=None, patch=None):
    """Near-ground grammar: tufts in the shade ink, scaled by nearness, plus flower drifts. inks = [shade, light].
    flowers: [(rgb, share)]; shrub: (dark, pink) for alpenrose cushions."""
    H, W = mask.shape
    s = grain.scale_of(img)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return img
    n = int(len(ys) / (180 * s * s) * density)
    ncl = max(1, n // 6)
    idx = rng.choice(len(ys), size=min(ncl, len(ys)), replace=False)
    idx = idx[np.argsort(ys[idx])]
    for i in idx:                     # tussock drifts: a low tone patch with a cluster of tufts along the contour
        cy, cx = ys[i], xs[i]
        t = float(np.clip((cy - y_far) / max(1.0, y_near - y_far), 0, 1))
        if rng.random() > 0.35 + 0.65 * t:
            continue
        sx = s * (10 + 34 * t)
        if patch is not None:
            for k in range(3):
                ox = rng.normal(0, sx * 0.4)
                rw, rh = sx * rng.uniform(0.5, 0.9), s * (2.5 + 4 * t) * rng.uniform(0.8, 1.2)
                if mask[int(np.clip(cy, 0, H - 1)), int(np.clip(cx + ox, 0, W - 1))]:
                    dr.ellipse([cx + ox - rw, cy - rh, cx + ox + rw, cy + rh], fill=patch)
        for k in range(int(rng.integers(3, 8))):
            x = cx + rng.normal(0, sx * 0.5)
            y = cy + rng.normal(0, s * (1.5 + 3 * t))
            if not (0 <= int(y) < H and 0 <= int(x) < W and mask[int(y), int(x)]):
                continue
            h = s * (4 + 9 * t) * rng.uniform(0.7, 1.2)
            if h < 3 * s:
                continue
            grass_tuft(dr, x, y, h, inks[0] if rng.random() < 0.85 else inks[1], rng)
    for i in []:
        y, x = 0, 0
        t = 0.0
        h = s * (4 + 9 * t) * rng.uniform(0.8, 1.2)
        if h < 6 * s * 0.5:
            continue
        grass_tuft(dr, x, y, h, inks[0] if rng.random() < 0.92 else inks[1], rng)
    if shrub is not None:            # alpenrose cushions: dark mounds dotted with pink
        for _ in range(int(8 * density)):
            i = rng.integers(len(ys))
            y, x = ys[i], xs[i]
            t = float(np.clip((y - y_far) / max(1.0, y_near - y_far), 0, 1))
            r = s * (4 + 7 * t)
            for k in range(int(rng.integers(4, 7))):
                ox = rng.uniform(-1.4, 1.4) * r
                rr = r * rng.uniform(0.45, 0.8)
                oy = -abs(ox) * 0.15
                dr.ellipse([x + ox - rr, y + oy - rr * 0.9, x + ox + rr, y + oy + rr * 0.25], fill=shrub[0])
            for k in range(int(3 + 4 * t)):
                fx, fy = x + rng.uniform(-1.4, 1.4) * r, y - rng.uniform(0.2, 0.7) * r
                q = max(1.6 * s, r * 0.14)
                dr.ellipse([fx - q, fy - q * 0.8, fx + q, fy + q * 0.8], fill=shrub[1])
    if flowers:
        for _ in range(int(9 * density)):             # drifts: a tight cluster of heads along the slope
            i = rng.integers(len(ys))
            cy, cx = ys[i], xs[i]
            t = float(np.clip((cy - y_far) / max(1.0, y_near - y_far), 0, 1))
            r = rng.random()
            acc = 0
            col = flowers[0][0]
            for c, sh in flowers:
                acc += sh
                if r < acc:
                    col = c
                    break
            spread = s * (6 + 10 * t)
            for _ in range(int(rng.integers(6, 12))):
                x = cx + rng.normal(0, spread)
                y = cy + rng.normal(0, spread * 0.25)
                if 0 <= int(y) < H and 0 <= int(x) < W and mask[int(y), int(x)]:
                    q = s * (1.5 + 0.6 * t)
                    dr.ellipse([x - q, y - q * 0.9, x + q, y + q * 0.9], fill=col)
    return img


# ------------------------------------------------------------------------------------------------ chalet
def chalet(img, x, base, w, inks, sun="left", night=False, lit=0.7, rng=None, flip=False, storeys=None, **_):
    """A Valais chalet in three-quarter view; feet at (x, base), width w. Returns lit window rects (night).
    inks: wall [dark, mid, light] (white masonry), wood [dark, mid, light] (larch), roof [dark, mid, light] (slab)."""
    rng = rng or np.random.default_rng(int(x * 7 + base * 13) % 2**31)
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    lit_side = sun == "left"
    st = storeys or int(rng.integers(2, 4))
    wf = w * 0.56                         # gable front (toward the sun)
    ws = w - wf                           # side wall receding
    if flip:
        ws, wf = wf * 0.75, w - wf * 0.75
    h = w * (0.48 + 0.14 * (st - 1))
    x0 = x - w / 2
    xf0, xf1 = x0, x0 + wf
    xs0, xs1 = xf1, x0 + w
    rise_side = -h * 0.05                 # perspective: the side's far end a touch higher
    yt = base - h
    wall, wood, roof = inks["wall"], inks["wood"], inks["roof"]
    stone_h = h * (0.36 if st >= 3 else 0.42)
    yb1 = base - stone_h
    # --- side wall (shade): parallelogram receding
    def side(y_a, y_b, col):
        _poly(dr, [(xs0, y_a), (xs1, y_a + rise_side), (xs1, y_b + rise_side), (xs0, y_b)], col)
    side(yb1, base, wall[1] if lit_side else wall[2])
    side(yt, yb1, wood[0] if lit_side else wood[1])
    # --- gable front (lit)
    dr.rectangle([xf0, yb1, xf1, base], fill=wall[2] if lit_side else wall[1])
    dr.rectangle([xf0, yt, xf1, yb1], fill=wood[1] if lit_side else wood[0])
    pitch = 0.62
    rise = wf / 2 * pitch
    apex = ((xf0 + xf1) / 2, yt - rise)
    _poly(dr, [(xf0, yt + 0.5), apex, (xf1, yt + 0.5)], wood[1] if lit_side else wood[0])
    # plank lines on the timber (every ~3 app px, 2 app px wide in the dark ink), front and side
    pl = max(2.0 * s, 1.0)
    step = max(6.0 * s, h * 0.09)
    yy = yb1 - step
    while yy > apex[1] + step * 0.6:
        # front: clip to the gable triangle
        if yy >= yt:
            xa, xb = xf0, xf1
        else:
            f = (yy - apex[1]) / rise
            xa, xb = apex[0] - f * wf / 2, apex[0] + f * wf / 2
        if xb - xa > 3 * s:
            dr.rectangle([xa + s, yy, xb - s, yy + pl * 0.5], fill=wood[0])
        if yy >= yt:
            _poly(dr, [(xs0, yy), (xs1, yy + rise_side), (xs1, yy + rise_side + pl * 0.5), (xs0, yy + pl * 0.5)],
                  mix(wood[0], (20, 14, 20), 0.35))
        yy -= step
    # masonry: a few lit stone joints on the white base (front only)
    for k in range(3):
        jy = yb1 + stone_h * (0.3 + 0.3 * k) + rng.uniform(-1, 1) * s
        jx = xf0 + rng.uniform(0.1, 0.6) * wf
        dr.rectangle([jx, jy, jx + wf * rng.uniform(0.15, 0.3), jy + pl * 0.5], fill=wall[1])
    # --- roof: side plane (grey stone slabs, lit or mid), deep eaves, eave shadow on the walls
    eave = w * 0.12
    far_x = xs1 + eave * 0.8
    r_lit, r_mid, r_dark = roof[2], roof[1], roof[0]
    side_roof = [apex, (apex[0] + ws + eave * 0.4, apex[1] + rise_side), (far_x, yt + rise_side + eave * 0.45),
                 (xf1 + eave * 0.6, yt + eave * 0.45)]
    _poly(dr, side_roof, r_lit if not lit_side else r_mid)
    # slab rows on the side roof: offset bands in the dark ink
    nrow = 3 if w > 30 * s else 2
    for k in range(1, nrow + 1):
        f = k / (nrow + 1)
        ya = apex[1] + (yt + eave * 0.45 - apex[1]) * f
        xa = apex[0] + (xf1 + eave * 0.6 - apex[0]) * f
        xb = apex[0] + ws + eave * 0.4 + (far_x - apex[0] - ws - eave * 0.4) * f
        _poly(dr, [(xa, ya), (xb, ya + rise_side), (xb, ya + rise_side + pl * 0.6), (xa, ya + pl * 0.6)], r_dark)
    # eave shadow band under the side roof on the side wall
    sh_h = max(3 * s, h * 0.12)
    sh_col = mix(wood[0], (24, 20, 40), 0.5)
    _poly(dr, [(xs0, yt), (xs1, yt + rise_side), (xs1, yt + rise_side + sh_h), (xs0, yt + sh_h * 0.7)], sh_col)
    # gable barge board: thick roof edge with overhang; shadow triangle under it on the front
    bw = max(2.5 * s, w * 0.05)
    lo = (xf0 - eave * 0.6, yt + eave * 0.45)
    ro = (xf1 + eave * 0.6, yt + eave * 0.45)
    _poly(dr, [(xf0 + bw * 0.4, yt + 0.5), (apex[0], apex[1] + bw * 1.6), (xf1 - bw * 0.4, yt + 0.5), (xf1 - bw, yt + bw * 0.6),
               (apex[0], apex[1] + bw * 2.4), (xf0 + bw, yt + bw * 0.6)], sh_col)
    _poly(dr, [lo, apex, ro, (ro[0] - bw * 0.6, ro[1] + bw * 0.6), (apex[0], apex[1] + bw), (lo[0] + bw * 0.6, lo[1] + bw * 0.6)],
          r_dark)
    _poly(dr, [lo, apex, (apex[0], apex[1] + bw * 0.5), (lo[0] + bw * 0.3, lo[1] + bw * 0.1)], r_lit)
    # chimney on the side roof
    cx = apex[0] + ws * 0.55
    cy = apex[1] + (yt - apex[1]) * 0.35
    cwid = max(3.5 * s, w * 0.07)
    dr.rectangle([cx - cwid / 2, cy - h * 0.18, cx + cwid / 2, cy + 2 * s], fill=wall[1])
    dr.rectangle([cx - cwid / 2, cy - h * 0.18, cx - cwid / 2 + cwid * 0.45, cy + 2 * s], fill=wall[2])
    dr.rectangle([cx - cwid * 0.8, cy - h * 0.18 - 2.5 * s, cx + cwid * 0.8, cy - h * 0.18], fill=r_dark)
    # windows: small dark openings with pale frames; front 2 per timber storey, 1 on the base; side 1-2
    lit_rects = []
    ww = max(3.0 * s, wf * 0.14)
    wh = max(3.0 * s, ww * 1.1)
    open_c = inks.get("opening", (34, 28, 30))
    frame = wall[2]
    nst = max(1, st - 1)
    rows = [yb1 - (k + 0.55) * (h - stone_h) / nst for k in range(nst)] + [base - stone_h * 0.55]
    for r_i, wy in enumerate(rows):
        cols_f = [xf0 + wf * 0.3, xf0 + wf * 0.7] if r_i < nst else [xf0 + wf * 0.28]
        for wx in cols_f:
            dr.rectangle([wx - ww / 2 - s, wy - wh / 2 - s, wx + ww / 2 + s, wy + wh / 2 + s], fill=frame)
            on = night and rng.random() < lit
            col = inks.get("window_lit", (255, 214, 140)) if on else open_c
            dr.rectangle([wx - ww / 2, wy - wh / 2, wx + ww / 2, wy + wh / 2], fill=col)
            if on:
                lit_rects.append((wx - ww / 2, wy - wh / 2, wx + ww / 2, wy + wh / 2))
        if r_i < nst and ws > 10 * s:
            wx = xs0 + ws * 0.5
            wy2 = wy + rise_side * 0.5
            on = night and rng.random() < lit
            col = inks.get("window_lit", (255, 214, 140)) if on else mix(open_c, (0, 0, 0), 0.2)
            dr.rectangle([wx - ww * 0.4, wy2 - wh / 2, wx + ww * 0.4, wy2 + wh / 2], fill=col)
            if on:
                lit_rects.append((wx - ww * 0.4, wy2 - wh / 2, wx + ww * 0.4, wy2 + wh / 2))
    # door on the base side wall + contact shadow under the house
    dx = xs0 + ws * 0.25
    dr.rectangle([dx, base - stone_h * 0.75, dx + max(3 * s, ws * 0.2), base], fill=wood[0])
    dr.rectangle([x0 - 2 * s, base - 1.0 * s, x0 + w + eave * 0.6, base + 2.5 * s], fill=mix(wood[0], (20, 30, 30), 0.4))
    return lit_rects


# ------------------------------------------------------------------------------------------------ chapel
def chapel(img, x, base, h, inks, sun="left", night=False):
    """The Riffelalp chapel in three-quarter view: tower (lit face + shade face, belfry louvres, pointed slate
    spire with a ridge highlight and a cross), nave gable front lit with an arched door and round window, side wall
    shaded with tall arched windows under the eave shadow, grey slab roof with slab rows, a stone plinth."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    wall, roof = inks["wall"], inks["roof"]
    opening = inks.get("opening", (40, 36, 44))
    lit_c, mid_c, sh_c = (wall[2], wall[1], wall[0]) if not night else (wall[2], wall[1], wall[0])
    shadow = mix(sh_c, (30, 30, 70), 0.35)
    # nave: gable front (lit) at the tower's right, side wall receding right (shade)
    fw, nh = 0.30 * h, 0.30 * h
    sw = 0.42 * h
    fx0 = x + 0.02 * h
    fx1 = fx0 + fw
    rise_s = -0.03 * h
    dr.rectangle([fx0, base - nh, fx1, base], fill=lit_c)
    _poly(dr, [(fx1, base - nh), (fx1 + sw, base - nh + rise_s), (fx1 + sw, base + rise_s * 0.3), (fx1, base)], mid_c)
    apex = ((fx0 + fx1) / 2, base - nh - 0.16 * h)
    _poly(dr, [(fx0, base - nh + 0.5), apex, (fx1, base - nh + 0.5)], lit_c)
    # side roof
    eave = 0.03 * h
    _poly(dr, [apex, (apex[0] + sw, apex[1] + rise_s), (fx1 + sw + eave, base - nh + rise_s + eave),
               (fx1 + eave, base - nh + eave)], roof[1])
    for f in (0.35, 0.68):
        ya = apex[1] + (base - nh + eave - apex[1]) * f
        xa = apex[0] + (fx1 + eave - apex[0]) * f
        _poly(dr, [(xa, ya), (xa + sw, ya + rise_s), (xa + sw, ya + rise_s + 2 * s), (xa, ya + 2 * s)], roof[0])
    # eave shadow on the side wall + barge board on the gable
    _poly(dr, [(fx1, base - nh), (fx1 + sw, base - nh + rise_s), (fx1 + sw, base - nh + rise_s + 0.05 * h),
               (fx1, base - nh + 0.04 * h)], shadow)
    bw = max(2.5 * s, 0.025 * h)
    _poly(dr, [(fx0 - eave, base - nh + eave), apex, (fx1 + eave, base - nh + eave), (fx1 + eave - bw, base - nh + eave + bw * 0.5),
               (apex[0], apex[1] + bw), (fx0 - eave + bw, base - nh + eave + bw * 0.5)], roof[0])
    # gable door (arched) and round window, side windows (tall arched)
    dw = max(4 * s, fw * 0.24)
    dx = (fx0 + fx1) / 2
    dr.rectangle([dx - dw / 2 - s, base - nh * 0.55, dx + dw / 2 + s, base], fill=mid_c)
    dr.rectangle([dx - dw / 2, base - nh * 0.5 + dw / 2, dx + dw / 2, base], fill=opening)
    dr.ellipse([dx - dw / 2, base - nh * 0.5, dx + dw / 2, base - nh * 0.5 + dw], fill=opening)
    r = max(2.5 * s, fw * 0.09)
    dr.ellipse([dx - r, apex[1] + 0.09 * h - r, dx + r, apex[1] + 0.09 * h + r], fill=opening)
    lit = []
    for k in range(2):
        wx = fx1 + sw * (0.3 + 0.38 * k)
        wy0 = base - nh * 0.78 + rise_s * (0.3 + 0.38 * k)
        ww = max(3.5 * s, sw * 0.08)
        col = (255, 210, 132) if night else mix(opening, mid_c, 0.15)
        dr.rectangle([wx - ww / 2, wy0 + ww / 2, wx + ww / 2, wy0 + nh * 0.42], fill=col)
        dr.ellipse([wx - ww / 2, wy0, wx + ww / 2, wy0 + ww], fill=col)
        if night:
            lit.append((wx - ww / 2, wy0, wx + ww / 2, wy0 + nh * 0.42))
    # tower at the left (sun side): lit front face + narrower shade face
    tw, ts = 0.13 * h, 0.07 * h
    tx0 = x - tw
    ty = base - 0.66 * h
    dr.rectangle([tx0, ty, x, base], fill=lit_c)
    _poly(dr, [(x, ty), (x + ts, ty - 0.01 * h), (x + ts, base), (x, base)], mid_c)
    # belfry louvres
    bh = 0.07 * h
    for (a, b, c) in ((tx0 + tw * 0.3, tx0 + tw * 0.7, opening), (x + ts * 0.25, x + ts * 0.75, mix(opening, (0, 0, 0), 0.2))):
        dr.rectangle([a, ty + 0.05 * h + bh * 0.4, b, ty + 0.05 * h + bh * 1.4], fill=c)
        dr.ellipse([a, ty + 0.05 * h, b, ty + 0.05 * h + (b - a)], fill=c)
    # cornice shadow under the spire
    dr.rectangle([tx0 - s, ty, x + ts + s, ty + 0.025 * h], fill=shadow)
    # spire: two planes (lit, shade), a highlight ridge, a cross
    top = (x - tw / 2 + ts * 0.4, base - h)
    _poly(dr, [(tx0 - 0.015 * h, ty + 0.005 * h), top, (x + 0.01 * h, ty)], roof[2] if not night else roof[1])
    _poly(dr, [top, (x + 0.01 * h, ty), (x + ts + 0.015 * h, ty - 0.005 * h)], roof[0])
    cr = max(2 * s, 0.012 * h)
    dr.rectangle([top[0] - cr / 2, top[1] - 0.07 * h, top[0] + cr / 2, top[1]], fill=roof[0])
    dr.rectangle([top[0] - 0.025 * h, top[1] - 0.055 * h, top[0] + 0.025 * h, top[1] - 0.055 * h + cr], fill=roof[0])
    # clock
    cr2 = max(3 * s, tw * 0.22)
    cy = ty + 0.2 * h
    dr.ellipse([tx0 + tw / 2 - cr2, cy - cr2, tx0 + tw / 2 + cr2, cy + cr2], fill=mid_c)
    dr.ellipse([tx0 + tw / 2 - cr2 * 0.55, cy - cr2 * 0.55, tx0 + tw / 2 + cr2 * 0.55, cy + cr2 * 0.55], fill=opening if night else (60, 58, 70))
    # stone plinth + contact shadow
    dr.rectangle([tx0 - s, base - 0.035 * h, fx1 + sw, base + s], fill=mix(mid_c, (90, 90, 100), 0.4))
    dr.rectangle([tx0 - 2 * s, base, fx1 + sw + 4 * s, base + 2.5 * s], fill=mix(shadow, (20, 40, 30), 0.5))
    return lit


# ------------------------------------------------------------------------------------------------ stadel
def stadel(img, x, base, w, inks, sun="left"):
    """A Valais Stadel (granary) in three-quarter view: dark larch log box with log lines, lit gable front and
    shaded side, grey slab gable roof with eave shadow, raised on mushroom stilts (stone posts with round slabs)."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    wall, wood, roof = inks["wall"], inks["wood"], inks["roof"]
    lit_side = sun == "left"
    st = w * 0.28                                  # stilt height
    yb = base - st
    h = w * 0.62
    wf, ws = w * 0.5, w * 0.5
    x0 = x - w / 2
    xf1 = x0 + wf
    rise_s = -h * 0.06
    # stilts: posts + round slab caps (the 'mushrooms'), contact shadow
    dr.rectangle([x0 - 2 * s, base - 1 * s, x0 + w + 4 * s, base + 2.5 * s], fill=mix(wood[0], (20, 30, 30), 0.5))
    for k, px in enumerate(np.linspace(x0 + w * 0.1, x0 + w * 0.9, 4)):
        pw = max(2.5 * s, w * 0.06)
        yb_k = yb + rise_s * max(0, (px - xf1) / ws)
        dr.rectangle([px - pw / 2, yb_k, px + pw / 2, base], fill=wall[1] if k < 2 else wall[0])
        cw = pw * 2.4
        dr.ellipse([px - cw / 2, yb_k - pw * 0.5, px + cw / 2, yb_k + pw * 0.6], fill=wall[2] if k < 2 else wall[1])
    # log box: side (shade), front (lit)
    _poly(dr, [(xf1, yb - h), (x0 + w, yb - h + rise_s), (x0 + w, yb + rise_s), (xf1, yb)], wood[0] if lit_side else wood[1])
    dr.rectangle([x0, yb - h, xf1, yb], fill=wood[1] if lit_side else wood[0])
    pitch = 0.75
    rise = wf / 2 * pitch
    apex = ((x0 + xf1) / 2, yb - h - rise)
    _poly(dr, [(x0, yb - h + 0.5), apex, (xf1, yb - h + 0.5)], wood[1] if lit_side else wood[0])
    # log lines
    step = max(5.0 * s, h * 0.16)
    yy = yb - step
    while yy > yb - h:
        dr.rectangle([x0 + s, yy, xf1 - s, yy + s], fill=wood[0])
        _poly(dr, [(xf1, yy), (x0 + w, yy + rise_s), (x0 + w, yy + rise_s + s), (xf1, yy + s)], mix(wood[0], (10, 8, 14), 0.4))
        yy -= step
    # small dark door on the front
    dw = max(3.5 * s, wf * 0.24)
    dr.rectangle([apex[0] - dw / 2, yb - h * 0.62, apex[0] + dw / 2, yb - s], fill=mix(wood[0], (10, 8, 14), 0.5))
    # roof: side plane with slab rows, barge board, eave shadow
    eave = w * 0.1
    far_x = x0 + w + eave * 0.8
    side = [apex, (apex[0] + ws + eave * 0.4, apex[1] + rise_s), (far_x, yb - h + rise_s + eave * 0.5),
            (xf1 + eave * 0.6, yb - h + eave * 0.5)]
    _poly(dr, side, roof[1])
    for f in (0.4, 0.75):
        ya = apex[1] + (yb - h + eave * 0.5 - apex[1]) * f
        xa = apex[0] + (xf1 + eave * 0.6 - apex[0]) * f
        _poly(dr, [(xa, ya), (xa + ws + eave * 0.4, ya + rise_s), (xa + ws + eave * 0.4, ya + rise_s + 1.2 * s), (xa, ya + 1.2 * s)],
              roof[0])
    shc = mix(wood[0], (24, 20, 40), 0.5)
    _poly(dr, [(xf1, yb - h), (x0 + w, yb - h + rise_s), (x0 + w, yb - h + rise_s + h * 0.12), (xf1, yb - h + h * 0.09)], shc)
    bw = max(2.5 * s, w * 0.05)
    lo = (x0 - eave * 0.6, yb - h + eave * 0.5)
    ro = (xf1 + eave * 0.6, yb - h + eave * 0.5)
    _poly(dr, [lo, apex, ro, (ro[0] - bw * 0.6, ro[1] + bw * 0.6), (apex[0], apex[1] + bw), (lo[0] + bw * 0.6, lo[1] + bw * 0.6)],
          roof[0])
    _poly(dr, [lo, apex, (apex[0], apex[1] + bw * 0.5), (lo[0] + bw * 0.3, lo[1] + bw * 0.1)], roof[2])
