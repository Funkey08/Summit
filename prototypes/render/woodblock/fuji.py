"""Mt. Fuji from the north shore of Lake Kawaguchi, as a shin-hanga print.

Run: nice uv run --with numpy --with pillow python prototypes/render/woodblock/fuji.py
Writes fuji-h12.00-app.png, fuji-h21.00-app.png and wallpaper/fuji.png (dawn) into the night folder.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("fuji")
RIDGE = D["layers"][2]["ridge"]          # the cone, 401 samples, x = i*4
SHORE = D["layers"][3]["ridge"]          # far shore knolls (Kodachi / Funatsu)
WY = D["water"]["y"]                      # 662.2, the waterline
SUMMIT_X = 784.0

PAL = {
    "noon": dict(sky0="#3c6aa8", sky1="#d3e2ea", body0="#565c92", body1="#7a8ab2", forest0="#4a5c88", forest1="#2f4566",
                 snow="#fbf8f0", snowsh="#c9d3e6", key="#3e4a7e", cloud="#ffffff", cloudsh="#d3dcea", cloudsh2="#a7b6cf", shore="#28433f",
                 shorehi="#4d6b55", shore2="#a8653a", maple="#d24a2e", maple2="#9a2c22", maplehi="#ec7a45", water0="#a9c3d6",
                 water1="#38648c", bank="#3a3c2c", grass="#e2cf9e", grass2="#8f8a5a", trunk="#3a2a24", refl=0.6),
    "night": dict(sky0="#0b1030", sky1="#3a5088", body0="#1e2652", body1="#2c3a6e", forest0="#1c2550", forest1="#111936",
                  snow="#dfe6f5", snowsh="#9fb0d4", key="#1e2850", cloud="#55679a", cloudsh="#36457a", cloudsh2="#2a3768", shore="#0f1630",
                  shorehi="#1d2850", shore2="#2a2a4c", maple="#2e2240", maple2="#1a1530", maplehi="#3e2f52", water0="#33467a",
                  water1="#0c1230", bank="#0b0f22", grass="#6a6c8e", grass2="#2a2d4c", trunk="#0a0c1a", refl=0.55),
    "dawn": dict(sky0="#2f3d78", sky1="#f5c6a6", body0="#584a84", body1="#7c6d9e", forest0="#4a4677", forest1="#2c3156",
                 snow="#fde4d6", snowsh="#cdb3cf", key="#4a4270", cloud="#fde9dc", cloudsh="#dbb3c2", cloudsh2="#b98ea6", shore="#262c48",
                 shorehi="#40405e", shore2="#7a4a50", maple="#bf452e", maple2="#7d2a2c", maplehi="#e2734c", water0="#efc4ae",
                 water1="#3e4c80", bank="#23243a", grass="#d7b394", grass2="#6a5866", trunk="#221c2a", refl=0.65),
}


def snow_lower(rng):
    """Lower edge of the November snow cap: constant altitude (~3,000 m) with gully fingers."""
    xs = np.arange(401) * 4.0
    # the line wanders (ridges hold it higher, hollows let it down) instead of a ruled level
    base = 380.0 + 5 * np.sin(xs / 61.0 + 0.7) + 3 * np.sin(xs / 23.0 + 2.1)
    low = base.copy()
    # broad shallow lobes where snow lies on the open slope between the ribs
    x = 560.0 + rng.uniform(0, 30)
    while x < 1040:
        L = rng.uniform(5, 14)
        w = rng.uniform(18, 40)
        d = np.clip(np.abs(xs - x) / w, 0, 1)
        low = np.maximum(low, base + L * (0.5 + 0.5 * np.cos(np.pi * d)))
        x += rng.uniform(35, 80)
    # a few long gully tongues of very different length, rounded tips, uneven spacing (real gullies,
    # not a comb): long near the summit fall line, short toward the shoulders
    x = 575.0 + rng.uniform(0, 20)
    while x < 1030:
        reach = 1.0 - min(1.0, abs(x - SUMMIT_X) / 320) * 0.7
        if rng.random() < 0.6:
            L = rng.uniform(12, 58) * reach
            w = rng.uniform(15, 22) + L * 0.1
            d = np.clip(np.abs(xs - x) / w, 0, 1)
            low = np.maximum(low, base + L * (0.5 + 0.5 * np.cos(np.pi * d)) ** 0.8)
        x += rng.uniform(22, 70)
    return low


def draw(v, mode, seed=11):
    p = PAL[mode]
    rng = np.random.default_rng(seed)
    full = np.ones((v.H, v.W), dtype=np.float32)
    ridge_poly = wb.ridge_pts(RIDGE)
    # --- sky: the bokashi wipe, darkest at the top -------------------------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], WY - 40, gamma=0.8)
    if mode == "night":
        # c10: designed night sky (deep indigo -> violet-blue -> moon haze at the horizon), not the day ramp darkened
        wb.night_sky(v, "#060924", "#1c2560", "#4b5590", v.fy0, 330, WY - 60)
        mx, my = 470.0, max(150.0, v.fy0 + 75)  # the moon sits whole inside the tighter app frame
        v.radial(full, "#5b6fa6", mx, my, 20, 190, alpha=0.55)
        srng = np.random.default_rng(5)
        stars = [(srng.uniform(v.fx0, v.fx0 + 1600), srng.uniform(v.fy0, 330)) for _ in range(70)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 90]
        v.dots(stars[:45], "#e9ecf8", 0.9, alpha=0.85)
        v.dots(stars[45:], "#e9ecf8", 1.4, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 26, 26)]), "#f6efcf")
        v.keyline([(mx + 26 * math.cos(a), my + 26 * math.sin(a)) for a in np.linspace(0, 6.283, 90)], "#c9bd8e", 0.9, seed=2)
    if mode == "dawn":
        v.radial(full, "#ffd9b8", 1180, WY - 30, 60, 520, alpha=0.5)
    # high stylised clouds (noon/dawn) — Yoshida's lobed cumulus with a flat base
    # c14 (lead review c13): the two open-sky flat loaves in the top corners read as stickers; removed
    # --- the cone ----------------------------------------------------------------
    cone = ridge_poly + [(1600, WY), (0, WY)]
    mcone = v.mask([cone], dx=0.6, dy=0.4)  # colour block a hair off register
    v.bokashi(mcone, p["body0"], 300, p["body1"], 600)
    if mode == "night":
        # c10: the moon (left) lights the east flank; the west flank stays in shade (two values, not one dark cone)
        v.hbokashi(mcone, "#4c5b98", 420, "#1e2652", SUMMIT_X + 60, alpha=0.85)
    # forest skirt, top edge ragged (treeline ~2,500 m)
    fx = np.arange(0, 1601, 8.0)
    ftop = 452 + 6 * np.sin(fx / 37.0) + 5 * np.sin(fx / 13.0 + 1)
    ftop = np.maximum(ftop, np.interp(fx, np.arange(401) * 4.0, RIDGE) + 2)
    forest = [(x, y) for x, y in zip(fx, ftop)] + [(1600, WY), (0, WY)]
    v.bokashi(v.mask([forest]) * mcone, p["forest0"], 450, p["forest1"], WY)
    if mode == "night":  # c10: the moon side of the forest skirt a value lighter too
        v.hbokashi(v.mask([forest]) * mcone, "#2a3672", 200, "#141c40", SUMMIT_X + 100, alpha=0.7)
    # snow cap
    low = snow_lower(np.random.default_rng(4))
    top = np.array(RIDGE)
    snow = [(i * 4.0, top[i]) for i in range(401)] + [(i * 4.0, low[i]) for i in range(400, -1, -1)]
    msnow = v.mask([snow]) * v.mask([cone])
    v.fill(msnow, p["snow"])
    # shaded side of the cap (west flank, right), a second block with its own wipe
    sh = msnow * ((v.cols_fx[None, :] - SUMMIT_X - 22) > (v.rows_fy[:, None] - 290) * 0.35)
    v.bokashi(sh, p["snowsh"], 290, p["snow"], 430, alpha=0.85)
    if mode == "night":
        v.bokashi(sh, "#7486b8", 290, "#93a3cc", 430, alpha=0.9)  # c10: snow away from the moon in real shade
    # carved gully lines in the snow, a few strokes radiating down the cap
    grng = np.random.default_rng(9)
    XS = np.arange(401) * 4.0
    gl = []
    for k in range(7):
        x0 = SUMMIT_X - 66 + k * 22 + grng.uniform(-5, 5)
        y0 = np.interp(x0, XS, RIDGE) + 26
        x1 = SUMMIT_X + (x0 - SUMMIT_X) * 1.7
        y1 = np.interp(x1, XS, low) - 6
        if y1 - y0 < 14:
            continue
        gl.append([(x0, y0), ((x0 + x1) / 2 + grng.uniform(-3, 3), (y0 + y1) / 2), (x1, y1)])
    v.keyline(gl, p["snowsh"], 0.8, seed=5, alpha=0.6, many=True)
    # rock ribs below the snow line: short darker carved strokes continuing the gullies
    rb = []
    for k in range(10):
        x0 = 590 + k * 42 + grng.uniform(-6, 6)
        y0 = max(np.interp(x0, XS, low), np.interp(x0, XS, RIDGE)) + 3
        x1 = SUMMIT_X + (x0 - SUMMIT_X) * 1.25
        y1 = y0 + 34 + grng.uniform(0, 20)
        rb.append([(x0, y0), (x1, y1)])
    v.keyline(rb, p["body0"], 0.9, seed=20, alpha=0.5, many=True)
    # key block: the cone's outline and the snow edge
    v.keyline([pt for pt in ridge_poly if pt[1] < WY - 2], p["key"], 1.15, seed=1)
    v.keyline([(i * 4.0, low[i]) for i in range(401) if low[i] > top[i] + 1], p["snowsh"] if mode != "night" else "#7d8fbd", 0.9, seed=3)
    # flank cloud belt at its real altitude (~2,200-2,500 m, y 440-490), not over the summit
    # c8 (blind reviews: rows of puffs across a slope lose): two long flat-bottomed layered banks of different
    # length and height (Yoshida), leaving a gap at the cone's centre line, instead of four lens puffs
    # c14 (lead review c13: the flat-bottomed banks floated on the flank like stickers): two billowed belt
    # segments lying on the lower forest, ends sloping down, feet hidden behind the far shore (grounded)
    SHORE_FOOT = float(np.max(SHORE)) + 6.0  # below the far shore's highest knoll: the shore hides the belt's foot
    # c14b: the two short segments read as snowy mounds; one continuous belt in two billowed tiers across the cone's
    # foot (as Kilimanjaro's), the ends off the frame, the foot hidden behind the far shore
    bw = v.W / v.s
    # c15 (lead review c14: still a broad white bar across the cone): the belt sits lower and thinner on the
    # cone's foot (more forest skirt shows above it), low lobes, the near tier a slim shaded lip
    # c17 (goals: the belt still read as one continuous white bar across the cone and the lake): two separate low
    # mist banks lying behind the far-shore trees (only ~25 px of billowed crest above the treeline), of different
    # length and height, long sloping ends, with gaps where the cone's forest shows (three banks / taller banks
    # read as snowy loaves and were dropped)
    banks = [(v.fx0 - 80, SUMMIT_X - 200, 571.0, 7), (SUMMIT_X - 230, SUMMIT_X + 380, 566.0, 8)]
    for k, (bx0, bx1, yt, amp) in enumerate(banks):
        # c15: its body wipes from a white billowed crest down into the forest's blue (mist settling on the trees)
        lt = p["cloud"]
        wb.billow_belt(v, bx0, bx1, yt, amp, 111 + k, lt, wb.mix(p["forest0"], p["forest1"], 0.6), p["cloudsh2"], SHORE_FOOT,
                       end=160.0, wave=3.0, gamma=0.55)
    # --- far shore: the low Kodachi / Funatsu shore with deciduous crowns -----------
    sh_pts = wb.ridge_pts(SHORE)
    v.bokashi(v.mask([sh_pts + [(1600, WY + 1), (0, WY + 1)]]), p["shorehi"], 570, p["shore"], 640)
    crng = np.random.default_rng(21)
    ells = wb.scallop(-10, 1610, lambda x: np.interp(x, XS, SHORE) + 4, crng, 4.0, 8.5, 1.5)
    v.fill(v.ellipse_mask(ells), p["shorehi"])
    v.fill(v.ellipse_mask([(x + r * 0.15, y + ry * 0.35, r * 0.9, ry * 0.8) for x, y, r, ry in ells]), p["shore"])
    autumn = [e for e in ells if crng.random() < 0.12]
    v.fill(v.ellipse_mask([(x, y + ry * 0.1, r * 1.1, ry * 0.95) for x, y, r, ry in autumn]), p["shore2"], alpha=0.85)
    # far-shore village: two small irregular clusters of low houses tucked among the shore trees,
    # one metre scale with the crowns (a two-storey house ~ a crown's width), muted facades (no white squares)
    hrng = np.random.default_rng(31)
    houses = []
    for c0, n in [(560, 4), (1330, 6)]:
        cx = c0
        for _ in range(n):
            w, h = hrng.uniform(6.5, 10), hrng.uniform(4.5, 6.5)
            houses.append((cx, w, h))
            cx += w + hrng.uniform(1.5, 9)
    fac = {"noon": ["#9c947e", "#8d8470", "#a59b84"], "dawn": ["#6f6280", "#645877", "#7a6a86"],
           "night": ["#1d2444", "#232b4a", "#1a2040"]}[mode]
    roofc = {"noon": "#4a3a34", "dawn": "#3a2e40", "night": "#0c1028"}[mode]
    for i, (cx, w, h) in enumerate(houses):
        v.fill(v.mask([[(cx - w / 2, WY), (cx - w / 2, WY - h), (cx + w / 2, WY - h), (cx + w / 2, WY)]]), fac[i % 3])
        v.fill(v.mask([[(cx - w / 2 - 1.2, WY - h + 0.4), (cx - w / 2 + 1.6, WY - h - 2.6), (cx + w / 2 - 1.6, WY - h - 2.6), (cx + w / 2 + 1.2, WY - h + 0.4)]]), roofc)
    v.keyline([(0, WY), (1600, WY)], p["key"], 1.0, seed=8)
    if mode == "night":
        lit = [(cx, w, h) for cx, w, h in houses if hrng.random() < 0.7]
        # c10: warm lit windows with a small lamp glow (reviewers preferred lit windows on the nights)
        for cx, w, h in lit:
            v.radial(full, "#e0a45a", cx, WY - h * 0.5, 2, 16, alpha=0.35)
        v.fill(v.mask([[(cx - w * 0.3, WY - h * 0.7), (cx + w * 0.3, WY - h * 0.7), (cx + w * 0.3, WY - h * 0.25),
                        (cx - w * 0.3, WY - h * 0.25)] for cx, w, h in lit]), "#ffcf7a")
    # --- the lake and its reflection ----------------------------------------------
    yw = int(round((WY - v.fy0) * v.s))
    if yw < v.H:
        rows = np.arange(yw, v.H)
        # c9 (own review: the direct mirror showed only the forest and the flank clouds as white lenses lying
        # near the shore, stickers on the water): squeeze the mirror (K 0.52, as Denali/Rainier) so the whole
        # cone and its snow cap are mirrored inside the frame, the cloud belt mirrored within the cone
        fb = v.fy0 + v.H / v.s  # the view's bottom row in frame units (the wallpaper's lake is shorter)
        K = float(np.clip((fb - 30 - WY) / (WY - min(RIDGE)), 0.3, 0.52))
        src = np.clip(np.round(yw - (rows - yw) / K).astype(int), 0, v.H - 1)
        refl = v.img[src].copy()
        t = np.clip((v.rows_fy[rows] - WY) / (900 - WY), 0, 1)[:, None, None]
        water = wb.hexc(p["water0"]) * (1 - t) + wb.hexc(p["water1"]) * t
        k = p["refl"] * (1 - 0.3 * t)
        v.img[yw:] = refl * k + water * (1 - k)
        # carved ripple lines, pale and thin, sparser toward the shore
        lrng = np.random.default_rng(41)
        for j in range(26):
            y = WY + 6 + (j / 26) ** 1.6 * (900 - WY)
            x0 = lrng.uniform(v.fx0 - 50, v.fx0 + 1500)
            L = lrng.uniform(60, 260)
            v.keyline([(x0, y), (x0 + L, y)], p["water0"] if mode != "night" else "#5a6fa6", 0.7 + j * 0.03, var=0.5, seed=100 + j, alpha=0.6)
        if mode == "night":
            # c10: each lit window's reflection is one short broken vertical streak (not a stack of bars)
            for cx, w, h in lit:
                wb.moon_path(v, cx, WY + 2, WY + 22, 1.5, 3.5, "#e8a95a", seed=int(cx), alpha=0.6)
            # the moon's path on the water (moon sits left of the cone): one continuous tapering broken path
            # c11: dashes still read as a stacked ladder at app size -> one continuous tapering stepped column
            wb.moon_column(v, 470, WY + 4, 880, 5, 100, "#d9d2a8", seed=200, alpha=0.5, core="#f2ecc8", fine=True)
    # --- near bank: Oishi Park shore with maples and susuki ------------------------
    bank = [(v.fx0 - 10, 900), (v.fx0 - 10, 862)] + [(x, 858 + 6 * math.sin(x / 70.0) + 3 * math.sin(x / 23.0)) for x in np.arange(v.fx0, v.fx0 + 1620, 10)] + [(v.fx0 + 1620, 900)]
    v.fill(v.mask([bank]), p["bank"])
    v.keyline(bank[1:-1], p["key"], 1.4, seed=50)
    # susuki (silver grass) clumps on the bank, a few large ones, buff plumes bowing right
    grng = np.random.default_rng(61)
    blades, plumes = [], []
    for cx, size in [(v.fx0 + 1190, 1.0), (v.fx0 + 1310, 1.25), (v.fx0 + 1440, 0.9), (v.fx0 + 330, 0.85), (v.fx0 + 1560, 1.1)]:
        base = 858 + 6 * math.sin(cx / 70.0) + 3 * math.sin(cx / 23.0) + 4
        for b in range(13):
            ang = -math.pi / 2 + grng.uniform(-0.6, 0.5)
            L = grng.uniform(45, 88) * size
            lean = grng.uniform(8, 22) * size
            pts = []
            for q in range(10):
                tt = q / 9
                pts.append((cx + math.cos(ang) * L * tt + lean * tt * tt, base + math.sin(ang) * L * tt + tt * tt * 8 * size))
            blades.append(pts)
            if b % 2 == 0:
                tx_, ty_ = pts[-1]
                plumes.append([(tx_, ty_), (tx_ + 4 * size, ty_ + 6 * size), (tx_ + 7 * size, ty_ + 14 * size)])
    v.keyline(blades, p["grass2"], 1.2, var=0.45, seed=300, many=True)
    v.keyline(plumes, p["grass"], 3.0, var=0.3, seed=400, many=True)
    # a Japanese maple at the left edge, rooted on the bank; tiered, spreading canopy kept below the cone
    tx = v.fx0 + 70
    trunk = [(tx - 14, 900), (tx - 8, 820), (tx - 30, 742), (tx - 20, 738), (tx + 2, 800), (tx + 30, 730), (tx + 42, 734),
             (tx + 12, 812), (tx + 14, 900)]
    branches = [[(tx + 30, 732), (tx + 90, 700), (tx + 160, 690)], [(tx - 25, 740), (tx - 50, 700), (tx - 80, 680)],
                [(tx + 6, 790), (tx + 80, 770), (tx + 150, 772)]]
    v.fill(v.mask([trunk]), p["trunk"])
    v.keyline(branches, p["trunk"], 4.0, var=0.3, seed=77, many=True)
    mrng = np.random.default_rng(71)
    crowns = []
    for (cx, cy, rx, ry) in [(tx - 60, 672, 80, 30), (tx + 70, 680, 105, 30), (tx + 150, 676, 60, 22), (tx - 10, 640, 70, 26),
                             (tx + 40, 735, 85, 24), (tx + 135, 760, 55, 20), (tx - 70, 740, 55, 22)]:
        for _ in range(16):
            a = mrng.uniform(0, 6.283)
            d = mrng.uniform(0, 0.8)
            r = mrng.uniform(10, 17)
            crowns.append((cx + math.cos(a) * rx * d, cy + math.sin(a) * ry * d, r, r * 0.72))
    # two blocks: the shade colour, then the lit colour printed a little up-left (carved rims, no spots)
    v.fill(v.ellipse_mask(crowns), p["maple2"])
    v.bokashi(v.ellipse_mask([(x - 2.5, y - 3, r * 0.92, ry * 0.88) for x, y, r, ry in crowns]), p["maplehi"], 630, p["maple"], 770)
    v.fill(v.mask([trunk]) * (v.rows_fy[:, None] > 790), p["trunk"])
    v.paper(0.012 if mode != "night" else 0.008)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    # closer framing than the app's default crop so the cone fills more of the poster
    fw = 1180.0
    for mode, name in [("noon", "fuji-h12.00-app.png"), ("night", "fuji-h21.00-app.png")]:
        v = wb.View(1280, 820, SUMMIT_X - 0.55 * fw, 900 - fw * 820 / 1280, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(SUMMIT_X - 0.55 * 1060, 150, 1060, ss=2)  # bottom edge ~812: lake to the frame, maple rooted below
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "fuji.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
