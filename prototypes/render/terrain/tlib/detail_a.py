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
           tilt=0.22, fade=0.55, strength=1.0, lip_rgb=(255, 236, 206), vary=False, bend=1.0, space_jit=0.0,
           elev_w=0.04, min_px=16):
    """Lit ledges on rock: contours of the real DEM elevation, broken into segments, a pale lip over a dark band.
    inks = (shadow, lip). stride_px: the screen spacing near/far (canvas px). c4 (reviewers: 'evenly spaced
    parallel dashes'): `bend` scales the slow warp so ledges curve with the face, `space_jit` swells and pinches the
    spacing across the face (smooth 2-D field) so neighbouring ledges converge and part, `elev_w` = share of the
    true elevation in the contour coordinate. Defaults keep the old drawing."""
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
    if bend != 1.0:
        warp = warp * bend
    es = ndi.uniform_filter(e, 9)
    u = (yy - tilt * xx) / st_s + warp + elev_w * es / np.maximum(ndi.uniform_filter(sp_m, 31), 0.5)
    if space_jit:      # monotone remap of the contour coordinate: ledge spacing swells and pinches from ledge to ledge
        u = u + space_jit * np.sin(2 * np.pi * u / 3.7 + ph[3]) + 0.5 * space_jit * np.sin(2 * np.pi * u / 1.9 + ph[2])
    fr = u - np.floor(u)
    band = np.floor(u).astype(np.int64)
    # segment breaks: per ledge a 1-D noise along x decides which stretches exist; with `vary` each ledge gets its
    # own run length (short and long ledges), its own shadow thickness, and fall-line gullies cut through the set
    if vary:
        bh = (band * 2654435761) % 1000 / 1000.0                       # per-ledge hash in [0, 1)
        runlen = (8 + 34 * bh) * s
        seg = np.sin(xx / runlen + band * 1.7 + ph[2]) * 0.6 + np.sin(xx / (11 * s) + band * 3.1 + ph[3]) * 0.4
        on = seg > (1 - 2 * keep * (0.6 + 0.8 * ((band * 40503) % 997 / 997.0)))
        th_ = 0.12 + 0.20 * ((band * 7919) % 101 / 101.0)              # shade band thickness per ledge
        fall = xx + 0.55 * yy                                          # fall-line coordinate (down-left)
        gp = (fall / (47 * s) + 0.3 * np.sin(yy / (37 * s))) % 1.0
        gully = (gp < 0.07) & False                                    # (fall-line gullies read as scratches)
        sh = mask & ((on & (fr < th_)) | (gully & (fr < 0.85)))
        lip = mask & on & (fr >= th_) & (fr < th_ + 0.18) & ~gully
    else:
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
            keep_ids = np.nonzero(sz >= min_px * s * s)[0] + 1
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
    """A tuft: 2-5 flame blades fanning up (filled triangles, no hairlines); cycle 3 (reviewers: 'one tuft stamp
    repeated'): blade count, lean and spread vary per tuft."""
    n = int(rng.integers(3, 6))
    lean = rng.uniform(-0.3, 0.3)
    fan = rng.uniform(0.35, 0.7)
    for k in range(n):
        a = lean + (k / max(1, n - 1) - 0.5) * 2 * fan if n > 1 else lean
        a2 = a + rng.uniform(-0.15, 0.15)
        bw = max(1.6, h * rng.uniform(0.13, 0.2))
        _poly(dr, [(x - bw + a2 * h * 0.2, yb), (x + a2 * h * 0.55, yb - h * rng.uniform(0.6, 1.0)), (x + bw + a2 * h * 0.2, yb)], ink)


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
            if h < 3 * s or y > 0.925 * H:            # cycle 3: the frame foot stays calm (foot_edge)
                continue
            grass_tuft(dr, x, y, h, inks[0] if rng.random() < 0.85 else inks[1], rng)
    if shrub is not None:            # alpenrose / moss-campion cushions: dark mounds dotted with pink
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
            for k in range(int(2 + 2 * t)):
                fx, fy = x + rng.uniform(-1.4, 1.4) * r, y - rng.uniform(0.2, 0.7) * r
                q = max(3.2 * s, r * 0.2)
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
            # cycle 3 (reviewers: "speckled 2-3 px flower dots"): one drift = a few overlapping flat lenses of the
            # flower colour along the contour (each >= 3x3 app px), never loose heads
            for _ in range(int(rng.integers(2, 5))):
                x = cx + rng.normal(0, spread * 0.6)
                y = cy + rng.normal(0, spread * 0.15)
                if 0 <= int(y) < H and 0 <= int(x) < W and mask[int(y), int(x)]:
                    rw = max(3.6 * s, spread * rng.uniform(0.35, 0.6))
                    rh = max(2.0 * s, rw * rng.uniform(0.22, 0.3))
                    dr.ellipse([x - rw, y - rh, x + rw, y + rh], fill=col)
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


# ================================================================================ Japan (Fuji, Lake Kawaguchi)
# Grammar from Yoshida Hatsusaburo's bird's-eye maps (cherries: scalloped blossom clouds, mauve underside, dark
# outline, forked trunk lines, planted in rows along roads), Hasui's Narusawa no Fuji (broadleaf crowns of many
# clumps, house roofs heavier than walls) and the WPA prints (flat cast shadows, 4 tones per building).

