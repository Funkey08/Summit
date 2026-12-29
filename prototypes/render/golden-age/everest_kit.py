"""Everest's own kit (golden-age rebuild to the Matterhorn standard): Sherpa stone lodges, a chorten, lungta
strings that wave, dome tents, trekkers, a walking yak caravan, serac blocks, ice pinnacles, grass cushions.
Flat shapes in 2-3 tones, crisp edges, no hairlines or texture. Light from the left (light=-1) or right (+1)."""
import math
import random

from poster import path, smooth_path

TAU = 2 * math.pi


def mix(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


# ------------------------------------------------------------------------------------------------ buildings
def lodge(s, x, yb, w, I, roof, seed, light=-1, night=False, lights=None, frame_ink=None, chimney=True):
    """A Sherpa stone lodge seen three-quarter: a long dry-stone front wall facing the viewer, its gable end on
    the sun side, a low-pitched tin roof (roof = (lit, shade)), small dark windows in painted frames. Returns the
    chimney top (x, y) or None. Wall height ~0.42 w; the gable recedes up-left (or up-right)."""
    g = random.Random(seed)
    h = w * 0.48
    d = w * 0.30                    # gable depth on screen
    dy = d * 0.32
    rise = w * 0.17                 # low pitch
    side = -1 if light < 0 else 1   # the gable end shows on the sun side
    xL, xR = x - w / 2, x + w / 2
    xg = xL if side < 0 else xR     # the front corner where the gable starts
    xb = xg + side * d              # the back corner of the gable
    top = yb - h
    # front wall (mid stone), its darker plinth, a few large flat stone slabs in the lighter tone
    s.p(path([(xL, yb), (xL, top), (xR, top), (xR, yb)]), I["wall"])
    s.p(path([(xL, yb), (xL, yb - h * 0.16), (xR, yb - h * 0.16), (xR, yb)]), I["wall_dk"])
    # dry-stone corner quoins: big alternating blocks up the free corner (a few, never beads)
    xc = xR if side < 0 else xL
    nq = 4
    for k in range(nq):
        qy1 = yb - h * 0.16 - k * (h * 0.84 / nq)
        qh = h * 0.84 / nq - 1.0
        qw = w * (0.09 if k % 2 == 0 else 0.06)
        x0q = xc - qw if side < 0 else xc
        s.p(path([(x0q, qy1), (x0q, qy1 - qh), (x0q + qw, qy1 - qh), (x0q + qw, qy1)]), I["wall_lt"])
    del g
    # gable end (sun side, lit) with its triangle
    apex = (xg + side * d / 2, top - dy / 2 - rise)
    gable = [(xg, yb), (xg, top), apex, (xb, top - dy), (xb, yb - dy)]
    s.p(path(gable), I["gable"])
    s.p(path([(xg, yb), (xg, yb - h * 0.16), (xb, yb - dy - h * 0.16), (xb, yb - dy)]), I["wall_dk"])
    # roof: the front slope from the eave up to the ridge; its verge overhangs the gable a little
    ov = 2.2
    eave_y = top + 1.0
    rid_y = top - dy / 2 - rise
    xo = xR + ov if side < 0 else xL - ov
    slope = [(xg + side * (ov + 1.2), eave_y + 0.8), (xo, eave_y + 0.8), (xo + side * d / 2, rid_y),
             (apex[0] + side * ov, rid_y - 0.6)]
    s.p(path(slope), roof[0])
    # the shaded verge edge and eave shadow on the wall
    s.p(path([slope[0], slope[3], (apex[0] + side * ov * 0.2, rid_y + 1.6), (xg + side * 0.4, eave_y + 2.6)]), roof[1])
    s.p(path([(xL, top), (xR, top), (xR, top + 2.0), (xL, top + 2.0)]), I["eave_sh"])
    # windows: small dark panes in painted frames (2-3 along the front), a door
    fr = frame_ink or I["frame"]
    nwin = 3 if w > 48 else 2
    lit_list = []
    for k in range(nwin):
        wx = xL + w * (0.16 + 0.68 * k / max(1, nwin - 1)) - 2.4
        if nwin == 3 and k == 1:
            # the door in the middle
            s.rect(wx - 0.6, yb - h * 0.62 - 0.6, 6.0, h * 0.62 + 0.6, fr)
            s.rect(wx + 0.6, yb - h * 0.62 + 0.6, 3.6, h * 0.62 - 0.6, I["glass"])
            continue
        s.rect(wx - 1.0, top + h * 0.3 - 1.0, 6.8, 6.0, fr)
        s.rect(wx, top + h * 0.3, 4.8, 4.0, I["glass"])
        lit_list.append((wx, top + h * 0.3, 4.8, 4.0))
    if lights is not None and night:
        lights.extend(lit_list[: max(1, len(lit_list) - 1)])
    if chimney:
        cx = (xL + w * 0.72) if side < 0 else (xL + w * 0.28)
        cy = rid_y + (eave_y - rid_y) * 0.35
        s.p(path([(cx - 2.2, cy + 3), (cx - 2.2, cy - 6), (cx + 2.2, cy - 6), (cx + 2.2, cy + 3)]), I["wall_dk"])
        s.p(path([(cx - 2.2, cy - 6), (cx - 2.2, cy - 4.6), (cx + 2.2, cy - 4.6), (cx + 2.2, cy - 6)]), I["wall_lt"])
        return (cx, cy - 6)
    return None


def stone_wall(s, x0, x1, yb, h, I, seed):
    """A low dry-stone field wall: a lit top course over a darker face, a few big stones (never beads)."""
    g = random.Random(seed)
    s.p(path([(x0, yb), (x0 + 1, yb - h), (x1 - 1, yb - h - 0.6), (x1, yb)]), I["wall_dk"])
    s.p(path([(x0 + 1, yb - h), (x1 - 1, yb - h - 0.6), (x1 - 1.4, yb - h + 1.6), (x0 + 1.2, yb - h + 1.8)]), I["wall_lt"])
    x = x0 + g.uniform(3, 6)
    while x < x1 - 8:
        L = g.uniform(6, 10)
        s.p(path([(x, yb - h * 0.75), (x + L, yb - h * 0.78), (x + L - 0.6, yb - 1.2), (x + 0.6, yb - 1.0)]), I["wall"])
        x += L + g.uniform(3, 6)


def chorten(s, cx, by, sc, I, light=-1):
    """A whitewashed Sherpa chorten on a two-step plinth, a bell dome, a harmika with painted eyes, a gilt ring
    spire and parasol. sc ~0.25 gives a 35-unit chorten. Returns the spire tip (x, y)."""
    sh = 1 if light < 0 else -1
    wh, wsh, gold, gold2, red, eye = I["white"], I["white_sh"], I["gold"], I["gold_sh"], I["red"], I["eye"]

    def R(x, y, w, h, ink):
        s.rect(cx + x * sc, by + y * sc, w * sc, h * sc, ink)
    for (hw, y0, y1) in [(40, -18, 0), (31, -34, -18)]:
        R(-hw, y0, 2 * hw, y1 - y0, wh)
        R(0 if sh > 0 else -hw, y0, hw, y1 - y0, wsh)
    d0 = by - 34 * sc
    k = sc
    s.p(f"M{cx - 27 * k},{d0} C{cx - 29 * k},{d0 - 22 * k} {cx - 18 * k},{d0 - 36 * k} {cx},{d0 - 37 * k} "
        f"C{cx + 18 * k},{d0 - 36 * k} {cx + 29 * k},{d0 - 22 * k} {cx + 27 * k},{d0} Z", wh)
    s.p(f"M{cx},{d0} L{cx},{d0 - 37 * k} C{cx + sh * 18 * k},{d0 - 36 * k} {cx + sh * 29 * k},{d0 - 22 * k} "
        f"{cx + sh * 27 * k},{d0} Z", wsh)
    hy = d0 - 37 * k
    s.rect(cx - 9 * k, hy - 12 * k, 18 * k, 12 * k, wh)
    s.rect(cx + (0 if sh > 0 else -9 * k), hy - 12 * k, 9 * k, 12 * k, wsh)
    s.rect(cx - 10 * k, hy - 14 * k, 20 * k, 3 * k, red)
    s.rect(cx - 6 * k, hy - 8 * k, 4.5 * k, 2.6 * k, eye)
    s.rect(cx + 1.5 * k, hy - 8 * k, 4.5 * k, 2.6 * k, eye)
    s0, s1 = hy - 14 * k, hy - 90 * k
    s.p(path([(cx - 7 * k, s0), (cx - 2.6 * k, s1 + 10 * k), (cx + 2.6 * k, s1 + 10 * k), (cx + 7 * k, s0)]), gold)
    s.p(path([(cx, s0), (cx, s1 + 10 * k), (cx + sh * 2.6 * k, s1 + 10 * k), (cx + sh * 7 * k, s0)]), gold2)
    s.p(f"M{cx - 10 * k},{s1 + 12 * k} Q{cx},{s1 + 1 * k} {cx + 10 * k},{s1 + 12 * k} Z", gold)
    s.p(path([(cx - 2.2 * k, s1 + 4 * k), (cx, s1 - 6 * k), (cx + 2.2 * k, s1 + 4 * k)]), gold)
    return (cx, s1 + 2 * k)


def pole(s, x, yb, h, ink, foot):
    s.p(path([(x - 0.9, yb), (x - 0.7, yb - h), (x + 0.7, yb - h), (x + 0.9, yb)]), ink)
    s.p(path([(x - 2.6, yb + 0.8), (x - 1.8, yb - 1.4), (x + 1.8, yb - 1.4), (x + 2.6, yb + 0.8)]), foot)
    return (x, yb - h)


def lungta(s, a, b, sag, n, inks, string, u, seed, fw=4.2, fh=5.0, amp=1.0):
    """One string of prayer flags tied at a and b (both visible): a catenary in the string ink (>= 1.4 wide) with
    n flags hanging from it. u = wave phase: a fold travels along the string (each flag's free edge swings and
    its middle kinks), so the flags flutter in the app; u = 0 is the still."""
    g = random.Random(seed)
    (x0, y0), (x1, y1) = a, b
    pts = []
    m = 16
    for k in range(m + 1):
        t = k / m
        pts.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)))
    s.add(f'<path d="{smooth_path(pts, close=False)}" stroke="{string}" stroke-width="1.5" fill="none" '
          f'stroke-linecap="round"/>')
    for k in range(n):
        t = (k + 0.5 + g.uniform(-0.12, 0.12)) / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
        dx = (x1 - x0) + sag * 4 * (1 - 2 * t) * 0  # string direction (x) for the flag's top edge
        ang = math.atan2((y1 - y0) + sag * 4 * (1 - 2 * t), x1 - x0)
        ca, sa = math.cos(ang), math.sin(ang)
        w = fw * g.uniform(0.85, 1.1)
        hh = fh * g.uniform(0.9, 1.15)
        ph = TAU * (u - t * 1.5)
        swing = amp * (1.4 * math.sin(ph) + g.uniform(-0.6, 0.6))     # free edge swings along the wind
        kink = amp * 0.9 * math.sin(ph + 1.2)
        tl = (x - ca * w / 2, y - sa * w / 2)
        tr = (x + ca * w / 2, y + sa * w / 2)
        br = (tr[0] + swing + 0.6, tr[1] + hh)
        bl = (tl[0] + swing, tl[1] + hh * g.uniform(0.92, 1.0))
        ml = (tl[0] + swing * 0.5 + kink, tl[1] + hh * 0.5)
        s.p(path([tl, tr, (tr[0] + swing * 0.5 + kink, tr[1] + hh * 0.5), br, bl, ml]), inks[(k + seed) % len(inks)])
        del dx


