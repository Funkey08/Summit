"""Matterhorn from the Riffelsee: the TERRAIN SET REFERENCE MOUNTAIN, rebuilt on tlib (STYLE.md sec. 13).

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
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matterhorn as MH  # noqa: E402  (land rules, NearFlat, cottongrass; its module code only defines styles)
import motifs as M  # noqa: E402
import terrain as T  # noqa: E402
from tlib import forests, grain, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402
from tlib import detail_a as D  # noqa: E402

# --- detail kit A (after Berann / Cardinaux): chalets in three-quarter view and layered conifers replace the
# library's boxes and stepped cones for THIS scene (settle.grow and forests.edge_spires call these by name)
_kit_house = kit.house
_forest_tree = forests.tree


def _house(img, x, base, w, culture, inks, **kw):
    if culture == "alpine":
        # sun-blackened larch (notes: 'dark sun-blackened larch chalets'): the culture's wood a step darker
        inks = dict(inks, wood=[P.mix(c, (34, 22, 20), 0.28) for c in inks["wood"]])
        return D.chalet(img, x, base, w, inks, **kw)
    return _kit_house(img, x, base, w, culture, inks, **kw)


def _tree(dr, x, yb, h, species, ramp, sun="left", rng=None, s=1.0):
    if species in ("spruce", "larch", "pine"):
        return D.conifer(dr, x, yb, h * 1.15, ramp, sun, rng, s, kind="larch" if species == "larch" else "arolla")
    return _forest_tree(dr, x, yb, h, species, ramp, sun, rng, s)


kit.house = _house
settle.kit.house = _house
forests.tree = _tree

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


GROUND_SH = {"tod": "noon"}


def boulder(img, x, yb, w, ramp, sun="left", seed=1):
    """A glacier-polished boulder, faceted and seated (detail kit A: cast shadow, crack, lichen, tufts)."""
    tod = GROUND_SH["tod"]
    night_ = tod == "night"
    D.boulder(img, x, yb, w, ramp, sun, seed=seed, ground=GROUND_SH.get("ground"), tuft=GROUND_SH.get("tuft"),
              lichen=None if night_ else (196, 186, 120))


def turf_bands(img, sc, mat, d, tod, s):
    """The turf slopes left of the tarn (lead's fault c1: large flat green planes). Poster grammar: tone bands
    along the TRUE DEM contours (iso-lines of elevation, one shared metre step so they converge and spread with the
    slope), each band a value step darker with a notched, broken top edge; then a few seated boulders with cast
    shadows on the slope. Relative inks (the turf's own hues), so lit/shade planes of the land survive."""
    from scipy import ndimage as ndi
    H, W = mat.shape
    reg = (mat == T.GRASS) & (d < 3500)
    reg[: int(0.56 * H)] = False
    reg[int(0.86 * H):] = False
    reg[:, int(0.56 * W):] = False
    if reg.sum() < 1000:
        return img
    h = ndi.gaussian_filter(np.nan_to_num(sc.h, nan=0.0), 14 * s)   # DEM cells magnified: smooth or they print squares
    gy = np.abs(np.gradient(h, axis=0))
    mpp = float(np.median(gy[reg]))                       # metres per canvas row on the turf
    step = max(1.0, mpp * 22 * s)                         # one band ~22 app px apart on a median slope
    yy, xx = np.mgrid[0:H, 0:W]
    notch = 0.12 * ((xx / (6.5 * s)) % 1.0) + 0.08 * np.sin(xx / (19 * s) + yy / (40 * s))   # leaning teeth
    u = h / step + notch
    fr = u - np.floor(u)
    band = np.floor(u).astype(np.int64)
    brk = np.sin(xx / ((26 + 9 * (band % 3)) * s) + band * 2.3) > -0.55   # broken bands, varied run lengths
    dark = reg & (fr < 0.36) & brk
    dark = ndi.binary_opening(dark, structure=np.ones((int(3 * s), int(3 * s)), bool))
    lip = reg & (fr >= 0.36) & (fr < 0.47) & brk & ~dark & False      # one tone step only (ink budget)
    lip = ndi.binary_opening(lip, structure=np.ones((int(2 * s), int(2 * s)), bool))
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    nt = tod == "night"
    a[dark] = a[dark] * (0.86 if not nt else 0.88) + np.array([6, 10, 26], np.float32) * (0.14 if not nt else 0.12)
    a[lip] = a[lip] * 0.86 + (np.array([236, 240, 170], np.float32) if not nt else np.array([120, 130, 190], np.float32)) * 0.14
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    # a few glacier-polished boulders seated on the turf (lit top, shade face, crack, flat cast shadow, tufts)
    rng = np.random.default_rng(57)
    ys, xs = np.nonzero(reg & (yy > 0.64 * H))
    if len(ys):
        rk = P.RAMPS[tod if tod in P.RAMPS else "noon"]["rock_granite"]
        for i in rng.choice(len(ys), size=min(5, len(ys)), replace=False):
            y, x = ys[i], xs[i]
            w = s * (10 + 22 * (y - 0.64 * H) / (0.22 * H))
            boulder(img, x, y, w, rk, SUN, seed=int(i))
    return img


def land_detail(img, sc, lab, R, tod, s):
    """Detail kit A on the real land (DEM): lit strata/ledges on the near rock (Riffelhorn, moraine) from the true
    elevation contours, Berann stands of small larch/Arolla spires on the forest label, tufts and flower drifts on
    the near turf. Everything is sized by camera distance so the grain grows with nearness."""
    H, W = lab.shape
    if sc.dist.shape != lab.shape:
        return img
    ter = (lab > 0) & (lab < T.WATER_L)
    li = lab.astype(np.int32) - 1
    mat = np.where(ter, li // (3 * T.NH), -1)
    ppr = sc.ppy * 180.0 / np.pi                         # px per radian (ppy is px per degree)
    dist = sc.dist
    d = np.nan_to_num(dist, nan=1e9)
    rock = (mat == T.ROCK) & (d < 6500)
    # exclude the hero peak's own body (it keeps last night's drawing): only the Riffelhorn, moraines, side ridges
    rock &= ~((np.arange(W)[None, :] > 0.42 * W) & (np.arange(H)[:, None] < 0.62 * H))
    rock &= ~((np.arange(W)[None, :] > 0.42 * W) & (d > 3000))     # the peak's own foot: no scratches
    if os.environ.get("DA_DEBUG"):
        for mi in range(5):
            mm = mat == mi
            print("  mat", mi, int(mm.sum()), "d<5k", int((mm & (d < 5000)).sum()), "h", np.nanpercentile(sc.h[mm], [5, 50, 95]) if mm.any() else "")
    img = D.strata(img, rock, sc.h, dist, ppr, None, seed=3, stride_px=(40.0, 16.0),
                   near_far_m=(250.0, 6500.0), keep=0.55, fade=0.6,
                   strength=0.55 if tod == "night" else 1.0,
                   lip_rgb=(170, 176, 230) if tod == "night" else (255, 236, 206), vary=True,
                   bend=1.4, space_jit=0.22, min_px=24)     # c4: ledges curve with the face, uneven spacing
    fo = (mat == T.FOREST) & (d < 15000)
    # lichen and rust on the near crag (notes: Riffelhorn serpentinite with pale lichen patches and rust streaks):
    # small irregular clusters of 3 lobes, sized by nearness, by day only
    near_rock = rock & (d < 1600)
    if tod != "night" and near_rock.any():
        rng = np.random.default_rng(41)
        ys, xs = np.nonzero(near_rock)
        dr = ImageDraw.Draw(img)
        a_ = np.asarray(img)
        for i in rng.choice(len(ys), size=min(7, len(ys)), replace=False):
            y, x = ys[i], xs[i]
            base_c = tuple(int(v) for v in a_[y, x])
            col = P.mix(base_c, (206, 192, 120), 0.32) if rng.random() < 0.7 else P.mix(base_c, (176, 92, 52), 0.30)
            r = s * (4 + 6 * float(np.clip(1 - d[y, x] / 1600, 0, 1)))
            th = 2.2 * s                                # >= 2 app px: no hairlines
            for k in range(3):                          # flat dashes along the ledges' dip, not round pads
                ox, oy = rng.normal(0, r * 0.9), k * th * 2.2 - th * 2.2
                L_ = r * rng.uniform(0.6, 1.1)
                x0_, y0_ = x + ox - L_, y + oy - 0.22 * L_
                x1_, y1_ = x + ox + L_, y + oy + 0.22 * L_
                if near_rock[int(np.clip(y + oy, 0, H - 1)), int(np.clip(x + ox, 0, W - 1))]:
                    dr.polygon([(x0_, y0_), (x1_, y1_), (x1_ - th, y1_ + th), (x0_ + th, y0_ + th)], fill=col)
    if fo.any():
        img = D.forest_texture(img, fo, dist, ppr, R["forest_larch"] if tod != "night" else R["forest_spruce"], SUN,
                               seed=5, tree_m=16.0, min_h=5.0, max_h=22.0, fade_km=(2.0, 10.0))
    # near grass (left turf and slopes within 2.5 km): tufts in the shade ink, flowers by day
    gr = (mat == T.GRASS) & (d < 1500)
    gr[: int(0.55 * H)] = False
    img = turf_bands(img, sc, mat, d, tod, s)
    if gr.any():
        ys = np.nonzero(gr)[0]
        fl = None if tod == "night" else [((44, 60, 172), 0.4), ((236, 196, 48), 0.3), ((226, 112, 160), 0.15), ((246, 244, 236), 0.15)]
        img = D.meadow(img, gr, float(H * 0.55), float(H * 0.98), [R["meadow_alpine"][0], R["meadow_alpine"][2]], seed=7,
                       flowers=fl, density=0.9 if tod != "night" else 0.45, patch=P.mix(R["meadow_alpine"][1], R["meadow_alpine"][0], 0.18))
    return img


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
        wd = max(5 * s, (9.0 - 3.5 * t[i]) * s)          # c4: >= 2.5 app px (a thinner lane frayed into specks)
        pd.line([(px_[i], py_[i]), (px_[i + 1], py_[i + 1])], fill=255, width=int(round(wd)))
    turf = (lab >= g0) & (lab < g0 + 3 * T.NH)
    pmask = (np.asarray(pm) > 0) & turf
    if pmask.any():
        a = np.array(img.convert("RGB"))
        lane = R["lane"][1] if tod != "night" else P.mix(R["lane"][0], (40, 40, 92), 0.5)
        a[pmask] = lane
        img = _I.fromarray(a)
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
            boulder(img, x, y, w, rk, SUN, seed=int(x))
    if tod in ("noon", "dawn") and False:      # kit A: replaced by meadow drifts (the tinted ellipses read as blobs)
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
        # c5 (audit-c4: the peak was flat planes, coarser than the foreground): Berann's calm fine rock detail on
        # the hero from the DEM (rib crests one lit step, gullies one shade step, sparse lit strata)
        from tlib import hero_a
        img = hero_a.hero_detail(img, sc, lab, style, box=(0.30, 0.18, 1.0, 0.64), dmin=2500.0, seed=5, log=print,
                                 strata_keep=0.32, dip=0.35, rib_q=(16.0, 83.0))  # ref-3: ledges dip; a few more ribs
        # c5 (audit-c4: a pale see-through rectangle on the left slope, x 0-90 y 395-585): the near crag crossed a
        # haze-band border there; one haze step for the whole left slope
        _sel = np.zeros(lab.shape, bool)
        _sel[int(0.47 * H):int(0.72 * H), : int(0.115 * W)] = True
        _ref = np.zeros(lab.shape, bool)
        _ref[int(0.44 * H):int(0.74 * H), : int(0.30 * W)] = True
        img = hero_a.unify_haze(img, lab, _sel, ref=_ref & ~_sel, log=print)
        GROUND_SH["tod"] = tod
        GROUND_SH["ground"] = P.mix(R["meadow_alpine"][0], (20, 24, 52), 0.45)
        GROUND_SH["tuft"] = R["meadow_alpine"][0]
        img = land_detail(img, sc, lab, R, tod, s)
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
        dr = ImageDraw.Draw(img)
        body = P.mix(R["meadow_alpine"][0], R["forest_spruce"][0], 0.35)
        pts = [(KX0 * W, H + 4)] + [(a * W, b * H) for a, b in zip(kx, ky)] + [(1.06 * W, H + 4)]
        dr.polygon(pts, fill=body)
        lit_band = [(a * W, b * H) for a, b in zip(kx, ky) if a < 0.83]
        if len(lit_band) > 2:                          # the sun-side (left) upper slope a value lighter
            lb = lit_band + [(p[0], p[1] + 26 * s) for p in lit_band[::-1]]
            dr.polygon(lb, fill=R["meadow_alpine"][0])
        # the knoll's own ground (detail kit A): tufts graded by nearness, alpenrose cushions, gentian drifts
        from PIL import Image as _I
        km = _I.new("L", (W, H), 0)
        ImageDraw.Draw(km).polygon(pts, fill=255)
        kmask = np.asarray(km) > 0
        kmask[int(0.955 * H):] = False
        ktop = float(min(b for b in ky)) * H
        alp = (P.mix(R["forest_spruce"][0], (20, 30, 30), 0.2), (222, 96, 140) if not is_night else (70, 60, 110))
        kinks = ([P.mix(body, (16, 30, 24), 0.35), R["meadow_alpine"][1]] if not is_night
                 else [P.mix(body, (140, 144, 206), 0.22), P.mix(body, (8, 8, 24), 0.3)])     # moonlit tuft tips
        img = D.meadow(img, kmask, ktop, H * 0.95, kinks, seed=17,
                       flowers=None if is_night else [((44, 60, 172), 0.6), ((246, 244, 236), 0.4)], density=1.1 if not is_night else 0.6,
                       shrub=alp, patch=P.mix(body, (16, 30, 24), 0.15))
        dr = ImageDraw.Draw(img)
        if is_night:                                   # moonlit rim along the knoll's crest (designed night)
            rim = [(a * W, b * H + 1.5 * s) for a, b in zip(kx, ky) if a < 0.995]
            dr.line(rim, fill=P.mix(body, (150, 152, 214), 0.40), width=int(3 * s), joint="curve")
        # larch stand behind the hamlet (ragged top, groups with gaps)
        forests.edge_spires(img, 0.70 * W, 0.99 * W, lambda x: top(x) + 6 * s, "larch", R["forest_larch"], sun=SUN,
                            tree_h=34, seed=7, group=(2, 5), gap=(2, 6))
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
        # the hamlet: chalets + Stadel on tiers stepping up the knoll, trees behind each tier
        houses = []
        # cycle 3 (reviewers: "chalets in a tight row"): three stepped clusters with meadow gaps between, each at
        # its own height on the knoll (Cardinaux's Zermatt groups), instead of one hamlet band
        lit = []
        for (a_, b_, ins_, tr_, sd_, hw_) in [(0.748, 0.79, 40, 2, 12, 47), (0.812, 0.852, 54, 1, 13, 47),
                                              (0.868, 0.905, 30, 2, 14, 47)]:
            lit += settle.grow(img, top, a_, b_, CULTURE, inks, house_w=hw_, sun=SUN, seed=sd_, tiers=tr_, clusters=1,
                               tree=("spruce", R["forest_spruce"]), lane=R["lane"][1], night=is_night, lit=0.72,
                               inset=ins_, tier_rise=22, houses_out=houses, density=1.0)
        # the white Riffelalp chapel: the scene's one landmark, on the knoll's sun-side shoulder
        cx_ = 0.715 * W
        chapel_inks = dict(inks, wall=P.ramp("#f2eee4", 3, 0.12, 0.06) if tod == "noon"
                           else [P.mix(c, SHADE_DAWN, 0.35) for c in P.ramp("#f2eee4", 3, 0.12, 0.06)] if tod == "dawn"
                           else [(60, 62, 110), (96, 98, 150), (140, 142, 196)])
        D.chapel(img, cx_, top(cx_) + 34 * s, 78 * s, chapel_inks, sun=SUN, night=is_night)
        # a Stadel granary on stone stilts at the hamlet's right edge (Zermatt Hinterdorf; kit.stadel)
        for sx_, sw_ in ((0.945, 34),):
            D.stadel(img, sx_ * W, top(sx_ * W) + 46 * s, sw_ * s, inks, sun=SUN)
        # Swiss flag on a pole by the chapel (motion: flutter); moonlit (dimmed) at night
        lay = mo.layer(img)
        fx = 0.748 * W
        red_f = (210, 36, 40, 255) if not is_night else (110, 40, 70, 255)
        white_f = (250, 250, 250, 255) if not is_night else (170, 170, 204, 255)
        life.flag(lay, fx, top(fx) + 34 * s, 34 * s, [red_f], pole=(90, 90, 100, 255) if not is_night else (40, 40, 70, 255))
        ld = ImageDraw.Draw(lay)
        fh = 34 * s * 0.28
        cxf, cyf = fx + 1.5 * s + fh * 0.75, top(fx) + 34 * s - 34 * s + fh / 2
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
        # c5 (audit-c4: a pale hairline outlined the peninsula at night): the night waterline in the lake's mid ink
        water.waterline(lay, wat, R["water_lake"][2] if not is_night else R["water_lake"][1], R["water_lake"][0],
                        seed=3, calm=0.6)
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
        # c4 (reviewers: "flat dark bottom band"): the bank carries low-contrast tussock/moss tone patches (2-D
        # value noise stretched along the shore, one value step under the edge threshold, so the foot stays calm)
        from PIL import Image as _I2
        bank_c0 = np.array(style["bank"], np.int16)
        ab = np.array(img.convert("RGB"))
        on_bank = (np.abs(ab.astype(np.int16) - bank_c0[None, None, :]).sum(axis=2) <= 6)
        on_bank[: int(0.94 * H)] = False
        nrng = np.random.default_rng(31)
        g = (nrng.random((7, 30)) * 255).astype(np.uint8)
        nz = np.asarray(_I2.fromarray(g, "L").resize((W, int(0.07 * H) + 1), _I2.BICUBIC)).astype(np.float32) / 255
        nzf = np.zeros((H, W), np.float32)
        nzf[H - nz.shape[0]:] = nz[: H - (H - nz.shape[0])]
        lt = P.mix(tuple(style["bank"]), R["meadow_alpine"][1], 0.16 if not is_night else 0.1)
        ab[on_bank & (nzf > 0.64)] = lt
        img = _I2.fromarray(ab)
        # the near bank articulated (Cardinaux's dark framing foreground: detail in the edge silhouette): 16
        # tussocks and stones standing on the bank's top edge in the bank's own ink (silhouette only), a few with
        # one lit value step on the sun side; the strip below stays one calm ink
        bank_c = tuple(style["bank"])
        bank_lit = P.mix(bank_c, R["meadow_alpine"][1], 0.22 if not is_night else 0.12)
        brng = np.random.default_rng(29)
        abk = np.asarray(img.convert("RGB"))
        col_ok = np.all(np.abs(abk.astype(int) - np.array(bank_c)[None, None, :]) < 6, axis=2)
        dr = ImageDraw.Draw(img)
        xs_n = np.sort(brng.uniform(0.02, 0.98, 13)) * W
        for k, x in enumerate(xs_n):
            col = col_ok[int(0.93 * H):, int(x)]
            if not col.any():
                continue
            yb = int(0.93 * H) + int(np.argmax(col)) + 2 * s       # the bank's top at this column
            if k % 3 == 1:                                       # a half-sunk stone: rounded hump + lit cap
                w = s * brng.uniform(14, 22)
                dr.ellipse([x - w / 2, yb - w * 0.4, x + w / 2, yb + w * 0.3], fill=bank_c)
                pass                                             # (no lit cap: the foot stays calm)
            else:                                                # a tussock: a fan of blades in the bank ink
                hgt = s * brng.uniform(9, 15)
                for b in range(int(brng.integers(5, 8))):
                    lean = brng.normal(0, 0.45)
                    bw = s * brng.uniform(1.6, 2.4)
                    bx = x + brng.normal(0, 4 * s)
                    hb = hgt * brng.uniform(0.55, 1.0)
                    tip = (bx + lean * hb * 0.6, yb - hb)
                    dr.polygon([(bx - bw, yb + 2 * s), (bx + bw, yb + 2 * s), tip], fill=bank_c)
        # the near bank articulated (Cardinaux's dark framing foreground still has silhouettes): tufts along the
        # bank's top edge in the bank's lit ink, a few stones half sunk
        bk = np.zeros((H, W), bool)
        bk[int(0.952 * H):int(0.975 * H)] = True
        bank_lit = P.mix(tuple(style["bank"]), R["meadow_alpine"][1], 0.35)
        if False:                                              # c2: the lone tufts gave way to edge tussocks
            img = D.meadow(img, bk, 0.94 * H, 0.95 * H, [bank_lit, P.mix(tuple(style["bank"]), (0, 0, 0), 0.25)], seed=23,
                           density=0.25)
        rk = R["rock_granite"]
        for i, (x, w) in enumerate([(0.07, 54), (0.125, 26)]):
            boulder(img, x * W, H * 0.99, w * s, rk, SUN, seed=i)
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
            if hour == "h12.00":                            # c4: near-identical inks merged (ink_count <= 48)
                from tlib import print_a
                print_a.merge_inks(f"{T.OUT}/{PEAK}-{hour}-app.png", target=47)
            else:                                           # c5: fold sub-9-px islands on the hero and hamlet rows
                from tlib import print_a
                print_a.print_pass(f"{T.OUT}/{PEAK}-{hour}-app.png", carpet=False, y_min=180, y_max=700)
            mo.save(T.OUT, scale_to=(1280, 820))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.summit_y = 0.28
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
