"""Taranaki Maunga from the Pouākai Tarns (New Zealand), as a terrain poster.

references/taranaki/notes.md + ref-1 + _culture (New Zealand): the near-perfect steep cone alone in a pale humid
sky, warm grey-brown and rust scoria scored by radial gullies (light/shade stripes from the summit down), olive
subalpine scrub on the lower cone, only a few snow streaks in the top gullies (February); the tiny Pouākai tarn in
the lower middle holding the cone's inverted mirror, framed by a continuous sward of golden-orange red tussock,
bright moss at the water's edge, low dark leatherwood/Hebe shrubs on the far rim, mountain flax at the right, the
DOC timber boardwalk, two trampers kneeling at the far edge (ref-1), a kāhu (swamp harrier) overhead, a thin cloud
collar on the flank (ref-4). Built from _template.py on tlib. Night is designed: indigo moonlit cone (snow streaks
the brightest land), stars mirrored in the tarn, the trampers' headlamps.
The reflection is squeezed (poster licence, like aoraki.fold): the true mirror would put the summit below the
frame.
Run: cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \\
     --with scipy --with tifffile --with imagecodecs --with pyproj python taranaki.py [app] [wall] [fast]
"""
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402,F401

PEAK = "taranaki"
CULTURE = "nz_farm"     # (wild view: no buildings in frame; DOC boardwalk and trampers only)
SUN = "left"            # February late morning: sun from the north-east behind-left, raking the cone's east ribs

FRAME = dict(fov=34.0, exag=1.32, summit_x=0.60, summit_y=0.19, dmax_km=40, d0=2500.0)

LAND = dict(
    treeline=1050, forest_slope=60, grass_slope=60, grass_below=1650,
    snow=dict(line=2390, amp=60, wavelength_m=500, slope_lo=26, slope_max=40, slope_m_per_deg=20,
              sun_az=40, aspect_m=160, seed=7),
    haze_km=[2.0, 6.0, 14.0], mode=9, min_area=600, lake_max_m=0,
    tone_smooth=dict(k=0.03, mats=[T.ROCK, T.GRASS]),
)
MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_cedar", grass="moor")


def day_style(tod="noon"):
    return dict(
        sun_az=95, sun_alt=48, tone_edges=[0.5, 0.8],
        sky_grad=[(232, 238, 236), (190, 220, 236), (122, 178, 224), (70, 132, 204)], sky_stops=[0, 0.14, 0.5, 1],
        sky=[(232, 238, 236)] * 8, haze=(184, 204, 218), haze_amt=[0.0, 0.12, 0.26, 0.4], snow_haze=0.15,
        pal=dict(P.style_pal(tod, **MATS),
                 rock=[(124, 100, 92), (170, 140, 120), (210, 184, 158)] if tod == "noon" else
                 P.style_pal(tod, **MATS)["rock"]),
        water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230),
        bank=P.RAMPS[tod]["moor"][0], tuft=P.RAMPS[tod]["moor"][0], tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 20.0, 11.0), moon_xy=(0.84, 0.13)),
                  moon_light=False, tod="night")


def inks(tod):
    if tod == "night":
        return dict(
            tus=[(24, 22, 46), (36, 34, 62), (56, 52, 88)], moss=(28, 44, 62), shrub=[(14, 18, 38), (24, 30, 54)],
            flax=[(16, 26, 44), (28, 42, 62)], water=(30, 40, 84), wmix=0.55, wdark=0.82, glint=(200, 206, 236),
            wood=[(52, 46, 70), (80, 72, 100)], coat=[(70, 50, 90), (50, 64, 100)], gully=(40, 36, 70),
            rib=(96, 96, 140), snow=(176, 182, 222), cloud=[(60, 62, 110), (84, 86, 136), (110, 112, 160)], floor=(44, 46, 80))
    return dict(
        tus=[(122, 66, 30), (168, 104, 44), (222, 168, 84)], moss=(112, 150, 54), shrub=[(46, 62, 40), (78, 96, 52)],
        flax=[(40, 66, 46), (74, 104, 62)], water=(96, 150, 184), wmix=0.3, wdark=0.86, glint=(252, 252, 244),
        wood=[(120, 92, 66), (172, 140, 100)], coat=[(214, 70, 56), (236, 236, 228)], gully=(140, 112, 100),
        rib=(222, 198, 172), snow=(246, 248, 250), cloud=[(200, 208, 220), (232, 236, 242), (252, 252, 250)], floor=(104, 92, 72))


