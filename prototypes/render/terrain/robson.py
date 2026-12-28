"""Mount Robson from the Mount Robson Visitor Centre (British Columbia, Canada), as a terrain poster.

references/robson/notes.md + ref-1/ref-4 + _culture (Canada): the 3,000 m south face of the Monarch of the Canadian
Rockies filling the gap between forested valley walls; a broad layered block (not a spike), grey to blue-grey
limestone in horizontal bands with snow on every ledge (white-on-grey stripes), the summit snow dome and a long
level shoulder to the right; a banner cloud streaming east from the summit (ref-1). Late July (the trail's date
07-25): the lower face bare grey rock with ledge snow only. Foreground: interior spruce / subalpine fir forest with
white-trunked trembling aspens at its front edge, the valley meadow with magenta fireweed, the CN mainline with a
red-nosed CN freight (the authentic CN poster motif), the visitor-centre lawn with its split-rail fence, the
single-storey steep-gabled timber visitor centre at the left, the Canadian flag, ravens.
Built from _template.py on tlib. Night is designed: indigo moonlit face (ledge snow the brightest land), the
visitor centre's lit windows, the freight's headlight, stars.
Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \\
     --with scipy --with tifffile --with imagecodecs --with pyproj python robson.py [app] [wall] [fast]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402,F401

PEAK = "robson"
CULTURE = "canadian_rockies" if "canadian_rockies" in kit.CULTURES else "north_american"
SUN = "left"            # the face looks south: late-morning sun from the south-east (frame left-front)

FRAME = dict(fov=44.0, exag=1.0, summit_x=0.60, summit_y=0.2, dmax_km=35, d0=3000.0)

LAND = dict(
    treeline=2050, forest_slope=62, grass_slope=8.0, grass_below=880,
    snow=dict(line=2650, amp=160, wavelength_m=1800, slope_lo=30, slope_max=48, slope_m_per_deg=35,
              sun_az=180, aspect_m=150, seed=3),
    haze_km=[3.0, 9.0, 18.0], mode=9, min_area=700, lake_max_m=0,
    forest_smooth=dict(k=0.03, thr=0.5),
    shade_clean=dict(area=0.006, lit_area=0.002),
)
MATS = dict(snow="snow", rock="rock_limestone", forest="forest_spruce", grass="meadow_alpine")


def day_style(tod="noon"):
    return dict(
        sun_az=150, sun_alt=50, tone_edges=[0.52, 0.82],
        sky_grad=[(230, 236, 236), (176, 208, 232), (100, 152, 214), (52, 104, 190)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(230, 236, 236)] * 8, haze=(170, 190, 214), haze_amt=[0.0, 0.16, 0.3, 0.44], snow_haze=0.15,
        pal=dict(P.style_pal(tod, **MATS),
                 rock=[(84, 92, 108), (128, 134, 146), (176, 178, 182)] if tod == "noon" else
                 P.style_pal(tod, **MATS)["rock"]),
        water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230),
        bank=P.RAMPS[tod]["forest_spruce"][0], tuft=P.RAMPS[tod]["meadow_alpine"][0], tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 20.0, 11.0), moon_xy=(0.86, 0.12)),
                  moon_light=False, tod="night")


def inks(tod):
    if tod == "night":
        return dict(
            ledge=(170, 176, 214), band=(44, 48, 86), meadow=[(26, 34, 58), (36, 46, 72), (48, 58, 86)],
            fireweed=(110, 70, 120), lawn=[(24, 34, 56), (34, 46, 70)], rail=[(40, 34, 54), (66, 60, 86)],
            aspen=(130, 134, 170), aspen_leaf=[(30, 40, 66), (44, 56, 84)], ballast=(50, 50, 76),
            loco=[(80, 30, 50), (40, 36, 60), (120, 120, 150)], cars=[(50, 54, 84), (64, 56, 80), (44, 60, 76)],
            raven=(14, 14, 26), cloud=[(70, 72, 120), (96, 98, 150), (130, 134, 184)],
            flag=[(110, 40, 64), (150, 150, 186)])
    return dict(
        ledge=(244, 246, 250), band=(96, 102, 118), meadow=[(80, 108, 46), (108, 134, 56), (132, 156, 70)],
        fireweed=(204, 62, 140), lawn=[(64, 100, 44), (88, 128, 54)], rail=[(104, 80, 58), (158, 128, 92)],
        aspen=(236, 234, 222), aspen_leaf=[(96, 140, 58), (150, 184, 78)], ballast=(140, 130, 116),
        loco=[(206, 36, 40), (40, 40, 46), (238, 238, 232)], cars=[(120, 118, 124), (168, 80, 56), (70, 96, 130)],
        raven=(26, 26, 32), cloud=[(198, 206, 220), (232, 236, 242), (252, 252, 250)],
        flag=[(214, 40, 44), (250, 250, 250)])


def aspen(dr, x, yb, h, ik, rng):
    """Trembling aspen: a straight white trunk with dark eye-marks, a narrow oval crown of two greens."""
    tw = max(2.0, h * 0.04)
    dr.rectangle([x - tw, yb - h * 0.9, x + tw, yb], fill=ik["aspen"])
    for k in range(3):
        my = yb - h * rng.uniform(0.15, 0.6)
        dr.rectangle([x - tw, my, x + tw, my + max(1, h * 0.015)], fill=ik["raven"])
    cw = h * 0.22
    a = ik["aspen_leaf"]
    dr.ellipse([x - cw, yb - h, x + cw, yb - h * 0.45], fill=a[0])
    dr.ellipse([x - cw * 0.9, yb - h * 0.98, x + cw * 0.3, yb - h * 0.55], fill=a[1])


def train(dr, x0, x1, y, h, ik, night_=False):
    """A CN freight: red-nosed locomotive (white band, black cab roof) leading left, then container cars."""
    lc = ik["loco"]
    L = h * 4.6
    dr.rectangle([x0, y - h, x0 + L, y], fill=lc[0])
    dr.rectangle([x0, y - h * 0.55, x0 + L, y - h * 0.4], fill=lc[2])
    dr.polygon([(x0, y - h * 0.6), (x0 - h * 0.35, y - h * 0.4), (x0 - h * 0.35, y), (x0, y)], fill=lc[0])
    dr.rectangle([x0 + h * 0.1, y - h * 1.08, x0 + h * 1.0, y - h * 0.98], fill=lc[1])
    dr.rectangle([x0 + h * 0.15, y - h * 0.92, x0 + h * 0.75, y - h * 0.65], fill=lc[1])
    x = x0 + L + h * 0.15
    k = 0
    while x < x1:
        cl = ik["cars"][k % 3]
        cw = h * 3.6
        dr.rectangle([x, y - h * 1.05, min(x1, x + cw), y - h * 0.12], fill=cl)
        dr.rectangle([x, y - h * 1.05, min(x1, x + cw), y - h * 0.95], fill=lc[2] if not night_ else cl)
        x += cw + h * 0.12
        k += 1
    return (x0 - h * 0.3, y - h * 0.3)


def maple_flag(dr, x, yb, h, ik):
    """The Canadian flag: red-white-red (1:2:1) with a stepped red leaf, on a dark pole."""
    pw = max(2, h * 0.025)
    dr.rectangle([x - pw, yb - h, x + pw, yb], fill=(60, 56, 62))
    fh = h * 0.26
    fw = fh * 2
    r, w = ik["flag"]
    x0, y0 = x + pw, yb - h
    dr.rectangle([x0, y0, x0 + fw, y0 + fh], fill=w)
    dr.rectangle([x0, y0, x0 + fw / 4, y0 + fh], fill=r)
    dr.rectangle([x0 + fw * 3 / 4, y0, x0 + fw, y0 + fh], fill=r)
    cx, cy, s = x0 + fw / 2, y0 + fh / 2, fh * 0.36
    dr.polygon([(cx, cy - s), (cx + s * 0.35, cy - s * 0.4), (cx + s * 0.9, cy - s * 0.55), (cx + s * 0.6, cy),
                (cx + s * 0.8, cy + s * 0.3), (cx + s * 0.1, cy + s * 0.35), (cx + s * 0.08, cy + s),
                (cx - s * 0.08, cy + s), (cx - s * 0.1, cy + s * 0.35), (cx - s * 0.8, cy + s * 0.3),
                (cx - s * 0.6, cy), (cx - s * 0.9, cy - s * 0.55), (cx - s * 0.35, cy - s * 0.4)], fill=r)


def visitor_centre(dr, x, yb, w, ik, tod):
    """Single-storey timber building with a steep gable roof (5-6 m), lit plane left, shade plane right."""
    night_ = tod == "night"
    wall_l, wall_s = ((168, 118, 70), (124, 84, 54)) if not night_ else ((60, 50, 74), (40, 34, 56))
    roof_l, roof_s = ((112, 116, 120), (62, 66, 74)) if not night_ else ((70, 74, 112), (30, 32, 56))
    hw = w * 0.32
    gx = x + w * 0.55
    dr.rectangle([x, yb - hw, gx, yb], fill=wall_s)                       # long side (shade)
    dr.polygon([(gx, yb), (gx, yb - hw), (gx + w * 0.22, yb - hw - w * 0.32), (x + w, yb - hw), (x + w, yb)],
               fill=wall_l)                                                # gable end (lit)
    dr.polygon([(x - w * 0.03, yb - hw), (gx, yb - hw), (gx + w * 0.22, yb - hw - w * 0.32),
                (x + w * 0.18, yb - hw - w * 0.32)], fill=roof_l)
    dr.polygon([(gx + w * 0.22, yb - hw - w * 0.32), (x + w + w * 0.03, yb - hw + 2), (gx - w * 0.01, yb - hw + 2)],
               fill=roof_s)
    lit = []
    for k in range(4):
        wx = x + w * (0.06 + k * 0.12)
        box = [wx, yb - hw * 0.72, wx + w * 0.07, yb - hw * 0.35]
        dr.rectangle(box, fill=(40, 36, 40) if not night_ else night.WINDOW)
        if night_:
            lit.append(box)
    dr.rectangle([gx + w * 0.17, yb - hw * 0.8, gx + w * 0.27, yb], fill=(50, 40, 34) if not night_ else night.WINDOW)
    return lit


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"

    def f(img, sc, lab, ss):
        W, H = img.size
        ik = inks(tod)
        rng = np.random.default_rng(5)
        L = lab.astype(np.int32)
        terr = (L >= 1) & (L < T.WATER_L)
        rows = np.nonzero(terr.any(axis=1))[0]
        sy = int(rows[0]) if len(rows) else int(0.2 * H)
        sx = int(np.mean(np.nonzero(terr[sy])[0])) if len(rows) else int(0.6 * W)
        # (a) the layered face: horizontal (gently tilted) bands from elevation; snow on the ledges, dark
        # band tops under them (ref-1: white-on-grey stripes), only on the hero above the treeline
        hh = np.nan_to_num(sc.h, nan=0.0)
        d = np.nan_to_num(sc.dist, nan=1e9)
        xx = np.arange(W)[None, :] / W
        hero = terr & (d > 6500) & (hh > 2000)
        ph = np.random.default_rng(2).uniform(0, 6.28, 3)
        q = (hh + 40 * xx * 3 + 18 * np.sin(xx * 31 + ph[0])) / 165.0
        frac = q - np.floor(q)
        arr = np.asarray(img).copy()
        lum = arr.astype(np.float32).mean(axis=2)
        # c3: ledge snow uneven (a barcode of equal lines read as stripes): width varies band to band and
        # along each band, broken by gaps; thinner and rarer toward the face's foot (summer)
        band_i = np.floor(q)
        wv = 0.14 + 0.18 * (0.5 + 0.5 * np.sin(band_i * 2.3 + ph[1])) + 0.05 * np.sin(xx * 47 + band_i)
        wv = wv * np.clip((hh - 2000) / 1400, 0.25, 1.0)
        gaps = np.sin(xx * 9 + band_i * 1.7 + ph[2]) > 0.75
        ledge = hero & (frac < wv) & (lum < 225) & ~gaps
        from scipy import ndimage as _ndi
        ledge = _ndi.binary_opening(ledge, structure=np.ones((5, 5), bool))   # no sub-3-px slivers (specks)
        band = hero & (frac > 0.6) & (frac < 0.68) & (lum < 200)
        band = _ndi.binary_opening(band, structure=np.ones((5, 5), bool))   # only broad dark band tops
        thin = np.zeros_like(ledge)
        arr[ledge & ~thin] = np.array(ik["ledge"], np.uint8)
        arr[band] = np.array(ik["band"], np.uint8)
        img = Image.fromarray(arr)
        sc.paint_base = np.asarray(img).copy()
        # c3 (flat green slab walls): the forested valley walls as conifer texture: rows of small spruce
        # spires in the wall's shade ink over its lit ink (and lit tips over its shade), sized by distance,
        # thinning up the wall; plus a few pale avalanche chutes
        dr0 = ImageDraw.Draw(img)
        fr = P.RAMPS[tod]["forest_spruce"]
        wall = terr & (d > 500) & (d < 6500)
        wy, wx = np.nonzero(wall[::10, ::10])
        wy, wx = wy * 10, wx * 10
        rr = np.random.default_rng(9)
        pick = rr.random(len(wy)) < 0.04
        for y0, x0 in zip(wy[pick], wx[pick]):
            if y0 < 2 or not wall[y0 - 2, x0]:
                continue
            if x0 < 0.45 * W and y0 < 0.36 * H:          # keep the title sky/corner calm
                continue
            dist_ = d[y0, x0]
            th = max(11.0 * ss, sc.ppx * 57.2958 / dist_ * 26)
            tw = th * 0.32
            lumv = arr[y0, x0].mean()
            col = fr[0] if lumv > np.mean(fr[1]) - 4 else fr[2]
            jx = x0 + rr.uniform(-3, 3) * ss
            # a small clump of 3 touching spires (one component: lone spires counted as specks)
            for k_, (ox, sh) in enumerate(((-tw * 0.9, 0.75), (0.0, 1.0), (tw * 0.9, 0.82))):
                dr0.polygon([(jx + ox - tw, y0), (jx + ox - tw * 0.22, y0 - th * sh), (jx + ox + tw * 0.22, y0 - th * sh),
                             (jx + ox + tw, y0)], fill=col)
            continue
            tw = th * 0.32
            lumv = arr[y0, x0].mean()
            col = fr[0] if lumv > np.mean(fr[1]) - 4 else fr[2]
            jx = x0 + rr.uniform(-3, 3) * ss
            dr0.polygon([(jx - tw, y0), (jx, y0 - th), (jx + tw, y0)], fill=col)

        # (b) banner cloud streaming east from the summit (ref-1), own layer
        lay = mo.layer(img)
        sky.banner(lay, (sx + 0.01 * W, sy - 0.01 * H), 300, 26, ik["cloud"], toward="right", seed=3)
        la = np.asarray(lay).copy()
        la[(L < T.SKY0) & (d < 6500)] = 0
        lay = Image.fromarray(la)
        img = mo.mark("banner-cloud", lay, img, dict(kind="drift", period_s=120, path=dict(dx=0.03)), depth="hero")
        dr = ImageDraw.Draw(img)

        # (c) the valley floor: forest band (spruce + fir) whose top hides the face's foot, aspens at its front
        def ftop(x):
            u = x / W
            return H * (0.70 - 0.05 * np.exp(-((u - 0.02) / 0.12) ** 2) - 0.06 * np.exp(-((u - 1.0) / 0.14) ** 2)
                        + 0.006 * np.sin(u * 13))
        fbase = lambda x: H * 0.79                                                    # noqa: E731
        forests.stand(img, 0, W, ftop, fbase, "spruce", P.RAMPS[tod]["forest_spruce"], sun=SUN, tree_h=34,
                      seed=4, density=1.2, clearings=0.05, gullies=0)
        dr = ImageDraw.Draw(img)
        for k in range(30):
            x = rng.uniform(0, W)
            aspen(dr, x, 0.79 * H + rng.uniform(0, 0.01) * H, rng.uniform(0.07, 0.11) * H, ik, rng)
        # the meadow and the CN line
        m = ik["meadow"]
        dr.rectangle([0, 0.785 * H, W, H], fill=m[1])
        dr.rectangle([0, 0.785 * H, W, 0.795 * H], fill=m[0])
        ty = 0.815 * H
        dr.rectangle([0, ty - 0.002 * H, W, ty + 0.006 * H], fill=ik["ballast"])
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        head = train(dl, 0.34 * W, 1.02 * W, ty, 0.03 * H, ik, is_night)
        img = mo.mark("cn-freight", lay, img, dict(kind="cross", period_s=60, path=[[0.34, 0.81], [-0.7, 0.81]]),
                      depth="middle")
        dr = ImageDraw.Draw(img)
        # meadow below the line with fireweed
        dr.rectangle([0, ty + 0.006 * H, W, 0.86 * H], fill=m[2])
        for k in range(70):
            x = rng.uniform(0, W)
            y = rng.uniform(0.825, 0.875) * H
            hgt = max(6 * ss, (y / H - 0.8) * 0.35 * H)
            dr.rectangle([x - max(2.0 * ss, hgt * 0.06), y - hgt, x + max(2.0 * ss, hgt * 0.06), y], fill=ik["fireweed"])
        # the visitor-centre lawn and split-rail fence (calm foot)
        lw = ik["lawn"]
        dr.polygon([(0, 0.87 * H), (W, 0.86 * H), (W, H), (0, H)], fill=lw[1])
        dr.polygon([(0, 0.93 * H), (W, 0.95 * H), (W, H), (0, H)], fill=lw[0])
        lit = visitor_centre(dr, 0.02 * W, 0.885 * H, 0.17 * W, ik, tod)
        maple_flag(dr, 0.27 * W, 0.9 * H, 0.17 * H, ik)
        rl = ik["rail"]
        for k in range(15):
            px = 0.3 * W + k * 0.05 * W
            dr.rectangle([px - 0.003 * W, 0.885 * H, px + 0.003 * W, 0.94 * H], fill=rl[0])
        for yy_ in (0.895, 0.915):
            dr.polygon([(0.3 * W, yy_ * H), (W, (yy_ + 0.004) * H), (W, (yy_ + 0.011) * H), (0.3 * W, (yy_ + 0.007) * H)],
                       fill=rl[1])
        # visitors on the lawn in front of the fence, looking at the mountain
        for j, (px, hh, c) in enumerate(((0.47, 0.075, (60, 110, 170)), (0.5, 0.068, (214, 80, 52)),
                                         (0.66, 0.07, (230, 190, 60)))):
            life.person(img, px * W, 0.975 * H, hh * H, c if not is_night else (50, 52, 84),
                        pack=(70, 60, 50) if j == 2 else None, face=-1 if j == 1 else 1)
        dr = ImageDraw.Draw(img)
        # (d) life: ravens (marked), night lights
        if not is_night:
            lay = mo.layer(img)
            for bx, by, bs in ((0.22, 0.42, 14), (0.27, 0.45, 11)):
                life.bird(lay, bx * W, by * H, bs * ss, ik["raven"])
            img = mo.mark("ravens", lay, img, dict(kind="cross", period_s=24, path=[[0.15, 0.45], [0.5, 0.35]]),
                          depth="sky")
        else:
            if lit:
                night.glows(img, lit)
            lay = mo.layer(img)
            dl = ImageDraw.Draw(lay)
            hx, hy = head
            r = 0.006 * H
            dl.ellipse([hx - 4 * r, hy - 2 * r, hx + 2 * r, hy + 2 * r], fill=tuple(night.GLOW[:3]) + (160,))
            dl.ellipse([hx - r, hy - r, hx + r, hy + r], fill=tuple(night.WINDOW[:3]) + (255,))
            img = mo.mark("headlight", lay, img, dict(kind="twinkle", period_s=4), depth="middle")
            lay = mo.layer(img)
            img = mo.mark("stars", lay, img, dict(kind="twinkle", period_s=3), depth="sky")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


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
            # snap off-ink AA slivers (spires, aspens, fireweed) below the face to neighbouring inks
            from arthurs_seat import settle_aa, _inks_of
            settle_aa(f"{T.OUT}/{PEAK}-{hour}-app.png", y0=0.15, share=0.0004 if hour == "h21.00" else 0.0015,
                      extra=_inks_of(inks("night" if hour == "h21.00" else "noon")) +
                      [(214, 170, 140), (50, 46, 60), (60, 110, 170), (214, 80, 52), (230, 190, 60), (70, 60, 50),
                       (50, 52, 84), tuple(night.WINDOW[:3]), (60, 56, 62), (40, 36, 40), (50, 40, 34)])
            if mo.items:
                mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
