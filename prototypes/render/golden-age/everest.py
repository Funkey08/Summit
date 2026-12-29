"""Mount Everest from Kala Patthar, as a golden-age travel poster (rebuilt to the Matterhorn standard).

Run: GA_OUT=<dir> nice uv run --with numpy --with pillow --with skia-python python everest.py

The view (ref-1, ref-2): Everest's black summit pyramid between the West Shoulder (left) and the Nuptse wall
(right), Changtse small behind at the left, the Khumbu Icefall and glacier at their foot, Gorak Shep's lodges on
the sand flat across the pond, the dark Kala Patthar crag framing the left. Not at the real viewpoint (for the
user's veto): Gorak Shep and its pond really lie below and to the right, mostly out of frame; the pond is drawn
open in its middle (in spring it is mostly frozen) so it can mirror the walls.

Note: four other peaks import `facets` from this module (ama_dablam, aoraki, denali, rainier); it stays as it was.
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, stars, render_all, cumulus, cloud_mass)  # noqa: E402,F401

PEAK = load_peak("everest")
HZ = PEAK["projection"]["horizonY"]


def ymap(y):
    return 700 + (y - HZ) * 1.12


def facets(s, pts, base, col, light, lean=0.28):
    """Shade one side of every crest: from each local peak a fall line runs down to the base; the side away
    from the light gets the shadow colour. Big clean facets, as on the posters."""
    n = len(pts)
    for i in range(1, n - 1):
        x, y = pts[i]
        if y < pts[i - 1][1] and y < pts[i + 1][1]:
            # walk to the neighbouring low point on the shadow side
            step = -1 if light == "right" else 1
            j = i
            while 0 < j < n - 1 and pts[j + step][1] > pts[j][1]:
                j += step
            seg = pts[min(i, j): max(i, j) + 1]
            fx = x + (base - y) * lean * (1 if light == "right" else -1)
            lx = pts[j][0] + (base - pts[j][1]) * lean * (1 if light == "right" else -1)
            poly = seg + [(fx, base), (lx, base)] if step == 1 else seg + [(fx, base), (lx, base)]
            s.p(path(poly), col)


# ======================================================================== the rebuild (art/golden-age-everest)
import everest_kit as EK  # noqa: E402
import matterhorn_anim as MA  # noqa: E402  (smoke ribbon, ripples, stones: the standard's own animation marks)
import kit_photos as kp  # noqa: E402
import kit_photos_alps as ka  # noqa: E402

TAU = 2 * math.pi
WATER = 788.0          # the Gorak Shep pond's waterline (design units; app crop = design, FRAME k 1)
SUMMIT = (912.0, 205.0)

# ---- the animation contract (export_anim_look.py)
FRAME = (1.0, 0.0)     # the design is drawn straight at the app crop: summit at x 0.57, y 0.20, no reframing
LOOP = 72.0            # a slow dignified yak walk across the right of the picture
ANIM = {}
PROBE = set()
FRAMES = {"lungta": (12, 10), "lodge-smoke": (24, 10), "cairn-flags": (12, 10)}
CUSHIONS = [(58, 914, 60, 1), (226, 916, 34, 2), (1240, 916, 38, 3), (1560, 944, 62, 4), (1118, 1006, 48, 5)]
for _k in range(len(CUSHIONS)):
    FRAMES[f"cushion-{_k + 1}"] = (24, 10)
RIPPLES = [(470, 812, 30), (640, 826, 44), (820, 806, 26), (960, 836, 52), (1120, 818, 34), (1290, 846, 58),
           (1460, 822, 36), (760, 858, 60)]
MOTION = {f"pond-ripple-{k}": {"type": "bob", "ax": (7, 10, 6, 11, 8, 12, 9, 13)[k], "ay": 0,
                               "period": (7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 3.6, 7.2)[k],
                               "phase": round((k * 0.37) % 1, 3)} for k in range(len(RIPPLES))}
MOTION["lodge-lights"] = {"type": "twinkle", "period": 3.6, "min": 0.72, "max": 1.0}
MOTION["stars"] = {"type": "static"}
MOTION["choughs"] = {"type": "static"}


# the moraine trail on the far side of the pond, right of the lodges: the caravan walks it left to right, out
# from behind the left knoll, and disappears behind the right knoll (both drawn after it)
def trail_y(x):
    return 751.0 - (x - 1100.0) * 0.012


CARAVAN_STILL = 1376.0
CARAVAN_START, CARAVAN_END = 1188.0, 1760.0
CARAVAN_SC = 1.6        # r1-10: bigger so the walk reads at app size (about 1.6x true size)
VEHICLES = {"yak-caravan": {"still": (CARAVAN_STILL, trail_y(CARAVAN_STILL)),
                            "start": (CARAVAN_START, trail_y(CARAVAN_START)),
                            "end": (CARAVAN_END, trail_y(CARAVAN_END)), "period": LOOP, "mirror_y": None,
                            "frames": (6, 5)}}
KNOLL_L = [(960, 789), (992, 768), (1024, 740), (1054, 718), (1090, 707), (1140, 704), (1180, 709), (1206, 722),
           (1236, 748), (1262, 770), (1290, 789)]
KNOLL_R = [(1428, 789), (1468, 767), (1500, 743), (1530, 728), (1570, 721), (1610, 719), (1640, 719), (1640, 789)]


# ---- inks: noon is designed; night is derived (pressed toward the night sky) with designed overrides
NOON = dict(
    sky=[(0, "#18287a"), (0.45, "#2f58b0"), (0.8, "#6f97d2"), (1, "#b4cde8")],
    plume="#f2f5fb",
    # Everest's black pyramid: 3 lit tones, 2 shade tones, the Yellow Band, ledge snow
    ev_l1="#7c6c62", ev_l2="#66574e", ev_l3="#54473f", ev_s1="#3c3547", ev_s2="#2f2a3b",
    band="#c9ad78", band_sh="#77684f", ev_snow="#f4f2ee", ev_lip="#c9cfdf", ev_step="#3e342e",
    ev_snow_sh="#8f9cc6", ev_step_sh="#29243a",
    # snow walls (Changtse, West Shoulder, Nuptse): 3 lit, 2 shade, grey-brown rock
    sn1="#f5f7fb", sn2="#dfe6f2", sn3="#cbd5e9", sh1="#a9b7da", sh2="#8e9dc8",
    rk_l="#8a7d74", rk_m="#776c6b", rk_s="#5f586a",
    far1="#e3e9f4", far_sh="#aebcdc", far_rk="#7a7486",
    # the icefall
    ice1="#f4f8fc", ice2="#dce5f2", ice_sh="#a7b9dc",
    # glacier, moraine, sand flat
    gl1="#857a72", gl2="#6f6660", mo_l="#928474", mo_m="#82736a", mo_s="#6a5d57",
    sand="#b9a07a", sand2="#a48b68", sand3="#8f7859",
    # the crag (dark grey-brown gneiss)
    cr_bed="#6a605a", cr_l="#585049", cr_m="#433d3b", cr_s="#33302f", cr_d="#272425",
    # the pond
    lake=[(0, "#3e7f92"), (1, "#1c4a5c")], lake_tint="#1b4656", lake_a=0.42, ice="#e3ecf1", ice_rim="#b7c7d4",
    lip="#7a6a5a",
    # foreground scree
    sc1="#ad9070", sc2="#977a5c", sc3="#7e644b", path="#c7b18c", path_edge="#a48c6a",
    grass="#c49a4a", grass_sh="#8f6c34",
    stone_l="#958a82", stone_m="#736a66", stone_s="#565052", stone_d="#423d3e",
)
NIGHT_OVER = dict(
    sky=[(0, "#060826"), (0.5, "#171a52"), (0.85, "#2c2e6c"), (1, "#3a3a7a")],
    plume="#7c84bc",
    ev_l1="#3e4478", ev_l2="#343a6c", ev_l3="#2c3160", ev_s1="#1c1f4a", ev_s2="#16183e",
    band="#5e5c86", band_sh="#2e2e58", ev_snow="#b4bde8", ev_lip="#6e78b2", ev_step="#20234e",
    ev_snow_sh="#4c5490", ev_step_sh="#121436",
    sn1="#b9c2ec", sn2="#a3addc", sn3="#8f99cc", sh1="#4a5292", sh2="#3c4384",
    far1="#98a2d6", far_sh="#3e4684",
    ice1="#b2bce6", ice2="#9aa4d6", ice_sh="#4a5290",
    lake=[(0, "#1c2258"), (1, "#10143a")], lake_tint="#10143a", lake_a=0.45, ice="#8a94c8", ice_rim="#4c5490",
)


def _night(c):
    out = {}
    for k, v in c.items():
        if isinstance(v, str) and v.startswith("#"):
            out[k] = EK.mix(v, "#14163e", 0.74)
        else:
            out[k] = v
    out.update(NIGHT_OVER)
    return out


PAL = {"noon": NOON, "night": _night(NOON)}
# small things' own inks (lodges, chorten, flags, tents, people, yaks)
THINGS = {
    "noon": dict(
        lodge=dict(wall="#8c8178", wall_dk="#6a6058", wall_lt="#a59a8e", gable="#a89c90", eave_sh="#4e4642",
                   frame="#3f6fb8", glass="#2a2430"),
        roofs=[("#2f63c2", "#22468c"), ("#3e8a58", "#2b6440"), ("#c43a2a", "#8c2a22")],
        frames=["#d6a640", "#2f63c2", "#3e8a58"],
        chorten=dict(white="#f6efdc", white_sh="#b9b8cc", gold="#d9a63c", gold_sh="#9c7428", red="#b8452e",
                     eye="#2a2440"),
        flags=["#2f62c4", "#f4f2ea", "#d23a2a", "#3e9a50", "#f2c230"], string="#4a3c34", pole="#6a5444",
        tents=[("#ec7a2a", "#b4561e"), ("#f2c230", "#b88f22")], door="#3a2a24",
        people=[("#d23a2a", "#9a2a22"), ("#2f62c4", "#22468c")], legs="#2e2a34", head="#e0b48c", pack="#4a4a3a",
        yak=dict(body="#3a2e2a", deep="#271f1d", lit="#6a5646", horn="#e6dcc8", pack_top="#d8cdb4",
                 load1="#c8452e", load1_lt="#e06a4a", load2="#2f62c4", load2_lt="#5a86d8", load3="#d6a640",
                 load3_lt="#ecc468", legs="#2e2a34", coat="#7a3a2e", coat_lt="#a2503c", head="#d8aa84",
                 stick="#5a4434"),
        smoke=("#e6e2da", "#fbf8f2"), lamp="#ffcf6a", bird="#1e1c2a"),
}


def _things_night():
    n = {}
    for k, v in THINGS["noon"].items():
        if isinstance(v, dict):
            n[k] = {kk: EK.mix(vv, "#14163e", 0.72) for kk, vv in v.items()}
        elif isinstance(v, list):
            n[k] = [tuple(EK.mix(x, "#14163e", 0.7) for x in e) if isinstance(e, tuple) else EK.mix(e, "#14163e", 0.7)
                    for e in v]
        elif isinstance(v, tuple):
            n[k] = tuple(EK.mix(x, "#14163e", 0.7) for x in v)
        else:
            n[k] = EK.mix(v, "#14163e", 0.7)
    n["lodge"]["glass"] = "#0c0d24"
    n["smoke"] = ("#4e5288", "#6a70aa")
    n["lamp"] = "#ffcf6a"
    n["tents"] = [("#f0a850", "#b86a30"), ("#e8c060", "#a88a3a")]   # lit from inside at night
    return n


THINGS["night"] = _things_night()


def ledge(s, x, y, L, t, sl, top, lip, step):
    """One short snow ledge in the standard's language: a lit snow top with blunt ends over a shaded snow lip,
    seated on a dark rock step; it rises gently to the right with the strata (slope sl per unit x)."""
    def ty(u):
        return y + u * L * sl
    s.p(path([(x + 1, ty(0) + t * 0.7), (x + L + 2, ty(1) + t * 0.5), (x + L, ty(1) + t + 2.4),
              (x + L * 0.5, ty(0.5) + t + 3.2), (x + 3, ty(0) + t + 2)]), step)
    s.p(path([(x, ty(0) + t * 0.45), (x + L, ty(1) + t * 0.35), (x + L - 1.5, ty(1) + t * 0.9),
              (x + L * 0.6, ty(0.6) + t * 1.12), (x + L * 0.3, ty(0.3) + t * 1.2), (x + 1.5, ty(0) + t * 1.05)]), lip)
    s.p(path([(x, ty(0) + t * 0.5), (x + 1.2, ty(0) - 0.6), (x + L * 0.45, ty(0.45) - 0.6), (x + L * 0.45 + 1.5, ty(0.45) + 0.6),
              (x + L - 1, ty(1) + 0.4), (x + L, ty(1) + t * 0.4), (x + L * 0.5, ty(0.5) + t * 0.62), (x + 1, ty(0) + t * 0.6)]), top)


def band(s, x0, x1, y0, th, sl, ink, seed):
    """A short rock band lying across a snow face: blunt stepped ends, uneven thickness (never a ruled stripe)."""
    g = random.Random(seed)
    n = 5
    top, bot = [], []
    for k in range(n + 1):
        t = k / n
        x = x0 + (x1 - x0) * t
        y = y0 + (x - x0) * sl
        w = th * (0.55 + 0.45 * math.sin(math.pi * (0.15 + 0.7 * t))) * g.uniform(0.85, 1.15)
        top.append((x, y - w * 0.4 + g.uniform(-0.8, 0.8)))
        bot.append((x + 3, y + w * 0.6))
    s.p(path(top + bot[::-1]), ink)


def build(mode, W, H):
    c = PAL[mode]
    T = THINGS[mode]
    night = mode == "night"
    LT = -1                      # light from the left (the sun at noon, the moon at night)
    s = Svg(W, H)
    sx, sy = SUMMIT

    # ---------------------------------------------------------------- sky
    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if night:
        moon = (668, 118)      # on the lit (left) side, outside the title box
        with galib.mark(s, "stars", "stars"):
            stars(s, random.Random(14), 240, 560, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 80
                  or (x < 640 and y < 360 and int(x * 7 + y * 13) % 4 != 0))
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=34, phase=0.2, tilt=-30)

    mark = s.mark()

    # ---------------------------------------------------------------- Changtse (small, white, behind at the left)
    ch = [(0, 500), (80, 452), (160, 410), (238, 372), (262, 378), (300, 400), (350, 432), (430, 470), (430, 720), (0, 720)]
    s.p(path(ch), c["far1"])
    chc = s.clip(path(ch))
    s.add(f'<g clip-path="url(#{chc})">')
    s.p(path([(238, 372), (262, 378), (300, 400), (350, 432), (430, 470), (430, 720), (300, 720), (262, 470)]), c["far_sh"])
    for (x0, y0, x1, y1, w) in []:   # (c3: the one rock streak read as a fang; Changtse stays plain white)
        s.p(path([(x0 - w * 0.3, y0), (x0 + w * 0.3, y0), (x1 + w * 0.7, y1), (x1 - w * 0.6, y1 - 4)]), c["far_rk"])
    # c10: Changtse's dark streaks as two darker grooves on its shade face, starting narrow under the crest and
    # broadening down the fall line (on a shade face grooves read as rock, never as hanging fangs)
    gro = EK.mix(c["far_sh"], c["far_rk"], 0.55)
    s.p(path([(264, 381), (272, 384), (318, 470), (292, 476)]), gro)
    s.p(path([(318, 412), (326, 417), (370, 480), (346, 486)]), gro)
    s.add("</g>")

    # ---------------------------------------------------------------- Everest's black pyramid (the hero)
    # r1-1: Everest's own skyline (ref-1): a short blunt summit crest, the West Ridge falling left in three steep
    # pitches broken by two shoulders, the SE ridge on the right easing to the South Summit hump and then dropping
    # in steps toward the Lhotse-Nuptse side (never a ruled triangle)
    left_sky = [(sx, sy), (896, 214), (880, 236), (858, 262), (846, 268), (826, 300), (800, 334), (784, 342),
                (760, 376), (736, 406), (720, 414), (700, 438)]
    right_sky = [(sx, sy), (930, 208), (952, 222), (974, 236), (990, 234), (1006, 252), (1034, 290), (1060, 316),
                 (1076, 322), (1104, 362), (1140, 410), (1160, 420), (1200, 480)]
    ridge = [(sx, sy), (928, 268), (952, 350), (980, 470), (996, 720)]
    ev = left_sky[::-1] + right_sky[1:] + [(1200, 720), (700, 720)]
    evd = path(ev)
    s.p(evd, c["ev_l2"])
    evc = s.clip(evd)
    s.add(f'<g clip-path="url(#{evc})">')
    # lit planes: a bright upper-left facet, the main face, a darker lower plane
    s.p(path([(sx, sy), (896, 214), (880, 236), (858, 262), (846, 268), (826, 300), (812, 318), (884, 300),
              (918, 236)]), c["ev_l1"])
    s.p(path([(736, 386), (700, 432), (700, 720), (1012, 720), (994, 430), (900, 404), (812, 400)]), c["ev_l3"])
    # shade face right of the ridge, a deeper lower plane
    shade = ridge + [(1160, 720), (1160, sy - 10), (sx + 2, sy - 10)]
    s.p(path(shade), c["ev_s1"])
    s.p(path([(1006, 252), (1034, 290), (1060, 316), (1076, 322), (1104, 362), (1140, 410), (1160, 420), (1200, 480),
              (1200, 720), (1070, 720), (1024, 420), (992, 240)]), c["ev_s2"])
    # the Yellow Band: a pale stratum rising to the right, blunt ends, lit on the face, dull in shade
    bt, bb = [], []
    for k in range(11):   # r1: runs out through the SE skyline (a blunt end mid-face read as a stub)
        x = 760 + k * 34
        yc = 346 - (x - 770) * 0.12 + 1.2 * math.sin(k * 1.7)
        th = 11 + 3 * math.sin(k * 0.9 + 0.5)
        bt.append((x, yc - th * 0.5))
        bb.append((x + 2, yc + th * 0.5))
    bd = path(bt + bb[::-1])
    s.p(bd, c["band"])
    shc = s.clip(path(shade))
    s.add(f'<g clip-path="url(#{shc})">')
    s.p(bd, c["band_sh"])
    s.add("</g>")
    # short snow ledges: 12 on the lit face, 6 on the shade face (the standard's ledge language)
    # r1-2: fewer ledges of very different length, grouped where snow sits: the SW face's upper snowfield under
    # the summit (a long ledge and two short ones on one stratum), the Yellow Band's top (one long, one short) and
    # one low step; nothing evenly spaced
    for (x, y, L, t) in [(866, 272, 44, 5.0), (914, 266, 10, 3.6), (842, 300, 14, 4.0),
                         (786, 334, 78, 5.8), (874, 324, 16, 4.0),
                         (754, 410, 22, 5.4), (836, 420, 90, 6.4), (936, 408, 12, 4.4)]:
        ledge(s, x, y, L, t, -0.12, c["ev_snow"], c["ev_lip"], c["ev_step"])
    s.add(f'<g clip-path="url(#{shc})">')
    for (x, y, L, t) in [(944, 270, 40, 4.4), (994, 318, 14, 4.0), (968, 384, 56, 5.4), (1040, 392, 18, 4.6)]:
        ledge(s, x, y, L, t, 0.1, c["ev_snow_sh"], c["ev_step_sh"], c["ev_step_sh"])
    s.add("</g>")
    s.add("</g>")
    # the summit plume (c9: it rose above the summit like a feather): blown snow leaves the summit on its lee side,
    # its top edge starting AT the summit point and falling gently downwind, its belly lying over the upper shade
    # face; two flat tones (a longer outer veil mixed toward the sky, a shorter bright core), tapering to a point
    # r1-3: a thin tapering streamer (it read as a flat blade/hat): narrow veil + short core, rooted below the
    # summit point on the lee side so it clearly leaves the rock
    for (ln, wd, drop, tone, sd) in [(104, 9, 26, 0.45, 121), (54, 5, 14, 0.0, 122)]:
        g = random.Random(sd)
        top, bot = [], []
        n = 14
        for j in range(1, n + 1):
            t = j / n
            x = sx + 3 + ln * t
            yt = sy + 4 + drop * 0.6 * t ** 1.1 + 0.8 * math.sin(t * 5.0 + sd) * t + g.uniform(-0.2, 0.2)
            w = wd * t ** 0.5 * (1 - 0.85 * t ** 2.2)
            top.append((x, yt))
            bot.append((x - 3 * t, yt + w))
        tip = (sx + 3 + ln * 1.05, sy + 4 + drop * 0.64)
        s.p(smooth_path([(sx + 1, sy + 3)] + top + [tip] + bot[::-1] + [(sx + 3, sy + 7)]),
            EK.mix(c["plume"], c["sky"][1][1], tone))

    # ---------------------------------------------------------------- the Khumbu Icefall (a tumble of big blocks)
    icd = path([(874, 572), (902, 580), (1000, 650), (1110, 740), (760, 740), (830, 650)])
    s.p(icd, c["ice_sh"])
    icc = s.clip(icd)
    s.add(f'<g clip-path="url(#{icc})">')
    # c8: two big planes only (a lit tumble facing the sun, the rest turned away in blue) and one mid step; the
    # thin planes between them showed as slivers at 4K
    s.p(path([(860, 560), (906, 572), (936, 640), (960, 700), (930, 740), (760, 740), (830, 650)]), c["ice1"])
    s.p(path([(936, 640), (990, 690), (1010, 740), (930, 740), (960, 700)]), c["ice2"])
    s.add("</g>")

    # ---------------------------------------------------------------- the West Shoulder (broad snowy pyramid)
    # lowered about its foot (a poster liberty, like the standard's crag) so Everest reads as the summit
    KW = 0.86
    s.add(f'<g transform="translate(0,{720 * (1 - KW):.1f}) scale(1,{KW})">')
    ws = [(0, 560), (120, 500), (260, 430), (400, 368), (520, 330), (610, 318), (700, 372), (790, 425), (850, 470),
          (884, 520), (872, 600), (846, 740), (0, 740)]
    wsd = path(ws)
    # r1-4: toned down like the standard's side ranges: the body in the blue-grey shade ink, snow only on the
    # upper face under the crest
    s.p(wsd, c["sh1"])
    wsc = s.clip(wsd)
    s.add(f'<g clip-path="url(#{wsc})">')
    s.p(path([(610, 318), (520, 330), (400, 368), (260, 430), (120, 500), (0, 560), (0, 610), (180, 540), (330, 470),
              (470, 470), (600, 420)]), c["sn3"])
    s.p(path([(610, 318), (520, 330), (400, 368), (330, 440), (470, 470), (600, 420)]), c["sn1"])
    s.p(path([(260, 430), (120, 500), (0, 560), (0, 740), (250, 740), (300, 560), (330, 470)]), EK.mix(c["sh1"], c["sn3"], 0.35))
    # the face turned to the icefall, in shade, with one darker spur plane broadening downward
    s.p(path([(610, 318), (700, 372), (790, 425), (850, 470), (884, 520), (872, 600), (846, 740), (700, 740),
              (668, 540), (640, 430)]), c["sh2"])
    s.p(path([(744, 400), (760, 412), (840, 740), (770, 740)]), EK.mix(c["sh2"], c["rk_s"], 0.5))
    # (c2: the crest rock ribs read as hanging fangs; the shoulder's rock is its lower buttresses only)
    # the lower face: rock buttresses rising out of the moraine (broad blunt shapes, two tones)
    s.p(path([(0, 640), (170, 604), (330, 632), (520, 610), (640, 636), (700, 660), (720, 740), (0, 740)]), c["rk_l"])
    s.p(path([(520, 610), (640, 636), (700, 660), (720, 740), (560, 740), (580, 676)]), c["rk_m"])
    s.p(path([(700, 660), (760, 640), (820, 670), (846, 740), (720, 740)]), c["rk_s"])
    # (c6 tried a broad rock buttress on the icefall-facing face: it read as a dark monolith; dropped)
    s.add("</g>")
    s.add("</g>")

    # ---------------------------------------------------------------- Nuptse (broad white wall, lowered)
    KN = 0.80
    s.add(f'<g transform="translate(0,{720 * (1 - KN):.1f}) scale(1,{KN})">')
    nu = [(1080, 740), (990, 650), (930, 590), (900, 562), (940, 520), (990, 482), (1050, 446), (1110, 414), (1170, 390), (1230, 368),
          (1290, 352), (1340, 364), (1400, 356), (1460, 374), (1520, 368), (1570, 386), (1610, 394), (1610, 740)]
    nud = path(nu)
    s.p(nud, c["sn3"])
    nuc = s.clip(nud)
    s.add(f'<g clip-path="url(#{nuc})">')
    # fluting as a few big calm planes (the standard's angular facets): each crest summit throws a shade facet
    # down its lee side, leaning down the fall line; a brighter sun plane on the wall's upper left
    s.p(path([(896, 560), (940, 520), (990, 482), (1050, 446), (1110, 414), (1170, 390), (1230, 368), (1290, 352),
              (1240, 450), (1140, 530), (1020, 590), (896, 630)]), c["sn1"])
    # r1-4: the sun face's lower half turns blue-grey (snow only high up), with two broad muted rock ribs running
    # down the fall line from under the sun plane, narrow at the top and broadening downward (ref-1: Nuptse's
    # dark ribbed lower face)
    s.p(path([(896, 630), (1020, 590), (1140, 530), (1240, 450), (1290, 352), (1300, 520), (1360, 740), (890, 740)]),
        c["sh1"])
    # (r1-4 tried two muted rock ribs on the sun face: narrow-topped, they read as upward fangs; dropped)
    # c7: one ridge from Nuptse's highest summit splits the wall into a sun face (left) and a shade face (right), as
    # on the standard's pyramid; the shade face carries two darker grooves under its lesser summits (the shared
    # facets() lines crossed each other into X shapes here)
    s.p(path([(1290, 352), (1340, 364), (1400, 356), (1460, 374), (1520, 368), (1570, 386), (1610, 394), (1610, 740),
              (1360, 740), (1300, 520)]), c["sh2"])
    s.p(path([(1400, 357), (1414, 360), (1510, 600), (1430, 612)]), EK.mix(c["sh2"], c["rk_s"], 0.55))
    s.p(path([(1520, 369), (1532, 372), (1600, 560), (1540, 570)]), EK.mix(c["sh2"], c["rk_s"], 0.55))
    # (c11 tried two short rock bands crossing the ridge: they read as floating brown planks; Nuptse's rock is its
    # lower wall only)
    # the lower wall: a broad band of grey-brown rock and shaded ice, its top edge in broad steps (ref-2)
    s.p(path([(896, 630), (1000, 606), (1150, 640), (1300, 604), (1470, 612), (1610, 600), (1610, 740), (890, 740)]), c["sh2"])
    s.p(path([(1000, 606), (1150, 640), (1220, 690), (1160, 740), (1040, 740), (1060, 680)]), c["rk_m"])
    s.p(path([(1300, 604), (1470, 612), (1610, 600), (1610, 740), (1330, 740), (1350, 670)]), c["rk_l"])
    s.p(path([(1470, 612), (1610, 600), (1610, 740), (1530, 740), (1540, 670)]), c["rk_s"])
    s.add("</g>")
    s.add("</g>")

    # ---------------------------------------------------------------- glacier trough, moraine, trail
    # the rubble band in front of every wall base (so no snow slab ends on a straight line)
    s.p(smooth_path([(-10, 692), (200, 688), (420, 696), (640, 704), (760, 716), (900, 722), (1060, 718),
                     (1300, 712), (1610, 708)], close=False) + f" L1610,{WATER + 4} L-10,{WATER + 4} Z", c["gl1"])
    # the icefall's snout: one broken ice front seated on the glacier, its top in a few big uneven blocks, the
    # blocks' sides turned from the sun in blue (one mass, never a row of boxes)
    sn = [(796, 736), (808, 714), (834, 708), (850, 694), (876, 700), (900, 686), (928, 698), (958, 692), (986, 704),
          (1016, 700), (1046, 714), (1072, 736)]
    s.p(path(sn), c["ice1"])
    for (a, b, c_) in [((850, 694), (876, 700), (868, 730)), ((900, 686), (928, 698), (920, 730)),
                       ((958, 692), (986, 704), (990, 730)), ((1016, 700), (1046, 714), (1050, 730))]:
        s.p(path([a, b, (c_[0] + 8, c_[1]), (c_[0] - 10, c_[1])]), c["ice_sh"])
    # rubble lumps over the snout's foot so the ice never ends on a ruled line
    s.p(smooth_path([(780, 744), (800, 734), (842, 732), (872, 727), (906, 733), (934, 731), (982, 734), (1012, 729),
                     (1048, 733), (1090, 744)]), c["gl1"])
    # r1-5: only four pinnacles of very different size, grey-white (a row of white cones read as tents), the
    # lateral moraine drawn next covers their feet
    pin = EK.mix(c["ice2"], c["gl1"], 0.3)
    for k, (x, h) in enumerate([]):   # (r1-5: behind the bigger caravan they read as spikes; the glacier stays calm)
        EK.pinnacle(s, x, 736 - k * 0.4, h, pin, c["ice_sh"], 40 + k, light=LT)
    # the lateral moraine the trail runs on, one tone, the worn trail a pale strip along its crest
    s.p(smooth_path([(840, 762), (900, 748), (1100, 742), (1300, 740), (1610, 736)], close=False)
        + f" L1610,{WATER + 4} L840,{WATER + 4} Z", c["mo_m"])
    s.p(path([(x, trail_y(x) + 0.8) for x in range(900, 1611, 30)] + [(x, trail_y(x) + 3.0) for x in range(1610, 899, -30)]),
        c["mo_l"])

    def knoll(pts):
        d = smooth_path(pts)
        s.p(d, c["mo_l"])   # one flat tone (a lit flank read as a pasted plank)
    knoll(KNOLL_L)
    knoll(KNOLL_R)

    # ---------------------------------------------------------------- Gorak Shep's sand flat (the cluster's shelf)
    shelf = [(330, WATER + 4), (344, 766), (380, 752), (460, 744), (560, 740), (660, 742), (760, 748), (840, 760),
             (880, WATER + 4)]
    s.p(smooth_path(shelf), c["sand"])
    s.p(smooth_path([(560, 780), (700, 774), (820, 772), (872, 780), (880, WATER + 4), (540, WATER + 4)]), c["sand2"])

    # ---------------------------------------------------------------- the Kala Patthar crag (the one framing mass)
    cr = [(0, 404), (38, 410), (52, 424), (96, 440), (112, 462), (150, 486), (168, 514), (196, 538), (210, 568),
          (236, 594), (252, 626), (272, 650), (300, 700), (316, 722), (334, 750), (356, WATER + 4), (0, WATER + 4)]
    crd = path(cr)
    s.p(crd, c["cr_m"])
    crc = s.clip(crd)
    s.add(f'<g clip-path="url(#{crc})">')
    s.p(path([(0, 400), (38, 406), (52, 420), (96, 436), (112, 458), (150, 482), (156, 500), (120, 590), (40, 640), (0, 650)]),
        c["cr_l"])
    s.p(path([(150, 490), (196, 546), (232, 596), (210, 690), (150, 650), (120, 590)]), c["cr_m"])
    s.p(path([(232, 596), (268, 648), (300, 700), (330, 748), (360, 800), (250, 800), (210, 690)]), c["cr_s"])
    s.p(path([(0, 650), (40, 640), (120, 590), (150, 650), (210, 690), (250, 800), (0, 800)]), c["cr_m"])
    # bedding ledges dipping right: a lit top over a dark undercut, unequal lengths
    # (c4: isolated wedges read as pasted planks) the gneiss beds run in from the frame edge along a few bedding
    # planes, each a chain of steps of very different length broken by rock gaps, thinning toward the crest
    gb = random.Random(77)
    # r1-7: two broad beds that are part of the rock's planes (thin chains read as pasted sticks): each a wide
    # lit bed plane running in from the frame edge over a broad shaded underside, unequal lengths
    for (y0, L, dip, t1, t2) in []:   # (r1-7: even one broad bed read as a plank jutting from the frame; the crag
        x0 = -30                        # is carried by its big planes alone, like the standard's crag faces)
        s.p(path([(x0, y0), (x0 + L, y0 + L * dip), (x0 + L - 18, y0 + L * dip + t2), (x0, y0 + t2 + 3)]), c["cr_s"])
        s.p(path([(x0, y0 - t1), (x0 + L * 0.7, y0 + L * 0.7 * dip - t1 * 0.75), (x0 + L, y0 + L * dip), (x0, y0)]),
            EK.mix(c["cr_m"], c["cr_bed"], 0.55))
    for (yb0, dip_b, segs) in []:
        for (x0, L) in segs:
            y0 = yb0 + (x0 + 30) * dip_b + gb.uniform(-3, 3)
            dip = dip_b + gb.uniform(-0.03, 0.03)
            t1, t2 = gb.uniform(7, 10), gb.uniform(6, 9)
            s.p(path([(x0 + 4, y0 + 2), (x0 + L, y0 + L * dip + 2), (x0 + L - 10, y0 + L * dip + t2), (x0 + 8, y0 + t2 + 2)]),
                c["cr_s"])
            s.p(path([(x0 + 10, y0 - t1), (x0 + L * 0.85, y0 + L * dip - t1 * 0.6), (x0 + L, y0 + L * dip), (x0, y0)]),
                c["cr_bed"])
    s.add("</g>")
    # crest blocks on the crag's skyline: a few seated angular blocks (lit top, shade drop face)
    for (xk, w_, h_) in []:   # (crest blocks dropped: they read as teeth on the skyline)
        def ctop(x):
            for (ax, ay), (bx, by) in zip(cr, cr[1:]):
                if ax <= x <= bx:
                    return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
            return cr[-1][1]
        ya, yb = ctop(xk), ctop(xk + w_)
        tl = (xk + w_ * 0.2, ya - h_)
        tr = (xk + w_ * 0.75, ya + (yb - ya) * 0.75 - h_ * 0.7)
        s.p(path([(xk, ya + 4), tl, tr, (xk + w_, yb + 4), (xk + w_, yb + 20), (xk, ya + 20)]), c["cr_m"])
        s.p(path([tr, (xk + w_, yb + 4), (xk + w_, yb + 16), (xk + w_ * 0.8, tr[1] + h_ * 0.5)]), c["cr_s"])
        s.p(path([(xk + 2, ya + 3), tl, tr, (tr[0] - 4, tr[1] + h_ * 0.25), (xk + 4, ya + 10)]), c["cr_bed"])

    # ---------------------------------------------------------------- the pond mirrors everything above (squeezed)
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, 900))
    K_M = 0.42
    content_ = s.since(mark)
    wc_ = s.clip(f"M0,{WATER} H{W} V{H} H0 Z")
    s.add(f'<g clip-path="url(#{wc_})"><g transform="translate(0,{WATER * (1 + K_M):.1f}) scale(1,{-K_M})">{content_}</g>'
          f'<rect x="0" y="{WATER}" width="{W}" height="{H - WATER}" fill="{c["lake_tint"]}" fill-opacity="{c["lake_a"]}"/></g>')
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 40}" x2="0" '
                  f'y2="{WATER + 100}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.8"/></linearGradient>')
    s.rect(0, WATER + 40, W, H - WATER, f"url(#{gid})")
    # the far shore lip redrawn over the feet, and a pale ice rim at the pond's edges (blunt plates)
    s.p(path([(340, WATER - 1)] + [(x, WATER - 1.5 + 0.8 * math.sin(x / 17.0)) for x in range(360, 1611, 25)]
             + [(1610, WATER + 2.5), (340, WATER + 2.5)]), c["lip"])
    for (x0, x1, th) in []:   # (r1-6: the far-shore plates also read as floating white strips; dropped)
        s.p(path([(x0, WATER + 2), (x0 + 6, WATER + 1.5), (x1 - 8, WATER + 1.5), (x1, WATER + 2.2), (x1 - 12, WATER + 2 + th),
                  (x0 + 14, WATER + 2 + th * 0.8)]), c["ice"])
        s.p(path([(x0 + 14, WATER + 2 + th * 0.8), (x1 - 12, WATER + 2 + th), (x1 - 16, WATER + 3.4 + th),
                  (x0 + 18, WATER + 3.2 + th * 0.8)]), c["ice_rim"])

    # ---------------------------------------------------------------- the life cluster: Gorak Shep
    L = T["lodge"]
    lights = []
    # two dome tents by the first lodge (orange, yellow)
    # r1-9: the cluster a touch bigger so the culture reads at a glance (lodges ~1.15x, chorten ~1.45x, a taller
    # pole and bigger prayer flags); still one cluster on the sand flat
    EK.tent(s, 366, 779, 21, T["tents"][0][0], T["tents"][0][1], T["door"], light=LT)
    EK.tent(s, 391, 782, 16, T["tents"][1][0], T["tents"][1][1], T["door"], light=LT)
    # three stone lodges at different ground y, sized by distance (blue, green, red tin roofs)
    EK.lodge(s, 528, 754, 54, L, T["roofs"][1], 2, light=LT, night=night, lights=lights, frame_ink=T["frames"][0],
             chimney=False)
    chim = EK.lodge(s, 456, 773, 70, L, T["roofs"][0], 1, light=LT, night=night, lights=lights, frame_ink=T["frames"][2])
    EK.lodge(s, 616, 775, 62, L, T["roofs"][2], 3, light=LT, night=night, lights=lights, frame_ink=T["frames"][1],
             chimney=False)
    pass  # (the low stone wall read as a bench; dropped)
    # the chorten and one fan of lungta from its gilt spire to a pole and a cairn
    tip = EK.chorten(s, 706, 774, 0.52, T["chorten"], light=LT)
    ptop = EK.pole(s, 794, 780, 36, T["pole"], L["wall_dk"])
    kp.cairn(s, 756, 787, 24, dict(lit=L["wall_lt"], shade=L["wall_dk"]), 5, light=LT)
    with galib.mark(s, "lungta", "flags"):
        u = ANIM.get("lungta", 0.0)
        EK.lungta(s, tip, ptop, 7, 5, T["flags"], T["string"], u, 1, fw=6.5, fh=8.0)
        EK.lungta(s, tip, (756, 765), 4, 3, T["flags"], T["string"], u, 3, fw=6.5, fh=8.0)
    # two trekkers in bright jackets on the path between the lodges
    EK.trekker(s, 500, 785, 13, T["people"][0][0], T["people"][0][1], T["legs"], T["head"], T["pack"], facing=1)
    EK.trekker(s, 516, 787, 12.5, T["people"][1][0], T["people"][1][1], T["legs"], T["head"], T["pack"], facing=1)
    with galib.mark(s, "lodge-smoke", "smoke"):
        MA.smoke_ribbon(s, chim[0], chim[1], 22, ANIM.get("lodge-smoke", 0.0), T["smoke"][0], T["smoke"][1], wind=1,
                        seed=4, light=LT)
    if night:
        with galib.mark(s, "lodge-lights", "lights"):
            kp.draw_lights(s, lights, T["lamp"])

    # ---------------------------------------------------------------- the yak caravan (a vehicle) and its knolls
    mopen(s, "yak-caravan", "animals")
    if "yak-caravan" in PROBE:
        xs_ = list(range(int(CARAVAN_START) - 120, int(CARAVAN_END) + 20, 10))
        s.p(path([(x, trail_y(x) - 20 * CARAVAN_SC - 6) for x in xs_] + [(x, trail_y(x) + 3.0) for x in xs_[::-1]]), "#ff00ff")
    else:
        EK.caravan(s, CARAVAN_STILL, trail_y(CARAVAN_STILL) + 1.5, T["yak"], ANIM.get("yak-caravan", 0.0), slope=-0.012,
                   sc=CARAVAN_SC)
    mclose(s)
    knoll(KNOLL_L)
    knoll(KNOLL_R)

    # ---------------------------------------------------------------- water accents
    rip = dict(noon=("#79acbc", 0.5), night=("#40488a", 0.55))[mode]
    for k, (rx, ry, rl) in enumerate(RIPPLES):
        with galib.mark(s, f"pond-ripple-{k}", "water"):
            MA.ripple(s, rx, ry, rl, 1.1 + 1.4 * (ry - WATER) / 100, rip[0], rip[1])
    if night:
        with galib.mark(s, "moon-path", "glints"):
            gr = random.Random(95)
            for _ in range(18):
                t_ = gr.random() ** 1.3
                y_ = WATER + 8 + 80 * t_
                x_ = 668 + gr.gauss(0, 18 + 50 * t_)
                ln_ = (5 + 12 * t_) * gr.uniform(0.5, 1.3)
                th_ = 0.6 + 0.8 * t_
                a_ = 0.5 * (1 - 0.55 * t_) * gr.uniform(0.5, 1.0)
                s.p(f"M{x_ - ln_ / 2:.1f},{y_:.1f} Q{x_:.1f},{y_ - th_:.1f} {x_ + ln_ / 2:.1f},{y_:.1f} Q{x_:.1f},"
                    f"{y_ + th_ * 0.7:.1f} {x_ - ln_ / 2:.1f},{y_:.1f} Z", "#e8e6f6", f'fill-opacity="{a_:.2f}"')
        galib.streaks(s, galib.palette("night"), [(456, 756, 0.5), (616, 758, 0.45)], WATER, name="lodge-streaks", seed=7)
    else:
        galib.glints(s, {"glint": "#eef6f6"}, 1100, WATER + 20, WATER + 70, 60, 200, 81, name="pond-glints", n=10)
        galib.birds(s, {"bird": T["bird"]}, [(1236, 214), (1264, 202), (1290, 222)], s=6.5, name="choughs")

    # ---------------------------------------------------------------- the foreground: Kala Patthar's sandy scree
    sh_ = [(-10, 874), (400, 880), (900, 888), (1610, 896)]
    s.p(smooth_path(sh_, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["sc1"])
    s.p(smooth_path([(-10, 916), (300, 940), (700, 972), (1100, 990), (1610, 1000)], close=False)
        + f" L1610,{H + 10} L-10,{H + 10} Z", c["sc2"])
    s.p(smooth_path([(1100, 1040), (1400, 996), (1610, 962)], close=False) + f" L1610,{H + 10} Z", c["sc2"])
    s.p(smooth_path([(-10, 972), (300, 994), (640, 1040)], close=False) + f" L-10,{H + 10} Z", c["sc3"])
    # the near shore: a thin wet rim (r1-6: the ice plates read as floating white strips; dropped)
    for (x0, x1) in []:
        yb_ = 874 + 22 * (x0 + 10) / 1620
        s.p(path([(x0, yb_ + 0.5), (x0 + 16, yb_ - 4.5), (x1 - 20, yb_ - 5.5 + (x1 - x0) * 0.004), (x1, yb_ + 1.5)]), c["ice"])
        s.p(path([(x0 + 16, yb_ - 4.5), (x1 - 20, yb_ - 5.5 + (x1 - x0) * 0.004), (x1 - 24, yb_ - 3.2), (x0 + 20, yb_ - 2.4)]),
            c["ice_rim"])
    s.p(smooth_path([(-10, 874), (400, 880), (900, 888), (1610, 896)], close=False)
        + " " + " ".join(f"L{x},{y + 3}" for x, y in [(1610, 896), (900, 888), (400, 880), (-10, 874)]) + " Z", c["sc3"])
    kp.path_strip(s, [(560, 886), (470, 900), (330, 934), (170, 978), (30, 1034)], 6, 28, c["path"], c["path_edge"])
    # (the contact shadow in the scree's own shade, never a dark tray)
    ROCK = dict(lit=c["stone_l"], mid=c["stone_m"], shade=c["stone_s"], deep=EK.mix(c["sc3"], c["stone_d"], 0.35))
    # angular gneiss boulders seated in the corners
    for (bx, by, bw, bh, sd) in [(96, 962, 130, 56, 4), (232, 1004, 64, 28, 6), (1462, 972, 150, 62, 1), (1318, 1004, 62, 26, 2)]:
        ka.boulder(s, bx, by, bw, bh, ROCK, sd, light=LT, lichen=False, crack=ROCK["mid"])
    # a few flat stones graded by nearness, near the corner boulders and the path's edge (none in the calm centre)
    for k, (x_, y_, w_) in enumerate([(170, 948, 14), (34, 990, 22), (300, 986, 16), (420, 912, 10), (1380, 990, 18),
                                      (1548, 1000, 24), (1290, 940, 12), (1530, 900, 10), (110, 1012, 18)]):
        MA.stone(s, x_, y_, w_, dict(lit=c["stone_l"], shade=c["stone_m"]), 7100 + k, light=LT, ground=c["sc3"], flat=0.7)
    # water-worn stones along the near shore at the two ends (the calm centre stays bare)
    for k, x_ in enumerate((24, 70, 128, 186, 1330, 1392, 1470, 1540, 1590)):
        y_ = 874 + 22 * (x_ + 10) / 1620 + 5 + (k % 2) * 3
        MA.stone(s, x_, y_, 9 + (k * 7) % 8, dict(lit=c["stone_l"], shade=c["stone_m"]), 7300 + k, light=LT,
                 ground=c["sc3"], flat=0.6)
    # a small cairn at the bottom right, its flags tied to the big boulder
    kp.cairn(s, 1370, 958, 52, ROCK, 8, light=LT)
    with galib.mark(s, "cairn-flags", "flags"):
        u = ANIM.get("cairn-flags", 0.0)
        # r1-11: both ends tied: the cairn's top stone and the big boulder's upper-left corner
        EK.lungta(s, (1372, 919), (1458, 932), 6, 4, T["flags"], T["string"], u, 2, fw=6.5, fh=8.0, amp=1.4)
    # cushions of brown-gold grass that sway a little (frames in the app)
    for k, (x_, y_, w_, sd) in enumerate(CUSHIONS):
        nm = f"cushion-{k + 1}"
        u_ = ANIM.get(nm, 0.0)
        lean = -(1.2 + 1.6 * math.sin(TAU * (u_ - x_ / 1400.0)))
        mopen(s, nm, "plants")
        s.add(f'<g transform="translate({x_},{y_}) skewX({lean:.3f}) translate({-x_},{-y_})">')
        EK.cushion(s, x_, y_, w_, c["grass"], c["grass_sh"], sd, light=LT)
        s.add("</g>")
        mclose(s)
    return s.text()


def mirror_tint(mode):
    return PAL[mode]["lake_tint"], float(PAL[mode]["lake_a"])


if __name__ == "__main__":
    t = render_all(build, "everest", "noon", frame=FRAME)
    print("mean s", sum(t) / len(t))