# --------------------------------------------------------------------------------------------------- shape kit
def tussock(dr, x, yb, h, ik, rng, lean=0.0, n=None):
    """A red tussock clump: a fan of long tapered blades, shade blades behind, lit blades in front."""
    t = ik["tus"]
    n = n or int(6 + h / 10)
    w = h * 0.55
    for layer_, col in ((0, t[0]), (1, t[1]), (2, t[2])):
        for _ in range(max(3, n // (3 - layer_ if layer_ < 2 else 2))):
            bx = x + rng.uniform(-w * 0.35, w * 0.35)
            ang = rng.uniform(-0.9, 0.9) + lean
            L = h * rng.uniform(0.6, 1.0) * (1.0 if layer_ else 1.05)
            tx, ty = bx + np.sin(ang) * L, yb - np.cos(ang) * L * 0.95
            bw = max(3.0, h * 0.06)
            dr.polygon([(bx - bw, yb), (bx + bw, yb), (tx, ty)], fill=col)


def shrub(dr, x, yb, w, ik, rng):
    """Leatherwood / Hebe: a low ragged dome of small lumps, lit cap on the sun (left) side."""
    s = ik["shrub"]
    for k in range(5):
        cx = x + rng.uniform(-0.35, 0.35) * w
        r = w * rng.uniform(0.18, 0.3)
        dr.ellipse([cx - r, yb - r * 1.5, cx + r, yb + r * 0.2], fill=s[0])
    for k in range(3):
        cx = x - w * 0.15 + rng.uniform(-0.2, 0.1) * w
        r = w * rng.uniform(0.12, 0.18)
        dr.ellipse([cx - r, yb - w * 0.34 - r, cx + r, yb - w * 0.34 + r * 0.6], fill=s[1])


def flax(dr, x, yb, h, ik, rng):
    """Mountain flax (Phormium cookianum): a fan of long strap leaves arching out, two greens, a flower stalk."""
    f = ik["flax"]
    for k in range(11):
        ang = -1.0 + 2.0 * k / 10 + rng.uniform(-0.08, 0.08)
        L = h * (0.7 + 0.3 * np.cos(ang))
        tx, ty = x + np.sin(ang) * L, yb - np.cos(ang) * L * 0.9
        mx, my = x + np.sin(ang) * L * 0.5, yb - np.cos(ang) * L * 0.6
        bw = h * 0.035
        dr.polygon([(x - bw, yb), (mx - bw, my), (tx, ty), (mx + bw, my), (x + bw, yb)], fill=f[k % 2])
    dr.line([(x + h * 0.05, yb - h * 0.2), (x + h * 0.12, yb - h * 1.3)], fill=f[0], width=max(2, int(h * 0.03)))


def boardwalk(dr, pts, ik):
    """The DOC boardwalk: timber planks on the tussock, a lit deck and a dark edge (pts: (x, y, w))."""
    wd = ik["wood"]
    for (x0, y0, w0), (x1, y1, w1) in zip(pts[:-1], pts[1:]):
        dr.polygon([(x0 - w0 / 2, y0), (x1 - w1 / 2, y1), (x1 + w1 / 2, y1), (x0 + w0 / 2, y0)], fill=wd[1])
        dr.polygon([(x0 + w0 / 2, y0), (x1 + w1 / 2, y1), (x1 + w1 / 2, y1 + w1 * 0.08),
                    (x0 + w0 / 2, y0 + w0 * 0.08)], fill=wd[0])
        n = int(abs(y0 - y1) / max(3, w1 * 0.16))
        for k in range(1, n):
            u = k / n
            xa, ya, wa = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, w0 + (w1 - w0) * u
            dr.line([(xa - wa / 2, ya), (xa + wa / 2, ya)], fill=wd[0], width=max(1, int(wa * 0.03)))


# --------------------------------------------------------------------------------------------------- the scene
def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"

    def f(img, sc, lab, ss):
        W, H = img.size
        ik = inks(tod)
        rng = np.random.default_rng(11)
        L = lab.astype(np.int32)
        terr = (L >= 1) & (L < T.WATER_L)
        skym = L >= T.SKY0
        rows = np.nonzero(terr.any(axis=1))[0]
        sy = int(rows[0]) if len(rows) else int(0.2 * H)
        sx = int(np.mean(np.nonzero(terr[sy])[0])) if len(rows) else int(0.6 * W)
        # (a) radial gullies: thin light/shade stripes from the summit down the upper cone (ref-1: the
        # mountain's most recognisable texture); a stripe per angle with seeded width, on rock/scree only
        arr = np.asarray(img).copy()
        yy, xx = np.mgrid[0:H, 0:W]
        dy = (yy - sy).astype(np.float32)
        dx = (xx - sx).astype(np.float32)
        ang = np.arctan2(dx, np.maximum(dy, 1.0))
        rad = np.hypot(dx, dy) / H
        ph = np.random.default_rng(3).uniform(0, 6.28, 4)
        # c3: broad, uneven ribs that start below the summit (a fan of hairline spokes read as a sunburst)
        base_w = np.sin(ang * 30 + ph[0] + 1.2 * np.sin(rad * 7 + ph[1]) + 0.6 * np.sin(ang * 7 + ph[3]))
        wav = base_w + 0.45 * np.sin(ang * 63 + ph[2] + 2.0 * rad)
        cone = terr & (rad > 0.035) & (rad < 0.34) & (dy > 0)
        fade = np.clip(1.0 - rad / 0.34, 0, 1) * np.clip((rad - 0.035) / 0.05, 0, 1)
        g = cone & (wav > 1.25 - 0.3 * fade) & (fade > 0.05)
        r_ = cone & (wav < -1.25 + 0.25 * fade) & (rad < 0.24) & (fade > 0.05)
        # February: a few white snow streaks in the top gullies, just right of the summit (ref-1)
        sn = terr & (rad > 0.012) & (rad < 0.075) & (ang > 0.08) & (ang < 0.7) & (base_w > 0.975)
        from scipy import ndimage as _ndi
        op = np.ones((3, 3), bool)
        g, r_, sn = (_ndi.binary_opening(m_, structure=op) for m_ in (g, r_, sn))   # no sub-2-px slivers
        arr[g] = np.array(ik["gully"], np.uint8)
        arr[r_ & ~g] = np.array(ik["rib"], np.uint8)
        arr[sn] = np.array(ik["snow"], np.uint8)
        img = Image.fromarray(arr)
        sc.paint_base = np.asarray(img).copy()
        before = np.asarray(img).copy()

        # (b) cloud collar on the flank (ref-4): thin crisp wisps across the cone's middle, own layer
        lay = mo.layer(img)
        sky.wisps(lay, 0.08 * W, 0.98 * W, sy + 0.30 * H, ik["cloud"], n=3, length=(220, 420), thick=(10, 18),
                  slope=-0.02, seed=4, sun=SUN)
        img = mo.mark("cloud-collar", lay, img, dict(kind="drift", period_s=120, path=dict(dx=0.04)), depth="hero")
        dr = ImageDraw.Draw(img)

        # (c) the near ground: the far tussock rim hides the basin and the forest; then the tarn
        def rim(x):
            u = x / W
            return H * (0.655 + 0.008 * np.sin(u * 7.3 + 1) + 0.004 * np.sin(u * 23) - 0.01 * np.exp(-((u - 0.95) / 0.1) ** 2))
        xs = np.linspace(0, W, 120)
        t = ik["tus"]
        dr.polygon([(x, rim(x)) for x in xs] + [(W, H), (0, H)], fill=t[1])
        # c3 (value bands): the near bank in shade, so the foot is darker than the far cone
        dr.polygon([(x, H * (0.86 + 0.02 * np.sin(x / W * 5))) for x in xs] + [(W, H), (0, H)], fill=t[0])
        # sward bands: lit far rim strip, shade bands lower (value bands for depth)
        dr.polygon([(x, rim(x)) for x in xs] + [(x, rim(x) + 0.012 * H) for x in xs[::-1]], fill=t[2])
        # shrubs on the far rim (low dark leatherwood/Hebe, ragged)
        for k in range(26):
            x = rng.uniform(0, W)
            if abs(x - sx) < 0.04 * W:
                continue
            shrub(dr, x, rim(x) + 0.004 * H, rng.uniform(0.018, 0.04) * W, ik, rng)
        # the tarn: lower middle, an irregular rounded outline (ref-1)
        axis = lambda x: rim(x) + 0.03 * H                                           # noqa: E731
        tx0, tx1 = 0.14 * W, 0.93 * W
        top_pts, bot_pts = [], []
        for x in np.linspace(tx0, tx1, 60):
            u = (x - tx0) / (tx1 - tx0)
            top_pts.append((x, axis(x) + 0.004 * H * np.sin(u * 17)))
            bot = axis(x) + (0.30 * np.sin(np.pi * u) ** 0.6 - 0.04 * u) * H + 0.008 * H * np.sin(u * 11)
            bot_pts.append((x, max(axis(x) + 0.01 * H, min(0.95 * H, bot))))
        tm = Image.new("L", (W, H), 0)
        ImageDraw.Draw(tm).polygon(top_pts + bot_pts[::-1], fill=255)
        wat = np.asarray(tm) > 127
        # mirror: squeezed (k) about the far shore row; source = the cone + sky before the foreground
        k = 0.62
        ys, xw = np.nonzero(wat)
        ax_row = np.array([axis(x) for x in range(W)])
        src = np.clip(ax_row[xw] - (ys - ax_row[xw]) / k - 0.035 * H, 0, H - 1).astype(int)
        mir = before[src, xw].astype(np.float32)
        wcol = np.array(ik["water"], np.float32)
        mir = (mir * (1 - ik["wmix"]) + wcol * ik["wmix"]) * ik["wdark"]
        # the shallow pale silt floor shows through toward the near edge (ref-1)
        depth = np.clip((ys - ax_row[xw]) / (0.3 * H), 0, 1)
        mir = mir * (1 - 0.25 * depth[:, None]) + np.array(ik["floor"], np.float32) * 0.25 * depth[:, None]
        # c3 (check.py inks 51): posterize the mirror into 2 sky + 4 land water inks (mean colour per bin), so
        # the reflection does not double the scene's ink count
        src_sky = L[src, xw] >= T.SKY0
        lum = mir.mean(axis=1)
        out = mir.copy()
        for sel, nb in ((src_sky, 2), (~src_sky, 4)):
            if not sel.any():
                continue
            qs = np.quantile(lum[sel], np.linspace(0, 1, nb + 1)[1:-1])
            bi = np.digitize(lum, qs)
            for b in range(nb):
                m_ = sel & (bi == b)
                if m_.any():
                    out[m_] = mir[m_].mean(axis=0)
        mir = out
        a = np.asarray(img).copy()
        a[ys, xw] = np.clip(mir, 0, 255).astype(np.uint8)
        img = Image.fromarray(a)
        dr = ImageDraw.Draw(img)
        # moss lip round the water (bright green cushions at the edge)
        dr.line(top_pts, fill=ik["moss"], width=max(2, int(0.006 * H)))
        dr.line(bot_pts, fill=ik["moss"], width=max(3, int(0.01 * H)))
        # glints on the water (motion)
        lay = mo.layer(img)
        dl = ImageDraw.Draw(lay)
        for j in range(14):
            gx = rng.uniform(tx0 + 0.08 * W, tx1 - 0.08 * W)
            gy = rng.uniform(axis(gx) + 0.03 * H, axis(gx) + 0.22 * H)
            if not wat[int(min(H - 1, gy)), int(gx)]:
                continue
            gl = rng.uniform(0.01, 0.025) * W
            dl.rectangle([gx - gl, gy, gx + gl, gy + max(2, 0.0025 * H)], fill=ik["glint"] + (200,))
        img = mo.mark("tarn-shimmer", lay, img, dict(kind="glint", period_s=5), depth="water")
        dr = ImageDraw.Draw(img)
        # trampers kneeling at the far edge (ref-1), left of the summit's mirror axis
        heads = []
        for j, (px, hh) in enumerate(((0.44, 0.04), (0.475, 0.044))):
            yb = axis(px * W) - 0.002 * H
            life.person(img, px * W, yb, hh * H, ik["coat"][j], pack=ik["coat"][1 - j], face=1)
            heads.append((px * W, yb - hh * H * 0.9))
        dr = ImageDraw.Draw(img)
        # the boardwalk: from the bottom right up over the sward toward the far rim
        bw = [(0.97 * W, 1.01 * H, 0.15 * W), (0.9 * W, 0.86 * H, 0.08 * W), (0.86 * W, 0.74 * H, 0.04 * W),
              (0.84 * W, rim(0.84 * W) + 0.02 * H, 0.018 * W)]
        boardwalk(dr, bw, ik)
        # foreground tussock framing the tarn on both sides and along the near edge (front-most, big)
        for x, yb, h in ((0.03, 0.83, 0.2), (0.09, 0.9, 0.24), (0.15, 0.98, 0.2), (0.22, 1.0, 0.16),
                         (0.42, 1.01, 0.1), (0.75, 0.97, 0.2), (0.81, 0.93, 0.22), (0.86, 0.99, 0.2),
                         (0.99, 0.82, 0.22), (0.05, 0.72, 0.1), (0.95, 0.7, 0.09)):
            tussock(dr, x * W, yb * H, h * H, ik, rng, lean=0.12)
        for k in range(8):
            x = rng.uniform(0, W)
            yb = rng.uniform(0.7, 0.8) * H
            if wat[int(min(H - 1, yb)), int(min(W - 1, x))]:
                continue
            tussock(dr, x, yb, rng.uniform(0.05, 0.08) * H, ik, rng, n=9)
        flax(dr, 0.995 * W, 1.0 * H, 0.26 * H, ik, rng)
        flax(dr, 0.02 * W, 1.0 * H, 0.16 * H, ik, rng)
        # (d) life overhead and night lights
        if not is_night:
            lay = mo.layer(img)
            life.bird(lay, 0.82 * W, 0.12 * H, 20 * ss, (70, 50, 40))
            img = mo.mark("kahu", lay, img, dict(kind="cross", period_s=30, path=[[0.7, 0.16], [1.05, 0.08]]),
                          depth="sky")
        else:
            lay = mo.layer(img)
            dl = ImageDraw.Draw(lay)
            for (px, py) in heads:
                r = 0.005 * H
                dl.ellipse([px - 3 * r, py - 2 * r, px + 3 * r, py + 2 * r], fill=tuple(night.GLOW[:3]) + (150,))
                dl.ellipse([px - r, py - r, px + r, py + r], fill=tuple(night.WINDOW[:3]) + (255,))
            img = mo.mark("headlamps", lay, img, dict(kind="twinkle", period_s=3), depth="foreground")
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
            # c3 (check.py specks 3589 from AA slivers at tussock blade edges): snap off-ink pixels of the
            # foreground band to a neighbouring ink (arthurs_seat.settle_aa), keeping every scene ink
            from arthurs_seat import settle_aa, _inks_of
            settle_aa(f"{T.OUT}/{PEAK}-{hour}-app.png", y0=0.64, share=0.0004,
                      extra=_inks_of(inks("night" if hour == "h21.00" else "noon")) +
                      [(214, 170, 140), (50, 46, 60), tuple(night.WINDOW[:3]), (70, 50, 40)])
            if mo.items:
                mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
