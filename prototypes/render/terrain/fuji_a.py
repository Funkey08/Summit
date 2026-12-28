"""Mt. Fuji (t-details-a): fuji.py's scene with plants, buildings and ground redrawn after real posters.

Grammar copied from references/_poster/details-terrain/notes.md sec. 4 (Berann, WPA, Hatsusaburo, Hasui):
- middle ground: the flat haze bands carry a field of broadleaf tree marks on the shadow ink, laid in rows,
  lit where the DEM surface faces the sun, thinned on shade slopes; a row of crest trees on every band edge;
- far shore: field plots with notched edges, a pale lane lined with blossom trees (Hatsusaburo);
- near knolls: wooded land (dab field along rows parallel to the crest, lit on the sun side), crest trees,
  cherries as scalloped blossom clouds with a mauve underside and forked trunks planted in a row along a path;
- the view (Oishi Park) does not show the Chureito pagoda (Arakurayama, 6 km east): a small shrine, a torii
  and stone lanterns stand on the headland instead;
- lakeside houses: three-quarter view, white plaster and dark timber, grey-tiled hip-and-gable roofs heavier
  than the walls, overlapping neighbours stepping up the bank (detail_a.minka), cast shadows flat.

Below: fuji.py's own notes.
Mt. Fuji from Lake Kawaguchi (Oishi Park, north shore): the terrain FLAGSHIP, rebuilt on tlib to STYLE.md (c3).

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
from tlib import detail_a as D  # noqa: E402
from PIL import Image  # noqa: E402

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
    fields = [tuple(c) for c in (R["_dem_grass"][1], R["_dem_grass"][2])]   # the land's own inks
    y = float(np.median(line)) - 26 * s
    lane_y = None
    while y < np.median(line) - 4 * s:
        hrow = (5 + 3 * (y - (np.median(line) - 26 * s)) / (22 * s)) * s
        x = rng.uniform(0, 30 * s)
        while x < W:
            w = rng.uniform(30, 80) * s
            xa, xb = int(x), int(min(W - 1, x + w))
            ya, yb = int(y), int(min(H - 1, y + hrow))
            if rng.random() < 0.35 and yb < line[xa] - 2 * s and land[ya:yb + 1, xa:xb + 1].all():
                # a plot with slanted (perspective) ends and a notched top edge, never a box (notes 4.8)
                k1, k2 = rng.uniform(-0.4, 0.4) * hrow, rng.uniform(-0.4, 0.4) * hrow
                pts = [(x + k1, y + hrow - s), (x + k1 * 0.3 + 1 * s, y)]
                for t in np.linspace(0.2, 0.8, 3):
                    pts.append((x + w * t, y))                 # (sub-pixel notch jitter only made slivers)
                pts += [(x + w - 2 * s + k2 * 0.3, y), (x + w - 2 * s + k2, y + hrow - s)]
                dr.polygon(pts, fill=fields[int(rng.integers(len(fields)))])
            x += w
        y += hrow
    return line


def far_roofs(img, x0, x1, ground, inks, s, nt, seed=8):
    """A far lakeside town as joined roofs in two values: back row first (higher, smaller), then the front row;
    each roof a hip trapezoid split into a lit plane and a shade plane, neighbours overlapping (no gaps, no boxes);
    a thin shaded wall strip under the front eaves. Returns [] (night windows are drawn as short lit rows)."""
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    roof = inks["roof"]
    lit_c, sh_c = roof[2] if len(roof) > 2 else roof[1], roof[0]
    wl = inks["wall"]
    wall_l = wl[-1] if isinstance(wl, list) else wl
    wall_s = D.mix(wall_l, sh_c, 0.45)
    # 3 clusters of joined houses stepping up the shore, gaps of field/trees between (never one ribbon)
    spans = []
    x = x0
    for k in range(3):
        w_ = (x1 - x0) * rng.uniform(0.22, 0.3)
        spans.append((x, x + w_, k))
        x += w_ + (x1 - x0) * rng.uniform(0.06, 0.12)
    for (a, b, k) in spans:
        for row, (dy, hh) in enumerate([(-6.0 - 2 * k, 6.0), (-1.0 * k, 6.5)]):
            x = a + rng.uniform(0, 4) * s
            while x < b:
                w = rng.uniform(14, 24) * s
                yb = ground(x + w / 2) + dy * s
                h = hh * s * rng.uniform(0.8, 1.25)
                hw = rng.uniform(3.0, 5.0) * s
                dr.rectangle([x, yb - hw, x + w * 0.7, yb], fill=wall_l)          # lit plaster front
                dr.rectangle([x + w * 0.7, yb - hw, x + w, yb], fill=wall_s)      # shaded end wall
                if nt and rng.random() < 0.6:
                    dr.rectangle([x + w * 0.2, yb - hw * 0.8, x + w * 0.2 + 4 * s, yb - hw * 0.8 + 2.2 * s],
                                 fill=(255, 206, 130))
                yb -= hw
                pk = w * rng.uniform(0.3, 0.42)
                dr.polygon([(x - 1.5 * s, yb + 1.0 * s), (x + w + 1.5 * s, yb + 1.0 * s), (x + w - pk * 0.6, yb - h),
                            (x + pk * 0.6, yb - h)], fill=lit_c)
                dr.polygon([(x + w * 0.62, yb + 1.0 * s), (x + w + 1.5 * s, yb + 1.0 * s), (x + w - pk * 0.6, yb - h)],
                           fill=sh_c)
                x += w * rng.uniform(0.85, 1.05)
    return []


def shore_lane(img, line, R, tod, s, cherry, seed=21):
    """Hatsusaburo: a pale lane along the far shore lined with a row of small blossom / broadleaf trees
    (spacing ~1.3 crown widths), breaking the flat shore band into a living edge."""
    if line is None:
        return
    W, H = img.size
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    lane = (210, 200, 176) if tod == "noon" else ((170, 150, 160) if tod == "dawn" else (70, 74, 120))
    edge = P.mix(lane, (60, 70, 60), 0.35)
    xs = np.arange(0, W, 6)
    yl = np.array([line[int(x)] - 6 * s + 1.4 * s * np.sin(x / (40 * s)) + 0.8 * s * np.sin(x / (13 * s)) for x in xs])
    # the lane in broken stretches (never one ruled line across the frame)
    on = (np.sin(xs / (70 * s) + 1.3) + 0.6 * np.sin(xs / (23 * s))) > -0.35
    i = 0
    while i < len(xs):
        if not on[i]:
            i += 1
            continue
        j = i
        while j < len(xs) and on[j]:
            j += 1
        if j - i >= 3:
            top = [(float(a), float(b)) for a, b in zip(xs[i:j], yl[i:j])]
            dr.polygon(top + [(a, b + 3.5 * s) for a, b in top[::-1]], fill=edge)
            dr.polygon(top + [(a, b + 2.4 * s) for a, b in top[::-1]], fill=lane)
        i = j
    green = [tuple(c) for c in R["_dem_forest"]]
    x = rng.uniform(0, 10 * s)
    while x < W:
        cw = rng.uniform(15, 19) * s
        yb = float(np.interp(x, xs, yl))
        groves = ((0.21, 0.29), (0.49, 0.57), (0.66, 0.72), (0.79, 0.85))      # Hatsusaburo groups, calm between
        if rng.random() < 0.6 and any(a * W <= x <= b * W for a, b in groves):
            if rng.random() < 0.55 or True:          # blossom only: the far leaf domes left slivers (specks)
                D.blossom_cloud(dr, x, yb, cw, cherry, sun=SUN, rng=rng, s=s, branch=cherry[0], lobes=6)
            else:
                D.leaf_tree(dr, x, yb, cw, green, sun=SUN, rng=rng, s=s, trunk=green[0])
        x += cw * rng.uniform(1.15, 1.6) * (1 if rng.random() < 0.8 else 3.0)


def middle_ground(img, sc, lab, R, style, tod, s, line):
    """The flat haze bands of the foothills (last night: horizontal stripes): (1) a field of broadleaf tree marks
    over the shadow ink, laid in rows, sized by DEM distance, lit where the surface faces the sun, thinned on shade
    slopes (notes 4.1-4.4); (2) crest trees on every band edge (notes 4.13) so no band edge stays straight."""
    W, H = img.size
    if line is None or sc.dist.shape != lab.shape:
        return img
    labi = lab.astype(np.int32)
    ter = (labi >= 1) & (labi < T.SKY0) & (lab != T.WATER_L)
    mat = np.where(ter, (labi - 1) // (3 * T.NH), -1)
    green = ((mat == T.FOREST) | (mat == T.GRASS))
    yy = np.arange(H)[:, None]
    green &= yy < (np.median(line) - 28 * s)          # above the far-shore fields
    # cycle 3 (check.py specks/carpet at the far shore): the last ~30 app px above the shore get a separate,
    # sparser field of larger crowns (fewer, larger marks), the fine field stays above them
    near_band = green & (yy >= (np.median(line) - 60 * s))
    green &= ~near_band
    d = np.nan_to_num(sc.dist, nan=1e9)
    green &= d < 30000
    nl0 = T.light(sc, style["sun_az"], style["sun_alt"])
    if green.any():                                      # light by rank: the most sun-facing third lit, the
        p = np.percentile(nl0[green], [35, 66])          # next third mid, the shade third thinned to shadow ink
        nl = np.where(nl0 > p[1], 0.5, np.where(nl0 > p[0], 0.15, -0.2)).astype(np.float32)
    else:
        nl = nl0
    ppr = sc.ppy * 180.0 / np.pi
    a = np.asarray(img.convert("RGB"))
    nt = tod == "night"
    rf = [tuple(int(v) for v in c) for c in R["_dem_forest"]]
    if nt:                                               # night: the stands in the house's moonlit indigo, not green
        rf = [D.mix(c, (34, 40, 86), 0.55) for c in rf]
    haze = (170, 196, 206) if tod == "noon" else ((150, 140, 176) if tod == "dawn" else (40, 50, 90))
    ramp = [D.mix(rf[0], rf[1], 0.35), rf[1], D.mix(D.mix(rf[2], (236, 230, 160), 0.12 if not nt else 0.03), rf[1], 0.25)]
    # the shadow ink under the marks: each haze band pressed toward the forest's dark (bands keep their depth)
    a2 = np.array(img.convert("RGB"))
    a2[green] = (a2[green].astype(np.float32) * 0.55 + np.array(rf[0], np.float32) * 0.45).astype(np.uint8)
    img.paste(Image.fromarray(a2))
    # c5 (audit-c4: "an even carpet of identical round bushes; grade smaller toward the cone"): a wider size range
    # so the crowns shrink with distance (9 -> 28 px) instead of sitting in one 14-22 px class
    img = D.dab_field(img, green, d, nl, ppr, ramp, sun=SUN, seed=13, tree_m=40.0, min_h=9.0, max_h=28.0,
                      fade_km=(3.0, 16.0), haze=haze, density=0.6, run=(3, 8), shade_lobe=False)
    if near_band.any():
        d_ = np.nan_to_num(sc.dist, nan=1e9)
        nb = near_band & (d_ < 30000)
        a2 = np.array(img.convert("RGB"))
        a2[nb] = (a2[nb].astype(np.float32) * 0.55 + np.array(rf[0], np.float32) * 0.45).astype(np.uint8)
        img = Image.fromarray(a2)
        img = D.dab_field(img, nb, d, nl, ppr, ramp, sun=SUN, seed=17, tree_m=80.0, min_h=26.0, max_h=32.0,
                          fade_km=(3.0, 16.0), haze=haze, density=0.3, run=(2, 4), shade_lobe=False)
        green = green | nb
    # designed shapes only: a 7x7 mode pass over the field merges the slivers left between overlapping crowns
    from PIL import ImageFilter
    rws = np.nonzero(green.any(axis=1))[0]
    if len(rws):
        y0_, y1_ = int(rws.min()), int(rws.max()) + 1
        crop = img.crop((0, y0_, W, y1_))
        if False and tod != "night":                 # (tried: quantizing the field to 7 inks: specks 3557 -> 3755)
            gm0 = green[y0_:y1_]
            q = Image.fromarray(np.asarray(crop.convert("RGB"))[gm0][None, :, :]).quantize(colors=7, method=Image.Quantize.MEDIANCUT)
            pal = np.array(q.getpalette()[:21], np.int32).reshape(-1, 3)
            ca = np.array(crop.convert("RGB"))
            px_ = ca[gm0].astype(np.int32)
            idx = ((px_[:, None, :] - pal[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
            ca[gm0] = pal[idx].astype(np.uint8)
            crop = Image.fromarray(ca)
        crop = crop.filter(ImageFilter.ModeFilter(7))
        a3 = np.array(img.convert("RGB"))
        cc = np.asarray(crop.convert("RGB"))
        gm = green[y0_:y1_]
        a3[y0_:y1_][gm] = cc[gm]
        img.paste(Image.fromarray(a3))
    # crest trees along every band edge: where the land colour above differs (a farther band), stand small
    # rounded crowns in the nearer band's own colour (Hatsusaburo hill-crest rows)
    edge = green[1:] & green[:-1] & (np.abs(a[1:].astype(int) - a[:-1].astype(int)).sum(axis=2) > 18)
    edge[:, :2] = False
    dr = ImageDraw.Draw(img)
    rng = np.random.default_rng(29)
    ys, xs = np.nonzero(edge)
    if len(ys):
        order = rng.permutation(len(ys))[: int(W / (5 * s)) * 3]
        taken = set()
        for i in order:
            y, x = ys[i] + 1, xs[i]
            if not nt and y >= np.median(line) - 60 * s:     # cycle 3: none in the sparse band above the shore
                continue
            b = (x // int(4 * s), y // int(16 * s))
            if b in taken:
                continue
            taken.add(b)
            col = tuple(int(v) for v in a[min(H - 1, y + 2), x])
            lit_c = D.mix(col, (240, 236, 180) if not nt else (150, 160, 210), 0.22)
            h = s * rng.uniform(5.0, 8.0)
            r = h * 0.8
            dr.ellipse([x - r, y - h, x + r, y + 1 * s], fill=col)
            if not nt and h > 6.5 * s:
                dr.ellipse([x - r, y - h, x, y - h * 0.35], fill=lit_c)
    return img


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
    forests.stand(img, 0, W, top, base, "broadleaf", ramp, sun=SUN, tree_h=17 if tod != "night" else 18, seed=17,
                  clearings=0.32 if tod != "night" else 0.35, gullies=5)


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


def wooded_knoll(img, crest, xa, xb, R, tod, s, seed=3, foot=None):
    """A near knoll as wooded land (last night: a flat green dome). Shadow ink body; contour tone bands parallel
    to the crest with notched edges; a field of broadleaf crowns laid in rows parallel to the crest, lit where the
    crest faces the sun (the sun-side flank), thinned on the shade flank; a row of crest crowns that breaks the
    silhouette into small bumps (no edge straight for more than ~3 % of the width). crest(x) -> canvas y."""
    W, H = img.size
    nt = tod == "night"
    rng = np.random.default_rng(seed)
    xs = np.arange(int(xa), int(xb), 1)
    xs = xs[(xs >= 0) & (xs < W)]
    cy = np.array([crest(x) for x in xs])
    m = np.zeros((H, W), bool)
    yy = np.arange(H)[:, None]
    m[:, xs] = yy >= cy[None, :]
    rf = [tuple(int(v) for v in c) for c in R["forest_broadleaf"]]
    if not nt:
        rf = [D.mix(rf[0], (30, 60, 50), 0.2), rf[1], D.mix(rf[2], (226, 222, 140), 0.25)]
    shadow = D.mix(rf[0], (10, 20, 40), 0.25)
    a = np.array(img.convert("RGB"))
    a[m] = shadow
    # contour tone bands (one step up from the shadow) parallel to the crest, notched edges
    dydx = np.gradient(cy)
    L = 1 if SUN == "left" else -1
    face = np.clip(-dydx * L * 1.6, -1, 1)                  # +: the flank faces the sun
    bandc = D.mix(shadow, rf[1], 0.45)
    for k, off in enumerate((10, 34, 66)):
        th = (9 + 4 * k) * s
        notch = 2.5 * s * np.sign(np.sin(xs / (5.5 * s) + k * 1.7)) + 1.5 * s * np.sin(xs / (17 * s) + k)
        y0 = cy + off * s + notch
        for j, x in enumerate(xs):
            if face[j] > -0.15 + 0.1 * k:
                a[int(y0[j]):int(min(H, y0[j] + th, foot or H)), x] = bandc
    img2 = Image.fromarray(a)
    img.paste(img2)
    # lighting for the crowns: the flank's facing plus slow 2-D variation
    nl = np.full((H, W), -1.0, np.float32)
    fy = np.sin(np.arange(H)[:, None] / (23 * s)) * np.sin(np.arange(W)[None, :] / (41 * s)) * 0.25
    nl[:, xs] = 0.25 + 0.55 * face[None, :]
    nl = nl + fy - np.clip((yy - 0.95 * H) / (0.05 * H), 0, 1) * 0.6     # darker toward the frame foot
    rows = np.zeros((H, W), np.float32)
    rows[:, xs] = (cy - cy.min())[None, :]
    hdes = np.clip((yy - cy.min()) / max(1.0, H - cy.min()), 0, 1) * 8 * s + 9 * s       # canvas px per crown
    dist = 1.0 / np.broadcast_to(hdes, (H, W)).astype(np.float32)
    mm = m.copy()
    if foot is not None:
        mm[int(foot):] = False                              # the foot stays calm
    D.dab_field(img, mm, dist, nl, 1.0, rf, sun=SUN, seed=seed + 1, tree_m=1.0, min_h=4.0, max_h=22.0,
                fade_km=(1.0, 2.0), density=0.95, rows=rows, run=(3, 7))
    from PIL import ImageFilter                              # merge slivers between overlapping crowns
    rws = np.nonzero(mm.any(axis=1))[0] if False else []
    if foot is not None:                                     # below the foot line: the same crowns one quiet value
        mf = m.copy()                                        # step off the shadow ink (Cardinaux's dark frame)
        mf[: int(foot) - int(6 * s)] = False
        qr = [shadow, D.mix(shadow, rf[1], 0.16), D.mix(shadow, rf[1], 0.24)]
        D.dab_field(img, mf, dist, nl, 1.0, qr, sun=SUN, seed=seed + 2, tree_m=1.0, min_h=4.0, max_h=22.0,
                    fade_km=(1.0, 2.0), density=0.9, rows=rows, run=(3, 7), shade_lobe=False)
    if len(rws):
        y0_, y1_ = int(rws.min()), int(rws.max()) + 1
        cc = np.asarray(img.crop((0, y0_, W, y1_)).filter(ImageFilter.ModeFilter(5)).convert("RGB"))
        a3 = np.array(img.convert("RGB"))
        gm = mm[y0_:y1_]
        a3[y0_:y1_][gm] = cc[gm]
        img.paste(Image.fromarray(a3))
    # crest crowns: a row of rounded tree tops standing on the crest (silhouette in small bumps)
    dr = ImageDraw.Draw(img)
    x = xa + rng.uniform(0, 6 * s)
    while x < xb:
        j = int(np.clip(x - xs[0], 0, len(xs) - 1))
        r = s * rng.uniform(5, 9)
        y = cy[j] + r * 0.5
        col = rf[2] if face[j] > 0.1 and not nt else rf[1]
        dr.ellipse([x - r, y - r * 1.5, x + r, y + r * 0.5], fill=rf[1] if face[j] > 0.1 else D.mix(rf[0], rf[1], 0.4))
        if face[j] > -0.2:
            dr.ellipse([x - r * 0.9 - L * r * 0.1, y - r * 1.55, x + r * 0.2, y - r * 0.6], fill=col)
        x += r * rng.uniform(1.3, 2.0)
    return m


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
    cherry_r = [(132, 74, 100), (184, 146, 176), (244, 188, 206), (255, 232, 238)]   # outline, mauve, body, lit
    if tod == "dawn":
        cherry_r = [P.mix(c, SHADE_DAWN, 0.3) for c in cherry_r]
    elif tod == "night":
        cherry_r = [(30, 26, 58), (60, 56, 104), (96, 90, 148), (140, 134, 194)]

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        wat = lab == T.WATER_L
        # c5 (audit-c4: Fuji was flat planes, coarser than the houses): Berann's calm fine detail on the cone from
        # the DEM (gully shade steps in the snow, lit rib crests and sparse strata on the scree cone)
        from tlib import hero_a
        img = hero_a.hero_detail(img, sc, lab, style, box=(0.30, 0.14, 1.0, 0.52), dmin=8000.0, seed=7, snow_lit=True, rib_q=(18.0, 80.0), log=print)
        line = far_shore(img, lab, R, tod, s)
        img = middle_ground(img, sc, lab, R, style, tod, s, line)
        # (fuji.py's library skirt stands are replaced by the middle-ground tree field)
        shore_lane(img, line, R, tod, s, cherry_r)
        # --- cloud belt on the lower flank, under the 5th station (drift)
        sy_ = sc.hy - sc.summit_ang * sc.ppy
        if line is not None:
            yb = sy_ + (np.median(line) - sy_) * 0.60
            lay = mo.layer(img)
            ci = R["cloud"] if not nt else [(70, 74, 128), (98, 102, 156), (134, 138, 190)]
            near = np.zeros((H, W), bool)
            near[int(np.median(line) - 30 * s):] = True
            # c5 (audit-c4: "a chain of identical round puffs, cut by the right edge"): three banks of different
            # length, heap height and lobe size with open gaps between, the last one ending inside the frame
            for (a_, b_, lf_, lb_, sd_, dy_) in [(0.45, 0.565, 22, 18, 6, 4), (0.665, 0.81, 40, 28, 8, 0),
                                                 (0.895, 0.955, 16, 14, 9, 7)]:
                sky.cloud_belt(lay, a_ * W, b_ * W, yb + dy_ * s, lf_, ci, sun=SUN, seed=sd_, lobe=lb_, near=near)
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
            # onsen town (east = left), cycle 3 (lead: 'the white box strip reads as a flat blocky band'): a far
            # town of joined roofs in two values (lit plane / shade plane), two staggered rows stepping up, walls
            # only as a thin shaded strip under the eaves
            lit += far_roofs(img, 0.04 * W, 0.20 * W, ground, far_inks, s, nt)
            # Kodachi village: irimoya houses grown on tiers among (spring-green) broadleaf trees
            green = [tuple(c) for c in R["_dem_forest"]]
            lit += settle.grow(img, ground, 0.30, 0.47, CULTURE, far_inks, house_w=16, sun=SUN, seed=9, tiers=1,
                               clusters=2, tree=("broadleaf", green), night=nt, lit=0.7)
            lit += settle.grow(img, ground, 0.86, 0.97, CULTURE, far_inks, house_w=15, sun=SUN, seed=10, tiers=1,
                               clusters=1, tree=("broadleaf", green), night=nt, lit=0.7)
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
        # --- near left headland: wooded knoll, a path with a row of cherries, a small shrine, torii, lanterns
        # (Oishi Park looks south over the lake: the Chureito pagoda is not in this view)
        top, kx, ky = headland(W, H)
        rng = np.random.default_rng(3)
        wooded_knoll(img, top, -0.02 * W, 0.40 * W, R, tod, s, seed=3, foot=0.925 * H)
        dr = ImageDraw.Draw(img)
        gshadow = D.mix(R["forest_broadleaf"][0], (10, 20, 40), 0.45)
        # path: a pale ribbon slanting down the knoll's sun flank (darker edge), cherries planted along it
        lane = (214, 204, 178) if tod == "noon" else ((172, 150, 160) if tod == "dawn" else (66, 70, 116))
        p0, p1 = 0.02 * W, 0.33 * W
        pts = []
        for t in np.linspace(0, 1, 40):
            x = p0 + (p1 - p0) * t
            pts.append((x, top(x) + (16 + 30 * t + 6 * np.sin(t * 7)) * s))
        dr.polygon(pts + [(x + 2 * s, y + 6 * s) for x, y in pts[::-1]], fill=D.mix(lane, gshadow, 0.45))
        dr.polygon(pts + [(x + 2 * s, y + 4 * s) for x, y in pts[::-1]], fill=lane)
        red = [(150, 40, 34), (206, 62, 40), (238, 112, 74)] if tod == "noon" else (
            [P.mix(c, SHADE_DAWN, 0.3) for c in [(150, 40, 34), (206, 62, 40), (238, 112, 74)]] if tod == "dawn"
            else [(58, 26, 52), (96, 40, 66), (126, 62, 88)])
        sh_inks = dict(_inks("japanese", tod), roof=[(54, 70, 72), (82, 104, 104), (120, 146, 140)] if not nt
                       else [(18, 20, 40), (30, 34, 60), (48, 54, 84)])
        sx_ = 0.19 * W
        D.shrine(img, sx_, top(sx_) + 10 * s, 58 * s, sh_inks, red, sun=SUN, night=nt)
        D.torii_a(img, 0.255 * W, top(0.255 * W) + 14 * s, 36 * s, red, sun=SUN, shadow=gshadow)
        stone = [(96, 96, 100), (150, 148, 142), (204, 200, 190)] if not nt else [(30, 32, 58), (52, 54, 90), (80, 84, 124)]
        for lx in (0.225, 0.287):
            D.lantern(dr, lx * W, top(lx * W) + 18 * s, 18 * s, stone, s=s)
        # cherries in a row along the path (spacing ~1.3 crowns), big ones near, a couple behind the shrine
        for (x, w) in [(0.105, 40), (0.325, 38)]:
            D.blossom_cloud(dr, x * W, top(x * W) + 6 * s, w * s, cherry_r, sun=SUN, rng=rng, s=s, shadow=gshadow,
                           branch=(70, 50, 56) if not nt else (24, 20, 44))
        for (t, w) in [(0.02, 70), (0.14, 64), (0.30, 58), (0.84, 50), (0.99, 46)]:
            x = p0 + (p1 - p0) * t
            y = top(x) + (16 + 30 * t + 6 * np.sin(t * 7)) * s + 8 * s
            D.blossom_cloud(dr, x, y, w * s, cherry_r, sun=SUN, rng=rng, s=s, shadow=gshadow,
                           branch=(70, 50, 56) if not nt else (24, 20, 44))
        # --- near right bank: wooded bank, lakeside Japanese houses on 2-3 tiers overlapping and stepping up,
        # maples and cherries behind, one tree in front, walkers on the promenade
        rt, rx, ry = bank_right(W, H)
        wooded_knoll(img, rt, 0.62 * W, 1.02 * W, R, tod, s, seed=12, foot=0.925 * H)
        dr = ImageDraw.Draw(img)
        houses = []
        near_inks = dict(inks)
        near_inks["roof"] = [(58, 60, 70), (92, 94, 104), (132, 136, 146)] if tod == "noon" else (
            [P.mix(c, SHADE_DAWN, 0.28) for c in [(58, 60, 70), (92, 94, 104), (132, 136, 146)]] if tod == "dawn"
            else [(16, 16, 36), (30, 30, 56), (46, 48, 80)])
        mp = [tuple(int(v) for v in c) for c in maple]
        # trees behind the houses
        for (x, w) in [(0.76, 46), (0.84, 52), (0.93, 48), (0.995, 44)]:
            D.leaf_tree(dr, x * W, rt(x * W) - 6 * s, w * s, mp, sun=SUN, rng=rng, s=s)
        for (x, w) in [(0.80, 44), (0.885, 48), (0.965, 42)]:
            D.blossom_cloud(dr, x * W, rt(x * W) - 4 * s, w * s, cherry_r, sun=SUN, rng=rng, s=s,
                           branch=(70, 50, 56) if not nt else (24, 20, 44))
        # houses: back tier first (higher, smaller), then the front tier; each overlaps its neighbour 20-40 %
        tiers = [(-14, 0.80, [(0.745, 44), (0.795, 40, 1), (0.858, 46), (0.915, 40), (0.968, 44)]),
                 (0, 1.0, [(0.72, 54), (0.785, 58), (0.855, 52, 1), (0.92, 60), (0.985, 54)])]
        for (rise, k, row) in tiers:
            for item in row:
                x, w = item[0] * W, item[1] * s * k
                kura = len(item) > 2
                base = rt(x) + (6 + rise) * s
                lit += D.minka(img, x, base, w, near_inks, sun=SUN, night=nt, lit=0.72,
                               rng=np.random.default_rng(int(x)), kura=kura)
                houses.append((x, base, w * 0.5))
        D.blossom_cloud(dr, 0.675 * W, rt(0.675 * W) + 10 * s, 60 * s, cherry_r, sun=SUN, rng=rng, s=s, shadow=gshadow,
                       branch=(70, 50, 56) if not nt else (24, 20, 44))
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
            if hour == "h12.00":     # c4: screen-print clean-up of the foothill crown field + near-identical inks
                from tlib import print_a
                print_a.print_pass(f"{T.OUT}/{PEAK}-{hour}-app.png", carpet=False, y_min=420, y_max=536)
                print_a.merge_inks(f"{T.OUT}/{PEAK}-{hour}-app.png", target=47)
            elif hour == "h21.00":   # c5: the hero's tone steps can surface one more night ink
                from tlib import print_a
                print_a.merge_inks(f"{T.OUT}/{PEAK}-{hour}-app.png", target=39)
            mo.save(T.OUT, scale_to=(1280, 820))
            print(f"{hour} {time.time() - t0:.0f}s", flush=True)
    if "wall" in which:
        sc.summit_y = 0.21
        sc.cast(3840, 2400)
        T.render(sc, DAWN, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAWN, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
