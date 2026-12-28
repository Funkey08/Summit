"""Kazbek from Stepantsminda (Elijah church, Greater Caucasus, Georgia) as a terrain screen print (tlib, STYLE.md).

references/kazbek/notes.md + ref-1..6, references/_culture/notes.md (kazbek): Kazbek's broad white volcanic cone
upper right with red-brown andesite ribs, the lower snowy Kazbek massif to the left; the Gergeti Trinity Church
(Tsminda Sameba, 14th c.: grey stone cross-dome church with a tall drum and conical roof, separate bell tower) alone
on the crest of its green ridge with dark pine plantation and birch below; July hay meadows with flowers in the
foreground and a crooked Caucasian birch at the right edge; Gergeti's stone/block houses with red, green, blue and
silver tin roofs at the frame foot; cows; a 4x4 on the church road; griffon vultures; the midday cloud belt on the
cone's lower flanks.

Motion (tlib.motion): cloud belt drift, 4x4 cross, vultures cross, cows sway (day); window twinkle (night).
Run: TERRAIN_OUT=... nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs \\
     --with pyproj python kazbek.py [app|noon] [wall]
"""
import math
import os
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from geo import elevation_angle, inverse  # noqa: E402
from tlib import forests, grain, kit, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "kazbek"
CULTURE = "caucasus"
SUN = "left"                   # July late-morning sun from the south-south-east: ahead-left of a west-looking view

FRAME = dict(fov=float(os.environ.get("KZ_FOV", 42.0)), exag=float(os.environ.get("KZ_EXAG", 1.2)),
             summit_x=0.62, summit_y=float(os.environ.get("KZ_SY", 0.22)), dmax_km=40, d0=0.1)

LAND = dict(
    treeline=1200, forest_slope=40, grass_slope=30.0, grass_below=3000,
    snow=dict(line=float(os.environ.get("KZ_SNOW", 3450)), amp=float(os.environ.get("KZ_AMP", 140)),
              wavelength_m=1300, slope_lo=36, slope_max=60, slope_m_per_deg=24, sun_az=170, aspect_m=180, seed=21),
    haze_km=[1.5, 6.0, 14.0], mode=9, min_area=800,
    forest_smooth=dict(k=0.03, thr=0.5),
    tone_smooth=dict(k=0.04, mats=[T.ROCK, T.GRASS]),
    shade_clean=dict(area=0.008, lit_area=0.003),
)
MATS = dict(snow="snow", rock="rock_volcanic", forest="forest_pine", grass="meadow_alpine")

ANDESITE = [(98, 66, 62), (138, 96, 82), (178, 134, 112)]          # red-brown / purple-grey andesite
MEADOW = [(70, 120, 60), (104, 152, 72), (146, 184, 96)]           # emerald July meadows
PINE = [(30, 58, 44), (46, 80, 56), (70, 104, 70)]
BIRCH = [(72, 108, 56), (104, 140, 70), (146, 176, 96)]
STONE = ["#9a948c", "#b0a898", "#8c8478"]                          # grey stone / rendered block
TIN = ["#b0423a", "#4e8a5a", "#4a74a8", "#b8bcc0", "#a8483a"]      # painted tin roofs


def day_style(tod="noon"):
    pal = P.style_pal(tod, **MATS)
    pal["rock"] = list(ANDESITE)
    pal["grass"] = list(MEADOW)
    pal["forest"] = list(PINE)
    return dict(
        sun_az=160, sun_alt=55, tone_edges=[0.50, 0.82],
        sky_grad=[(234, 232, 216), (180, 208, 230), (104, 156, 214), (54, 104, 190)], sky_stops=[0, 0.1, 0.45, 1],
        sky=[(234, 232, 216)] * 8, haze=(170, 186, 208), haze_amt=[0.0, 0.16, 0.34, 0.48], snow_haze=0.08,
        pal=pal, water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, n_stars=90, moon=(0.0, 20.0, 10.0), moon_xy=(0.86, 0.12)),
                  moon_light=False, tod="night")


def nightify(c):
    return P.mix((int(c[0] * 0.30), int(c[1] * 0.30), int(c[2] * 0.42) + 18), (40, 40, 92), 0.35)


