"""Detail kit A, cycle 5: calm fine detail on the hero mountain, drawn from the DEM the way Berann paints rock.

The auditor (audit-c4): on every mountain the peak was flat planes, coarser than the foreground. Berann's relief
panoramas (details-terrain notes sec. 4 rule 7; NPS North Cascades / Denali) put the finest drawing on the peak:
rib crests catch ONE lit step, gullies and turned-away planes take ONE shade step, rock carries sparse lit strata
along the real contours, snow gets one cool shade step in its hollows. Low contrast, sparse, never ruled.

Every mark here is a step to a NEIGHBOURING tone of the poster's own ramp (the label's lit/mid/shade ink of the same
material and haze step), so no new inks appear and the screen-print look holds. Marks come from the DEM itself:
  ribs / gullies  high-pass of the sun-facing term (DEM normal . sun) at ~8 app px: convex sun-catching crests
                  vs hollows, smoothed, opened (no hairlines) and size-filtered (no specks)
  strata          contours of the true elevation at a screen stride, broken into runs by a smooth 2-D field and
                  kept only where the rock faces the light (lit strata), the seam one tone darker
Only pixels still showing their label's own ink are touched (motifs, clouds and trees painted earlier stay).
"""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

import terrain as T


def _palette(a, lab, labels):
    """label -> its dominant RGB in the image (the posterizer's ink), for the given labels."""
    pal = {}
    for L in labels:
        m = lab == L
        n = int(m.sum())
        if n < 40:
            continue
        px = a[m]
        if n > 20000:
            px = px[:: n // 20000]
        k = (px[:, 0].astype(np.int64) << 16) | (px[:, 1].astype(np.int64) << 8) | px[:, 2]
        u, c = np.unique(k, return_counts=True)
        v = int(u[np.argmax(c)])
        pal[int(L)] = (v >> 16 & 255, v >> 8 & 255, v & 255)
    return pal


def _clean(m, s, min_app=40, open_app=2):
    k = max(2, int(round(open_app * s)))
    m = ndi.binary_opening(m, np.ones((k, k), bool))
    lb, n = ndi.label(m)
    if n:
        sz = ndi.sum(np.ones_like(lb), lb, np.arange(1, n + 1))
        m = np.isin(lb, np.nonzero(sz >= min_app * s * s)[0] + 1)
    return m


def unify_haze(img, lab, sel, log=None, mats=(T.ROCK,), ref=None):
    """Land pixels of `mats` in `sel` take the colour of the region's dominant (tone, haze) label of the same
    material: a near crag cut by a band border (a ray-cast distance/normal jump where the near DEM was pressed flat)
    reads as a pale see-through box otherwise."""
    W, H = img.size
    terr = (lab > 0) & (lab < T.SKY0) & (lab != T.WATER_L)
    li = lab.astype(np.int32) - 1
    mat = np.where(terr, li // (3 * T.NH), -1)
    sel = sel & terr & np.isin(mat, mats)
    if sel.sum() < 100:
        return img
    a = np.array(img.convert("RGB"))
    pal = _palette(a, lab, np.unique(lab[terr]))
    n = 0
    for mi in mats:
        ms = sel & (mat == mi)
        if ms.sum() < 100:
            continue
        L0 = int(np.bincount(lab[ms if ref is None else (ref & terr & (mat == mi))].astype(np.int64)).argmax())
        if L0 not in pal:
            continue
        for L in np.unique(lab[ms]):
            L = int(L)
            if L == L0 or L not in pal:
                continue
            m = ms & (lab == L) & np.all(a == np.array(pal[L], np.uint8)[None, None, :], axis=2)
            a[m] = pal[L0]
            n += int(m.sum())
    if log:
        log(f"    hero_detail unify: {n} px")
    return Image.fromarray(a)


def _unused_unify_haze(img, lab, sel, log=None):
    """Land pixels in `sel` take the colour of their (material, tone) at the region's dominant haze step: a near
    crag cut by a haze-band border (a ray-cast distance jump) reads as a pale see-through box otherwise."""
    W, H = img.size
    terr = (lab > 0) & (lab < T.SKY0) & (lab != T.WATER_L)
    sel = sel & terr
    if sel.sum() < 100:
        return img
    a = np.array(img.convert("RGB"))
    li = lab.astype(np.int32) - 1
    hz = li % T.NH
    h0 = int(np.bincount(hz[sel], minlength=T.NH).argmax())
    labs = np.unique(lab[sel])
    pal = _palette(a, lab, np.unique(lab[terr]))
    n = 0
    for L in labs:
        L = int(L)
        if (L - 1) % T.NH == h0 or L not in pal:
            continue
        L2 = L - ((L - 1) % T.NH) + h0
        if L2 not in pal:
            continue
        m = sel & (lab == L) & np.all(a == np.array(pal[L], np.uint8)[None, None, :], axis=2)
        a[m] = pal[L2]
        n += int(m.sum())
    if log:
        log(f"    unify_haze: {n} px to haze step {h0}")
    return Image.fromarray(a)


def hero_detail(img, sc, lab, style, box=None, mats=(T.SNOW, T.ROCK), dmin=0.0, rib_q=(13.0, 86.0),
                sigma_app=5.5, strata=True, stride_app=(9.0, 6.0), strata_keep=0.42, snow_lit=False, seed=5,
                min_app=40, log=None, extra=None, dip=0.0):
    """box = (x0, y0, x1, y1) as fractions of the frame (the hero mountain). rib_q = (gully, rib) percentiles of the
    high-pass inside the hero. stride_app = strata stride near/far in app px. extra: list of extra materials that
    take ribs/gullies only (e.g. Fuji's scree cone, Kibo's moorland)."""
    W, H = img.size
    if sc.dist.shape != (H, W) or lab.shape != (H, W):
        return img
    s = W / 1280.0
    terr = (lab > 0) & (lab < T.SKY0) & (lab != T.WATER_L)
    li = lab.astype(np.int32) - 1
    mat = np.where(terr, li // (3 * T.NH), -1)
    tone = np.where(terr, (li // T.NH) % 3, -1)
    hz = np.where(terr, li % T.NH, -1)
    d = np.nan_to_num(sc.dist, nan=1e9)
    allm = tuple(mats) + tuple(extra or ())
    hero = terr & np.isin(mat, allm) & (d > dmin)
    if box is not None:
        bx = np.zeros((H, W), bool)
        bx[int(box[1] * H):int(box[3] * H), int(box[0] * W):int(box[2] * W)] = True
        hero &= bx
    if hero.sum() < 500:
        return img
    a = np.array(img.convert("RGB"))
    labs = np.unique(lab[terr & np.isin(mat, allm)])
    pal = _palette(a, lab, labs)
    # only pixels still in their label's own ink
    own = np.zeros((H, W), bool)
    for L, c in pal.items():
        m = (lab == L) & hero
        own[m] = np.all(a[m] == np.array(c, np.uint8)[None, :], axis=1)
    hero &= own
    lam = np.nan_to_num(T.light(sc, style["sun_az"], style["sun_alt"]))
    lam_s = ndi.gaussian_filter(lam, 1.2 * s)
    hp = lam_s - ndi.gaussian_filter(lam, sigma_app * s)
    # thresholds per (material, tone) face, so the flat shade face gets lit ribs and the flat snowfield gets its
    # hollows, not only the faces where the light term already varies most
    rib = np.zeros((H, W), bool)
    gul = np.zeros((H, W), bool)
    grp = np.where(hero, mat * 3 + tone, -1)
    for g in np.unique(grp[hero]):
        gm = grp == g
        if gm.sum() < 2000:
            continue
        qg, qr = np.percentile(hp[gm], rib_q)
        rib |= gm & (hp > qr)
        gul |= gm & (hp < qg)
    rib = _clean(rib, s, min_app)
    gul = _clean(gul & ~rib, s, min_app)
    night = style.get("tod") == "night" or "moon_xy" in style
    if night:          # night: fewer, larger ribs and gullies only (calm moonlit planes, no speck rise)
        strata, min_app = False, int(min_app * 2)
        rib = _clean(rib, s, min_app)
        gul = _clean(gul, s, min_app)
    up = np.zeros((H, W), bool)        # pixels to take one lighter tone
    dn = np.zeros((H, W), bool)        # pixels to take one darker tone
    is_snow = mat == T.SNOW
    up |= rib & (~is_snow | snow_lit)
    dn |= gul
    n_strata = 0
    if strata:
        rock = hero & (mat == T.ROCK) & ~up & ~dn
        if rock.sum() > 400:
            rng = np.random.default_rng(seed)
            ppr = sc.ppy * 180.0 / np.pi
            dr_ = d[rock]
            d0, d1 = np.percentile(dr_, [5, 95])
            t = np.clip((d - d0) / max(d1 - d0, 1.0), 0, 1)
            stride = (stride_app[0] * (1 - t) + stride_app[1] * t) * s
            sp_m = ndi.uniform_filter(np.where(rock, stride * d / ppr, np.median(stride[rock] * dr_ / ppr)), 31)
            e = ndi.gaussian_filter(np.nan_to_num(sc.h, nan=0.0), 1.5 * s)
            yy, xx = np.mgrid[0:H, 0:W]
            ph = rng.uniform(0, 6.28, 4)
            u = e / np.maximum(sp_m, 0.5)
            if dip:          # ledges dip across the face (fraction of a stride per stride of x)
                u = u + dip * xx / np.maximum(stride, 1.0)
            u = u + 0.18 * np.sin(2 * np.pi * u / 3.3 + ph[0])          # spacing swells and pinches
            fr = u - np.floor(u)
            band = np.floor(u).astype(np.int64)
            runl = (14 + 30 * ((band * 2654435761) % 1000 / 1000.0)) * s
            seg = 0.6 * np.sin(xx / runl + band * 1.7 + ph[1]) + 0.4 * np.sin(xx / (9 * s) + yy / (23 * s) + ph[2])
            on = seg > (1 - 2 * strata_keep)
            # lit faces: a seam one tone darker; the shade face: a lit ledge lip one tone lighter (Berann's lit strata)
            seam = _clean(rock & on & (tone >= 1) & (fr < 0.30), s, min_app=max(16, min_app // 2))
            lip = _clean(rock & on & (tone == 0) & (fr < 0.30), s, min_app=max(16, min_app // 2))
            dn |= seam
            up |= lip
            n_strata = int(seam.sum() + lip.sum())
    out = a.copy()
    key = np.where(terr, mat * 3 * T.NH + hz, -1)
    changed = 0
    for step, m in ((+1, up), (-1, dn)):
        if not m.any():
            continue
        ls = np.unique(lab[m])
        for L in ls:
            L = int(L)
            mi, ti, hi = (L - 1) // (3 * T.NH), ((L - 1) // T.NH) % 3, (L - 1) % T.NH
            t2 = ti + step
            if t2 < 0 or t2 > 2:
                continue
            c = None
            for h2 in [hi] + [h for h in range(T.NH) if h != hi]:     # same haze step first
                L2 = 1 + (mi * 3 + t2) * T.NH + h2
                if L2 in pal:
                    c = pal[L2]
                    break
            if c is None:
                continue
            mm = _clean(m & (lab == L), s, min_app=max(16, min_app // 2))   # no slivers at label borders
            out[mm] = c
            changed += int(mm.sum())
    if log:
        log(f"    hero_detail: hero {int(hero.sum())} px, ribs {int(up.sum())}, gullies/seams {int(dn.sum())} "
            f"(strata {n_strata}), changed {changed} ({changed / max(hero.sum(), 1):.2f})")
    return Image.fromarray(out)
