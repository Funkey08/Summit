"""Table Mountain (Golden Age rebuild): the scene's own drawing helpers.

Flat inks, crisp edges, 2-4 tones per object, no blur, no texture fields (STYLE.md). Everything takes an ink dict
so noon and night share one drawing. Sizes are design units (1600-wide frame; app px = 0.8 x design).
"""
import math
import random

from poster import path, smooth_path

TAU = 2 * math.pi


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


def interp(x, pts):
    """y on the polyline pts (sorted by x) at x, held flat past its ends."""
    if x <= pts[0][0]:
        return pts[0][1]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        if ax <= x <= bx:
            return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
    return pts[-1][1]


# ------------------------------------------------------------------------------------------------ ships
def ship(s, x0, y, L, I, kind="bulk", night=False):
    """A bulk carrier / tanker at anchor, side-on, bow to the right, waterline at y, length L.
    Tones: dark hull, red bottom strip at the waterline, white superstructure at the stern (+ its shade side)."""
    h = L * 0.085
    hull = [(x0 + L * 0.015, y), (x0 + L * 0.95, y), (x0 + L, y - h * 1.2), (x0 + L * 0.985, y - h * 1.25),
            (x0 + L * 0.9, y - h), (x0 + L * 0.06, y - h), (x0, y - h * 1.05)]
    s.p(path(hull), I["hull"])
    # the red antifouling strip at the waterline (light ship: it shows)
    s.p(path([(x0 + L * 0.012, y - h * 0.32), (x0 + L * 0.968, y - h * 0.32), (x0 + L * 0.95, y), (x0 + L * 0.015, y)]),
        I["red"])
    if kind == "bulk":
        # hatch covers: a few low pale-dark humps along the deck
        for k in range(5):
            hx = x0 + L * (0.24 + 0.13 * k)
            s.p(path([(hx, y - h), (hx + L * 0.09, y - h), (hx + L * 0.085, y - h * 1.45), (hx + L * 0.005, y - h * 1.45)]),
                I["deck"])
    else:
        # tanker: a low pipe deck and a small manifold mast midships
        s.p(path([(x0 + L * 0.2, y - h), (x0 + L * 0.9, y - h), (x0 + L * 0.9, y - h * 1.3), (x0 + L * 0.2, y - h * 1.3)]),
            I["deck"])
        s.p(path([(x0 + L * 0.55 - 1.2, y - h * 1.3), (x0 + L * 0.55 + 1.2, y - h * 1.3), (x0 + L * 0.55 + 0.9, y - h * 2.4),
                  (x0 + L * 0.55 - 0.9, y - h * 2.4)]), I["deck"])
    # the white superstructure at the stern (lit front, a shade side toward the bow is away from the light)
    sx, sw, sh = x0 + L * 0.035, L * 0.13, h * 1.55
    s.p(path([(sx, y - h), (sx + sw, y - h), (sx + sw, y - h - sh), (sx + sw * 0.1, y - h - sh)]), I["white"])
    s.p(path([(sx, y - h), (sx + sw * 0.28, y - h), (sx + sw * 0.28, y - h - sh), (sx + sw * 0.1, y - h - sh)]), I["white_sh"])
    s.p(path([(sx - L * 0.004, y - h - sh), (sx + sw * 1.06, y - h - sh), (sx + sw * 1.06, y - h - sh - 1.6),
              (sx - L * 0.004, y - h - sh - 1.6)]), I["white_sh"])
    # the funnel
    s.p(path([(sx + sw * 0.25, y - h - sh), (sx + sw * 0.6, y - h - sh), (sx + sw * 0.55, y - h - sh - h * 1.1),
              (sx + sw * 0.3, y - h - sh - h * 1.1)]), I["funnel"])
    if night:
        for wx in (0.35, 0.6, 0.85):
            s.rect(sx + sw * wx - 1.2, y - h - sh * 0.62, 2.4, 2.0, I["win"])
    return (x0 + L * 0.97, y - h * 1.25 - 3), (sx + sw * 0.5, y - h - sh - h * 1.1 - 2)   # bow and stern light spots


