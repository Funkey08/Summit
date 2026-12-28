"""Pico de Orizaba (Citlaltepetl, 5,636 m) from the fields of Tlachichuca, as a golden-age travel poster (galib).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python pico_de_orizaba.py
References: references/pico-de-orizaba/notes.md (a broad, near-symmetric cone across the flat Serdan plain, steeper
left (north) flank, long gentle right flank running to Sierra Negra's rounded hump with the Large Millimeter Telescope
dish; a smooth domed snow summit, the Jamapa glacier over the top third ending in ragged tongues between dark rock
ribs; blue-grey andesite; Hartweg pine and oyamel foothills to ~4,000 m; dry-season fields of dark ploughed soil and
maize stubble with stooks, maguey hedges, eucalyptus and poplar lines; Tlachichuca's painted flat-roofed houses with
black water tanks and the parish church with a tiled dome), ref-1 (the cone over the plain), ref-2 (stubble, stooks),
ref-3/ref-4 (the glacier's tongues between ribs). Culture: Talavera-tiled dome (Puebla), Mexico's flag, a turquoise
VW Beetle (vocho) on the dirt track, a campesino in a sombrero with his burro, a flowering maguey.
Distinct from Toluca (a crater lake scene) and the Andes (paramo/puna): a lone snow cone over farmland and a town.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402

PEAK = "pico-de-orizaba"
SX, SY = 960.0, 150.0       # summit at 60 % of the width
HOR = 600.0                 # the plain's horizon (vanishing line of the fields)


def top(x):
    """The cone: steeper left (north) flank, long gentle right flank into Sierra Negra; a rounded summit dome."""
    d = x - SX
    if abs(d) < 46:
        return SY + 0.009 * d * d                         # the smooth snow dome
    if d < 0:
        return SY + 19 + (abs(d) - 46) * 0.66 + 0.00028 * (abs(d) - 46) ** 2 * -1.0
    y = SY + 19 + (d - 46) * 0.52 - 0.00012 * (d - 46) ** 2   # gentle, slightly concave right flank
    return y


def sierra(x):
    """Sierra Negra's rounded hump on the right flank (4,580 m), seen in front of the cone's long shoulder."""
    return 440 + 0.0016 * (x - 1440) ** 2


DAY = dict(
    rock=g.ramp_from("#6a7088", spread=0.36),          # blue-grey andesite
    conifer=g.ramp_from("#2e4c40", spread=0.38),       # Hartweg pine / oyamel foothills
    hill=g.ramp_from("#5a7454", spread=0.34),          # forested foothill flanks
    earth=g.ramp_from("#6c5a4c", spread=0.34),         # dark ploughed volcanic soil
    sand=g.ramp_from("#d2b884", n=3, spread=0.26, hue_shift=0.0, sat_shift=-0.06),   # maize stubble, track
    meadow=g.ramp_from("#8aa25a", spread=0.32),        # green barley, the lime house
    broadleaf=g.ramp_from("#8aa08c", spread=0.32, hue_shift=0.0),  # eucalyptus grey-green
    palm=g.ramp_from("#6a9a8a", spread=0.3),           # maguey blue-green
    wall=g.ramp_from("#e08aa4", spread=0.3),           # pink house
    ice=g.ramp_from("#3cb4b4", n=3, spread=0.3),       # turquoise house, the vocho
    granite=g.ramp_from("#e2b04a", spread=0.3),        # ochre church and house
    tin=g.ramp_from("#2c56a8", spread=0.3),            # Talavera blue tiles
    stone=g.ramp_from("#d8cfbe", spread=0.28),         # grey block houses, LMT dish
    wood=g.ramp_from("#6e4c36", spread=0.34),          # trunks, burro, stooks' shade
    sky=["#143c96", "#2e68bc", "#78a8dc", "#cfe0ee"],
    flag_red="#ce1126", flag_white="#ffffff", flag_green="#006847",
)
NIGHT = dict(
    rock=["#4a4e82", "#3a3e72", "#2c2f5e", "#20224a"],
    conifer=["#161a3a", "#121632", "#0e1028", "#0a0c22"],
    hill=["#22284e", "#1c2044", "#161a3a", "#101430"],
    earth=["#26244a", "#222044", "#1e1c3e", "#1a1836"],
    sand=["#3a3a66", "#32325c", "#2a2a52"],
    meadow=["#2c3460", "#262e56", "#20284c", "#1a2242"],
    broadleaf=["#20264a", "#1a2040", "#141a36", "#10142e"],
    palm=["#222a52", "#1c2248", "#161c3e", "#101634"],
    wall=["#5a4a7a", "#4a3c6a", "#3a305a", "#2c244a"],
    ice=["#3a5a84", "#2e4a72", "#223a60"],
    granite=["#5e5472", "#4e4664", "#3e3854", "#302a46"],
    tin=["#2a3a7a", "#20306a", "#18265a", "#121c4a"],
    stone=["#5a5e8c", "#4a4e7c", "#3a3e6a", "#2c3058"],
    wood=["#26223e", "#1e1a36", "#16142c", "#100e24"],
    snow=["#e0e6fa", "#b0bae6", "#7078b4", "#4e5694"],
)


def tod_over(mode):
    if mode == "night":
        return dict(NIGHT)
    if mode == "dawn":
        out = {k: ([g.mix(c, "#d8907a", 0.2) for c in v] if isinstance(v, list) else v) for k, v in DAY.items()
               if k != "sky"}
        out["snow"] = ["#ffe2d0", "#f4bcb0", "#a896c8", "#a896c8"]   # alpenglow on the cap (c5: 3 snow inks)
        # c5 (dawn inks 30 > 26): in the low pink light the Talavera tiles share the turquoise house's ramp
        out["tin"] = [out["palm"][1], out["palm"][1], out["palm"][2], out["palm"][3]]
        out["wood"] = [out["wood"][0], out["wood"][1], out["wood"][2], out["wood"][2]]
        return out
    return dict(DAY)


def cone(s, P, lt):
    sky_line = [(x, top(x)) for x in range(-20, 1641, 4)]
    body = sky_line + [(1640, 660), (-20, 660)]
    s.p(path(body), P.ink("rock", 1))
    cid = s.clip(path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    # the right (south-west) flank in shade from the summit: one broad calm face, a few broad ribs on the left
    s.p(path([(SX + 6, SY + 2), (SX + 120, SY + 80), (SX + 300, SY + 190), (SX + 520, SY + 300), (SX + 700, SY + 420),
              (SX + 300, SY + 470), (SX + 110, SY + 300), (SX + 30, SY + 120)]), P.ink("rock", 2))
    r = random.Random(5)
    # c3 draft: five thin ribs read as ruled diagonal stripes; two broad shaded ribs on the left, one on the right
    for (dx0, w, reach) in [(-230, 80, 0.9)]:
        x0 = SX + dx0
        y0 = top(x0) + 6
        y1 = y0 + (640 - y0) * reach
        lean = (x0 - SX) / max(80.0, y0 - SY) * 0.9
        pts_l = [(x0 + lean * (y - y0), y) for y in (y0, (y0 + y1) / 2, y1)]
        s.p(path(pts_l + [(pts_l[2][0] + w, y1), (pts_l[1][0] + w * 0.5, (y0 + y1) / 2), (x0 + 6, y0)]),
            P.ink("rock", 2))
    s.add("</g>")
    # the Jamapa glacier: a smooth dome cap over the top third, its foot in ragged blunt tongues between ribs; the
    # depth tapers to the skyline at both ends (c3 draft: a constant end depth cut the cap off in vertical walls)
    # c3 polish: galib.snow_edge (broad calm cosine lobes) -- snow_cap's tongues left rock teeth pointing up into
    # the cap on the long right flank (read as spikes at 2x)
    # the ends taper to the skyline over ~140 units (snow_edge's lobes otherwise end in a vertical step)
    xa_, xb_ = SX - 420, SX + 560
    tpl = [(x, top(x) - 2) for x in range(int(xa_), int(xb_) + 1, 6)] + \
          [(x, top(x) + 420 * min(1.0, (x - xa_) / 140.0, (xb_ - x) / 140.0) ** 1.3)
           for x in range(int(xb_), int(xa_) - 1, -6)]
    tcid = s.clip(path(tpl))
    s.add(f'<g clip-path="url(#{tcid})">')
    # c5 (audit-c4 #85: an even row of equal scallops all round, a ruffle): broader, flatter lobes of mixed width
    # and three blunt (flat-ended) tongues down the north-flank gullies (ref-4), one short one on the right
    tongues = [(SX - 250, 80, 46), (SX - 110, 60, 24)]

    def cap_depth(x):
        d = max(4.0, 172 * math.exp(-((x - SX) / 240.0) ** 2) - 6)
        return d + sum(a * math.exp(-((x - c) / w) ** 2) for c, w, a in tongues)
    cap = g.snow_edge(s, top, SX - 420, SX + 560, cap_depth,
                      P.ink("snow", 0), seed=9, lobe=(90, 210), amp=(0.05, 0.14), maxamp=20)
    s.add("</g>")
    kid = s.clip(path(cap))
    s.add(f'<g clip-path="url(#{kid})">')
    s.p(path([(SX + 4, SY), (SX + 160, SY + 110), (SX + 420, SY + 300), (SX + 160, SY + 330), (SX + 40, SY + 200)]),
        P.ink("snow", 2))
    s.add("</g>")


def sierra_negra(s, P, lt):
    pts = [(x, sierra(x)) for x in range(1180, 1661, 8)]
    s.p(path(pts + [(1660, 660), (1180, 660)]), P.ink("conifer", 1))
    s.p(path([(1440, 440), (1480, 443), (1560, 470), (1660, 520), (1660, 660), (1500, 660)]), P.ink("conifer", 2))
    # the Large Millimeter Telescope: a white dish on a block on the summit (a landmark, poster scale)
    s.rect(1432, 424, 16, 16, P.ink("rock", 2))
    s.p(path([(1418, 418), (1462, 418), (1456, 408), (1424, 408)]), P.ink("snow", 0))


def foothills(s, P, lt):
    """Hartweg pine and oyamel on the low rounded foothills: one dark band whose top is a scalloped edge of crown
    groups (each >= the grain), shaded spur by spur (c3 draft: galib.forest_band's tooth row read as a comb and
    added ~40 sub-grain shapes)."""
    r = random.Random(7)
    pts = [(-20, 600)]
    x = -20.0
    # c5 (audit-c4 #84: one even row of identical tips edge to edge, a comb): stands of unequal width with
    # clearings between them, crowns of mixed size, and a few stands climbing the lower cone as tongues
    def B(x):
        return 556 + 22 * math.sin(x / 170.0) + 12 * math.sin(x / 61.0 + 1)
    while x < 1660:
        sw = r.uniform(90, 280)
        xs, tongue = x, r.random() < 0.35
        th = r.uniform(30, 60)
        while x < xs + sw:
            w = r.uniform(16, 42)
            lift = th * math.sin(math.pi * min(1.0, (x + w * 0.5 - xs) / sw)) ** 1.6 if tongue else 0.0
            base = B(x)
            pts += [(x, base + 4 - lift), (x + w * 0.5, base - lift - r.uniform(4, 18)), (x + w, base + 4 - lift)]
            x += w
        gw = r.uniform(20, 64)
        pts += [(x + 6, B(x) + 18), (x + gw - 6, B(x) + 20)]
        x += gw
    pts += [(1660, 650), (-20, 650)]
    s.p(smooth_path(pts), P.ink("conifer", 1))
    fc = s.clip(smooth_path(pts))
    s.add(f'<g clip-path="url(#{fc})">')
    # spur shadows: a few broad shade planes slanting down-right (clipped to the band)
    for (x0, w0) in [(80, 90), (380, 120), (700, 80), (1000, 110), (1260, 90)]:
        s.p(path([(x0, 500), (x0 + w0 * 0.5, 500), (x0 + w0 + 60, 650), (x0 + 50, 650)]), P.ink("conifer", 2))
    s.add("</g>")


def eucalyptus(s, P, x, y, h, seed, lt=-1):
    """A eucalyptus: tall, narrow and ragged, pale trunk forking high, ONE irregular grey-green crown of hanging
    lobes with a shaded side (c3 draft: stacked separate lumps read as snowmen)."""
    r = random.Random(seed)
    tw = h * 0.035
    s.p(path([(x - tw, y), (x - tw * 0.4, y - h * 0.8), (x + tw * 0.4, y - h * 0.8), (x + tw, y)]), P.ink("stone", 0))
    cx, cy, cw, ch = x + r.uniform(-0.04, 0.04) * h, y - h * 0.66, h * 0.2, h * 0.34
    pts = []
    n = 14
    for i in range(n):
        a = 2 * math.pi * i / n
        rr = r.uniform(0.75, 1.1) * (1.0 if i % 2 == 0 else 0.86)
        px, py = cx + math.cos(a) * cw * rr, cy + math.sin(a) * ch * rr
        if math.sin(a) > 0.3:
            py += ch * 0.1 * r.uniform(0, 1)          # lobes hang below
        pts.append((px, py))
    s.p(smooth_path(pts), P.ink("broadleaf", 1))
    # the shaded side: a crescent on the right (c3 polish: a split through the middle read as a folded leaf)
    s.p(smooth_path([p for p in pts if p[0] > cx + cw * 0.3] + [(cx + cw * 0.45, cy + ch * 0.5),
                                                               (cx + cw * 0.5, cy - ch * 0.5)]), P.ink("conifer", 1))


def poplar(s, P, x, y, h, seed=0):
    # c5 (audit-c4 #86: one poplar stamp): each tree its own width, lean and shoulder height
    r = random.Random(seed * 13 + 5)
    wk, ln, sh = r.uniform(0.08, 0.14), r.uniform(-0.06, 0.06) * h, r.uniform(0.4, 0.6)
    s.p(smooth_path([(x - h * wk * 0.8, y), (x - h * wk + ln * sh, y - h * sh), (x + ln, y - h),
                     (x + h * wk + ln * sh, y - h * sh), (x + h * wk * 0.8, y)]), P.ink("conifer", 1))
    s.p(smooth_path([(x - h * wk * 0.8, y), (x - h * wk + ln * sh, y - h * sh), (x + ln, y - h),
                     (x - h * 0.02 + ln * 0.4, y - h * 0.4)]), P.ink("broadleaf", 1))


def fields(s, P):
    """The Serdan plain: fields in perspective (lane space u = (x - vx) / (y - HOR)), ploughed dark soil, maize
    stubble with stooks, a green barley field, maguey hedges along a few field edges, the dirt track."""
    vx = 980.0
    s.rect(-20, HOR, 1680, 1100 - HOR, P.ink("earth", 1))
    rows = [(HOR, 640), (640, 700), (700, 790), (790, 1100)]
    bounds = [-9, -4.2, -2.1, -0.6, 0.5, 1.6, 3.0, 5.5, 10]
    kinds = ["earth2", "sand1", "earth1", "meadow1", "sand0", "earth2", "meadow1", "sand1"]
    r = random.Random(3)
    plots = []
    for ri, (ya, yb) in enumerate(rows):
        sh = ri * 3
        for k in range(len(bounds) - 1):
            ua, ub = bounds[k], bounds[k + 1]
            kind = kinds[(k + sh) % len(kinds)]
            ramp, step = kind[:-1], int(kind[-1])
            # c3 polish: each plot its own top/bottom (a worn lane shows where they part) and some plots split
            # across into two crops, so the row lines never run straight across the plain (read as a ruled grid)
            pa = ya + (r.uniform(-7, 0) if ri > 0 else 0)      # overlap only: a gap left a thin dark rule
            pb = yb

            def quad(y0_, y1_):
                return [(vx + ua * (y0_ - HOR + 6), y0_), (vx + ub * (y0_ - HOR + 6), y0_),
                        (vx + ub * (y1_ - HOR + 6), y1_), (vx + ua * (y1_ - HOR + 6), y1_)]
            if ri > 0 and r.random() < 0.2:          # c4 calm: fewer split plots
                ym = pa + (pb - pa) * r.uniform(0.35, 0.65)
                k2 = kinds[(k + sh + 3) % len(kinds)]
                s.p(path(quad(pa, ym)), P.ink(ramp, step))
                s.p(path(quad(ym, pb)), P.ink(k2[:-1], int(k2[-1])))
            else:
                s.p(path(quad(pa, pb)), P.ink(ramp, step))
            plots.append((ri, ua, ub, ya, yb, kind))
    # c4 calm (balance c3: +0.40 busy outlier): the maize stooks are gone; stubble reads as flat ochre plots
    return vx


def maguey(s, P, x, y, h, seed, quiote=False):
    """Agave salmiana: a rosette of thick pointed blue-green leaves, the outer ones arching out; optional flowering
    stalk (quiote) with yellow flower clusters on side branches."""
    r = random.Random(seed)
    leaves = sorted([r.uniform(-75, 75) for _ in range(9)], key=lambda a: abs(a), reverse=True)
    for a0 in leaves:
        a = math.radians(a0)
        L = h * (1.0 - 0.35 * abs(a0) / 75) * r.uniform(0.85, 1.05)
        w = h * 0.12
        tx, ty = x + math.sin(a) * L, y - math.cos(a) * L
        nx, ny = math.cos(a) * w, math.sin(a) * w
        s.p(path([(x - nx, y - ny * 0.2), (tx, ty), (x + nx, y + ny * 0.2)]),
            (P.ink("ice", 0) if a0 < 15 else P.ink("palm", 2)))
    if quiote:
        sh = h * 3.2
        s.p(path([(x - 3, y - h * 0.6), (x + 3, y - h * 0.6), (x + 1.5, y - sh), (x - 1.5, y - sh)]), DARK(P))
        for k in range(4):
            by = y - sh * (0.62 + 0.11 * k)
            bl = h * (0.36 - 0.06 * k)
            for sd in (-1, 1):
                s.p(path([(x, by + 4), (x + sd * bl, by - 6), (x + sd * bl, by - 2), (x, by + 8)]), DARK(P))
                s.p(smooth_path([(x + sd * bl - 14, by - 6), (x + sd * bl, by - 22), (x + sd * bl + 14, by - 6),
                                 (x + sd * bl, by + 2)]), P.ink("granite", 0))


def DARK(P):
    """Dark details (doors, quiote, cross): the window ink by day; at night P['win'] is the LIT window colour."""
    return P["win"] if not P.night else P.ink("wood", 3)


def SHADE(P, ramp):
    """House side planes: turquoise walls shade into the maguey teal (one ink fewer, STYLE.md ink budget)."""
    return P.ink("palm", 2) if ramp == "ice" else P.ink(ramp, 2)


def casa(s, P, x, y, w, h, ramp, seed, tank=True, lights=None):
    """A Tlachichuca house: flat roof with a parapet, lit front, shaded side, a black water tank, door and windows
    as dashes; at night 70 % of the windows lit."""
    r = random.Random(seed)
    sw = w * 0.3
    s.rect(x, y - h, w, h, P.ink(ramp, 0))
    s.p(path([(x + w, y - h), (x + w + sw, y - h - sw * 0.25), (x + w + sw, y - sw * 0.25), (x + w, y)]), SHADE(P, ramp))
    s.rect(x - 1, y - h - 4, w + 2, 4, SHADE(P, ramp))                                  # parapet
    if tank:
        tx = x + w * r.uniform(0.2, 0.6)
        s.rect(tx, y - h - 14, 11, 12, P["win"] if not P.night else "#101020")
        s.rect(tx - 1, y - h - 16, 13, 3, P["win"] if not P.night else "#101020")
    s.rect(x + w * 0.15, y - h * 0.55, w * 0.18, h * 0.55, DARK(P))             # door
    nwin = max(1, int(w / 26))
    for k in range(nwin):
        wx = x + w * 0.45 + k * w * 0.5 / max(1, nwin)
        lit = P.night and r.random() < 0.7
        s.rect(wx, y - h * 0.7, min(w * 0.14, w * 0.3 / nwin), h * 0.28, P["lamp"] if lit else P["win"])  # c5: gaps between windows
        if lit and lights is not None:
            lights.append((wx + w * 0.07, y - h * 0.56))


def church(s, P, x, y, lights):
    """The parish church: ochre nave and facade, a bell tower, a dome tiled in Talavera blue and yellow ribs with a
    lantern and cross."""
    w = 120
    s.rect(x, y - 70, w, 70, P.ink("granite", 1))
    s.p(path([(x + w, y - 70), (x + w + 34, y - 78), (x + w + 34, y - 8), (x + w, y)]), P.ink("granite", 2))
    s.p(path([(x - 4, y - 70), (x + 30, y - 96), (x + 64, y - 70)]), P.ink("granite", 0))      # facade gable
    s.p(smooth_path([(x + 22, y), (x + 22, y - 34), (x + 32, y - 46), (x + 42, y - 34), (x + 42, y)]), DARK(P))
    # bell tower (left), two stages with arched openings, a little cupola
    tx = x - 40
    s.rect(tx, y - 150, 40, 150, P.ink("granite", 0))
    s.rect(tx + 28, y - 150, 12, 150, P.ink("granite", 2))
    s.rect(tx + 4, y - 166, 32, 16, P.ink("granite", 0))
    for (oy, oh) in ((128, 26), (160, 14)):
        s.p(smooth_path([(tx + 11, y - oy + oh), (tx + 11, y - oy + 6), (tx + 18, y - oy), (tx + 25, y - oy + 6),
                         (tx + 25, y - oy + oh)]), P["win"] if not P.night else P["lamp"])
    s.p(smooth_path([(tx + 2, y - 166), (tx + 20, y - 196), (tx + 38, y - 166)]), P.ink("tin", 1))
    # the tiled dome over the crossing: blue with yellow ribs, a drum, a lantern and a cross
    dx, dy, dw = x + 84, y - 70, 64
    s.rect(dx - dw * 0.42, dy - 16, dw * 0.84, 16, P.ink("granite", 0))
    s.p(smooth_path([(dx - dw / 2, dy - 16), (dx - dw * 0.42, dy - 46), (dx, dy - 66), (dx + dw * 0.42, dy - 46),
                     (dx + dw / 2, dy - 16)]), P.ink("tin", 1))
    s.p(smooth_path([(dx + 2, dy - 66), (dx + dw * 0.42, dy - 46), (dx + dw / 2, dy - 16), (dx + 10, dy - 16)]),
        P.ink("tin", 2))
    for k in (-0.3, 0.0, 0.3):
        s.p(path([(dx + k * dw * 0.2 - 2, dy - 64), (dx + k * dw * 0.2 + 2, dy - 64), (dx + k * dw + 3, dy - 17),
                  (dx + k * dw - 3, dy - 17)]), P.ink("granite", 0))
    s.rect(dx - 5, dy - 80, 10, 14, P.ink("granite", 0))
    s.rect(dx - 1.5, dy - 96, 3, 16, DARK(P))
    s.rect(dx - 6, dy - 90, 12, 3, DARK(P))
    if P.night:
        lights += [(tx + 18, y - 112), (x + 32, y - 20)]


def vocho(s, P, x, y, w):
    """A turquoise VW Beetle: one rounded body, a running board, two dark windows, wheels."""
    h = w * 0.42
    s.p(smooth_path([(x, y - h * 0.25), (x + w * 0.06, y - h * 0.55), (x + w * 0.3, y - h * 0.98), (x + w * 0.62, y - h),
                     (x + w * 0.86, y - h * 0.6), (x + w, y - h * 0.3), (x + w, y - h * 0.12), (x, y - h * 0.12)]),
        P.ink("ice", 0))
    s.p(smooth_path([(x + w * 0.62, y - h), (x + w * 0.86, y - h * 0.6), (x + w, y - h * 0.3), (x + w, y - h * 0.12),
                     (x + w * 0.7, y - h * 0.12)]), P.ink("palm", 2))
    s.p(smooth_path([(x + w * 0.3, y - h * 0.86), (x + w * 0.45, y - h * 0.9), (x + w * 0.45, y - h * 0.58),
                     (x + w * 0.24, y - h * 0.58)]), P["win"] if not P.night else P["lamp"])
    s.p(smooth_path([(x + w * 0.5, y - h * 0.9), (x + w * 0.62, y - h * 0.9), (x + w * 0.76, y - h * 0.6),
                     (x + w * 0.5, y - h * 0.58)]), P["win"] if not P.night else P["lamp"])
    for wx in (x + w * 0.22, x + w * 0.8):
        s.circle(wx, y - h * 0.1, h * 0.2, "#22222a")


def burro(s, P, x, y, h, facing=1):
    """A grey burro, h to the withers: compact body, thin legs, lowered head with long ears, pale muzzle."""
    f, u = facing, h / 100.0

    def Q(pts):
        return [(x + f * px * u, y - py * u) for px, py in pts]
    body, sh = P.ink("rock", 1), P.ink("rock", 2)
    for k, lg in enumerate([[(-40, 50), (-32, 50), (-34, 0), (-40, 0)], [(-26, 50), (-20, 50), (-22, 0), (-27, 0)],
                            [(24, 50), (32, 50), (31, 0), (25, 0)], [(36, 50), (42, 50), (42, 0), (37, 0)]]):
        s.p(path(Q(lg)), sh if k in (1, 3) else body)
    s.p(smooth_path(Q([(-48, 70), (-42, 96), (0, 100), (40, 98), (52, 80), (44, 48), (-20, 46), (-46, 52)])), body)
    s.p(smooth_path(Q([(36, 92), (58, 100), (82, 84), (92, 60), (80, 54), (64, 74), (40, 78)])), body)   # neck+head
    s.p(path(Q([(62, 98), (66, 132), (72, 132), (70, 98)])), sh)                                        # ears
    s.p(path(Q([(72, 96), (82, 128), (88, 126), (78, 94)])), sh)
    s.p(smooth_path(Q([(84, 66), (96, 62), (94, 54), (84, 54)])), P.ink("sand", 0))                  # muzzle
    s.rect(*Q([(-22, 116)])[0], 44 * u, 16 * u, P.ink("sand", 0))                                       # maize load


def burro_and_man(s, P, x, y, lt):
    with g.mark(s, "campesino", "people"):
        burro(s, P, x, y, 46, facing=1)
        g.person(s, P, x + 70, y + 4, 62, coat=P.ink("wall", 0) if not P.night else P.ink("wall", 1), pack=False,
                 light=lt)
        s.p(smooth_path([(x + 54, y - 57), (x + 70, y - 66), (x + 86, y - 57), (x + 70, y - 54)]), P.ink("sand", 0))  # sombrero


def build(mode, W, H):
    P = g.palette(mode, **tod_over(mode))
    s = g.Svg(W, H)
    lt = -1
    g.sky(s, P, horizon=620)
    if P.night:
        g.night_sky(s, P, seed=17, n=210, ymax=540, moon_xy=(700, 120),
                    avoid=lambda x, y: math.hypot(x - 700, y - 120) < 90 or y > top(x) - 8)
    else:
        if mode != "dawn":  # c5: no cloud at dawn (its shade ink pushed dawn to 30 inks; clear dawn skies)
            g.cloud(s, P, 1360, 250, 260, 54, seed=41, name="cumulus-right", light=lt)
        g.birds(s, P, [(640, 300), (668, 290)], s=8, name="hawks")
    cone(s, P, lt)
    sierra_negra(s, P, lt)
    if P.night:
        # climbers leave Piedra Grande in the night: headlamps on the Jamapa glacier
        g.headlamps(s, P, [(SX - 120, SY + 190), (SX - 110, SY + 168), (SX - 100, SY + 150)])
    foothills(s, P, lt)
    vx = fields(s, P)
    lights = []
    # a farm line across the plain: poplars and eucalyptus, a hamlet with a chimney
    # c4 calm: the mid poplar pair, one eucalyptus and the right hamlet removed (whole minor elements)
    for k, x in enumerate((120, 150, 180, 1290, 1320, 1350)):
        poplar(s, P, x + (k % 2) * 6, 640 + (k % 3) * 3, 52 + 9 * ((k * 7) % 4), seed=k)
    for k, x in enumerate((420, 1080, 1500)):
        eucalyptus(s, P, x, 646, 110 + 20 * (k % 2), seed=k)
    for k, (x, ramp) in enumerate([(600, "granite"), (628, "wall")]):
        casa(s, P, x, 650, 24, 14, ramp, seed=k, tank=False, lights=lights)
    # the dirt track from the town toward the mountain, the vocho on it
    s.p(smooth_path([(700, 1100), (860, 900), (940, 760), (968, 670), (978, 610), (986, 610), (990, 670), (1000, 760),
                     (1020, 900), (1060, 1100)]), P.ink("sand", 1))
    with g.mark(s, "vocho", "trains"):
        vocho(s, P, 918, 812, 70)
    # maguey hedges along two field edges (rows of rosettes shrinking with distance, uneven gaps)
    r = random.Random(11)
    for (u, y0, y1) in [(-2.1, 760, 900)]:          # c4 calm: one short hedge only
        y = y0
        while y < y1:
            x = vx + u * (y - HOR + 6)
            hh = (y - HOR) * 0.12 + 3
            maguey(s, P, x, y, hh, seed=int(y))
            y += hh * r.uniform(1.4, 2.6)
    # Tlachichuca's edge (left): the church and painted houses in clusters, eucalyptus behind, a flag
    eucalyptus(s, P, 70, 900, 330, seed=21)
    eucalyptus(s, P, 470, 880, 250, seed=22)
    # c5 (audit-c4 #83/#97: a row of toy boxes on one ground line, a donkey as tall as a house): two clusters at
    # different depths -- one behind and left of the church, one stepping forward right of it -- houses at the
    # church's scale (a storey ~1.6 people), the burro and its man drawn at 0.8 about their feet
    back = [(-6, 890, 92, 60, "wall"), (78, 882, 76, 54, "ice"), (150, 896, 70, 50, "granite")]
    front = [(404, 930, 96, 66, "ice"), (520, 944, 84, 58, "wall"), (452, 972, 104, 70, "granite")]
    for k, (x, y, w, h, ramp) in enumerate(back):
        casa(s, P, x, y, w, h, ramp, seed=10 + k, lights=lights)
    church(s, P, 250, 900, lights)
    for k, (x, y, w, h, ramp) in enumerate(sorted(front, key=lambda c: c[1])):
        casa(s, P, x, y, w, h, ramp, seed=20 + k, lights=lights)
    g.flag(s, P, 380, 900, 150, [P["flag_green"], P["flag_white"], P["flag_red"]], vertical=True, w=54,
           name="mexican-flag", pole=DARK(P))
    s.add('<g transform="translate(700,906) scale(0.8) translate(-600,-890)">')
    burro_and_man(s, P, 600, 890, lt)
    s.add("</g>")
    # the near right: a big flowering maguey and its neighbours, a nopal
    maguey(s, P, 1380, 1000, 120, seed=5, quiote=True)
    maguey(s, P, 1530, 1010, 90, seed=6)
    maguey(s, P, 1250, 990, 60, seed=7)
    for (nx, ny, nr) in [(1500, 975, 34), (1478, 926, 26), (1526, 918, 24)]:
        s.p(smooth_path([(nx - nr * 0.6, ny), (nx - nr * 0.7, ny - nr), (nx, ny - nr * 1.7), (nx + nr * 0.7, ny - nr),
                         (nx + nr * 0.6, ny)]), P.ink("palm", 2))
    if P.night:
        with g.mark(s, "town-lights", "lights"):
            for (lx, ly) in lights:
                g.lamp(s, P, lx, ly, r=2.6)
            for lx in (150, 340, 560):
                g.lamp(s, P, lx, 950, r=3.2)
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    hours = (sys.argv[1],) if len(sys.argv) > 1 else ("noon", "night", "dawn")
    g.render_set(build, PEAK, hours=hours, wall_mode="noon" if "noon" in hours else None,
                 out=os.environ["GA_OUT"], layers=True)