def blossom_cloud(dr, x, yb, w, ramp, sun="left", rng=None, s=1.0, shadow=None, branch=(70, 52, 58), lobes=None,
                  flat=0.62):
    """Cycle 3 cherry (lead: 'the cherries still read as pink lollipops'): an IRREGULAR cloud of separate blossom
    clusters held out on dark spreading limbs, with gaps where the limbs show; each cluster a mauve underside,
    a pink body and a pale lit cap on the sun side; a flat shadow at the foot. No outline ring, no round crown.
    ramp = [outline/branch shade, mauve, body, lit] (same as blossom_tree)."""
    rng = rng or np.random.default_rng(int(x * 7 + yb * 3) % 2**31)
    L = 1 if sun == "left" else -1
    hc = w * flat * 0.62
    cy = yb - w * 0.40 - hc * 0.45
    if shadow is not None:
        _poly(dr, [(x - w * 0.46, yb + s), (x - w * 0.12, yb - w * 0.03), (x + L * w * 0.5, yb - w * 0.02),
                   (x + L * w * 0.62, yb + w * 0.035), (x + w * 0.05, yb + w * 0.07), (x - w * 0.4, yb + w * 0.05)], shadow)
    tw = max(2.0 * s, w * 0.05)
    if w < 16 * s:                                    # far: 2-3 small clusters side by side on a short stem
        cy = yb - w * 0.3
        _poly(dr, [(x - tw * 0.8, yb), (x - tw * 0.6, cy), (x + tw * 0.6, cy), (x + tw * 0.8, yb)], branch)
        k = int(rng.integers(2, 4))
        for i in range(k):
            px = x + (i - (k - 1) / 2) * w * 0.38 + rng.uniform(-0.05, 0.05) * w
            py = cy - w * 0.12 + rng.uniform(-0.12, 0.08) * w
            r = w * rng.uniform(0.22, 0.3)
            dr.ellipse([px - r * 1.15, py - r * 0.7, px + r * 1.15, py + r * 0.75], fill=ramp[1])
            dr.ellipse([px - r * 1.1, py - r * 0.85, px + r * 1.05, py + r * 0.2], fill=ramp[2])
        return
    # trunk and 3-5 limbs fanning out and up to the cluster centres
    fy = yb - w * 0.2
    _poly(dr, [(x - tw, yb), (x - tw * 0.75, fy), (x + tw * 0.75, fy), (x + tw, yb)], branch)
    nc = int(rng.integers(5, 8))
    cs = []
    for i in range(nc):
        u = (i + rng.uniform(0.2, 0.8)) / nc * 2 - 1           # -1..1 across the crown
        px = x + u * w * 0.44
        py = cy - (1 - u * u) ** 0.7 * hc * rng.uniform(0.25, 0.55) + rng.uniform(-0.1, 0.25) * hc
        r = w * rng.uniform(0.12, 0.2) * (1.15 - 0.35 * abs(u))
        cs.append((px, py, r))
    for (px, py, r) in cs:                                   # limbs (tapering) from the fork to each cluster
        lw = tw * 0.55
        _poly(dr, [(x - lw, fy + tw), (px - lw * 0.5, py + r * 0.4), (px + lw * 0.5, py + r * 0.4), (x + lw, fy + tw)],
              branch)
    cs.sort(key=lambda c: c[1])
    for (px, py, r) in cs:
        sub = [(px + rng.uniform(-0.7, 0.7) * r, py + rng.uniform(-0.35, 0.35) * r, r * rng.uniform(0.5, 0.75))
               for _ in range(int(rng.integers(3, 6)))]
        for (qx, qy, qr) in sub:                             # mauve underside (shade side + below)
            dr.ellipse([qx - qr + L * qr * 0.15, qy - qr * 0.6, qx + qr + L * qr * 0.15, qy + qr * 0.9], fill=ramp[1])
        for (qx, qy, qr) in sub:                             # pink body
            dr.ellipse([qx - qr * 0.95, qy - qr * 0.95, qx + qr * 0.95, qy + qr * 0.35], fill=ramp[2])
        top = min(sub, key=lambda q: q[1])
        qx, qy, qr = top                                     # one pale cap per cluster, sun side
        dr.ellipse([qx - qr * 0.9 - L * qr * 0.25, qy - qr * 1.0, qx + qr * 0.55 - L * qr * 0.25, qy - qr * 0.1],
                   fill=ramp[3])