# ------------------------------------------------------------------------------------------------ city
def tower(s, x, yb, w, h, I, crown=0, seed=0):
    """A CBD tower: lit front toward the light (right), shade side at the left, an optional stepped crown."""
    s.p(path([(x, yb), (x + w, yb), (x + w, yb - h), (x, yb - h)]), I["lit"])
    s.p(path([(x, yb), (x + w * 0.3, yb), (x + w * 0.3, yb - h), (x, yb - h)]), I["shade"])
    if crown == 1:   # a set-back top storey
        s.p(path([(x + w * 0.22, yb - h), (x + w * 0.85, yb - h), (x + w * 0.85, yb - h - h * 0.08), (x + w * 0.22, yb - h - h * 0.08)]),
            I["mid"])
    elif crown == 2:  # a slim mast
        s.p(path([(x + w * 0.55, yb - h), (x + w * 0.65, yb - h), (x + w * 0.62, yb - h - 9), (x + w * 0.58, yb - h - 9)]), I["mid"])
    elif crown == 3:  # a band of darker glass near the top
        s.p(path([(x + w * 0.3, yb - h * 0.9), (x + w, yb - h * 0.9), (x + w, yb - h * 0.8), (x + w * 0.3, yb - h * 0.8)]), I["mid"])


def house_cluster(s, x0, yb, n, I, seed, hmin=5.0, hmax=9.0, wmin=7.0, wmax=12.0, roofs=None):
    """A clump of low houses standing on ground y = yb: a stepped skyline of flat blocks (lit fronts, a shade strip
    on each block's left side, a few roof caps). Returns the list of (x, y_top, w) blocks."""
    g = random.Random(seed)
    blocks = []
    x = x0
    for k in range(n):
        w = g.uniform(wmin, wmax)
        bell = math.sin(math.pi * (k + 0.5) / n) ** 0.7
        h = hmin + (hmax - hmin) * bell * g.uniform(0.55, 1.0)
        yoff = g.uniform(-1.5, 1.5)
        blocks.append((x, yb - h + yoff, w, yb + yoff))
        x += w * g.uniform(0.7, 0.95)
    # back to front: draw in an order so the taller middle ones sit behind
    g2 = random.Random(seed + 101)   # wall and roof variety (its own stream: the layout stays put)
    walls = I.get("walls") or [I["lit"]]
    for (bx, by, bw, bb) in blocks:
        s.p(path([(bx, bb + 3), (bx + bw, bb + 3), (bx + bw, by), (bx, by)]), g2.choice(walls))
        s.p(path([(bx, bb + 3), (bx + bw * 0.28, bb + 3), (bx + bw * 0.28, by), (bx, by)]), I["shade"])
        r = g.random()
        if roofs and r < 0.55:
            ink = g.choice(roofs)
            if g2.random() < 0.35:   # a pitched gable roof
                s.p(path([(bx - 0.6, by + 0.4), (bx + bw + 0.6, by + 0.4), (bx + bw * 0.5, by - bw * 0.3)]), ink)
            else:
                s.p(path([(bx - 0.4, by), (bx + bw + 0.4, by), (bx + bw - 1.2, by - 2.6), (bx + 1.2, by - 2.6)]), ink)
    return blocks


def landmark(s, x, yb, w, h, I, roof):
    """One larger low civic block (a landmark mass among the houses): lit front, a shade end, a low hipped roof."""
    s.p(path([(x, yb + 3), (x + w, yb + 3), (x + w, yb - h), (x, yb - h)]), I["lit"])
    s.p(path([(x, yb + 3), (x + w * 0.16, yb + 3), (x + w * 0.16, yb - h), (x, yb - h)]), I["shade"])
    s.p(path([(x - 0.8, yb - h), (x + w + 0.8, yb - h), (x + w - 4, yb - h - 4.5), (x + 4, yb - h - 4.5)]), roof)


