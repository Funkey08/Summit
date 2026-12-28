"""Matterhorn from the Riffelsee, details drawn FROM PHOTOGRAPHS (t-details-b): a copy of matterhorn_ref.py whose
plants, rocks, buildings and ground come from tlib/detail_b.py (larch with drooping tiers, Arolla pine clump
crowns, faceted lichen boulders seated in turf, tufts/alpenrose growing with nearness, Valais chalets of dark larch
logs on white masonry under grey gneiss slab roofs). The land, skyline, motion marks and night are matterhorn_ref's.

(matterhorn_ref.py's notes follow.)
Matterhorn from the Riffelsee: the TERRAIN SET REFERENCE MOUNTAIN, rebuilt on tlib (STYLE.md sec. 13).

Land and viewpoint from last evening's matterhorn.py (DEM cast, NearFlat Riffelhorn wrap, August snow, tarn
mirror); new on the library: framing (summit at ~60 % of the width), house ramps by name, a Riffelalp hamlet of
Valais chalets + Stadel granaries grown on tiers on the shore knoll (kit 'alpine': stone ground floor, larch-wood
storeys, deep-eaved gables, lit/shade faces from the south-east sun), larch/Arolla pine stands behind each tier,
the white Riffelalp chapel (landmark), the red Gornergrat cog train, walkers on the shore path, black-nosed
Valais sheep, alpine choughs, cottongrass and polished boulders on the near bank, a designed night (lit windows
60-80 %, glows, lamps, streaks in the tarn) and motion marks (banner cloud, train, water, smoke, flag, birds,
stars, windows).

Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \
     --with scipy --with tifffile --with imagecodecs --with pyproj python matterhorn_ref.py [app] [wall] [dawn]
"""
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matterhorn as MH  # noqa: E402  (land rules, NearFlat, cottongrass; its module code only defines styles)
import motifs as M  # noqa: E402
import terrain as T  # noqa: E402
from tlib import forests, grain, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402
from tlib import detail_b as D  # noqa: E402

INDIGO = (40, 40, 92)


def b_inks(tod):
    """Photo inks (Zmutt/Findeln chalets, Riffelsee boulders, larch/Arolla) per time of day: 3 tones each."""
    base = dict(
        wall=[(176, 170, 160), (222, 216, 204), (246, 242, 232)],      # white masonry (shade, mid, lit)
        wood=[(52, 36, 30), (84, 56, 40), (122, 82, 54)],              # sun-burnt larch logs
        roof=[(78, 78, 86), (118, 116, 120), (160, 158, 158)],         # grey gneiss slabs
        frame=(238, 234, 224), opening=(34, 30, 36),
        larch=[(70, 104, 56), (118, 150, 72), (172, 190, 96)],         # light yellow-green summer larch
        arolla=[(28, 50, 46), (46, 76, 60), (82, 110, 74)],            # dense blue-dark Arolla
        trunk=(76, 56, 44),
        boulder=[(92, 96, 100), (138, 140, 136), (186, 184, 172)],     # polished gneiss
        serp=[(48, 58, 56), (78, 90, 82), (120, 128, 112)],            # serpentinite (green-black)
        lichen=(168, 176, 132), seat=(44, 56, 40),
        turf=[(70, 92, 48), (104, 128, 60), (150, 168, 82)],
        shrub=[(40, 60, 42), (62, 88, 56), (96, 120, 70)],
        flowers=[(236, 196, 48), (206, 64, 92), (96, 110, 210)],
    )
    if tod == "noon":
        return base
    if tod == "night":                                   # designed night: few inks, moonlit lit tones (check.py ink cap)
        moon = [(60, 62, 110), (96, 98, 150), (140, 142, 196)]
        wood = [(22, 22, 46), (36, 34, 66), (58, 56, 98)]
        green = [tuple(c) for c in P.RAMPS["night"]["forest_larch"]]
        tree = [green[0], green[1], green[1]]            # night trees: 2-tone silhouettes (no lit sliver)
        return dict(wall=moon, roof=moon, boulder=moon, serp=moon, wood=wood, frame=moon[2], opening=(18, 18, 36),
                    larch=tree, arolla=tree, turf=green, shrub=green, trunk=wood[0], lichen=moon[1], seat=wood[0],
                    flowers=[])
    if tod == "dawn":
        k, tgt = 0.35, (70, 68, 112)
    else:
        k, tgt = 0.72, INDIGO
    out = {}
    for kk, v in base.items():
        if isinstance(v, list):
            out[kk] = [P.mix(c, tgt, k) for c in v]
        else:
            out[kk] = P.mix(v, tgt, k)
    return out

