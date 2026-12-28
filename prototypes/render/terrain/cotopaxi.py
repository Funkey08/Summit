"""Cotopaxi from Laguna de Limpiopungo (Ecuador), as a terrain poster.

references/cotopaxi/notes.md + ref-1..6 + _culture (Ecuador): the near-perfect glaciated cone with concave flanks
flaring to both edges and a short flat crater rim; white glacier on the upper quarter only (dry season), a broad
band of red-maroon scoria directly under the ice (the mountain's signature colour), grey ash slopes lower, the low
dark-green shrub ridge across the foot (and a steep scrub hill at the left edge), then the thin silver lagoon with
rushes, the golden páramo (ichu tussocks, orange chuquiragua) in front. Life: wild horses by the water, the timber
pavilion with a pyramidal roof (ref-1), the row of cars on the far shore, an Andean gull/caracara overhead, a cloud
collar on the right flank (ref-1). Night is designed: indigo moonlit cone (glacier the brightest land), stars in
the lagoon, climbers' headlamps high on the glacier (the real summit push starts at midnight).
Built from _template.py on tlib (taranaki.py's structure: repaint after the label render, posterized mirror).
Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \\
     --with scipy --with tifffile --with imagecodecs --with pyproj python cotopaxi.py [app] [wall] [fast]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import life, motion, night, palettes as P, sky  # noqa: E402

PEAK = "cotopaxi"
CULTURE = "andean_ecuador"   # wild view: the park pavilion and cars only
SUN = "left"                 # late morning, sun from the north-east (behind-left of a SSE view)

FRAME = dict(fov=40.0, exag=1.0, summit_x=0.60, summit_y=0.2, dmax_km=60, d0=300.0)

LAND = dict(
    treeline=3000, forest_slope=60, grass_slope=60, grass_below=4250,
    snow=dict(line=4980, amp=70, wavelength_m=600, slope_lo=30, slope_max=45, slope_m_per_deg=20,
              sun_az=60, aspect_m=120, seed=5),
    haze_km=[3.0, 9.0, 20.0], mode=9, min_area=600, lake_max_m=0,
    tone_smooth=dict(k=0.04, mats=[T.ROCK, T.GRASS]),
)
MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_tropical", grass="meadow_dry")


def day_style(tod="noon"):
    return dict(
        sun_az=70, sun_alt=55, tone_edges=[0.5, 0.8],
        sky_grad=[(214, 230, 242), (160, 200, 236), (84, 140, 212), (40, 92, 184)], sky_stops=[0, 0.12, 0.5, 1],
        sky=[(214, 230, 242)] * 8, haze=(176, 196, 214), haze_amt=[0.0, 0.1, 0.22, 0.36], snow_haze=0.08,
        pal=dict(P.style_pal(tod, **MATS),
                 rock=[(104, 100, 104), (146, 140, 138), (186, 180, 172)] if tod == "noon" else
                 P.style_pal(tod, **MATS)["rock"]),
        water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230),
        bank=P.RAMPS[tod]["meadow_dry"][0], tuft=P.RAMPS[tod]["meadow_dry"][0], tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 20.0, 11.0), moon_xy=(0.86, 0.14)),
                  moon_light=False, tod="night")


def inks(tod):
    if tod == "night":
        return dict(
            scoria=[(44, 28, 64), (62, 40, 84), (84, 58, 108)], ridge=[(30, 36, 64), (42, 50, 80)],
            pa=[(42, 40, 70), (56, 52, 86), (76, 72, 108)], rush=(24, 32, 52), water=(30, 40, 84), wmix=0.55,
            wdark=0.82, glint=(200, 206, 236), wood=[(40, 36, 60), (66, 60, 90)], roof=(52, 40, 70),
            horse=[(30, 24, 44), (46, 38, 60)], car=[(60, 60, 96), (90, 90, 130)], chuq=(70, 50, 80),
            gully=(40, 40, 72), cloud=[(60, 62, 110), (84, 86, 136), (110, 112, 160)])
    return dict(
        scoria=[(124, 66, 70), (156, 88, 84), (186, 118, 106)], ridge=[(50, 70, 44), (84, 108, 62)],
        pa=[(82, 64, 32), (146, 116, 54), (184, 154, 82)], rush=(82, 92, 46), water=(120, 150, 196),
        wmix=0.32, wdark=0.9, glint=(252, 252, 244), wood=[(106, 76, 52), (158, 120, 80)], roof=(122, 84, 56),
        horse=[(92, 56, 36), (132, 86, 52)], car=[(220, 220, 222), (176, 44, 40)], chuq=(230, 120, 40),
        gully=(96, 92, 98), cloud=[(200, 208, 222), (232, 236, 244), (252, 252, 250)])


# --------------------------------------------------------------------------------------------------- shape kit
def ichu(dr, x, yb, h, pa, rng, n=None):
    """An ichu bunchgrass tussock: a fan of fine tapered blades, shade behind, lit in front."""
    n = n or int(4 + h / 16)
    w = h * 0.5
    for col in pa:
        for _ in range(max(3, n // 2)):
            bx = x + rng.uniform(-w * 0.35, w * 0.35)
            ang = rng.uniform(-0.8, 0.8)
            L = h * rng.uniform(0.6, 1.0)
            tx, ty = bx + np.sin(ang) * L, yb - np.cos(ang) * L
            bw = max(5.0, h * 0.075)
            dr.polygon([(bx - bw, yb), (bx + bw, yb), (tx, ty)], fill=col)


def horse(img, x, yb, h, body, lit, mane, face=1):
    """A páramo horse in profile (h = withers height): barrel, neck up, head, four legs, tail."""
    dr = ImageDraw.Draw(img)
    f = face
    bl, bh = h * 1.15, h * 0.42
    top = yb - h
    dr.ellipse([x - bl / 2, top, x + bl / 2, top + bh], fill=body)
    dr.rectangle([x - bl / 2 + bl * 0.08, top + bh * 0.1, x + bl / 2 - bl * 0.08, top + bh * 0.4], fill=lit)
    lw = max(3, h * 0.09)
    for lx in (-0.38, -0.25, 0.25, 0.38):
        xx = x + f * lx * bl
        dr.rectangle([xx - lw / 2, top + bh * 0.7, xx + lw / 2, yb], fill=body)
    nx = x + f * bl * 0.42
    neck = [(nx - f * h * 0.08, top + bh * 0.5), (nx + f * h * 0.12, top + bh * 0.2),
            (nx + f * h * 0.3, top - h * 0.32), (nx + f * h * 0.14, top - h * 0.34)]
    dr.polygon(neck, fill=body)
    hx, hy = nx + f * h * 0.3, top - h * 0.3
    dr.polygon([(hx - f * h * 0.08, hy - h * 0.06), (hx + f * h * 0.34, hy + h * 0.14),
                (hx + f * h * 0.3, hy + h * 0.24), (hx - f * h * 0.02, hy + h * 0.12)], fill=body)
    dr.polygon([(nx + f * h * 0.14, top - h * 0.34), (nx, top + bh * 0.05), (nx - f * h * 0.06, top + bh * 0.2),
                (nx + f * h * 0.06, top - h * 0.3)], fill=mane)
    tx = x - f * bl / 2
    dr.polygon([(tx, top + bh * 0.15), (tx - f * h * 0.14, top + bh * 0.5), (tx - f * h * 0.1, top + h * 0.75),
                (tx - f * h * 0.02, top + bh * 0.5)], fill=mane)


def pavilion(dr, x, yb, w, ik, sun_left=True):
    """The park's timber pavilion (ref-1): open posts, low rail, a broad pyramidal roof, lit on the sun side."""
    wd = ik["wood"]
    h = w * 0.42
    for u in (-0.45, -0.15, 0.15, 0.45):
        px = x + u * w
        dr.rectangle([px - w * 0.025, yb - h * 0.62, px + w * 0.025, yb], fill=wd[0])
    dr.rectangle([x - w * 0.48, yb - h * 0.22, x + w * 0.48, yb - h * 0.16], fill=wd[1])
    ey = yb - h * 0.6
    apex = (x, yb - h * 1.15)
    roof_d, roof_l = ik["roof"], wd[1]
    dr.polygon([(x - w * 0.6, ey), apex, (x + w * 0.6, ey)], fill=roof_d)
    dr.polygon([(x - w * 0.6, ey), apex, (x, ey)] if sun_left else [(x, ey), apex, (x + w * 0.6, ey)], fill=roof_l)
    dr.rectangle([x - w * 0.6, ey, x + w * 0.6, ey + max(3, h * 0.06)], fill=wd[0])


