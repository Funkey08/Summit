"""Culture landmarks added in cycle 3 (STYLE.md sec. 4.3: one hero landmark per scene). Re-exported by kit.

All drawn in the style's planes: a lit face toward `sun`, a shade face away, roof planes in 2-3 values of the
roof ramp, a dark foot seat; no outlines; every part >= grain.MIN_SHAPE app px. `inks` = palettes.culture_inks.
Coordinates in canvas px, feet at `base`.
"""
import numpy as np
from PIL import ImageDraw

from . import grain


def _poly(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


def _seat(dr, x0, x1, base, col, s):
    dr.rectangle([x0, base - max(s * 0.8, 1), x1, base + max(s * 0.6, 1)], fill=tuple(int(c * 0.6) for c in col))


def meru(img, x, base, w, tiers, inks, sun="left"):
    """Balinese meru (ported from mount_batur.py): brick/paras plinth, slim wooden body, `tiers` (odd: 3-11)
    black ijuk thatch roofs shrinking upward, each with a lit and a shade plane, a gold finial. x = centre."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    wall, roof, wood = inks["wall"], inks["roof"], inks["wood"]
    x0 = x - w / 2
    ph = w * 0.55
    dr.rectangle([x0, base - ph, x0 + w, base], fill=wall[1])
    dr.rectangle([x0 + (w * 0.65 if L else 0), base - ph, x0 + (w if L else w * 0.35), base], fill=wall[0])
    dr.rectangle([x0 - w * 0.05, base - ph - 2 * s, x0 + w * 1.05, base - ph], fill=wall[2])
    y = base - ph
    body = w * 0.36
    dr.rectangle([x - body / 2, y - w * 0.28, x + body / 2, y], fill=wood[0])
    y -= w * 0.28
    for k in range(tiers):
        rw = w * (1.25 - 0.9 * k / max(1, tiers))
        rh = max(grain.MIN_SHAPE * s, w * 0.16 * (1 - 0.3 * k / max(1, tiers)))
        _poly(dr, [(x - rw / 2, y), (x + rw / 2, y), (x + rw * 0.32, y - rh), (x - rw * 0.32, y - rh)], roof[1])
        if L:
            _poly(dr, [(x + rw * 0.05, y - rh), (x + rw * 0.32, y - rh), (x + rw / 2, y), (x + rw * 0.12, y)], roof[0])
            _poly(dr, [(x - rw / 2, y), (x - rw * 0.32, y - rh), (x - rw * 0.2, y - rh), (x - rw * 0.3, y)], roof[2])
        else:
            _poly(dr, [(x - rw * 0.05, y - rh), (x - rw * 0.32, y - rh), (x - rw / 2, y), (x - rw * 0.12, y)], roof[0])
            _poly(dr, [(x + rw / 2, y), (x + rw * 0.32, y - rh), (x + rw * 0.2, y - rh), (x + rw * 0.3, y)], roof[2])
        y -= rh
        if k < tiers - 1:
            gap = max(grain.MIN_GAP * s, w * 0.06)
            dr.rectangle([x - body * 0.3, y - gap, x + body * 0.3, y], fill=wood[0])
            y -= gap
    dr.rectangle([x - 1.5 * s, y - w * 0.22, x + 1.5 * s, y], fill=inks["accent"])
    _seat(dr, x0, x0 + w, base, wall[0], s)


def candi_bentar(img, x, base, w, h, inks, sun="left"):
    """Balinese split gate (ported from mount_batur.py): two mirrored stepped towers, inner faces sheer, a gap
    between; a pale paras cornice on each step, shade on the side away from the sun. x = left edge."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    wall = inks["wall"]
    half = w * 0.38
    gap = w - 2 * half
    for side in (0, 1):
        x0 = x if side == 0 else x + half + gap
        inner = x0 + half if side == 0 else x0
        outer = x0 if side == 0 else x0 + half
        for k in range(5):
            y1 = base - h * k / 5
            y0 = base - h * (k + 1) / 5
            inset = half * 0.14 * k
            a = min(outer + (inset if side == 0 else -inset), inner)
            b = max(outer + (inset if side == 0 else -inset), inner)
            dr.rectangle([a, y0, b, y1], fill=inks["roof"][1] if "brick" not in inks else inks["brick"][1])
            dr.rectangle([a - (2 * s if side == 0 else 0), y0, b + (0 if side == 0 else 2 * s), y0 + 3 * s], fill=wall[2])
            sh_w = (b - a) * 0.3
            if sun == "left":
                dr.rectangle([b - sh_w, y0 + 3 * s, b, y1], fill=wall[0])
            else:
                dr.rectangle([a, y0 + 3 * s, a + sh_w, y1], fill=wall[0])
    _seat(dr, x, x + w, base, wall[0], s)


def twin_church(img, x, base, h, inks, sun="left", night=False, dome=True):
    """Mexican / Andean colonial church: a gabled nave front between TWO bell towers (each: plain shaft, an open
    belfry with an arched opening, a small dome or pyramid cap and a cross), optional tiled crossing dome behind.
    x = centre of the facade, h = tower height to the cross. Returns lit rects (belfries at night)."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    wall, roof = inks["wall"], inks["roof"]
    fw = h * 0.42                                   # facade width between the towers
    tw = h * 0.16
    nh = h * 0.42
    if dome:                                        # crossing dome behind the facade
        r = fw * 0.32
        dr.pieslice([x - r, base - nh - r * 1.1, x + r, base - nh + r * 0.9], 180, 360, fill=roof[1])
        dr.pieslice([x - r, base - nh - r * 1.1, x + r, base - nh + r * 0.9], 180, 270 if L else 360,
                    fill=roof[2] if L else roof[1])
    dr.rectangle([x - fw / 2, base - nh, x + fw / 2, base], fill=wall[2] if L else wall[1])
    _poly(dr, [(x - fw / 2, base - nh), (x, base - nh - fw * 0.28), (x + fw / 2, base - nh)], wall[2] if L else wall[1])
    dw = max(grain.WINDOW * s * 1.5, fw * 0.22)
    dr.rectangle([x - dw / 2, base - nh * 0.55, x + dw / 2, base], fill=inks["opening"])
    dr.pieslice([x - dw / 2, base - nh * 0.55 - dw / 2, x + dw / 2, base - nh * 0.55 + dw / 2], 180, 360,
                fill=inks["opening"])
    out = []
    for side in (-1, 1):
        cx = x + side * (fw / 2 + tw / 2)
        lit_face = (side < 0) == L
        dr.rectangle([cx - tw / 2, base - h * 0.78, cx + tw / 2, base], fill=wall[2] if lit_face else wall[1])
        dr.rectangle([cx + (0 if L else -tw / 2), base - h * 0.78, cx + (tw / 2 if L else 0), base], fill=wall[0]
                     if not lit_face else wall[1])
        dr.rectangle([cx - tw * 0.62, base - h * 0.60, cx + tw * 0.62, base - h * 0.57], fill=wall[2])   # cornice
        bw = max(grain.WINDOW * s, tw * 0.36)
        by = base - h * 0.70
        on = night
        col = (255, 210, 132) if on else inks["opening"]
        dr.rectangle([cx - bw / 2, by, cx + bw / 2, by + bw * 1.6], fill=col)
        dr.pieslice([cx - bw / 2, by - bw / 2, cx + bw / 2, by + bw / 2], 180, 360, fill=col)
        if on:
            out.append([cx - bw / 2, by, cx + bw / 2, by + bw * 1.6])
        dr.pieslice([cx - tw * 0.5, base - h * 0.78 - tw * 0.5, cx + tw * 0.5, base - h * 0.78 + tw * 0.5], 180, 360,
                    fill=roof[2] if lit_face else roof[1])
        cw = max(grain.MIN_STROKE * s * 0.5, s)
        dr.rectangle([cx - cw, base - h, cx + cw, base - h * 0.78 - tw * 0.4], fill=inks["trim"])
        dr.rectangle([cx - cw * 3, base - h * 0.95, cx + cw * 3, base - h * 0.95 + cw * 2], fill=inks["trim"])
    _seat(dr, x - fw / 2 - tw, x + fw / 2 + tw, base, wall[0], s)
    return out


def kasbah(img, x, base, w, inks, sun="left", night=False, lit=0.7, seed=3):
    """Berber kasbah / tighremt (High Atlas): a pise block with four corner towers tapering upward, each crowned
    with stepped merlons, small high windows, lit face toward the sun. x = centre, w = total width."""
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    wall = inks["wall"]
    h = w * 0.62
    tw = w * 0.22
    x0, x1 = x - w / 2, x + w / 2
    dr.rectangle([x0 + tw * 0.6, base - h * 0.78, x1 - tw * 0.6, base], fill=wall[1])
    out = []
    for side in (-1, 1):
        cx = x + side * (w / 2 - tw / 2)
        lit_face = (side < 0) == L
        taper = tw * 0.1
        _poly(dr, [(cx - tw / 2, base), (cx + tw / 2, base), (cx + tw / 2 - taper, base - h), (cx - tw / 2 + taper, base - h)],
              wall[2] if lit_face else wall[0])
        mw = max(grain.MIN_SHAPE * s, tw * 0.22)
        for mx in np.arange(cx - tw / 2 + taper, cx + tw / 2 - taper - mw * 0.5, mw * 2):
            dr.rectangle([mx, base - h - mw, mx + mw, base - h], fill=wall[2] if lit_face else wall[0])
        for k in (0.35, 0.65):                      # small high windows
            ww = max(grain.WINDOW * s, tw * 0.14)
            on = night and rng.random() < lit
            r = [cx - ww / 2, base - h * k - ww, cx + ww / 2, base - h * k + ww * 0.4]
            dr.rectangle(r, fill=(255, 210, 132) if on else inks["opening"])
            if on:
                out.append(r)
    # decorated band (the carved pise frieze) across the central block
    dr.rectangle([x0 + tw, base - h * 0.62, x1 - tw, base - h * 0.62 + max(2 * s, h * 0.04)], fill=wall[0])
    dw = max(grain.WINDOW * s * 1.5, w * 0.08)
    dr.rectangle([x - dw / 2, base - h * 0.32, x + dw / 2, base], fill=inks["opening"])
    _seat(dr, x0, x1, base, wall[0], s)
    return out


def torii(img, x, base, h, inks, sun="left"):
    """Japanese torii (vermilion, Shinto shrine gate): two posts, a black-capped upswept kasagi, the nuki tie."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    red = inks["accent"]
    dark = tuple(int(c * 0.55) for c in red)
    pw = max(grain.MIN_STROKE * s, h * 0.07)
    span = h * 0.9
    for side in (-1, 1):
        px_ = x + side * span / 2
        dr.rectangle([px_ - pw / 2, base - h * 0.86, px_ + pw / 2, base], fill=red if side < 0 else dark)
    dr.rectangle([x - span / 2 - pw, base - h * 0.70, x + span / 2 + pw, base - h * 0.70 + pw * 0.8], fill=red)
    ky = base - h * 0.86
    _poly(dr, [(x - span / 2 - h * 0.18, ky - h * 0.08), (x, ky - h * 0.02), (x + span / 2 + h * 0.18, ky - h * 0.08),
               (x + span / 2 + h * 0.14, ky + pw * 0.4), (x - span / 2 - h * 0.14, ky + pw * 0.4)], red)
    _poly(dr, [(x - span / 2 - h * 0.18, ky - h * 0.08 - pw * 0.6), (x, ky - h * 0.02 - pw * 0.6),
               (x + span / 2 + h * 0.18, ky - h * 0.08 - pw * 0.6), (x + span / 2 + h * 0.18, ky - h * 0.08),
               (x, ky - h * 0.02), (x - span / 2 - h * 0.18, ky - h * 0.08)], inks["trim"])


def pagoda(img, x, base, w, tiers, inks, sun="left", night=False):
    """Japanese five-storey pagoda (Chureito, above Fujiyoshida): vermilion body storeys shrinking upward, each
    under a broad dark roof with upswept corners (lit and shade planes), a sorin spire with rings. x = centre."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    red = inks["accent"]
    redd = tuple(int(c * 0.62) for c in red)
    roof = inks["roof"]
    y = base
    out = []
    for k in range(tiers):
        f = 1 - 0.11 * k
        bw, bh = w * 0.52 * f, w * 0.30
        dr.rectangle([x - bw / 2, y - bh, x + bw / 2, y], fill=red)
        dr.rectangle([x + (bw * 0.1 if L else -bw / 2), y - bh, x + (bw / 2 if L else -bw * 0.1), y], fill=redd)
        if night and k in (0, 2):                        # lanterns on two storeys only (a stack read as beads)
            ww = max(grain.WINDOW * s, bw * 0.16)
            r = [x - ww, y - bh * 0.7, x + ww * 0.2, y - bh * 0.25]
            dr.rectangle(r, fill=(255, 196, 120))
            out.append(r)
        y -= bh
        rw = w * f
        rh = max(grain.MIN_SHAPE * s, w * 0.13)
        up = max(grain.MIN_SHAPE * s * 0.8, w * 0.05)
        _poly(dr, [(x - rw / 2, y + rh * 0.1 - up), (x - rw * 0.40, y + rh * 0.35), (x + rw * 0.40, y + rh * 0.35),
                   (x + rw / 2, y + rh * 0.1 - up), (x + rw * 0.28, y - rh * 0.55), (x - rw * 0.28, y - rh * 0.55)],
              roof[1])
        if L:
            _poly(dr, [(x + rw * 0.05, y - rh * 0.55), (x + rw * 0.28, y - rh * 0.55), (x + rw / 2, y + rh * 0.1 - up),
                       (x + rw * 0.40, y + rh * 0.35), (x + rw * 0.1, y + rh * 0.35)], roof[0])
        else:
            _poly(dr, [(x - rw * 0.05, y - rh * 0.55), (x - rw * 0.28, y - rh * 0.55), (x - rw / 2, y + rh * 0.1 - up),
                       (x - rw * 0.40, y + rh * 0.35), (x - rw * 0.1, y + rh * 0.35)], roof[0])
        y -= rh * 0.55
    sw = max(grain.MIN_STROKE * s * 0.5, s)
    dr.rectangle([x - sw, y - w * 0.55, x + sw, y], fill=roof[0])
    for k in range(4):
        yy = y - w * (0.12 + 0.09 * k)
        dr.rectangle([x - sw * 2.2, yy, x + sw * 2.2, yy + max(s, sw)], fill=inks["trim"])
    _seat(dr, x - w * 0.3, x + w * 0.3, base, redd, s)
    return out