def gantry_crane(s, x, yb, H, I, boom_left=True):
    """A container gantry crane with its boom raised: two A-legs, a machinery house, the boom up at ~75 deg."""
    lw = H * 0.34   # leg spread
    t = 2.6
    # legs (front pair, lit) and the cross girder
    s.p(path([(x, yb), (x + t, yb), (x + lw * 0.35 + t, yb - H * 0.5), (x + lw * 0.35, yb - H * 0.5)]), I["mid"])
    s.p(path([(x + lw, yb), (x + lw + t, yb), (x + lw * 0.65 + t, yb - H * 0.5), (x + lw * 0.65, yb - H * 0.5)]), I["lit"])
    s.p(path([(x - 2, yb - H * 0.5), (x + lw + 4, yb - H * 0.5), (x + lw + 4, yb - H * 0.5 - 4.2), (x - 2, yb - H * 0.5 - 4.2)]), I["lit"])
    s.p(path([(x - 2, yb - H * 0.5), (x + lw + 4, yb - H * 0.5), (x + lw + 4, yb - H * 0.5 - 1.6), (x - 2, yb - H * 0.5 - 1.6)]), I["shade"])
    # machinery house on the girder
    mx = x + lw * 0.45
    s.p(path([(mx, yb - H * 0.5 - 4), (mx + 9, yb - H * 0.5 - 4), (mx + 9, yb - H * 0.5 - 10), (mx, yb - H * 0.5 - 10)]), I["lit"])
    s.p(path([(mx, yb - H * 0.5 - 4), (mx + 3, yb - H * 0.5 - 4), (mx + 3, yb - H * 0.5 - 10), (mx, yb - H * 0.5 - 10)]), I["shade"])
    # the raised boom: a long slim wedge leaning back over the quay, and its stay
    d = -1 if boom_left else 1
    bx0, by0 = x + lw * 0.5, yb - H * 0.5 - 4
    bx1, by1 = bx0 + d * H * 0.16, yb - H
    s.p(path([(bx0 - 2.2, by0), (bx0 + 2.2, by0), (bx1 + 1.2, by1), (bx1 - 1.2, by1)]), I["lit"])
    s.p(path([(bx0 - 2.2, by0), (bx0, by0), (bx1, by1), (bx1 - 1.2, by1)]), I["shade"])


def stone_pine(s, x, yb, w, I, cap=False):
    """An umbrella stone pine: a short trunk and a flat-topped crown (dark body, a lit cap on the taller ones)."""
    hh = w * 0.27
    th = hh * 0.75   # a short trunk whose foot hides behind the roofs in front (tall bare trunks read as lollipops)
    s.p(path([(x - 1.1, yb), (x + 1.1, yb), (x + 0.8, yb - th), (x - 0.8, yb - th)]), I["trunk"])
    cy = yb - th
    crown = [(x - w / 2, cy), (x - w * 0.42, cy - hh * 0.7), (x - w * 0.18, cy - hh), (x + w * 0.2, cy - hh * 1.02),
             (x + w * 0.44, cy - hh * 0.72), (x + w / 2, cy), (x + w * 0.2, cy + hh * 0.12), (x - w * 0.2, cy + hh * 0.12)]
    s.p(smooth_path(crown), I["dark"])
    if cap:
        s.p(smooth_path([(x - w * 0.05, cy - hh * 0.92), (x + w * 0.2, cy - hh * 1.0), (x + w * 0.42, cy - hh * 0.7),
                         (x + w * 0.46, cy - hh * 0.38), (x + w * 0.22, cy - hh * 0.62)]), I["lit"])


# ------------------------------------------------------------------------------------------------ shore
def shale_block(s, x, yb, w, h, I, seed, lean=0.0):
    """A big dark angular Malmesbury shale block: shade body, a mid face, a lit top facet (light from the right)."""
    g = random.Random(seed)
    body = [(x - w / 2, yb), (x - w * 0.44, yb - h * 0.55), (x - w * 0.22 + lean, yb - h * g.uniform(0.92, 1.0)),
            (x + w * 0.12 + lean, yb - h), (x + w * 0.4, yb - h * 0.72), (x + w / 2, yb)]
    s.p(path(body), I["shade"])
    s.p(path([(x + w * 0.02 + lean * 0.5, yb), (x + w * 0.12 + lean, yb - h), (x + w * 0.4, yb - h * 0.72), (x + w / 2, yb)]),
        I["mid"])
    s.p(path([(x - w * 0.22 + lean, yb - h * 0.95), (x + w * 0.12 + lean, yb - h), (x + w * 0.4, yb - h * 0.72),
              (x + w * 0.1, yb - h * 0.74), (x - w * 0.12, yb - h * 0.8)]), I["lit"])


def foam_skirt(s, x0, x1, y, I, seed, depth=12.0):
    """One clean foam shape lapping round the foot of a rock group: a wavy upper edge, a flat-ish lower edge."""
    g = random.Random(seed)
    n = 9
    top = []
    for k in range(n + 1):
        t = k / n
        bump = math.sin(math.pi * t) ** 0.6
        top.append((x0 + (x1 - x0) * t, y - depth * bump * g.uniform(0.55, 1.0)))
    bot = [(x1 + 6, y + 5), (x0 + (x1 - x0) * 0.6, y + 8), (x0 + (x1 - x0) * 0.25, y + 6), (x0 - 6, y + 4)]
    s.p(smooth_path(top + bot), I["foam"])
    s.p(smooth_path([(x0 + 4, y + 2), (x0 + (x1 - x0) * 0.4, y - 1), (x1 - 4, y + 2), (x0 + (x1 - x0) * 0.5, y + 6)]), I["foam_sh"])


