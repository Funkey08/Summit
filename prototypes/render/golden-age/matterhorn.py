"""The Matterhorn from the Riffelsee, as a golden-age travel poster (after Cardinaux's 1908 Zermatt poster).

Run: nice uv run --with numpy --with pillow --with skia-python python matterhorn.py
"""
import math
import random
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))
import galib  # noqa: E402  (c2: motion marks + stepped halos)
from s3marks import mopen, mclose  # noqa: E402
from poster import (Svg, load_peak, ridge_pts, path, smooth_path, mirror, stars, render_all, cumulus, moon_path, blob)
import kit_photos as kp  # noqa: E402  (g-details-b: details redrawn from photographs)
import kit_photos_alps as ka  # noqa: E402  (g-details-b c3: new alpine kit functions)
from matterhorn_kit_inks import KIT  # noqa: E402
import matterhorn_anim as MA  # noqa: E402  (clean-up: waving flag, smoke ribbon, train, ripples)

PEAK = load_peak("matterhorn")
DY = 40.0

# ---- clean-up (art/golden-age-matterhorn-clean): animation phases and the app export's hooks
# ANIM[mark name] = phase u in [0, 1) for the frame-animated marks (u = 0 is the still); export_matterhorn_look.py
# renders FRAMES[name] = (frames, fps) of each. PROBE_TRAIN draws the train's whole swept band in magenta instead of
# the train, so the exporter can find what stands in front of the track (and of its reflection).
ANIM = {}
PROBE_TRAIN = False
FRAMES = {"swiss-flag": (12, 10), "chalet-smoke": (24, 10)}
FRAME = (1.25, 700)
# the Gornergrat line on the right-hand slope: a straight rack gradient climbing to the right; the train hides
# behind the shore knoll at its lower end and leaves the frame at the right
RAIL_X0, RAIL_Y0, RAIL_G = 1060.0, 762.0, 0.12


def rail_y(x):
    return RAIL_Y0 - RAIL_G * (x - RAIL_X0)


TRAIN_X = 1140.0            # the still: the rear end of the train (design x)
TRAIN_SPAN = (962.0, 1700.0)   # the rear end's travel: hidden behind the knoll -> well past the right edge
# lenses of light on the open lake (x, y, length): below the reflections, longer toward the viewer
RIPPLES = [(318, 806, 44), (552, 797, 28), (742, 826, 58), (918, 803, 36), (1062, 840, 52), (1196, 816, 32),
           (452, 846, 62), (842, 856, 40), (1150, 866, 66), (640, 868, 54)]
MOTION = {f"lake-ripple-{k}": {"type": "bob", "ax": (7, 10, 6, 9, 12, 8, 11, 7, 13, 10)[k], "ay": 0,
                               "period": (7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 7.2, 3.6, 7.2, 7.2)[k],
                               "phase": round((k * 0.37) % 1, 3)} for k in range(len(RIPPLES))}


def ymap(y):
    return y + DY


def _mixc(a, b, t):
    a, b = a.lstrip("#"), b.lstrip("#")
    return "#" + "".join(f"{round(int(a[i:i + 2], 16) * (1 - t) + int(b[i:i + 2], 16) * t):02x}" for i in (0, 2, 4))


PAL = {
    "noon": dict(
        sky=[(0, "#1d3a8c"), (0.5, "#4f82c8"), (0.85, "#a9c9e4"), (1, "#dbe8ee")],
        far="#9db2d6", far_snow="#e9f0f9", far_shade="#c4d3ea",
        east="#a8978a", east_mid="#968478", east_dark="#867469", east_snow="#fbf8f2", east_snow2="#d6d0c6", north="#3e4f8c", north_step="#33417a", north_snow="#a8bce0",
        block="#6c5a52", glacier="#eef3fa", glacier_shade="#bccbe6", foot="#56628c",
        crag="#26332f", crag2="#3a4a40", crag_rust="#6a4a34", crag_lichen="#7f8c70",
        slope="#8a6e40", slope2="#6e5632", lip="#7c6e58", lip2="#5d5244",
        lake=[(0, "#2e6a78"), (1, "#173f4c")], lake_tint="#174150", lake_a=0.42, streak="#c6e0ea",
        turf="#6f7a3a", turf2="#525d2c", turf3="#3c4622", boulder="#9aa09a", boulder2="#6f7672",
        tuft="#fbf8f0", stem="#c9b98a", train="#c8302a", twin="#f6efe0", hut="#f2ece0", hutwin=None, light="left"),
    "night": dict(
        sky=[(0, "#070a26"), (0.55, "#1a1d55"), (0.9, "#323475"), (1, "#3f3f80")],
        far="#2a2e66", far_snow="#7d86c2", far_shade="#565e9e",
        # G-s1 c4 (balance-c3 sev 3: the peak went navy and vanished into the sky): the moonlit (right) face is
        # a pale rock value well above the sky, the shade face a step darker than the sky behind it
        # g-details-b c4 (audit: the night east face is a flat black silhouette): the shade face lifted to a dark
        # moonlit-sky value so its strata, couloirs and ledges read, still darker than the sky behind it
        east="#14173d", east_mid="#0f1134", east_dark="#0b0d2c", east_snow="#5660a0", east_snow2="#0b0d2c", north="#6a72b0", north_step="#585f9e", north_snow="#dde4fa",
        block="#0f1133", glacier="#9aa6d8", glacier_shade="#4a5290", foot="#1e2152",
        crag="#0b0d22", crag2="#12152e", crag_rust="#1b1a36", crag_lichen="#23264a",
        slope="#171838", slope2="#10112c", lip="#1c1d40", lip2="#121330",
        lake=[(0, "#1c2258"), (1, "#10143a")], lake_tint="#10143a", lake_a=0.45, streak="#f1e2ad",
        turf="#15173a", turf2="#101230", turf3="#0b0c26", boulder="#2a2c58", boulder2="#1c1e44",
        tuft="#9aa0d4", stem="#4a4a80", train="#3a1830", twin="#ffcf6a", hut="#2a2c5c", hutwin="#ffcf6a", light="right"),
    "dawn": dict(
        sky=[(0, "#2a2f7c"), (0.45, "#6f5c9e"), (0.8, "#e59a90"), (1, "#f7c38e")],
        far="#7a6fa6", far_snow="#f3c6b8", far_shade="#a493c0",
        east="#ea8a5c", east_mid="#d87a54", east_dark="#c86a4e", east_snow="#ffe1c6", east_snow2="#e6b49e", north="#4a4c90", north_step="#3e3f80", north_snow="#9ea4d8",
        block="#b85a44", glacier="#f6cdbf", glacier_shade="#a99ccc", foot="#5a5690",
        crag="#1c1d3a", crag2="#2a2a4c", crag_rust="#4a2f3a", crag_lichen="#4e4c6a",
        slope="#6a4a4a", slope2="#4e3842", lip="#5e4a56", lip2="#433848",
        lake=[(0, "#5a5a9c"), (1, "#2a2d68")], lake_tint="#2a2d68", lake_a=0.4, streak="#ffd6b0",
        turf="#4e4a52", turf2="#3c3844", turf3="#2a2836", boulder="#8a7c8e", boulder2="#5c5268",
        tuft="#fff1e6", stem="#a88c8a", train="#c8302a", twin="#ffe0a0", hut="#ffe8d0", hutwin=None, light="left"),
}


