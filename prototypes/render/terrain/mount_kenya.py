"""Mount Kenya from the upper Mackinder Valley (Sirimon route) as a terrain poster.

references/mount-kenya/notes.md: Point Lenana (4,985 m) at the valley head on the left of the summit crown,
Batian and Nelion (5,199 m) nearer and higher on the right, all dark columnar rock with only thin ice in the
gullies (no snow cap); olive-brown tussock moorland walls; the flat valley floor full of giant groundsel groves,
furry Lobelia telekii columns and silver Helichrysum; Shipton's Camp (stone bunkhouse, green iron roof, tents).

Run: TERRAIN_OUT=<dir> nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \
     --with pyproj python mount_kenya.py [app] [wall]
"""
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
import motifs as M  # noqa: E402

LAND = dict(
    # no forest at 4,000 m: tussock moorland on every slope below 4,500 m, bare rock above; ice only in steep
    # shaded gullies high on Batian/Nelion (a snow line above the summit plus the slope rule keeps it thin)
    treeline=3000, forest_slope=8, grass_slope=58, grass_below=4500,
    snow=dict(line=5400, amp=60, wavelength_m=600, slope_lo=46, slope_max=58, slope_m_per_deg=20,
              sun_az=180, aspect_m=120, seed=17),
    haze_km=[2.0, 6.0, 20.0], mode=9, min_area=3000,
    flat_tone={2: 1, 3: 1},
    shade_clean=dict(area=0.01, elong=3.0, mats=[1]),
)

DAY = dict(
    # February noon: the sun high and a little south; the north faces we see in half-shade, edges lit
    sun_az=200, sun_alt=58, tone_edges=[0.5, 0.82],
    sky_grad=[(236, 232, 214), (186, 210, 228), (110, 160, 214), (56, 108, 186)], sky_stops=[0, 0.1, 0.45, 1],
    sky=[(236, 232, 214), (210, 222, 226), (176, 204, 228), (146, 184, 224), (118, 164, 216),
         (96, 144, 206), (76, 126, 196), (60, 110, 188)],
    haze=(176, 196, 214), haze_amt=[0.0, 0.1, 0.2, 0.3], snow_haze=0.1,
    pal=dict(snow=[(170, 186, 216), (222, 230, 242), (250, 250, 246)],
             rock=[(70, 62, 66), (110, 92, 84), (156, 128, 104)],          # grey-brown and rust columns
             forest=[(50, 70, 50), (66, 86, 56), (86, 104, 62)],
             grass=[(104, 98, 60), (138, 128, 74), (176, 160, 96)]),      # olive-brown tussock
    bank=(70, 74, 44), tuft=(150, 140, 84),
    cult=dict(trunk=(92, 76, 62), skirt=(132, 116, 96), ros=(70, 120, 60), ros_lit=(118, 160, 78),
              lob=(132, 150, 120), lob_lit=(176, 190, 160), heli=(196, 200, 188),
              wall=(150, 140, 124), wall_shade=(112, 104, 94), roof=(58, 112, 70), window=(40, 36, 36),
              tents=[(236, 190, 60), (220, 100, 50), (70, 130, 190)]),
)

NIGHT = dict(
    sun_az=200, sun_alt=50, tone_edges=[0.5, 0.82], moon_light=False,
    stars=True, star=(250, 246, 226), n_stars=150,
    sky=DAY["sky"], haze=(56, 70, 110), haze_amt=[0.0, 0.14, 0.26, 0.36], snow_haze=0.2,
    pal=dict(snow=[(0, 0, 0)] * 3, rock=[(0, 0, 0)] * 3, forest=[(0, 0, 0)] * 3, grass=[(0, 0, 0)] * 3),
    moon=(140.0, 40.0, 10.0), moon_xy=(0.84, 0.13),
    bank=(14, 16, 32), tuft=(26, 28, 50),
    # headlamps climbing toward Lenana from Shipton's for the sunrise (from about 02:00; a few early ones)
    lights=dict(n=0, clusters=0, colour=(255, 214, 140)),
)
NIGHT = T.moonlit(NIGHT, tone_edges=[0.45, 0.78], moon_light=False, sun_az=200, sun_alt=50)
NIGHT = dict(NIGHT, pal=dict(NIGHT["pal"], grass=[(34, 34, 64), (46, 46, 80), (60, 60, 98)],
                             rock=[(36, 34, 70), (64, 62, 108), (104, 102, 156)]),
             cult=dict(trunk=(22, 20, 38), skirt=(36, 34, 58), ros=(30, 40, 62), ros_lit=(60, 72, 104),
                       lob=(54, 60, 92), lob_lit=(90, 96, 136), heli=(100, 104, 140),
                       wall=(52, 50, 80), wall_shade=(38, 36, 64), roof=(28, 44, 60), window=(255, 204, 130),
                       tents=[(255, 200, 120), (240, 150, 90), (120, 140, 200)]))