# ------------------------------------------------------------------------------------------------ camp, people
def tent(s, x, yb, w, lit, shade, door, light=-1):
    h = w * 0.62
    s.p(f"M{x - w / 2},{yb} Q{x - w / 2 + 1},{yb - h} {x},{yb - h} Q{x + w / 2 - 1},{yb - h} {x + w / 2},{yb} Z", lit)
    sd = 1 if light < 0 else -1
    s.p(f"M{x},{yb} L{x},{yb - h} Q{x + sd * (w / 2 - 1)},{yb - h} {x + sd * w / 2},{yb} Z", shade)
    s.p(path([(x - w * 0.14 + sd * w * 0.02, yb), (x + sd * w * 0.05, yb - h * 0.5), (x + w * 0.16 + sd * w * 0.06, yb)]), door)


def trekker(s, x, yb, h, jacket, jacket_sh, legs, head, pack, facing=1):
    """A small trekker (h ~ 11): legs apart mid-stride, a bright down jacket, a backpack, a hat."""
    f = facing
    s.p(path([(x - 1.6, yb), (x - 0.4, yb - h * 0.42), (x + 0.9, yb - h * 0.42), (x + 1.8 * f + 0.4, yb)]), legs)
    s.p(path([(x - 1.9, yb - h * 0.38), (x - 2.1, yb - h * 0.74), (x - 0.6, yb - h * 0.82), (x + 1.4, yb - h * 0.8),
              (x + 2.0, yb - h * 0.4)]), jacket)
    s.p(path([(x + 0.3, yb - h * 0.4), (x + 0.6, yb - h * 0.8), (x + 1.4, yb - h * 0.8), (x + 2.0, yb - h * 0.4)]), jacket_sh)
    s.p(path([(x - 1.9 - 1.8 * f, yb - h * 0.45), (x - 2.1 - 1.9 * f, yb - h * 0.78), (x - 1.6, yb - h * 0.8),
              (x - 1.4, yb - h * 0.45)]) if f > 0 else
        path([(x + 1.9 + 1.8, yb - h * 0.45), (x + 2.1 + 1.9, yb - h * 0.78), (x + 1.6, yb - h * 0.8),
              (x + 1.4, yb - h * 0.45)]), pack)
    s.circle(x + 0.2, yb - h * 0.9, h * 0.12, head)


