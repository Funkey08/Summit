"""Mont Blanc from the Refuge du Lac Blanc (Aiguilles Rouges, 2,352 m), looking south across the Chamonix valley.

July (the climb's season): Mont Blanc a broad rounded white dome right of centre, the dark granite needles of the
Aiguilles de Chamonix in a jagged comb on its left (the soft-dome-beside-a-dark-comb contrast is the place's
identity, notes), the Dome du Gouter and Bionnassay ridge falling away right; glaciers white above ~2,800 m; the
far valley wall a black-green spruce/larch forest rising from a hidden valley filled with morning mist.
Near: the refuge's terrace on grey-green gneiss slabs with orange lichen, grass strips, alpenrose in pink bloom,
snow patches, the dark timber refuge chalet (alpine culture) at the right, an ibex, choughs and hikers.
"""
import os
import sys
import time

import numpy as np
from PIL import ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, sky  # noqa: E402,F401

PEAK = "mont-blanc"
CULTURE = "alpine"
SUN = "left"                  # July morning sun from the south-east: rakes across the north faces from the left

FRAME = dict(fov=40.0, exag=1.05, summit_x=0.62, summit_y=0.27, dmax_km=40, d0=0.4)

LAND = dict(
    # the far valley wall below ~2,100 m is one black-green spruce/larch forest (no meadow: notes, ref-1)
    treeline=2100, forest_slope=62, grass_slope=89, grass_below=0,
    snow=dict(line=2750, amp=180, wavelength_m=900, slope_lo=34, slope_max=52, slope_m_per_deg=30,
              sun_az=180, aspect_m=150, seed=17),
    haze_km=[2.0, 8.0, 16.0], lake_tol=0.5, lake_max_m=1, mode=9, min_area=3200,   # polish: drop small snow islands on the needles (blobs)
    forest_smooth=dict(k=0.05, thr=0.45),
    shade_clean=dict(area=0.006, lit_area=0.002),
    tone_smooth=dict(k=0.03, mats=[T.ROCK]),
)

MATS = dict(snow="snow", rock="rock_granite", forest="forest_spruce", grass="meadow_alpine")


def day_style(tod="noon"):
    pal = P.style_pal(tod, **MATS)
    if tod == "noon":
        pal["rock"] = P.ramp("#5e6270", 3, 0.13, 0.08)        # protogine needles: dark grey-blue against snow
        pal["forest"] = P.ramp("#1f3e30", 3, 0.09, 0.12)      # black-green spruce wall
    return dict(
        sun_az=128, sun_alt=48, tone_edges=[0.50, 0.80],
        sky_grad=[(236, 236, 228), (178, 208, 232), (104, 156, 214), (56, 104, 186)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(236, 236, 228)] * 8, haze=(176, 194, 216), haze_amt=[0.0, 0.14, 0.28, 0.42], snow_haze=0.06,
        pal=pal, water=(60, 130, 140), water_mix=0.4, water_dark=0.94, ripple=(240, 240, 230), tod=tod,
    )


DAY = day_style("noon")
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 22.0, 11.0), moon_xy=(0.86, 0.13)), moon_light=False, tod="night")

INK = {
    "noon": dict(gneiss=[(92, 100, 94), (128, 136, 126), (168, 174, 160)], lichen=(196, 112, 56),
                 grass=[(92, 122, 56), (128, 156, 72)], rose=(70, 96, 52), rose_fl=(226, 72, 116),
                 snowp=[(206, 218, 234), (244, 248, 252)], ibex=(140, 112, 82), ibex_dark=(86, 66, 52),
                 horn=(176, 160, 130), chough=(24, 24, 28), mist=[(176, 190, 206), (204, 214, 226), (226, 232, 240)],
                 coat=[(200, 52, 44), (46, 96, 170), (240, 180, 40)], skin=(222, 178, 146), mast=(60, 60, 68)),
    "night": dict(gneiss=[(26, 28, 56), (40, 42, 76), (60, 62, 100)], lichen=(60, 44, 70),
                  grass=[(22, 28, 54), (30, 38, 66)], rose=(20, 26, 50), rose_fl=(70, 50, 96),
                  snowp=[(110, 116, 170), (160, 166, 214)], ibex=(54, 50, 80), ibex_dark=(30, 28, 54),
                  horn=(90, 88, 120), chough=(10, 10, 24), mist=[(70, 72, 120), (96, 98, 150), (120, 122, 176)],
                  coat=[(60, 40, 70), (30, 40, 80), (70, 60, 50)], skin=(90, 80, 100), mast=(30, 30, 56)),
}


def knoll_top(W, H, u):
    """The refuge terrace's gneiss crest: low at the left, rising to the right (Aiguilles Rouges slope)."""
    def top(x):
        t = float(np.clip(x / W, 0.0, 1.0))
        return H * (0.83 - 0.10 * t ** 1.6) + 6 * u * np.sin(x / W * 17.0) + 4 * u * np.sin(x / W * 41.0 + 1)
    return top