def px_m(sc, d):
    return math.degrees(1.0 / d) * sc.ppy


def geo_px(sc, lat, lon):
    az, d = inverse(sc.view["lat"], sc.view["lon"], lat, lon)
    az, d = float(az), float(d)
    h = float(sc.D(np.array([lat]), np.array([lon]))[0])
    x = sc.W / 2 + ((az - sc.az_c + 180) % 360 - 180) * sc.ppx
    return x, sc.hy - float(elevation_angle(h, d, sc.h0)) * sc.ppy, d


def surface_y(land, x, y_hint, W):
    x = int(min(W - 1, max(0, x)))
    col = land[:, x]
    ys = np.nonzero(col[int(max(0, y_hint)):])[0]
    return float(y_hint + ys[0]) if len(ys) else float(y_hint)


def gergeti_church(dr, x, base, h, st, roof, sun="left", night=False):
    """Tsminda Sameba: long cross-dome nave with gabled arms, a tall drum with a conical roof over the crossing,
    the separate square bell tower to the left. Grey stone lit/shade planes, dark slate roofs. h = drum tip height."""
    L = 1 if sun == "left" else -1
    nave_w, nave_h = h * 1.25, h * 0.36
    x0, x1 = x - nave_w * 0.55, x + nave_w * 0.45
    dr.rectangle([x0, base - nave_h, x1, base], fill=st[1])
    dr.rectangle([x0, base - nave_h, x0 + nave_w * 0.22, base], fill=st[2] if L > 0 else st[0])   # west front
    dr.polygon([(x0 - h * 0.02, base - nave_h), (x1 + h * 0.02, base - nave_h), (x1 - h * 0.05, base - nave_h - h * 0.10),
                (x0 + h * 0.05, base - nave_h - h * 0.10)], fill=roof[1])
    # cross arm gable in the middle
    gx = x - nave_w * 0.05
    dr.rectangle([gx - h * 0.16, base - nave_h - h * 0.08, gx + h * 0.16, base], fill=st[2])
    dr.polygon([(gx - h * 0.2, base - nave_h - h * 0.08), (gx, base - nave_h - h * 0.24),
                (gx + h * 0.2, base - nave_h - h * 0.08)], fill=roof[2])
    # drum + cone
    dw = h * 0.17
    dt = base - h * 0.80
    dr.rectangle([gx - dw / 2, dt, gx + dw / 2, base - nave_h - h * 0.14], fill=st[1])
    dr.rectangle([gx - dw / 2, dt, gx - dw / 2 + dw * 0.45, base - nave_h - h * 0.14], fill=st[2] if L > 0 else st[0])
    dr.polygon([(gx - dw * 0.62, dt), (gx, base - h), (gx + dw * 0.62, dt)], fill=roof[1])
    dr.polygon([(gx - dw * 0.62, dt), (gx, base - h), (gx - dw * 0.1, dt)], fill=roof[2] if L > 0 else roof[0])
    # small window slits in the drum (lit at night)
    lit = []
    for k in (-0.22, 0.18):
        wx = gx + k * dw
        r = [wx - max(1, dw * 0.06), dt + h * 0.06, wx + max(1, dw * 0.06), dt + h * 0.16]
        dr.rectangle(r, fill=(40, 36, 40) if not night else (255, 214, 140))
        if night:
            lit.append(tuple(r))
    # bell tower, separate, to the left
    bx = x0 - h * 0.30
    bw = h * 0.20
    bt = base - h * 0.52
    dr.rectangle([bx - bw / 2, bt, bx + bw / 2, base], fill=st[1])
    dr.rectangle([bx - bw / 2, bt, bx - bw / 2 + bw * 0.45, base], fill=st[2] if L > 0 else st[0])
    dr.rectangle([bx - bw * 0.2, bt + h * 0.05, bx + bw * 0.2, bt + h * 0.15], fill=(36, 32, 36))     # belfry arch
    dr.polygon([(bx - bw * 0.62, bt), (bx, bt - h * 0.18), (bx + bw * 0.62, bt)], fill=roof[1])
    # low churchyard wall
    dr.rectangle([bx - bw, base - h * 0.06, x1 + h * 0.15, base], fill=st[0])
    return lit


