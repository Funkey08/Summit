"""Pico del Teide from El Portillo (Las Cañadas, Tenerife), pixel set (Track B, slot 6, night 2026-12-27).

The view the climb starts from (app view El Portillo, looking SW): the ochre lapilli floor of the Las Cañadas
caldera with silver-green retama domes, rust scoria blocks and dry tajinaste spikes; a dark lumpy malpaís band of
lava flows; the pale pumice dome of Montaña Blanca at the cone's left foot; and the great cone with its La Rambleta
shoulder, the cable car's upper station, and the small pale Pitón on top. The climb's date is 15 August, so the
cone is bare (ref-3, October, snow-free) and the retama is out of bloom.
Noon (12:00) and night (21:00: the climbers sleep at the Altavista refuge, its window lit; Las Cañadas is a
dark-sky site, so the Milky Way stands in the south, left of the cone) and dawn 07:00 (the summit team on the
Pitón at sunrise: the tip catches the first light, the Belt of Venus over the earth's shadow in the west).

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/teide.py --out <dir> [--loop]
     [--export assets/pixel/teide-set --check]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, rng, vnoise, Palette, paint_sky, star_field, draw_stars, despeckle,
                    draw_birds, save_still, save_gif, seam_diff, seam_step, check_png, check_frame, mark,
                    export_scene)

PEAK = 'teide'
FRAME_MS, NF = 90, 72
HOURS = {'noon': '12.00', 'night': '21.00', 'dawn': '07.00'}

TX, TY = 196, 29          # El Pitón's tip (summit 3715 m)
HZ = 112                  # eye-level horizon of the caldera floor
EYE = 8.0                 # eye height (m) above the floor (a low rise at El Portillo): px per m = (y - HZ) / EYE
REFUGE = (178, 50)        # Altavista refuge, 3260 m, on the east (left) flank by the trail
STATION = (183, 37)       # cable car upper station on La Rambleta (3555 m)

PAL = {
    'noon': dict(
        sky=['#2a63b8', '#3270c2', '#3d7ecb', '#4a8bd2', '#5c9ad8', '#73a9dc'],
        cone=['#8d7768', '#76655b', '#62544d', '#4d4240', '#3a3233'],          # lit .. rib-dark
        pumice=['#e2cdb0', '#cdb294', '#b2967c'],                               # Montaña Blanca, Pitón, skirts
        sulph=['#e8dcae'],
        lava=['#8a5a42', '#6a4636', '#4e3530', '#372727'],                      # malpaís: rust top .. dark
        floor=['#d9a874', '#c99462', '#b48055', '#9a6c49'],                     # lapilli
        retama=['#b4b48e', '#959a74', '#77805f', '#56604a', '#3f4638'],
        olive=['#a2a066', '#80834f', '#62683f'],                                # greener, younger broom
        dead=['#9c9068', '#776b4e'],                                            # brown-green, flowerless old broom
        dry=['#c6a676', '#a3845c'],
        block=['#b26c4c', '#8e523c', '#663a30', '#46282a'],
        spike=['#9a7458', '#6e5242'],
        station=['#c9c6c0', '#8f8c88'],
        bird='#2c2730', hiker='#ff6b3d', win='#ffd77a', lamp='#ffb85a', star='#ffffff', star2='#c8d4f0',
        mw=['#73a9dc', '#73a9dc'], headlamp='#fff4c8',
    ),
    'night': dict(
        sky=['#04060e', '#060a16', '#090e1e', '#0c1428', '#111a33', '#16213d'],
        cone=['#383b52', '#2f3146', '#27293b', '#1f202f', '#161722'],          # c5: lighter than the floor
        rim=['#5a5e7e'],                                                       # c5: starlit skyline rim
        pumice=['#3a3a50', '#303045', '#28283a'],
        sulph=['#40405a'],
        lava=['#1c1a24', '#17161f', '#121119', '#0d0c13'],
        floor=['#36323f', '#302c38', '#2a2631', '#231f2a'],
        retama=['#454b4c', '#383d3f', '#2c3033', '#212428', '#17191d'],
        olive=['#40463c', '#343a31', '#292e27'],
        dead=['#433f45', '#363339'],
        dry=['#4a4450', '#3c3742'],
        block=['#2c2330', '#241d28', '#1c1720', '#141017'],
        spike=['#2a2430', '#1f1a24'],
        station=['#4a4c5e', '#323444'],
        bird='#9aa6c8', hiker='#fff0be', win='#ffcf6e', lamp='#ffaf52', star='#fff8e6', star2='#93a0c8',
        mw=['#1c2846', '#222f52'], headlamp='#fff4c8',
    ),
    'dawn': dict(
        sky=['#2e4a82', '#4a5f94', '#7a76a6', '#b88aa6', '#d9a3a6', '#7e8ab0'],
        cone=['#6e5e72', '#5c4f64', '#4b4257', '#3c364a', '#2e2a3c'],
        pumice=['#a99aae', '#94879c', '#7f748a'],
        sulph=['#ffd9b0'],
        lava=['#463a4a', '#3a303e', '#2e2733', '#221d28'],
        floor=['#8c7a86', '#7f6e7b', '#71626f', '#625562'],
        retama=['#6e7276', '#5e6268', '#4e535a', '#3f434b', '#30343c'],
        olive=['#6a6c62', '#585a52', '#474a44'],
        dead=['#7c7468', '#625a54'],
        dry=['#8a7a80', '#706470'],
        block=['#7a5a62', '#634952', '#4c3842', '#372a33'],
        spike=['#6a5862', '#504450'],
        station=['#a8a6b4', '#7c7a8a'],
        bird='#2c2730', hiker='#ff6b3d', win='#ffcf6e', lamp='#ffaf52', star='#fff8e6', star2='#c8c8e0',
        mw=['#2e4a82', '#2e4a82'], headlamp='#fff4c8', alpen=['#f2a07e', '#d98270', '#b86a66'],
    ),
}


def vnoise2(seed, cell):
    """2-D value noise (grid + smoothstep bilinear), values 0..1; f(x, y) on arrays."""
    g = rng(seed).random((64, 64))

    def f(x, y):
        x = np.asarray(x, dtype=float) / cell
        y = np.asarray(y, dtype=float) / cell
        xi, yi = np.floor(x).astype(int), np.floor(y).astype(int)
        tx, ty = x - xi, y - yi
        sx, sy = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = g[yi % 64, xi % 64]
        b = g[yi % 64, (xi + 1) % 64]
        c = g[(yi + 1) % 64, xi % 64]
        d = g[(yi + 1) % 64, (xi + 1) % 64]
        return (a + (b - a) * sx) + ((c + (d - c) * sx) - (a + (b - a) * sx)) * sy
    return f


# ---- silhouettes (art pixels), from ref-1 (Dec 2019, 1.2 km from El Portillo) and ref-3 (Oct 2017) ----
def cone_y(x):
    """The cone: El Pitón (a small steeper tip, ~10 px), the La Rambleta shoulder, straight 30-33 deg flanks
    with a slight concavity low down (ref-1: the right flank runs to the frame edge, the left meets
    Montaña Blanca)."""
    d = x - TX
    if abs(d) <= 1:
        return TY
    if -9 <= d <= 7:                                   # the Pitón: steeper, the right side a little steeper
        return TY + (abs(d) - 1) * (1.05 if d < 0 else 1.2)
    if -14 <= d < -9:                                  # La Rambleta, left (east) shoulder: nearly level
        return TY + 8.4 + (-9 - d) * 0.22
    if 7 < d <= 15:                                    # right shoulder
        return TY + 7.2 + (d - 7) * 0.3
    if d < -14:
        e = -14 - d
        return TY + 9.5 + e * 0.6 - 0.0008 * e * e
    e = d - 15
    return TY + 9.6 + e * 0.62 - 0.0007 * e * e


def blanca_y(x):
    """Montaña Blanca: a broad, low, rounded pumice dome in front of the cone's left foot (ref-1, ref-3 left)."""
    return 78.0 + 17.0 * ((x - 48) / 96.0) ** 2


