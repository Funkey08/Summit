"""Table Mountain from Bloubergstrand, across Table Bay, as a golden-age travel poster (rebuilt to the Matterhorn standard).

Run (from prototypes/render/golden-age): GA_OUT=<dir> nice uv run --with numpy --with pillow --with skia-python python table_mountain.py
References: references/table-mountain/notes.md, ref-1/ref-2 (the long dead-flat table between Devil's Peak and Lion's
Head, the city at its foot, anchored ships, Blouberg's surf, black shale rocks and dune fynbos).

Design frame 1600 x 1025 (app = 0.8 x). The silhouette is hand-traced from ref-2 and enlarged into the poster's hero
(the table top at y ~322 = 0.31 of the app height, the massif meeting the city at y 632 = 0.62); the plateau stays
about 2.3x wider than its height above the sea. A January (summer) afternoon: sun high behind-right of the viewer,
so right-facing planes are lit. No clouds tonight (the tablecloth comes with a later shared cloud pass).
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402
from s3marks import mopen, mclose  # noqa: E402
from poster import Svg, path, smooth_path, stars, render_all  # noqa: E402
import matterhorn_anim as MA  # noqa: E402  (ripple lenses)
import table_mountain_kit as TK  # noqa: E402
import table_mountain_anim as TA  # noqa: E402

TAU = 2 * math.pi
SEA = 632.0          # the far shore: where the massif and the city meet the bay
FRAME = (1.0, 0.0)   # identity: the table's centre (x 808) already sits at 0.505 of the view, Lion's Head inside

# ---- the animation contract (export_anim_look.py)
ANIM = {}
LOOP = 36.0
FRAMES = {"surf": (12, 4), "ship-smoke": (24, 10)}
for _k in range(3):
    FRAMES[f"restio-{_k}"] = (24, 10)
KITE_Y = 838.0
KITE_STILL = 1180.0
KITE_SPAN = (110.0, 1770.0)   # starts behind the dune bank (framing mass, drawn after), leaves past x = 1600
VEHICLES = {"kitesurfer": {"still": (KITE_STILL, KITE_Y), "start": (KITE_SPAN[0], KITE_Y), "end": (KITE_SPAN[1], KITE_Y),
                           "period": 36.0, "mirror_y": None, "frames": (12, 4)}}   # the kite bobs on its lines
PROBE = set()
# sheen strokes on the bay (x, y, length): long, thin, few; each drifts as its own sprite
SHEEN = [(250, 676, 110), (640, 706, 150), (1000, 684, 90), (1430, 698, 120), (870, 742, 70)]
MOTION = {f"sheen-{k}": {"type": "bob", "ax": (9, 12, 7, 10, 8)[k], "ay": 0, "period": (7.2, 7.2, 3.6, 7.2, 3.6)[k],
                         "phase": round((k * 0.37) % 1, 3)} for k in range(len(SHEEN))}
MOTION["city-lights"] = {"type": "twinkle", "period": 3.6, "min": 0.72, "max": 1.0}
MOTION["harbour-lights"] = {"type": "twinkle", "period": 7.2, "min": 0.75, "max": 1.0}
MOTION["ship-lights"] = {"type": "twinkle", "period": 7.2, "min": 0.8, "max": 1.0}
MOTION["kelp-gulls"] = {"type": "static"}


def mirror_tint(mode):
    return PAL[mode]["sea_far"], 0.0


# ---- the hand-traced skyline (design units), from ref-2: Devil's Peak, the saddle, the dead-flat front table with
# Maclear's Beacon at its left end and the Platteklip notch centre-right, the step down at the right end
SKY = [(-20, 578), (40, 548), (110, 508), (170, 470), (215, 444), (262, 420), (300, 394), (326, 370), (342, 358),
       (352, 352), (361, 356), (374, 367), (392, 381), (410, 388), (428, 383), (442, 366), (450, 340), (458, 325),
       (466, 322), (512, 322), (519, 318.5), (541, 318.5), (548, 321.5), (702, 321.5), (708, 323), (884, 323),
       (890, 327.5), (897, 327.5), (903, 323), (1000, 323), (1006, 324.5), (1150, 324.5), (1158, 327), (1166, 336),
       (1174, 352), (1184, 374), (1196, 398), (1208, 430), (1222, 470), (1238, 520), (1254, 580), (1262, 650)]
# the back table / Twelve Apostles beyond Kloof Nek, paler with distance
BACK = [(1150, 340), (1176, 360), (1198, 394), (1222, 416), (1248, 436), (1274, 458), (1298, 478), (1322, 498),
        (1346, 520), (1374, 560), (1400, 650)]
# Lion's Head (a crisp cone) and Signal Hill trailing off to the right edge
LION = [(1192, 650), (1218, 586), (1246, 544), (1270, 516), (1290, 496), (1304, 482), (1316, 467), (1326, 457),
        (1336, 452), (1346, 454), (1358, 466), (1374, 486), (1398, 510), (1428, 527), (1462, 537), (1500, 544),
        (1540, 552), (1580, 561), (1630, 572)]
TOP = 322.0
HERO_K = 1.06              # the massif's poster enlargement about HERO_C (table top 322 -> ~303 = y 0.296)
HERO_C = (808.0, 632.0)
GULLIES = [(578, 0.5, 0), (716, 0.8, 0), (893, 1.0, 1), (1066, 0.45, 0)]   # (x, depth, Platteklip)


def _night(c, t=0.72, ink="#121646"):
    return TK.mix(c, ink, t)


_NOON = dict(
    sky=[(0, "#1d3a8c"), (0.5, "#4f82c8"), (0.85, "#a9c9e4"), (1, "#dbe8ee")],
    # Table Mountain sandstone, blue-grey from 18 km of haze
    rock_lit2="#adb5c7", rock_lit="#9aa3b9", rock_mid="#808aa3", rock_dark="#68728f", rock_deep="#555f80",
    back="#6f7a8e", back_lit="#7a8599",
    # summer fynbos (season inks), hazed at 18 km: dry olive lit, blue-olive shade, a darker foot band of pines
    fyn_lit="#788070", fyn_mid="#646d66", fyn_shade="#525b6c", fyn_foot="#505b62", pine="#2c3838", pine_lit="#4a5a4c",
    trunk="#2a2a2e",
    # city
    house="#eee7d8", house2="#efdfbd", house3="#e1dfda", house_sh="#c9c2b6", roof1="#b9705a", roof2="#8a8e9a", tower="#e8e6e0", tower_sh="#aeb4c2",
    tower_mid="#8d9ab0", glass="#9fb2c6", glass_sh="#76869e", crane="#b25444", crane_sh="#7e3c34", crane_mid="#97473b",
    # Bo-Kaap: muted pastels (hazed at 13 km), a few blocks on the slope
    bokaap=["#d7a3b2", "#bccb94", "#9cc4bf", "#dcc88e"], ribbon="#dcd6ca", garden="#5f6a58",
    # sea
    sea=[(0, "#1d4a92"), (0.3, "#255f9f"), (0.62, "#2c86a6"), (1, "#45b2ae")], sea_far="#1d4a92", sheen="#8cc4dc",
    foam="#ffffff", foam2="#e4f2f4", foam_sh="#c9e6ea", curl="#2b9a9e", wash="#eaf6f2", wash_edge="#ffffff",
    # ships
    hull="#2b3142", ship_red="#b8483c", deck="#4a5366", white="#f6f4ee", white_sh="#c6c8d2", funnel="#2b3142",
    # beach (season inks)
    wet="#d2bf99", sand="#efe3c6", sand2="#e4d5b3",
    # the framing mass: dune bank, dune scrub, restios, black shale
    dune="#38422f", dune_lit="#4b5538", dune_mid="#465036", scrub="#56634a", scrub_lit="#7a8862", restio="#5e4a2c", restio_lit="#8c7140",
    seed="#a0703c", shale="#1f1f27", shale_mid="#33343f", shale_lit="#5a5c6a",
    fig="#5f7a3c", fig_lit="#8aa552", flower="#e2559a", flower_c="#f6d24a", shell="#fbf6ec", shell_sh="#d8cbb4",
    kelp="#4e3e22", kelp_lit="#7a6234",
    bird="#262838", win="#ffd27a", win2="#ffe9b0",
    kite="#ef5a2a", kite_sh="#b8401c", kite_lit="#ff8a4c", suit="#1b1d28", suit_lit="#3a3e52", board="#2a2d3a",
    line="#2a2c3a", spray="#ffffff", spray_sh="#cfe9ec",
)


def _make_night():
    n = {}
    for k, v in _NOON.items():
        if isinstance(v, str):
            n[k] = _night(v)
        elif isinstance(v, list) and v and isinstance(v[0], str):
            n[k] = [_night(x, 0.74) for x in v]   # no brighter than the rest of the city at night
        else:
            n[k] = v
    n.update(
        sky=[(0, "#070a26"), (0.55, "#1a1d55"), (0.9, "#323475"), (1, "#3f3f80")],
        # the face stays a readable dark blue-grey, its planes a step apart
        rock_lit2="#383f6a", rock_lit="#30365f", rock_mid="#282d55", rock_dark="#21254b", rock_deep="#1a1d42",
        back="#30346a", back_lit="#3a3f78",
        fyn_lit="#2a3058", fyn_mid="#22284e", fyn_shade="#1b2044", fyn_foot="#151a3a", pine="#0f1330", pine_lit="#1c2244",
        sea=[(0, "#0f1446"), (0.4, "#141c56"), (1, "#1a2a66")], sea_far="#0f1446", sheen="#3a4890",
        foam="#8890c8", foam2="#6a72ac", foam_sh="#565e98", curl="#243070", wash="#6a72ac", wash_edge="#8890c8",
        wet="#2a2a56", sand="#3a3a6a", sand2="#33335f",
        dune="#12162e", dune_lit="#1c2140", dune_mid="#171b36", scrub="#1a2040", scrub_lit="#283058", shale="#0a0b1c", shale_mid="#141630",
        shale_lit="#262a4c", white="#7a7eb4", white_sh="#5a5e94",
        win="#ffcf6a", win2="#ffe6a6", kite="#6a2e44",
        house="#3a3c70", house2="#3e3d6c", house3="#363a6c", house_sh="#2c2e5e", tower="#3e4276", tower_sh="#2c2f60", tower_mid="#34376a",
        glass="#363a70", glass_sh="#282b5a", ribbon="#2e3062", kite_sh="#4a2034", kite_lit="#8a3e58", spray="#8890c8",
        spray_sh="#5a6298", flower="#6a3a70", flower_c="#8a7a5a", shell="#7276a8",
    )
    return n


PAL = {"noon": _NOON, "night": _make_night()}
PAL["dusk"] = PAL["noon"]   # the wallpaper uses the noon scene (no dusk drawing tonight)


def build(mode, W, H):
    c = PAL[mode]
    night = mode == "night"
    s = Svg(W, H)
    s.rect(-20, -20, W + 40, SEA + 24, s.vgrad(c["sky"], 0, SEA))
    moon = (1210, 150)
    if night:
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(16), 110, 430, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80)
        s.circle(*moon, 47, "#c9c3ef", 'fill-opacity="0.14"')
        s.circle(*moon, 40, "#fbf3d6")

    # ---- the massif, scaled by HERO_K about the table's centre on the city line (x and y together: the true shape)
    s.add(f'<g transform="translate({HERO_C[0]},{HERO_C[1]}) scale({HERO_K}) translate({-HERO_C[0]},{-HERO_C[1]})">')
    # ---- the back table beyond Kloof Nek (paler with distance)
    s.p(path(BACK + [(1400, 660), (1140, 660)]), c["back"])
    s.p(path([(1198, 394), (1222, 416), (1248, 436), (1274, 458), (1298, 478), (1292, 494), (1258, 468), (1224, 440),
              (1204, 420)]), c["back_lit"])

    # ---- the main massif: Devil's Peak, the saddle, the front table
    md = path(SKY + [(1262, 660), (-20, 660)])
    s.p(md, c["fyn_mid"])
    mc = s.clip(md)
    s.add(f'<g clip-path="url(#{mc})">')
    # Devil's Peak's long left flank turned from the light: one broad shade plane
    s.p(path([(300, 394), (262, 420), (215, 444), (170, 470), (110, 508), (40, 548), (-20, 578), (-20, 660), (150, 660),
              (226, 580), (282, 500), (318, 452), (324, 430)]), c["fyn_shade"])
    # the cliff band's foot: a blunt buttress foot between each pair of gullies, at uneven depths
    gx = [456] + [g[0] for g in GULLIES] + [1166]
    # each buttress foot its own shape: a stepped, uneven angular edge (even scallops read as a curtain hem)
    FOOT = [[(0.06, 98), (0.3, 132), (0.48, 126), (0.7, 142), (0.9, 112)],
            [(0.08, 104), (0.35, 118), (0.55, 138), (0.78, 136), (0.94, 106)],
            [(0.05, 96), (0.22, 124), (0.4, 120), (0.62, 146), (0.84, 140), (0.95, 108)],
            [(0.06, 104), (0.3, 140), (0.52, 134), (0.72, 120), (0.92, 110)],
            [(0.1, 100), (0.45, 128), (0.8, 116), (0.95, 104)]]
    feet = []
    for (a, b), fp in zip(zip(gx, gx[1:]), FOOT):
        feet += [(a + (b - a) * f, TOP + d) for f, d in fp]
    # the talus and fynbos under the cliffs: a few broad spurs, each a lit face turned right of its crest, the crest
    # starting narrow under a buttress foot and broadening downward; one darker groove under Platteklip
    for (cx, fy, w1, w2, kink) in [(536, 126, 70, 120, 14), (836, 136, 96, 150, -10), (1004, 136, 66, 110, 18)]:
        s.p(path([(cx - 3, TOP + fy - 6), (cx + 12, TOP + fy - 6), (cx + w1, TOP + fy + 60), (cx + w2, 640),
                  (cx + kink + 4, 640), (cx + kink, TOP + fy + 70)]), c["fyn_lit"])
    # the saddle between Devil's Peak and the table, in front light
    s.p(path([(392, 381), (410, 388), (428, 383), (442, 366), (450, 340), (458, 325), (468, 410), (500, 520), (520, 640),
              (440, 640), (404, 500), (384, 420)]), c["fyn_lit"])

    # the cliff band: pale blue-grey sandstone, the top ~38% of the face, its foot in blunt buttress feet
    band = [(456, 330)] + [(x, y) for x, y in SKY if 456 <= x <= 1166] + [(1166, 336), (1174, 352), (1180, 380), (1172, 410),
                                                                          (1160, TOP + 104)]
    band += sorted(feet, key=lambda p: -p[0])
    band += [(456, TOP + 100), (450, 380)]
    bd = path(band)
    s.p(bd, c["rock_mid"])
    bc = s.clip(bd)
    s.add(f'<g clip-path="url(#{bc})">')
    # buttress planes: each turns a broad lit face to the right with a slanted, stepped left edge (no columns);
    # its upper right corner catches the most light
    br = random.Random(14)
    # the palest tone only on three buttresses, each a different shape (one per buttress read as pasted patches)
    CAPS = [(0.42, 30, 52), None, (0.3, 44, 70), (0.55, 24, 40), None]
    for (a, b), cap in zip(zip(gx, gx[1:]), CAPS):
        w = b - a
        l0, l1, l2 = br.uniform(0.18, 0.34), br.uniform(0.3, 0.46), br.uniform(0.12, 0.3)
        s.p(path([(a + w * l0, TOP - 8), (b - 3, TOP - 8), (b - 2, TOP + 140), (a + w * l2, TOP + 140),
                  (a + w * l1, TOP + 70), (a + w * (l0 + 0.06), TOP + 40)]), c["rock_lit"])
        if cap:
            f, d1, d2 = cap
            s.p(path([(a + w * f, TOP - 8), (b - 5, TOP - 8), (b - 6, TOP + d1), (a + w * (f + 0.18), TOP + d2),
                      (a + w * (f + 0.05), TOP + d2 * 0.55)]), c["rock_lit2"])
    # the gullies: darker grooves, narrow at the skyline and widening down; Platteklip the deepest and the only one
    # running the whole band, the others ending part-way in a blunt foot
    for (x, d, pk) in GULLIES:
        ink = c["rock_deep"] if pk else c["rock_dark"]
        top_w = 4 if pk else 2.2
        yb = TOP + (130 if pk else 58 + 60 * d)
        s.p(path([(x - top_w, TOP - 6), (x + top_w, TOP - 6), (x + 5 + 9 * d, yb - 6), (x + 3 + 7 * d, yb),
                  (x - 4 - 5 * d, yb - 1), (x - 5 - 6 * d, yb - 5)]), ink)
    # the bedding: two faint ledges in the palest tone, each broken, never edge to edge
    for (xa, xb, y) in [(618, 700, TOP + 46), (752, 860, TOP + 42), (912, 1036, TOP + 80), (1076, 1140, TOP + 76),
                        (486, 566, TOP + 84)]:
        s.p(path([(xa, y), (xb, y - 1.5), (xb - 4, y + 3.0), (xa + 3, y + 3.8)]), TK.mix(c["rock_lit"], c["rock_lit2"], 0.65))
    if night:
        # a faint warm floodlight on the lower cliff band: the buttress feet only, following the band's own foot
        fl = [(x, y - 34) for x, y in sorted(feet)]
        s.p(path(fl + [(x, y + 4) for x, y in sorted(feet, key=lambda p: -p[0])]), "#f0c890", 'fill-opacity="0.035"')
    s.add("</g>")

    # Devil's Peak's rock cap: a shade plane turned left and a lit face turned right, a blunt angular foot
    s.p(path([(352, 352), (342, 358), (326, 370), (306, 390), (310, 412), (320, 417), (324, 432), (336, 436), (348, 424)]),
        c["rock_dark"])
    s.p(path([(352, 352), (361, 356), (374, 367), (392, 381), (390, 404), (381, 409), (378, 433), (368, 440), (354, 438),
              (348, 424)]), c["rock_lit"])

    # the dark foot band above the city: pines and gardens, rising behind the City Bowl and tapering down toward both
    # edges into the low ground by the shore (a full-width level band read as a stripe)
    ft = [(x, 598 - 34 * math.exp(-((x - 950) / 200.0) ** 2) + 26 * (1 - math.exp(-((x - 900) / 420.0) ** 2))
           + 3 * math.sin(x / 140.0) + 2 * math.sin(x / 47.0 + 1)) for x in range(-20, 1281, 20)]
    s.p(smooth_path(ft, close=False) + " L1280,660 L-20,660 Z", c["fyn_foot"])
    s.add("</g>")

    # ---- Lion's Head and Signal Hill (nearer: in front of the back table)
    ld = path(LION + [(1630, 660), (1192, 660)])
    s.p(ld, c["fyn_mid"])
    lc = s.clip(ld)
    s.add(f'<g clip-path="url(#{lc})">')
    s.p(path([(1192, 650), (1218, 586), (1246, 544), (1270, 516), (1290, 496), (1304, 482), (1330, 520), (1300, 600),
              (1270, 650)]), c["fyn_shade"])
    s.p(path([(1346, 454), (1358, 466), (1374, 486), (1398, 510), (1428, 527), (1420, 560), (1380, 600), (1350, 560),
              (1340, 510)]), c["fyn_lit"])
    # the sandstone summit dome: shade left, lit right, a blunt foot
    s.p(path([(1304, 482), (1316, 467), (1326, 457), (1336, 452), (1346, 454), (1358, 466), (1370, 482), (1358, 494),
              (1346, 490), (1336, 498), (1322, 490), (1308, 494)]), c["rock_mid"])
    s.p(path([(1336, 452), (1346, 454), (1358, 466), (1370, 482), (1358, 494), (1346, 490), (1338, 470)]), c["rock_lit"])
    # Signal Hill's lit crest and the foot band
    s.p(smooth_path([(1440, 532), (1500, 544), (1540, 552), (1630, 572), (1630, 590), (1540, 572), (1480, 560)]), c["fyn_lit"])
    s.p(smooth_path([(x, 600 + 22 * ((x - 1180) / 480.0) ** 1.5 + 3 * math.sin(x / 90.0)) for x in range(1180, 1661, 40)],
                    close=False) + " L1660,660 L1180,660 Z", c["fyn_foot"])
    s.add("</g>")

    s.add("</g>")

    # ---- the one life cluster: Cape Town's harbour, CBD and City Bowl under the table
    TI = dict(lit=c["tower"], shade=c["tower_sh"], mid=c["tower_mid"])
    GI = dict(lit=c["glass"], shade=c["glass_sh"], mid=c["tower_mid"])
    HI = dict(lit=c["house"], shade=c["house_sh"], walls=[c["house"], c["house"], c["house"], c["house2"], c["house3"]])
    PI = dict(dark=c["pine"], lit=c["pine_lit"], trunk=c["trunk"])
    # a green garden slope behind the houses (the Company's Garden / Oranjezicht), the stone pines standing on it
    s.p(smooth_path([(842, 616), (870, 598), (912, 588), (960, 586), (1004, 592), (1040, 604), (1060, 618)], close=False)
        + " L1060,622 L842,622 Z", c["garden"])
    for (px, py, pw, cap) in [(922, 603, 28, True), (992, 601, 30, True), (1044, 612, 22, False)]:
        TK.stone_pine(s, px, py, pw, PI, cap)
    # houses climbing the City Bowl: four clusters of larger blocks following the slope, shared roof colours
    lights = []
    rng_l = random.Random(77)
    for (hx, hy, n, sd) in [(900, 606, 4, 2), (972, 604, 4, 4), (848, 618, 6, 6), (940, 620, 6, 10), (1018, 616, 4, 11),
                            (880, 630, 6, 12)]:
        bl = TK.house_cluster(s, hx, hy, n, HI, sd, hmin=7, hmax=11, wmin=12, wmax=17, roofs=[c["roof1"]])
        for (bx, by, bw, bb) in bl:
            if rng_l.random() < 0.6:
                lights.append((bx + bw * 0.55, by + (bb - by) * 0.45))
    # one landmark mass: a long pale block with a terracotta roof (the Castle / civic buildings) in the middle
    TK.landmark(s, 972, 628, 46, 12, HI, c["roof1"])
    lights += [(980, 620), (996, 621), (1008, 619)]
    # Bo-Kaap: a few muted pastel blocks on the right foot toward Signal Hill, part of the cluster
    bk = random.Random(9)
    x = 1064.0
    for k, col in enumerate(c["bokaap"]):
        w = bk.uniform(12, 15)
        yb = 626 - k * 3.0
        h = bk.uniform(8, 10)
        s.p(path([(x, yb + 4), (x + w, yb + 4), (x + w, yb - h), (x, yb - h)]), col)
        s.p(path([(x, yb + 4), (x + w * 0.28, yb + 4), (x + w * 0.28, yb - h), (x, yb - h)]), TK.mix(col, c["house_sh"], 0.5))
        s.p(path([(x - 0.4, yb - h), (x + w + 0.4, yb - h), (x + w - 1.2, yb - h - 2.6), (x + 1.2, yb - h - 2.6)]), c["roof2"])
        if k % 2 == 0:
            lights.append((x + w * 0.6, yb - h * 0.5))
        x += w * 0.85
    # the harbour: container gantry cranes with booms up (~80 m at 11 km), low sheds at their feet
    CI = dict(lit=c["crane"], shade=c["crane_sh"], mid=c["crane_mid"])
    crane_pts = []
    for k, cx in enumerate([612, 636, 662, 686]):
        TK.gantry_crane(s, cx, SEA - 2, 56 - (k % 2) * 4, CI, boom_left=True)
        crane_pts.append((cx + 7, SEA - 32))
    TK.house_cluster(s, 600, SEA, 6, dict(lit=c["house"], shade=c["house_sh"]), 21, hmin=6, hmax=8, wmin=13, wmax=18)
    # the CBD towers (60-139 m at 13 km: the tallest ~81 units), varied heights and widths, flat facades
    for (tx, tw, th, kind, cr) in [(716, 14, 46, "t", 0), (731, 12, 62, "g", 2), (744, 17, 81, "t", 1), (762, 13, 54, "g", 3),
                                   (776, 16, 70, "t", 0), (793, 12, 42, "t", 1), (806, 17, 58, "g", 3), (825, 12, 36, "t", 0)]:
        TK.tower(s, tx, SEA - 2, tw, th, TI if kind == "t" else GI, crown=cr)
        if night:
            tr = random.Random(int(tx))
            for r_ in range(int(th // 7)):
                for col_ in range(2):
                    if tr.random() < 0.45:
                        lights.append((tx + tw * (0.42 + 0.3 * col_), SEA - 6 - r_ * 7 - tr.uniform(0, 2)))
    # the waterfront in front of the towers
    TK.house_cluster(s, 700, SEA + 1, 9, HI, 31, hmin=6, hmax=11, wmin=12, wmax=17, roofs=[c["roof2"]])
    TK.house_cluster(s, 848, SEA + 1, 11, HI, 32, hmin=6, hmax=9, wmin=12, wmax=17, roofs=[c["roof1"]])
    TK.house_cluster(s, 1004, SEA + 1, 7, HI, 33, hmin=6, hmax=8, wmin=11, wmax=15, roofs=[c["roof1"]])
    # elsewhere only a thin quiet ribbon that fades toward both edges
    rb = random.Random(4)
    for (xa, xb, op) in [(360, 470, 0.3), (470, 600, 0.5), (1130, 1260, 0.55), (1260, 1420, 0.4), (1420, 1560, 0.25)]:
        # one continuous low run whose top steps gently (no gaps: gaps read as a dashed line)
        top, x = [], xa
        while x < xb:
            w = rb.uniform(18, 40)
            h = rb.choice([2.2, 2.8, 3.4])
            top += [(x, SEA - h), (min(xb, x + w), SEA - h)]
            x += w
        s.p(path(top + [(xb, SEA + 1), (xa, SEA + 1)]), c["ribbon"], f'fill-opacity="{op}"')
    if night:
        with galib.mark(s, "city-lights", "lights"):
            for (lx, ly) in lights:
                s.rect(lx - 1.3, ly - 1.3, 2.6, 2.6, c["win"])
            rr = random.Random(5)
            for _ in range(70):   # the waterfront and the ribbon: warm points, densest in the cluster
                lx = rr.choice([rr.uniform(600, 1130), rr.uniform(600, 1130), rr.uniform(400, 1540)])
                s.rect(lx - 1.1, SEA - rr.uniform(2, 7) - 1.1, 2.2, 2.2, c["win"] if rr.random() < 0.7 else c["win2"])
        with galib.mark(s, "harbour-lights", "lights"):
            for (lx, ly) in crane_pts:
                s.circle(lx, ly, 1.8, c["win2"])

    # ---- Table Bay: deep blue far, turquoise near
    s.rect(-20, SEA + 1, W + 40, 300, s.vgrad(c["sea"], SEA, 900))
    SI = dict(hull=c["hull"], red=c["ship_red"], deck=c["deck"], white=c["white"], white_sh=c["white_sh"],
              funnel=c["funnel"], win=c["win"])
    bow1, st1 = TK.ship(s, 420, SEA + 20, 126, SI, "bulk", night)
    bow2, st2 = TK.ship(s, 1262, SEA + 14, 100, SI, "tanker", night)
    # a thin ribbon of exhaust from the bulk carrier's funnel, blown right by the south-easter (frames in the app)
    smk = dict(noon=("#e6e4de", "#f8f6f0"), night=("#3e4278", "#525892"), dusk=("#e6e4de", "#f8f6f0"))[mode]
    with galib.mark(s, "ship-smoke", "smoke"):
        MA.smoke_ribbon(s, st1[0], st1[1] + 1, 16, ANIM.get("ship-smoke", 0.0), smk[0], smk[1], wind=1, seed=6, light=1)
    if night:
        with galib.mark(s, "ship-lights", "lights"):
            for (lx, ly) in (bow1, st1, bow2, st2):
                s.circle(lx, ly, 1.9, "#fff6dc")
        with galib.mark(s, "moon-path", "glints"):
            # a clear sparse glitter path from under the moon down to the shore break: thin glints, never a column
            gr = random.Random(95)
            for _ in range(30):
                t = gr.random() ** 1.1
                yg = SEA + 12 + 214 * t
                xg = moon[0] + gr.gauss(0, 10 + 34 * t)
                ln = (8 + 22 * t) * gr.uniform(0.5, 1.3)
                th = 0.9 + 1.1 * t
                ag = 0.95 * (1 - 0.35 * t) * gr.uniform(0.6, 1.0)
                s.p(f"M{xg - ln / 2:.1f},{yg:.1f} Q{xg:.1f},{yg - th:.1f} {xg + ln / 2:.1f},{yg:.1f} Q{xg:.1f},{yg + th * 0.7:.1f} "
                    f"{xg - ln / 2:.1f},{yg:.1f} Z", "#e8e6f6", f'fill-opacity="{ag:.2f}"')
    for k, (rx, ry, rl) in enumerate(SHEEN):
        with galib.mark(s, f"sheen-{k}", "water"):
            MA.ripple(s, rx, ry, rl, 1.6 + 1.2 * (ry - SEA) / 100, c["sheen"], 0.55)

    # ---- the wet sand under the wash, then the surf (frames) and the kitesurfer (vehicle)
    s.p(path([(-20, 878), (1640, 878), (1640, 1040), (-20, 1040)]), c["wet"])
    SI_ = dict(foam=c["foam"], foam2=c["foam2"], foam_sh=c["foam_sh"], curl=c["curl"], wash=c["wash"],
               wash_edge=c["wash_edge"])
    TA.surf_far(s, SI_)
    with galib.mark(s, "surf", "water"):
        TA.surf_near(s, ANIM.get("surf", 0.0), SI_)
    if not night:   # no kite in the moonlight: at night the mark is absent (the export skips the vehicle)
        mopen(s, "kitesurfer", "people")
        if "kitesurfer" in PROBE:
            x0, y0, _, _ = TA.kite_box(KITE_SPAN[0], KITE_Y)
            _, _, x1, y1 = TA.kite_box(KITE_SPAN[1], KITE_Y)
            s.p(path([(x0 - 6, y0 - 6), (x1 + 6, y0 - 6), (x1 + 6, y1 + 6), (x0 - 6, y1 + 6)]), "#ff00ff")
        else:
            TA.kitesurfer(s, KITE_STILL, KITE_Y, c, ANIM.get("kitesurfer", 0.0))
        mclose(s)

    # ---- the beach: a darker wet band with a wavy, broken lower edge, then cream dry sand
    wl = random.Random(12)
    edge = []
    for k in range(34):
        x = -20 + 1660 * k / 33
        edge.append((x, 922 + 7 * math.sin(x / 130.0 + 0.5) + wl.uniform(-2.5, 2.5) + (9 if k % 7 == 3 else 0)))
    s.p(smooth_path(edge, close=False) + " L1640,1040 L-20,1040 Z", c["sand"])
    # a low swell of drier sand rising toward the right corner (one shape, not a full-width band)
    s.p(smooth_path([(300, 1040), (520, 1012), (820, 998), (1100, 984), (1380, 972), (1640, 966), (1640, 1040)]), c["sand2"])
    # the bottom-right corner: a sour-fig mat in flower (kelp and shells read as a twig and specks: dropped)
    FI = dict(fig=c["fig"], fig_lit=c["fig_lit"], fig_sh=TK.mix(c["fig"], "#1e2418", 0.45), flower=c["flower"], flower_c=c["flower_c"])
    TK.sour_fig(s, 1530, 984, 210, FI, 3)

    # ---- the framing mass (left): black shale blocks awash at the dune's seaward foot, the dark dune bank
    RI = dict(shade=c["shale"], mid=c["shale_mid"], lit=c["shale_lit"])
    TK.shale_block(s, 452, 896, 80, 34, RI, 2, lean=4)
    TK.shale_block(s, 372, 904, 130, 60, RI, 1, lean=-6)
    TK.foam_skirt(s, 318, 500, 902, dict(foam=c["foam"], foam_sh=c["foam_sh"]), 5, depth=10)
    DUNE = [(-20, 626), (30, 630), (80, 640), (130, 656), (180, 678), (225, 706), (262, 742), (290, 786), (314, 830),
            (340, 874), (372, 914), (414, 950), (470, 986), (540, 1018), (600, 1040)]
    dd = smooth_path(DUNE, close=False) + " L-20,1040 Z"
    s.p(dd, c["dune"])
    dc = s.clip(dd)
    s.add(f'<g clip-path="url(#{dc})">')
    # the lit seaward face: a broad plane along the bank's edge, widening into the toe that slopes out into the sand
    s.p(smooth_path([(222, 704), (262, 742), (290, 786), (314, 830), (340, 874), (372, 914), (414, 950), (470, 986),
                     (540, 1018), (620, 1044), (420, 1044), (360, 990), (300, 920), (262, 850), (236, 780)], close=True),
        c["dune_lit"])
    # two ledges: short darker steps across the lit face (the bank in planes, like the standard's crag)
    s.p(path([(248, 846), (318, 852), (346, 880), (300, 872), (256, 862)]), c["dune_mid"])
    s.p(path([(330, 950), (408, 956), (452, 988), (396, 978), (340, 966)]), c["dune_mid"])
    # the sunlit upper slope under the scrub line, a step lighter than the body (the bank in three tones, like the
    # standard's crag)
    s.p(path([(-20, 646), (60, 652), (130, 670), (190, 700), (236, 744), (226, 772), (178, 742), (110, 716), (40, 702),
              (-20, 698)]), c["dune_mid"])
    s.add("</g>")
    SC = dict(scrub=c["dune"], scrub_lit=c["scrub"])
    TK.scrub_bank(s, [(0, 634, 14), (34, 628, 22), (74, 640, 15), (112, 650, 19), (150, 668, 12), (184, 680, 18)], SC, 1, 722)
    # the biggest shale block stands in front of the bank's foot, tying the rocks and the dune into one mass
    TK.foam_skirt(s, 356, 476, 912, dict(foam=c["foam"], foam_sh=c["foam_sh"]), 7, depth=8)
    TK.shale_block(s, 392, 914, 120, 70, RI, 4, lean=-8)
    RS = dict(restio=c["restio"], restio_lit=c["restio_lit"], seed=c["seed"], foot=TK.mix(c["restio"], c["dune"], 0.55))
    for k, (rx, ry, rh) in enumerate([(96, 742, 76), (210, 830, 104), (52, 930, 128)]):
        nm = f"restio-{k}"
        u = ANIM.get(nm, 0.0)
        lean = -(2.0 + 2.2 * math.sin(TAU * (u - rx / 1400.0)) + 0.6 * math.sin(TAU * (2 * u - rx / 700.0) + 1.0))
        mopen(s, nm, "plants")
        s.add(f'<g transform="translate({rx},{ry}) skewX({lean:.3f}) translate({-rx},{-ry})">')
        TK.restio(s, rx, ry, rh, RS, 10 + k, n=16 + 3 * k, spread=0.8)
        s.add("</g>")
        mclose(s)

    # ---- three kelp gulls high in the calm sky, opposite the framing mass
    if not night:
        galib.birds(s, {"bird": c["bird"]}, [(1262, 206), (1300, 190), (1336, 226)], s=7.0, name="kelp-gulls")
    return s.text()


if __name__ == "__main__":
    t = render_all(build, "table-mountain", "noon", frame=FRAME)
    print("mean s", sum(t) / len(t))