def birch(dr, x, yb, h, ramp, nt, rng, s, lean=0.0):
    """Caucasian birch: a slim white trunk with dark marks, slightly crooked, and a loose crown of 4-6 small
    leaf clusters (lit on the sun side) instead of one dome (one dome read as a lollipop)."""
    tw = max(2 * s, h * 0.045)
    bark = (214, 212, 204) if not nt else (96, 96, 132)
    pts = [(x, yb), (x + lean * h * 0.4 + h * 0.02, yb - h * 0.45), (x + lean * h, yb - h * 0.85)]
    dr.line(pts, fill=bark, width=int(tw))
    for k in range(4):
        t = 0.15 + 0.17 * k
        mx = x + lean * h * t * 1.1
        my = yb - h * t
        dr.line([(mx - tw * 0.4, my), (mx + tw * 0.4, my)], fill=(40, 36, 40), width=max(1, int(tw * 0.25)))
    n = int(rng.integers(4, 7))
    for i in range(n):
        u = i / max(1, n - 1)
        cx = x + lean * h * (0.55 + 0.4 * u) + (u - 0.5) * h * 0.36 + rng.uniform(-0.05, 0.05) * h
        cy = yb - h * (0.50 + 0.42 * (1 - abs(u - 0.5) * 2)) + rng.uniform(-0.04, 0.04) * h
        r = h * rng.uniform(0.11, 0.16)
        dr.ellipse([cx - r, cy - r * 0.85, cx + r, cy + r * 0.85], fill=ramp[1])
        dr.ellipse([cx - r * 0.75, cy - r * 0.8, cx + r * 0.35, cy + r * 0.2], fill=ramp[2])
        dr.ellipse([cx - r * 0.2, cy + r * 0.1, cx + r, cy + r * 0.85], fill=ramp[0])