PEAK = "matterhorn"
CULTURE = "alpine"
SUN = "left"                     # noon sun az 140 (SE) with the view looking 267 (W): light from the frame's left
FRAME = dict(fov=42.0, exag=1.0, summit_x=0.60, summit_y=0.27, dmax_km=40, d0=4.0)
LAND = dict(MH.LAND)
# the Riffelhorn wall pressed lower than last evening (k 0.5 -> 0.32) so it stays out of the title box with the
# summit moved to 60 % of the width (the left edge now shows more of it)
NEAR = dict(k=0.32, d1=1200.0, d2=3000.0)
MATS = dict(snow="snow", rock="rock_gneiss", forest="forest_spruce", grass="meadow_alpine")


def _pal(tod):
    p = P.style_pal(tod, **MATS)
    return p


DAY = dict(MH.DAY, pal=dict(_pal("noon"), snow=[(168, 186, 222), (228, 236, 246), (254, 252, 244)]),
           sky_grad=[(246, 238, 214), (196, 220, 234), (120, 172, 222), (72, 124, 196)], sky_stops=[0, 0.12, 0.45, 1],
           water=P.RAMPS["noon"]["water_lake"][1], bank=P.RAMPS["noon"]["forest_spruce"][0],
           tuft=P.RAMPS["noon"]["meadow_alpine"][0], tod="noon", ripple_every=150)
NIGHT = dict(MH.NIGHT, tod="night", moon_xy=(0.86, 0.14))
DAWN = dict(MH.DAWN, tod="dawn", bank=(30, 40, 44), tuft=(48, 64, 58),
            pal=dict(MH.DAWN["pal"],
                     # the valley is still in the earth's shadow at alpenglow: greens pulled toward the violet shade
                     forest=[P.mix(c, (62, 60, 104), 0.45) for c in P.RAMPS["dawn"]["forest_spruce"]],
                     grass=[P.mix(c, (70, 68, 112), 0.40) for c in P.RAMPS["dawn"]["meadow_alpine"]]))
SHADE_DAWN = (70, 68, 112)


KX0 = 0.54


def knoll_line(W, H):
    """The shore knoll's crest (canvas y per canvas x) at right: Riffelalp's meadow brought up as a poster bank."""
    xs = np.linspace(KX0, 1.06, 64)
    t = (xs - KX0) / (1.06 - KX0)
    y = 0.965 - 0.17 * np.sin(np.pi * np.clip(t * 1.1, 0, 1)) ** 0.55 + 0.010 * np.sin(t * 9.0)
    return lambda x: float(np.interp(x / W, xs, y)) * H, xs, y


def boulder(img, x, yb, w, ramp, sun="left", seed=1):
    """A glacier-polished boulder: flat-ish top, lit face toward the sun, shade face, seated (STYLE 5.2)."""
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    h = w * rng.uniform(0.45, 0.65)
    k = rng.uniform(0.35, 0.6)
    pts = [(x - w / 2, yb), (x - w * 0.42, yb - h * 0.7), (x - w * 0.1, yb - h), (x + w * 0.3, yb - h * 0.9),
           (x + w / 2, yb - h * 0.3), (x + w * 0.45, yb)]
    dr.polygon(pts, fill=ramp[1])
    if sun == "left":
        dr.polygon([(x - w / 2, yb), (x - w * 0.42, yb - h * 0.7), (x - w * 0.1, yb - h), (x - w * k * 0.2, yb - h * 0.3),
                    (x - w * 0.15, yb)], fill=ramp[2])
    dr.polygon([(x + w * 0.3, yb - h * 0.9), (x + w / 2, yb - h * 0.3), (x + w * 0.45, yb), (x + w * 0.2, yb)], fill=ramp[0])