def blossom_tree(dr, x, yb, w, ramp, sun="left", rng=None, s=1.0, shadow=None, branch=(70, 52, 58), lobes=None,
                 flat=0.62):
    """A cherry (or any cloud-crowned tree) after Hatsusaburo: a crown of scalloped bumps with a flat-ish bottom,
    a dark outline, a grey-mauve underside band, the lit upper sun side a step lighter, 2-3 forked dark trunk
    lines below and a couple of branch lines showing through gaps; a flat cast shadow streak on the ground.
    ramp = [outline, underside (mauve), body, lit]."""
    rng = rng or np.random.default_rng(int(x * 7 + yb * 3) % 2**31)
    L = 1 if sun == "left" else -1                    # +1: shade to the right
    hc = w * flat * 0.62                              # crown height
    cy = yb - w * 0.42 - hc * 0.5                     # crown centre
    if shadow is not None:                            # flat shadow pool, a little to the shade side (noon: short)
        _poly(dr, [(x - w * 0.34 + L * w * 0.08, yb + s), (x - w * 0.1, yb - w * 0.02), (x + L * w * 0.40, yb - w * 0.015),
                   (x + L * w * 0.52, yb + w * 0.03), (x + w * 0.05, yb + w * 0.06), (x - w * 0.28, yb + w * 0.045)], shadow)
    tw = max(2.0 * s, w * 0.05)
    out = ramp[0]
    # forked trunk: a short stem splitting into 2-3 limbs that run up into the crown
    fy = yb - w * 0.22
    dr.polygon([(x - tw, yb), (x - tw * 0.8, fy), (x + tw * 0.8, fy), (x + tw, yb)], fill=branch)
    for dx in (-0.22, 0.04, 0.26)[: int(rng.integers(2, 4))]:
        tx = x + dx * w + rng.uniform(-0.04, 0.04) * w
        _poly(dr, [(x - tw * 0.7, fy + tw), (tx - tw * 0.55, cy + hc * 0.1), (tx + tw * 0.55, cy + hc * 0.1),
                   (x + tw * 0.7, fy + tw)], branch)
    n = lobes or int(np.clip(w / (3.2 * s), 5, 22))
    if w < 16 * s:                                    # far: two tones only (body + mauve underside), no slivers
        dr.ellipse([x - w * 0.45, cy - hc * 0.55, x + w * 0.45, cy + hc * 0.5], fill=ramp[1])
        dr.ellipse([x - w * 0.45, cy - hc * 0.6, x + w * 0.45, cy + hc * 0.2], fill=ramp[2])
        return
    pts = []
    for k in range(n):                                # lobe centres on an ellipse-ish crown, flat bottom
        a = rng.uniform(0, np.pi)                     # upper half mostly
        rr = rng.uniform(0.25, 1.0) ** 0.6
        px = x + np.cos(a) * w * 0.40 * rr
        py = cy - np.sin(a) * hc * 0.42 * rr + hc * 0.12
        r = w * rng.uniform(0.13, 0.21)
        pts.append((px, py, r))
    for k in range(5):                                # 3-5 big bumps along the top (Hatsusaburo scallops)
        f = (k + 0.5) / 5
        px = x + (f - 0.5) * w * 0.78
        py = cy - hc * 0.30 * np.sin(np.pi * f) ** 0.7 + rng.uniform(-0.04, 0.04) * hc
        pts.append((px, py, w * rng.uniform(0.17, 0.23)))
    pts.sort(key=lambda p: p[1])
    ow = max(1.6 * s, w * 0.022)                      # outline width (>= 2 app px at ss 2 once doubled)
    for (px, py, r) in pts:                           # outline
        dr.ellipse([px - r - ow, py - r - ow, px + r + ow, py + r * 0.92 + ow], fill=out)
    for (px, py, r) in pts:                           # mauve underside everywhere first
        dr.ellipse([px - r, py - r, px + r, py + r * 0.92], fill=ramp[1])
    # branch lines in the lower crown: drawn under the blossom so they show only in the mauve gaps
    for k in range(2):
        bx = x + (k - 0.5) * w * 0.34 + rng.uniform(-0.05, 0.05) * w
        by = cy + hc * 0.18
        _poly(dr, [(bx - tw * 0.5, by + hc * 0.32), (bx + L * w * 0.06 - tw * 0.4, by - hc * 0.05),
                   (bx + L * w * 0.06 + tw * 0.4, by - hc * 0.05), (bx + tw * 0.5, by + hc * 0.32)], branch)
    for (px, py, r) in pts:                           # body shifted up: the mauve band stays on the lower third
        dr.ellipse([px - r * 0.94, py - r * 1.02, px + r * 0.94, py + r * 0.40], fill=ramp[2])
    for (px, py, r) in pts:                           # lit cap on the sun side of the upper lobes
        if py < cy + hc * 0.05:
            ox = -L * r * 0.22
            dr.ellipse([px + ox - r * 0.62, py - r * 0.98, px + ox + r * 0.52, py - r * 0.05], fill=ramp[3])


def leaf_tree(dr, x, yb, w, ramp, sun="left", rng=None, s=1.0, shadow=None, trunk=(66, 50, 40), tall=1.0):
    """Broadleaf (maple, zelkova, oak) after Hasui: a crown of many small clumps, shade ink on the lower third,
    two greens lit on the sun side, trunk and forked branches showing in gaps. ramp = [shade, mid, lit]."""
    rng = rng or np.random.default_rng(int(x * 11 + yb * 5) % 2**31)
    L = 1 if sun == "left" else -1
    hc = w * 0.78 * tall
    cy = yb - w * 0.30 - hc * 0.5
    if shadow is not None:
        _poly(dr, [(x - w * 0.3, yb + s), (x + L * w * 0.8, yb - s), (x + L * w * 0.9, yb + w * 0.05),
                   (x - w * 0.2, yb + w * 0.07)], shadow)
    tw = max(2.0 * s, w * 0.05)
    _poly(dr, [(x - tw, yb), (x - tw * 0.7, cy), (x + tw * 0.7, cy), (x + tw, yb)], trunk)
    if w < 16 * s:                                    # far: a shade dome with a lit sun-side half, no slivers
        dr.ellipse([x - w * 0.45, cy - hc * 0.5, x + w * 0.45, cy + hc * 0.45], fill=ramp[0])
        dr.ellipse([x - w * 0.45, cy - hc * 0.5, x + w * 0.1 * L, cy + hc * 0.1], fill=ramp[2])
        return
    n = int(np.clip(w / (2.6 * s), 8, 36))
    cl = []
    for k in range(n):
        a = rng.uniform(0, 2 * np.pi)
        rr = rng.uniform(0, 1) ** 0.55
        cl.append((x + np.cos(a) * w * 0.40 * rr, cy + np.sin(a) * hc * 0.40 * rr, w * rng.uniform(0.09, 0.15)))
    cl.sort(key=lambda p: p[1])
    for (px, py, r) in cl:                            # shade mass (whole crown)
        dr.ellipse([px - r * 1.15, py - r, px + r * 1.15, py + r * 1.05], fill=ramp[0])
    for (px, py, r) in cl:                            # mid clumps, raised
        if py < cy + hc * 0.22:
            dr.ellipse([px - r, py - r * 1.05, px + r, py + r * 0.55], fill=ramp[1])
    for (px, py, r) in cl:                            # lit clumps on the sun side upper half
        if py < cy + hc * 0.05 and (px - x) * L < w * 0.12:
            dr.ellipse([px - r * 0.8 - L * r * 0.2, py - r * 1.0, px + r * 0.6 - L * r * 0.2, py + r * 0.1], fill=ramp[2])
    for k in range(2):                                # branches in the gaps
        bx = x + (k - 0.5) * w * 0.3
        _poly(dr, [(x - tw * 0.4, cy + hc * 0.25), (bx - tw * 0.4, cy - hc * 0.02), (bx + tw * 0.4, cy - hc * 0.02),
                   (x + tw * 0.4, cy + hc * 0.25)], trunk)