def yak(s, x, yb, L, I, u, load, seed, facing=1):
    """A walking yak, feet at yb, nose at x (facing +1 = right): a long shaggy dark body with a hump, a lit back,
    pale horns, a skirt of hair, a pack load (two side bundles), four legs in a walk cycle (u in [0, 1))."""
    f = facing
    g = random.Random(seed)
    h = L * 0.62
    X = lambda dx: x - f * dx          # noqa: E731  (dx measured back from the nose)
    leg_h = h * 0.36
    belly = yb - leg_h
    # legs first (the far pair darker), each pivoting at the body: walk cycle with diagonal pairs
    for k, (dx, ph, ink) in enumerate([(L * 0.24, 0.5, I["deep"]), (L * 0.78, 0.0, I["deep"]),
                                       (L * 0.30, 0.0, I["body"]), (L * 0.84, 0.5, I["body"])]):
        a = 0.5 * math.sin(TAU * (u + ph))
        lift = max(0.0, math.cos(TAU * (u + ph) - math.pi / 2)) * 1.4 * abs(math.sin(TAU * (u + ph)))
        hx = X(dx)
        fx = hx + f * math.sin(a) * leg_h
        fy = yb - lift
        s.p(path([(hx - 1.5, belly - 1), (hx + 1.5, belly - 1), (fx + 1.1, fy), (fx - 1.1, fy)]), ink)
    # body: hump over the shoulders, back falling to the rump, hair skirt
    body = [(X(L * 0.12), belly - h * 0.30), (X(L * 0.20), belly - h * 0.58), (X(L * 0.34), belly - h * 0.66),
            (X(L * 0.62), belly - h * 0.52), (X(L * 0.92), belly - h * 0.50), (X(L * 1.0), belly - h * 0.36),
            (X(L * 0.98), belly + 1.2), (X(L * 0.80), belly + 2.2), (X(L * 0.55), belly + 1.4),
            (X(L * 0.30), belly + 2.4), (X(L * 0.16), belly + 1.0)]
    s.p(path(body), I["body"])
    # head low and forward, horns
    s.p(path([(X(L * 0.16), belly - h * 0.44), (X(-L * 0.02), belly - h * 0.34), (X(-L * 0.06), belly - h * 0.14),
              (X(L * 0.02), belly - h * 0.06), (X(L * 0.16), belly - h * 0.12)]), I["body"])
    s.p(path([(X(L * 0.06), belly - h * 0.38), (X(L * 0.0), belly - h * 0.62), (X(-L * 0.04), belly - h * 0.6),
              (X(L * 0.02), belly - h * 0.36)]), I["horn"])
    # lit back on the sun side (crisp, one plane)
    s.p(path([(X(L * 0.20), belly - h * 0.58), (X(L * 0.34), belly - h * 0.66), (X(L * 0.62), belly - h * 0.52),
              (X(L * 0.92), belly - h * 0.50), (X(L * 0.88), belly - h * 0.42), (X(L * 0.40), belly - h * 0.52)]), I["lit"])
    # tail
    s.p(path([(X(L * 0.99), belly - h * 0.42), (X(L * 1.08), belly - h * 0.1), (X(L * 1.04), belly - h * 0.06),
              (X(L * 0.97), belly - h * 0.3)]), I["body"])
    if load:
        c1, c2 = load
        s.p(path([(X(L * 0.36), belly - h * 0.68), (X(L * 0.72), belly - h * 0.60), (X(L * 0.72), belly - h * 0.10),
                  (X(L * 0.38), belly - h * 0.12)]), c1)
        s.p(path([(X(L * 0.36), belly - h * 0.68), (X(L * 0.72), belly - h * 0.60), (X(L * 0.71), belly - h * 0.48),
                  (X(L * 0.37), belly - h * 0.55)]), c2)
        s.p(path([(X(L * 0.40), belly - h * 0.86), (X(L * 0.66), belly - h * 0.80), (X(L * 0.68), belly - h * 0.62),
                  (X(L * 0.38), belly - h * 0.68)]), I["pack_top"])
    del g


