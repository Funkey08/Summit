"""Mount Rainier from Reflection Lakes, as a shin-hanga print.

Run: nice uv run -q --with numpy --with pillow python prototypes/render/woodblock/rainier.py
Writes rainier-h12.00-app.png (noon), rainier-h21.00-app.png (moonlit night) and wallpaper/rainier.png
(dawn alpenglow) into the night folder.

From the lake (references/rainier/notes.md, ref-1, ref-2): a broad heavy glacier dome about three times wider
than its visible height, an almost flat top between Point Success (left) and Columbia Crest, the dark wedge of
Gibraltar Rock right of the summit, the Nisqually and Wilson glaciers coming down the middle between dark
cleavers, Little Tahoma a sharp dark pyramid on the right; a dense wall of narrow subalpine fir spires with a
few white snags rises from a thin meadow strip at the far shore; the still lake mirrors forest and mountain.
Poster liberties (in the record): the forest wall is drawn about 70 px lower than the data's layer 3 so more of
the mountain shows (the lead asked for a larger mountain), the far shore is moved up to y 640, and the
mirror is squeezed so the dome's reflection fits the frame.
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("rainier")
L2, L3 = (np.array(D["layers"][i]["ridge"], dtype=float) for i in (2, 3))
XS = np.arange(401) * 4.0
SX, SY = 720.0, 228.0
SHORE = 640.0
K = 0.4
FOREST = L3 + 70  # forest wall's top, lowered (see docstring)

PAL = {
    "noon": dict(sky0="#2a5aae", sky1="#d2e2ee", snow="#fbfbf7", snowsh="#b8c6e2", snowsh2="#8e9ec8", rock="#8a7a86", rock2="#5e5262",
                 rocklt="#b49a98", key="#5a6896", tah="#4e4456", fir="#24382e", fir2="#16261e", firkey="#0e1a14", snag="#d8d4c8",
                 meadow="#8a9a4a", water="#2e4a62", water2="#1a2c40", ripple="#c8d8ec", bank="#5a6a34", bank2="#34401e",
                 huck="#c0502c", cloud="#ffffff", cloudsh2="#aab8d4"),
    "night": dict(sky0="#060a24", sky1="#2a3a72", snow="#c8d4ee", snowsh="#6a7cb0", snowsh2="#4a5a90", rock="#30365c", rock2="#20264a",
                  rocklt="#4a5282", key="#28345e", tah="#1a1e3c", fir="#0e1428", fir2="#080c1c", firkey="#04060e", snag="#4a5478",
                  meadow="#1a2036", water="#121a3a", water2="#0a1028", ripple="#5a6aa0", bank="#141a2c", bank2="#0a0e1c",
                  huck="#2a2036", cloud="#5a6c9e", cloudsh2="#33427a"),
    "dawn": dict(sky0="#2e3270", sky1="#f6c09a", snow="#ffdccc", snowsh="#b69cc4", snowsh2="#8a7aac", rock="#9a7080", rock2="#6a4e64",
                 rocklt="#d49a92", key="#6a4e7a", tah="#5a3e56", fir="#22282e", fir2="#16181e", firkey="#0c0c10", snag="#e8c8b8",
                 meadow="#7a6a40", water="#3e4070", water2="#222448", ripple="#f0c8b8", bank="#4a4028", bank2="#2a2418",
                 huck="#b84a2e", cloud="#ffdccc", cloudsh2="#b48aa4"),
}


def pts(r, x0=-20, x1=1620):
    return [(x, float(np.interp(x, XS, r))) for x in np.arange(x0, x1 + 0.1, 4.0)]


def zig(p0, p1, n, amp, rng, bow=0.5):
    out = [p0]
    for k in range(1, n):
        t = k / n
        out.append((p0[0] + (p1[0] - p0[0]) * t + (1 if k % 2 else -1) * rng.uniform(0.3, 1.0) * amp * math.sin(t * math.pi) ** bow,
                    p0[1] + (p1[1] - p0[1]) * t))
    out.append(p1)
    return out


def spires(x0, x1, yf, rng, hmin, hmax, wk=0.16):
    """A forest wall's top edge as narrow fir spires of varied height (subalpine fir: tall thin spikes)."""
    out = [(x0, yf(x0) + 4)]
    x = x0
    while x < x1:
        w = rng.uniform(3, 7)
        h = rng.uniform(hmin, hmax) * (1.6 if rng.random() < 0.12 else 1.0)
        out += [(x + w * 0.5, yf(x) - h * 0.55), (x + w * 0.62, yf(x) - h * 0.5), (x + w, yf(x) - h), (x + w * 1.38, yf(x) - h * 0.5),
                (x + w * 1.5, yf(x) - h * 0.55), (x + 2 * w, yf(x + 2 * w) + rng.uniform(0, 4))]
        x += 2 * w
    return out