DUSK = dict(
    sun_az=255, sun_alt=6, tone_edges=[0.3, 0.6],
    sky=[(252, 206, 156), (246, 184, 150), (226, 164, 160), (196, 150, 172), (160, 136, 178),
         (128, 120, 176), (98, 102, 166), (78, 86, 152)],
    sky_inks=[(252, 206, 156), (232, 166, 158), (180, 148, 180), (124, 126, 184)],
    haze=(186, 156, 176), haze_amt=[0.0, 0.12, 0.24, 0.34], snow_haze=0.25,
    pal=dict(snow=[(150, 132, 180), (244, 196, 184), (255, 230, 206)],
             rock=[(70, 52, 78), (132, 84, 92), (190, 120, 100)],
             forest=[(44, 40, 62), (56, 50, 70), (70, 62, 80)],
             grass=[(74, 62, 72), (110, 88, 82), (150, 116, 94)]),
    bank=(42, 34, 50), tuft=(90, 70, 74),
    cult=dict(trunk=(52, 40, 50), skirt=(86, 66, 70), ros=(60, 74, 62), ros_lit=(120, 120, 84),
              marsh=(92, 96, 76), stream=(214, 176, 184),
              lob=(104, 100, 112), lob_lit=(170, 150, 140), heli=(200, 180, 176),
              wall=(140, 112, 112), wall_shade=(100, 80, 90), roof=(60, 92, 76), window=(40, 30, 40),
              tents=[(240, 180, 90), (226, 110, 70), (90, 120, 180)]),
)


def groundsel(dr, x, yb, h, c, rng):
    """Dendrosenecio: a fat shaggy column (dead-leaf skirt), 1-3 stout arms, each topped by a big domed rosette."""
    tw = h * 0.2
    narms = int(rng.integers(1, 4))
    fork = yb - h * rng.uniform(0.5, 0.62)
    dr.rectangle([x - tw / 2, fork, x + tw / 2, yb], fill=c["skirt"])
    dr.rectangle([x + tw * 0.1, fork, x + tw / 2, yb], fill=c["trunk"])
    tops = [(x, yb - h * 0.86)] if narms == 1 else []
    if narms >= 2:
        sp = h * 0.2
        tops = [(x - sp, yb - h * rng.uniform(0.78, 0.9)), (x + sp, yb - h * rng.uniform(0.82, 0.96))]
        if narms == 3:
            tops.append((x + rng.uniform(-0.05, 0.05) * h, yb - h))
    aw = tw * 0.75
    for tx, ty in tops:                                   # arms: thick, clamped below their rosette
        dr.polygon([(x - aw / 2, fork + aw), (x + aw / 2, fork + aw), (tx + aw / 2, ty), (tx - aw / 2, ty)],
                   fill=c["skirt"])
    for tx, ty in tops:
        r = h * 0.17
        dr.ellipse([tx - r, ty - r * 0.75, tx + r, ty + r * 0.55], fill=c["ros"])
        dr.ellipse([tx - r * 0.75, ty - r * 0.75, tx + r * 0.35, ty + r * 0.05], fill=c["ros_lit"])


def lobelia(dr, x, yb, h, c):
    """Lobelia telekii: a blunt furry column, widest in the middle, round top."""
    w = h * 0.22
    ys = np.linspace(0, 1, 16)
    half = w / 2 * (0.55 + 0.45 * np.sin(np.pi * np.clip(ys * 1.1, 0, 1)))
    left = [(x - hw, yb - y * h) for y, hw in zip(ys, half)]
    right = [(x + hw, yb - y * h) for y, hw in zip(ys[::-1], half[::-1])]
    dr.polygon(left + right, fill=c["lob"])
    dr.polygon([(x - hw * 0.6, yb - y * h) for y, hw in zip(ys, half)] +
               [(x, yb - y * h) for y in ys[::-1]], fill=c["lob_lit"])


