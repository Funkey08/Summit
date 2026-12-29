"""Mount Rainier from Reflection Lakes, as a golden-age travel poster (alternative C, built from scratch).

The broad glaciated dome above a wall of subalpine fir, mirrored in the lake; one life cluster on a meadow shelf
across the water (a timber lodge in the Paradise Inn manner, a ranger cabin, the flag, two black-tailed deer), one
dark forested ridge framing the left edge, one moving accent on the right (a park touring bus on the lake road).

Run: GA_OUT=<dir> nice uv run -q --with numpy --with pillow --with skia-python python rainier.py
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402
from s3marks import mopen, mclose  # noqa: E402
from poster import Svg, path, smooth_path, stars, render_all  # noqa: E402
import kit_photos as kp  # noqa: E402
import kit_photos_alps as ka  # noqa: E402
import matterhorn_anim as MA  # noqa: E402
import rainier_c_kit as RK  # noqa: E402
import rainier_anim as RA  # noqa: E402

# ---- the animation contract (export_anim_look.py)
FRAME = (1.2, 720)          # view: design x 0..1333, y 120..974
VIEW_X1 = 1600 / FRAME[0]
ANIM = {}
FRAMES = {"us-flag": (12, 10), "lodge-smoke": (24, 10)}
LOOP = 36.0
WATER = 770.0
ROCK_BANDS = False   # (tried: small outcrops in the glaciers read as floating slabs)
# broad rock bands on the lit west flank, in the language of the Success Cleaver's flank: each emerges from under the
# summit cap, broadens downward and joins the flank's bare rock low down (thin tapering spurs read as needle streaks)
RIBS2 = [([(552, 426), (522, 496), (488, 560), (452, 620)], 20, 80, "rock", "rock_mid")]
# (a second band in the centre, from the forest up into the bright facet, read as an obelisk: dropped)

# the lake road along the right shore: a gentle climb to the right; the bus hides behind the shore knoll at its
# lower end and leaves the frame at the right
ROAD_X0, ROAD_Y0, ROAD_G = 990.0, 763.0, 0.1


def road_y(x):
    return ROAD_Y0 - ROAD_G * (x - ROAD_X0)


BUS_X = 1168.0                      # the still: the bus's rear end
BUS_SPAN = (972.0, 1512.0)          # hidden behind the knoll -> well past the right edge (x 1333)
RIPPLES = [(420, 800, 40), (560, 792, 26), (700, 818, 52), (850, 798, 34), (990, 828, 48), (1130, 806, 30),
           (520, 836, 56), (800, 846, 40), (1080, 852, 60)]
MOTION = {f"lake-ripple-{k}": {"type": "bob", "ax": (7, 10, 6, 9, 12, 8, 11, 7, 13)[k], "ay": 0,
                               "period": (7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 7.2, 3.6, 7.2)[k],
                               "phase": round((k * 0.37) % 1, 3)} for k in range(len(RIPPLES))}
MOTION["ravens"] = {"type": "bob", "ax": 6, "ay": 3, "period": 12.0, "phase": 0.0}
MOTION["lodge-lights"] = {"type": "static"}      # warm windows hold steady (no twinkle)
LUPINES = [(118, 962, 116, 46, 1), (1248, 966, 112, 44, 2), (404, 882, 58, 24, 3)]
for _i in range(len(LUPINES)):
    FRAMES[f"lupine-{_i + 1}"] = (24, 10)
TAU = 2 * math.pi

PAL = {
    "noon": dict(
        sky=[(0, "#22408f"), (0.5, "#4e80c4"), (0.85, "#a3c4e2"), (1, "#d6e5ee")],
        snow="#f8f9fc", snow_lit2="#e9edf6", snow_mid="#d3dbee", snow_sh="#b3c0de", snow_deep="#97a6cc", glacier_low="#d6dcea", glacier_low_sh="#a2afd2",
        rock="#9c8b8e", rock_mid="#7d6f80", rock_sh="#5a5170", rock_deep="#433d5a", rust="#a07a6c",
        frame="#16261f", frame2="#1f3329", frame_lit="#2e4a39", frame_far="#2f4a3f", frame_far_lit="#4f7356",
        bankA=dict(shade="#3a5a56", mid="#46695e", lit="#5f8468"),
        bankB=dict(shade="#203c34", mid="#2c4d3c", lit="#46703f"),
        fir=dict(shade="#24443a", mid="#335a40", lit="#5a8848", trunk="#3c2e26"),
        snag="#e6e2d8", snag_sh="#a9a49c",
        strip="#8a9a4a", strip2="#6f7f3c",
        shelf="#7f8f42", shelf2="#66752f", shelf3="#56652a",
        slope="#76863e", slope2="#5d6c30", ballast="#a39a86", ballast2="#7a7262",
        lake=[(0, "#35686e"), (1, "#22505a")], lake_tint="#2e6672", lake_a=0.42,
        turf="#6f8240", turf2="#5c6d35", turf3="#4a5a2b", lip="#3e4c2a", turf_tex="#66783a",
        rock_i=dict(lit="#b9b6ac", mid="#97958e", shade="#6f6e6c", deep="#4c4c4e", lichen="#c3c09a"),
        tuft=("#8fa04c", "#5a6a32"),
        path="#c8b48a", path_edge="#a08c66",
        lupine=dict(leaf="#5f7c3c", leaf_sh="#3f5a2e", flower="#6a5ab0", flower_lit="#9486d4", tip="#d8d0ee"),
        paint=dict(leaf="#5f7c3c", leaf_sh="#3f5a2e", flower="#b8325a", flower_lit="#dc5a7c", tip="#f2b4c4"),
        lodge=dict(stone="#b9b3a8", stone_sh="#857f76", log="#b8773f", log_sh="#7a4c2c", log_dk="#5e3a22",
                   roof="#55846a", roof_sh="#3e624e", roof_lit="#76a184", roof_edge="#2c4438", glass="#2a2e38",
                   door="#4a2e1e", pipe="#2a2a2a"),
        deer=dict(coat="#9c6c46", coat_sh="#70492e", leg="#4e3624", tail="#2a201c"),
        smoke=("#e6e2da", "#fbf8f2"), lamp="#ffcf6a", bird="#1e1c26"),
    "night": dict(
        sky=[(0, "#070a26"), (0.55, "#181c52"), (0.9, "#2e3270"), (1, "#3a3c7a")],
        snow="#9aa4d6", snow_lit2="#8c96cc", snow_mid="#7680ba", snow_sh="#545c98", snow_deep="#464e8a", glacier_low="#7e88c0", glacier_low_sh="#4c5490",
        rock="#2c2e60", rock_mid="#24265a", rock_sh="#1a1c48", rock_deep="#13153a", rust="#2e2a5a",
        frame="#070a1c", frame2="#0b0f24", frame_lit="#121a34", frame_far="#10173a", frame_far_lit="#1c2650",
        bankA=dict(shade="#141c3e", mid="#18224a", lit="#202c56"),
        bankB=dict(shade="#0c1230", mid="#111838", lit="#18224a"),
        fir=dict(shade="#0e1434", mid="#141c40", lit="#1e2a50", trunk="#0b0c20"),
        snag="#5a609a", snag_sh="#363c74",
        strip="#1c2448", strip2="#151c3e",
        shelf="#1c2448", shelf2="#151c3e", shelf3="#111834",
        slope="#1a2246", slope2="#141a3a", ballast="#2c3060", ballast2="#20244c",
        lake=[(0, "#1c2258"), (1, "#10143a")], lake_tint="#10143a", lake_a=0.45,
        turf="#161c40", turf2="#121736", turf3="#0e122e", lip="#0b0e26", turf_tex="#13193a",
        rock_i=dict(lit="#3a3e74", mid="#2c3062", shade="#20244e", deep="#161a3c", lichen="#3e4278"),
        tuft=("#2a3462", "#182044"),
        path="#2c3060", path_edge="#20244c",
        lupine=dict(leaf="#1a2246", leaf_sh="#121834", flower="#2c285c", flower_lit="#3a3676", tip="#5a5892"),
        paint=dict(leaf="#1a2246", leaf_sh="#121834", flower="#3a2450", flower_lit="#4a2e62", tip="#6a5a8c"),
        lodge=dict(stone="#3a3c6a", stone_sh="#26284e", log="#3a2c48", log_sh="#24203a", log_dk="#1c182e",
                   roof="#1e2c48", roof_sh="#161f3a", roof_lit="#2a3a5c", roof_edge="#10162c", glass="#141630",
                   door="#1a1424", pipe="#0c0c1e"),
        deer=dict(coat="#3a3054", coat_sh="#28223e", leg="#1a1630", tail="#0e0c1c"),
        smoke=("#4e5288", "#6a70aa"), lamp="#ffcf6a", bird="#0b0c1c"),
}


# ---------------------------------------------------------------- geometry of the mountain (design units)
SKY = [(-20, 690), (60, 640), (140, 598), (230, 545), (330, 470), (420, 402), (500, 345), (560, 306), (598, 288),
       (625, 283), (660, 285), (700, 287), (740, 292), (772, 300), (808, 318), (846, 344), (880, 374), (918, 398),
       (960, 414), (1000, 424), (1040, 426), (1076, 414), (1104, 400), (1128, 390), (1152, 404), (1196, 432),
       (1250, 462), (1310, 494), (1400, 536), (1600, 600)]
# the glaciers' lower edge, right to left: the glaciers run down behind the forest; on the west flank two blunt
# tongues lean outward (left) over the rock of the Success Cleaver
SNOW_EDGE = [(1600, 640), (1400, 700), (900, 712), (500, 704), (476, 672), (420, 650), (404, 634), (428, 612),
             (470, 596), (478, 570), (450, 548), (396, 528), (388, 512), (412, 494), (446, 482), (452, 450), (442, 410),
             (440, 382)]
# rock shoulders rising out of the forest into the glaciers: (nose x, nose y, foot left x, foot right x, crest share,
# bend): short and broad (never posts), a blunt nose leaning toward the summit, lit west face and shaded east face
RIBS = [(548, 560, 500, 612, 0.4, -6), (652, 586, 612, 716, 0.35, -4), (900, 572, 872, 990, 0.3, 6)]


def build(mode, W, H):
    c = PAL[mode]
    night = mode == "night"
    LT = -1
    s = Svg(W, H)
    mark = s.mark()
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if night:
        with galib.mark(s, "stars", "stars"):
            # the title area (upper-left 40% x 35% of the app view) keeps one star in four
            stars(s, random.Random(21), 240, 560,
                  avoid=lambda x, y: x > VIEW_X1 or y > M_interp(x, SKY) - 16 or (x < 533 and y < 420 and int(x * 7 + y * 13) % 4 != 0))

    # ---- Rainier: rock body, the glaciers in four planes, two rock shoulders, Gibraltar Rock, Little Tahoma
    m = path(SKY + [(1600, 780), (-20, 780)])
    mc = s.clip(m)
    s.add(f'<g clip-path="url(#{mc})">')
    s.p(m, c["rock"])
    # the rock body in planes: the lit west flank, a mid plane under the dome, the shaded east side
    s.p(path([(560, 306), (700, 290), (690, 780), (380, 780), (450, 560)]), c["rock_mid"])
    s.p(path([(700, 287), (800, 312), (900, 400), (1000, 424), (1000, 780), (690, 780)]), c["rock_sh"])
    s.p(path([(1000, 424), (1128, 390), (1600, 600), (1600, 780), (1000, 780)]), c["rock_sh"])
    # the Success Cleaver's west flank: one broad darker bed falling left (a plane, not a streak)
    s.p(path([(250, 560), (330, 500), (400, 470), (380, 540), (330, 600), (260, 650)]), c["rock_mid"])
    sk = [p for p in SKY if 440 <= p[0] <= 1600]
    snow = path(sk + SNOW_EDGE)
    s.p(snow, c["snow"])
    sc_ = s.clip(snow)
    s.add(f'<g clip-path="url(#{sc_})">')
    # planes: the summit cap (brightest), the lit west flank a step cooler, a narrow mid band where the dome turns
    # away, the shaded east side; boundaries follow the dome (slanting down-right), never vertical
    s.p(path([(440, 382), (520, 420), (600, 352), (690, 346), (760, 330), (800, 360), (860, 470), (900, 720),
              (300, 720)]), c["snow_lit2"])
    s.p(path([(740, 292), (776, 300), (830, 340), (900, 420), (990, 720), (860, 720), (800, 470), (760, 360), (730, 320)]),
        c["snow_mid"])
    s.p(path([(776, 300), (1600, 300), (1600, 720), (990, 720), (900, 420), (830, 340)]), c["snow_sh"])
    # the dome's big facets: a brighter face turned toward the sun between the west flank and the mid band, its
    # edges kinked (never ruled lines); on the shade side two darker grooves broadening downward
    s.p(path([(604, 344), (690, 338), (730, 320), (760, 360), (800, 470), (830, 560), (860, 720), (590, 720), (604, 560),
              (586, 470)]), c["snow"])
    # the bright face turns away below as the dome rounds over: one broad cooler plane under a convex arc, joining
    # the mid band on the right (a big plane carries the dome's form; no small marks)
    s.p(path([(586, 566), (622, 524), (676, 498), (740, 486), (796, 488), (812, 500), (830, 560), (860, 720), (586, 720)]),
        c["snow_mid"])
    s.p(path([(440, 560), (500, 530), (560, 520), (586, 566), (586, 720), (440, 720)]), c["snow_mid"])
    # the Cowlitz side under Little Tahoma turns further from the sun: one broad deeper plane
    s.p(path([(1150, 512), (1246, 492), (1320, 540), (1370, 620), (1380, 720), (1190, 720), (1170, 600)]), c["snow_deep"])
    # the lower glaciers (notes.md: white at the top, blue-grey lower down): one cooler band across the dome's foot,
    # its upper edge a few long angular steps (never a wavy drip), above the forest
    low = [(380, 562), (452, 558), (520, 582), (610, 594), (700, 612), (790, 600), (870, 606), (960, 588), (1050, 580),
           (1200, 564), (1400, 580), (1400, 760), (380, 760)]
    s.p(path(low), c["glacier_low"])
    lcl = s.clip(path(low))
    s.add(f'<g clip-path="url(#{lcl})">')
    s.p(path([(800, 500), (1600, 500), (1600, 760), (900, 760)]), c["glacier_low_sh"])
    s.add("</g>")
    # icefall steps: a few broad blunt steps lying along the dome's contours (smiles, sagging in the middle), each a
    # cool shadowed riser under a bright lip; countable, of different lengths, never a field of dashes
    for (x0, y0, L, t, sag, ink) in []:   # (tried: the steps read as floating smile dashes; dropped)
        top = [(x0 + L * u, y0 + sag * math.sin(math.pi * u)) for u in (0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        bot = [(x0 + L * u, y0 + sag * math.sin(math.pi * u) + t * (0.35 + 0.65 * math.sin(math.pi * u) ** 0.6))
               for u in (1.0, 0.85, 0.6, 0.4, 0.15, 0.0)]
        s.p(path(top + bot), c[ink])
    # rock bands showing through the glaciers (ref-1: the cliffs between the Nisqually, Kautz and Wilson glaciers):
    # a few blunt outcrops lying along the dome's contours, each a dark undercut face under a narrow lit top, seated
    # on a short shade apron in the snow below (so none floats)
    if ROCK_BANDS:
        for (x0, y0, L, t, sl, top_ink, face_ink, ap_ink) in [
                (468, 500, 64, 10, 0.18, "rock", "rock_mid", "snow_lit2"),
                (560, 470, 44, 8, 0.1, "rock", "rock_mid", "snow_lit2"),
                (648, 520, 72, 11, 0.04, "rock", "rock_mid", "snow_lit2"),
                (742, 486, 40, 8, -0.04, "rock_mid", "rock_sh", "snow_mid"),
                (836, 520, 58, 10, -0.12, "rock_sh", "rock_deep", "snow_sh"),
                (960, 470, 46, 9, -0.16, "rock_sh", "rock_deep", "snow_sh")]:
            yy1 = y0 + L * sl
            face = [(x0, y0), (x0 + L * 0.2, y0 - t * 0.4 + L * 0.2 * sl), (x0 + L * 0.7, y0 - t * 0.5 + L * 0.7 * sl),
                    (x0 + L, yy1 - t * 0.1), (x0 + L * 0.94, yy1 + t * 0.7), (x0 + L * 0.5, y0 + L * 0.5 * sl + t * 0.9),
                    (x0 + L * 0.08, y0 + t * 0.6)]
            s.p(path([(x0 + 4, y0 + t * 0.5), (x0 + L * 0.9, yy1 + t * 0.6), (x0 + L * 0.8, yy1 + t * 1.6),
                      (x0 + L * 0.3, y0 + L * 0.3 * sl + t * 1.5)]), c[ap_ink])
            s.p(path(face), c[face_ink])
            s.p(path([(x0, y0), (x0 + L * 0.2, y0 - t * 0.4 + L * 0.2 * sl), (x0 + L * 0.7, y0 - t * 0.5 + L * 0.7 * sl),
                      (x0 + L, yy1 - t * 0.1), (x0 + L * 0.7, y0 + L * 0.7 * sl - t * 0.05),
                      (x0 + L * 0.2, y0 + L * 0.2 * sl + t * 0.05)]), c[top_ink])
    s.add("</g>")
    for (nx_, ny_, fl, fr, share, bend) in []:   # (short noses at the forest line read as a row of teeth)
        fy = 720.0
        ml = (nx_ + (fl - nx_) * 0.55 + bend, ny_ + (fy - ny_) * 0.45)
        mr = (nx_ + (fr - nx_) * 0.5 + bend, ny_ + (fy - ny_) * 0.4)
        body = [(nx_ - 7, ny_ + 9), (nx_ - 2, ny_ + 1), (nx_ + 5, ny_), (nx_ + 10, ny_ + 7), mr, (fr, fy), (fl, fy), ml]
        s.p(path(body), c["rock_sh"] if nx_ < 800 else c["rock_deep"])
        cf = (fl + (fr - fl) * share, fy)
        s.p(path(body[:3] + [(nx_ + (cf[0] - nx_) * 0.5 + bend * 0.6, ny_ + (fy - ny_) * 0.5), cf, (fl, fy), ml]),
            c["rock"] if nx_ < 800 else c["rock_mid"])
    # Gibraltar Rock and Cathedral Rocks as one dark wedge from the skyline right of the summit, ending in a blunt
    # shoulder in the glaciers; its upper west face catches a little light
    gib = [(764, 298), (790, 308), (822, 326), (852, 350), (880, 374), (900, 400), (920, 432), (930, 462), (914, 472),
           (880, 452), (838, 412), (802, 374), (772, 334)]
    s.p(path(gib), c["rock_deep"])
    # the lit upper-west face, broad under the skyline and narrowing down the ridge
    s.p(path([(764, 298), (772, 334), (802, 374), (838, 412), (846, 404), (818, 362), (798, 326), (784, 304)]),
        c["rock_sh"])
    s.p(path([(770, 296), (800, 306), (816, 318), (790, 314)]), c["snow"])
    # short blunt snow ledges lying on the rock's beds and falling gently right (the standard's ledge language): on
    # Gibraltar Rock, the Success Cleaver's flank and Little Tahoma; each a lit snow top with a stepped edge over a
    # darker rock step
    # (small separate ledges read as floating white dashes, and one broad strata band read as a scar; Gibraltar
    # Rock stays plain rock in two tones)
    for (x0, y0, L, t) in []:
        ledge(s, x0, y0, L, t, c["snow_mid"], c["rock_deep"])
    for (x0, y0, L, t) in []:
        ledge(s, x0, y0, L, t, c["snow_lit2"], c["rock_sh"])
    # (the separate Cathedral Rocks slash and a Wapowety Cleaver post were tried: one read as a hanging fin, the other
    # as an obelisk poking out of the forest)
    # cleavers as spurs along the dome's generators: each starts narrow under the summit snow and broadens downward
    # into the forest, curving outward on the flanks; a lit west face and a shade east face (notes.md: dark rock ribs
    # radiating from the summit between the glaciers)
    for (pts_c, w0, w1, lit_ink, sh_ink) in RIBS2:
        n_ = len(pts_c)
        left, right = [], []
        for i_, (px_, py_) in enumerate(pts_c):
            t_ = i_ / (n_ - 1)
            w_ = w0 + (w1 - w0) * t_ ** 0.8
            left.append((px_ - w_ * 0.45, py_))
            right.append((px_ + w_ * 0.55, py_))
        nose = [(pts_c[0][0] - w0 * 0.35, pts_c[0][1] - 2), (pts_c[0][0] + w0 * 0.05, pts_c[0][1] - 6),
                (pts_c[0][0] + w0 * 0.5, pts_c[0][1] - 2)]
        s.p(path(left[::-1] + nose + right), c[sh_ink])
        crest = [(px_ + (w0 + (w1 - w0) * (i_ / (n_ - 1)) ** 0.8) * 0.05, py_) for i_, (px_, py_) in enumerate(pts_c)]
        s.p(path(left[::-1] + nose[:1] + crest), c[lit_ink])
    # Little Tahoma: a sharp dark pyramid, lit west face and shade east face, its foot blunt lobes in the glacier
    ltx, lty = 1128, 390
    # its rock runs down as a broad buttress into the forest (no floating peak), the glaciers lapping its lower part
    s.p(path([(ltx, lty), (1060, 452), (1030, 500), (1000, 580), (990, 720), (1182, 720), (1164, 610), (1150, 512), (1132, 450)]),
        c["rock_mid"])
    s.p(path([(ltx, lty), (1132, 450), (1150, 512), (1164, 610), (1182, 720), (1330, 720), (1290, 560), (1246, 492), (1196, 432),
              (1152, 404)]), c["rock_sh"])
    # the upper east face a step darker (the summit pyramid in full shade), the buttress below lighter
    s.p(path([(ltx, lty), (1132, 450), (1150, 512), (1200, 520), (1246, 492), (1196, 432), (1152, 404)]), c["rock_deep"])
    s.p(path([(ltx, lty), (1100, 412), (1074, 448), (1110, 436)]), c["rock"])
    for (x0, y0, L, t) in []:   # (small ledges read as floating dashes; dropped)
        ledge(s, x0, y0, L, t, c["snow_lit2"], c["rock_sh"])
    for (x0, y0, L, t) in []:
        ledge(s, x0, y0, L, t, c["snow_sh"], c["rock_deep"], sl=0.2)
    # the Ingraham (left) and Emmons (right) glaciers lapping the buttress: angular blunt aprons, rock between
    s.p(path([(980, 612), (1040, 572), (1060, 578), (1100, 558), (1114, 572), (1108, 640), (1118, 720), (960, 720)]),
        c["snow_mid"])
    s.p(path([(1176, 720), (1184, 640), (1216, 602), (1262, 588), (1300, 600), (1336, 640), (1340, 720)]),
        c["snow_deep"])
    s.add("</g>")  # mountain

    # ---- the forest wall across the water: two banks of subalpine fir with countable spire tips
    def footB(x):
        return 768.0 if x < 950 else 768.0 - 0.17 * (x - 950)
    tipsA = RK.bank_tips(300, 1345, 11, h=(34, 84), gap=(14, 24), tall_every=4)
    RK.fir_bank(s, 280, 1345, lambda x: 688.0 - 0.05 * max(0, x - 900), tipsA, c["bankA"], 11, light=LT, lit_share=0.3)
    tipsB = RK.bank_tips(420, 1345, 23, h=(32, 80), gap=(16, 28), tall_every=3)
    tipsB = [(x, h) for x, h in tipsB if not (930 < x < 1120)]   # the knoll and the road's start stand here
    RK.fir_bank(s, 400, 1345, footB, tipsB, c["bankB"], 23, light=LT, lit_share=0.3)
    for (x_, h_, sd) in []:   # (two white snags at the waterline read as poles; dropped)
        RK.snag(s, x_, footB(x_) - 2, h_, c, sd, light=LT)
    # the meadow strip at the far shore (ref-1/ref-2): a thin band the forest rises from
    strip = [(380, WATER + 2)] + [(x, WATER - 7 - 3 * math.sin(x / 41.0) - 2 * math.sin(x / 13.0)) for x in range(380, 1000, 12)] + [(1000, WATER + 2)]
    s.p(path(strip), c["strip"])
    s.p(path([(380, WATER + 2)] + [(x, WATER - 3 - 1.2 * math.sin(x / 17.0)) for x in range(380, 1000, 12)] + [(1000, WATER + 2)]),
        c["strip2"])

    # ---- the right shore: a slope carrying the lake road; the bus; the knoll in front of the road's start
    def sl_top(x):
        u_ = max(0.0, x - 950)
        return WATER - 4 - 0.19 * u_ - 0.00006 * u_ * u_
    slope = [(930, WATER + 3)] + [(x, sl_top(x)) for x in range(940, 1601, 10)] + [(1600, WATER + 3)]
    s.p(path(slope), c["slope"])
    scl = s.clip(path(slope))
    s.add(f'<g clip-path="url(#{scl})">')
    s.p(path([(x, road_y(x) + 3.0) for x in range(900, 1601, 20)] + [(1600, WATER + 8), (900, WATER + 8)]), c["slope2"])
    s.p(path([(x, road_y(x) - 1.2) for x in range(900, 1601, 20)] + [(x, road_y(x) + 3.2) for x in range(1600, 899, -20)]),
        c["ballast"])
    s.p(path([(x, road_y(x) + 2.0) for x in range(900, 1601, 20)] + [(x, road_y(x) + 3.2) for x in range(1600, 899, -20)]),
        c["ballast2"])
    s.add("</g>")
    mopen(s, "park-bus", "trains")
    if "park-bus" in PROBE:
        xs_ = list(range(int(BUS_SPAN[0]) - 60, int(BUS_SPAN[1]) + 120, 10))
        s.p(path([(x, road_y(x) - RA.BUS_H - 4) for x in xs_] + [(x, road_y(x) + 1.5) for x in xs_[::-1]]), "#ff00ff")
    else:
        RA.park_bus(s, BUS_X, road_y(BUS_X), ROAD_G, mode)
    mclose(s)
    kn = [(912, WATER + 3), (930, WATER - 6), (956, 748), (990, 739), (1024, 735), (1052, 736), (1072, 740), (1086, 748),
          (1096, 757), (1104, 765), (1110, WATER + 2), (1060, WATER + 3), (980, WATER + 3)]
    s.p(smooth_path(kn), c["slope"])
    kcl = s.clip(smooth_path(kn))
    s.add(f'<g clip-path="url(#{kcl})">')
    s.p(smooth_path([(1040, 730), (1070, 738), (1090, 750), (1110, WATER + 6), (1060, WATER + 6), (1056, 752)]),
        c["slope2"])
    s.add("</g>")
    for (x_, y_, h_, sd) in [(1022, 737, 46, 31), (1046, 738, 62, 32), (1070, 742, 40, 33)]:
        RK.fir(s, x_, y_, h_, c["fir"], sd, light=LT)

    # ---- the framing mass: a forested ridge on the left edge in two tones of depth: the far crest and its slope a
    # muted green-grey with lit edges on some spires, the nearer bank lower down dark (it frames without a black wall)
    ridge = [(-20, 486), (60, 494), (140, 516), (220, 556), (290, 606), (350, 664), (392, 720), (414, WATER + 3)]
    fm = [(-20, WATER + 3)] + ridge + [(-20, WATER + 3)]
    s.p(path(fm), c["frame_far"])
    fcl = s.clip(path(fm))
    s.add(f'<g clip-path="url(#{fcl})">')
    # the nearer row of firs lower on the slope, darker, its own spire line (one inner bank, not a texture)
    inner = [(x, y + 110) for x, y in ridge]
    tipsF = RK.bank_tips(-10, 440, 55, h=(40, 70), gap=(16, 26), tall_every=3)
    RK.fir_bank(s, -20, 450, lambda x: M_interp(x, inner) + 30, tipsF,
                dict(shade=c["frame"], mid=c["frame2"], lit=c["frame_lit"]), 55, light=LT, lit_share=0.25)
    s.add("</g>")
    rr = RK._r(77)
    crest = []
    x_ = 4.0
    while x_ < 392:
        yb = M_interp(x_, ridge) + 14
        h_ = rr.uniform(50, 92) * (1.0 - 0.3 * x_ / 392)
        crest.append((x_, yb, h_))
        x_ += rr.uniform(14, 26) * (0.7 + 0.5 * h_ / 96)
    for k, (x_, yb, h_) in enumerate(crest):
        RK.fir(s, x_, yb, h_, dict(shade=c["frame2"], mid=c["frame_far"], lit=c["frame_far_lit"]), 100 + k, light=LT,
               lit=(k % 2 == 0), w=h_ * 0.4)

    # ---- the life cluster: a meadow shelf across the water with the lodge, the ranger cabin, the flag
    shelf = [(120, WATER + 14), (170, 744), (240, 728), (330, 722), (430, 726), (520, 738), (580, 756), (620, WATER + 14)]
    sh_d = smooth_path(shelf)
    # firs behind the houses, standing on the shelf's back edge
    for (x_, h_, sd) in [(176, 58, 41), (268, 52, 47), (312, 74, 42), (334, 50, 43), (404, 46, 48), (424, 62, 44), (566, 54, 45)]:
        RK.fir(s, x_, M_interp(x_, shelf[1:-1]) + 6, h_, c["fir"], sd, light=LT)
    s.p(sh_d, c["shelf"])
    shc = s.clip(sh_d)
    s.add(f'<g clip-path="url(#{shc})">')
    s.p(smooth_path([(440, 718), (520, 734), (590, 754), (640, WATER + 20), (420, WATER + 20), (470, 750)]), c["shelf2"])
    s.p(smooth_path([(100, WATER - 4), (300, WATER - 10), (500, WATER - 8), (650, WATER - 2), (650, WATER + 20), (100, WATER + 20)]),
        c["shelf3"])
    s.add("</g>")
    LO = c["lodge"]
    chim, lights = RK.lodge(s, 190, 742, 106, LO, night=night, light=LT)
    cab_pipe, cab_lights = RK.cabin(s, 356, 744, 42, LO, night=night, light=LT)
    RK.woodshed(s, 314, 740, 24, LO, light=LT)
    lights += cab_lights
    kp.path_strip(s, [(208, 743), (220, 752), (214, 762), (204, WATER + 2)], 3.5, 6, c["path"], c["path_edge"])
    for (x_, y_, L_, f_, gz) in [(474, 742, 21, -1, False), (506, 749, 20, 1, True)]:
        RK.deer(s, x_, y_, L_, c["deer"], facing=f_, grazing=gz)
    RK.fir(s, 548, 760, 46, c["fir"], 46, light=LT)   # one tree in front of the houses

    # ---- the lake mirrors everything above
    content_ = s.since(mark)
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, 900))
    wc_ = s.clip(f"M0,{WATER} H{W} V{H} H0 Z")
    s.add(f'<g clip-path="url(#{wc_})"><g transform="translate(0,{WATER * 2:.1f}) scale(1,-1)">{content_}</g>'
          f'<rect x="0" y="{WATER}" width="{W}" height="{H - WATER}" fill="{c["lake_tint"]}" fill-opacity="{c["lake_a"]}"/></g>')
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 30}" x2="0" '
                  f'y2="{WATER + 110}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.8"/></linearGradient>')
    s.rect(0, WATER + 30, W, H - WATER, f"url(#{gid})")
    # the far shore's wet edge: one thin dark line where land meets water
    s.p(path([(-10, WATER)] + [(x, WATER + 1.4 + 0.5 * math.sin(x / 9.0)) for x in range(0, 1611, 20)] + [(1610, WATER)]), c["lip"])
    if night:
        # the lit windows are drawn after the mirror (a mark inside the mirrored group would leave a hole in the
        # reflection once the look lifts it out); the water carries broken streaks instead
        with galib.mark(s, "lodge-lights", "lights"):
            for (x_, y_, w_, h_) in lights:
                s.rect(x_, y_, w_, h_, c["lamp"])
        galib.streaks(s, galib.palette("night"), [(205, 736, 0.5), (262, 736, 0.55), (366, 738, 0.45)], WATER,
                      name="lodge-streaks", seed=5)
        with galib.mark(s, "lake-glints", "glints"):
            gr_ = random.Random(95)
            for _ in range(12):
                t_ = gr_.random() ** 1.3
                y_ = WATER + 10 + 70 * t_
                x_ = 760 + gr_.gauss(0, 60 + 90 * t_)
                ln_ = (5 + 12 * t_) * gr_.uniform(0.5, 1.3)
                th_ = 0.6 + 0.7 * t_
                s.p(f"M{x_ - ln_ / 2:.1f},{y_:.1f} Q{x_:.1f},{y_ - th_:.1f} {x_ + ln_ / 2:.1f},{y_:.1f} "
                    f"Q{x_:.1f},{y_ + th_ * 0.7:.1f} {x_ - ln_ / 2:.1f},{y_:.1f} Z", "#d8dcf4", f'fill-opacity="{0.4 * (1 - 0.5 * t_):.2f}"')

    # ---- drawn after the lake (no reflection): the smoke, the flag, the ripples, the birds
    with galib.mark(s, "lodge-smoke", "smoke"):
        MA.smoke_ribbon(s, chim[0], chim[1], 24, ANIM.get("lodge-smoke", 0.0), c["smoke"][0], c["smoke"][1], wind=1, seed=4,
                        light=LT)
    fpx, fpy = 440.0, 732.0
    s.p(smooth_path([(fpx - 4, fpy + 1.2), (fpx, fpy - 0.6), (fpx + 4.5, fpy + 1.0), (fpx, fpy + 2.0)]), c["shelf3"])
    with galib.mark(s, "us-flag", "flags"):
        RA.us_flag(s, fpx, fpy, 50, 19, ANIM.get("us-flag", 0.0), mode, wind=1)
    rip_ink = dict(noon=("#79a6ae", 0.5), night=("#40488a", 0.55))[mode]
    for k_, (rx_, ry_, rl_) in enumerate(RIPPLES):
        with galib.mark(s, f"lake-ripple-{k_}", "water"):
            MA.ripple(s, rx_, ry_, rl_, 1.1 + 1.4 * (ry_ - WATER) / 100, rip_ink[0], rip_ink[1])
    if not night:
        galib.glints(s, {"glint": "#eef6f6"}, 760, WATER + 20, WATER + 76, 60, 220, 81, name="lake-glints", n=10)
        galib.birds(s, {"bird": c["bird"]}, [(1020, 300), (1050, 288), (994, 318)], s=6.5, name="ravens")

    # ---- the near meadow: calm bands, two boulders in each corner, five tussocks, lupine drifts, a path
    shore = [(-10, 856), (400, 862), (800, 870), (1200, 878), (1610, 886)]
    s.p(smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf"])
    s.p(smooth_path([(-10, 906), (500, 918), (1000, 930), (1610, 944)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf2"])
    s.p(smooth_path([(-10, 950), (600, 962), (1610, 978)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf3"])
    s.p(smooth_path([(-10, 855), (400, 861), (800, 869), (1200, 877), (1610, 885), (1610, 889), (1200, 881), (800, 873),
                     (400, 865), (-10, 859)]), c["lip"])
    # the side banks carry a few long crayon lenses along the slope in the turf's next tone (the calm centre none),
    # and a few water-worn stones at the wet edge, graded by nearness
    ncl = s.clip(smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z")
    s.add(f'<g clip-path="url(#{ncl})">')
    kp.turf_texture(s, -20, 230, 866, 980, c["turf_tex"], 41, slope=0.03, n=12, ln=(40, 100), th=(3.2, 5.5), grow=1.6)
    kp.turf_texture(s, 1060, 1340, 884, 980, c["turf_tex"], 42, slope=0.02, n=12, ln=(40, 100), th=(3.2, 5.5), grow=1.6)
    s.add("</g>")
    for k_, (x_, w_) in enumerate([(18, 14), (58, 10), (150, 11), (1168, 10), (1262, 13), (1312, 10)]):
        yb_ = 856 + 30 * (x_ + 10) / 1620 + 4 + (k_ % 2) * 3
        MA.stone(s, x_, yb_, w_, dict(lit=c["rock_i"]["mid"], shade=c["rock_i"]["shade"]), 9100 + k_, light=LT,
                 ground=c["turf2"])
    kp.path_strip(s, [(338, 862), (312, 884), (270, 918), (236, 954), (214, 990)], 9, 30, c["path"], c["path_edge"])
    RI = c["rock_i"]
    for (bx, by, bw, bh, sd) in [(70, 914, 128, 54, 1), (262, 874, 36, 15, 2), (1214, 930, 118, 50, 3), (1300, 893, 44, 19, 4)]:
        ka.boulder(s, bx, by, bw, bh, RI, sd, light=LT, lichen=False, tufts=c["tuft"] if bw > 60 else None, crack=RI["mid"])
    for i, (tx_, ty_, th_) in enumerate([(26, 884, 24), (300, 930, 30), (1092, 944, 30), (1150, 892, 22), (1318, 958, 34)]):
        galib.tussock(s, tx_, ty_, th_, c["tuft"][0], c["tuft"][1], 900 + i, light=LT, culture="alpine")
    for k_, (x_, y_, w_, h_, sd) in enumerate(LUPINES):
        nm_ = f"lupine-{k_ + 1}"
        u_ = ANIM.get(nm_, 0.0)
        lean = 1.8 * math.sin(TAU * (u_ - x_ / 1400.0)) + 0.5 * math.sin(TAU * (2 * u_ - x_ / 700.0) + 1.0)
        lean -= 0.5 * math.sin(TAU * (0 - x_ / 1400.0)) * 0  # u = 0 is the still
        mopen(s, nm_, "plants")
        s.add(f'<g transform="translate({x_},{y_}) skewX({lean:.3f}) translate({-x_},{-y_})">')
        RK.lupine_drift(s, x_, y_, w_, h_, c["paint"] if k_ == 1 else c["lupine"], sd, n=max(3, min(5, int(w_ / 22))), light=LT)
        s.add("</g>")
        mclose(s)
    return s.text()


def ledge(s, x0, y0, L, t, top_ink, step_ink, sl=0.14):
    """A short blunt snow ledge on a rock bed: a darker rock step under a lit snow top with one small step in its
    upper edge, falling right at `sl`."""
    s.p(path([(x0 + 1, y0 + t * 0.6), (x0 + L, y0 + L * sl + t * 0.5), (x0 + L - 2, y0 + L * sl + t * 1.4),
              (x0 + L * 0.5, y0 + L * 0.5 * sl + t * 1.7), (x0 + 3, y0 + t * 1.4)]), step_ink)
    s.p(path([(x0, y0 + t * 0.5), (x0 + 1.2, y0 - 0.5), (x0 + L * 0.45, y0 + L * 0.45 * sl - 0.5),
              (x0 + L * 0.45 + 1.4, y0 + L * 0.45 * sl + 0.8), (x0 + L - 1, y0 + L * sl + 0.6),
              (x0 + L, y0 + L * sl + t * 0.5), (x0 + L * 0.6, y0 + L * 0.6 * sl + t * 0.75), (x0 + 1, y0 + t * 0.7)]),
        top_ink)


def M_interp(x, pts):
    if x <= pts[0][0]:
        return pts[0][1]
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        if ax <= x <= bx:
            return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
    return pts[-1][1]


# the generic animation contract: the bus slides along the road at 15 design units/s, hidden at both ends
PROBE = set()
VEHICLES = {"park-bus": {"still": (BUS_X, road_y(BUS_X)), "start": (BUS_SPAN[0], road_y(BUS_SPAN[0])),
                         "end": (BUS_SPAN[1], road_y(BUS_SPAN[1])), "period": 36.0, "mirror_y": WATER}}


def mirror_tint(mode):
    return PAL[mode]["lake_tint"], float(PAL[mode]["lake_a"])


if __name__ == "__main__":
    t = render_all(build, "rainier", "noon", frame=FRAME)
    print("mean s", sum(t) / len(t))
