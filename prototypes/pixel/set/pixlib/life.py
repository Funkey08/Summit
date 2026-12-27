"""Life: trees by species, houses with eaves grown in clusters, birds, headlamps.

Scale per distance (see STYLE.md): pass sizes in art pixels computed from the metre scale of that
distance; never mix sizes at one distance.
"""
import math
import numpy as np
from .canvas import W, H, BAYER, put


def _crown(img, cx, cy, rx, ry, ramp, r, lumps=5):
    n = len(ramp)
    ls = [(cx + (r.random() - 0.5) * rx * 1.2, cy + (r.random() - 0.5) * ry * 0.8,
           rx * (0.45 + r.random() * 0.35), ry * (0.45 + r.random() * 0.35)) for _ in range(lumps)]
    ls.append((cx, cy, rx, ry))
    for y in range(int(cy - ry * 1.5) - 1, int(cy + ry * 1.5) + 2):
        for x in range(int(cx - rx * 1.6) - 1, int(cx + rx * 1.6) + 2):
            if not (0 <= x < W and 0 <= y < H):
                continue
            best = 9
            for lx, ly, lrx, lry in ls:
                nx, ny = (x + 0.5 - lx) / lrx, (y + 0.5 - ly) / lry
                if nx * nx + ny * ny <= 1:
                    best = min(best, ny * 0.8 + nx * 0.45)
            if best == 9:
                continue
            v = (best + 1) / 2 * (n - 1)
            img[y, x] = ramp[max(0, min(n - 1, int(round(v))))]


def _umbrella_thorn(img, xb, yb, hp, th, tr, r, lean=0.0):
    """Umbrella thorn (Vachellia tortilis), lifted from kilimanjaro.py: a thin forked trunk and a flat crown of
    1-3 overlapping slabs (tiers by height: <9 px one, <20 px two, else three), 1.6-2x as wide as the tree is
    tall, lit top, dark underside. th: crown ramp light -> dark (4 steps best); tr: trunk [light, dark]."""
    from .canvas import vnoise
    th = list(th) + [th[-1]] * max(0, 4 - len(th))
    hp = max(4, hp)
    wp = hp * (1.6 + r.random() * 0.4)
    crown_y = yb - hp
    tw = 1 if hp < 14 else 2
    fork = yb - hp * 0.45
    for y in range(int(round(fork)), yb + 1):
        x = int(round(xb + lean * (yb - y)))
        for j in range(tw):
            put(img, x + j, y, tr[j % 2] if tw > 1 else tr[-1])
    if hp >= 8:
        for side in (-1, 1):
            for i in range(int(hp * 0.45)):
                y = int(round(fork - i))
                x = int(round(xb + lean * (yb - fork) + side * i * (wp / hp) * 0.55))
                if y > crown_y + 1:
                    put(img, x, y, tr[0])
    tiers = 1 if hp < 9 else 2 if hp < 20 else 3
    for t in range(tiers):
        cw = wp * (1 - 0.25 * t) * (0.9 + r.random() * 0.2)
        cx = xb + lean * hp + (r.random() - 0.5) * wp * 0.25 + (t - (tiers - 1) / 2) * wp * 0.12
        cy = crown_y + t * max(2, hp * 0.13)
        thick = max(2, int(round(hp * (0.16 if tiers > 1 else 0.28))))
        nb = vnoise(int(r.random() * 1000))
        for x in range(int(cx - cw / 2), int(cx + cw / 2) + 1):
            if not 0 <= x < W:
                continue
            e = abs(x + 0.5 - cx) / (cw / 2)
            if e > 1:
                continue
            up = int(round((float(nb(x / 2.3)) - 0.3) * 2.0 * (1 - e * e) + (1 - e) * 0.8))
            yt = int(round(cy)) - up
            yb2 = int(round(cy + thick * (1 - e ** 3 * 0.7)))
            for y in range(yt, yb2 + 1):
                d = (y - yt) / max(1, yb2 - yt)
                k = 0 if d < 0.25 and e < 0.85 else 1 if d < 0.6 else 2 if y < yb2 else 3
                if tiers > 1 and t < tiers - 1 and y >= yb2 - 1:
                    k = 3
                put(img, x, y, th[k])