def ibex(dr, x, yb, h, ink, face=-1):
    """Alpine ibex: stocky body, short legs, a dark beard and long back-swept ridged horns."""
    bw, bh = h * 1.25, h * 0.48
    by = yb - h * 0.55
    dr.ellipse([x - bw / 2, by - bh / 2, x + bw / 2, by + bh / 2], fill=ink["ibex"])
    dr.ellipse([x - bw / 2, by, x + bw / 2, by + bh / 2], fill=ink["ibex_dark"])
    for lx in (-0.38, -0.22, 0.22, 0.38):
        dr.rectangle([x + lx * bw - h * 0.05, by + bh * 0.2, x + lx * bw + h * 0.05, yb], fill=ink["ibex_dark"])
    hx = x + face * bw * 0.55
    dr.polygon([(x + face * bw * 0.35, by - bh * 0.3), (hx, by - h * 0.42), (hx + face * h * 0.22, by - h * 0.30),
                (hx + face * h * 0.14, by - h * 0.12), (x + face * bw * 0.42, by + bh * 0.1)], fill=ink["ibex"])
    dr.polygon([(hx + face * h * 0.08, by - h * 0.16), (hx + face * h * 0.18, by - h * 0.1),
                (hx + face * h * 0.10, by + h * 0.02)], fill=ink["ibex_dark"])           # beard
    w = max(2, int(h * 0.07))
    pts = [(hx - face * h * 0.02 + face * 0, by - h * 0.40)]
    for k in range(1, 7):
        t = k / 6.0
        pts.append((hx - face * h * 0.55 * t, by - h * 0.40 - h * 0.48 * np.sin(t * 1.3)))
    dr.line(pts, fill=ink["horn"], width=w)


def alpenrose(dr, x, yb, w, ink, rng):
    for k in range(5):
        cx = x + rng.uniform(-0.5, 0.5) * w
        r = w * rng.uniform(0.18, 0.3)
        dr.ellipse([cx - r, yb - r * 1.4, cx + r, yb + r * 0.2], fill=ink["rose"])
    for k in range(9 if ink.get("blooms", True) else 0):
        fx = x + rng.uniform(-0.55, 0.55) * w
        fy = yb - rng.uniform(0.1, 0.55) * w * 0.6
        s = max(1.5, w * 0.05)
        dr.ellipse([fx - s, fy - s, fx + s, fy + s], fill=ink["rose_fl"])