def red_pine(dr, x, yb, h, ramp, sun="left", rng=None, s=1.0, trunk=(150, 74, 50), shadow=None):
    """Japanese red pine: a leaning red trunk with flat layered pads (ukiyo-e pine), lit tops on the sun side."""
    rng = rng or np.random.default_rng(int(x * 3 + yb) % 2**31)
    L = 1 if sun == "left" else -1
    lean = rng.uniform(-0.18, 0.18) * h
    tw = max(2.0 * s, h * 0.035)
    if shadow is not None:
        _poly(dr, [(x - h * 0.1, yb + s), (x + L * h * 0.5, yb), (x + L * h * 0.55, yb + h * 0.04), (x, yb + h * 0.05)], shadow)
    _poly(dr, [(x - tw, yb), (x + lean - tw * 0.6, yb - h * 0.9), (x + lean + tw * 0.6, yb - h * 0.9), (x + tw, yb)], trunk)
    for k in range(int(rng.integers(3, 5))):
        f = 0.45 + 0.5 * k / 3
        px = x + lean * f + rng.uniform(-0.25, 0.25) * h
        py = yb - h * f
        pw, ph = h * rng.uniform(0.18, 0.28), h * 0.07
        _poly(dr, [(x + lean * f, py + ph * 0.6), (px, py + ph * 0.2), (px, py)], trunk)
        dr.ellipse([px - pw, py - ph, px + pw, py + ph], fill=ramp[0])
        dr.ellipse([px - pw * 0.9 - L * pw * 0.1, py - ph * 1.2, px + pw * 0.7 - L * pw * 0.1, py + ph * 0.2], fill=ramp[1])
        dr.ellipse([px - pw * 0.7 - L * pw * 0.3, py - ph * 1.25, px + pw * 0.1 - L * pw * 0.3, py - ph * 0.3], fill=ramp[2])


