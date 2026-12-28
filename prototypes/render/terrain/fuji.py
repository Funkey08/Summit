"""Mt. Fuji from Lake Kawaguchi (Oishi Park, north shore): the terrain FLAGSHIP, rebuilt on tlib to STYLE.md (c3).

Land and viewpoint from last evening's fuji.py (now fuji_eve.py: DEM cast, late-spring snow, squeezed foothills,
fitted lake mirror). New on the library (STYLE.md sec. 12 order):
- framing unchanged (summit at ~0.60 of the width from the app route: the trail json stays valid);
- one smooth sky gradient, the lake's ripple strokes off (they read as a ladder), tlib waterline + glints;
- a cloud belt lying on the lower flank (under the 5th station), drifting (STYLE 11 scalloped lobes);
- the flat green skirt broken into broadleaf stands with gullies and clearings (no evergreens by the lake);
- the far shore (Kodachi / Funatsu): rice/tea patchwork, the onsen town as ONE calm band of joined facades
  (kit.town_band, east = left) and a village of Japanese irimoya houses grown on tiers among maples (settle.grow);
- near left headland: Chureito-style five-storey pagoda (kit.pagoda, the one landmark) and a torii among cherry;
- near right: a lakeside row of Japanese houses grown on the bank with maple + cherry behind, walkers on the
  promenade; rowing boats and a white swan pedal boat on the lake; black kites over the lake;
- designed night (house indigo moonlit, place tint from palettes.night_look, moon right of the cone, 70 % lit
  windows + glows + streaks, a file of headlamps on the Yoshida trail: the summit push starts at night);
- dawn h06.00 (the summit push ends at sunrise): alpenglow cone, valley in the earth's shadow.
Motion marked with tlib.motion (cloud belt drift, kites cross, boats bob, walkers cross, water shimmer, smoke,
headlamps blink, windows twinkle, stars twinkle).

Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \
     --with scipy --with tifffile --with imagecodecs --with pyproj python fuji.py [app] [wall] [dawn]
"""
import json
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuji_eve as FE  # noqa: E402  (land rules and last evening's styles; module code only defines styles)
import terrain as T  # noqa: E402
from tlib import forests, grain, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402

PEAK = "fuji"
CULTURE = "japanese"
SUN = "left"                     # noon sun az 120 (ESE) with the view looking 186 (S): light from the frame's left
FRAME = dict(fov=28.0, exag=1.3, summit_x=0.62, summit_y=0.20)
LAND = dict(FE.LAND)

SKY_DAY = [(250, 238, 212), (190, 220, 236), (110, 166, 222), (62, 118, 196)]
DAY = dict(FE.DAY, sky_grad=SKY_DAY, sky_stops=[0, 0.10, 0.42, 1], ripple_every=10 ** 7, tod="noon")
LOOK = P.night_look(PEAK, tint="teal")
NIGHT = dict(P.tint_style(FE.NIGHT, LOOK), moon_xy=(0.86, 0.13), ripple_every=10 ** 7, tod="night")
DAWN = dict(FE.DAWN, sky_grad=[(255, 214, 160), (244, 184, 164), (176, 150, 188), (96, 108, 166)],
            sky_stops=[0, 0.12, 0.45, 1], ripple_every=10 ** 7, tod="dawn")
SHADE_DAWN = (74, 66, 112)


def _ramps(tod):
    R = dict(P.RAMPS["noon" if tod == "noon" else tod])
    if tod == "dawn":                                  # valley still in the earth's shadow at sunrise
        R = {k: [P.mix(c, SHADE_DAWN, 0.38) for c in v] for k, v in R.items()}
    return R


def _inks(culture, tod):
    ink = P.culture_inks(culture, tod)
    if tod == "dawn":
        ink = {k: ([P.mix(c, SHADE_DAWN, 0.28) for c in v] if isinstance(v, list) else P.mix(v, SHADE_DAWN, 0.28))
               for k, v in ink.items()}
    return ink