def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"
    ink = dict(INK["night" if is_night else "noon"], blooms=not is_night)   # night: no flower/lichen flecks

    def f(img, sc, lab, ss):
        W, H = img.size
        u = W / 1280.0
        rng = np.random.default_rng(7)
        if is_night:                     # moonlit edge flecks on the massif = check.py specks: 3-px median on land
            from scipy import ndimage as ndi
            from PIL import Image as _I
            arr = np.asarray(img).copy()
            landm = lab < T.SKY0
            for ch in range(3):
                med = ndi.median_filter(arr[..., ch], size=5)
                arr[..., ch][landm] = med[landm]
            img = _I.fromarray(arr)
        sc.paint_base = np.asarray(img).copy()
        top = knoll_top(W, H, u)
        # (a) morning mist filling the hidden Chamonix valley at the forest wall's foot (drifting belt)
        lay = mo.layer(img)
        sky.cloud_belt(lay, -40 * u, W + 40 * u, top(0.5 * W) + 6 * u, 16, ink["mist"], SUN, seed=3, lobe=22)
        img = mo.mark("valley-mist", lay, img, dict(kind="drift", period_s=120, path=dict(dx=0.04)), depth="middle")
        dr = ImageDraw.Draw(img)
        # Aiguille du Midi station: a small dark mast on the highest needle in the comb left of the dome
        land = lab < T.SKY0
        sk = np.argmax(land, axis=0)
        a0, a1 = int(0.32 * W), int(0.50 * W)
        mx = a0 + int(np.argmin(sk[a0:a1]))
        my = sk[mx]
        dr.rectangle([mx - 1.2 * u, my - 9 * u, mx + 1.2 * u, my + 1 * u], fill=ink["mast"])
        dr.rectangle([mx - 3 * u, my - 3 * u, mx + 3 * u, my + 1 * u], fill=ink["mast"])
        # (b) the gneiss terrace: slab body, angular slabs lit from the left, lichen, grass strips, snow patches
        xs = np.linspace(-10 * u, W + 10 * u, 140)
        dr.polygon([(x, top(x)) for x in xs] + [(W, H), (0, H)], fill=ink["gneiss"][0])
        for k in range(46):                                  # broken slabs, tilted, lit top face + shade side
            cx = rng.uniform(-0.02, 1.02) * W
            ty = top(cx)
            cy = ty + rng.uniform(0.0, 1.0) ** 1.4 * (H - ty) * 0.95
            w = rng.uniform(40, 120) * u * (0.6 + 0.6 * (cy - ty) / max(1, H - ty))
            h = w * rng.uniform(0.22, 0.4)
            tilt = rng.uniform(-0.25, 0.15)
            lit = [(cx - w / 2, cy), (cx - w * 0.38, cy - h), (cx + w * 0.36, cy - h + tilt * w), (cx + w / 2, cy)]
            dr.polygon(lit, fill=ink["gneiss"][2] if k % 3 else ink["gneiss"][1])
            dr.polygon([(cx + w * 0.36, cy - h + tilt * w), (cx + w / 2, cy), (cx + w * 0.5, cy + h * 0.25),
                        (cx + w * 0.42, cy - h * 0.2 + tilt * w)], fill=ink["gneiss"][0])
            dr.line([(cx - w / 2, cy), (cx + w / 2, cy)], fill=ink["gneiss"][0], width=max(2, int(2 * u)))
            if rng.random() < 0.35 and not is_night:
                lx = cx + rng.uniform(-0.3, 0.2) * w
                dr.ellipse([lx - 5 * u, cy - h * 0.7, lx + 7 * u, cy - h * 0.7 + 5 * u], fill=ink["lichen"])
        for k in range(18):                                  # grass strips in the cracks
            gx = rng.uniform(0, W)
            gy = top(gx) + rng.uniform(4, 0.9 * (H - top(gx)))
            gw = rng.uniform(30, 80) * u
            dr.polygon([(gx - gw / 2, gy), (gx - gw * 0.3, gy - 5 * u), (gx + gw * 0.4, gy - 4 * u), (gx + gw / 2, gy + 2 * u)],
                       fill=ink["grass"][k % 2])
        for (fx, fw) in [(0.08, 70), (0.47, 50), (0.90, 60)]:            # July snow patches in hollows
            sx_ = fx * W
            sy_ = top(sx_) + 14 * u
            dr.polygon([(sx_ - fw * u, sy_ + 8 * u), (sx_ - fw * 0.6 * u, sy_), (sx_ + fw * 0.7 * u, sy_ + 2 * u),
                        (sx_ + fw * u, sy_ + 10 * u)], fill=ink["snowp"][1])
            dr.polygon([(sx_ - fw * u, sy_ + 8 * u), (sx_ + fw * u, sy_ + 10 * u), (sx_ + fw * 0.4 * u, sy_ + 13 * u)],
                       fill=ink["snowp"][0])
        for k in range(14):                                  # alpenrose in bloom
            ax = rng.uniform(0.0, 0.8) * W
            alpenrose(dr, ax, top(ax) + rng.uniform(10, 0.7 * (H - top(ax))), rng.uniform(26, 46) * u, ink, rng)
        # (c) the refuge: dark timber chalet on a stone footing at the right, terrace with hikers
        rx = 0.88 * W
        lit = []
        kit.house(img, rx, top(rx) + 6 * u, 96 * u, CULTURE, P.culture_inks(CULTURE, tod), sun=SUN, night=is_night,
                  lit=0.7, rng=np.random.default_rng(3), storeys=2)
        kit.house(img, rx + 92 * u, top(rx + 92 * u) + 8 * u, 70 * u, CULTURE, P.culture_inks(CULTURE, tod), sun=SUN,
                  night=is_night, lit=0.7, rng=np.random.default_rng(4), storeys=2)
        dr = ImageDraw.Draw(img)
        if not is_night:
            for k, px in enumerate([0.74, 0.77, 0.30]):
                life.person(img, px * W, top(px * W) + 10 * u, 24 * u, ink["coat"][k], skin=ink["skin"],
                            face=1 if k % 2 else -1)
            ibex(dr, 0.56 * W, top(0.56 * W) + 22 * u, 34 * u, ink, face=-1)
            lay = mo.layer(img)
            for (bx, by, sp) in [(0.30, 0.22, 16), (0.34, 0.26, 12), (0.27, 0.29, 13)]:
                life.bird(lay, bx * W, by * H, sp * u, ink["chough"])
            img = mo.mark("choughs", lay, img, dict(kind="cross", period_s=18, path=dict(dx=0.3)), depth="sky")
        else:
            ibex(dr, 0.56 * W, top(0.56 * W) + 22 * u, 34 * u, ink, face=-1)
            # refuge windows lit; the Gouter hut's window light high on the ridge (climbers sleep before 2 a.m.)
            lay = mo.layer(img)
            d = ImageDraw.Draw(lay)
            for k in range(6):
                wx = rx - 36 * u + k * 15 * u
                wy = top(rx) - 34 * u - (k % 2) * 16 * u
                d.rectangle([wx, wy, wx + 6 * u, wy + 7 * u], fill=tuple(night.WINDOW) + (255,))
                lit.append((wx, wy, wx + 6 * u, wy + 7 * u))
            img = mo.mark("windows", lay, img, dict(kind="twinkle", period_s=5), depth="near")
            night.glows(img, lit, k=1.2)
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
        shots = shots[:1]
        which = which + ["app"]
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))
    if "wall" in which:
        sc.cast(3840, 2400)
        T.render(sc, DAY, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(DAY, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