def turf_life(img, lab, R, tod, s, seed=31):
    """The shore turf at left (the weakest region in c1: flat green slabs): glacier boulders in clusters of 2-5 and
    patches of yellow Geum / blue gentian on the DEM's own grass, sized by depth (STYLE 4.2: middle band = clusters,
    near = single stones), never on rock or water. Drawn after the print so they belong to the land's inks."""
    from scipy import ndimage as ndi
    H, W = lab.shape
    g0 = 1 + (T.GRASS * 3) * T.NH
    grass = (lab >= g0) & (lab < g0 + 3 * T.NH)
    grass = ndi.binary_erosion(grass, iterations=int(6 * s))
    grass[:, int(0.52 * W):] = False
    grass[: int(0.62 * H)] = False
    rng = np.random.default_rng(seed)
    ys, xs = np.nonzero(grass)
    if not len(ys):
        return img
    dr = ImageDraw.Draw(img)
    rk = R["rock_granite"]
    # the Riffelsee walkers' path winding across the turf (brief 6: meadows with paths): a pale lane ribbon
    # tapering with depth (4 -> 2 app px), drawn into a mask and kept only on the turf so it never crosses rock
    from PIL import Image as _I
    pm = _I.new("L", (W, H), 0)
    pd = ImageDraw.Draw(pm)
    t = np.linspace(0, 1, 60)
    px_ = (0.02 + 0.47 * t + 0.035 * np.sin(t * np.pi * 3.2)) * W
    py_ = (0.80 - 0.15 * t ** 0.8 + 0.012 * np.sin(t * np.pi * 5)) * H
    for i in range(len(t) - 1):
        wd = max(2 * s, (4.2 - 2.4 * t[i]) * s)
        pd.line([(px_[i], py_[i]), (px_[i + 1], py_[i + 1])], fill=255, width=int(round(wd)))
    turf = (lab >= g0) & (lab < g0 + 3 * T.NH)
    pmask = (np.asarray(pm) > 0) & turf
    if pmask.any():
        a = np.array(img.convert("RGB"))
        lane = R["lane"][1] if tod != "night" else P.mix(R["lane"][0], (40, 40, 92), 0.5)
        a[pmask] = lane
        img = _I.fromarray(a)
        dr = ImageDraw.Draw(img)
    B = b_inks(tod)
    dr = ImageDraw.Draw(img)
    # turf as 2-3 tone bands along the slope (fault a: tuft patches read as hairy squares), then fewer, larger
    # tussock clumps on top
    turf_all = (lab >= g0) & (lab < g0 + 3 * T.NH)
    a_ = np.array(img.convert("RGB"))
    yy, xx = np.mgrid[0:H, 0:W]
    ph = (yy + (14 * np.sin(xx / W * 5.0) + 8 * np.sin(xx / W * 13.0 + 1.0)) * s) / ((10 + 26 * np.clip((yy / H - 0.6) / 0.35, 0, 1)) * s)
    bnd = np.floor(ph).astype(int) % 3
    bm = turf_all & (yy > 0.62 * H) & ~pmask
    for b_, (tgt, k) in enumerate([(B["turf"][0], 0.0), (B["turf"][0], 0.22), (B["turf"][2], 0.18)]):
        m = bm & (bnd == b_)
        if k > 0 and m.any():
            a_[m] = (a_[m] * (1 - k) + np.array(tgt[:3]) * k).astype(np.uint8)
    img = _I.fromarray(a_)
    dr = ImageDraw.Draw(img)
    tm = ndi.binary_erosion(turf_all, iterations=int(2 * s))
    tm[: int(0.63 * H)] = False
    if pmask.any():                                       # keep the walkers' path clear of tufts
        tm &= ~ndi.binary_dilation(pmask, iterations=int(4 * s))
    D.turf_texture(img, tm, B["turf"], 0.60 * H, H, seed=seed, density=0.16 if tod != "night" else 0.14, clumps=True,
                   flowers=B["flowers"] or None, shrubs=B["shrub"], sun=SUN)
    dr = ImageDraw.Draw(img)
    for ci in rng.choice(len(ys), size=min(6, len(ys)), replace=False):
        cy, cx = ys[ci], xs[ci]
        depth = (cy / H - 0.62) / 0.3                    # 0 far .. 1 near
        n = int(rng.integers(2, 5))
        for _ in range(n):
            x = cx + rng.normal(0, 12 * s)
            y = cy + rng.normal(0, 2.5 * s)
            if not (0 <= int(y) < H and 0 <= int(x) < W) or not grass[int(y), int(x)]:
                continue
            w = s * (10 + 10 * depth) * rng.uniform(0.7, 1.3)
            D.boulder(dr, x, y, w, B["boulder"], SUN, rng=np.random.default_rng(int(x)), s=s, lichen=B["lichen"],
                      seat=B["seat"], grass=B["turf"])
    return img
    if tod in ("noon", "dawn"):
        # flower meadows as soft-edged PATCHES (a tint of the turf, a few 3-px heads inside), never loose confetti
        gr = R["meadow_alpine"]
        flow = [(236, 196, 48), (96, 110, 210)] if tod == "noon" else [(196, 170, 96), (110, 104, 170)]
        for ci in rng.choice(len(ys), size=min(6, len(ys)), replace=False):
            cy, cx = ys[ci], xs[ci]
            col = flow[int(rng.random() < 0.3)]
            tint = P.mix(gr[1], col, 0.35)
            pw = s * rng.uniform(26, 60)
            for _ in range(5):
                ox, oy = rng.normal(0, pw * 0.25), rng.normal(0, pw * 0.05)
                rw, rh = pw * rng.uniform(0.25, 0.45), pw * rng.uniform(0.05, 0.09)
                if grass[int(np.clip(cy + oy, 0, H - 1)), int(np.clip(cx + ox, 0, W - 1))]:
                    dr.ellipse([cx + ox - rw, cy + oy - rh, cx + ox + rw, cy + oy + rh], fill=tint)
            for _ in range(int(rng.integers(3, 7))):
                x = cx + rng.normal(0, pw * 0.22)
                y = cy + rng.normal(0, pw * 0.04)
                if 0 <= int(y) < H and 0 <= int(x) < W and grass[int(y), int(x)]:
                    r = 1.6 * s
                    dr.rectangle([x - r, y - r, x + r, y + r], fill=col)
    return img


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    R = dict(P.RAMPS[tod])
    if tod == "dawn":                                   # foreground in the earth's shadow (STYLE 9/12: designed dawn)
        for k in ("meadow_alpine", "forest_spruce", "forest_larch", "lane"):
            R[k] = [P.mix(c, SHADE_DAWN, 0.40) for c in R[k]]
    inks = P.culture_inks(CULTURE, tod)
    if tod == "dawn":
        inks = {k: ([P.mix(c, SHADE_DAWN, 0.30) for c in v] if isinstance(v, list) else P.mix(v, SHADE_DAWN, 0.30))
                for k, v in inks.items()}

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        wat = lab == T.WATER_L
        img = turf_life(img, lab, R, tod, s)
        # --- sky: banner cloud from the summit, streaming east (frame right) (motion: puff)
        sy_ = sc.hy - sc.summit_ang * sc.ppy
        if not is_night:
            lay = mo.layer(img)
            ci = R["cloud"]
            sky.banner(lay, (sc.summit_x * W + 8 * s, sy_ + 22 * s), 105, 26, ci, toward="right", seed=4)
            img = mo.mark("banner-cloud", lay, img, dict(kind="puff", period_s=14, path=dict(root=[sc.summit_x, sy_ / H])),
                          depth="hero")
            # alpine choughs over the right sky (motion: cross)
            lay = mo.layer(img)
            for (bx, by, sp) in [(0.80, 0.30, 14), (0.835, 0.27, 11), (0.865, 0.315, 9)]:
                life.bird(lay, bx * W, by * H, sp * s, (34, 34, 44, 255))
            img = mo.mark("choughs", lay, img, dict(kind="cross", period_s=24, path=[[0.75, 0.32], [1.05, 0.24]]),
                          depth="sky")
        else:
            lay = mo.layer(img)
            sky.stars(lay, lab >= T.SKY0, 0, (250, 246, 226))       # terrain draws the stars; layer kept for twinkle
            img = mo.mark("stars", lay, img, dict(kind="twinkle", period_s=6, rate=0.15), depth="sky")
        # --- the knoll (right) with the hamlet: NEAR band = dark, high contrast (STYLE 5.1), lit flank toward the sun
        top, kx, ky = knoll_line(W, H)
        B = b_inks(tod)
        dr = ImageDraw.Draw(img)
        body = P.mix(R["meadow_alpine"][0], R["forest_spruce"][0], 0.35)
        pts = [(KX0 * W, H + 4)] + [(a * W, b * H) for a, b in zip(kx, ky)] + [(1.06 * W, H + 4)]
        dr.polygon(pts, fill=body)
        lit_band = [(a * W, b * H) for a, b in zip(kx, ky) if a < 0.83]
        if len(lit_band) > 2:                          # the sun-side (left) upper slope a value lighter
            lb = lit_band + [(p[0], p[1] + 26 * s) for p in lit_band[::-1]]
            dr.polygon(lb, fill=R["meadow_alpine"][0])
        # tone bands along the knoll's slope (fault d: one flat green): lower bands step darker toward the foot
        for (d0, d1, k) in ([(62, 96, 0.18), (120, 170, 0.32)] if not is_night else []):
            band = [(a * W, b * H + (d0 + 5 * np.sin(a * 31)) * s) for a, b in zip(kx, ky)]
            band += [(a * W, b * H + (d1 + 7 * np.sin(a * 19 + 1)) * s) for a, b in zip(kx[::-1], ky[::-1])]
            dr.polygon(band, fill=P.mix(body, R["forest_spruce"][0] if not is_night else (10, 12, 30), k))
        # knoll turf: tufts + alpenrose growing with nearness (photo: Riffelalp meadows), below the crest
        from PIL import Image as _I
        km = _I.new("L", (W, H), 0)
        ImageDraw.Draw(km).polygon([(p[0], p[1] + 40 * s) for p in pts], fill=255)
        kmask = np.asarray(km) > 0
        kmask[int(0.915 * H):] = False                 # the foot stays calm (check.py foot_edge)
        kturf = [P.mix(c, body, 0.45) for c in B["turf"]]
        D.turf_texture(img, kmask, kturf, top(0.8 * W), H, seed=17, density=0.38 if not is_night else 0.0001,
                       flowers=B["flowers"][1:2] or None, shrubs=[P.mix(c, body, 0.3) for c in B["shrub"]], sun=SUN)
        # trees from the photos: a ragged stand of larch (light, drooping tiers) and Arolla (dark clump crowns)
        # behind the hamlet, sized by nearness (lower foot = nearer = taller), one larch in front
        rngT = np.random.default_rng(7)
        dr = ImageDraw.Draw(img)
        tx = np.sort(rngT.uniform(0.64 * W, 1.0 * W, 34))
        for x in tx:
            if rngT.random() < 0.15:
                continue                                # clearings
            yb = top(x) + rngT.uniform(4, 20) * s
            hgt = (44 + 0.08 * (yb - 0.78 * H) / s) * s * rngT.uniform(0.7, 1.25)
            if rngT.random() < 0.55:
                D.larch(dr, x, yb, hgt * 1.15, B["larch"], sun=SUN, rng=rngT, s=s, trunk=B["trunk"])
            else:
                D.arolla(dr, x, yb, hgt * 0.8, B["arolla"], sun=SUN, rng=rngT, s=s, trunk=B["trunk"])
        nz = D.zone_trees(img, sc, lab, B, MATS, sun=SUN, seed=5, tree_line=2350, krumm=2500)
        print(f"    zone trees from the DEM: {nz}")
        # Gornergrat cog train on the far green slope above the tarn (middle band; motion: cross)
        shore = water.shore_rows(wat)
        xa, xb = int(0.74 * W), int(0.99 * W)
        cols = np.arange(xa, xb)
        sh_y = shore[cols].astype(float)
        ok = sh_y > 0
        if ok.sum() > 20:
            from scipy.ndimage import uniform_filter1d
            ty = uniform_filter1d(np.interp(cols, cols[ok], sh_y[ok]), int(60 * s)) - 9 * s
            dr = ImageDraw.Draw(img)
            dr.line(list(zip(cols.astype(float), ty)), fill=R["rock_gneiss"][0] if not is_night else (30, 30, 62),
                    width=int(2 * s))
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            for car in range(2):
                x0 = 0.80 * W + car * 17 * s
                yb_ = float(np.interp(x0 + 8 * s, cols, ty)) - 1 * s
                red = (196, 40, 36, 255) if not is_night else (70, 34, 66, 255)
                ld.rectangle([x0, yb_ - 7 * s, x0 + 16 * s, yb_], fill=red)
                ld.rectangle([x0, yb_ - 7 * s, x0 + 16 * s, yb_ - 5.5 * s], fill=(140, 24, 30, 255) if not is_night else (48, 24, 50, 255))
                for wx in range(3):
                    win = (236, 238, 240, 255) if not is_night else (255, 214, 140, 255)
                    ld.rectangle([x0 + (2 + wx * 4.6) * s, yb_ - 4.8 * s, x0 + (4.6 + wx * 4.6) * s, yb_ - 2.4 * s], fill=win)
            img = mo.mark("gornergrat-train", lay, img, dict(kind="cross", period_s=40,
                                                             path=[[0.74, float(ty[0] / H)], [0.99, float(ty[-1] / H)]]),
                          depth="middle")
        # the hamlet (Zmutt/Findeln photos): Valais chalets on two tiers stepping down the knoll, back tier smaller,
        # gables mostly to the viewer, a few turned; each seated with a dark foot; larch/Arolla grow behind
        houses = []
        lit = []
        rngH = np.random.default_rng(12)
        # the hamlet lane (Riffelalp photo: a pale gravel lane between the rows), drawn under the chalets
        lane_c = R["lane"][1] if not is_night else P.mix(R["lane"][0], INDIGO, 0.55)
        lx = np.linspace(0.70 * W, 0.96 * W, 40)
        ly = [min(top(x) + (52 + 6 * np.sin(x / W * 23.0)) * s, 0.905 * H) for x in lx]
        ImageDraw.Draw(img).line(list(zip(lx, ly)), fill=lane_c, width=int(round(4 * s)), joint="curve")
        for tier, (fx0, fx1, dy, hw0, n) in enumerate([(0.77, 0.95, 46, 32, 5), (0.79, 0.965, 70, 42, 4)]):
            xs_h = np.linspace(fx0, fx1, n) + rngH.uniform(-0.012, 0.012, n)
            for i, fx in enumerate(xs_h):
                hx = fx * W
                hb = top(hx) + (dy + rngH.uniform(-5, 5)) * s
                hw = hw0 * s * rngH.uniform(0.88, 1.12)
                r = D.chalet(img, hx, hb, hw, B, sun=SUN, night=is_night, lit=0.62, rng=rngH,
                             flip=bool(rngH.random() < 0.3), storeys=2 if rngH.random() < 0.7 else 3)
                lit += [(a, b, c, d) for a, b, c, d in r]
                houses.append((hx - hw / 2, hb, hw))
            if tier == 0:                               # a lane along the lower tier's feet
                pass
        # one larch and an Arolla in front of the hamlet (trees mostly behind, one in front: depth)
        dr = ImageDraw.Draw(img)
        D.larch(dr, 0.935 * W, top(0.935 * W) + 62 * s, 58 * s, B["larch"], sun=SUN, s=s, trunk=B["trunk"])
        D.arolla(dr, 0.765 * W, top(0.765 * W) + 78 * s, 34 * s, B["arolla"], sun=SUN, s=s, trunk=B["trunk"])
        # the white Riffelalp chapel: the scene's one landmark, on the knoll's sun-side shoulder
        cx_ = 0.715 * W
        chapel_inks = dict(inks, wall=P.ramp("#f2eee4", 3, 0.12, 0.06) if tod == "noon"
                           else [P.mix(c, SHADE_DAWN, 0.35) for c in P.ramp("#f2eee4", 3, 0.12, 0.06)] if tod == "dawn"
                           else [(60, 62, 110), (96, 98, 150), (140, 142, 196)])
        kit.chapel(img, cx_, top(cx_) + 34 * s, 70 * s, chapel_inks, sun=SUN, night=is_night)
        # a Stadel granary on stone stilts at the hamlet's right edge (Zermatt Hinterdorf; kit.stadel)
        for sx_, sw_ in ((0.945, 34),):
            kit.stadel(img, sx_ * W, top(sx_ * W) + 46 * s, sw_ * s, B, sun=SUN)
        # Swiss flag on a pole by the chapel (motion: flutter); moonlit (dimmed) at night
        lay = mo.layer(img)
        fx = 0.748 * W
        red_f = (210, 36, 40, 255) if not is_night else (110, 40, 70, 255)
        white_f = (250, 250, 250, 255) if not is_night else (170, 170, 204, 255)
        life.flag(lay, fx, top(fx) + 34 * s, 44 * s, [red_f], pole=(90, 90, 100, 255) if not is_night else (40, 40, 70, 255))
        ld = ImageDraw.Draw(lay)
        fh = 44 * s * 0.28
        cxf, cyf = fx + 1.5 * s + fh * 0.75, top(fx) + 34 * s - 44 * s + fh / 2
        ld.rectangle([cxf - fh * 0.32, cyf - fh * 0.1, cxf + fh * 0.32, cyf + fh * 0.1], fill=white_f)
        ld.rectangle([cxf - fh * 0.1, cyf - fh * 0.32, cxf + fh * 0.1, cyf + fh * 0.32], fill=white_f)
        img = mo.mark("swiss-flag", lay, img, dict(kind="flutter", period_s=2), depth="foreground")
        # chimney smoke from two chalets (motion: smoke)
        lay = mo.layer(img)
        for (hx, hb, hw) in houses[:6:3]:
            life.smoke(lay, hx + hw * 0.25, hb - hw * 0.95, 36 * s, (236, 236, 236) if not is_night else (90, 92, 140), seed=int(hx))
        img = mo.mark("chimney-smoke", lay, img, dict(kind="smoke", period_s=8), depth="foreground")
        # black-nosed Valais sheep on the knoll's sun-side meadow, walkers on the lane (above the calm foot)
        wool = (238, 232, 218) if not is_night else (96, 98, 140)
        for i, (x, d) in enumerate([(0.600, 1), (0.618, -1), (0.643, 1), (0.585, 1)]):
            life.sheep(img, x * W, top(x * W) + 40 * s + i * 2 * s, 9 * s, wool, (30, 28, 34) if not is_night else (14, 14, 30), face=d)
        if not is_night:
            lay = mo.layer(img)
            for (x, coat, pk) in [(0.615, (200, 60, 40, 255), (40, 70, 120, 255)), (0.632, (40, 90, 160, 255), (180, 140, 60, 255))]:
                life.person(lay, x * W, top(x * W) + 14 * s, 13 * s, coat, pack=pk)
            img = mo.mark("walkers", lay, img, dict(kind="cross", period_s=60, path=[[0.6, 0.85], [0.7, 0.83]]), depth="foreground")
        else:
            for (hx, hb, hw) in houses[1::4]:          # street lamps along the lane
                night.lamp(img, hx - hw * 0.9, hb + 2 * s, 16 * s)
        # --- water: broken waterline + glints (day) / streaks under lit windows (night)
        lay = mo.layer(img)
        water.waterline(lay, wat, R["water_lake"][2], R["water_lake"][0], seed=3, calm=0.6)
        if not is_night:
            water.glints(lay, wat, 0.42 * W, (250, 250, 240), n=12, spread=0.08, seed=5, depth=(0.3, 1.0))
        else:
            water.streaks(lay, wat, [((a + c) / 2, d) for a, b, c, d in lit], (255, 210, 132), length=0.5)
        img = mo.mark("water-shimmer", lay, img, dict(kind="shimmer", period_s=5), depth="water")
        if is_night and lit:
            lay = mo.layer(img)
            night.glows(lay, lit, glow=(66, 54, 84, 160))
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=7, rate=0.05), depth="foreground")
        # --- near bank: shore bank, two polished boulders, cottongrass (motion: sway)
        img = T.shore_bank(img, style["bank"], 0.95, seed=8, tuft_color=style["tuft"], tufts=False)
        # articulated bank top (fault c): 16 tussocks and stones notch the silhouette, in the bank's dark ink
        dr = ImageDraw.Draw(img)
        rngB = np.random.default_rng(77)
        bank_c = tuple(style["bank"][:3])
        step_c = P.mix(bank_c, style["tuft"], 0.3)
        for i in range(15):
            bx = (i + rngB.uniform(0.1, 0.9)) / 15 * W
            bw = rngB.uniform(22, 44) * s
            bh = rngB.uniform(8, 14) * s
            by = 0.95 * H + 3 * s
            if rngB.random() < 0.6:                     # tussock: a domed clump with 3 blade points
                pts = [(bx - bw / 2, by), (bx - bw * 0.35, by - bh * 0.8), (bx - bw * 0.15, by - bh * 1.25),
                       (bx, by - bh * 0.85), (bx + bw * 0.18, by - bh * 1.35), (bx + bw * 0.38, by - bh * 0.7), (bx + bw / 2, by)]
                dr.polygon(pts, fill=bank_c)
            else:                                       # stone: flat angular block with a one-step lit top
                pts = [(bx - bw / 2, by), (bx - bw * 0.4, by - bh * 0.8), (bx + bw * 0.1, by - bh), (bx + bw * 0.45, by - bh * 0.6),
                       (bx + bw / 2, by)]
                dr.polygon(pts, fill=bank_c)
                dr.polygon([(bx - bw * 0.4, by - bh * 0.8), (bx + bw * 0.1, by - bh), (bx + bw * 0.05, by - bh * 0.55),
                            (bx - bw * 0.3, by - bh * 0.45)], fill=step_c)
        rk = R["rock_granite"]
        dr = ImageDraw.Draw(img)
        for i, (x, w) in enumerate([(0.07, 54), (0.125, 26)]):
            D.boulder(dr, x * W, H * 0.99, w * s, B["boulder"], SUN, rng=np.random.default_rng(40 + i), s=s,
                      lichen=B["lichen"] if i == 0 else None, seat=B["seat"], grass=None)
        # (bank tufts dropped: the foot under the plan line stays calm, check.py foot_edge <= 0.08)
        lay = mo.layer(img)
        lay = MH.cottongrass(lay, dict(tuft=tuple(style["tuft"]) + (255,), heads=tuple(style["heads"]) + (255,)), seed=21)
        img = mo.mark("cottongrass", lay, img, dict(kind="sway", period_s=3, amp_px=1), depth="foreground")
        return img
    return f


def scene():
    sc = T.Scene(PEAK, **FRAME)
    base = sc.lake if sc.lake is not None else sc.h0 - 1.7
    sc.D = MH.NearFlat(sc.D, sc.view["lat"], sc.view["lon"], base + 2.0, **NEAR)
    return sc


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        shots = [("h12.00", DAY), ("h21.00", NIGHT)] + ([("h06.00", DAWN)] if "dawn" in which or len(sys.argv) == 1 else [])
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.28
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