def extras(style, mo):
    tod = style.get("tod", "noon")
    nt = tod == "night"

    def tr(r):
        return [nightify(c) for c in r] if nt else list(r)

    def f(img, sc, lab, ss):
        W, H = img.size
        s = grain.scale_of(img)
        rng = np.random.default_rng(31)
        land = (lab < T.SKY0) & (lab != T.WATER_L)
        dist = np.nan_to_num(sc.dist, nan=1e9)
        hh = np.nan_to_num(sc.h, nan=1e9)
        from scipy import ndimage
        # (0) repaint (as damavand.py): the DEM's rock/grass patchwork on the near and middle slopes reads as
        # camouflage; vote light/shade per distance zone with a wide-x kernel into 3 tones of ONE family
        # (emerald meadow below a wavy altitude line, andesite above), hazed with distance; snow untouched.
        a = np.asarray(img).copy()
        lum = a[..., :3].astype(np.float32) @ np.array([0.3, 0.55, 0.15], np.float32)
        snowy = a[..., :3].min(axis=2) > (150 if nt else 196)
        bare = land & ~snowy
        zone = np.digitize(dist, [3500.0, 8500.0])
        k = max(5, int(0.08 * W))
        ky = max(3, int(0.012 * W))
        tone = np.zeros(lum.shape, np.float32)
        for z in range(3):
            m = (bare & (zone == z)).astype(np.float32)
            if m.sum() == 0:
                continue
            v = ndimage.uniform_filter(lum * m, (ky, k)) / np.maximum(ndimage.uniform_filter(m, (ky, k)), 1e-3)
            tone[zone == z] = v[zone == z]
        xs_ = np.arange(W)[None, :] / W
        hline = float(os.environ.get("KZ_HL", 2950)) + 160.0 * np.sin(xs_ * 15.0 + 0.7) + 80.0 * np.sin(xs_ * 37.0)
        rocky = bare & (hh > hline)
        haze = np.array(style["haze"], np.float32)
        for z, hz in ((0, 0.0), (1, 0.14), (2, 0.28)):
            mz = bare & (zone == z)
            if not mz.any():
                continue
            q = np.quantile(tone[mz], [0.33, 0.7])
            t3 = np.digitize(tone, q)
            for fam, sel in ((ANDESITE, rocky), (MEADOW, ~rocky)):
                ink = np.array(tr(fam), np.float32)
                if z in (0, 1):
                    ink = np.stack([ink[0] * 0.45 + ink[1] * 0.55, ink[1], ink[2]])
                for ti in range(3):
                    mm = mz & sel & (t3 == ti)
                    a[mm, :3] = (ink[ti] * (1 - hz) + haze * hz).astype(np.uint8)
        img = Image.fromarray(a)
        dr = ImageDraw.Draw(img)
        lit = []
        # (a) cloud belt on Kazbek's lower flanks (midday, ref-1/ref-2), behind nearer land
        if not nt and os.environ.get("KZ_BELT", "1") == "1":
            sxp, syp = sc.summit_x * W, sc.summit_y * H
            lay = mo.layer(img)
            belt_y = syp + float(os.environ.get("KZ_BELT_Y", 0.22)) * H
            near = land & (dist < 9000)
            sky.cloud_belt(lay, sxp + 0.10 * W, sxp + 0.48 * W, belt_y, 0.025 * H,
                           [(196, 204, 218), (228, 232, 240), (250, 250, 252)], sun=SUN, seed=7, lobe=20, near=near)
            img = mo.mark("cloud-belt", lay, img, dict(kind="drift", period_s=120, path=dict(dx=0.04)), depth="sky")
            dr = ImageDraw.Draw(img)
        # (b) Gergeti Trinity Church on its ridge crest, x3.5 poster licence (the landmark)
        cx, cy, cd = geo_px(sc, 42.66231, 44.62021)
        cy = surface_y(land, cx, cy - 40 * s, W)
        ch = 34.0 * px_m(sc, cd) * 3.5
        st = tr(P.ramp(STONE[1], 3, 0.12, 0.06)) if not nt else [P.mix(c, (60, 56, 90), 0.35) for c in P.ramp("#d8c49a", 3, 0.12, 0.06)]
        rf = tr(P.ramp("#4a4c54", 3, 0.10, 0.06))
        # pine plantation + birch below the church on its slope: clusters of crowns hugging the ground
        ys, xs = np.nonzero(land & (dist > 1500) & (dist < 4200) & (np.abs(np.arange(W)[None, :] - cx) < 0.16 * W)
                            & (np.arange(H)[:, None] > cy + ch * 0.25))
        if len(xs):
            idx = rng.choice(len(xs), size=min(520, len(xs)), replace=False)
            pts = sorted(((xs[i], ys[i], dist[ys[i], xs[i]]) for i in idx), key=lambda t: -t[2])
            for x, y, d in pts:
                if math.sin(x / (60 * s)) + math.sin(y / (35 * s) + x / (90 * s)) < 0.1:
                    continue
                th = max(9 * s, 14.0 * px_m(sc, d) * 2.0)
                sp = "pine" if rng.random() < 0.65 else "birch"
                forests.tree(dr, x, y + 1, th, sp if sp == "pine" else "birch", tr(PINE if sp == "pine" else BIRCH),
                             sun=SUN, rng=rng, s=s)
        gergeti_church(dr, cx, cy + 2 * s, ch, st, rf, sun=SUN, night=nt)     # floodlit at night (no glow discs)
        # (c) foreground: July hay meadow bank, Gergeti's houses below it at the frame foot
        foot = lambda x: H * (0.885 + 0.03 * math.sin(x / W * 2.6 + 0.4) + 0.012 * math.sin(x / W * 8.0))  # noqa: E731
        tb = lambda x: foot(x) - 0.012 * H                                                                       # noqa: E731
        # houses first along the bank top (they sit in front of the far valley, behind the meadow lip)
        for x0f, x1f, sd in ((0.03, 0.30, 2), (0.70, 0.86, 5)):
            xx = x0f * W
            while xx < x1f * W:
                w = rng.uniform(34, 52) * s
                inks = dict(P.culture_inks(CULTURE, tod))
                wall = P.ramp(STONE[int(rng.integers(3))], 3, 0.12, 0.06)
                inks["wall"] = tr(wall)
                inks["roof"] = tr(P.ramp(TIN[int(rng.integers(len(TIN)))], 3, 0.10, 0.08))
                yb = tb(xx + w / 2) + rng.uniform(-4, 10) * s
                lit += kit.house(img, xx + w / 2, yb, w, CULTURE, inks, sun=SUN, night=nt, lit=0.7,
                                 rng=rng, flip=rng.random() < 0.5) or []
                xx += w * rng.uniform(1.05, 1.6)
        dr = ImageDraw.Draw(img)
        mead = tr(MEADOW)
        dr.polygon([(0, H)] + [(x, foot(x) + 0.03 * H) for x in np.linspace(0, W, 60)] + [(W, H)], fill=mead[0])
        dr.line([(x, foot(x) + 0.03 * H) for x in np.linspace(0, W, 60)], fill=mead[1], width=int(3 * s))
        # birches between the house clusters and a crooked birch framing the right edge
        for bx in (0.33, 0.36, 0.66, 0.89):
            birch(dr, bx * W, tb(bx * W) + 6 * s, rng.uniform(70, 100) * s, tr(BIRCH), nt, rng, s)
        birch(dr, 0.965 * W, H * 1.02, 300 * s, tr(BIRCH), nt, rng, s, lean=-0.10)
        # July flowers: scabious (lilac), Inula (yellow), campanula (blue), hay stooks
        if not nt:
            for col, n in (((176, 150, 210), 120), ((236, 196, 60), 120), ((90, 110, 200), 60), ((246, 244, 236), 60)):
                for i in range(n):
                    x = rng.uniform(0, W)
                    if 0.42 * W < x < 0.60 * W and rng.random() < 0.7:
                        continue
                    v = rng.random()
                    yb = foot(x) + 0.03 * H + (6 + v * 70) * s
                    r = (1.4 + v * 2.0) * s
                    dr.ellipse([x - r, yb - r, x + r, yb + r * 0.7], fill=col)
        for hx in (() if nt else (0.12, 0.17, 0.80)):                # stooks read as gravestones by moonlight
            x = hx * W
            yb = foot(x) + 0.03 * H + 40 * s
            hs = tr([(150, 136, 76), (190, 172, 98), (220, 204, 132)])
            dr.polygon([(x - 18 * s, yb), (x - 13 * s, yb - 30 * s), (x + 13 * s, yb - 30 * s), (x + 18 * s, yb)], fill=hs[1])
            dr.ellipse([x - 13 * s, yb - 44 * s, x + 13 * s, yb - 18 * s], fill=hs[1])
            dr.polygon([(x + 2 * s, yb - 30 * s), (x + 13 * s, yb - 30 * s), (x + 18 * s, yb), (x + 4 * s, yb)], fill=hs[0])
        # (d) life: cows on the meadow, a 4x4 on the church road, griffon vultures
        if not nt:
            lay = mo.layer(img)
            for cx_, face in ((0.47, 1), (0.53, -1), (0.57, 1)):
                x = cx_ * W
                life.cow(lay, x, foot(x) + 0.03 * H + 34 * s, 30 * s, (120, 74, 50), (236, 228, 214), face=face)
            img = mo.mark("cows", lay, img, dict(kind="sway", period_s=30, amplitude_px=2), depth="foreground")
            lay = mo.layer(img)
            ld = ImageDraw.Draw(lay)
            vx, vy = cx + ch * 1.4, cy + 6 * s
            vw = 7 * s
            ld.rectangle([vx - vw, vy - vw * 0.9, vx + vw, vy - vw * 0.2], fill=(236, 236, 232))
            ld.rectangle([vx - vw * 0.6, vy - vw * 1.3, vx + vw * 0.5, vy - vw * 0.8], fill=(210, 214, 220))
            img = mo.mark("4x4", lay, img, dict(kind="cross", period_s=60, path=[[cx / W + 0.05, cy / H], [cx / W + 0.02, cy / H]]),
                          depth="land")
            lay = mo.layer(img)
            for bx_, by_, bs in ((0.20, 0.30, 26), (0.26, 0.26, 18)):
                life.bird(lay, bx_ * W, by_ * H, bs * s, (52, 42, 36))
            img = mo.mark("griffon-vultures", lay, img, dict(kind="cross", period_s=45, path=[[0.18, 0.30], [0.34, 0.24]]),
                          depth="sky")
        if nt and lit:
            lay = mo.layer(img)
            night.glows(lay, lit)
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=3.6), depth="land")
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)]
    if "noon" in which:
        shots, which = shots[:1], which + ["app"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            if mo.items:
                mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