def draw(v, mode):
    p = PAL[mode]
    fw = v.W / v.s
    full = np.ones((v.H, v.W), dtype=np.float32)
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], SHORE, gamma=0.8)
    if mode == "night":
        # the moon stands behind the viewer's left (south-west): its glow enters at the upper-left corner
        mx, my = v.fx0 + fw * 0.1, max(110.0, v.fy0 + 70)
        v.radial(full, "#5468a6", mx, my, 20, 200, alpha=0.5)
        sr = np.random.default_rng(5)
        stars = [(sr.uniform(v.fx0, v.fx0 + fw), sr.uniform(v.fy0, 560)) for _ in range(190)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, np.minimum(L2, FOREST)) - 14]
        v.dots(stars[:120], "#e9ecf8", 0.8, alpha=0.8)
        v.dots(stars[120:], "#f2f2fa", 1.3, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 20, 20)]), "#f6efcf")
    if mode == "dawn":
        v.radial(full, "#ffcf9e", v.fx0 + fw * 0.95, SHORE - 120, 40, 560, alpha=0.35)
    if mode != "night":
        wb.flat_bank(v, v.fx0 + fw * 0.8, max(150, v.fy0 + 90), 210, 28, 1001, p["cloud"], wb.mix(p["cloud"], p["cloudsh2"], 0.4), p["cloudsh2"], tiers=2)  # c8: layered bank
    # --- the mountain ----------------------------------------------------------------------------------
    m2 = v.mask([pts(L2) + [(1620, SHORE), (-20, SHORE)]])
    v.bokashi(m2, p["rock"], 300, p["rock2"], 600)
    # lit rock (the left-facing slopes catch the light from the left): a warm wash on the Success Cleaver side
    v.hbokashi(m2 * v.mask([[(-20, 0), (700, 0), (700, 700), (-20, 700)]]), p["rocklt"], 0, p["rock"], 700, alpha=0.6)
    rng = np.random.default_rng(14)
    # the glacier cover: the upper dome is snow down to a ragged line roughly parallel to the skyline (deeper
    # in the middle); below it the purple-grey andesite shows (ref-1, September)
    d = 70 + 120 * (0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(XS - 800) / 480, 0, 1)))
    for (gx, gw, gl) in ((520, 30, 30), (980, 40, 40), (1150, 26, 24)):
        d = d + gl * (0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(XS - gx) / gw, 0, 1)))
    low = L2 + d
    snow_poly = [(x, float(np.interp(x, XS, L2)) - 2) for x in np.arange(-20, 1620.1, 4.0)] + \
                [(x, float(np.interp(x, XS, low))) for x in np.arange(1620, -20.1, -4.0)]
    # the glaciers (Nisqually, Wilson, Kautz, ...) run down the rock as tongues along the fall line, which on a
    # dome radiates from the summit: tapered, uneven in width and length, each slightly bent
    cx, cy = SX + 70, SY - 40
    tongues = []
    for (ang, w, L) in ((-0.95, 14, 90), (-0.62, 26, 170), (-0.35, 18, 130), (-0.12, 34, 220), (0.1, 22, 200), (0.35, 30, 170),
                        (0.62, 16, 110), (0.85, 20, 90), (-1.15, 10, 60)):
        dx, dy = math.sin(ang), math.cos(ang)
        x0 = cx + dx * 60
        y0s = float(np.interp(x0 + dx * 40, XS, low)) - 20
        t0 = (y0s - cy) / dy
        bx, by = cx + dx * t0, cy + dy * t0
        tip = (bx + dx * L * 0.55 + 6 * dy, by + dy * L * 0.55)  # c9: shorter tongues (long ones left rock fangs)
        left = zig((bx - w * dy, by + w * dx * 0.3), tip, 6, 3, rng)
        right = zig((bx + w * dy, by - w * dx * 0.3), tip, 6, 3, rng)
        tongues.append(left + right[::-1])
    ms = (v.mask([snow_poly] + tongues)) * m2
    v.bokashi(ms, p["snow"], 240, p["snowsh"], 560, gamma=1.5)
    # the right (east) faces in shade: a zigzag plane right of a spine from the crest down to the right
    sr_ = np.random.default_rng(21)
    spine = zig((SX + 150, 262), (1060, 600), 12, 14, sr_, bow=0.6)
    v.bokashi(v.mask([spine + [(1620, 600), (1620, 200), (SX + 160, 200)]]) * ms, p["snowsh"], 260, p["snowsh2"], 560, alpha=0.8)
    # Gibraltar Rock and its cleaver: a dark rock band from just below the crest right of the summit, tapering
    # down the fall line into the rock below (so it never floats on the ice)
    ga = zig((866, 282), (985, 470), 8, 6, sr_)
    gb = zig((930, 296), (1010, 470), 8, 6, sr_)
    gib = [(884, 274), (912, 278)] + gb + ga[::-1]
    v.fill(v.mask([gib]) * m2, p["rock"], alpha=0.85)
    v.fill(v.mask([[(884, 274), (912, 278), (930, 296), (918, 312), (880, 296), (866, 282)]]) * m2, p["tah"], alpha=0.3)  # c9: was a blocky dark cap
    v.fill(v.mask([spine + [(1620, 640), (1620, 200), (SX + 160, 200)]]) * m2 *
           v.mask([[(x, float(np.interp(x, XS, low))) for x in np.arange(-20, 1620.1, 4.0)] + [(1620, 700), (-20, 700)]]),
           p["rock2"], alpha=0.45)
    # Little Tahoma: a sharp dark rock pyramid on the right shoulder, lit left flank
    tx_ = 1327.0
    ty_ = float(np.interp(tx_, XS, L2))
    v.fill(v.mask([[(tx_ - 2, ty_ - 2), (tx_ + 40, ty_ + 50), (tx_ + 120, ty_ + 240), (tx_ - 150, ty_ + 240), (tx_ - 60, ty_ + 70)]]) * m2,
           p["tah"], alpha=0.9)
    v.fill(v.mask([[(tx_ - 2, ty_ - 2), (tx_ - 14, ty_ + 90), (tx_ - 40, ty_ + 240), (tx_ - 150, ty_ + 240), (tx_ - 60, ty_ + 70)]]) * m2,
           p["rocklt"], alpha=0.35)
    # crevasse and flute strokes on the glaciers, short and uneven
    fl = []
    x = 380.0
    while x < 1250:
        y0 = float(np.interp(x, XS, L2)) + rng.uniform(16, 60)
        L = rng.uniform(14, 50)
        fl.append([(x, y0), (x + rng.uniform(-4, 4), y0 + L)])
        x += rng.uniform(16, 44)
    v.keyline(fl, p["snowsh2"], 0.8, var=0.4, seed=33, alpha=0.35, many=True)
    v.keyline(pts(L2), p["key"], 1.1, seed=1)
    if mode == "night":
        # Camp Muir's lights and a few headlamps on the route above it
        v.dots([(905, 420), (909, 421)], "#ffd27a", 1.3)
        v.radial(v.ellipse_mask([(907, 420, 14, 14)]), "#ffd27a", 907, 420, 1, 14, alpha=0.35)
        v.dots([(918, 392), (925, 372), (931, 351)], "#ffe2a0", 0.9, alpha=0.9)
    # --- the forest wall across the lake: two printed greens, spire tops, a few white snags --------------
    fr = np.random.default_rng(41)
    yf = lambda x: float(np.interp(x, XS, FOREST))
    mf = v.mask([spires(-20, 1620, yf, fr, 10, 30) + [(1620, SHORE + 1), (-20, SHORE + 1)]])
    v.bokashi(mf, p["fir"], 500, p["fir2"], SHORE)
    if mode == "night":
        # c11 (heavy dark foreground): the far fir row catches the moon (upper left) a value lighter on the
        # moon side, so the forest reads as two moonlit rows instead of one black band
        v.hbokashi(mf, "#2e3a6a", v.fx0, p["fir"], v.fx0 + fw * 0.9, alpha=0.6)
    yf2 = lambda x: yf(x) + 50 + 15 * math.sin(x / 83.0)
    mf2 = v.mask([spires(-20, 1620, yf2, fr, 12, 34) + [(1620, SHORE + 1), (-20, SHORE + 1)]])
    v.fill(mf2, p["fir2"], alpha=0.7)
    snags = []
    for x in (180.0, 420.0, 470.0, 760.0, 1090.0, 1380.0):
        yb = SHORE - fr.uniform(4, 30)
        hh = fr.uniform(36, 70)
        snags.append([(x, yb), (x + 2.6, yb), (x + 1.8, yb - hh), (x + 1.2, yb - hh - 3), (x + 0.6, yb - hh)])
    # c9 (own review: thin white snags read as stray poles at app size): left out (draws kept)
    v.fill(v.mask(snags), p["snag"], alpha=0.0)
    # the meadow strip at the far shore
    v.fill(v.mask([[(x, SHORE - 5 + 1.5 * math.sin(x / 29.0)) for x in np.arange(-20, 1620.1, 10.0)] + [(1620, SHORE + 1), (-20, SHORE + 1)]]),
           p["meadow"], alpha=0.9)
    # --- the lake: the mirror of everything above the shore, squeezed, wiped toward the water colour -------
    rows = np.arange(v.H)
    fy = v.rows_fy
    pond = rows[fy >= SHORE]
    src = SHORE - (fy[pond] - SHORE) / K
    src_rows = np.clip(((src - v.fy0) * v.s).astype(int), 0, v.H - 1)
    refl = v.img[src_rows].copy()
    t = np.clip((fy[pond] - SHORE) / (v.fy0 + v.H / v.s - SHORE), 0, 1)[:, None, None]
    wc = wb.hexc(p["water"]) * (1 - t) + wb.hexc(p["water2"]) * t
    v.img[pond] = refl * 0.6 + wc * 0.4
    rp = np.random.default_rng(51)
    rip = []
    y = SHORE + 24
    while y < v.fy0 + v.H / v.s:
        x0 = rp.uniform(v.fx0 - 40, v.fx0 + fw * 0.75)
        rip.append([(x0, y), (x0 + rp.uniform(60, 240), y)])
        y += rp.uniform(10, 28) * (1 + (y - SHORE) / 150)
    v.keyline(rip, p["ripple"], 0.8, var=0.3, seed=52, alpha=0.3, many=True)
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    fw = 1150.0
    for mode, name in [("noon", "rainier-h12.00-app.png"), ("night", "rainier-h21.00-app.png")]:
        v = wb.View(1280, 820, SX + 90 - 0.5 * fw, SY - 0.2 * fw * 820 / 1280, fw, ss=3, seed=7)
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    fw = 1150.0
    v = wb.wall_view(SX + 90 - 0.5 * fw, SY - 0.2 * fw / 1.6, fw, ss=2)
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "rainier.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
