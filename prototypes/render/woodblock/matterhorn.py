"""The Matterhorn from the Riffelsee, as a shin-hanga print (after Yoshida's 1925 Matterhorn day/night pair).

Run: nice uv run --with numpy --with pillow python prototypes/render/woodblock/matterhorn.py
"""
import math
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import woodblock as wb  # noqa: E402

D = wb.load_peak("matterhorn")
L0, L1, L2, L3 = (np.array(L["ridge"], dtype=float) for L in D["layers"])
WY = D["water"]["y"]  # 724.8
XS = np.arange(401) * 4.0
SX, SY = 716.0, 255.0
# c12 (cycle-12 goal: the left Riffelhorn slab was the largest dark shape at noon and night): the crag is
# pressed down toward the lake about the waterline on the left (x < 680), still leaving the frame top-left as in
# ref-1, so the Matterhorn's west flank keeps more open sky
_lw = np.clip((680.0 - XS) / 520.0, 0, 1)
# c13 (audit c12, all methods: the dark left slope still rose almost to the frame top): pressed harder
L3 = WY - (WY - L3) * (1 - 0.40 * _lw)
# c14 (handoff c13: a pale far sliver left of the peak read as a hairline): where a far range shows only a thin
# sliver (< 16 px) above the nearer skyline, sink it behind that skyline; ramp back to the true line by ~27 px
_front = np.minimum(L2, L3)


def _sink(far):
    t = _front - far
    keep = np.clip((t - 16.0) * 2.2, 0.0, t + 3.0)
    return np.where(t > 0, _front + 3.0 - keep, far)


L0, L1 = _sink(L0), _sink(L1)
# the Hornli ridge: the edge between the lit east face (left) and the north face in shade (right)
HORNLI = [(SX - 1, SY + 6), (728, 310), (740, 370), (754, 430), (772, 490), (796, 545), (830, 600)]

PAL = {
    "noon": dict(sky0="#3a64a6", sky1="#d8e4ec", far="#9fb3cf", far2="#f4f7fa", farkey="#7f95b8", rock="#7a7486", rock2="#5b5670",
                 east="#a39a9c", north="#6d7894", snow="#fbfaf5", snowsh="#b8c4da", key="#4a4866", near="#3b4434", near2="#56603f",
                 riff="#2f3a36", riff2="#47534a", water0="#9fbbd2", water1="#2f5a82", cloud="#ffffff", cloudsh="#d1dbea", cloudsh2="#a6b5ce",
                 tuft="#f7f4ea", stem="#6e6a40", bank="#33361f", refl=0.62, nsnow0="#9eabc6", nsnow1="#d3dbe9"),
    "night": dict(sky0="#0e1638", sky1="#4f6aa0", far="#46598a", far2="#7b8fbe", farkey="#2c3a66", rock="#3a4270", rock2="#283058",
                  east="#55628f", north="#38446f", snow="#d6e0f2", snowsh="#93a6cc", key="#202a52", near="#141a33", near2="#1d2544",
                  riff="#10162c", riff2="#1a2240", water0="#3a5288", water1="#0c1230", cloud="#a9b9dc", cloudsh="#6c7fb0", cloudsh2="#4a5b8e",
                  tuft="#b9c3dc", stem="#262c48", bank="#0b0f20", refl=0.58, nsnow0="#7083b2", nsnow1="#9fb1d6"),
    "dawn": dict(sky0="#3a4f8e", sky1="#f6cfb4", far="#c8b6c8", far2="#f2d9d4", farkey="#8a7a9c", rock="#8a6f7a", rock2="#5f5270",
                 east="#e9a184", north="#6e6f92", snow="#ffe6d6", snowsh="#b9b4d2", key="#4e4068", near="#3a3434", near2="#5c4a3c",
                 riff="#2a2c38", riff2="#433f48", water0="#efcdbb", water1="#3a4a7e", cloud="#ffe9de", cloudsh="#e0afb8", cloudsh2="#bd8fa6",
                 tuft="#fff1e8", stem="#5a5040", bank="#26232c", refl=0.65, nsnow0="#8f8cb8", nsnow1="#c3bcd8"),
}


def pts(ridge, x0=0, x1=1600):
    return [(x, float(np.interp(x, XS, ridge))) for x in np.arange(x0, x1 + 0.1, 4.0)]