def scrub_bank(s, pts, I, seed, base_y):
    """Grey-green dune scrub along a bank's top line: crown bumps of varied size; lit caps only on crowns taller
    than both neighbours. pts: [(x, y, r)] crown centres on the line, left to right."""
    outline = [(pts[0][0] - pts[0][2], base_y)]
    for x, y, r in pts:
        outline += [(x - r * 0.95, y - r * 0.35), (x - r * 0.55, y - r * 0.9), (x, y - r), (x + r * 0.55, y - r * 0.88),
                    (x + r * 0.95, y - r * 0.3)]
    outline.append((pts[-1][0] + pts[-1][2], base_y))
    s.p(smooth_path(outline), I["scrub"])
    for k, (x, y, r) in enumerate(pts):
        top = y - r
        lt = pts[k - 1][1] - pts[k - 1][2] if k > 0 else top + 99
        rt = pts[k + 1][1] - pts[k + 1][2] if k + 1 < len(pts) else top + 99
        if top < lt - 2 and top < rt - 2:
            s.p(smooth_path([(x - r * 0.1, y - r * 0.96), (x + r * 0.5, y - r * 0.88), (x + r * 0.9, y - r * 0.42),
                             (x + r * 0.62, y - r * 0.5), (x + r * 0.2, y - r * 0.7)]), I["scrub_lit"])


def restio(s, x, yb, h, I, seed, n=9, spread=0.9):
    """A restio tussock (Thamnochortus/Elegia): many slim upright culms rising from a WIDE base (a clump, not a
    sheaf pinched at one point), dark ones behind and lit ones in front, a few small brown seed tips."""
    g = random.Random(seed)
    base_w = h * 0.42
    culms = []
    for k in range(n):
        t = (k + 0.5) / n - 0.5                      # -0.5 .. 0.5 across the base
        bx = x + t * base_w + g.uniform(-2, 2)
        a = t * spread * 0.6 + g.uniform(-0.08, 0.08)
        hh = h * g.uniform(0.62, 1.0) * (1 - 0.45 * abs(t))
        culms.append((g.random() < 0.4, bx, a, hh))
    for lit, bx, a, hh in sorted(culms, key=lambda c: c[0]):
        tx, ty = bx + math.sin(a) * hh, yb - math.cos(a) * hh
        bw = 2.6
        ink = I["restio_lit"] if lit else I["restio"]
        s.p(path([(bx - bw, yb + 1), (bx + bw, yb + 1), (tx + 0.9, ty), (tx - 0.9, ty)]), ink)
        if g.random() < 0.3:
            s.p(path([(tx - 1.5, ty + 7), (tx + 1.5, ty + 7), (tx + 1.0, ty - 1), (tx - 1.0, ty - 1)]), I["seed"])
    # the clump's dense foot: a low dark mound joining the culm bases
    s.p(smooth_path([(x - base_w * 0.6, yb + 2), (x - base_w * 0.3, yb - h * 0.06), (x + base_w * 0.1, yb - h * 0.08),
                     (x + base_w * 0.62, yb + 2), (x, yb + 3)]), I.get("foot", I["restio"]))