def minka(img, x, base, w, inks, sun="left", night=False, lit=0.7, rng=None, storeys=None, kura=False):
    """A Japanese house in three-quarter view: white plaster walls framed by dark timber posts and a timber band,
    the long front lit, the gable end in shade (one cooler step), a grey-tiled hip-and-gable (irimoya) roof heavier
    than the walls (front hip plane with tile-row lines, small gable triangle on the hip, dark ridge with raised
    ends), deep eaves with a shadow band, shoji windows (lit at night), a dark door, a stone plinth and a contact
    shadow. kura=True: a white storehouse with a plain gable roof. Returns lit window rects."""
    rng = rng or np.random.default_rng(int(x * 5 + base * 17) % 2**31)
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    wall, wood, roof = inks["wall"], inks["wood"], inks["roof"]
    L = 1 if sun == "left" else -1
    st = storeys or (1 if rng.random() < 0.45 else 2)
    wf = w * 0.66                                    # long front (lit)
    ws = w - wf                                      # gable end receding
    h = w * (0.26 + 0.20 * (st - 1)) * (1.15 if kura else 1.0)
    rs = -h * 0.10                                   # perspective rise of the side's far end
    x0 = x - w / 2
    if L < 0:                                        # sun from the right: mirror the layout (front on the right)
        x0 = x - w / 2 + ws
    xf0, xf1 = x0, x0 + wf
    if L > 0:
        xs0, xs1 = xf1, xf1 + ws
    else:
        xs0, xs1 = xf0 - ws, xf0
    yt = base - h
    pl = max(2.0 * s, w * 0.025)
    # contact shadow
    dr.rectangle([min(xf0, xs0) - 2 * s, base - s, max(xf1, xs1) + 3 * s, base + 2.5 * s], fill=mix(wood[0], (20, 26, 40), 0.4))
    # gable-end wall (shade) as a parallelogram + its gable triangle
    if L > 0:
        sw = [(xs0, yt), (xs1, yt + rs), (xs1, base + rs * 0.4), (xs0, base)]
    else:
        sw = [(xs1, yt), (xs0, yt + rs), (xs0, base + rs * 0.4), (xs1, base)]
    _poly(dr, sw, wall[1])
    # front wall (lit)
    dr.rectangle([xf0, yt, xf1, base], fill=wall[2])
    # timber: corner posts, a mid band per storey, a sill; posts every ~1/4 of the front
    for k in range(5):
        px = xf0 + wf * k / 4
        dr.rectangle([px - pl * 0.5, yt, px + pl * 0.5, base], fill=wood[0])
    for k in range(st + 1):
        by = yt + (base - yt) * k / st
        dr.rectangle([xf0, by - pl * 0.5, xf1, by + pl * 0.5], fill=wood[0])
    ex = xs1 if L > 0 else xs0
    dr.line([(ex, yt + rs), (ex, base + rs * 0.4)], fill=wood[0], width=int(round(pl)))
    # stone plinth (grey) under the walls
    ph = max(3 * s, h * 0.09)
    dr.rectangle([xf0, base - ph, xf1, base], fill=mix(wall[0], (120, 120, 120), 0.4))
    # openings: shoji (pale paper) by day, warm when lit at night; dark door on the front
    lit_rects = []
    ww = max(3.5 * s, wf * 0.12)
    for k in range(st):
        wy0 = yt + (base - yt) * (k + 0.25) / st
        wy1 = yt + (base - yt) * (k + 0.72) / st
        for c in ((0.18, 0.40) if k == st - 1 else (0.18, 0.43, 0.68)):
            cx = xf0 + wf * c + (wf * 0.5 if (L < 0 and False) else 0)
            on = night and rng.random() < lit
            col = (255, 214, 140) if on else inks.get("opening", (52, 46, 50))
            dr.rectangle([cx, wy0, cx + ww, wy1], fill=col)
            if not night and not kura:                 # shoji lattice: one pale bar
                dr.rectangle([cx, (wy0 + wy1) / 2 - s, cx + ww, (wy0 + wy1) / 2 + s], fill=wall[1])
            if on:
                lit_rects.append((cx, wy0, cx + ww, wy1))
    dx = xf0 + wf * 0.72
    dr.rectangle([dx, base - (base - yt) / st * 0.82, dx + max(4 * s, wf * 0.14), base], fill=mix(wood[0], (10, 10, 14), 0.3))
    # roof: deep eave all round; front hip plane (mid grey) heavier than the walls
    ev = w * 0.10
    rh = h * (0.95 if not kura else 0.55)              # roof height above the eave
    eave_y = yt - h * 0.02
    rx0, rx1 = min(xf0, xs0) - ev, max(xf1, xs1) + ev
    if L > 0:
        e_l, e_r = (xf0 - ev, eave_y + ev * 0.25), (xf1 + ev * 0.5, eave_y + ev * 0.25)
        ridge_l, ridge_r = (xf0 + wf * 0.22, eave_y - rh), (xf1 + ws * 0.35, eave_y - rh + rs * 0.6)
        far_e = (xs1 + ev, eave_y + rs + ev * 0.2)
    else:
        e_l, e_r = (xf0 - ev * 0.5, eave_y + ev * 0.25), (xf1 + ev, eave_y + ev * 0.25)
        ridge_l, ridge_r = (xs0 + ws * 0.65, eave_y - rh + rs * 0.6), (xf1 - wf * 0.22, eave_y - rh)
        far_e = (xs0 - ev, eave_y + rs + ev * 0.2)
    # eave shadow band on the walls
    shc = mix(wall[0], (40, 44, 80), 0.45)
    dr.rectangle([xf0, yt, xf1, yt + max(3 * s, h * 0.13)], fill=shc)
    _poly(dr, [(xs0, yt), (xs1, yt + rs), (xs1, yt + rs + h * 0.13), (xs0, yt + h * 0.13)], mix(shc, (20, 20, 40), 0.2))
    # hip plane on the gable side (shade or lit by sun side) then the front plane
    if kura:
        front = [e_l, e_r, (e_r[0] - ev * 0.2, ridge_l[1] + rh * 0.02), (e_l[0] + ev * 0.2, ridge_l[1] + rh * 0.02)]
        _poly(dr, front, roof[1])
        _poly(dr, [e_r if L > 0 else e_l, far_e, (far_e[0], far_e[1] - rh * 0.9),
                   (e_r[0] - ev * 0.2, ridge_l[1]) if L > 0 else (e_l[0] + ev * 0.2, ridge_l[1])], roof[0])
    else:
        side_c = roof[0]
        if L > 0:
            _poly(dr, [ridge_r, e_r, far_e], side_c)
        else:
            _poly(dr, [ridge_l, far_e, e_l], side_c)
        front = [e_l, e_r, ridge_r, ridge_l] if L > 0 else [e_l, e_r, ridge_r, ridge_l]
        _poly(dr, front, roof[1])
        # irimoya gable triangle on the hip (timber + white), sitting at the ridge's end
        gx, gy = (ridge_r if L > 0 else ridge_l)
        gw = ws * 0.55
        g = [(gx, gy), (gx + L * gw * 0.15, gy + rh * 0.42), (gx - L * gw * 0.55, gy + rh * 0.42)]
        _poly(dr, g, wall[1])
        _poly(dr, [g[0], g[1], (g[1][0] - L * pl, g[1][1]), (gx - L * pl * 0.3, gy + pl)], wood[0])
    # tile rows: dark lines down the front plane (every ~2.5 app px), and a lit sun-side strip near the eave
    nrow = int(np.clip((e_r[0] - e_l[0]) / (8 * s), 3, 16))
    for k in range(1, nrow):
        f = k / nrow
        xa = e_l[0] + (e_r[0] - e_l[0]) * f
        xb = ridge_l[0] + (ridge_r[0] - ridge_l[0]) * f
        yb_ = ridge_l[1] + (ridge_r[1] - ridge_l[1]) * f
        dr.line([(xa, e_l[1] - 0.5), (xb, yb_ + pl)], fill=roof[0], width=max(2, int(round(s * 2.0))))
    _poly(dr, [e_l, e_r, (e_r[0] - ev * 0.15, e_r[1] - max(3 * s, rh * 0.14)), (e_l[0] + ev * 0.15, e_l[1] - max(3 * s, rh * 0.14))],
          roof[2])
    # eave edge (dark fascia) and ridge cap with raised ends (onigawara)
    dr.rectangle([e_l[0], e_l[1] - s, e_r[0], e_l[1] + pl * 0.8], fill=mix(roof[0], (0, 0, 0), 0.35))
    rc = max(2.5 * s, rh * 0.10)
    _poly(dr, [(ridge_l[0] - rc * 0.6, ridge_l[1] - rc * 1.4), (ridge_l[0], ridge_l[1] - rc * 0.3),
               (ridge_r[0], ridge_r[1] - rc * 0.3), (ridge_r[0] + rc * 0.6, ridge_r[1] - rc * 1.4),
               (ridge_r[0], ridge_r[1] + rc * 0.5), (ridge_l[0], ridge_l[1] + rc * 0.5)], mix(roof[0], (0, 0, 0), 0.3))
    return lit_rects


