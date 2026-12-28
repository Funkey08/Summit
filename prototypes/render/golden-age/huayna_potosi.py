"""Huayna Potosí from the south shore of Laguna Milluni (dry season, June), as a golden-age travel poster (galib).

Run: export GA_OUT=$NIGHT/renders/golden-age; nice uv run --with numpy --with pillow --with skia-python python huayna_potosi.py
References: references/huayna-potosi/notes.md; ref-3 (the skyline: the snow pyramid on a broad dark rock massif,
snowy satellites on the left -- the Charquini side -- and the dark rock tower and long shoulder on the right; dry-season
glaciers on the pyramid only, ending high above bare moraine), ref-1 (the calm deep-blue lake mirroring the pyramid,
rust-stained stones in the shallows, brown puna hills both sides), ref-4 (llamas on the straw-gold shore: scale),
ref-5 (the copper-red and orange mine-stained water). Culture (_culture/notes.md): herders' adobe hut with a rusty
tin roof and a stone llama corral, the abandoned Milluni mine headframe by the lake, llamas with coloured ear tassels,
a cholita in bowler hat, pollera and striped aguayo, ichu and yareta, Andean gulls, Bolivia's red-yellow-green flag.
The skyline is hand-traced from ref-3 (ref px mapped by the summit point and one scale), summit at 60 % of the width.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402
from galib import path, smooth_path  # noqa: E402

PEAK = "huayna-potosi"
# ref-3 skyline, px in a 1000-wide crop (y from the crop top); summit (425, 30)
SXR, SYR, K = 425.0, 30.0, 1.8
SX, SY = 960.0, 226.0
REF = [(-120, 136), (-60, 126), (0, 112), (30, 120), (60, 122), (85, 134), (110, 139), (140, 134), (175, 127),
       (200, 112), (222, 100), (248, 91), (272, 87), (298, 92), (318, 100), (338, 86), (358, 74), (380, 56),
       (402, 40), (425, 30), (440, 37), (458, 45), (474, 50), (492, 47), (512, 62), (540, 72), (570, 82), (598, 98),
       (618, 90), (648, 80), (668, 76), (690, 88), (712, 100), (730, 104), (746, 97), (760, 95), (778, 108),
       (800, 125), (840, 145), (880, 160), (1000, 190)]
SKY = [(SX + (x - SXR) * K, SY + (y - SYR) * K) for x, y in REF]
WY = 652.0          # the lake's far waterline


def top(x):
    for (xa, ya), (xb, yb) in zip(SKY, SKY[1:]):
        if xa <= x <= xb:
            return ya + (yb - ya) * (x - xa) / max(1e-6, xb - xa)
    return SKY[0][1] if x < SKY[0][0] else SKY[-1][1]


def X(px):
    return SX + (px - SXR) * K


# ---- palettes: the altiplano (ochre, straw, slate grey, rust, deep blue), STYLE.md 2
DAY = dict(
    rock=g.ramp_from("#5c5c72", spread=0.36),          # dark blue-grey granite and slate
    granite=g.ramp_from("#8e6248", spread=0.3),        # rust/ochre streaks on the rock
    stone=g.ramp_from("#a8a29c", spread=0.3),          # pale grey moraine and scree
    hill=g.ramp_from("#9a7c50", spread=0.34),          # brown-olive puna hills
    sand=g.ramp_from("#c9a458", n=3, spread=0.26, hue_shift=0.0, sat_shift=-0.06),   # straw-gold near puna
    thatch=g.ramp_from("#e0bc64", spread=0.3, hue_shift=0.01, sat_shift=-0.02),  # ichu tussocks
    meadow=g.ramp_from("#5f7f3a", spread=0.34),        # yareta cushions and bofedal green
    earth=g.ramp_from("#b48462", spread=0.34),         # adobe walls
    tin=g.ramp_from("#9a6a52", spread=0.3),            # rusty corrugated iron
    roof=g.ramp_from("#c8643a", spread=0.3),           # mine-stained copper/rust water and stones
    water=g.ramp_from("#2e64a8", spread=0.4),          # deep altiplano blue
    wall=g.ramp_from("#e8e0d0", spread=0.3),           # llama wool (cream)
    wood=g.ramp_from("#7a5234", spread=0.36),          # llama wool (brown), headframe timber
    sky=["#13358e", "#2c5cb4", "#6a98d4", "#bcd4ea"],  # intense altiplano blue
    flag_red="#d52b1e", flag_yellow="#f9e300", flag_green="#007934",
)
NIGHT = dict(
    rock=["#3e4278", "#2e3266", "#22254f", "#171a3e"],
    granite=["#463e6c", "#38325e", "#2a264e", "#1e1c40"],
    stone=["#6a6ea0", "#5a5e92", "#464a7c", "#34386a"],
    hill=["#2e2e5c", "#26264e", "#1e1e44", "#161838"],
    sand=["#2a2a50", "#222246", "#1a1a3c"],
    thatch=["#4a4670", "#3a3860", "#2c2a50", "#201e42"],
    meadow=["#1e2a4a", "#18223e", "#121a34", "#0e142a"],
    earth=["#4a4270", "#3a3460", "#2c284e", "#201e40"],
    tin=["#3a3458", "#2e2a4c", "#24203e", "#1a1832"],
    roof=["#4a3458", "#3c2a4c", "#2e2040", "#221834"],
    water=["#263a7a", "#1a2c66", "#122052", "#0c163e"],
    wall=["#6a6c9c", "#55588a", "#40426e", "#2e3056"],
    wood=["#2e2a50", "#242044", "#1a1838", "#12102c"],
)


def tod_over(mode):
    if mode == "night":
        return dict(NIGHT)
    if mode == "dawn":
        d = {k: ([g.mix(c, "#ff9a7a", 0.18) for c in v] if isinstance(v, list) else v) for k, v in DAY.items()}
        d["sky"] = g._BASE["dawn"]["sky"]
        d["water"] = [g.mix(c, "#7a5a9a", 0.35) for c in DAY["water"]]
        return d
    return dict(DAY)


# ======================================================================== the massif
def massif(s, P, lt):
    sky_line = [(x, top(x)) for x in range(-20, 1625, 4)]
    body = sky_line + [(1620, WY + 20), (-20, WY + 20)]
    s.p(path(body), P.ink("rock", 1))
    cid = s.clip(path(body))
    s.add(f'<g clip-path="url(#{cid})">')
    # lit west faces and shaded east faces spur by spur (light from the left): each shade face hangs from the
    # skyline right of a peak; its left edge is the peak's spur, slanting down and out to the moraine, its right
    # edge leaves the next col diagonally (c1 draft: near-vertical edges read as a curtain of grey panels)
    rr = random.Random(5)
    MOR = 560

    def face(xa, xb, spur, ink, out=40, steps=5, notch=0.0):
        crest = [(x, top(x) - 2) for x in range(int(xa), int(xb) + 1, 6)]
        ya = top(xa)
        edge = []
        for k in range(steps, -1, -1):
            t = k / steps
            # c5: a notch step part-way down (a ledge where the face changes angle), so the boundary leans and breaks
            nx = notch if t >= 0.55 else 0.0
            edge.append((xa + spur * t + nx + rr.uniform(-7, 7) * t * (1 - t) * 2, ya + (MOR + 30 - ya) * t))
        s.p(path(crest + [(xb + out, MOR + 30)] + edge), ink)
    # c5 (audit-c4 #37: a curtain of tall similar facets, organ pipes): fewer, unequal faces leaning much more
    # (wide spurs), each broken by a notch; ochre streaks on the lit rock below
    face(X(272), X(318), 120, P.ink("rock", 2), notch=18)                  # the left satellite
    face(X(425), X(512), 230, P.ink("rock", 2), out=150, notch=-26)        # the summit pyramid's east face
    face(X(668), X(712), 150, P.ink("rock", 2), out=60, notch=22)          # the dark rock tower
    face(X(760), X(1000), 200, P.ink("rock", 2), out=0, notch=-30)         # the long east shoulder
    face(X(0), X(110), 70, P.ink("rock", 2), out=30)                       # the far-left Charquini ridge
    # (c5 draft: ochre streak parallelograms on the lit rock read as stuck-on patches; the moraine's ochre bands
    # carry the rust colour)
    # a few broad lit slabs on the west flanks (the low sun on pale slate), triangles under the skyline
    for xa, xb, foot in []:  # (c2: the lit slab was a 33rd ink; the snow carries the lit side)
        crest = [(x, top(x) - 2) for x in range(int(xa), int(xb) + 1, 6)]
        s.p(path(crest + [(foot + 34, MOR - 6), (foot - 30, MOR - 6)]), P.ink("rock", 0))
    # the pale moraine and scree apron under the glaciers: one band with a wavy top (no streak cones)
    # couloirs under the glacier tongues and on the shoulders: narrow at the top, widening to a blunt foot in the
    # moraine (STYLE.md 17), in the face's shade ink
    for xc, y0, lean in []:  # (c2 draft: thin couloirs from mid-face read as needles; the facets carry it)
        y1 = MOR + 20
        pts_l = [(xc + lean * t - (3 + 16 * t ** 0.8), y0 + (y1 - y0) * t) for t in (0, 0.3, 0.6, 1)]
        pts_r = [(xc + lean * t + (3 + 12 * t ** 0.8), y0 + (y1 - y0) * t) for t in (0, 0.3, 0.6, 1)]
        s.p(path(pts_l + pts_r[::-1]), P.ink("rock", 2))
    g.ledges(s, X(700), X(1000), top, P.ink("rock", 2), seed=3, n=4, depth=(60, 160), lean=0.08)
    g.ledges(s, X(0), X(200), top, P.ink("rock", 2), seed=8, n=3, depth=(50, 130), lean=0.05)
    mor = [(x, MOR - 8 + 16 * math.sin(x / 130.0) + 0.04 * abs(x - SX) + rr.uniform(-3, 3)) for x in range(-20, 1625, 40)]
    s.p(smooth_path(mor, close=False) + f" L1620,{WY + 30} L-20,{WY + 30} Z", P.ink("stone", 1))
    # rust/ochre mineral bands lying in the moraine (Milluni's ochre slopes), wavy, uneven lengths
    for xa, xb, dy in [(560, 900, 26), (1040, 1330, 40), (120, 420, 34)]:
        up = [(x, MOR + dy + 6 * math.sin(x / 50.0)) for x in range(xa, xb + 1, 20)]
        lo = [(x, y + 10 * math.sin(math.pi * (x - xa) / (xb - xa)) ** 0.6) for x, y in up[::-1]]
        s.p(smooth_path(up + lo), P.ink("granite", 0))
    # the low brown puna hills ringing the lake in front of the moraine (ref-1/ref-3), a wavy top, shaded east sides
    ph = [(x, 612 + 10 * math.sin(x / 90.0 + 1) + 8 * math.sin(x / 37.0)) for x in range(-20, 1625, 30)]
    s.p(smooth_path(ph, close=False) + f" L1620,{WY + 30} L-20,{WY + 30} Z", P.ink("hill", 1))
    for xa in (560, 900, 1150):
        s.p(path([(xa, 632), (xa + 50, 640), (xa + 150, WY + 30), (xa + 20, WY + 30)]), P.ink("hill", 2))
    s.add("</g>")

    # ---- dry-season glaciers: the summit pyramid's cap with blunt tongues down the west and south-west faces,
    # thin mantles on the left satellites; the right ridge stays bare rock (notes, ref-3)
    def depth(x):
        d = 18 + 120 * math.exp(-((x - (SX - 30)) / 150.0) ** 2) + 60 * math.exp(-((x - X(492)) / 80.0) ** 2)
        return d * min(1.0, max(0.05, (x - X(330)) / 50.0))
    cap = g.snow_cap(s, top, X(330), X(600), depth, P.ink("snow", 0), seed=4, tongue=(10, 34), width=(46, 90),
                     gap=(34, 60))
    cc = s.clip(path(cap))
    s.add(f'<g clip-path="url(#{cc})">')
    # one broad shade face on the pyramid's east side following the rock face's spur (two faces left a narrow lit
    # blade between them, STYLE.md 17)
    crest = [(x, top(x) - 2) for x in range(int(SX + 2), int(X(600)) + 1, 6)]
    s.p(path(crest + [(X(600) + 60, 600), (SX + 160, 600), (SX + 70, top(SX) + 130)]), P.ink("snow", 2))
    s.add("</g>")

    def depth2(x):
        return 6 + 46 * math.exp(-((x - X(272)) / 60.0) ** 2) * min(1.0, max(0.05, (x - X(205)) / 40.0)) \
            * min(1.0, max(0.05, (X(330) - x) / 30.0))
    cap2 = g.snow_cap(s, top, X(205), X(330), depth2, P.ink("snow", 1), seed=9, tongue=(8, 20), width=(30, 60),
                      gap=(34, 50))
    cc2 = s.clip(path(cap2))
    s.add(f'<g clip-path="url(#{cc2})">')
    crest = [(x, top(x) - 2) for x in range(int(X(272)), int(X(330)) + 1, 6)]
    s.p(path(crest + [(X(340), 520), (X(290), 520)]), P.ink("snow", 2))
    s.add("</g>")


def far_range(s, P):
    # a far light range at the left behind the Charquini ridge (silhouette only)
    pts = [(-20, 400), (60, 378), (120, 392), (190, 360), (250, 384), (320, 396), (420, 420), (420, 700), (-20, 700)]
    s.p(path(pts), P.ink("far", 1))


# ======================================================================== the puna hills and the mine
def hills(s, P, lt, road_on=True):
    rr = random.Random(21)
    # the left puna hill (brown-olive) hiding the massif's foot, with a stone wall and the Zongo road
    # c5 (audit-c4 sev 1: the lake was a ruled rectangle laid over this hill): the hill's foot is now the lake's
    # broken west shoreline, stepping down-left from the toe at the far waterline to the hut's bay
    lh = [(-20, 452), (80, 462), (180, 488), (280, 520), (380, 556), (480, 590), (580, 618), (700, 640), (790, 650),
          (812, 655), (760, 660), (690, 664), (640, 672), (560, 676), (500, 690), (430, 694), (370, 706),
          (300, 712), (240, 728), (160, 734), (90, 748), (-20, 756)]
    s.p(smooth_path(lh), P.ink("hill", 1))
    hc = s.clip(smooth_path(lh))
    s.add(f'<g clip-path="url(#{hc})">')
    # a shaded east flank (light from the left) and darker scree gullies narrow at the top, blunt at the foot
    s.p(smooth_path([(200, 500), (420, 568), (640, 630), (800, 660), (800, 770), (300, 770)]), P.ink("hill", 2))
    # the Zongo road: a cut track zigzagging down the hill, its shaded bank under the lit tread (audit-c4: a thin
    # pale stroke); it ends at the shore track above the bay
    road = [(150, 520), (330, 566), (230, 600), (470, 646), (610, 662)]
    for (xa, ya), (xb, yb) in (zip(road, road[1:]) if road_on else []):
        s.p(path([(xa, ya + 6), (xb, yb + 6), (xb, yb + 15), (xa, ya + 14)]), P.ink("hill", 3))
        s.p(path([(xa, ya - 2), (xb, yb - 2), (xb, yb + 8), (xa, ya + 7)]), P.ink("stone", 1))
    s.add("</g>")
    # the right low puna hill with the mine tailings (ochre) and the Milluni headframe
    # c5: its foot is the lake's broken east shoreline (spits and a small cove), no longer a flat line under water
    rh = [(1150, 656), (1190, 646), (1260, 628), (1360, 604), (1460, 590), (1540, 578), (1620, 570), (1620, 728),
          (1560, 722), (1500, 714), (1452, 716), (1400, 702), (1340, 684), (1290, 678), (1236, 672), (1196, 664)]
    s.p(smooth_path(rh), P.ink("hill", 0))
    rc = s.clip(smooth_path(rh))
    s.add(f'<g clip-path="url(#{rc})">')
    s.p(smooth_path([(1236, 700), (1290, 652), (1336, 640), (1376, 650), (1440, 712), (1300, 716)]), P.ink("granite", 0))
    s.p(smooth_path([(1500, 590), (1620, 580), (1620, 740), (1520, 740), (1470, 640)]), P.ink("hill", 2))
    s.add("</g>")


def mine(s, P, lt):
    """The abandoned Milluni tin mine on the far shore: a timber headframe (the landmark) and roofless stone
    buildings (lit fronts, shaded sides, dark openings)."""
    hx, hy = 1330, 640
    dk = P.ink("wood", 2)
    # the headframe: two legs, a back-stay, the sheave wheel on top (all >= 2 px thick)
    s.p(path([(hx - 16, hy), (hx - 4, hy - 64), (hx + 2, hy - 64), (hx - 10, hy)]), dk)
    s.p(path([(hx + 14, hy), (hx + 2, hy - 64), (hx + 8, hy - 64), (hx + 20, hy)]), dk)
    s.p(path([(hx + 4, hy - 60), (hx + 48, hy), (hx + 42, hy), (hx + 2, hy - 54)]), dk)
    s.rect(hx - 12, hy - 36, 26, 3.2, dk)
    s.circle(hx + 3, hy - 66, 7.5, dk)
    s.circle(hx + 3, hy - 66, 3.2, P.ink("hill", 0))
    # the engine house and two roofless stone shells
    for x, w, h in [(1256, 40, 24), (1372, 30, 18), (1408, 22, 14)]:
        g.house(s, P, x, hy + 4, w, h, roof="none", wall="hill", wins=0 if P.night else (2 if w > 30 else 1), door=False,
                seed=x, light=lt)


# ======================================================================== the near shore
def yareta(s, P, x, y, w, seed, lt):
    """A yareta cushion: one rock-hard lumpy mound, lit on its sun side (one outline + one lit cap)."""
    r = random.Random(seed)
    h = w * r.uniform(0.38, 0.5)
    top_ = []
    n = 6
    for i in range(n + 1):
        t = i / n
        top_.append((x - w / 2 + w * t, y - h * math.sin(math.pi * (0.06 + 0.88 * t)) ** 0.7 * r.uniform(0.9, 1.06)))
    s.p(smooth_path([(x - w / 2 - 2, y)] + top_ + [(x + w / 2 + 2, y)]), P.ink("meadow", 2))
    lit = top_[:4] if lt < 0 else top_[3:]
    s.p(smooth_path(lit + [(px + (6 if lt < 0 else -6), py + h * 0.32) for px, py in lit[::-1]]), P.ink("meadow", 0))


def ichu(s, P, x, y, h, seed, lt):
    """An ichu tussock as ONE soft fountain outline (blade tips drooping outward), its shade side one plane."""
    # c4: the fountain outline was the same haystack stamp as Cotopaxi's (balance c3, style c3 sev 2); now
    # galib.tussock's puna habit: a low shade mound and unequal thin blade fans, each clump its own seed
    g.tussock(s, x, y, h * 0.8, P.ink("thatch", 0), P.ink("thatch", 2), seed=seed * 7 + 3, light=lt, culture="puna")


def llama(s, P, x, y, h, coat, facing=1, tassel=None, lt=-1, kind="llama"):
    """A llama (or alpaca: rounder, woollier, shorter neck) h units to the head: one silhouette in its coat ramp,
    the far legs and belly in shade, coloured ear tassels (Aymara herders' mark)."""
    f = facing
    u = h / 100.0

    def T(pts):
        return [(x + f * px * u, y - py * u) for px, py in pts]
    lit, sh = P.ink(coat, 0 if coat in ("wall", "earth") else 1), P.ink(coat, 2)
    neck_top = 104 if kind == "llama" else 88
    # c2: real llama proportions (a deep woolly body, legs under half the height, a thick upright neck; thin legs
    # under a flat body read as little tables): far legs (shade), body, near legs, neck and head (lit)
    for lx in (-22, 22):
        s.p(path(T([(lx - 5, 50), (lx + 5, 50), (lx + 4, 0), (lx - 3, 0)])), sh)
    body = [(-38, 52), (-40, 66), (-32, 78), (-6, 82), (18, 80), (30, 72), (32, 56), (24, 44), (-4, 42), (-30, 44)]
    if kind == "alpaca":
        body = [(-38, 46), (-42, 62), (-32, 80), (0, 86), (26, 80), (34, 64), (30, 46), (20, 38), (-26, 38)]
    s.p(smooth_path(T(body)), lit)
    for lx in (-30, 12):
        s.p(path(T([(lx - 5, 50), (lx + 5, 50), (lx + 4, 0), (lx - 3, 0)])), lit)
    neck = [(12, 72), (30, 74), (38, neck_top - 14), (40, neck_top), (24, neck_top), (22, neck_top - 16), (10, 70)]
    s.p(smooth_path(T(neck)), lit)
    head = [(22, neck_top - 4), (28, neck_top + 5), (48, neck_top - 1), (48, neck_top - 9), (30, neck_top - 12)]
    s.p(smooth_path(T(head)), lit)
    ears = [(24, neck_top + 2), (27, neck_top + 15), (32, neck_top + 3)]
    s.p(path(T(ears)), lit)
    # the shaded underside of the body (one plane, light from above-left)
    s.p(smooth_path(T([(-38, 54), (-30, 46), (-4, 44), (24, 46), (32, 56), (16, 54), (-20, 56)])), sh)
    if tassel:
        tx, ty = T([(30, neck_top + 8)])[0]
        s.rect(tx - 2.5, ty, 5, 5, tassel)


def cholita(s, P, x, y, h, lt):
    """An Aymara herder (cholita): bowler hat, two long braids, a wide layered pollera skirt and a striped aguayo
    cloth bundle on her back, at poster scale."""
    u = h / 100.0
    skirt = P["flag_red"] if not P.night else g.mix("#c0304a", "#1a1e52", 0.6)
    skirt2 = g.mix(skirt, "#000000", 0.25)
    shawl = P.ink("wood", 2)
    skin = P.ink("earth", 2)
    hat = P.ink("rock", 3)
    # pollera: a wide bell, its hem band darker
    s.p(path([(x - 26 * u, y), (x - 18 * u, y - 46 * u), (x + 18 * u, y - 46 * u), (x + 26 * u, y)]), skirt)
    pass  # (c2: no hem band: one ink fewer)
    # shawl and torso
    s.p(path([(x - 16 * u, y - 44 * u), (x - 12 * u, y - 74 * u), (x + 12 * u, y - 74 * u), (x + 16 * u, y - 44 * u)]),
        shawl)
    # the aguayo bundle on her back: stripes of bright colours (rect bands >= accent)
    bx = x + (-16 * u if lt < 0 else 4 * u)
    cols = [P["flag_red"], P["flag_yellow"], P["flag_green"], P["flag_red"], shawl] if not P.night else \
        ["#3a2448", "#4a4458", "#1a3040", "#3a2a3e", "#1c2050"]
    bw, bh = 14 * u, 26 * u
    for k, c in enumerate(cols):
        s.rect(bx - 2 * u, y - 72 * u + k * bh / 5, bw, bh / 5 + 0.3, c)
    # head, braids, bowler hat
    s.circle(x, y - 81 * u, 7 * u, skin)
    s.rect(x - 7 * u, y - 80 * u, 3 * u, 22 * u, hat)
    s.rect(x + 4 * u, y - 80 * u, 3 * u, 22 * u, hat)
    s.rect(x - 11 * u, y - 87 * u, 22 * u, 3 * u, hat)
    s.p(f"M{x - 7 * u:.1f},{y - 87 * u:.1f} A{7 * u:.1f},{8 * u:.1f} 0 0 1 {x + 7 * u:.1f},{y - 87 * u:.1f} Z", hat)
    # feet
    s.rect(x - 8 * u, y - 2 * u, 6 * u, 3 * u, hat)
    s.rect(x + 3 * u, y - 2 * u, 6 * u, 3 * u, hat)


def hut(s, P, lt):
    """The herders' adobe hut with a rusty corrugated-iron shed roof, a stone llama corral, the Bolivian flag.
    Returns lit window centres (night)."""
    x, y, w = 120, 800, 118
    # c2: a second, older hut with an ichu-thatch roof beside a low dry-stone corral wall (a ring read as a tray):
    # the herders' cluster of two
    lights2 = g.house(s, P, 300, 792, 74, 44, roof="gable", wall="earth", roofk="thatch", pitch=0.36, eave=0.14,
                      side=0.3, wins=1, door=True, seed=11, light=lt)
    lights = g.house(s, P, x, y, w, 64, roof="shed", wall="earth", roofk="tin", pitch=0.26, eave=0.1, side=0.34,
                     wins=1, door=True, seed=7, light=lt)
    # tin ribs on the lit roof plane: two lines of light (poster detail, not texture)
    for k in (0.3, 0.65):
        s.rect(x - 8 + w * k, y - 64 - w * 0.13 * 0.9, 2.5, w * 0.1, P.ink("tin", 0))
    g.smoke(s, P, x + w * 0.8, y - 64 - 12, h=46, seed=3, name="hut-smoke")
    g.flag(s, P, x - 26, y, 120, [P["flag_red"], P["flag_yellow"], P["flag_green"]], vertical=False, w=46,
           name="bolivian-flag")
    return lights + lights2


def build(mode, W, H):
    P = g.palette(mode, **tod_over(mode))
    s = g.Svg(W, H)
    lt = -1
    m0 = s.mark()
    g.sky(s, P, horizon=640)
    if P.night:
        g.night_sky(s, P, seed=11, n=200, ymax=560, moon_xy=(700, 150),
                    avoid=lambda x, y: math.hypot(x - 700, y - 150) < 90 or y > top(x) - 8)
    else:
        # midday cumulus building behind the east shoulder (drawn before the massif so the ridge cuts it)
        g.cloud(s, P, 1430, 330, 300, 70, seed=12, name="ridge-cumulus", light=lt)
        g.cloud(s, P, 1250, 170, 170, 34, seed=27, name="high-cumulus", light=lt, tone=0)
    far_range(s, P)
    massif(s, P, lt)
    hills(s, P, lt, road_on=False)
    # the lake mirrors the sky, the pyramid and the hills (calm dry-season morning), tinted to the deep blue
    # (c5: the mine is drawn after the mirror only; its mirrored headframe hung below the new shoreline)
    g.lake(s, P, WY, H=H, mirror_from=m0, tint_alpha=0.5 if not P.night else 0.55)
    # c5 (audit-c4 sev 1): the lake sits IN its basin: the two near hills and the mine are drawn again over the
    # water, their feet the broken shorelines, so only their tops' reflections show in the open water
    hills(s, P, lt)
    mine(s, P, lt)
    # the far shore between them: a low foreshore with small spits and coves (never one ruled waterline)
    rs = random.Random(52)
    fs = [(780, WY - 3)]
    x = 780
    while x < 1200:
        x += rs.uniform(22, 48)
        fs.append((x, WY + rs.choice([1.5, 3, 5, 8])))
    s.p(path(fs + [(1200, WY - 3)]), P.ink("hill", 1))
    rr = random.Random(41)
    # the copper-red / orange mine staining in the shallows (ref-5), hugging the right near shore
    s.p(smooth_path([(820, 800), (900, 772), (1060, 760), (1240, 756), (1400, 748), (1620, 744), (1620, 800)]),
        P.ink("roof", 1))
    pass  # (c2: one stain ink)
    if P.night:
        g.glints(s, P, 700, WY + 8, 780, 30, 120, seed=5, name="moon-glints", n=16)
    else:
        g.glints(s, P, 880, WY + 30, 770, 60, 240, seed=5, name="sun-glints", n=14)
    # the near shore: straw-gold puna with a bofedal green tongue where a stream comes in (left)
    near = [(-20, 786), (200, 780), (420, 790), (640, 784), (860, 796), (1080, 790), (1300, 798), (1620, 792)]
    s.p(smooth_path(near, close=False) + f" L1620,{H + 10} L-20,{H + 10} Z", P.ink("sand", 1))
    s.p(smooth_path([(-20, 900), (400, 912), (800, 904), (1200, 916), (1620, 906)], close=False)
        + f" L1620,{H + 10} L-20,{H + 10} Z", P.ink("sand", 2))
    s.p(smooth_path([(480, 792), (560, 786), (660, 790), (700, 800), (620, 808), (520, 806)]), P.ink("meadow", 0))
    # gulls over the water
    if not P.night:
        g.birds(s, P, [(820, 560), (850, 548), (880, 566)], s=8, name="andean-gulls")
    lights = hut(s, P, lt)
    # rust-stained stones at the waterline (ref-1)
    for k, (x, y, r) in enumerate([(700, 806, 12), (760, 812, 8), (930, 806, 10), (1520, 806, 14)]):
        g.boulder(s, x, y, r, P.ink("roof", 1), P.ink("roof", 2), seed=k, light=lt)
    # yareta cushions and ichu tussocks: few, big clumps at the sides (calm foot in the middle)
    items = [("y", 40, 880, 70), ("i", 200, 862, 40), ("i", 300, 900, 56), ("y", 470, 846, 46), ("i", 560, 838, 30),
             ("i", 1100, 850, 34), ("y", 1380, 870, 62), ("i", 1480, 900, 58), ("i", 1560, 852, 40),
             ("i", 80, 990, 80), ("y", 1520, 1000, 90), ("i", 1420, 1010, 70), ("i", 180, 1020, 64)]
    for k, (kind, x, y, sz) in enumerate(sorted(items, key=lambda it: it[2])):
        if kind == "y":
            yareta(s, P, x, y, sz * 1.4, seed=k, lt=lt)
        else:
            ichu(s, P, x, y, sz, seed=k, lt=lt)
    # the herd on the near shore (llama ~ 1.8 m to the head, the hut's 2.2 m wall taller at the same distance),
    # and the cholita herding them
    with g.mark(s, "herd", "animals"):
        # c4: grouped 2 + 2 + 1 at different depths (style c3 sev 2: an evenly spaced parade row)
        llama(s, P, 690, 836, 66, "wood", facing=1, tassel=P["flag_red"], lt=lt)
        llama(s, P, 752, 842, 70, "earth", facing=-1, tassel=P["flag_yellow"], lt=lt)
        llama(s, P, 1010, 874, 88, "rock", facing=1, tassel=P["flag_red"], lt=lt)
        llama(s, P, 1080, 884, 74, "earth", facing=1, tassel=P["flag_green"], lt=lt, kind="alpaca")
        llama(s, P, 1230, 906, 108, "wood", facing=-1, tassel=P["flag_yellow"], lt=lt)
    with g.mark(s, "cholita", "people"):
        cholita(s, P, 1360, 892, 96, lt)
    if P.night:
        with g.mark(s, "hut-lamp", "lights"):
            for (lx, ly) in lights:
                g.lamp(s, P, lx, ly, r=3.0)
        g.streaks(s, P, [(lx, ly, 0.6) for lx, ly in lights], WY, H=H, name="hut-streaks")
        # headlamps on the summit ridge (the normal route tops out on the ridge right of the summit)
        g.headlamps(s, P, [(X(470), top(X(470)) + 10), (X(492), top(X(492)) + 12), (X(512), top(X(512)) + 16)])
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    hours = tuple(sys.argv[1:]) or ("noon", "night")
    g.render_set(build, PEAK, hours=hours, wall_mode="noon" if "noon" in hours else None,
                 out=os.environ["GA_OUT"], layers=True)
