"""Extras several peaks need: prayer-flag strings, cloud banks, stone fields."""
import math
import numpy as np
from .canvas import W, H, put, rng
from .sky import cloud_sprite


def flag_string(img, P, a, b, sag, flags, line='trail', every=2, fi=0, flutter=True, size=1):
    """A prayer-flag string tied between anchors a=(x, y) and b=(x, y) (draw the poles/cairn yourself: every
    string must be tied to something). Catenary-like sag `sag` px at the middle. Flags are 1 px wide, 2 px
    tall, hung every `every` px below the line, cycling the colour names in `flags` (e.g. ['flagb', 'flagw',
    'flagr', 'flagg', 'flagy']). With flutter, every third flag lifts 1 px on a 4-frame cycle (periodic for
    loops whose length is a multiple of 8 frames). Returns the line points.

    size=2 is for near strings (a crest 5-20 m from the camera): 2x2 flags hung every max(every, 3) px, and
    flutter cycles each flag through three poses (2x2 hanging, 2x1 blown flat, 1x2 edge-on), periodic in 8
    frames. size=1 (default) is the original far string, unchanged."""
    if size >= 2:
        from .features import _flag_string_near
        return _flag_string_near(img, P, a, b, sag, flags, line, max(every, 3), fi, flutter)
    (ax, ay), (bx, by) = a, b
    n = max(1, int(abs(bx - ax)))
    pts = []
    for i in range(n + 1):
        t = i / n
        x = ax + (bx - ax) * t
        y = ay + (by - ay) * t + sag * 4 * t * (1 - t)
        pts.append((int(round(x)), int(round(y))))
    for (x, y) in pts:
        put(img, x, y, P(line))
    k = 0
    for i in range(1, len(pts) - 1, every):
        x, y = pts[i]
        c = P(flags[k % len(flags)])
        lift = 1 if (flutter and k % 3 == 0 and ((fi // 2 + k) % 4) < 2) else 0
        put(img, x, y + 1 - lift, c)
        put(img, x, y + 2 - lift, c)
        k += 1
    return pts


def cloud_bank(P, seed, w, h, gaps=1, ramp='cloud'):
    """A wide cloud bank (e.g. Kilimanjaro's forest-belt cloud): overlapping cell cumulus of varied size,
    with `gaps` breaks where what is behind shows through. Returns one sprite (-1 = transparent)."""
    r = rng(seed)
    spr = np.full((h, w), -1, dtype=np.int16)
    cuts = sorted(int(w * (0.15 + 0.7 * r.random())) for _ in range(gaps))
    x = 0
    while x < w - 8:
        cw = int(min(w - x, 18 + r.random() * 36))
        if cuts and x + cw * 0.6 >= cuts[0]:
            x = max(x, cuts.pop(0)) + 6 + int(r.random() * 8)       # a real break in the bank
            continue
        ch = int(h * (0.45 + r.random() * 0.55))
        s = cloud_sprite(P, r, cw, ch, ramp=ramp)
        y0 = h - ch
        m = s >= 0
        sub = spr[y0:h, x:x + cw]
        # later (front) pieces overwrite only where they are not the shaded base, so lumps overlap
        sub[m] = s[m]
        x += int(cw * (0.55 + r.random() * 0.25))
    return spr


def stone_field(img, P, y0, y1, ramp='rock', seed=7, density=0.5, min_r=2, max_r=12):
    """Boulders and gravel between rows y0..y1, sizes growing toward the viewer (bottom), strongly varied,
    never a tiled pavement: each stone a flat polygon with a lit top-left facet, a body and a shade foot."""
    r = rng(seed)
    rp = P.ramp(ramp)
    stones = []
    y = y0
    while y < y1:
        f = (y - y0) / max(1, y1 - y0)
        rr = min_r + (max_r - min_r) * f ** 1.5 * (0.4 + r.random() * 0.9)
        x = r.random() * W
        stones.append((x, y, rr * (1.0 + r.random() * 0.6), rr * (0.7 + r.random() * 0.35), r.random()))
        y += max(0.25, (1 - density) * rr * 0.2 + r.random() * 0.5)
    stones.sort(key=lambda s: s[1])
    for (cx, cy, rx, ry, sd) in stones:
        e = 1.3 + sd * 0.8                                    # superellipse: rounded to blocky
        for yy in range(int(cy - ry), int(cy + ry * 0.6) + 1):
            for xx in range(int(cx - rx), int(cx + rx) + 1):
                nx, ny = (xx + 0.5 - cx) / rx, (yy + 0.5 - cy) / ry
                if abs(nx) ** e + abs(ny) ** e > 1 or ny > 0.6:
                    continue
                k = 0 if (nx * 0.6 + ny) < -0.5 else 1 if ny < 0.25 else 2
                put(img, xx, yy, rp[min(len(rp) - 1, k)])