def herder(s, x, yb, h, I, u, facing=1):
    """The yak herder walking behind the train, legs in step with u, a stick held forward."""
    f = facing
    a = 0.4 * math.sin(TAU * u)
    for k, ink in ((0, I["legs"]), (1, I["legs"])):
        sg = a if k == 0 else -a
        s.p(path([(x - 0.8, yb - h * 0.44), (x + 0.8, yb - h * 0.44), (x + f * math.sin(sg) * h * 0.45 + 0.7, yb),
                  (x + f * math.sin(sg) * h * 0.45 - 0.7, yb)]), ink)
    s.p(path([(x - 1.9, yb - h * 0.4), (x - 1.8, yb - h * 0.8), (x + 1.8, yb - h * 0.8), (x + 2.0, yb - h * 0.4)]), I["coat"])
    s.p(path([(x - 2.2, yb - h * 0.8), (x + 2.2, yb - h * 0.8), (x + 1.2, yb - h * 0.88), (x - 1.2, yb - h * 0.88)]), I["coat_lt"])
    s.circle(x, yb - h * 0.92, h * 0.11, I["head"])
    s.add(f'<path d="M{x + f * 1.6},{yb - h * 0.62} L{x + f * 6.5},{yb - 0.5}" stroke="{I["stick"]}" '
          f'stroke-width="1.3" stroke-linecap="round"/>')