def extras(style):
    c = style["cult"]
    night = bool(style.get("stars"))

    def f(img, sc, lab, ss):
        W, H = img.size
        L = lab.astype(np.int32)
        mat = np.where((L >= 1) & (L < T.SKY0) & (L != T.WATER_L), (L - 1) // (3 * T.NH), -1)
        a = np.asarray(img).copy()
        a0 = a.copy()
        rng0 = np.random.default_rng(7)
        hh = np.nan_to_num(sc.h, nan=0)
        # columnar rock: broad vertical organ pipes on the high rock (a lit edge strip on each pipe), widths vary
        rock = (mat == T.ROCK) & (hh > 4750) & (np.nan_to_num(sc.dist, nan=1e9) < 7000)
        x, cols = 0, np.zeros(W, np.int8)
        clen = np.zeros(W)
        while x < W:
            w = int(rng0.uniform(7, 16) * H / 820)
            if rng0.random() < 0.55:
                cols[x:x + max(2, w // 3)] = 1                # a lit pipe edge
            elif rng0.random() < 0.5:
                cols[x:x + max(2, w // 2)] = -1               # a dark couloir
            clen[x:x + w] = rng0.uniform(0.05, 0.2) * H       # each pipe runs down from the crest, own length
            x += w
        rtop = np.argmax(rock, axis=0)
        inpipe = np.arange(H)[:, None] < (rtop + clen)[None, :]
        lit = rock & (cols[None, :] == 1) & inpipe
        drk = rock & (cols[None, :] == -1) & inpipe
        a[lit] = np.clip(a[lit].astype(int) * 1.14 + 6, 0, 255).astype(np.uint8)
        a[drk] = (a[drk].astype(int) * 0.84).astype(np.uint8)
        # thin ice in a few couloirs: pale streaks hanging from notches in the upper rock (no snow cap)
        icecol = np.zeros(W, bool)
        for _ in range(9):
            x0 = int(rng0.uniform(0.3, 0.95) * W)
            icecol[x0:x0 + int(rng0.uniform(2, 4) * H / 820)] = True
        top = np.argmax(rock, axis=0)
        yy = np.arange(H)[:, None]
        ice = rock & icecol[None, :] & (yy > top[None, :] + 0.02 * H) & (yy < top[None, :] + 0.09 * H)
        if style.get("ice_streaks"):                       # off: they read as white sticks on the face
            a[ice] = np.asarray(style["pal"]["snow"][1], np.uint8)
        # c22 (lead: "the moorland is one flat olive plane with speckle dots"): the moor repainted in value steps by
        # depth (far wall hazier/lighter, near floor deeper), lit/shade voted from the DEM over ~4% of the width
        from scipy import ndimage as ndi
        dist = np.nan_to_num(sc.dist, nan=1e9)
        moor = mat == T.GRASS
        li = L - 1
        tone = np.where(moor, (li // T.NH) % 3, 0)
        gp, hz = style["pal"]["grass"], style["haze"]

        def mx(p, q, t):
            return tuple(int(round(p[i] * (1 - t) + q[i] * t)) for i in range(3))
        kk = max(3, int(0.04 * W))
        litv = ndi.uniform_filter(((tone == 2) & moor).astype(np.float32), kk, mode="nearest")
        shv = ndi.uniform_filter(((tone < 2) & moor).astype(np.float32), kk, mode="nearest")
        is_lit = litv > shv
        zones = [(dist >= 3500, mx(gp[1], hz, 0.22), mx(gp[2], hz, 0.22)),
                 ((dist >= 1700) & (dist < 3500), mx(gp[1], gp[0], 0.3), mx(gp[1], gp[2], 0.45)),
                 (dist < 1700, mx(gp[0], gp[1], 0.35), gp[1])]
        for zsel, sh_c, lit_c in zones:
            a[moor & zsel & ~is_lit] = sh_c
            a[moor & zsel & is_lit] = lit_c
        a0[moor] = a[moor]
        sc.paint_base = a0                               # trail exporter: the moor repaint is land
        # groundsel stands on the far walls: dense groups of small stems with dark rosette tops (not dots)
        grass = moor & (np.arange(H)[:, None] < 0.77 * H)
        ys, xs = np.nonzero(grass)
        stands = []
        if len(ys):
            for ci in rng0.choice(len(ys), size=min(len(ys), 16), replace=False):
                cy, cx = ys[ci], xs[ci]
                for _ in range(int(rng0.integers(18, 46))):
                    yy_ = int(cy + rng0.normal(0, 0.008 * H))
                    xx_ = int(cx + rng0.normal(0, 0.025 * W))
                    if 0 <= yy_ < H and 0 <= xx_ < W and grass[yy_, xx_]:
                        stands.append((yy_, xx_))
        from PIL import Image as _I
        img = _I.fromarray(a)
        dr = ImageDraw.Draw(img)
        rng = np.random.default_rng(31)
        rs = np.random.default_rng(77)
        moor_d = moor
        # the stream from the valley head down the floor, its marsh of brighter sedge round it (wider near us)
        sky_c = style["sky"]
        wat_c = c.get("stream", mx(sky_c[3], gp[0], 0.25) if not night else (92, 100, 164))
        marsh_c = c.get("marsh", mx(gp[1], (70, 120, 60), 0.45) if not night else mx(gp[1], (30, 50, 70), 0.3))
        sp = []
        for i in range(60):
            u = i / 59
            y = (0.7 + 0.31 * u) * H
            x = (0.47 - 0.07 * u + 0.04 * np.sin(u * 8.0) * (0.3 + u)) * W
            sp.append((x, y, u))
        # marsh: one continuous sedge ribbon along the stream, its width wandering (c22: lenses read as blobs)
        wob = [0.75 + 0.5 * rs.random() for _ in sp]
        wob = np.convolve(np.array(wob), np.ones(5) / 5, mode="same")
        left, right = [], []
        for (x, y, u), wv in zip(sp, wob):
            hw = (0.012 + 0.05 * u) * W * wv
            left.append((x - hw, y))
            right.append((x + hw * (0.8 + 0.3 * np.sin(u * 7)), y))
        poly = left + right[::-1]
        mk = _I.new("L", (W, H), 0)
        ImageDraw.Draw(mk).polygon(poly, fill=255)
        mk_a = (np.asarray(mk) > 127) & moor_d
        a_m = np.asarray(img).copy()
        a_m[mk_a] = np.asarray(marsh_c, np.uint8)
        img = _I.fromarray(a_m)
        dr = ImageDraw.Draw(img)
        for x, y, u in sp[:0]:
            if rs.random() < 0.55:
                rw, rh = (0.02 + 0.06 * u) * W * rs.uniform(0.6, 1.3), (0.004 + 0.012 * u) * H
                if 0 <= int(y) < H and 0 <= int(x) < W and moor_d[int(y), int(x)]:
                    dr.ellipse([x - rw, y - rh, x + rw, y + rh], fill=marsh_c)
        for j in range(len(sp) - 1):
            x0, y0, u = sp[j]
            x1, y1, _ = sp[j + 1]
            wdt = max(2, int((0.002 + 0.02 * u ** 1.3) * H))
            if 0 <= int(y0) < H and 0 <= int(x0) < W and moor_d[int(y0), int(x0)]:
                dr.line([(x0, y0), (x1, y1)], fill=wat_c, width=wdt)
                if u > 0.3:
                    dr.line([(x0 - wdt * 0.2, y0 - wdt * 0.3), (x1 - wdt * 0.2, y1 - wdt * 0.3)],
                            fill=mx(wat_c, (255, 255, 255), 0.35 if not night else 0.15), width=max(1, wdt // 3))
        # tussock grass on the floor: small domes in 3 tones, rows growing with depth (none on the far walls)
        tus = [mx(gp[0], gp[1], 0.2), gp[1], mx(gp[1], gp[2], 0.6)]
        y = 0.70 * H
        while y < 0.975 * H:
            u = (y - 0.7 * H) / (0.275 * H)
            r = (0.002 + 0.008 * u) * H
            for _ in range(int(W / (r * 12))):
                x = rs.uniform(0, W)
                if not (0 <= int(y) < H and moor_d[int(y), int(min(W - 1, x))]):
                    continue
                if abs(x - np.interp(y, [p[1] for p in sp], [p[0] for p in sp])) < (0.03 + 0.06 * u) * W:
                    continue                                # keep the stream and marsh clear
                rr = r * rs.uniform(0.7, 1.3)
                dr.pieslice([x - rr * 1.4, y - rr, x + rr * 1.4, y + rr], 180, 360, fill=tus[0])
                dr.pieslice([x - rr * 1.1, y - rr * 0.8, x + rr * 0.6, y + rr * 0.6], 180, 360, fill=tus[2])
            y += r * 2.2 * rs.uniform(0.9, 1.3)
        # groundsel stands: stems + dark rosettes, far first
        ros = c.get("rosette", mx(c["trunk"], (40, 70, 40), 0.5))
        for yy_, xx_ in sorted(stands):
            s_ = max(2.0, H / 820 * (2.0 + 3.0 * (yy_ / H - 0.45)))
            dr.rectangle([xx_ - s_ * 0.18, yy_ - s_ * 1.6, xx_ + s_ * 0.18, yy_], fill=c["trunk"])
            dr.ellipse([xx_ - s_ * 0.55, yy_ - s_ * 2.1, xx_ + s_ * 0.55, yy_ - s_ * 1.4], fill=ros)
        # valley floor groves: far (small, many) to near (big, few), drawn far first; px size grows with depth
        for yb0, n, h0 in [(0.80, 26, 0.035), (0.86, 16, 0.06), (0.93, 9, 0.1)]:
            for _ in range(n):
                x = rng.uniform(0.0, 1.0) * W
                if 0.30 * W < x < 0.62 * W and yb0 < 0.9:        # keep the middle of the floor calm
                    continue
                yb = (yb0 + rng.uniform(-0.015, 0.015)) * H
                groundsel(dr, x, yb, h0 * H * rng.uniform(0.8, 1.2), c, rng)
            for _ in range(n // 3):
                x = rng.uniform(0.0, 1.0) * W
                lobelia(dr, x, (yb0 + rng.uniform(-0.01, 0.02)) * H, h0 * H * rng.uniform(0.5, 0.7), c)
            for _ in range(n // 2):
                x, yb = rng.uniform(0, 1) * W, (yb0 + rng.uniform(0, 0.03)) * H
                r = h0 * H * 0.18
                dr.ellipse([x - r, yb - r * 0.7, x + r, yb + r * 0.2], fill=c["heli"])
        # Shipton's Camp: stone bunkhouse with a green iron roof, tents round it, on the floor below the peaks
        M.stone_lodge(img, 0.55, 0.805, 0.06, c["wall"], c["wall_shade"], c["roof"], c["window"])
        for i, (tx, tc) in enumerate(zip((0.6, 0.625, 0.648), c["tents"])):
            th = 0.012 * H
            dr.polygon([(tx * W - th, 0.806 * H), (tx * W + th, 0.806 * H), (tx * W, 0.806 * H - th)], fill=tc)
        if night:                                          # headlamps on the way up to Lenana
            for k in range(7):
                u = k / 6.0
                hx, hy = (0.57 - 0.12 * u) * W, (0.76 - 0.2 * u) * H
                r = max(1.0, H / 600)
                dr.ellipse([hx - r, hy - r, hx + r, hy + r], fill=(255, 220, 150))
        img = T.shore_bank(img, style["bank"], 0.975, seed=5, tufts=False)
        return T.clumped_tufts(img, style["tuft"], 0.975, seed=5)
    return f


FRAME = dict(fov=38.0, exag=1.2, summit_x=0.36, summit_y=0.44)
# poster licence: the moorland walls within ~2.5 km of the eye lowered toward the valley floor (as Matterhorn's
# Riffelhorn), so the near right wall frames the valley instead of rising over the peaks
NEAR = dict(k=0.25, d1=1500.0, d2=3600.0)


def main():
    from matterhorn import NearFlat
    t0 = time.time()
    sc = T.Scene("mount-kenya", fov=FRAME["fov"], exag=FRAME["exag"], summit_x=FRAME["summit_x"],
                 summit_y=FRAME["summit_y"], dmax_km=40, d0=0.3)
    sc.D = NearFlat(sc.D, sc.view["lat"], sc.view["lon"], sc.h0 - 2.0 + 1.0, **NEAR)
    which = sys.argv[1:] or ["app", "wall"]
    if "app" in which:
        sc.cast(2560, 1640)
        T.render(sc, DAY, LAND, (1280, 820), 2, f"{T.OUT}/mount-kenya-h12.00-app.png", extras(DAY))
        T.render(sc, NIGHT, LAND, (1280, 820), 2, f"{T.OUT}/mount-kenya-h21.00-app.png", extras(NIGHT))
        print(f"app done {time.time() - t0:.0f}s")
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DUSK, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/mount-kenya.png", extras(DUSK))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