def sour_fig(s, x, yb, w, I, seed):
    """A low sour-fig mat (Carpobrotus): a sprawl of fleshy finger leaves (each a lobe: dark body, lit top edge) so the
    outline is lobed, not a cushion; a darker foot; three big pink flowers (petal star round a yellow eye)."""
    g = random.Random(seed)
    s.p(smooth_path([(x - w * 0.5, yb + 3), (x - w * 0.3, yb - w * 0.06), (x, yb - w * 0.085), (x + w * 0.3, yb - w * 0.06),
                     (x + w * 0.5, yb + 3), (x, yb + w * 0.03)]), I["fig_sh"])
    leaves = []
    for k in range(30):
        t = g.uniform(0.04, 0.96)
        lx = x - w * 0.46 + w * 0.92 * t
        dome = math.sin(math.pi * t)
        ly = yb + 2 - w * 0.07 * dome * g.uniform(0.2, 1.0)
        ang = (t - 0.5) * 140 + g.uniform(-20, 20)          # outward-leaning fingers
        L = w * g.uniform(0.08, 0.12)
        leaves.append((ly, lx, ang, L))
    for ly, lx, ang, L in sorted(leaves, key=lambda q: q[0]):
        r = math.radians(ang)
        cx, cy = lx + math.sin(r) * L * 0.5, ly - math.cos(r) * L * 0.5
        rw = w * 0.027
        s.add(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rw:.1f}" ry="{L * 0.55:.1f}" '
              f'transform="rotate({ang:.1f} {cx:.1f} {cy:.1f})" fill="{I["fig"]}"/>')
        lx2, ly2 = cx + math.cos(r) * rw * 0.35, cy + math.sin(r) * rw * 0.35
        s.add(f'<ellipse cx="{lx2:.1f}" cy="{ly2 - 1:.1f}" rx="{rw * 0.45:.1f}" ry="{L * 0.42:.1f}" '
              f'transform="rotate({ang:.1f} {lx2:.1f} {ly2:.1f})" fill="{I["fig_lit"]}"/>')
    for k, (fx, fy, r) in enumerate([(-0.26, -0.09, 8.5), (0.04, -0.12, 10.0), (0.3, -0.07, 8.0)]):
        cx, cy = x + w * fx, yb + w * fy
        for j in range(9):
            aa = TAU * j / 9 + k
            s.p(path([(cx, cy), (cx + r * math.cos(aa - 0.17), cy + r * 0.6 * math.sin(aa - 0.17)),
                      (cx + r * 1.05 * math.cos(aa), cy + r * 0.63 * math.sin(aa)),
                      (cx + r * math.cos(aa + 0.17), cy + r * 0.6 * math.sin(aa + 0.17))]), I["flower"])
        s.circle(cx, cy, r * 0.28, I["flower_c"])


def shell(s, x, y, w, I):
    """A small white fan shell lying on the sand: a rounded fan (scalloped by its outline only), two ear tabs at the
    hinge and a shade wedge toward the hinge."""
    arc = [(x + w * 0.5 * math.cos(math.pi * (1 - k / 8)), y - w * 0.1 - w * 0.42 * math.sin(math.pi * k / 8)) for k in range(9)]
    s.p(smooth_path([(x, y + w * 0.3)] + arc, close=True), I["shell"])
    s.p(path([(x - w * 0.22, y + w * 0.28), (x + w * 0.22, y + w * 0.28), (x + w * 0.16, y + w * 0.14), (x - w * 0.16, y + w * 0.14)]),
        I["shell"])
    s.p(path([(x, y + w * 0.3), (x - w * 0.14, y + w * 0.02), (x + w * 0.14, y + w * 0.02)]), I["shell_sh"])


def kelp(s, pts, w, I):
    """Sea bamboo (Ecklonia) washed up: a stipe along pts ending in a hollow float bulb, from which a fan of broad, flat,
    ragged fronds spreads on the sand (dark body, a lit edge on each frond)."""
    n = len(pts)
    L, R = [], []
    for k, (x, y) in enumerate(pts):
        ww = w * (0.45 + 0.35 * k / (n - 1))
        L.append((x, y - ww / 2))
        R.append((x, y + ww / 2))
    s.p(smooth_path(L + R[::-1]), I["kelp"])
    bx, by = pts[-1]
    s.add(f'<ellipse cx="{bx + w * 0.9:.1f}" cy="{by:.1f}" rx="{w * 1.5:.1f}" ry="{w * 0.85:.1f}" fill="{I["kelp"]}"/>')
    s.add(f'<ellipse cx="{bx + w * 0.7:.1f}" cy="{by - w * 0.3:.1f}" rx="{w * 0.9:.1f}" ry="{w * 0.35:.1f}" fill="{I["kelp_lit"]}"/>')
    fx = bx + w * 2.2
    for k, (ang, ln) in enumerate([(-0.32, 7.5), (-0.08, 9.0), (0.16, 8.0), (0.36, 6.5)]):
        tx, ty = fx + math.cos(ang) * w * ln, by + math.sin(ang) * w * ln
        mx, my = (fx + tx) / 2, (by + ty) / 2
        nx, ny = -math.sin(ang), math.cos(ang)
        fw = w * 0.75
        s.p(smooth_path([(fx, by), (mx + nx * fw, my + ny * fw), (tx, ty), (mx - nx * fw, my - ny * fw)]), I["kelp"])
        s.p(smooth_path([(fx + 1, by - 0.5), (mx - nx * fw * 0.9, my - ny * fw * 0.9), (tx - 1, ty),
                         (mx - nx * fw * 0.4, my - ny * fw * 0.4)]), I["kelp_lit"])