class Scene:
    def __init__(self, tod):
        self.tod = tod
        self.night, self.dawn = tod == 'night', tod == 'dawn'
        self.P = P = Palette(PAL[tod], keep_apart=[{'cone', 'lava'}, {'floor', 'block'}, {'retama', 'floor'}])
        night, dawn = self.night, self.dawn
        self.sky = layer()
        if dawn:
            self.paint_dawn_sky()
        else:
            paint_sky(P, self.sky, 104, calm=70)
        self.skyset = set(P.ramp('sky')) | set(P.ramp('mw'))
        if night:
            self.paint_milky_way()
        self.land = layer()
        self.top = np.full(W, H, dtype=int)                 # land skyline per column (for stars)
        self.paint_cone()
        self.paint_blanca()
        self.paint_malpais()
        self.paint_floor()
        self.paint_plants()
        self.paint_buildings()
        self.calm_sky_edges()
        self.stars = star_field(27, 300 if night else 70, 100)
        hy = cone_y(TX)

    # c5 (auditor c4): keep the sky's ordered dither off the cone's flank: sky pixels within 5 px of the land take
    # their row's main sky colour (only the sky ramp; the Milky Way and stars are untouched)
    def calm_sky_edges(self):
        sky, land = self.sky, self.land >= 0
        ramp = list(set(self.P.ramp('sky')))
        near = np.zeros_like(land)
        for d in range(-5, 6):
            for e in range(-3, 4):
                near |= np.roll(np.roll(land, d, axis=1), e, axis=0)
        for y in range(H):
            isk = np.isin(sky[y], ramp) & ~land[y]
            row = sky[y][isk]
            if row.size == 0:
                continue
            vals, cnt = np.unique(row, return_counts=True)
            sky[y][isk & near[y]] = vals[np.argmax(cnt)]

    # ---- sky ----------------------------------------------------------------------------------------------
    def paint_dawn_sky(self):
        """07:00, looking west-south-west away from the rising sun: deep blue overhead, the pink Belt of Venus,
        and below it the blue-grey band of the earth's shadow on the horizon (flat bands, wavy edges)."""
        P, img = self.P, self.sky
        sk = P.ramp('sky')
        xs = np.arange(W)
        b = [16, 32, 47, 60, 76]
        for y in range(H):
            row = np.full(W, sk[5])
            k = 0
            for i, yy in enumerate(b):
                edge = yy + 1.6 * np.sin(xs * 0.037 + i * 1.3) + 0.8 * np.sin(xs * 0.11 + i)
                k = k + (y >= edge).astype(int)
            img[y] = np.array(sk)[np.minimum(5, k)]

    def paint_milky_way(self):
        """The summer Milky Way, rising from the south (left edge, Sagittarius ~30 deg up at 21:00 in mid-August)
        toward Cygnus overhead: a flat band one step lighter than the sky, ragged edges, the dark Great Rift
        along it. No glow; the stars do the rest."""
        P, img = self.P, self.sky
        mw = P.ramp('mw')
        n2 = vnoise2(41, 9)
        n3 = vnoise2(43, 5)
        ys, xs = np.mgrid[0:H, 0:W]
        # band axis: from (-10, 92) up-right to (150, -10)
        ax, ay = 150 + 10, -10 - 92
        L = math.hypot(ax, ay)
        ux, uy = ax / L, ay / L
        px, py = xs + 10, ys - 92
        t = px * ux + py * uy
        s = px * (-uy) + py * ux                          # signed distance across the band
        half = 17 - t * 0.04 + 6 * (n2(xs, ys) - 0.5)
        inb = (np.abs(s) < half) & (t > -5) & (ys < 104)
        core = (np.abs(s - 3) < half * 0.5) & (t < 110) & (n3(xs * 0.6, ys * 0.6) > 0.42)
        rift = (np.abs(s + 2 + 3 * (n2(xs + 90, ys) - 0.5)) < 1.2 + 1.8 * n3(xs * 0.5 + 50, ys * 0.5)) & \
            (t > 30) & (t < 170) & (n3(xs * 0.4 + 200, ys * 0.4) > 0.5)   # broken dust lanes, not a road
        a = np.where(inb, mw[0], img)
        a = np.where(inb & core, mw[1], a)
        a = np.where(inb & rift, P('sky', 2), a)
        a = np.where(ys < 104, a, img)
        img[:] = a
        despeckle(img, mask=inb, passes=2)
        self.mw_mask = inb
        self.mw_core = inb & core

    # ---- the cone -----------------------------------------------------------------------------------------
    def paint_cone(self):
        P, img = self.P, self.land
        cn, pm = P.ramp('cone'), P.ramp('pumice')
        n2 = vnoise2(5, 4)
        nl = vnoise(6)
        nlen = vnoise(16)
        nst = vnoise2(17, 1)
        alp = P.ramp('alpen') if self.dawn else None
        rf = rng(13)
        self.flows = []
        for i in range(14):                     # 9 dark flows on the shade face (right, the Lavas Negras),
            right = i < 9                       # 5 shaded gullies on the lit face (ref-1, ref-3)
            ang = (0.3 + 0.8 * rf.random()) if right else -(0.15 + 0.7 * rf.random())
            ys = TY + 14 + rf.random() * 22 + (0 if right else 6)
            ln = 18 + rf.random() * 45 if right else 14 + rf.random() * 30
            wd = 3.5 + rf.random() * 4.0 if right else 2.2 + rf.random() * 1.4
            self.flows.append((ang, ys, ln, wd, rf.random() * 6.28))
        for x in range(W):
            y0 = int(math.ceil(cone_y(x)))
            for y in range(max(0, y0), 112):
                dx = x - TX
                dy = max(1.0, y - TY)
                th = math.atan2(dx, dy)                       # radial angle from the tip
                depth = y - y0                                # rows below the skyline
                # light from the upper left (noon sun high in the south): the face left of the fall line
                # through the shoulder is lit; the north-east face (right) in shade
                split = TX + 4 + 0.16 * (y - TY) + 3 * (nl(y * 0.08) - 0.5)
                lit = x < split
                k = 1 if lit else 2
                # radial lava flows (the Lavas Negras on the north-east face, right; fewer on the lit face):
                # each flow its own angle, start, length and width (2-5 px), a lit left edge for relief
                for (ang, ys, ln, wd, ph) in self.flows:
                    if not (ys <= y <= ys + ln):
                        continue
                    xc = TX + ang * (y - TY) + 1.5 * math.sin(y * 0.11 + ph)
                    t = (y - ys) / ln
                    hw = wd * 0.5 * min(1.0, (y - ys) / 5.0) * (1 - max(0.0, t - 0.75) * 3)
                    if hw >= 0.9 and abs(x + 0.5 - xc) < hw:
                        k = 3 if not lit else 2                      # a shaded gully on the lit face
                        if x + 0.5 - xc < -hw + 1.0 and hw >= 99 and not lit:
                            k = 1                                    # its lit (left) levee
                        break
                    if lit and hw >= 1.2 and -hw - 2 <= x + 0.5 - xc < -hw and y > ys + 3:
                        k = 0                                        # the 2-px lit rib beside the gully (relief)
                        break
                # fine radial gullies and ribs over both faces (ref-1: the whole cone is furrowed, not smooth);
                # the angle noise widens down the slope, so streaks start 2 px wide and never form hairlines
                if k == (1 if lit else 2) and y - TY > 20 and depth > 1:
                    s = nst(th * 15, y * 0.07)
                    if s < 0.2 + 0.1 * (y > 80):
                        k += 1
                    elif s > 0.8 and lit:
                        k = 0
                    elif s > 0.84:
                        k = 1
                # pale pumice skirts low on the left face (ref-3: tan slopes above Montaña Blanca)
                pal = (th < -0.62 and n2(th * 30, y * 0.35) > 0.86 - (y - 50) * 0.009) or k == -1
                c = pm[2] if pal else cn[k]
                if y - TY < 9 and abs(dx) < 10:                  # the Pitón: pale sulphur-stained pumice cap
                    c = (P('sulph') if self.dawn else pm[0]) if (dx < 2 and n2(x * 2, y * 2) > 0.35) else pm[1]
                    if dx > 3:
                        c = pm[2]
                    if self.night:
                        c = pm[1] if dx < 2 else pm[2]
                if alp is not None and (y - TY < 9 and abs(dx) < 10 or depth < 2 and y < TY + 15):
                    # dawn: the first light on the Pitón and the shoulder rim (sun behind the viewer, low in the
                    # ENE); it follows the skyline, never a ruled line across the cone
                    c = alp[0] if (dx < 2 and y < TY + 9) else alp[1] if y < TY + 9 else alp[2]
                if depth == 0 and not self.night and c in (cn[1], cn[2]):
                    c = cn[0] if lit else cn[1]                       # the skyline's lit rim
                if self.night and x < TX - 9 and depth <= 1:
                    c = P('rim')                                      # c5: a pale cool rim (left flank) against the stars
                elif self.night and x < TX - 9 and depth <= 5 and c in (cn[1], cn[2], cn[3]):
                    c = cn[0]                                         # ... stepping down into the face, not an outline
                img[y, x] = c
            self.top[x] = min(self.top[x], max(0, y0))
        cone_mask = img >= 0
        despeckle(img, mask=cone_mask, passes=2)

    def paint_buildings(self):
        """Drawn after every despeckle pass (they are deliberate 2-3 px features)."""
        P, img = self.P, self.land
        # the cable car upper station on La Rambleta: a small grey box (ref-1 shows a speck on the shoulder)
        sx, sy = STATION
        st = P.ramp('station')
        for xx in range(sx, sx + 3):
            img[sy, xx] = st[0] if xx < sx + 2 else st[1]
            img[sy + 1, xx] = st[1]
        if self.night:
            img[sy, sx] = P('lamp')
        # Altavista refuge: a low stone hut on the flank by the zigzag trail
        rx, ry = REFUGE
        for xx in range(rx, rx + 3):
            img[ry, xx] = st[0] if xx == rx else st[1]
        img[ry + 1, rx:rx + 3] = st[1]
        if self.night:
            img[ry + 1, rx + 1] = P('win')
            img[ry + 1, rx + 2] = P('lamp')

    def paint_blanca(self):
        """Montaña Blanca (2748 m, 4.2 km): pale cream pumice, lit from the upper left, the right side in a
        little shade, a few broader buff patches and the pale trail-7 track crossing it (ref-1/3 left)."""
        P, img = self.P, self.land
        pm = P.ramp('pumice')
        n2 = vnoise2(31, 7)
        for x in range(W):
            y0 = blanca_y(x)
            if y0 >= 112:
                continue
            yi = int(math.ceil(y0))
            for y in range(yi, 112):
                v = n2(x * 0.5, y * 0.9)
                c = pm[0] if (x < 70 and v > 0.4) or v > 0.62 else pm[1]
                if (x - 104) + (y - 84) * 0.7 + 6 * (v - 0.5) > 0:   # the dome's shaded east end, slanted edge
                    c = pm[2]
                if y - yi > 12 and v < 0.25:
                    c = pm[2]
                img[y, x] = c
            self.top[x] = min(self.top[x], yi)
        # the trail across the dome (a 2-px wide pale track, slanting up to the right) -- no hairline
        for x in range(18, 92):
            y = int(round(96 - (x - 18) * 0.15))
            if blanca_y(x) < y - 1:
                img[y, x] = pm[0]
                if x % 3:
                    img[y, x + 1 if x + 1 < W else x] = pm[0]
        despeckle(img, mask=(img >= 0), passes=1)

    # ---- the malpaís: lava flows and small cones between the floor and the mountain -----------------------
    def paint_malpais(self):
        P, img = self.P, self.land
        lv = P.ramp('lava')
        n1 = vnoise(51)
        n1b = vnoise(52)
        n2 = vnoise2(53, 4)
        n3 = vnoise2(54, 9)
        top = np.zeros(W)
        bot = np.zeros(W)
        for x in range(W):
            # lumpy skyline: flow fronts and two small cones (Montaña Rajada-like humps) at x ~ 40 and ~265
            t = 100 + 4 * (n1(x * 0.06) - 0.5) + 2.5 * (n1b(x * 0.22) - 0.5)
            t -= 6 * max(0, 1 - abs(x - 28) / 30) ** 1.5           # high lumpy flows on the left (ref-1)
            t -= 9 * max(0, 1 - abs(x - 84) / 34) ** 1.5           # hiding Montaña Blanca's foot
            t -= 3 * max(0, 1 - abs(x - 150) / 18) ** 1.5
            t -= 4 * max(0, 1 - abs(x - 262) / 20) ** 1.5
            t += 2 * max(0, (x - 200) / 120)                        # lower and thinner to the right
            t += 3 * max(0, 1 - abs(x - 236) / 24) ** 1.2           # the right flow is lower than the left field
            t += 4 * max(0, 1 - abs(x - 128) / 14) ** 1.2
            top[x] = t
            # flow fronts as rounded lobes onto the floor (thickness varies 8-30 px, never one ruled stripe)
            b = 109.0 + 3 * (n1(x * 0.09 + 3) - 0.5) + 2 * (n1b(x * 0.31 + 5) - 0.5)
            # flow tongues of different reach (ref-1: the malpais pushes long lobes into the floor in places,
            # elsewhere the floor runs up to the cone's foot in bays)
            for (cx, wl, dp) in ((22, 40, 12), (95, 46, 15), (148, 18, 8), (238, 16, 5)):
                if abs(x - cx) < wl:
                    uu = (x - cx) / wl
                    b = max(b, 109 + dp * (1 - uu * uu) ** 0.35       # blunt rounded flow fronts, not fangs
                            + 2.5 * (n1b(x * 0.35 + cx) - 0.5))
            # the field does not span the frame (lead c4): the main flows (left) narrow and end under the cone's
            # foot; the floor runs up to the cone between x ~168 and ~214; one thin low flow (x 216-268) and then
            # the bare right flank meets the gravel (ref-1: pale floor reaches the foot in places)
            env = 0.0
            if x < 168:
                env = 1.0 if x < 128 else math.cos((x - 128) / 40 * math.pi / 2) ** 0.7
            elif 222 < x < 266:
                env = math.sin((x - 222) / 44 * math.pi) ** 0.5
            env = max(0.0, min(1.0, env + 0.12 * (n1(x * 0.4 + 9) - 0.5)))
            if env < 0.15:
                env = 0.0
            # where no flow lies, the gravel floor rises in low swells over the cone's foot (no ruled foot line)
            fy = 109.6 + 2.2 * (n1(x * 0.05 + 20) - 0.5) + 1.2 * (n1b(x * 0.17 + 7) - 0.5)
            t = t + (fy - t) * (1 - env)
            b = b + (fy - b) * (1 - env) ** 0.6
            top[x] = t
            bot[x] = math.floor(max(b, t) / 1.0)
        self.mal_top, self.mal_bot = top, bot
        for x in range(W):
            yi = int(round(top[x]))
            for y in range(yi, int(round(bot[x]))):
                v = n2(x, y * 1.4)
                w = n3(x, y)
                # blocky lumps: rust lit tops where the surface faces up (noise rising upward), dark below
                up = n2(x, y * 1.4 - 1.4) - v
                c = lv[1]
                if v > 0.62:
                    c = lv[0] if up < 0 else lv[1]
                elif v < 0.38:
                    c = lv[2] if w > 0.4 else lv[3]
                if y - yi < 2:
                    c = lv[0] if (v > 0.45 or y == yi and w > 0.5) else c   # lit tops on the lumps, not a ruled rim
                if y > bot[x] - 3:
                    c = lv[2]
                img[y, x] = c
            self.top[x] = min(self.top[x], yi)
        despeckle(img, mask=np.isin(img, lv), passes=2)

    # ---- the caldera floor ------------------------------------------------------------------------------
    def paint_floor(self):
        P, img = self.P, self.land
        fl = P.ramp('floor')
        n2 = vnoise2(61, 10)
        n3 = vnoise2(62, 4)
        for x in range(W):
            for y in range(int(round(self.mal_bot[x])) - 1, H):
                if img[y, x] >= 0 and y < self.mal_bot[x]:
                    continue
                v = n2(x * 0.5, (y - HZ) * 1.6 + 40)            # long, low patches (flattened by distance)
                g = n3(x, y * 1.6)
                c = fl[1]
                if v > 0.72:
                    c = fl[0]
                elif v < 0.26:
                    c = fl[2]
                if y < self.mal_bot[x] + 4:
                    c = fl[2] if g > 0.45 else fl[3]            # the gravel darkens at the flows' foot
                img[y, x] = c
        despeckle(img, mask=np.isin(img, fl), passes=2)

    # ---- plants and blocks, far to near, sized by distance (px per metre = (y - HZ) / EYE) -----------------
    def paint_plants(self):
        P, img = self.P, self.land
        r = rng(71)
        items = []
        # retama on the malpaís band (small, 2-4 px), in clusters
        for k in range(0):
            x = r.random() * W
            y = self.mal_top[int(x)] + 4 + r.random() * (self.mal_bot[int(x)] - self.mal_top[int(x)] - 5)
            items.append(('retama', x, y, 1.2 + r.random() * 0.8))
        # the floor: clustered retama (most), codeso/dry pajonera, scoria blocks, few tajinaste spikes
        cl = [(r.random() * W, 120 + r.random() * 84) for _ in range(60)]
        for k in range(170):
            if r.random() < 0.4:                                  # a share scattered evenly, the rest in clusters
                cx, cy = r.random() * W, 120 + r.random() * 86
            else:
                cx, cy = cl[int(r.random() * len(cl))]
            y = cy + (r.random() - 0.5) * 8
            x = cx + (r.random() - 0.5) * (24 + (y - HZ) * 0.8)
            if y < 119 or y > H + 6:
                continue
            u = r.random()
            if u < 0.68:
                items.append(('retama', x, y, 0.6 + 1.5 * r.random() ** 1.6))
            elif u < 0.8:
                items.append(('dry', x, y, 0.5 + r.random() * 0.4))
            else:
                items.append(('block', x, y, 0.6 + r.random() * 1.4))
        # one tall dry tajinaste spike near the viewer (dead since June); far ones read as posts at this size
        items += [('spike', 96, 201, 2.8)]
        # detached lava outcrops just in front of the malpais (fixed spots, sizes in metres)
        for (ox, oy, om) in ((58, 124, 5.0), (140, 121, 4.0), (262, 123, 5.5), (310, 129, 4.5)):
            items.append(('lava', ox, max(oy, self.mal_bot[min(W - 1, ox)] + 4), om))
        # foreground framing: a big retama cut by the right edge and a scoria outcrop low left (ref-1/ref-3)
        items += [('retama', 300, 212, 1.8), ('retama', 252, 207, 1.2), ('block', 18, 210, 1.5),
                  ('block', 44, 205, 0.9)]
        items.sort(key=lambda it: it[2])
        for kind, x, y, m in items:
            s = max(0.3, (y - HZ) / EYE)                          # px per metre at that distance
            xi, yi = int(round(x)), int(round(y))
            if kind == 'retama':
                flat = 1.0 + 0.8 * r.random() ** 2                  # some domes spread wide and low
                hh, ww = max(1.5, m * s / flat ** 0.5), max(2.2, m * 1.5 * s * flat)
                q = r.random()
                tn = 0 if q < 0.5 else 1 if q < 0.72 else 2 if q < 0.92 else 3
                if ww > 9 and r.random() < 0.45:                      # an older bush grown as two mounds
                    side = 1 if r.random() < 0.5 else -1
                    self.retama(img, int(round(xi + side * ww * 0.32)), yi - 1, hh * 0.72, ww * 0.7, r, 'retama',
                                tone=(tn + 1) % 3)
                    ww *= 0.8
                self.retama(img, xi, yi, hh, ww, r, 'retama', tone=tn)
            elif kind == 'dry':
                self.retama(img, xi, yi, max(1.5, m * s), max(2.0, m * 1.2 * s), r, 'dry')
            elif kind == 'block':
                self.block(img, xi, yi, max(2, m * 0.7 * s), max(3, m * 1.3 * s), r)
            elif kind == 'lava':
                # a detached malpais outcrop on the floor (ref-1 centre: dark clinker heaps out in the gravel)
                self.lava_heap(img, xi, yi, max(4, m * 1.0 * s), max(9, m * 2.2 * s), r)
            else:
                self.spike(img, xi, yi, m * s, r)
        fg = np.isin(img, P.ramp('retama') + P.ramp('olive') + P.ramp('dead') + P.ramp('block') + P.ramp('dry'))
        despeckle(img, mask=fg & (np.arange(H)[:, None] > 120), passes=1)

    def retama(self, img, x, base, h, w, r, ramp, tone=0):
        """A retama dome: a dense, rounded broom mound, lit top-left, shade bottom-right, a lumpy outline of
        twig tufts, a dark foot (its shadow on the gravel to the right). tone=1: an older, darker bush."""
        P = self.P
        rp = P.ramp(ramp)
        if ramp == 'retama':
            # colour by plant (ref-1: silver-sage domes, some greener olive, a few grey dead ones)
            if tone == 1:
                rp = rp[1:] + rp[-1:]
            elif tone == 2:
                ol = P.ramp('olive')
                rp = [ol[0], ol[1], ol[2], rp[3], rp[4]]
            elif tone == 3:
                dd = P.ramp('dead')
                rp = [dd[0], dd[1], dd[1], rp[3], rp[4]]
        elif ramp == 'dry':
            rp = [rp[0], rp[0], rp[1], rp[1], rp[1]]             # codeso / dry pajonera tussock, two tones
        hw = w / 2
        lumps = vnoise(int(r.random() * 1000) + 300)
        tex = vnoise2(int(r.random() * 1000) + 900, max(1.6, h / 3.5))
        # shape per plant: a tall round dome, a wide low cushion, or a lopsided two-lobed bush
        shape = r.random()
        pw = 0.7 if shape < 0.4 else 0.35 if shape < 0.75 else 0.5
        lean = (r.random() - 0.5) * 0.6 if shape >= 0.75 else 0.0
        tuft = max(1.2, min(3.0, hw * 0.35))                  # twig tufts on the outline, 2-3 px wide
        cols = range(int(math.floor(x - hw)), int(math.ceil(x + hw)) + 1)
        for xx in cols:
            if not (0 <= xx < W):
                continue
            u = (xx + 0.5 - x) / hw
            if abs(u) > 1:
                continue
            ul = u - lean * (1 - u * u)
            hh = h * max(0.0, 1 - ul * ul) ** pw
            if h > 3:
                hh *= 0.82 + 0.3 * lumps(xx / tuft)               # tufted top, never one smooth facet
            top = base - hh
            for y in range(int(math.ceil(top)), base + 1):
                if not (0 <= y < H):
                    continue
                v = (y - top) / max(1, hh)                       # 0 at the top .. 1 at the foot
                t = tex(xx, y)
                if False:
                    c = rp[0] if (u < 0.1 and v < 0.55) else rp[1]
                else:
                    # light from the upper left, broken up by tuft texture (clumps, not facets)
                    s = 0.55 * v + 0.45 * u + 0.9 * (t - 0.5)
                    c = rp[0] if s < -0.15 else rp[1] if s < 0.25 else rp[2] if s < 0.6 else rp[3]
                    if v > 0.85 and h > 3:
                        c = rp[3]
                img[y, xx] = c
        # contact shadow to the right of the foot
        sh = P.ramp('block')[3] if not self.night else P.ramp('retama')[4]
        for xx in range(int(x), int(x + hw + max(1, hw * 0.3))):
            if 0 <= xx < W and 0 <= base < H and h > 3:
                img[base, xx] = sh
                if h > 9 and base + 1 < H and xx < x + hw * 0.8:
                    img[base + 1, xx] = sh                       # a 2-row shadow under the big domes

    def lava_heap(self, img, x, base, h, w, r):
        """A clinker heap: a low lumpy mound filled like the malpais (rust lit lumps, dark hollows)."""
        lv = self.P.ramp('lava')
        lumps = vnoise(int(r.random() * 1000) + 1300)
        n2 = vnoise2(53, 3)
        hw = w / 2
        for xx in range(int(math.floor(x - hw)), int(math.ceil(x + hw)) + 1):
            if not (0 <= xx < W):
                continue
            u = (xx + 0.5 - x) / hw
            if abs(u) > 1:
                continue
            hh = h * (1 - u * u) ** 0.5 * (0.7 + 0.5 * lumps(xx / 2.5))
            top = int(math.ceil(base - hh))
            for y in range(top, base + 1):
                if not (0 <= y < H):
                    continue
                v = n2(xx * 1.3, y * 1.5)
                c = lv[1]
                if v > 0.6 or y - top < 1:
                    c = lv[0] if u < 0.4 else lv[1]
                elif v < 0.38:
                    c = lv[2] if u < 0.2 else lv[3]
                if y >= base - 1:
                    c = lv[3]
                img[y, xx] = c

    def block(self, img, x, base, h, w, r, ramp='block'):
        """A rust scoria block: angular outline from 3-4 random knots, a lit top/left facet, shade right."""
        P = self.P
        bl = P.ramp(ramp)
        n = 3 + int(r.random() * 2)
        knots = sorted([0.0, 1.0] + [r.random() for _ in range(n - 2)])
        hts = [0.35 + 0.3 * r.random()] + [0.7 + 0.3 * r.random() for _ in range(n - 2)] + [0.3 + 0.3 * r.random()]
        split = 0.35 + 0.35 * r.random()
        x0 = x - w / 2
        for i in range(int(math.ceil(w)) + 1):
            u = i / max(1, w)
            if u > 1:
                break
            hh = np.interp(u, knots, hts) * h
            xx = int(round(x0 + i))
            if not (0 <= xx < W):
                continue
            top = base - hh
            for y in range(int(math.ceil(top)), base + 1):
                if not (0 <= y < H):
                    continue
                c = bl[0] if (u < split and y < top + max(1, hh * 0.45)) else bl[1] if u < split else bl[2]
                if y == base:
                    c = bl[3]
                img[y, xx] = c

    def spike(self, img, x, base, h, r):
        """A dry tajinaste rojo spike (dead since June): a narrow cone, 3 px wide at the foot tapering to 2,
        a lit left column, on a small grey-green rosette. Never a 1-px stick (the tip row only)."""
        P = self.P
        sp = P.ramp('spike')
        rp = P.ramp('retama')
        h = int(round(h))
        wb = max(3.0, h * 0.2)
        for k in range(h):
            y = base - 2 - k
            if not (0 <= y < H):
                continue
            f = k / h
            # a spindle: widest a quarter of the way up, a blunt rounded tip (the dry flower column)
            prof = (f / 0.25) ** 0.5 if f < 0.25 else (1 - (f - 0.25) / 0.75) ** 0.6
            hw = max(2.0, wb * (0.55 + 0.45 * prof))
            w = int(round(hw)) if k < h - 2 else 2
            if k == h - 1:
                w = 1 if h < 12 else 2
            if w >= 3 and k < h - 3:
                w += (1 if (k * 7 + 3) % 5 < 2 else 0) - (1 if (k * 5 + 1) % 7 == 0 else 0)   # shaggy dead florets
            off = -1 if (k * 3) % 7 == 2 and w >= 3 else 0
            notch = (k % 4 == 2) and w >= 3                         # tiers of dead florets
            for dx in range(w):
                xx = x - w // 2 + dx + off
                if 0 <= xx < W:
                    img[y, xx] = sp[0] if (dx < (w + 1) // 2 and not (notch and dx == 0)) else sp[1]
        # the rosette at its foot: a spray of narrow silver leaves, pointed tips (wider than the spike)
        rw = int(max(3, wb * 1.6))
        for dx in range(-rw, rw + 1):
            lh = int(round((1 - abs(dx) / (rw + 1)) * max(2, wb * 0.9))) + (1 if dx % 3 == 0 else 0)
            for dy in range(lh):
                if 0 <= x + dx < W and 0 <= base - dy < H:
                    img[base - dy, x + dx] = rp[1] if (dx < 0 and dy > 0) else rp[2] if dy > 0 else rp[3]

    # ---- frame -------------------------------------------------------------------------------------------
    def frame(self, fi):
        P, night, dawn = self.P, self.night, self.dawn
        img = self.sky.copy()
        mark('sky', img)
        if night or dawn:
            stars = self.stars if night else [s for s in self.stars if s[1] < 20]
            draw_stars(P, img, stars, fi, NF, below=self.top, sky=self.skyset)
            if night:   # the Milky Way's star clouds: extra faint stars inside the band (fixed, a few twinkle)
                for (x, y, b, sp) in self.mw_stars():
                    if y < self.top[x] - 1 and int(img[y, x]) in self.skyset:
                        if b > 0.3 or math.sin(2 * math.pi * fi / NF * 2 + sp) > 0:
                            img[y, x] = P('star2')
        mark('stars', img)
        m = self.land >= 0
        img[m] = self.land[m]
        mark('land', img)
        if night:
            # the refuge: the window lit, one climber's headlamp outside now and then
            rx, ry = REFUGE
            if (fi // 6) % 4 == 1:
                put(img, rx + 4, ry + 1, P('headlamp'))
        elif dawn:
            # the summit team on the Pitón at sunrise; two late headlamps still on the last zigzags
            for j, (hx, hy) in enumerate(((195, 30), (197, 30), (189, 37))):
                if j < 2:
                    put(img, hx, hy - 1, P('hiker'))
                elif (fi // 6) % 4 != 3:
                    put(img, hx, hy, P('headlamp'))
        else:
            # two hikers on Montaña Blanca's track (the climb's first hours), a pair of ravens over the malpaís
            for hx in (52, 55):
                hy = int(round(96 - (hx - 18) * 0.15)) - 1
                put(img, hx, hy, P('hiker'))
                put(img, hx, hy - 1, P('hiker'))
            draw_birds(img, P('bird'), fi, NF, 64, flock=((0, 0), (-9, 3)), x_from=-14, x_to=W + 24, ymax=96)
        mark('life', img)
        return img

    def mw_stars(self):
        if not hasattr(self, '_mws'):
            r = rng(97)
            ys, xs = np.nonzero(self.mw_core)
            pick = r.choice(len(ys), size=min(70, len(ys)), replace=False)
            self._mws = [(int(xs[i]), int(ys[i]), r.random(), r.random() * 6.283) for i in sorted(pick)]
        return self._mws


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--export', default=None, help='write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        print('export', export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night', 'dawn': 'dawn'},
                                     a.export, NF, FRAME_MS, check=a.check))
    stats = {}
    for tod in ('noon', 'night', 'dawn'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P))
        if a.loop and tod != 'dawn':
            frames = [sc.frame(fi) for fi in range(NF)]
            stats[tod]['seam_pixels'] = seam_diff(frames, sc.frame(NF))
            stats[tod]['seam_step'] = seam_step(frames)
            save_gif(sc.P, frames, os.path.join(a.out, f'b-pixel-{PEAK}{"" if tod == "noon" else "-night"}-loop.gif'),
                     frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