def draw(v, mode):
    p = PAL[mode]
    rng = np.random.default_rng(13)
    full = np.ones((v.H, v.W), dtype=np.float32)
    fw = v.W / v.s
    # --- sky ----------------------------------------------------------------------
    v.bokashi(full, p["sky0"], v.fy0, p["sky1"], 640, gamma=0.85)
    if mode == "night":
        # c10: designed night sky (deep indigo -> violet-blue -> moon haze over the far snow), not the day darkened
        wb.night_sky(v, "#060924", "#1b2660", "#4a5892", v.fy0, 360, 620)
        mx, my = v.fx0 + fw * 0.80, 170.0
        v.radial(full, "#6a80b6", mx, my, 22, 170, alpha=0.5)
        srng = np.random.default_rng(5)
        stars = [(srng.uniform(v.fx0, v.fx0 + fw), srng.uniform(v.fy0, 420)) for _ in range(80)]
        stars = [s for s in stars if math.hypot(s[0] - mx, s[1] - my) > 80 and s[1] < np.interp(s[0], XS, np.minimum(L2, L3)) - 20]
        v.dots(stars[:50], "#e9ecf8", 0.9, alpha=0.85)
        v.dots(stars[50:], "#e9ecf8", 1.4, alpha=0.95)
        v.fill(v.ellipse_mask([(mx, my, 24, 24)]), "#f6efcf")
    if mode == "dawn":
        v.radial(full, "#ffd3b0", v.fx0 + fw * 0.95, 600, 40, 520, alpha=0.45)
    # Yoshida's clouds: long lobed banks; one streams off the lee (right) of the summit like a banner cloud
    # c8: layered flat-bottomed banks (blind reviews preferred them to lobed puffs)
    for (cx, cy, w, h, sd) in [(v.fx0 + fw * 0.2, max(190, v.fy0 + 120), 320, 42, 201)]:  # c13: the loaf by the summit dropped
        if mode == "night":  # c10: no sky banks at night (open sky; reviewers marked flat cloud loaves down)
            continue
        pass  # c14 (lead review c13): open-sky flat cloud loaf removed, it read as a sticker
    # --- far ranges (layers 0 and 1): pale snowy blocks, a thin coloured key ----------
    # c13 (audit c12: far ranges read as hairline outlines with no fill): a shorter wipe from the white crest
    # to a clearly bluer body, so each range is a printed block, not a line on the sky
    v.bokashi(v.mask([pts(L0) + [(1600, WY), (0, WY)]]), p["far2"], 560, p["far"], 640)
    m1 = v.mask([pts(L1) + [(1600, WY), (0, WY)]])
    v.bokashi(m1, p["far2"], 470, p["far"], 580)
    v.keyline(pts(L1), p["farkey"], 0.9, seed=4)
    # --- the Matterhorn ------------------------------------------------------------
    sil = pts(L2) + [(1600, WY), (0, WY)]
    msil = v.mask([sil], dx=0.5, dy=0.4)
    v.bokashi(msil, p["rock"], 300, p["rock2"], 650)
    east_poly = [(0, 0), (SX - 1, 0), (SX - 1, SY)] + HORNLI + [(880, 900), (0, 900)]
    meast = msil * v.mask([east_poly])
    v.bokashi(meast, p["east"], 260, p["rock2"], 690)
    mnorth = msil * (1 - v.mask([east_poly]).full())
    v.bokashi(mnorth, p["north"], 260, p["rock2"], 690)
    # snow ledges on the east face: thin tapered bands along the near-horizontal strata
    lr = np.random.default_rng(17)
    ledges = []
    hy, hx = [q[1] for q in HORNLI], [q[0] for q in HORNLI]
    for k in range(15):
        y = 292 + k * 15 + lr.uniform(-6, 6)
        xl = float(np.interp(y, L2[140:180][::-1], XS[140:180][::-1])) + 4
        xr = float(np.interp(y, hy, hx)) - 1
        if xr - xl < 12:
            continue
        # c8 (floating white dashes on the face): every ledge now starts AT the skyline edge (cut by the
        # silhouette) and tapers to a point inward along its stratum, fewer of them, so they read as snow
        # caught on the strata, not flecks pasted on the face
        if lr.random() < 0.55:
            continue
        xa = xl - 10
        xb = xl + lr.uniform(0.2, 0.8) * (xr - xl)
        th = lr.uniform(4.0, 8.5)
        tilt = lr.uniform(2, 9)
        ledges.append([(xa, y), (xb, y + tilt), (xb - 4, y + tilt + th * 0.35), (xa, y + th)])
    v.fill(v.mask(ledges) * meast, p["snow"], alpha=0.0)  # c13 (audit c12: four even white dashes read as a ladder): off
    # north face: a snow block cut by dark rock ribs running down the fall line
    xe = 1036.0
    ye = float(np.interp(xe, XS, L2)) + 2
    er = np.random.default_rng(23)
    edge = []
    # irregular lower snow edge: couloir tongues of varied length reach down between rock buttresses
    xs_e = np.arange(xe - 8, 834, -3.0)
    drop = np.zeros_like(xs_e)
    xc = xe - 20
    while xc > 840:
        Lc = er.uniform(6, 40) * er.choice([0.5, 1.0, 1.0, 1.4])
        wc = er.uniform(8, 14) + Lc * 0.4
        # cosine lobe (rounded, depth about the width): a pointed or straight-sided tongue reads as a drip
        drop = np.maximum(drop, Lc * (0.5 + 0.5 * np.cos(np.pi * np.clip(np.abs(xs_e - xc) / wc, 0, 1))))
        xc -= er.uniform(12, 46)
    wob = 6 * np.sin(xs_e / 23.0 + 1.3) + 4 * np.sin(xs_e / 9.0)
    for x, dd, wo in zip(xs_e, drop, wob):
        t = (xe - x) / (xe - 830)
        yb = ye * (1 - t) + 600 * t
        edge.append((x, yb - 40 + dd + wo))
    nf = [(SX + 1, SY + 2)] + [(x, float(np.interp(x, XS, L2)) + 2) for x in np.arange(SX + 6, xe, 6)] + edge + [(830, 600)] + HORNLI[::-1]
    mnf = v.mask([nf]) * msil
    # the north face is in shade: a snow block printed in its shadow tone, lighter toward the base
    v.bokashi(mnf, p["nsnow0"], 270, p["nsnow1"], 600, alpha=0.95)
    ribs = []
    x0 = SX + 10
    k = 0
    while x0 < xe - 30:
        # rock buttresses at uneven spacing; some short, some running most of the face, a few forked
        x0 += lr.uniform(10, 52)
        y0 = float(np.interp(x0, XS, L2)) + lr.uniform(3, 14)
        L = lr.uniform(25, 150) * (1.0 if k % 3 else 0.6)
        w = lr.uniform(2.0, 8.5)
        dx = -lr.uniform(0.22, 0.4) * L
        mid = (x0 + dx * 0.5 + lr.uniform(-4, 4), y0 + L * 0.5)
        ribs.append([(x0, y0), (x0 + w, y0 + 2), (mid[0] + w * 0.8, mid[1]), (x0 + dx + w * 0.3, y0 + L),
                     (x0 + dx * 0.9 - 1, y0 + L * 0.88), (mid[0] - 1, mid[1] + 3)])
        if lr.random() < 0.3:
            fl = L * lr.uniform(0.3, 0.5)
            ribs.append([mid, (mid[0] + 3, mid[1]), (mid[0] - fl * 0.05 + 2, mid[1] + fl), (mid[0] - fl * 0.1, mid[1] + fl * 0.9)])
        k += 1
    v.fill(v.mask(ribs) * mnf, p["north"], alpha=0.8)
    # glacier tongues at the foot: two pale fields that follow the base (snow.lower samples)
    glac = []
    for (gx, gy, grx, gry, sd) in [(655, 556, 48, 16, 1), (905, 585, 85, 22, 2)]:
        gr = np.random.default_rng(sd)
        ph = gr.uniform(0, 6.28, 3)
        poly = []
        for a in np.linspace(0, 2 * math.pi, 60, endpoint=False):
            rr = 1 + 0.12 * math.sin(3 * a + ph[0]) + 0.08 * math.sin(5 * a + ph[1]) + 0.05 * math.sin(9 * a + ph[2])
            poly.append((gx + grx * rr * math.cos(a), gy + gry * rr * math.sin(a) * (0.6 if math.sin(a) < 0 else 1.0)))
        glac.append(poly)
    # (glacier fields at the foot were tried and read as floating puddles; left out)
    # summit block: darker cap of rock
    cap = [(SX - 30, SY + 46), (SX - 2, SY - 2), (SX + 22, SY + 20), (SX + 40, SY + 42), (SX + 8, SY + 52)]
    v.fill(v.mask([cap]) * msil, p["rock2"], alpha=0.55)
    v.keyline(HORNLI, p["key"], 1.2, seed=5, alpha=0.9)
    v.keyline(pts(L2, 380, 1400), p["key"], 1.2, seed=6)
    # --- near slopes: the Riffelhorn crag (left) and the grassy shoulder (right) -------
    m3 = v.mask([pts(L3) + [(1600, WY + 1), (0, WY + 1)]])
    v.bokashi(m3, p["riff2"], 0, p["riff"], 700)
    ramp = np.clip((v.cols_fx[None, :] - 680) / 200, 0, 1)
    v.bokashi(m3 * ramp, p["near2"], 560, p["near"], 720)
    if mode == "night":
        # c10: the Riffelhorn slope facing the moon (right) catches a cool light along its crest, so the left
        # foreground is a moonlit slope in shade, not a black slab
        v.hbokashi(m3 * (1 - ramp), "#10162c", v.fx0, "#2c3a6c", 560, alpha=0.8)
    # c12: a second, lighter value on the crag's upper ledges (the faces turned to the sun/moon on the right):
    # a crest band cut by the skyline whose lower edge steps down along the strata (dip to the right), with a
    # few deeper lit slab facets, so the crag reads as stepped rock (ref-1, ref-4), not one dark slab
    lit_c = {"noon": "#5d6352", "night": "#34447a", "dawn": "#6a5450"}[mode]
    lit_c2 = {"noon": "#70745f", "night": "#43548c", "dawn": "#80625a"}[mode]
    cr = np.random.default_rng(912)
    xs_b = np.arange(v.fx0 - 30, 640.1, 4.0)
    depth = np.zeros_like(xs_b)
    xc = v.fx0 - 30
    while xc < 640:
        w = cr.uniform(70, 150)
        d0 = cr.uniform(30, 70)
        seg = (xs_b >= xc) & (xs_b < xc + w)
        # each stratum step: deeper on its right end (the strata dip toward the lake), a step between
        depth[seg] = d0 + (xs_b[seg] - xc) / w * cr.uniform(10, 30)
        xc += w
    depth *= np.clip((570 - xs_b) / 220, 0, 1) ** 0.7  # tapering out before the crag meets the lake
    # the steps between strata slant (a 28-unit ramp) instead of cutting a vertical seam down the crag
    depth = np.convolve(np.pad(depth, 3, mode="edge"), np.ones(7) / 7, mode="valid")
    sky_edge = [(x, float(np.interp(x, XS, L3)) - 4) for x in xs_b]
    # printed as three nested blocks (a stepped bokashi): lightest along the crest, fading down the ledges
    for f, a, c in ((2.2, 0.3, lit_c), (1.4, 0.45, lit_c), (0.8, 0.55, lit_c), (0.25, 0.6, lit_c2)):
        low_edge = [(x, float(np.interp(x, XS, L3)) + d * f) for x, d in zip(xs_b, depth)]
        v.fill(v.mask([sky_edge + low_edge[::-1]]) * m3, c, alpha=a)
    # the Riffelhorn crag: lighter ledge blocks along its strata (ref-1, ref-4)
    rl, rs = [], []
    for k in range(15):
        y = 90 + k * 38 + lr.uniform(-16, 16)
        xr = float(np.interp(y, L3[:190], XS[:190])) - 3
        xa = max(v.fx0 - 30, xr - lr.uniform(60, 200))
        th = lr.uniform(4, 10)
        if lr.random() < 0.4:  # c8: fewer, unevenly spaced strata (an even ladder of stripes read as ruled)
            continue
        rl.append([(xa, y + 18), (xr, y), (xr - 6, y + th), (xa + 10, y + 18 + th * 0.8)])
    # c9 (own review: thin pale strips starting mid-slope read as floating scratches): left out (draws kept)
    v.fill(v.mask(rl) * m3, p["riff2"] if mode != "noon" else "#4f5e4e", alpha=0.0)
    v.keyline(pts(L3), p["key"], 1.2, seed=7)
    # night: the Hornli hut and a few climbers' headlamps on the ridge (warm points)
    if mode == "night":
        # c10: the Hornli hut as a lit building (window block + lamp glow), headlamps on the ridge above
        v.radial(full, "#e0a45a", 797, 541, 2, 22, alpha=0.4)
        v.fill(v.mask([[(790, 545), (790, 538), (797, 534), (804, 538), (804, 545)]]), "#1a2246")
        v.fill(v.mask([[(792.5, 543.5), (795.5, 543.5), (795.5, 540), (792.5, 540)], [(798.5, 543.5), (801.5, 543.5), (801.5, 540), (798.5, 540)]]), "#ffcf7a")
        v.dots([(784, 514), (777, 494), (769, 474)], "#ffd890", 1.2)
    # --- the lake -------------------------------------------------------------------
    yw = int(round((WY - v.fy0) * v.s))
    rows = np.arange(yw, v.H)
    src = np.clip(2 * yw - rows, 0, v.H - 1)
    refl = v.img[src].copy()
    t = np.clip((v.rows_fy[rows] - WY) / (900 - WY), 0, 1)[:, None, None]
    water = wb.hexc(p["water0"]) * (1 - t) + wb.hexc(p["water1"]) * t
    k = p["refl"] * (1 - 0.55 * t)
    v.img[yw:] = refl * k + water * (1 - k)
    v.keyline([(0, WY), (1600, WY)], p["key"], 1.0, seed=8)
    lrng = np.random.default_rng(41)
    rip = []
    for j in range(18):
        y = WY + 6 + (j / 18) ** 1.5 * (870 - WY)
        x0 = lrng.uniform(v.fx0, v.fx0 + fw - 200)
        rip.append([(x0, y), (x0 + lrng.uniform(60, 200), y)])
    v.keyline(rip, p["water0"] if mode != "night" else "#5a6fa6", 0.8, var=0.5, seed=100, many=True, alpha=0.55)
    if mode == "night":  # c11: the moon's path on the lake as one continuous column (dashes read as a ladder)
        wb.moon_column(v, v.fx0 + fw * 0.80, WY + 3, 866, 5, 90, "#e2dbb0", seed=210, alpha=0.5, core="#f2ecc8", fine=True)
    # --- foreground: bank with cotton grass (Eriophorum, ref-2) -------------------------
    bank = [(v.fx0 - 10, 900), (v.fx0 - 10, 872)] + [(x, 868 + 5 * math.sin(x / 60.0) + 3 * math.sin(x / 19.0)) for x in np.arange(v.fx0, v.fx0 + fw + 20, 10)] + [(v.fx0 + fw + 20, 900)]
    v.fill(v.mask([bank]), p["bank"])
    v.keyline(bank[1:-1], p["key"], 1.3, seed=50)
    grng = np.random.default_rng(61)
    stems, heads, blades = [], [], []
    # c9 (own review: eight equal clumps evenly spaced read as a clip-art row): six clumps at uneven gaps,
    # each with its own stem count (a lone pair up to a dense tussock)
    clumps = [(v.fx0 + fw * f, n) for f, n in ((0.025, 9), (0.075, 3), (0.215, 12), (0.33, 2), (0.79, 7), (0.955, 10))]
    for ccx, nst in clumps:
        for _ in range(nst):
            cx = ccx + grng.uniform(-22, 22)
            base = 868 + 5 * math.sin(cx / 60.0) + 6
            Lh = grng.uniform(26, 64)
            lean = grng.uniform(-8, 8)
            stems.append([(cx, base), (cx + lean * 0.4, base - Lh * 0.5), (cx + lean, base - Lh)])
            hx, hy = cx + lean, base - Lh - 4
            r = grng.uniform(3.6, 5.2)
            heads += [(hx, hy, r, r * 0.95), (hx - r * 0.5, hy + r * 0.35, r * 0.75, r * 0.7), (hx + r * 0.55, hy + r * 0.3, r * 0.7, r * 0.7)]
        for _ in range(8):
            cx = ccx + grng.uniform(-26, 26)
            base = 868 + 5 * math.sin(cx / 60.0) + 6
            a = grng.uniform(-0.5, 0.5)
            Lb = grng.uniform(18, 36)
            blades.append([(cx, base), (cx + math.sin(a) * Lb * 0.6, base - Lb * 0.6), (cx + math.sin(a) * Lb * 1.3, base - Lb)])
    v.keyline(blades, p["stem"], 1.4, var=0.4, seed=510, many=True)
    v.keyline(stems, p["stem"], 0.9, var=0.3, seed=500, many=True)
    v.fill(v.ellipse_mask(heads), p["tuft"])
    v.paper(0.010 if mode != "night" else 0.007)


def main():
    out = os.environ.get("WB_OUT", wb.NIGHT)
    t0 = time.time()
    for mode, name in [("noon", "matterhorn-h12.00-app.png"), ("night", "matterhorn-h21.00-app.png")]:
        v = wb.app_view()
        draw(v, mode)
        print(v.save(os.path.join(out, name)), round(time.time() - t0, 1))
    v = wb.wall_view(116, 150, 1200, ss=2)
    draw(v, "dawn")
    print(v.save(os.path.join(out, "wallpaper", "matterhorn.png")), round(time.time() - t0, 1))


if __name__ == "__main__":
    main()