def caravan(s, x, yb, I, u, slope=0.0, sc=1.0):
    """Three loaded yaks and their herder walking right; (x, yb) = the lead yak's nose at its feet. The train
    spans about 82 * sc units behind x. Feet follow a gentle slope (dy per dx)."""
    L = 17.0 * sc
    loads = [(I["load1"], I["load1_lt"]), (I["load2"], I["load2_lt"]), (I["load3"], I["load3_lt"])]
    for k, back in enumerate((0.0, 23.0 * sc, 46.0 * sc)):
        yak(s, x - back, yb - slope * back, L * (1.0 - 0.03 * k), I, (u + 0.33 * k) % 1.0, loads[k], 70 + k)
    herder(s, x - 70.0 * sc, yb - slope * 70.0 * sc, 12.5 * sc, I, (u * 1.0 + 0.25) % 1.0)


CARAVAN_SPAN = 82.0


# ------------------------------------------------------------------------------------------------ ice, ground
def serac(s, x, yb, w, h, lit, shade, top, seed, light=-1):
    """A big angular serac block: a pale top plane, a lit front, a blue shade side (no texture)."""
    g = random.Random(seed)
    sd = 1 if light < 0 else -1
    lean = g.uniform(-0.15, 0.15) * w
    tl = (x - w / 2 + lean, yb - h)
    tr = (x + w / 2 + lean * 0.5, yb - h * g.uniform(0.82, 1.0))
    s.p(path([(x - w / 2, yb), tl, tr, (x + w / 2, yb)]), lit)
    mid = x + sd * w * g.uniform(0.05, 0.2)
    if sd > 0:
        s.p(path([(mid, yb), (mid + lean * 0.7, (tl[1] + tr[1]) / 2 + h * 0.08), tr, (x + w / 2, yb)]), shade)
    else:
        s.p(path([(mid, yb), (mid + lean * 0.7, (tl[1] + tr[1]) / 2 + h * 0.08), tl, (x - w / 2, yb)]), shade)
    s.p(path([tl, tr, (tr[0] - w * 0.12, tr[1] + h * 0.18), (tl[0] + w * 0.1, tl[1] + h * 0.16)]), top)