# --------------------------------------------------------------------------------------------------- the scene
def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"

    def f(img, sc, lab, ss):
        W, H = img.size
        ik = inks(tod)
        rng = np.random.default_rng(17)
        L = lab.astype(np.int32)
        terr = (L >= 1) & (L < T.WATER_L)
        # land = everything below the skyline (painted foreground included); the moon/stars/birds stay sky
        sky_m = L >= T.SKY0
        LANDMASK["m"] = ~sky_m
        rows = np.nonzero(terr.any(axis=1))[0]
        sy = int(rows[0]) if len(rows) else int(0.2 * H)
        sx = int(np.mean(np.nonzero(terr[sy])[0])) if len(rows) else int(0.6 * W)
        hh = np.nan_to_num(sc.h, nan=0.0)
        d = np.nan_to_num(sc.dist, nan=1e9)
        arr = np.asarray(img).copy()
        lum = arr.astype(np.float32).mean(axis=2)
        from scipy import ndimage as _ndi
        yy_ = None  # noqa: F841
        xx = np.arange(W)[None, :] / W
        # (a) the red-maroon scoria band right under the ice (ref-1..4): hero rock between ~4350 m and the
        # glacier, its lower edge waving with the flank; three inks by the DEM's own light/shade
        hero = terr & (d > 5000)
        snowm = terr & ((L - 1) // (3 * T.NH) == T.SNOW)
        # calm cap: bare rock islands high in the glacier read as red blotches once the scoria is painted
        # (taste: "calm snow caps"); fold rock above 5450 m into the ice
        snowm = snowm | (hero & (hh > 5450))
        # calm glacier: two inks by a broad box vote of the DEM light (no camouflage blobs), shade on the
        # right (east) face away from the north-east sun, a few lit spur tongues kept
        if snowm.any():
            sm = _ndi.uniform_filter(np.where(snowm, lum, np.nan_to_num(lum[snowm].mean())), size=int(0.045 * W))
            sth = np.quantile(sm[snowm], 0.42)
            sx_rel = (np.arange(W)[None, :] - sx) / W
            yy_rel = (np.arange(H)[:, None] - sy) / H
            shade_s = snowm & (sx_rel > 0.02 + 0.45 * yy_rel)
            shade_s = _ndi.binary_opening(_ndi.binary_closing(shade_s, np.ones((9, 9), bool)), np.ones((9, 9), bool))
            sn_lit = (252, 252, 252) if not is_night else (196, 200, 236)
            sn_sh = (206, 222, 240) if not is_night else (136, 142, 196)
            arr[snowm] = np.array(sn_lit, np.uint8)
            arr[shade_s & snowm] = np.array(sn_sh, np.uint8)
        lo = 4560 + 70 * np.sin(xx * 9.0 + 0.7) + 40 * np.sin(xx * 23.0)
        notsnow = ~snowm
        lat = np.abs(np.arange(W)[None, :] - sx) / W
        sco = hero & (hh > lo + 900 * np.clip(lat - 0.12, 0, None)) & notsnow
        sco = _ndi.binary_opening(sco, structure=np.ones((5, 5), bool))
        if sco.any():
            lus = _ndi.uniform_filter(np.where(sco, lum, np.nan_to_num(lum[sco].mean())), size=int(0.02 * W))
            q = np.quantile(lus[sco], [0.35, 0.75])
            for k, m_ in enumerate((lus < q[0], (lus >= q[0]) & (lus < q[1]), lus >= q[1])):
                arr[sco & m_] = np.array(ik["scoria"][k], np.uint8)
        # grey ash apron below: calm two-tone (box vote of the DEM light over ~4% of the width, so no night
        # camouflage blobs), darker lahar gullies following the fall line
        ash = hero & ~sco & ~snowm
        if ash.any():
            av = _ndi.uniform_filter(np.where(ash, lum, np.nan_to_num(lum[ash].mean())), size=int(0.04 * W))
            aq = np.quantile(av[ash], 0.4)
            a_dark = (122, 116, 118) if not is_night else (44, 44, 78)
            a_lit = (172, 166, 160) if not is_night else (62, 62, 100)
            arr[ash & (av < aq)] = np.array(a_dark, np.uint8)
            arr[ash & (av >= aq)] = np.array(a_lit, np.uint8)
        ash = hero & (hh <= lo) & (hh > 3950) & notsnow
        gq = np.quantile(lum[ash], 0.12) if ash.any() else 0
        gul = _ndi.binary_opening(ash & (lum <= gq), structure=np.ones((5, 5), bool))
        arr[gul] = np.array(ik["gully"], np.uint8)
        # (b) the dark-green shrub ridge across the foot and the scrub hill at the left (ref-1): every land
        # pixel nearer than 5 km, two inks by the DEM light
        near = terr & (d <= 5000)
        if near.any():
            nq = np.quantile(lum[near], 0.55)
            litn = _ndi.binary_closing(_ndi.binary_opening(near & (lum >= nq), np.ones((7, 7), bool)),
                                       np.ones((7, 7), bool)) & near
            arr[near & ~litn] = np.array(ik["ridge"][0], np.uint8)
            arr[litn] = np.array(ik["ridge"][1], np.uint8)
            lum = np.where(near, np.where(litn, 255.0, 0.0), lum)
            # c4: shrub texture on the ridge (dense páramo scrub, ref-1): rows of small rounded bush lumps in
            # the lit ink over the shade and shade lumps under the lit, scaled by distance, so it is not a slab
            img_ = Image.fromarray(arr)
            dr_ = ImageDraw.Draw(img_)
            rs = np.random.default_rng(23)
            ny, nx_ = np.nonzero(near[::8, ::8])
            ny, nx_ = ny * 8, nx_ * 8
            pick = rs.random(len(ny)) < 0.06
            for y_, x_ in zip(ny[pick], nx_[pick]):
                if y_ > 0.715 * H:
                    continue
                r_ = (0.006 + 0.01 * (y_ / H - 0.45)) * W
                r_ = max(8.0, r_)
                lit_here = lum[y_, x_] >= nq
                col = ik["ridge"][0] if lit_here else ik["ridge"][1]
                # a bush clump: 3 overlapping lumps with a flat foot (single ovals read as polka dots)
                for ox, oy, sr in ((-0.9, 0.15, 0.75), (0.0, -0.2, 1.0), (0.85, 0.1, 0.7)):
                    cx_, cy_, rr = x_ + ox * r_, y_ + oy * r_, r_ * sr
                    dr_.ellipse([cx_ - rr, cy_ - rr * 0.8, cx_ + rr, cy_ + rr * 0.5], fill=col)
                dr_.rectangle([x_ - 1.6 * r_, y_ + 0.1 * r_, x_ + 1.5 * r_, y_ + 0.45 * r_], fill=col)
            arr = np.where(near[..., None], np.asarray(img_), arr).astype(np.uint8)
        img = Image.fromarray(arr)
        sc.paint_base = np.asarray(img).copy()
        before = np.asarray(img).copy()

        # (c) cloud collar on the right flank (ref-1): crisp wisps, own layer
        lay = mo.layer(img)
        sky.wisps(lay, 0.58 * W, 1.02 * W, sy + 0.19 * H, ik["cloud"], n=3, length=(200, 380), thick=(12, 22),
                  slope=-0.03, seed=6, sun=SUN)
        img = mo.mark("cloud-collar", lay, img, dict(kind="drift", period_s=120, path=dict(dx=0.04)), depth="hero")
        dr = ImageDraw.Draw(img)

        # (d) the near ground: the lagoon's far shore (a pale sand strip), the lagoon, the páramo
        def shore(x):
            u = x / W
            return H * (0.725 + 0.004 * np.sin(u * 9.1 + 0.4) + 0.003 * np.sin(u * 27))
        def near_edge(x):
            u = x / W
            return H * (0.79 + 0.012 * np.sin(u * 5.3 + 1.1) + 0.005 * np.sin(u * 19) + 0.03 * (1 - u) ** 3)
        xs = np.linspace(0, W, 160)
        pa = ik["pa"]
        # far shore flat: pale grass strip with the car park
        dr.polygon([(x, shore(x) - 0.018 * H) for x in xs] + [(W, H), (0, H)], fill=pa[2])
        dr.polygon([(x, shore(x) - 0.009 * H) for x in xs] + [(W, H), (0, H)], fill=pa[1])
        # the lagoon: squeezed, posterized mirror of the cone + sky (thin strip from shore level)
        tm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(tm).polygon([(x, shore(x)) for x in xs] + [(x, near_edge(x)) for x in xs[::-1]], fill=255)
        wat = np.asarray(tm) > 127
        ys, xw = np.nonzero(wat)
        ax_row = np.array([shore(x) for x in range(W)])
        k = 0.22
        src = np.clip(ax_row[xw] - 0.03 * H - (ys - ax_row[xw]) / k, 0, H - 1).astype(int)
        mir = before[src, xw].astype(np.float32)
        mir = (mir * (1 - ik["wmix"]) + np.array(ik["water"], np.float32) * ik["wmix"]) * ik["wdark"]
        src_sky = L[src, xw] >= T.SKY0
        lumm = mir.mean(axis=1)
        out = mir.copy()
        binimg = np.full((H, W), -1, np.int16)
        for si, (sel, nb) in enumerate(((src_sky, 2), (~src_sky, 4))):
            if not sel.any():
                continue
            qs = np.quantile(lumm[sel], np.linspace(0, 1, nb + 1)[1:-1])
            bi = np.digitize(lumm, qs)
            binimg[ys[sel], xw[sel]] = bi[sel] + 10 * si
        # c4 (specks): a 5x5 median on the bin map so the mirror holds no 1-3 px islands
        binimg = _ndi.median_filter(binimg, size=(5, 9))
        bsel = binimg[ys, xw]
        for b in np.unique(bsel):
            m_ = bsel == b
            if b >= 0 and m_.any():
                out[m_] = mir[m_].mean(axis=0)
        a = np.asarray(img).copy()
        a[ys, xw] = np.clip(out, 0, 255).astype(np.uint8)
        img = Image.fromarray(a)
        dr = ImageDraw.Draw(img)
        # the páramo in front: gold sward, a shade band toward the foot (value bands for depth)
        dr.polygon([(x, near_edge(x)) for x in xs] + [(W, H), (0, H)], fill=pa[1])
        dr.polygon([(x, near_edge(x)) for x in xs] + [(x, near_edge(x) + 0.01 * H) for x in xs[::-1]], fill=pa[2])
        dr.polygon([(x, H * (0.86 + 0.02 * np.sin(x / W * 4.7))) for x in xs] + [(W, H), (0, H)], fill=pa[0])
        # rush clumps along the water (ref-1: dark tufts standing in the lagoon at the right)
        for j in range(16):
            x = rng.uniform(0.25, 0.98) * W
            yb = near_edge(x) - rng.uniform(0.002, 0.03) * H
            w = rng.uniform(0.008, 0.02) * W
            dr.polygon([(x - w, yb), (x - w * 0.6, yb - w * 0.6), (x + w * 0.5, yb - w * 0.7), (x + w, yb)],
                       fill=ik["rush"])
        # the cars on the far shore (ref-1): a short row of small white/red/blue cars right of centre
        cy = shore(0.6 * W) - 0.006 * H
        for j in range(9):
            cx = (0.5 + 0.022 * j + rng.uniform(-0.004, 0.004)) * W
            cw, ch = 0.011 * W, 0.006 * H
            col = ik["car"][0] if j % 3 else ik["car"][1]
            dr.rectangle([cx - cw / 2, cy - ch, cx + cw / 2, cy], fill=col)
            dr.rectangle([cx - cw * 0.3, cy - ch * 1.6, cx + cw * 0.25, cy - ch], fill=col)
        # the pavilion at the left on the far shore (ref-1)
        pavilion(dr, 0.2 * W, shore(0.2 * W) - 0.004 * H, 0.06 * W, ik)
        # settle_land must not touch props drawn at 1-2 px (posts, legs, wisps, cars): cut them out of the mask
        mk = LANDMASK["m"]

        def _skip(x0, y0, x1, y1):
            mk[max(0, int(y0)):min(H, int(y1)), max(0, int(x0)):min(W, int(x1))] = False
        _skip(0.15 * W, shore(0.2 * W) - 0.05 * H, 0.25 * W, shore(0.2 * W) + 0.01 * H)
        _skip(0.48 * W, cy - 0.02 * H, 0.72 * W, cy + 0.004 * H)
        _skip(0.5 * W, sy + 0.08 * H, W, sy + 0.3 * H)
        for px_ in (0.33, 0.37, 0.4, 0.71, 0.75):
            yb_ = near_edge(px_ * W) + 0.02 * H
            _skip((px_ - 0.04) * W, yb_ - 0.09 * H, (px_ + 0.045) * W, yb_ + 0.005 * H)
        # wild horses grazing by the water (ref-5): a small herd, bay/chestnut, on the near shore
        for j, (px, hgt, fc) in enumerate(((0.33, 0.045, 1), (0.37, 0.05, -1), (0.4, 0.042, 1), (0.71, 0.05, -1),
                                           (0.75, 0.044, -1))):
            yb = near_edge(px * W) + 0.02 * H
            horse(img, px * W, yb, hgt * H, ik["horse"][0], ik["horse"][1], (40, 28, 22) if not is_night else
                  (18, 14, 30), face=fc)
        dr = ImageDraw.Draw(img)
        # foreground ichu tussocks framing the foot, chuquiragua orange flower heads among them
        for x, yb, h in ((0.02, 0.92, 0.17), (0.08, 0.99, 0.2), (0.15, 1.01, 0.15), (0.86, 1.0, 0.16),
                         (0.93, 0.95, 0.2), (0.99, 0.99, 0.18), (0.48, 1.02, 0.08)):
            ichu(dr, x * W, yb * H, h * H, pa, rng)
        for j in range(14):
            x = rng.uniform(0, W)
            yb = rng.uniform(0.83, 0.97) * H
            if 0.3 * W < x < 0.8 * W and yb < 0.88 * H:
                continue
            ichu(dr, x, yb, rng.uniform(0.04, 0.07) * H, pa, rng, n=7)
            if j % 3 == 0:
                r = 0.006 * H
                dr.ellipse([x - r, yb - 0.05 * H - r, x + r, yb - 0.05 * H + r], fill=ik["chuq"])
        # (e) lagoon glints, life overhead, night lights
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        for j in range(12):
            gx = rng.uniform(0.1, 0.95) * W
            gy = rng.uniform(shore(gx) + 0.01 * H, near_edge(gx) - 0.008 * H)
            if not wat[int(min(H - 1, gy)), int(gx)] or not mk[int(min(H - 1, gy)), int(gx)]:
                continue
            gl = rng.uniform(0.01, 0.02) * W
            dl.rectangle([gx - gl, gy, gx + gl, gy + max(2, 0.0025 * H)], fill=ik["glint"] + (200,))
        img = mo.mark("lagoon-shimmer", lay, img, dict(kind="glint", period_s=5), depth="water")
        if not is_night:
            lay = mo.layer(img)
            life.bird(lay, 0.84 * W, 0.16 * H, 22 * ss, (70, 56, 50))
            life.bird(lay, 0.9 * W, 0.13 * H, 14 * ss, (70, 56, 50))
            img = mo.mark("caracaras", lay, img, dict(kind="cross", period_s=30, path=[[0.7, 0.18], [1.05, 0.1]]),
                          depth="sky")
        else:
            lay = mo.layer(img)
            dl = ImageDraw.Draw(lay)
            # climbers' headlamps on the glacier (the summit push starts around midnight), along the north route
            for (px, py) in ((0.555, 0.335), (0.562, 0.322), (0.575, 0.3)):
                x, y = px * W, py * H
                r = 0.004 * H
                dl.ellipse([x - 3 * r, y - 2 * r, x + 3 * r, y + 2 * r], fill=tuple(night.GLOW[:3]) + (140,))
                dl.ellipse([x - r, y - r, x + r, y + r], fill=tuple(night.WINDOW[:3]) + (255,))
            img = mo.mark("headlamps", lay, img, dict(kind="twinkle", period_s=3), depth="hero")
            lay = mo.layer(img)
            img = mo.mark("stars", lay, img, dict(kind="twinkle", period_s=3), depth="sky")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


LANDMASK = {}


def settle_land(path, mask, share=0.0003, extra=()):
    """c4 (check.py specks 3700): arthurs_seat.settle_aa over every LAND pixel (mask = not sky, at output
    size) instead of a band below y0, so the sky gradient is never touched: land pixels whose colour is not one
    of the land's drawn inks take a neighbouring land ink."""
    im = np.asarray(Image.open(path).convert("RGB")).copy()
    if mask.shape != im.shape[:2]:      # looks_export renders at other sizes: resample the land mask (nearest)
        mask = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255).resize(
            (im.shape[1], im.shape[0]), Image.NEAREST)) > 127
    key = (im[..., 0].astype(np.int64) << 16) | (im[..., 1].astype(np.int64) << 8) | im[..., 2]
    u, cnt = np.unique(key[mask], return_counts=True)
    keep = u[cnt >= share * mask.sum()]
    if extra:
        keep = np.union1d(keep, np.array([(a << 16) | (b << 8) | c for a, b, c in extra], np.int64))
    isk = np.isin(key, keep) | ~mask
    src_ok = np.isin(key, keep) & mask
    for _ in range(5):
        if isk.all():
            break
        nk, nok, nsrc = key.copy(), isk.copy(), src_ok.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            sh = np.roll(np.roll(key, dy, 0), dx, 1)
            shk = np.roll(np.roll(src_ok, dy, 0), dx, 1)
            m = ~nok & shk
            nk[m] = sh[m]
            nok[m] = True
            nsrc[m] = True
        key, isk, src_ok = nk, nok, nsrc
    im[..., 0], im[..., 1], im[..., 2] = (key >> 16) & 255, (key >> 8) & 255, key & 255
    Image.fromarray(im).save(path)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    if "fast" in which:
        out = os.environ.get("PROBE_OUT", T.OUT)
        sc.cast(1280, 820)
        for hour, st in (("noon", DAY), ("night", NIGHT)):
            T.render(sc, st, LAND, (1280, 820), 1, f"{out}/{PEAK}-fast-{hour}.png", extras(st, motion.Motion(PEAK, hour)))
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            from arthurs_seat import _inks_of
            lm = LANDMASK.get("m")
            settle_land(f"{T.OUT}/{PEAK}-{hour}-app.png", lm, share=0.004,
                        extra=_inks_of(inks("night" if hour == "h21.00" else "noon")) +
                        [(40, 28, 22), (18, 14, 30), tuple(night.WINDOW[:3]), (70, 56, 50)])
            if mo.items:
                mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