def tree(img, x, base, h, species, ramp, trunk, r):
    """One tree standing on row `base` at column x, total height h px (>= 3).

    species: 'broadleaf' (lumpy round crown on a short trunk), 'conifer' (stepped spire, lit left),
             'palm' (bare trunk, drooping fronds), 'acacia' (flat umbrella crown), 'bare' (winter
             branches). ramp: crown colours light -> dark (3+); trunk: [light, dark] indices.
    Small trees (h < 6) are drawn as solid shapes: no dither, no single-pixel speckle.
    """
    x = int(x)
    if species == 'conifer':
        w0 = max(1, h // 3)
        for k in range(h):
            yy = base - k
            half = int(round(w0 * (1 - k / h) + (0.6 if k % 2 == 0 and k < h - 2 else 0)))
            for dx in range(-half, half + 1):
                put(img, x + dx, yy, ramp[0] if dx < 0 and k > 0 else ramp[min(len(ramp) - 1, 1 + (dx > 0))])
        put(img, x, base, trunk[1])
    elif species == 'palm':
        for k in range(h):
            put(img, x + (1 if k > h * 0.6 else 0), base - k, trunk[0] if k % 2 else trunk[1])
        tx, ty = x + (1 if h > 3 else 0), base - h
        for dx, dy, c in ((-3, 1, 1), (-2, 0, 0), (-1, -1, 0), (0, -1, 0), (1, -1, 0), (2, 0, 0), (3, 1, 1),
                          (-3, 2, 2), (3, 2, 2), (0, 0, 1)):
            put(img, tx + dx, ty + dy, ramp[min(len(ramp) - 1, c)])
    elif species == 'acacia':
        _umbrella_thorn(img, x, base, h, ramp, trunk, r)
    elif species == 'bare':
        for k in range(h):
            put(img, x, base - k, trunk[1])
        for k in range(h // 3, h, 2):
            ln = max(1, (h - k) // 2)
            sgn = 1 if (k // 2) % 2 else -1
            for j in range(1, ln + 1):
                put(img, x + sgn * j, base - k - j // 2, trunk[0])
    else:   # broadleaf
        th = max(1, h // 3)
        for k in range(th):
            put(img, x, base - k, trunk[1])
        rx = max(1.2, h * 0.38 * (0.85 + r.random() * 0.3))
        ry = max(1.1, (h - th) * 0.5)
        _crown(img, x + 0.5, base - th - ry + 0.5, rx, ry, ramp, r, lumps=3 if h < 7 else 5)


def house(img, x, base, w, h, P, roof='hip', walls=('wall', 0, 1), roof_ramp='roof', night=False,
          lights=None, r=None, win_p=0.8, storeys=None):
    """A building standing on row `base`: walls with a shaded end, a 1 px eave overhanging both sides, and
    a roof (hip: stepped ridge; gable: peaked; flat: slab + roof box). Hotels: pass storeys -> window rows.
    At night windows light (P('win')) with probability win_p; lit positions append to `lights`."""
    wl, ws = P(walls[0], walls[1]), P(walls[0], walls[2])
    if night:
        wl, ws = P(walls[0], min(walls[2], len(P.ramp(walls[0])) - 1)), P(walls[0], len(P.ramp(walls[0])) - 1)
    rr = P.ramp(roof_ramp)
    top = base - h + 1
    for yy in range(top, base + 1):
        for xx in range(x, x + w):
            put(img, xx, yy, ws if xx == x + w - 1 else wl)
    # eave: one row overhanging by 1 px on each side, darker underside on the shaded end
    for xx in range(x - 1, x + w + 1):
        put(img, xx, top - 1, rr[0] if xx < x + w // 2 else rr[-1])
    if roof == 'hip':
        for xx in range(x, x + w):
            put(img, xx, top - 2, rr[0])
        if w >= 6:
            for xx in range(x + 2, x + w - 2):
                put(img, xx, top - 3, rr[0])
    elif roof == 'gable':
        for k in range(1, (w + 1) // 2 + 1):
            for xx in range(x - 1 + k, x + w + 1 - k):
                put(img, xx, top - 1 - k, rr[0] if xx < x + w // 2 else rr[-1])
    else:   # flat
        if w > 4:
            bx = x + 1 + (int(r.random() * (w - 3)) if r is not None else 0)
            put(img, bx, top - 2, ws)
    rows = []
    if storeys:
        rows = list(range(top + 1, base, 2))
    else:
        rows = [base]
    for yy in rows:
        cols = range(x + 1, x + w - 1, 2) if storeys else [x + int((r.random() if r is not None else 0.5) * max(1, w - 1))]
        for xx in cols:
            if night:
                if r is None or r.random() < win_p:
                    put(img, xx, yy, P('win'))
                    if lights is not None:
                        lights.append((xx, yy))
            elif r is None or r.random() < 0.75:
                put(img, xx, yy, P(walls[0], len(P.ramp(walls[0])) - 1))


def grow_town(img, P, r, base, x0, x1, tiers=2, tier_step=3, tree_ramp=None, trunk=None, lane=True,
              night=False, lights=None, house_w=(3, 5), house_h=2, gap=(1, 2), roof='hip', keep=0.85):
    """Grow a cluster between x0..x1 standing on row `base`: lanes first, then trees behind each tier,
    then houses in the tier (front tiers drawn last). Back tiers step up by tier_step rows and inset."""
    for tier in range(tiers - 1, -1, -1):
        b = base - tier * tier_step
        inset = tier * 3
        if lane and tier > 0:
            for xx in range(x0 + inset - 1, x1 - inset + 1):
                if r.random() < 0.75:
                    put(img, xx, b + 1, P('wall', 1) if not night else P('wall', 2))
        if tree_ramp is not None:
            for _ in range(max(1, (x1 - x0) // 10)):
                tx = x0 + inset + r.random() * max(1, (x1 - x0 - 2 * inset))
                tree(img, tx, b - 1, 4 + int(r.random() * 2), 'broadleaf', tree_ramp, trunk, r)
        xx = x0 + inset + int(r.random() * 2)
        while xx < x1 - inset - house_w[0]:
            w = house_w[0] + int(r.random() * (house_w[1] - house_w[0] + 1))
            if r.random() < keep:
                house(img, xx, b, w, house_h, P, roof=roof if r.random() < 0.7 else 'gable', night=night,
                      lights=lights, r=r)
            xx += w + gap[0] + int(r.random() * (gap[1] - gap[0] + 1))


BIRD_FRAMES = [[(-2, -1), (2, -1), (-1, 0), (1, 0), (0, 0)],    # wings up
               [(-2, 0), (-1, 0), (1, 0), (2, 0), (0, 0)],      # level
               [(-1, 0), (1, 0), (0, 0), (-2, 1), (2, 1)]]      # wings down


def draw_birds(img, colour, fi, nf, y, flock=((0, 0), (-7, 3), (-12, -2), (-17, 5), (-21, 1)),
               x_from=-20, x_to=None, ymax=None):
    """A flock crossing once per loop, off-screen at the seam (x_from < 0, x_to > W + flock width).
    3 flap frames (up, level, down, level), each bird its own phase, a 1 px bob on a loop harmonic."""
    x_to = W + 40 if x_to is None else x_to
    ph = 2 * math.pi * fi / nf
    bx0 = x_from + fi / nf * (x_to - x_from)
    seq = [0, 1, 2, 1]
    for i, (dx, dy) in enumerate(flock):
        x = int(round(bx0 + dx))
        yy = int(round(y + dy + 1.2 * math.sin(ph * 4 + i)))
        for ex, ey in BIRD_FRAMES[seq[(fi // 2 + i) % 4]]:
            if 0 <= x + ex < W and 0 <= yy + ey < (ymax or H):
                img[yy + ey, x + ex] = colour


def headlamp(img, P, x, y, fi, on_frames=(0, 1, 2), period=4, colour='headlamp'):
    """A climber's headlamp: 1 px, blinking on a loop-harmonic period of (period * 6) frames."""
    if (fi // 6) % period in on_frames:
        put(img, x, y, P(colour) if P.has(colour) else P('lamp'))