def far_shore(img, lab, R, tod, s, seed=5):
    """Kodachi / Funatsu shore band (between the lake and the forest skirt): field patchwork in perspective rows,
    calm and one value step off the band's green; returns the shore line (canvas y per x)."""
    W, H = img.size
    wat = lab == T.WATER_L
    shore = water.shore_rows(wat).astype(float)
    ok = shore > 0
    xs = np.arange(W)
    if ok.sum() < 10:
        return None
    from scipy.ndimage import uniform_filter1d
    line = uniform_filter1d(np.interp(xs, xs[ok], shore[ok]), int(40 * s))
    labi = lab.astype(np.int32)
    mat = np.where((labi >= 1) & (labi < T.SKY0) & ~wat, (labi - 1) // (3 * T.NH), -1)
    land = (mat == T.FOREST) | (mat == T.GRASS)
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    g = R["paddy"]
    fields = [tuple(c) for c in (R["_dem_grass"][1], R["_dem_grass"][2], R["_dem_forest"][2])]   # the land's own inks
    y = float(np.median(line)) - 26 * s
    while y < np.median(line) - 4 * s:
        hrow = (3 + 3 * (y - (np.median(line) - 26 * s)) / (22 * s)) * s
        x = rng.uniform(0, 30 * s)
        while x < W:
            w = rng.uniform(30, 80) * s
            xa, xb = int(x), int(min(W - 1, x + w))
            ya, yb = int(y), int(min(H - 1, y + hrow))
            if rng.random() < 0.55 and yb < line[xa] - 2 * s and land[ya:yb + 1, xa:xb + 1].all():
                dr.rectangle([x, y, x + w - 2 * s, y + hrow - 1 * s], fill=fields[int(rng.integers(len(fields)))])
            x += w
        y += hrow
    return line


def skirt_stands(img, lab, R, tod, s, line):
    """The flat forest skirt band (last evening's 'flat green slab'): broadleaf stands with lit tops and gullies
    along the lower skirt, clamped to the band above the fields (middle band: stands only)."""
    W, H = img.size
    if line is None:
        return
    base = lambda x: float(line[int(np.clip(x, 0, W - 1))]) - 26 * s          # noqa: E731
    # tongues of forest reaching up the skirt (spurs) with bays between, never a level hedge
    top = lambda x: base(x) - (34 + 22 * np.sin(x / W * 7.0 + 0.6) + 12 * np.sin(x / W * 19.0 + 2.0)  # noqa: E731
                               + 6 * np.sin(x / W * 41.0)) * s
    haze = (170, 196, 206) if tod == "noon" else ((150, 140, 176) if tod == "dawn" else (40, 50, 90))
    ramp = [tuple(c) for c in R["_dem_forest"]]          # the skirt's own DEM forest inks (no new inks)
    forests.stand(img, 0, W, top, base, "broadleaf", ramp, sun=SUN, tree_h=11 if tod != "night" else 18, seed=17,
                  clearings=0.25 if tod != "night" else 0.35, gullies=5)


def headland(W, H):
    """Near-left headland (Arakurayama licence): crest canvas y per canvas x."""
    xs = np.linspace(-0.02, 0.40, 48)
    t = (xs + 0.02) / 0.42
    y = 0.985 - 0.115 * np.sin(np.pi * np.clip(t * 1.05, 0, 1)) ** 0.6 + 0.006 * np.sin(t * 11)
    return lambda x: float(np.interp(x / W, xs, y)) * H, xs, y


def bank_right(W, H):
    xs = np.linspace(0.62, 1.04, 40)
    t = (xs - 0.62) / 0.42
    y = 0.975 - 0.05 * np.sin(np.pi * np.clip(t * 0.9 + 0.05, 0, 1)) ** 0.5 + 0.004 * np.sin(t * 13)
    return lambda x: float(np.interp(x / W, xs, y)) * H, xs, y


def route_pts(W, H, t0=0.45, t1=0.98, n=9):
    """Points of the app route (fuji-trail.json, app 1280x820) in canvas px, t0..t1, for headlamps."""
    p = os.path.join(T.OUT, f"{PEAK}-trail.json")
    if not os.path.exists(p):
        return []
    pts = np.array(json.load(open(p))["points"], float)
    sel = pts[(pts[:, 2] >= t0) & (pts[:, 2] <= t1)]
    if not len(sel):
        return []
    idx = np.linspace(0, len(sel) - 1, n).astype(int)
    return [(sel[i, 0] / 1280 * W, sel[i, 1] / 820 * H) for i in idx]


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"
    R = _ramps(tod)
    R["_dem_forest"], R["_dem_grass"] = style["pal"]["forest"], style["pal"]["grass"]
    inks = _inks(CULTURE, tod)
    if tod == "noon":
        cherry = [(196, 110, 140), (240, 170, 190), (254, 214, 224)]
        maple = R["forest_maple"]
    elif tod == "dawn":
        cherry = [P.mix(c, SHADE_DAWN, 0.3) for c in [(196, 110, 140), (240, 170, 190), (254, 214, 224)]]
        maple = R["forest_maple"]
    else:
        cherry = [(58, 50, 96), (92, 84, 142), (132, 124, 184)]
        maple = [(40, 30, 66), (62, 42, 86), (86, 60, 110)]

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        wat = lab == T.WATER_L
        line = far_shore(img, lab, R, tod, s)
        skirt_stands(img, lab, R, tod, s, line)
        # --- cloud belt on the lower flank, under the 5th station (drift)
        sy_ = sc.hy - sc.summit_ang * sc.ppy
        if line is not None:
            yb = sy_ + (np.median(line) - sy_) * 0.60
            lay = mo.layer(img)
            ci = R["cloud"] if not nt else [(70, 74, 128), (98, 102, 156), (134, 138, 190)]
            near = np.zeros((H, W), bool)
            near[int(np.median(line) - 30 * s):] = True
            sky.cloud_belt(lay, 0.46 * W, 1.10 * W, yb, 30, ci, sun=SUN, seed=6, lobe=24, near=near)
            img = mo.mark("cloud-belt", lay, img, dict(kind="drift", period_s=150, path=dict(dx=0.04)), depth="hero")
        lit = []
        dr = ImageDraw.Draw(img)
        if line is not None:
            ground = lambda x: float(line[int(np.clip(x, 0, W - 1))]) - 3 * s    # noqa: E731
            haze = (170, 196, 206) if tod == "noon" else ((150, 140, 176) if tod == "dawn" else (40, 50, 90))
            far_inks = {k: ([P.mix(c, haze, 0.35) for c in v] if isinstance(v, list) and not nt else v)
                        for k, v in _inks("japanese", tod).items()}
            if not nt:
                far_inks["wall"] = [P.mix(c, haze, 0.45) for c in P.ramp("#c8bca8", 3, 0.10, 0.06)]
            # onsen town (east = left): one calm band of joined facades, hotels 4-8 storeys
            lit += kit.town_band(img, 0.04 * W, 0.20 * W, ground, 12 * s, far_inks, sun=SUN, night=nt,
                                 lit=0.7 if not nt else 0.4, seed=8, blocks=(10, 24))
            # Kodachi village: irimoya houses grown on tiers among (spring-green) broadleaf trees
            green = [tuple(c) for c in R["_dem_forest"]]
            lit += settle.grow(img, ground, 0.30, 0.47, CULTURE, far_inks, house_w=10, sun=SUN, seed=9, tiers=2,
                               clusters=2, tree=("broadleaf", green), night=nt, lit=0.7)
            lit += settle.grow(img, ground, 0.86, 0.97, CULTURE, far_inks, house_w=9, sun=SUN, seed=10, tiers=2,
                               clusters=1, tree=("cherry", cherry), night=nt, lit=0.7)
        # --- kites over the lake (cross)
        if not nt:
            lay = mo.layer(img)
            for (bx, by, sp) in [(0.20, 0.40, 15), (0.245, 0.37, 12)]:
                life.bird(lay, bx * W, by * H, sp * s, (52, 44, 50, 255))
            img = mo.mark("kites", lay, img, dict(kind="cross", period_s=30, path=[[0.10, 0.42], [0.42, 0.34]]),
                          depth="sky")
        # --- water: broken waterline, glints by day / streaks by night (shimmer)
        lay = mo.layer(img)
        wl = R["water_lake"]
        water.waterline(lay, wat, wl[2], wl[0], seed=3, calm=0.5)
        if not nt:
            water.glints(lay, wat, 0.40 * W, (252, 252, 240), n=16, spread=0.06, seed=5, depth=(0.35, 1.0))
        img = mo.mark("water-shimmer", lay, img, dict(kind="shimmer", period_s=5), depth="water")
        # --- boats on the lake: two rowing boats, one white swan pedal boat (bob)
        rows = np.nonzero(wat.mean(axis=1) > 0.6)[0]
        if len(rows):
            y0w, y1w = rows.min(), rows.max()
            lay = mo.layer(img)
            hull = (120, 70, 54, 255) if not nt else (34, 30, 60, 255)
            ins = (196, 150, 100, 255) if not nt else (60, 52, 86, 255)
            for (bx, t, w) in [(0.47, 0.30, 26), (0.53, 0.42, 20)]:
                life.rowboat(lay, bx * W, y0w + (y1w - y0w) * t, w * s, hull, ins)
                if not nt:
                    life.person(lay, bx * W, y0w + (y1w - y0w) * t - w * s * 0.2, 9 * s, (40, 80, 150, 255),
                                skin=(214, 170, 140, 255), legs=(50, 46, 60, 255))
            # swan pedal boat: white body, curved neck, orange beak
            sx, syw = 0.28 * W, y0w + (y1w - y0w) * 0.55
            ld = ImageDraw.Draw(lay)
            wb = (246, 244, 238, 255) if not nt else (110, 112, 160, 255)
            ws = (200, 204, 214, 255) if not nt else (74, 76, 120, 255)
            ld.polygon([(sx - 14 * s, syw), (sx + 12 * s, syw), (sx + 16 * s, syw - 7 * s), (sx - 10 * s, syw - 9 * s)], fill=wb)
            ld.rectangle([sx - 6 * s, syw - 13 * s, sx + 6 * s, syw - 8 * s], fill=ws)
            ld.rectangle([sx + 11 * s, syw - 20 * s, sx + 14 * s, syw - 6 * s], fill=wb)
            ld.rectangle([sx + 12 * s, syw - 22 * s, sx + 18 * s, syw - 18 * s], fill=wb)
            ld.rectangle([sx + 18 * s, syw - 21 * s, sx + 21 * s, syw - 19 * s],
                         fill=(236, 132, 40, 255) if not nt else (120, 80, 70, 255))
            ld.rectangle([sx - 13 * s, syw, sx + 13 * s, syw + 2 * s], fill=tuple(int(c * 0.6) for c in wl[0]) + (255,))
            img = mo.mark("boats", lay, img, dict(kind="bob", period_s=4, amp_px=1), depth="water")
        # --- near left headland: cherry, the pagoda (landmark), a torii
        top, kx, ky = headland(W, H)
        dr = ImageDraw.Draw(img)
        body = R["forest_broadleaf"][0] if tod != "noon" else P.mix(R["meadow_alpine"][0], R["forest_broadleaf"][0], 0.5)
        dr.polygon([(-0.02 * W, H + 4)] + [(a * W, b * H) for a, b in zip(kx, ky)] + [(0.40 * W, H + 4)], fill=body)
        lb = [(a * W, b * H) for a, b in zip(kx, ky) if a < 0.17]
        if len(lb) > 2 and tod == "noon":
            dr.polygon(lb + [(p[0], p[1] + 18 * s) for p in lb[::-1]], fill=R["meadow_alpine"][0])
        rng = np.random.default_rng(3)
        for x, h in [(0.035, 70), (0.075, 58), (0.215, 64), (0.255, 50), (0.30, 44)]:
            forests.tree(dr, x * W, top(x * W) + 10 * s, h * s, "cherry", cherry, sun=SUN, rng=rng, s=s)
        pag_inks = dict(_inks("japanese", tod), roof=[(46, 42, 52), (70, 66, 80), (104, 100, 112)] if not nt
                        else [(16, 14, 34), (28, 26, 50), (44, 42, 72)],
                        accent=(206, 62, 40) if tod == "noon" else ((184, 70, 66) if tod == "dawn" else (104, 44, 70)))
        px_ = 0.14 * W
        lit += kit.pagoda(img, px_, top(px_) + 4 * s, 58 * s, 5, pag_inks, sun=SUN, night=nt)
        kit.torii(img, 0.255 * W, top(0.255 * W) + 6 * s, 30 * s, pag_inks, sun=SUN)
        for x, h in [(0.105, 40), (0.18, 46)]:
            forests.tree(dr, x * W, top(x * W) + 14 * s, h * s, "cherry", cherry, sun=SUN, rng=rng, s=s)
        # --- near right bank: lakeside houses grown on the bank, maples + cherry behind, walkers
        rt, rx, ry = bank_right(W, H)
        dr = ImageDraw.Draw(img)
        dr.polygon([(0.62 * W, H + 4)] + [(a * W, b * H) for a, b in zip(rx, ry)] + [(1.04 * W, H + 4)], fill=body)
        houses = []
        near_inks = dict(inks)
        if not nt:                                     # lakeside ryokan: weathered cedar-board walls, not white boxes
            near_inks["wall"] = P.ramp("#a88a68", 3, 0.12, 0.08) if tod == "noon" else \
                [P.mix(c, SHADE_DAWN, 0.28) for c in P.ramp("#a88a68", 3, 0.12, 0.08)]
        lit += settle.grow(img, rt, 0.74, 0.99, CULTURE, near_inks, house_w=50, sun=SUN, seed=12, tiers=2, clusters=1,
                           tree=("cherry", cherry), night=nt, lit=0.72, inset=12, tier_rise=12, houses_out=houses,
                           density=0.7)
        for x, h in [(0.665, 52), (0.70, 40)]:
            forests.tree(dr, x * W, rt(x * W) + 8 * s, h * s, "cherry", cherry, sun=SUN, rng=rng, s=s)
        lay = mo.layer(img)
        if not nt:
            for (x, coat, f_) in [(0.635, (200, 60, 40, 255), 1), (0.65, (240, 200, 60, 255), -1)]:
                life.person(lay, x * W, rt(x * W) + 6 * s, 13 * s, coat, skin=(214, 170, 140, 255),
                            legs=(50, 46, 60, 255), face=f_)
            img = mo.mark("walkers", lay, img, dict(kind="cross", period_s=60, path=[[0.63, 0.95], [0.70, 0.94]]),
                          depth="foreground")
        else:
            for (hx, hb, hw) in houses[::3]:
                night.lamp(img, hx - hw * 0.8, hb + 2 * s, 18 * s)
        # chimney / bath-house smoke from two houses (smoke)
        lay = mo.layer(img)
        for (hx, hb, hw) in houses[:4:2]:
            life.smoke(lay, hx + hw * 0.2, hb - hw * 0.9, 30 * s, (236, 236, 236) if not nt else (90, 92, 140), seed=int(hx))
        img = mo.mark("smoke", lay, img, dict(kind="smoke", period_s=8), depth="foreground")
        if nt:
            lay = mo.layer(img)
            water.streaks(lay, wat, [((a + c) / 2, d) for a, b, c, d in lit[::4]], night.WINDOW, length=0.35)
            img = mo.mark("window-streaks", lay, img, dict(kind="shimmer", period_s=4), depth="water")
            lay = mo.layer(img)
            night.glows(lay, lit, glow=(72, 62, 96, 170))
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=7, rate=0.05), depth="foreground")
            lay = mo.layer(img)
            night.headlamps(lay, route_pts(W, H))
            img = mo.mark("headlamps", lay, img, dict(kind="blink", period_s=3), depth="hero")
            lay = mo.layer(img)
            img = mo.mark("stars", lay, img, dict(kind="twinkle", period_s=6, rate=0.15), depth="sky")
        # --- calm foot: the near bank strip
        img = T.shore_bank(img, style["bank"], 0.988, seed=7, tufts=False)
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall", "dawn"]
    if "app" in which:
        sc.cast(2560, 1640)
        shots = [("h12.00", DAY), ("h21.00", NIGHT)] + ([("h06.00", DAWN)] if "dawn" in which else [])
        if os.environ.get("FUJI_SHOTS"):               # iteration aid: FUJI_SHOTS=h12.00
            shots = [sh for sh in shots if sh[0] in os.environ["FUJI_SHOTS"].split(",")]
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
            print(f"{hour} {time.time() - t0:.0f}s", flush=True)
    if "wall" in which:
        sc.summit_y = 0.21
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