def build(mode, W, H):
    BANNER = False  # c14: the summit banner cloud read as a sticker at every width tried; the clear sky reads cleaner
    c = PAL[mode]
    mk_ = mode
    KI = KIT[mode]
    LT = -1 if c["light"] == "left" else 1
    s = Svg(W, H)
    WATER = ymap(PEAK["water"]["y"])  # ~765
    sx, sy = min(ridge_pts(PEAK["layers"][2]["ridge"], ymap, tol=2.5), key=lambda p: p[1])
    banner = None

    s.rect(0, 0, W, WATER + 2, s.vgrad(c["sky"], 0, WATER))
    if mode == "night":
        moon = (1150, 262)  # eve c1: inside the reframed view (k 1.25 about y 700)
        with galib.mark(s, "stars", "stars"):
            # g-details-b c4 (audit: the title area is full of stars and sparkles): the upper-left title box (app 40% x
            # 35% = frame x < 512, y < 427) keeps only one star in four
            stars(s, random.Random(12), 260, 600, avoid=lambda x, y: math.hypot(x - moon[0], y - moon[1]) < 70
                  or (x < 512 and y < 427 and int(x * 7 + y * 13) % 4 != 0))
        galib.glow(s, *moon, 112, "#c9c3ef", 0.3, steps=3)  # c2: stepped crisp rings, no soft glow
        galib.moon(s, {"moon": "#fbf3d6"}, *moon, r=40, phase=0.5, tilt=180)  # G-s1 c5: a half moon lit from the right (set stamp: one crescent/disc everywhere)
    if mode == "noon" and BANNER:
        # (c14: off, read as a sticker) a banner cloud in the summit's lee (right): a soft body hugging the summit that tears into ragged
        # strands downwind; three layered values (lit top, white body, blue-grey underside), no blur
        br = random.Random(23)
        parts = []
        for k, (dy0, ln, wd, drop, col, op) in enumerate([
                (30, 230, 20, 20, "#c7d3ea", 0.95), (18, 300, 22, 10, "#f7f4ec", 0.95), (10, 180, 13, -6, "#ffffff", 0.9),
                (40, 150, 10, 30, "#c7d3ea", 0.7), (24, 380, 6, 16, "#f7f4ec", 0.55)]):
            x0, y0 = sx + 2, sy + dy0
            top, bot = [], []
            n = 10
            for j in range(n + 1):
                t = j / n
                x = x0 + ln * t
                y = y0 + drop * t ** 1.3 + 3 * math.sin(t * 6 + k)
                w = (wd * math.sin(math.pi / 2 * min(1.0, t * 2.5 + 0.15)) ** 0.6 * (1 - 0.7 * t)) * 0.42 + 0.7
                top.append((x, y - w * br.uniform(0.7, 1.15)))
                bot.append((x, y + w * br.uniform(0.4, 0.8)))
            parts.append(f'<path d="{smooth_path(top + bot[::-1])}" fill="{col}" fill-opacity="{op}"/>')
            for q in range(2):  # c13: torn-off wisps dropped (read as loose stickers); rng draws kept so strands stay put
                t0 = 1.04 + 0.15 * q + br.uniform(0, 0.06)
                wl = br.uniform(16, 34) * (1 - 0.3 * q)
        banner = "".join(parts)

    mark = s.mark()
    # far ranges (13-25 km): pale, snow-capped, the Cardinaux blue
    far = ridge_pts(PEAK["layers"][1]["ridge"], ymap, tol=3.0)
    fd = path(far + [(1600, WATER + 6), (0, WATER + 6)])
    s.p(fd, c["far"])
    fc = s.clip(fd)
    s.add(f'<g clip-path="url(#{fc})">')
    s.p(path([(x, y - 2) for x, y in far] + [(x, y + 18 + 10 * math.sin(x / 23.0)) for x, y in far[::-1]]), c["far_snow"])
    s.add("</g>")

    # ---- Matterhorn (layer 2), true ridge simplified into big facets
    ridge = PEAK["layers"][2]["ridge"]
    pts = ridge_pts(ridge, ymap, tol=2.5)
    S = min(pts, key=lambda p: p[1])
    sx, sy = S
    m = path(pts + [(1600, WATER + 6), (0, WATER + 6)])
    mc = s.clip(m)
    s.add(f'<g clip-path="url(#{mc})">')
    s.p(m, c["glacier"])
    # glacier shading bands on the shoulders (Theodul / Furgg glaciers)
    s.p(path([(0, 600), (300, 575), (520, 560), (640, 600), (700, 640), (0, 700)]), c["glacier_shade"])
    s.p(path([(0, 650), (400, 640), (700, 665), (1600, 700), (1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    # the pyramid: east face (lit, left of the Hornli ridge) and north face (shade, right)
    hornli = [(sx + 4, sy + 6), (sx + 40, sy + 70), (sx + 95, sy + 165), (sx + 160, sy + 262), (sx + 250, sy + 360), (sx + 330, sy + 420)]
    foot = [(sx + 330, sy + 420)] + [(x, 640 + 10 * math.sin(x / 31.0) + 6 * math.sin(x / 11.0)) for x in range(int(sx + 230), 300, -24)] + [(300, 640)]
    # c13: the face's left end runs down the shoulder on a slant (a vertical cut at x 300 showed once the crag was lowered)
    east = path([(sx - 2, sy - 2)] + hornli[1:] + foot[1:] + [(170, 610), (40, 560), (40, sy)])
    north = path(hornli + [(sx + 560, 780), (1600, 780), (1600, sy - 10), (sx + 4, sy - 12), (sx - 6, sy - 12)])
    lit_e = c["light"] == "left"
    s.p(east, c["east"])
    s.p(north, c["north"])
    # darker lower band of the east face and the hooked summit block
    s.p(path([(300, sy + 330), (sx + 160, sy + 262)] + hornli[4:] + foot[1:]), c["east_dark"])
    s.p(path([(sx - 2, sy - 2), (sx - 40, sy + 62), (sx + 10, sy + 52), (sx + 40, sy + 70), (sx + 4, sy + 6)]), c["block"])
    # snow ledges: a few broad tapered near-horizontal bands broken by the rock ribs (c3 calm: fewer, thicker, wider
    # spaced -- the thin lattice read as a ruled stack of white slashes)
    rng = random.Random(31)
    ec = s.clip(east)
    s.add(f'<g clip-path="url(#{ec})">')
    # g-details-b (ref-1/ref-3/ref-4: the east face is banded gneiss): a few broad strata bands of unequal
    # thickness in a mid rock ink, rising gently to the right like the ledges, their lower edges stepped, and
    # two couloirs falling from under the summit block; snow ledges then sit on the band tops
    em = c.get("east_mid", c["east_dark"])
    gs = random.Random(5)
    for (y0, th) in [(sy + 105, 26), (sy + 170, 40), (sy + 250, 22), (sy + 300, 34)]:
        top, bot = [], []
        for k in range(0, 14):  # c2: run the strata west over the Theodul shoulder too (it read as a flat tan ridge)
            xx = sx - 360 - 5 * 85 + k * 85
            yy = y0 - (xx - sx) * 0.17
            top.append((xx, yy + gs.uniform(-3, 3)))
            bot.append((xx + 30, yy + th * gs.uniform(0.6, 1.2) - 30 * 0.17))
        s.p(path(top + bot[::-1]), em)
    for (x0, w0, ln) in [(sx - 30, 18, 230), (sx - 110, 24, 300)]:
        s.p(path([(x0, sy + 60), (x0 + w0, sy + 66), (x0 + w0 * 2.2 - ln * 0.35, sy + 60 + ln), (x0 - ln * 0.35, sy + 60 + ln)]), em)
    y = sy + 78
    OLD_LEDGES = False   # c4: the old row-of-dashes loop still runs (draws only) so the north face's rng stays put
    while y < sy + 380:
        x = sx - 330 + rng.uniform(0, 60)
        while x < sx + 300:
            w = rng.uniform(40, 110)
            t = rng.uniform(4, 8)
            tilt = rng.uniform(-0.24, -0.1)
            if rng.random() < 0.55:
                kk = rng.uniform(0.3, 0.7)
                t2 = t * rng.uniform(1.2, 1.7)
                if OLD_LEDGES:
                    s.p(path([(x + w * 0.08, y + t * 0.5 + 1), (x + w, y + w * tilt + t * 0.3), (x + w * 0.96, y + w * tilt + t * 1.05),
                              (x + w * 0.45, y + w * 0.5 * tilt + t * 1.75), (x + w * 0.12, y + t * 1.2)]), c["east_dark"])
                    s.p(path([(x, y + t * 0.5), (x + w * 0.05, y - 1), (x + w * kk, y + w * kk * tilt - 1),
                              (x + w * kk + 3, y + w * kk * tilt + t * 0.25), (x + w * 0.98, y + w * tilt - 0.5),
                              (x + w, y + w * tilt + t * 0.55),
                              (x + w * 0.82, y + w * 0.82 * tilt + t * 0.75), (x + w * 0.6, y + w * 0.6 * tilt + t * 0.7),
                              (x + w * 0.4, y + w * 0.4 * tilt + t2), (x + w * 0.18, y + w * 0.18 * tilt + t2 * 0.85),
                              (x + w * 0.06, y + t2 * 0.9)]), c["east_snow"])
            x += w + rng.uniform(30, 70)
        y += rng.uniform(28, 44)
    # g-details-b c4 (audit: ~15 copies of one white dash at one angle; two earlier attempts reverted): snow as
    # broken ledge SYSTEMS along the strata (ref-1/ref-3): each row follows the bedding (rising right at the
    # strata's 0.17), broken by rock ribs into chains of segments of very different length (6-80), each segment
    # a lit snow top over a thin shaded snow lip, seated on a dark rock step; rows sit on the strata tops and
    # snow gathers (longer, thicker, closer) where a row crosses the two couloirs; the upper face holds less
    lg = random.Random(4404)
    gullies = [(sx - 30, 18), (sx - 110, 24)]   # couloir tops (x at sy + 60) falling left at 0.35 per unit y

    def near_gully(xx, yy):
        return min(abs(xx - (gx_ - (yy - sy - 60) * 0.35 + gw_)) for gx_, gw_ in gullies)

    rows = [sy + 104, sy + 168, sy + 249, sy + 299, sy + 338, sy + 372]
    for ri, yr in enumerate(rows):
        yr += lg.uniform(-4, 4)
        depth = (yr - sy) / 380.0
        x = sx - 340 + lg.uniform(0, 50)
        while x < sx + 310:
            yy0 = yr - (x - sx) * 0.17
            g_ = near_gully(x, yy0)
            p_on = 0.3 + 0.25 * depth + (0.4 if g_ < 40 else 0.0)
            if lg.random() > p_on:
                x += lg.uniform(25, 70)
                continue
            nseg = lg.choice((1, 2, 2, 3, 3, 4))
            for q in range(nseg):
                L = lg.uniform(14, 34) if lg.random() < 0.5 else lg.uniform(30, 80)
                if g_ < 40:
                    L *= 1.3
                L *= 0.6 + 0.5 * depth
                t = lg.uniform(2.6, 5.0) * (0.8 + 0.6 * depth) * (1.25 if g_ < 40 else 1.0)
                sl = -0.17 + lg.uniform(-0.03, 0.03)
                ya = yr - (x - sx) * 0.17 + lg.uniform(-1.5, 1.5)

                def ty(u, ya=ya, sl=sl, L=L, x=x):
                    return ya + (u * L) * sl
                # rock step the snow lies on (dark), a little longer on the downhill side
                s.p(path([(x + 1, ty(0) + t * 0.7), (x + L + 2, ty(1) + t * 0.5), (x + L, ty(1) + t + 2.5),
                          (x + L * 0.5, ty(0.5) + t + lg.uniform(2.5, 4.5)), (x + 3, ty(0) + t + 2)]), c["east_dark"])
                # shaded snow lip (the ledge's front, below the lit top)
                s.p(path([(x, ty(0) + t * 0.45), (x + L, ty(1) + t * 0.35), (x + L - 1.5, ty(1) + t * 0.9),
                          (x + L * 0.62, ty(0.62) + t * lg.uniform(0.95, 1.2)), (x + L * 0.3, ty(0.3) + t * lg.uniform(1.0, 1.3)),
                          (x + 1.5, ty(0) + t * 1.05)]), c.get("east_snow2", c["east_snow"]))
                # lit top: a stepped upper edge (one small step where a bed ends), blunt ends
                ks = lg.uniform(0.3, 0.7)
                st = lg.uniform(-1.6, 1.6)
                s.p(path([(x, ty(0) + t * 0.5), (x + 1.2, ty(0) - 0.6), (x + L * ks, ty(ks) - 0.6),
                          (x + L * ks + 1.5, ty(ks) - 0.6 + st), (x + L - 1, ty(1) - 0.4 + st),
                          (x + L, ty(1) + t * 0.4), (x + L * 0.5, ty(0.5) + t * lg.uniform(0.5, 0.7)),
                          (x + 1, ty(0) + t * 0.6)]), c["east_snow"])
                x += L + lg.uniform(3, 12)   # a rock rib breaks the ledge
            x += lg.uniform(30, 90)
    pass  # (no long gully wedge: it read as a sliver)
    s.add("</g>")
    nc = s.clip(north)
    s.add(f'<g clip-path="url(#{nc})">')
    # clean-up (user: small layering faults): the north-face snow bands were wedges whose thick end was cut by
    # the Hornli ridge, so they stuck out of the ridge like pennants. Now each band lies wholly inside the shade
    # face, starts a little in from the ridge, is thickest in its middle and tapers at both ends, dipping
    # down-right with the face, seated on a darker rock step; the old loop still runs for its rng draws
    y = sy + 30
    while y < sy + 420:
        x = sx
        while x < sx + 560:
            w = rng.uniform(40, 150)
            t = rng.uniform(4, 14)
            rng.random()
            x += w + rng.uniform(6, 30)
        y += rng.uniform(30, 48)

    def ridge_x(yq):
        for (xa, ya), (xb, yb) in zip(hornli, hornli[1:]):
            if ya <= yq <= yb:
                return xa + (xb - xa) * (yq - ya) / max(1e-6, yb - ya)
        return hornli[-1][0]
    nb = random.Random(9073)

    def face_right(yq):
        """x where the mountain's right skyline crosses height yq (the north face's outer edge)."""
        for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
            if xa >= sx and (ya - yq) * (yb - yq) <= 0 and ya != yb:
                return xa + (xb - xa) * (yq - ya) / (yb - ya)
        return 1600.0
    yq = sy + 50
    while yq < sy + 410:
        xq = ridge_x(yq) + nb.uniform(8, 26)
        for _k in range(nb.choice((1, 1, 1, 2))):
            # the north face's own ledge language (a blunt thick end tapering to a torn point, seated on a darker
            # step), but started inside the face so the ridge never cuts its thick end into a pennant
            w = nb.uniform(40, 120) * (0.7 + 0.5 * (yq - sy) / 410)
            t = nb.uniform(4, 11)
            x, y = xq, yq
            room = face_right(y) - x
            if room < 16:                  # (no stubs cut off at the sky edge where the face is narrow)
                xq += w
                continue
            w = min(w, room * 1.25)        # only the thin torn end may run past the skyline
            s.p(path([(x + 8, y + t * 0.6), (x + w, y + w * 0.14), (x + w * 0.97, y + w * 0.14 + t * 0.8),
                      (x + w * 0.6, y + w * 0.12 + t * 1.6), (x + 10, y + t * 1.5)]), c.get("north_step", c["north"]))
            kink = nb.uniform(0.3, 0.6)
            s.p(path([(x + 1.5, y + t * 0.1), (x + 4, y - 0.6), (x + w * kink, y + w * kink * 0.08), (x + w, y + w * 0.14),
                      (x + w * 0.62, y + w * 0.12 + t * nb.uniform(0.8, 1.1)), (x + w * 0.3, y + t * nb.uniform(0.9, 1.15)),
                      (x + 5, y + t), (x, y + t * 0.6)]), c["north_snow"])
            xq += w + nb.uniform(26, 80)
        yq += nb.uniform(40, 60)
    s.add("</g>")
    s.p(path([(0, 688), (500, 694), (900, 700), (1600, 706), (1600, WATER + 6), (0, WATER + 6)]), c["foot"])
    # g-details-b c2 (ref-1: under the pyramid the glaciers end on dark grey-violet moraine and lower rock): the
    # flat pale/blue band is redrawn as moraine spurs falling toward the lake, each with a lit flank toward the
    # light and a shade flank, crest gullies, and short blunt snow patches lying on their upper benches
    MO = dict(noon=dict(lit="#7a7a96", mid="#5a5f86", shade="#434b74", deep="#343c64", snow="#eef3fa", snow2="#bccbe6"),
              night=dict(lit="#2c3068", mid="#1e2152", shade="#171a46", deep="#11143a", snow="#9aa6d8", snow2="#4a5290"),
              dawn=dict(lit="#8c6c88", mid="#5a5690", shade="#463f78", deep="#383268", snow="#f6cdbf", snow2="#a99ccc"))[mode]
    mr = random.Random(4242)
    # the glacier snouts: the pale band's lower edge broken into blunt lobes over the moraine
    s.p(path([(0, 676)] + [(x, 672 + (x / 1600) * 20 + 7 * math.sin(x / 37.0) + 5 * math.sin(x / 13.0 + 1)) for x in range(0, 1601, 20)]
             + [(1600, WATER + 6), (0, WATER + 6)]), MO["mid"])
    spurs = [(330, 676, 210), (515, 702, 150), (640, 668, 270), (880, 694, 180), (1040, 674, 250), (1290, 700, 160),
             (1420, 682, 230)]
    for i, (xt, yt, L) in enumerate(spurs):
        yt += mr.uniform(-4, 6)
        yb_ = WATER + 6
        hh_ = yb_ - yt
        # lateral moraine ridges (ref-1): a short steep head, then a long crest falling to the lake, so the band
        # reads as overlapping diagonal ridges of uneven size, never a row of domes
        crest = [(xt, yt), (xt + L * 0.18, yt + hh_ * 0.12), (xt + L * 0.45, yt + hh_ * 0.42), (xt + L * 0.75, yt + hh_ * 0.72),
                 (xt + L, yb_)]
        left = [(xt - hh_ * 0.5, yb_), (xt - hh_ * 0.25, yt + hh_ * 0.4), (xt - 6, yt + 6)]
        right = [(xt + L * 1.18, yb_), (xt + L * 0.6, yt + hh_ * 0.62), (xt + L * 0.22, yt + hh_ * 0.2)]
        if lit_e:
            s.p(path(crest + left), MO["lit"])
            s.p(path(crest + right), MO["shade"])
        else:
            s.p(path(crest + left), MO["shade"])
            s.p(path(crest + right), MO["lit"])
        wd = L * 0.5
        # a gully down the lit face, following the crest's fall (never a vertical post), and a dark ledge
        gx, gy = xt + L * 0.08, yt + hh_ * 0.12
        s.p(path([(gx, gy), (gx + L * 0.35, gy + hh_ * 0.42), (gx + L * 0.33, gy + hh_ * 0.42 + 5), (gx - 3, gy + 5)]), MO["mid"])
        # (c2: the dark ledge dashes read as stray strokes; dropped, draws kept so the snow stays put)
        mr.uniform(0.3, 0.5), mr.uniform(0.55, 0.7)
        # moraine blocks strewn down the lit face (ref-1: the moraine is blocky debris), graded larger toward the lake
        # clean-up: 7 small blocks per spur with dark cracks and contact shadows read as rows of tents; now three
        # larger two-tone stones per spur, low on the lit face (the rng draws stay, so the snow keeps its place)
        br_ = random.Random(5150 + i)
        BI = dict(lit=MO["lit"], mid=MO["mid"], shade=MO["shade"], deep=MO["deep"])
        for j in range(7):
            u = br_.uniform(0.25, 0.95)
            bx_ = xt + (L * 0.6 * u - hh_ * 0.35 * (1 - u) * br_.random()) if lit_e else xt + L * (0.4 + 0.7 * u)
            by_ = yt + hh_ * u * br_.uniform(0.75, 1.0)
            if by_ > yb_ - 6 or j % 3 or u < 0.45:
                continue
            bw_ = 9 + 8 * u
            MA.stone(s, bx_, by_, bw_, dict(lit=_mixc(MO["lit"], MO["snow2"], 0.3), shade=MO["mid"]), 5200 + i * 10 + j,
                     light=LT, flat=0.55)
        # short blunt snow patches on the upper bench (depth <= half the width; shade lip on the lower edge)
        if i % 3 != 2:
            pw = wd * mr.uniform(0.28, 0.42)
            q = mr.uniform(0.26, 0.36)
            # clean-up (the patches read as white planks pasted on the spurs): snow as a tongue lying along the
            # crest from the ridge head, widest at the head and tapering to a point down the crest, its lower edge
            # lobed, on the lit side of the crest only; the shade lip is a thin cool line under it
            def crest_at(f):
                tot = f * (len(crest) - 1)
                k = min(len(crest) - 2, int(tot))
                fr = tot - k
                return (crest[k][0] + (crest[k + 1][0] - crest[k][0]) * fr, crest[k][1] + (crest[k + 1][1] - crest[k][1]) * fr)
            dx_, dy_ = crest[-1][0] - crest[0][0], crest[-1][1] - crest[0][1]
            dm_ = math.hypot(dx_, dy_) or 1
            nx_, ny_ = (-dy_ / dm_, dx_ / dm_) if lit_e else (dy_ / dm_, -dx_ / dm_)   # toward the lit side
            if lit_e:
                nx_, ny_ = -abs(nx_), abs(ny_)
            T_ = 5.5 + 3.0 * (L / 270)
            qq = q * 0.8
            topl, botl = [], []
            for k in range(9):
                f = qq * k / 8
                cx_, cy_ = crest_at(f)
                th_ = T_ * (1 - (k / 8) ** 1.4) * (0.85 + 0.25 * math.sin(k * 1.9 + i))
                topl.append((cx_, cy_ - 0.8))
                botl.append((cx_ + nx_ * th_, cy_ + ny_ * th_))
            head = [(crest[0][0] - 3, crest[0][1] + 1.5)]
            s.p(smooth_path([(x_ + 0.6, y_ + 2.2) for x_, y_ in head + topl + botl[::-1]]), MO["snow2"])
            s.p(smooth_path(head + topl + botl[::-1]), MO["snow"])
    # a second, nearer row of short low spurs (smaller, darker, uneven spacing) breaks the even rhythm of the ridges
    MO2 = dict(noon=("#8a8aa6", "#3c4468"), night=("#262a5e", "#141740"), dawn=("#7c6080", "#3e3870"))[mode]
    for (xt, yt, L) in [(250, 728, 90), (470, 736, 120), (760, 724, 70), (980, 738, 140), (1180, 730, 85), (1480, 734, 110)]:
        hh_ = WATER + 6 - yt
        crest = [(xt, yt), (xt + L * 0.25, yt + hh_ * 0.2), (xt + L * 0.6, yt + hh_ * 0.6), (xt + L, WATER + 6)]
        left = [(xt - hh_ * 0.6, WATER + 6), (xt - hh_ * 0.3, yt + hh_ * 0.45), (xt - 4, yt + 4)]
        right = [(xt + L * 1.15, WATER + 6), (xt + L * 0.55, yt + hh_ * 0.62), (xt + L * 0.25, yt + hh_ * 0.25)]
        s.p(path(crest + left), MO2[0] if lit_e else MO2[1])
        s.p(path(crest + right), MO2[1] if lit_e else MO2[0])
        br2 = random.Random(int(xt))
        for j in range(4):
            u = br2.uniform(0.3, 0.9)
            bw_ = 4 + 5 * u
            if j == 1:   # clean-up: one stone per low spur (four read as a row of specks)
                MA.stone(s, xt + L * 0.45 * u - hh_ * 0.2 * (1 - u), yt + hh_ * u * 0.85, bw_ + 5,
                         dict(lit=_mixc(MO2[0], MO["snow2"], 0.2), shade=MO["mid"]), int(xt) + j, light=LT, flat=0.55)
    s.add("</g>")  # layer 2
    if banner:
        s.add(banner)
        # c14: the billowing head (a cumulus lens) dropped and the strands thinned: the banner read as a sticker;
        # now a thin torn streamer in the summit's lee
        pass

    # g-details-b c4 (audit: the middle range is flat violet faces with tiny tick marks): ref-1 shows the moraine
    # ending in green alpine turf above the lake; a ragged turf skirt along the spurs' feet (its top climbs the
    # gullies between spurs, drops on the spur noses), lit and shade tones, so the middle has a value/colour break
    # and depth between moraine and water
    tg4 = random.Random(4747)
    tt = []
    for x in range(520, 1621, 14):
        lift = 24 + 9 * math.sin(x / 61.0 + 1.3) + 5 * math.sin(x / 23.0) + tg4.uniform(-2, 2)
        tt.append((x, WATER - max(4, lift)))
    s.p(path(tt + [(1620, WATER + 6), (520, WATER + 6)]), c["turf2"])
    tl = [(x, y + 3 + tg4.uniform(0, 2)) for x, y in tt]
    s.p(path([(x, y) for x, y in tl] + [(1620, WATER + 6), (520, WATER + 6)]), c["turf"])
    # Hornli hut: clean-up (user: "a random house sitting in the middle of the mountain itself - remove that"):
    # the hut and its night window are gone; at this size it read as a house stuck on the face
    hx, hy = 880, ymap(517)

    # ---- near ground (layer 3): the Riffelhorn crag (left) and the turf slope (right)
    near = PEAK["layers"][3]["ridge"]
    npts = ridge_pts(near, ymap, tol=3.0)
    lip_y = WATER - 4
    # far lake lip: a low irregular band of rock and turf the lake ends at
    lip = [(0, lip_y)] + [(x, lip_y - 6 - 5 * abs(math.sin(x / 47.0)) - 4 * (math.sin(x / 13.0) > 0.6)) for x in range(0, 1601, 12)] + [(1600, lip_y)]
    s.p(path(lip + [(1600, WATER + 3), (0, WATER + 3)]), c["lip"])
    s.p(path([(0, lip_y - 2)] + [(x, lip_y - 3 + 1.5 * math.sin(x / 9.0)) for x in range(0, 1601, 16)] + [(1600, WATER + 3), (0, WATER + 3)]), c["lip2"])
    crag = [(x, y) for x, y in npts if x <= 760] + [(760, WATER + 3), (0, WATER + 3)]
    crag = [(0, crag[0][1])] + crag
    cd = path(crag)
    # c13: the Riffelhorn crag pressed down about the waterline (it rose to the frame top and covered a third
    # of the picture); one vertical scale keeps its facets and streaks in proportion
    ck = 0.45  # eve c1: lower still, so the crag stays out of the title sky in the reframed view
    s.add(f'<g transform="translate(0,{WATER * (1 - ck):.1f}) scale(1,{ck})">')
    s.p(cd, c["crag"])
    cc = s.clip(cd)
    s.add(f'<g clip-path="url(#{cc})">')
    # big facets: lit ledges stepping down to the right, a rust streak, lichen patches
    # g-details-b (ref-4/ref-5/ref-6: the Riffelhorn is dark green-black serpentinite in a few big planes, its
    # beds dipping right, lichen-grey lit ledges, rust streaks and turf benches toward the shore). Drawn in the
    # unsquashed frame; ck squashes it about the waterline, so thicknesses here are ~2.2x the visible ones.
    K = KIT[mk_]["crag"]
    s.p(path([(0, 0), (130, 0), (300, 90), (360, 260), (300, 470), (160, 590), (0, 640)]), K["lit"])
    s.p(path([(300, 90), (520, 300), (600, 470), (520, 640), (300, 470), (360, 260)]), K["mid"])
    s.p(path([(520, 300), (800, 520), (800, 800), (600, 800), (520, 640), (600, 470)]), K["shade"])
    s.p(path([(160, 590), (300, 470), (520, 640), (600, 800), (0, 800), (0, 640)]), K["mid"])
    s.p(path([(40, 120), (110, 90), (170, 300), (120, 330)]), K["shade"])          # a gully in the lit plane
    s.p(path([(360, 260), (420, 300), (440, 470), (380, 430), (300, 470)]), K["deep"])
    # bedding ledges dipping right: a lit top over a dark undercut, unequal lengths, stepping down
    gb = random.Random(77)
    for (x0, y0, L) in [(20, 220, 170), (150, 360, 210), (30, 470, 150), (280, 540, 190), (420, 640, 160)]:
        dip = 0.42 + gb.uniform(-0.06, 0.06)
        t1, t2 = gb.uniform(24, 32), gb.uniform(16, 22)
        s.p(path([(x0 + 8, y0), (x0 + L, y0 + L * dip), (x0 + L - 30, y0 + L * dip + t2), (x0 + 24, y0 + t2 + 4)]), K["mid"])
        s.p(path([(x0 + 22, y0 - t1), (x0 + L * 0.8, y0 + L * dip - t1 * 0.5), (x0 + L, y0 + L * dip), (x0, y0)]), K["bed"])
    for (lx, ly, lw, lh) in []:   # clean-up: the two big pale lichen ovals read as puddles in the rock; dropped
        s.p(blob(lx, ly, lw / 2, lh / 2, gb, n=7, jitter=0.3), K["lichen"])
    # c2 polish (ref-4/ref-5: the Riffelhorn's serpentinite is broken into many short beds and steps, not a few big
    # planes): a field of short bedding steps dipping right, each a lit top over a dark undercut, graded in length,
    # with lichen flecks on a few; own rng so the planes above stay put
    gb2 = random.Random(7707)
    # g-details-b c4 (audit: the left slope is covered in evenly spaced parallel dark dashes, one mark repeated):
    # the steps now lie along a few bedding planes (uneven spacing, each plane's dip a little different), in
    # chains of steps of very different length with rock gaps, and the field thins upward; fewer, more varied marks
    beds = []
    yb_ = 60.0
    while yb_ < 760:
        beds.append((yb_, 0.42 + gb2.uniform(-0.1, 0.1)))
        yb_ += gb2.uniform(55, 120)
    for k_, (yb0, dip_b) in enumerate(beds):
        x0 = gb2.uniform(-40, 60)
        yb0 += x0 * dip_b
        xmax = min(760, 80 + (yb0 - 40) * 1.1 + 200)
        j_ = 0
        while x0 < xmax:
            if gb2.random() < 0.45:
                gap = gb2.uniform(30, 110)
                x0 += gap
                yb0 += gap * dip_b
                continue
            yy0 = yb0 + gb2.uniform(-4, 4)
            L = (gb2.uniform(18, 45) if gb2.random() < 0.6 else gb2.uniform(60, 130)) * (0.7 + 0.5 * max(0, yb0) / 800)
            dip = dip_b + gb2.uniform(-0.03, 0.03)
            t1 = gb2.uniform(6, 12)
            t2 = gb2.uniform(5, 11)
            s.p(path([(x0 + 4, yy0 + 2), (x0 + L, yy0 + L * dip + 2), (x0 + L - 10, yy0 + L * dip + t2), (x0 + 8, yy0 + t2 + 2)]),
                K["deep"] if (j_ + k_) % 3 else K["shade"])
            s.p(path([(x0 + 10, yy0 - t1), (x0 + L * 0.85, yy0 + L * dip - t1 * 0.6), (x0 + L, yy0 + L * dip), (x0, yy0)]),
                K["bed"] if (j_ + k_) % 4 else K["lit"])
            if (j_ + 2 * k_) % 7 == 0:
                s.p(blob(x0 + L * 0.4, yy0 + L * dip * 0.4 - t1 * 0.3, 7, 4, gb2, n=6, jitter=0.3), K["lichen"])
            # the next step on this bed starts past a rock gap, lower by the bed's dip
            gap = gb2.uniform(12, 60)
            yb0 = yy0 + L * dip + gap * dip_b
            x0 += L + gap
            j_ += 1
    for k_ in range(0):   # (pre-c4 uniform scatter of 90 steps, kept off)
        y0 = gb2.uniform(40, 760)
        x0 = gb2.uniform(-20, min(740, 80 + (y0 - 40) * 1.1))  # the crag widens downward: keep steps on the rock
        L = gb2.uniform(28, 90) * (0.7 + 0.5 * max(0, y0) / 800)
        dip = 0.42 + gb2.uniform(-0.08, 0.08)
        t1 = gb2.uniform(7, 11)
        t2 = gb2.uniform(6, 10)
        s.p(path([(x0 + 4, y0 + 2), (x0 + L, y0 + L * dip + 2), (x0 + L - 10, y0 + L * dip + t2), (x0 + 8, y0 + t2 + 2)]),
            K["deep"] if k_ % 3 else K["shade"])
        s.p(path([(x0 + 10, y0 - t1), (x0 + L * 0.85, y0 + L * dip - t1 * 0.6), (x0 + L, y0 + L * dip), (x0, y0)]),
            K["bed"] if k_ % 4 else K["lit"])
        if k_ % 7 == 0:
            s.p(blob(x0 + L * 0.4, y0 + L * dip * 0.4 - t1 * 0.3, 7, 4, gb2, n=6, jitter=0.3), K["lichen"])
    for (tx0, ty0, tl) in [(420, 690, 160), (600, 740, 160), (250, 740, 140)]:  # turf benches near the shore
        s.p(smooth_path([(tx0, ty0), (tx0 + tl * 0.5, ty0 + tl * 0.18), (tx0 + tl, ty0 + tl * 0.42), (tx0 + tl * 0.4, ty0 + tl * 0.34)]),
            K["turf"])
    # g-details-b c3 (review: 'left hill still a flat slab'): ref-4/ref-5 show grass lying on the Riffelhorn's bedding
    # ledges all the way up, thinning with height; turf bands on the step tops (dipping right with the beds, ragged
    # upper edge, uneven lengths), more and longer low down, a few high; plus two dark chimneys cutting the beds
    gt3 = random.Random(3303)
    for k_ in range(0):   # (tried c3: reads as grassy ledges, but the extra turf ink re-quantizes detail.py/check.py
        # globally: near shapes 17.6 -> 9.1, small 361 -> 230; kept off for the user's pick, see handoff)
        y0 = gt3.uniform(160, 720)
        x0 = gt3.uniform(-10, min(700, 60 + (y0 - 40) * 1.0))
        L = gt3.uniform(30, 120) * (0.5 + 0.7 * y0 / 760)
        dip = 0.42 + gt3.uniform(-0.06, 0.06)
        th = gt3.uniform(9, 16)
        top = [(x0 + L * u, y0 + L * u * dip - th * (0.5 + 0.5 * math.sin(math.pi * u)) * gt3.uniform(0.7, 1.1))
               for u in (0.0, 0.2, 0.4, 0.6, 0.8, 1.0)]
        s.p(path(top + [(x0 + L, y0 + L * dip + 3), (x0, y0 + 3)]), K["turf"])
    for (cx0, cy0, cl, cw) in []:   # (tried: dark chimneys read as a pasted black post; dropped)
        s.p(path([(cx0 - cw * 0.3, cy0), (cx0 + cw * 0.3, cy0), (cx0 + cw * 0.7 - 20, cy0 + cl), (cx0 - cw * 0.7 - 24, cy0 + cl * 0.96)]),
            K["deep"])
    for (x0, y0, x1, y1, w) in []:  # c13: the thin rust streaks read as stray brown strokes; dropped
        s.p(path([(x0, y0), (x0 + w, y0), (x1 + w, y1), (x1, y1)]), c["crag_rust"])
    for (x0, y0, w, h) in []:
        s.p(path([(x0, y0), (x0 + w, y0 + h * 0.4), (x0 + w - 10, y0 + h), (x0 + 8, y0 + h * 0.8)]), c["crag_lichen"])
    s.add("</g>")
    # g-details-b c4 (audit: the left hill still reads as a flat slab with one smooth ruled skyline): the
    # Riffelhorn's crest is broken into rock steps and knobs (ref-4/ref-5: a rugged serpentinite crest, each
    # bed ending in a small cliff): blocks seated on the skyline, of different widths and heights, a lit top
    # plane toward the sun, a shaded drop face, and a dark undercut where the step meets the slope below
    crest_pts = [(x, y) for x, y in npts if x <= 760]

    def ctop(x):
        for (ax, ay), (bx, by) in zip(crest_pts, crest_pts[1:]):
            if ax <= x <= bx:
                return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
        return crest_pts[-1][1]
    gk = random.Random(4646)
    xk = 30.0
    # clean-up: the crest blocks stop where the crag comes down to the shore (past x 540 they stood on the
    # waterline as dark boulders with black slits)
    while xk < 540:
        w_ = gk.uniform(30, 80)
        h_ = gk.uniform(14, 40) * (1.0 - 0.4 * xk / 760)
        if gk.random() < 0.72:
            ya, yb = ctop(xk), ctop(xk + w_)
            sl_ = (yb - ya) / w_
            # block: rises steeply on the uphill (left) side, a top that dips gently with the beds, sheer drop right
            top_l = (xk + w_ * 0.18, ya + w_ * 0.18 * sl_ - h_)
            top_r = (xk + w_ * 0.78, ya + w_ * 0.78 * sl_ - h_ * gk.uniform(0.55, 0.85))
            body = [(xk, ya + 4), top_l, (xk + w_ * gk.uniform(0.4, 0.55), top_l[1] + gk.uniform(-3, 4)), top_r,
                    (xk + w_ * 0.86, yb - (yb - ya) * 0.1 + 2), (xk + w_, yb + 4)]
            s.p(path(body + [(xk + w_, yb + 30), (xk, ya + 30)]), K["mid"])
            # shaded drop face on the right (sun from the left)
            s.p(path([top_r, (xk + w_ * 0.86, yb - (yb - ya) * 0.1 + 2), (xk + w_, yb + 4), (xk + w_, yb + 26),
                      (xk + w_ * 0.8, top_r[1] + h_ * 0.5)]), K["shade"])
            # lit top plane, thinner than the block, with a stepped edge
            s.p(path([(xk + 2, ya + 3), top_l, (xk + w_ * 0.5, top_l[1] + (top_r[1] - top_l[1]) * 0.4),
                      top_r, (top_r[0] - 4, top_r[1] + h_ * 0.22), (xk + w_ * 0.4, top_l[1] + h_ * 0.35),
                      (xk + 4, ya + 12)]), K["lit"] if gk.random() < 0.6 else K["bed"])
            # dark undercut where the block's foot meets the slope
            s.p(path([(xk + w_ * 0.3, ya + w_ * 0.3 * sl_ + 18), (xk + w_, yb + 14), (xk + w_, yb + 24),
                      (xk + w_ * 0.35, ya + w_ * 0.35 * sl_ + 26)]), K["deep"])
        xk += w_ + gk.uniform(10, 50)
    s.add("</g>")
    slope = [(1100, WATER + 3)] + [(x, y) for x, y in npts if x >= 1120] + [(1600, WATER + 3)]
    slope = [(1020, WATER + 3), (1090, WATER - 4), (1140, WATER - 11), (1185, WATER - 18)] + [(x, min(y, WATER - 14)) for x, y in npts if x >= 1200] + [(1600, WATER + 3)]
    # clean-up (user: "an animated red train on the right-hand side ... right now it's unfinished, and not red"):
    # the right-hand slope rises into a grassy shoulder that carries the Gornergrat line: a straight rack gradient
    # climbing to the right, its ballast and rail cut into the slope, the slope below the line a step darker. The
    # train runs on it (a moving sprite in the app) and hides behind a shore knoll at its lower end.
    def sl_top(x):
        u_ = max(0.0, x - 1030)
        return WATER - 3 - 0.2 * u_ - 0.00012 * u_ * u_ + 1.6 * math.sin(x / 37.0) * min(1.0, u_ / 60)
    slope = [(1012, WATER + 3), (1022, WATER - 1)] + [(x, sl_top(x)) for x in range(1030, 1601, 10)] + [(1600, WATER + 3)]
    sd = path(slope)
    s.p(sd, c["slope"])
    sc = s.clip(sd)
    s.add(f'<g clip-path="url(#{sc})">')
    # the upper slope's lit grass rim and a few long crayon lenses along it
    s.p(path([(x, sl_top(x) - 1) for x in range(1020, 1601, 10)] + [(x, sl_top(x) + 4 + 2.5 * math.sin(x / 23.0)) for x in range(1600, 1019, -10)]),
        _mixc(c["slope"], c["turf"], 0.55))
    kp.turf_texture(s, 1080, 1300, 700, WATER - 8, KI["turf_tex2"], 61, slope=-0.16, n=7, ln=(30, 56), th=(3.0, 4.0))
    # below the line the slope falls toward the lake a step darker
    s.p(path([(x, rail_y(x) + 3.0) for x in range(900, 1601, 20)] + [(1600, WATER + 8), (900, WATER + 8)]), c["slope2"])
    kp.turf_texture(s, 1100, 1300, 745, WATER, _mixc(c["slope2"], c["slope"], 0.45), 64, slope=-0.12, n=6, ln=(26, 46), th=(2.6, 3.6))
    # ballast and the rail (the wheels run on the rail's top edge, rail_y)
    BAL = dict(noon=("#8e8476", "#6a6058", "#34313a"), night=("#2a2c5a", "#1a1c44", "#0b0c22"),
               dawn=("#8e7280", "#5e4c60", "#2e2638"))[mode]
    s.p(path([(x, rail_y(x) + 0.4) for x in range(900, 1601, 20)] + [(x, rail_y(x) + 3.6) for x in range(1600, 899, -20)]), BAL[0])
    s.p(path([(x, rail_y(x) + 2.6) for x in range(900, 1601, 20)] + [(x, rail_y(x) + 3.6) for x in range(1600, 899, -20)]), BAL[1])
    s.p(path([(x, rail_y(x) - 0.6) for x in range(900, 1601, 20)] + [(x, rail_y(x) + 0.6) for x in range(1600, 899, -20)]), BAL[2])
    s.add('</g>')
    # a few stones below the line (graded, two-tone, no black cracks)
    for k_, (sx_, sw_) in enumerate([(1128, 7), (1166, 9), (1203, 6), (1262, 10)]):
        MA.stone(s, sx_, rail_y(sx_) + 9 + 4 * (k_ % 2), sw_, KI["scree"], 6200 + k_, light=LT, ground=c["slope2"])
    # scree at the Riffelhorn's foot (ref-5: pale talus where the crag meets the shore), graded by size
    cpts = [(x, WATER * (1 - ck) + ck * y) for x, y in npts if x <= 760]

    def crag_top(x):
        for (ax, ay), (bx, by) in zip(cpts, cpts[1:]):
            if ax <= x <= bx:
                return ay + (by - ay) * (x - ax) / max(1e-6, bx - ax)
        return WATER
    # clean-up: the talus as fewer, flatter stones in toned-down inks (the pale little pyramids on the dark crag
    # foot read as a row of tents)
    tg_ = random.Random(6363)
    TAL = dict(lit=_mixc(KI["scree"]["lit"], KI["crag"]["mid"], 0.35), shade=_mixc(KI["scree"]["shade"], KI["crag"]["mid"], 0.3))
    for k_ in range(8):
        tx_ = 596 + k_ * 20 + tg_.uniform(-6, 6)
        ty_ = max(crag_top(tx_) + 8, WATER - 14 + tg_.uniform(-4, 10))
        if ty_ > WATER - 1:
            continue
        MA.stone(s, tx_, ty_, 8 + 7 * (ty_ - (WATER - 30)) / 30, TAL, 6300 + k_, light=LT, flat=0.7)
    # the red Gornergrat train (lit windows at night): two cars climbing to the right; in the app it travels the
    # line (export_matterhorn_look.py), here it stands at its still position
    mopen(s, "gornergrat-train", "trains")
    if PROBE_TRAIN or "gornergrat-train" in globals().get("PROBE", ()):
        xs_ = list(range(int(TRAIN_SPAN[0]) - 60, int(TRAIN_SPAN[1]) + 120, 10))
        s.p(path([(x, rail_y(x) - 20) for x in xs_] + [(x, rail_y(x) + 1.8) for x in xs_[::-1]]), "#ff00ff")
    else:
        MA.gornergrat_train(s, TRAIN_X, rail_y(TRAIN_X), RAIL_G, mode)
    mclose(s)
    # the shore knoll in front of the line's lower end (the train climbs out from behind it): a turf hump with a
    # lit crest, a shaded foot at the water, crayon lenses, a seated boulder and sedge tufts
    kn = [(928, WATER + 3), (942, WATER - 5), (958, 752.5), (978, 746), (1004, 742.4), (1030, 741.0), (1056, 741.2),
          (1078, 742.2), (1091, 747.5), (1102, 754.5), (1111, 760.5), (1119, WATER + 3)]
    knd = smooth_path(kn)
    s.p(knd, c["turf"])
    knc = s.clip(knd)
    s.add(f'<g clip-path="url(#{knc})">')
    s.p(smooth_path([(930, 760), (960, 750), (1000, 744.5), (1040, 743.6), (1080, 745.2), (1112, 758), (1080, 748.6),
                     (1040, 747.8), (1000, 749), (960, 755)]), _mixc(c["turf"], KI["larch"]["lit"], 0.16))
    s.p(smooth_path([(920, WATER + 4), (960, 759), (1010, 757), (1060, 757.5), (1100, 759), (1125, WATER + 4)]), c["turf2"])
    kp.turf_texture(s, 940, 1100, 744, WATER, KI["turf_tex2"], 66, slope=0.03, n=10, ln=(18, 40), th=(2.6, 3.8))
    s.add("</g>")
    # the knoll's right flank turns away from the sun into shade, and a few larches and an arolla pine stand on
    # its end: the train climbs out from behind the knoll and its trees
    s.p(smooth_path([(1066, 744), (1082, 742.4), (1096, 748), (1108, 756), (1118, WATER + 3), (1092, WATER + 3),
                     (1084, 754), (1074, 748)]), c["turf2"])
    ka.spruce(s, 1068, 745, 40, KI["pine"], 21, light=LT)
    kp.larch(s, 1086, 747, 52, KI["larch"], 22, light=LT)
    kp.larch(s, 1101, 754, 36, KI["larch"], 23, light=LT)
    ka.boulder(s, 1000, 758.5, 26, 11, KI["rock"], 67, light=LT, lichen=False, crack=KI["rock"]["shade"])
    for k_, tx_ in enumerate((968, 1040)):
        galib.tussock(s, tx_, 744.5 + (k_ == 0) * 4, 7 + 2 * (k_ % 2), KI["tuft"][0], KI["tuft"][1], 6600 + k_, light=LT,
                      culture="alpine")

    # g-details-b: the hamlet on the left shore, redrawn from the Findeln/Zermatt photographs: a turf shelf
    # with crayon texture, stone pines and larches behind, two larch-log chalets on white masonry bases, a
    # Stadel on stone mushrooms and the white chapel with its spire, a dry-stone wall and a path to the door
    mk = mode
    flag_r = dict(noon="#d22a2a", night="#4a2440", dawn="#d0443a")[mk]
    flag_w = dict(noon="#ffffff", night="#8a8cc0", dawn="#ffe8d8")[mk]
    pole_ = dict(noon="#4a3a34", night="#0e0f2a", dawn="#4a3040")[mk]
    night = mode == "night"
    GP = galib.palette("night" if night else "noon")
    HI = KI["house"]
    shore_y = WATER - 2
    shelf = [(100, WATER + 16), (124, shore_y - 18), (170, shore_y - 34), (260, shore_y - 44), (360, shore_y - 50),
             (450, shore_y - 44), (530, shore_y - 28), (575, shore_y - 8), (590, WATER + 16)]
    sh_d = smooth_path(shelf)
    s.p(sh_d, c["turf"])
    shc = s.clip(sh_d)
    s.add(f'<g clip-path="url(#{shc})">')
    s.p(smooth_path([(400, shore_y - 60), (470, shore_y - 40), (540, shore_y - 24), (600, WATER + 20), (380, WATER + 20),
                     (420, shore_y - 20)]), c["turf2"])
    kp.turf_texture(s, 120, 560, shore_y - 44, shore_y + 4, KI["turf_tex"], 5, slope=0.12, n=16, ln=(26, 60), th=(3.0, 4.2))
    s.add("</g>")

    # g-details-b: the hamlet is mirrored with the shelf (the reflection is the point of this view)
    # trees behind the houses (stone pines dark, larches lighter), bases on the shelf's back edge
    for (tx_, h_, kind, sd) in [(148, 60, "pine", 1), (182, 84, "larch", 2), (232, 56, "pine", 3), (300, 66, "larch", 4),
                                (452, 74, "larch", 5), (494, 44, "pine", 6), (548, 52, "pine", 7)]:
        # clean-up: the pine behind the flag (488, h 62) stands a little right and lower (494, h 44), so the flag
        # flies against the moraine above its tip instead of being pasted on a dark tree
        ty_ = shore_y - 30 - 18 * math.sin(math.pi * min(1.0, max(0.0, (tx_ - 120) / 460)))
        if kind == "larch":
            kp.larch(s, tx_, ty_ + 4, h_, KI["larch"], sd, light=LT)
        else:
            # g-details-b c3 (review: lollipop cypresses of stacked ovals): spruce/arolla as drooping tiers + spire
            ka.spruce(s, tx_, ty_ + 4, h_ * 1.1, KI["pine"], sd, light=LT)
    lights = []
    kp.chalet(s, 186, shore_y - 22, 32, HI, 11, light=LT, night=night, lights=lights)
    kp.stadel(s, 258, shore_y - 34, 20, HI, 12, light=LT)
    CH = dict(HI, eave_sh=KI["chapel_eave"])
    ch_lights = kp.chapel(s, 318, shore_y - 40, 28, CH, 13, light=LT, night=night)
    _, chim = kp.chalet(s, 398, shore_y - 36, 28, HI, 14, light=LT, night=night, lights=lights, storeys=2)
    WR = dict(lit=KI["rock"]["mid"], shade=KI["rock"]["shade"], deep=KI["rock"]["deep"])
    # clean-up: the dry-stone wall in front of the left chalet read as a dark tray floating on the shelf (and a
    # seated field wall as a string of beads); the chalet now stands on open turf
    kp.path_strip(s, [(350, shore_y - 40), (330, shore_y - 30), (296, shore_y - 18), (250, shore_y - 8), (205, WATER + 2)], 4, 8,
                  KI["path"], KI["path_edge"])
    kp.larch(s, 522, shore_y - 16, 64, KI["larch"], 9, light=LT)   # one tree in front of the houses
    if night:
        with galib.mark(s, "hamlet-lights", "lights"):
            kp.draw_lights(s, lights, HI["lamp"])
        with galib.mark(s, "chapel-light", "lights"):
            kp.draw_lights(s, ch_lights, HI["lamp"])
    # Valais Blacknose sheep grazing at the shelf's edge and on the far slope (culture notes; bigger than true)
    SH = dict(noon=dict(fleece="#f4ecd8", fleece2="#c2bcbc", face="#1e1a1e"),
              night=dict(fleece="#8a8ec4", fleece2="#4a4e88", face="#0a0a1e"),
              dawn=dict(fleece="#ffe6d0", fleece2="#b8a0b0", face="#201820"))[mode]
    SH["ground_sh"] = HI["ground_sh"]
    for (sx_, sy_, L_, f_, sd) in [(540, shore_y - 20, 22, -1, 1), (566, shore_y - 9, 19, 1, 2), (1232, WATER - 4, 15, -1, 3)]:
        kp.valais_sheep(s, sx_, sy_, L_, SH, sd, facing=f_, light=LT)
    # (the Swiss flag, the chimney smoke and the flower drift are drawn after the lake: clean-up, see below)

    # ---- the Riffelsee mirrors everything above
    s.rect(0, WATER, W, H - WATER, s.vgrad(c["lake"], WATER, 920))
    # g-details-b c4 (audit: the lake reflects the village and range but not the Matterhorn standing above it;
    # ref-1 shows the peak mirrored): a true mirror about the waterline puts the peak's reflection below the near
    # bank, so the reflection is squeezed (K) to fit the visible water band, as the woodblock lakes do
    # c4 result: K 0.3 showed the pyramid but its ledges mirrored into straight horizontal dashes (detail.py middle
    # blockiness 0.22 -> 0.48, probe in the handoff), so the true mirror is kept; 0.3 stays one edit away for review
    K_M = 1.0
    content_ = s.since(mark)
    wc_ = s.clip(f"M0,{WATER} H{W} V{H} H0 Z")
    s.add(f'<g clip-path="url(#{wc_})"><g transform="translate(0,{WATER * (1 + K_M):.1f}) scale(1,{-K_M})">{content_}</g>'
          f'<rect x="0" y="{WATER}" width="{W}" height="{H - WATER}" fill="{c["lake_tint"]}" fill-opacity="{c["lake_a"]}"/></g>')
    if False:
        mirror(s, mark, WATER, c["lake_tint"], c["lake_a"])
    # c3 calm (balance: foot edge 0.135 vs 0.06): the near water fades the mirrored facets out toward the shore
    gid = s.uid("lg")
    s.defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" x1="0" y1="{WATER + 30}" x2="0" '
                  f'y2="{WATER + 125}"><stop offset="0" stop-color="{c["lake_tint"]}" stop-opacity="0"/>'
                  f'<stop offset="1" stop-color="{c["lake_tint"]}" stop-opacity="0.85"/></linearGradient>')
    s.rect(0, WATER + 30, W, H - WATER, f"url(#{gid})")
    if mode == "night":
        with galib.mark(s, "moon-path", "glints"):
            # g-details-b c3 (review: 'column of yellow light dashes at the right frame edge'): the old path sat at the
            # right edge and read as a ladder; now sparse thin cool glints scattered broadly under the moon (x 1150)
            gr_ = random.Random(95)
            for _ in range(22):
                t_ = gr_.random() ** 1.3
                y_ = WATER + 8 + 110 * t_
                x_ = 1150 + gr_.gauss(0, 18 + 50 * t_)
                ln_ = (5 + 14 * t_) * gr_.uniform(0.5, 1.3)
                th_ = 0.6 + 0.8 * t_
                a_ = 0.5 * (1 - 0.55 * t_) * gr_.uniform(0.5, 1.0)
                s.p(f"M{x_ - ln_ / 2:.1f},{y_:.1f} Q{x_:.1f},{y_ - th_:.1f} {x_ + ln_ / 2:.1f},{y_:.1f} Q{x_:.1f},{y_ + th_ * 0.7:.1f} "
                    f"{x_ - ln_ / 2:.1f},{y_:.1f} Z", "#e8e6f6", f'fill-opacity="{a_:.2f}"')


    if night:
        # one broken streak on the water under each lit house (STYLE 9)
        galib.streaks(s, GP, [(204, shore_y - 30, 0.55), (332, shore_y - 44, 0.6), (412, shore_y - 44, 0.5)], WATER,
                      name="hamlet-streaks", seed=7)

    # ---- clean-up: drawn after the lake (no reflection: the flag's and the smoke's mirrored copies showed only
    # as red and grey slivers at the near shore, and a moving flag over a still reflection would read as wrong)
    # the flower drift on the shelf (its reflection was a scatter of coloured specks on the water)
    kp.flower_drift(s, 470, shore_y - 18, 60, 10, KI["flowers"][:3], 31, n=7, size=3.8)
    # chimney smoke (user: high-quality smoke animation): one ribbon whose billows climb it as it sways downwind
    smk = dict(noon=("#e8e4dc", "#fbf8f2"), night=("#4e5288", "#6a70aa"), dawn=("#e8d0d0", "#fff1e6"))[mode]
    with galib.mark(s, "chalet-smoke", "smoke"):
        MA.smoke_ribbon(s, chim[0], chim[1], 23, ANIM.get("chalet-smoke", 0.0), smk[0], smk[1], wind=1, seed=4, light=LT)
    # the Swiss flag (user: "the red swiss flag"): a square flag on a slender white pole with a gilt ball, flying
    # against the moraine above the pine; the cloth waves (frames in the app) with crisp lit and shaded folds
    fpx, fpy = 468.0, shore_y - 39.5
    s.p(smooth_path([(fpx - 4, fpy + 1.2), (fpx, fpy - 0.6), (fpx + 4.5, fpy + 1.0), (fpx, fpy + 2.0)]), HI["ground_sh"])
    with galib.mark(s, "swiss-flag", "flags"):
        MA.swiss_flag(s, fpx, fpy, 72, 16, ANIM.get("swiss-flag", 0.0), mode, wind=1)
    # water: a few lenses of light lying on the lake that drift (each its own sprite), and sun glints that twinkle
    rip_ink = dict(noon=("#6fa2b0", 0.5), night=("#40488a", 0.55), dawn=("#9a92c8", 0.5))[mode]
    for k_, (rx_, ry_, rl_) in enumerate(RIPPLES):
        with galib.mark(s, f"lake-ripple-{k_}", "water"):
            MA.ripple(s, rx_, ry_, rl_, 1.1 + 1.4 * (ry_ - WATER) / 100, rip_ink[0], rip_ink[1])
    if not night:
        galib.glints(s, {"glint": "#eef6f6"}, 1010, WATER + 24, WATER + 84, 60, 230, 81, name="lake-glints", n=12)
        galib.birds(s, {"bird": "#1e1c26"}, [(1046, 330), (1076, 318), (1018, 350)], s=6.5, name="choughs")

    # ---- near shore (g-details-b, ref-2/ref-3/ref-5): turf rising to the left, crayon texture along the slope,
    # the walkers' path and a cairn, glacier-polished boulders seated with lichen and tufts, cotton-grass tufts
    # with drooping heads and drifts of Geum/gentian; the calm foot (centre) keeps only low-contrast texture
    shore = [(-10, 846), (300, 858), (700, 874), (1100, 888), (1610, 904)]
    s.p(smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf"])
    s.p(smooth_path([(-10, 902), (500, 926), (1000, 946), (1610, 962)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf2"])
    s.p(smooth_path([(-10, 950), (600, 972), (1610, 990)], close=False) + f" L1610,{H + 10} L-10,{H + 10} Z", c["turf3"])
    nc_ = s.clip(smooth_path(shore, close=False) + f" L1610,{H + 10} L-10,{H + 10} Z")
    s.add(f'<g clip-path="url(#{nc_})">')
    kp.turf_texture(s, -20, 200, 850, 960, KI["turf_tex"], 41, slope=0.05, n=18, ln=(40, 90), th=(3.4, 6), grow=1.6)
    kp.turf_texture(s, 1000, 1300, 882, 960, KI["turf_tex"], 42, slope=0.04, n=14, ln=(40, 90), th=(3.4, 6), grow=1.6)
    # (centre texture lens row dropped: the calm foot)
    kp.turf_texture(s, -20, 1300, 905, 960, KI["turf_tex2"], 44, slope=0.04, n=8, ln=(60, 130), th=(3.4, 5.5))
    # g-details-b c2 (ref-1/ref-2: the shore turf is sedge tussocks combed along the slope, darker hollows
    # between them): side banks get dense tussock lenses in two inks graded by nearness; the calm centre gets
    # only long low-contrast lenses in the turf's own next tone (no edges above the speck threshold)
    kp.turf_texture(s, -20, 115, 850, 1030, KI["turf_tex2"], 45, slope=0.07, n=60, ln=(16, 40), th=(3.0, 5.0), grow=2.0)
    kp.turf_texture(s, 1120, 1300, 884, 1030, KI["turf_tex2"], 46, slope=0.03, n=56, ln=(16, 40), th=(3.0, 5.0), grow=2.0)
    kp.turf_texture(s, 0, 140, 870, 1030, KI["turf_tex"], 47, slope=0.07, n=40, ln=(14, 32), th=(2.6, 4.0), grow=1.8)
    kp.turf_texture(s, 1110, 1300, 900, 1030, KI["turf_tex"], 48, slope=0.03, n=40, ln=(14, 32), th=(2.6, 4.0), grow=1.8)
    calm = dict(noon="#7a8540", night="#141638", dawn="#55515c")[mode]
    kp.turf_texture(s, 200, 1090, 866, 1030, calm, 49, slope=0.035, n=60, ln=(40, 110), th=(3.0, 5.0), grow=1.7)
    s.add("</g>")
    # the wet bank at the waterline: a dark rim with small water-worn stones graded by nearness (ref-1/ref-2)
    # clean-up: two-tone stones with no black crack (on stones this small the crack read as a black tick)
    for k, x0 in enumerate(range(-10, 1300, 22)):
        yb = 846 + 58 * (x0 + 10) / 1620 - 2
        g = random.Random(9000 + k)
        if g.random() < 0.55 and not (170 < x0 < 1100 and yb > 851):
            w = g.uniform(5, 9) * (1.4 if (x0 < 190 or x0 > 1090) else 0.8)
            MA.stone(s, x0 + g.uniform(0, 14), yb + g.uniform(2, 7) + w * 0.2, w * 1.1, KI["rock"], 9100 + k, light=LT,
                     ground=c["turf2"])
    # side banks: graded stones (small far, large near) and more sedge tussocks, a second path edge of stones
    gs2 = random.Random(8181)
    for i in range(18):
        side = i % 2
        x_ = gs2.uniform(0, 165) if side == 0 else gs2.uniform(1115, 1290)
        y_ = gs2.uniform(872, 1015) + (x_ / 1600) * 20
        if side == 1 and y_ < 890:
            y_ += 20
        sc_ = 0.5 + 1.3 * (y_ - 860) / 160
        ka.boulder(s, x_, y_, 8 * sc_ * gs2.uniform(0.8, 1.3), 4 * sc_, KI["rock"], 8200 + i, light=LT, lichen=(sc_ > 1.2),
                   crack=KI["rock"]["shade"])
    for i in range(22):
        side = i % 2
        x_ = gs2.uniform(-10, 165) if side == 0 else gs2.uniform(1115, 1300)
        y_ = gs2.uniform(876, 1020) + (x_ / 1600) * 20
        galib.tussock(s, x_, y_, 9 + 16 * (y_ - 860) / 160, KI["tuft"][0], KI["tuft"][1], 900 + i, light=LT, culture="alpine")
    for (cx_, cy_, w_, sd) in [(60, 980, 110, 61), (150, 1000, 60, 62), (1180, 990, 120, 63), (1270, 960, 50, 64), (1130, 896, 60, 65)]:
        kp.flower_drift(s, cx_, cy_, w_, w_ * 0.18, KI["flowers"], sd, n=int(w_ / 7), size=3.6 + (cy_ - 880) / 60)
    kp.path_strip(s, [(330, 860), (250, 872), (150, 892), (40, 922), (-20, 945)], 8, 26, KI["path"], KI["path_edge"])
    # c2: small edge stones along the walkers' path on the left bank (outside the calm foot), graded with nearness
    pp = [(190, 884), (150, 892), (40, 922), (-20, 945)]
    pg = random.Random(4545)
    for (ax, ay), (bx, by) in zip(pp, pp[1:]):
        L_ = math.hypot(bx - ax, by - ay)
        t_ = 0.0
        while t_ < L_:
            u = t_ / L_
            px_, py_ = ax + (bx - ax) * u, ay + (by - ay) * u
            wloc = 8 + 18 * (py_ - 860) / 85
            side = 1 if pg.random() < 0.5 else -1
            nx_, ny_ = -(by - ay) / L_, (bx - ax) / L_
            sw = pg.uniform(4, 7) * (0.7 + (py_ - 860) / 120)
            MA.stone(s, px_ + side * nx_ * (wloc * 0.5 + sw * 0.3), py_ + side * ny_ * (wloc * 0.5 + 1) + sw * 0.2, sw * 1.1,
                     KI["rock"], 4600 + int(t_) + int(ax), light=LT, ground=c["turf2"])
            t_ += pg.uniform(10, 22)
    # g-details-b c4 (audit: the cairn stood on the water at the lip): moved up the left bank onto the turf,
    # beside the path, outside the calm foot; clean-up: off the big boulder's shoulder, onto the path's upper edge
    kp.cairn(s, 238, 866, 38, KI["rock"], 3, light=LT)
    kp.flower_drift(s, 210, 870, 120, 16, KI["flowers"], 51, n=12, size=4.2)
    kp.flower_drift(s, 1100, 932, 100, 18, KI["flowers"], 52, n=12, size=4.4)
    # sedge tussocks and pebbles across the near turf, thinning into the calm foot
    gt = random.Random(808)
    for i in range(16):
        side = i % 2
        tx_ = gt.uniform(-10, 190) if side == 0 else gt.uniform(1090, 1300)
        ty_ = 860 + gt.uniform(10, 95) + (tx_ / 1600) * 30
        galib.tussock(s, tx_, ty_, gt.uniform(14, 24) * (1 + (ty_ - 860) / 160), KI["tuft"][0], KI["tuft"][1], 500 + i,
                      light=LT, culture="alpine")
    for i in range(7):
        px_ = gt.choice([gt.uniform(0, 190), gt.uniform(1090, 1290), gt.uniform(400, 900)])
        py_ = 870 + gt.uniform(0, 30) + (px_ / 1600) * 20
        ka.boulder(s, px_, py_, gt.uniform(14, 22), gt.uniform(6, 9), KI["rock"], 700 + i, light=LT, lichen=False,
                   crack=KI["rock"]["shade"])
    # (centre drift dropped: the calm foot)
    T = KI["tuft"]
    # clean-up: the near boulders' cracks in the rock's shade ink (the black forked crack on the big right-hand
    # boulder read as a scribble)
    for (bx, by, bw, bh, sd) in [(1150, 912, 130, 56, 1), (1250, 926, 64, 28, 2), (980, 900, 52, 20, 3),
                                 (95, 902, 150, 68, 4)]:
        ka.boulder(s, bx, by, bw, bh, KI["rock"], sd, light=LT, tufts=T if bw > 45 else None, crack=KI["rock"]["shade"])
    cot = KI["cotton"]
    for (x_, y_, h_, n_, sd) in [(175, 912, 92, 6, 1), (720, 932, 70, 4, 2), (1128, 940, 86, 5, 3), (20, 940, 96, 6, 4),
                                 (1220, 958, 100, 6, 5)]:
        # g-details-b c3 (review: tulip heads, white balls on straws): hair-thin stems, small wispy nodding heads
        # clean-up: each tuft sways in the breeze (frames in the app): the stems lean about their foot, a gust
        # travelling left to right across the meadow
        nm_ = f"cotton-{sd}"
        u_ = ANIM.get(nm_, 0.0)
        lean = -(2.2 + 2.0 * math.sin(TAU * (u_ - x_ / 1400.0)) + 0.6 * math.sin(TAU * (2 * u_ - x_ / 700.0) + 1.0))
        mopen(s, nm_, "plants")
        s.add(f'<g transform="translate({x_},{y_}) skewX({lean:.3f}) translate({-x_},{-y_})">')
        ka.cotton_grass(s, x_, y_, h_ * 0.85, cot, sd, n=n_ + 3, spread=44, light=LT)
        s.add("</g>")
        mclose(s)
    return s.text()


TAU = 2 * math.pi
for _sd in range(1, 6):
    FRAMES[f"cotton-{_sd}"] = (24, 10)

# the generic animation contract (export_anim_look.py): the train slides along the line at 15 design units/s
PROBE = set()
_TX1 = TRAIN_SPAN[0] + 30.0 * 36.0 / (2.0 * math.hypot(1.0, RAIL_G))
VEHICLES = {"gornergrat-train": {"still": (TRAIN_X, rail_y(TRAIN_X)), "start": (TRAIN_SPAN[0], rail_y(TRAIN_SPAN[0])),
                                 "end": (_TX1, rail_y(_TX1)), "period": 36.0, "mirror_y": ymap(PEAK["water"]["y"])}}


def mirror_tint(mode):
    return PAL[mode]["lake_tint"], float(PAL[mode]["lake_a"])


if __name__ == "__main__":
    t = render_all(build, "matterhorn", "dawn", frame=(1.25, 700))  # eve c1: summit to ~56% of the width
    print("mean s", sum(t) / len(t))