def pinnacle(s, x, yb, h, lit, shade, seed, light=-1):
    """A white ice pinnacle (penitente) on the glacier: a narrow leaning blade with a notched double tip, lit and
    shade halves (narrow, so a row never reads as tents)."""
    g = random.Random(seed)
    w = h * g.uniform(0.38, 0.5)
    lean = g.uniform(-0.18, 0.18) * h
    tip = (x + lean, yb - h)
    tip2 = (x + lean + w * 0.32, yb - h * g.uniform(0.72, 0.84))
    notch = (x + lean + w * 0.16, yb - h * 0.7)
    s.p(path([(x - w / 2, yb), (tip[0] - w * 0.1, tip[1] + h * 0.1), tip, notch, tip2, (x + w / 2, yb)]), lit)
    sd = 1 if light < 0 else -1
    if sd > 0:
        s.p(path([(x + w * 0.08, yb), notch, tip2, (x + w / 2, yb)]), shade)
    else:
        s.p(path([(x - w / 2, yb), (tip[0] - w * 0.1, tip[1] + h * 0.1), tip, (x - w * 0.08, yb)]), shade)


def cushion(s, x, yb, w, lit, shade, seed, light=-1):
    """A cushion of brown-gold grass: a low shade mound with 6-9 blade lobes of unequal height fanning out,
    the sun-side lobes lit (a tussock, never a blob)."""
    g = random.Random(seed)
    h = w * 0.5
    s.p(smooth_path([(x - w / 2, yb + 0.8), (x - w * 0.36, yb - h * 0.4), (x, yb - h * 0.55), (x + w * 0.38, yb - h * 0.4),
                     (x + w / 2, yb + 0.8)]), shade)
    n = g.choice((7, 8, 9))
    for i in range(n):
        uu = (i + g.uniform(0.25, 0.75)) / n - 0.5
        bx = x + uu * w * 0.75
        bh = h * (1 - abs(uu) * 0.9) * g.uniform(0.75, 1.2)
        bw = max(3.0, w / n * 1.5)
        ang = uu * 1.3 + g.uniform(-0.1, 0.1)
        tx, ty = bx + math.sin(ang) * bh, yb - math.cos(ang) * bh
        ink = lit if (uu * light) > -0.1 and g.random() < 0.85 else shade
        s.p(path([(bx - bw / 2, yb - h * 0.12), (tx - bw * 0.15, ty + bw * 0.4), (tx, ty), (bx + bw / 2, yb - h * 0.12)]), ink)