def torii_a(img, x, base, h, red, sun="left", shadow=None):
    """A vermilion torii: two slightly splayed pillars (lit / shade side), a kasagi lintel with upswept ends in
    two tones over a dark lintel, the nuki tie beam, a gakuzuka strut, black pillar feet, flat cast shadow.
    red = [shade, mid, lit]."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = 1 if sun == "left" else -1
    span = h * 0.78
    pw = max(2.5 * s, h * 0.075)
    if shadow is not None:
        _poly(dr, [(x - span / 2, base + s), (x + span / 2 + L * h * 0.5, base), (x + span / 2 + L * h * 0.55, base + h * 0.05),
                   (x - span / 2, base + h * 0.06)], shadow)
    for k, px in enumerate((x - span / 2, x + span / 2)):
        sp = (-1 if k == 0 else 1) * h * 0.03
        lit_face = (k == 0) == (L > 0)
        _poly(dr, [(px - pw / 2 + sp, base), (px - pw / 2, base - h * 0.86), (px + pw / 2, base - h * 0.86), (px + pw / 2 + sp, base)],
              red[1] if lit_face else red[0])
        _poly(dr, [(px - pw / 2 + sp, base), (px - pw / 2, base - h * 0.86), (px - pw / 2 + pw * 0.4, base - h * 0.86),
                   (px - pw / 2 + pw * 0.4 + sp, base)], red[2] if lit_face else red[1])
        dr.rectangle([px - pw * 0.6 + sp, base - h * 0.08, px + pw * 0.6 + sp, base], fill=(34, 30, 34))
    # nuki
    nb = max(2.5 * s, h * 0.06)
    dr.rectangle([x - span / 2 - h * 0.12, base - h * 0.70, x + span / 2 + h * 0.12, base - h * 0.70 + nb], fill=red[1])
    dr.rectangle([x - span / 2 - h * 0.12, base - h * 0.70 + nb * 0.6, x + span / 2 + h * 0.12, base - h * 0.70 + nb], fill=red[0])
    dr.rectangle([x - pw * 0.4, base - h * 0.86, x + pw * 0.4, base - h * 0.70], fill=red[0])
    # kasagi with upswept ends (two tones) over the dark shimaki
    ky = base - h * 0.86
    kh = max(3 * s, h * 0.08)
    ext = span / 2 + h * 0.24
    _poly(dr, [(x - ext, ky - kh * 1.9), (x - ext * 0.7, ky - kh * 0.9), (x, ky - kh * 0.75), (x + ext * 0.7, ky - kh * 0.9),
               (x + ext, ky - kh * 1.9), (x + ext * 0.92, ky), (x - ext * 0.92, ky)], (40, 34, 38))
    _poly(dr, [(x - ext * 0.9, ky + kh * 0.05), (x + ext * 0.9, ky + kh * 0.05), (x + ext * 0.86, ky + kh * 0.95),
               (x - ext * 0.86, ky + kh * 0.95)], red[1])
    _poly(dr, [(x - ext * 0.9, ky + kh * 0.05), (x + ext * 0.9, ky + kh * 0.05), (x + ext * 0.88, ky + kh * 0.45),
               (x - ext * 0.88, ky + kh * 0.45)], red[2])


def shrine(img, x, base, w, inks, red, sun="left", night=False):
    """A small Shinto hall (nagare style) in three-quarter view: raised on a stone base, vermilion posts and rails,
    white panels, a long sweeping grey-copper roof whose front plane runs down past the steps, chigi ridge
    crosses, a dark eave shadow. Returns []."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = 1 if sun == "left" else -1
    roof = inks["roof"]
    h = w * 0.55
    sb = h * 0.18                                         # stone base
    dr.rectangle([x - w * 0.5, base - sb, x + w * 0.5, base], fill=(150, 146, 140) if not night else (60, 62, 96))
    dr.rectangle([x - w * 0.5, base - sb, x + w * 0.5, base - sb + max(2 * s, sb * 0.3)], fill=(196, 192, 184) if not night else (84, 86, 124))
    dr.rectangle([x - w * 0.55, base - s, x + w * 0.62, base + 2.5 * s], fill=(40, 46, 50))
    yb = base - sb
    wt = yb - h * 0.55
    # walls: front white panels between vermilion posts, shaded end
    xe = x + L * w * 0.32
    dr.rectangle([x - w * 0.36, wt, x + w * 0.36, yb], fill=inks["wall"][2])
    _poly(dr, [(xe, wt), (xe + L * w * 0.12, wt - h * 0.05), (xe + L * w * 0.12, yb - h * 0.05), (xe, yb)], inks["wall"][1])
    pw = max(2.5 * s, w * 0.05)
    for f in (-0.36, -0.12, 0.12, 0.36):
        dr.rectangle([x + f * w - pw / 2, wt, x + f * w + pw / 2, yb], fill=red[1])
    dr.rectangle([x - w * 0.38, yb - h * 0.14, x + w * 0.38, yb - h * 0.14 + pw], fill=red[0])
    # roof: back plane short, front plane long and sweeping (curved by a 3-segment polygon)
    ry = wt - h * 0.42
    front = [(x - w * 0.52, ry + h * 0.06), (x + w * 0.56, ry), (x + w * 0.66, wt + h * 0.10), (x + w * 0.60, wt + h * 0.16),
             (x - w * 0.60, wt + h * 0.20), (x - w * 0.66, wt + h * 0.13)]
    _poly(dr, front, roof[1])
    # copper-plate / tile rows running down the sweep (2 app px, every ~4 app px), then the lit eave strip
    nrow = int(np.clip(w * 1.1 / (8 * s), 4, 14))
    for k in range(1, nrow):
        f = k / nrow
        xa = x - w * 0.52 + (w * 1.08) * f
        xb = x - w * 0.60 + (w * 1.20) * f
        dr.line([(xa, ry + h * 0.06 - h * 0.06 * f + 2 * s), (xb, wt + h * 0.17 - h * 0.04 * f)], fill=roof[0],
                width=max(2, int(round(2 * s))))
    _poly(dr, [(x - w * 0.60, wt + h * 0.20), (x + w * 0.60, wt + h * 0.16), (x + w * 0.62, wt + h * 0.08),
               (x - w * 0.62, wt + h * 0.12)], roof[2])
    _poly(dr, [(x - w * 0.52, ry + h * 0.06), (x + w * 0.56, ry), (x + w * 0.56, ry + h * 0.07), (x - w * 0.52, ry + h * 0.12)],
          mix(roof[0], (0, 0, 0), 0.3))
    for ex in (x - w * 0.52, x + w * 0.56):               # chigi crosses
        _poly(dr, [(ex - w * 0.08, ry - h * 0.22), (ex - w * 0.04, ry - h * 0.24), (ex + w * 0.02, ry + h * 0.04), (ex - w * 0.02, ry + h * 0.06)],
              roof[0])
        _poly(dr, [(ex + w * 0.08, ry - h * 0.22), (ex + w * 0.04, ry - h * 0.24), (ex - w * 0.02, ry + h * 0.04), (ex + w * 0.02, ry + h * 0.06)],
              roof[0])
    dr.rectangle([x - w * 0.36, wt, x + w * 0.36, wt + max(2.5 * s, h * 0.07)], fill=mix(inks["wall"][0], (30, 30, 60), 0.5))
    return []


def lantern(dr, x, base, h, ramp, s=1.0):
    """A stone lantern (toro): base, post, fire box with a dark opening, a cap with upturned corners, a knob."""
    w = h * 0.42
    dr.rectangle([x - w * 0.45, base - h * 0.10, x + w * 0.45, base], fill=ramp[1])
    dr.rectangle([x - w * 0.16, base - h * 0.48, x + w * 0.16, base - h * 0.10], fill=ramp[1])
    dr.rectangle([x - w * 0.16, base - h * 0.48, x - w * 0.02, base - h * 0.10], fill=ramp[2])
    dr.rectangle([x - w * 0.36, base - h * 0.72, x + w * 0.36, base - h * 0.48], fill=ramp[1])
    dr.rectangle([x - w * 0.14, base - h * 0.68, x + w * 0.14, base - h * 0.52], fill=ramp[0])
    _poly(dr, [(x - w * 0.6, base - h * 0.70), (x - w * 0.5, base - h * 0.80), (x, base - h * 0.90), (x + w * 0.5, base - h * 0.80),
               (x + w * 0.6, base - h * 0.70)], ramp[2])
    dr.ellipse([x - w * 0.12, base - h * 1.0, x + w * 0.12, base - h * 0.86], fill=ramp[1])


def dab_field(img, mask, dist, nl, ppr, ramp, sun="left", seed=5, tree_m=14.0, min_h=5.0, max_h=24.0,
              fade_km=(1.0, 9.0), haze=None, kind="round", density=1.0, rows=None, run=None, shade_lobe=True):
    """Berann/Hatsusaburo forest: on a mask already holding the shadow ink, small tree marks laid along contour
    rows (rows: canvas array of a contour coordinate, e.g. DEM height or distance; None = screen rows), sized by
    distance, LIT where the surface faces the sun (nl > 0.3), mid where 0-0.3, thinned on shade slopes so the
    shadow ink dominates there. kind 'round' = broadleaf dab (2-3 lobes), 'spire' = conifer.
    ramp = [shadow, mid, lit]."""
    H, W = mask.shape
    s = grain.scale_of(img)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    L = 1 if sun == "left" else -1
    d = np.nan_to_num(dist, nan=1e9)
    hpx = np.clip(tree_m * ppr / np.maximum(d, 1.0), min_h * s, max_h * s)
    ys, xs = np.nonzero(mask)
    if not len(ys):
        return img
    y = int(ys.min())
    ymax = int(ys.max())
    marks = []
    cols = np.nonzero(mask.any(axis=0))[0]
    while y <= ymax:
        row = cols if rows is not None else np.nonzero(mask[y])[0]
        if len(row):
            hrow = float(np.median(hpx[y, row]))
            step = hrow * 0.62
            x = row[0] + rng.uniform(0, step)
            run_left = 0
            run_lit = 0.0
            while x <= row[-1]:
                xi = int(x)
                yy = y
                if rows is not None:                 # follow the contour: shift the mark to the row's iso-line
                    yy = int(y + rows[y, xi])
                if run is not None:                  # stands: runs of overlapping crowns along the row, gaps between
                    if run_left <= 0:
                        if 0 <= yy < H and mask[yy, xi]:
                            n_ = nl[yy, xi]
                            keep = 0.75 if n_ > 0.3 else (0.6 if n_ > 0.0 else 0.3)
                            if rng.random() < keep * density:
                                run_left = int(rng.integers(run[0], run[1] + 1))
                                run_lit = n_
                        if run_left <= 0:
                            x += step * rng.uniform(1.0, 2.2)
                            continue
                    if 0 <= yy < H and mask[yy, xi]:
                        marks.append((x, yy + rng.normal(0, hrow * 0.06), hpx[yy, xi], run_lit, y))
                    run_left -= 1
                    x += step * rng.uniform(0.45, 0.6)
                    continue
                if 0 <= yy < H and mask[yy, xi]:
                    n_ = nl[yy, xi]
                    keep = 0.68 if n_ > 0.3 else (0.55 if n_ > 0.0 else 0.34)
                    if rng.random() < keep * density:
                        marks.append((x + rng.normal(0, step * 0.15), yy, hpx[yy, xi], n_, y))
                x += step * rng.uniform(0.75, 1.3)
            y += max(int(2 * s), int(hrow * 0.45))
        else:
            y += int(2 * s)
    if run is not None:                              # stands: per row, all shade lobes, then bodies, then lit caps,
        groups = {}                                  # so a run merges into one scalloped strip (no dot carpet)
        for m_ in marks:
            groups.setdefault(m_[4], []).append(m_)
        for key in sorted(groups):
            g = groups[key]
            spec = []
            for (x, y, h, n_, _) in g:
                dk = d[int(np.clip(y, 0, H - 1)), int(np.clip(x, 0, W - 1))]
                far = float(np.clip((dk / 1000.0 - fade_km[0]) / (fade_km[1] - fade_km[0]), 0, 1))
                far = round(far * 2) / 2                     # three depth bands (notes 4.15: tones 4 -> 3 -> 2)
                top = mix(ramp[2] if n_ > 0.3 else ramp[1], ramp[1], far * 0.5)
                mid = mix(ramp[1], ramp[0], 0.15 + far * 0.3) if n_ > 0.0 else mix(ramp[1], ramp[0], 0.5)
                if haze is not None:
                    top, mid = mix(top, haze, far * 0.3), mix(mid, haze, far * 0.3)
                r = max(2.0 * s, h * rng.uniform(0.8, 1.2) * 0.42)
                spec.append((x, y, r, top, mid, n_))
            for (x, y, r, top, mid, n_) in spec:
                if shade_lobe:
                    dr.ellipse([x - r * 1.1 + L * r * 0.3, y - r * 0.5, x + r * 1.1 + L * r * 0.3, y + r * 0.8], fill=ramp[0])
            for (x, y, r, top, mid, n_) in spec:
                dr.ellipse([x - r * 1.15, y - r * 1.0, x + r * 1.15, y + r * 0.45], fill=mid if (shade_lobe or n_ <= 0.3) else top)
            for (x, y, r, top, mid, n_) in spec:
                if shade_lobe and n_ > 0.0 and r >= 3.2 * s:   # caps overlap along the run into one lit edge
                    dr.ellipse([x - r * 1.15 - L * r * 0.2, y - r * 1.15, x + r * 0.7 - L * r * 0.2, y - r * 0.2], fill=top)
        return img
    for (x, y, h, n_, _) in marks:
        dk = d[int(y), int(np.clip(x, 0, W - 1))]
        far = float(np.clip((dk / 1000.0 - fade_km[0]) / (fade_km[1] - fade_km[0]), 0, 1))
        top = ramp[2] if n_ > 0.3 else ramp[1]
        top = mix(top, ramp[1], far * 0.5)
        mid = mix(ramp[1], ramp[0], 0.25 + far * 0.3)
        if haze is not None:
            top, mid = mix(top, haze, far * 0.3), mix(mid, haze, far * 0.3)
        hh = h * rng.uniform(0.8, 1.2)
        if kind == "spire":
            spire(dr, x, y + hh * 0.3, hh, ramp[0], mid, top if far < 0.85 else None, L, s)
            continue
        r = max(1.6 * s, hh * 0.42)
        # 2-3 lobes: a shade lobe low on the shade side, a body, a lit cap on the sun side
        dr.ellipse([x - r * 1.05 + L * r * 0.35, y - r * 0.55, x + r * 1.05 + L * r * 0.35, y + r * 0.75], fill=ramp[0])
        dr.ellipse([x - r, y - r * 1.0, x + r, y + r * 0.45], fill=mid)
        if hh > 4 * s:
            dr.ellipse([x - r * 0.85 - L * r * 0.2, y - r * 1.15, x + r * 0.35 - L * r * 0.2, y - r * 0.15], fill=top)
    return img
