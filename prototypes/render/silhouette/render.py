"""Render the silhouette set.  nice uv run --with numpy --with pillow python render.py [peak ...]"""
import sys
import numpy as np
import silhouette as S
from silhouette import hexc as C, mix
import scene


def grass_bank(y0, amp, blades, heads=None, seed=1):
    def fg(cv, p, tod):
        rng = np.random.default_rng(seed)
        xs = np.linspace(-60, S.FW + 60, 400)
        yb = y0 + amp * np.sin(xs / 140.0 + 0.7) + 0.4 * amp * np.sin(xs / 47.0)
        poly = np.concatenate([np.stack([xs, yb], 1), [[S.FW + 60, S.FH + 60], [-60, S.FH + 60]]])
        polys = [poly]
        tips = []
        k = 0
        while k < blades:
            # tufts: 5-9 blades from one root, denser and taller toward the corners
            u = rng.random()
            x = (u ** 1.8) * S.FW * 0.5
            if rng.random() < 0.5:
                x = S.FW - x
            edge = min(x, S.FW - x) / (S.FW / 2)
            hh = rng.uniform(16, 34) * (1.7 - 1.2 * edge)
            base = np.interp(x, xs, yb) + 6
            for j in range(int(rng.integers(5, 10))):
                h = hh * rng.uniform(0.55, 1.0)
                lean = (j - 4) * 0.09 * h + rng.uniform(-0.1, 0.1) * h
                w = rng.uniform(0.9, 1.6)
                xb = x + rng.uniform(-3, 3)
                polys.append(np.array([[xb - w, base], [xb + lean, base - h], [xb + w, base]]))
                tips.append((xb + lean, base - h))
                k += 1
        cv.fill(cv.mask(polys), p["detail"])
        if heads:
            sel = [t for i, t in enumerate(tips) if i % heads == 0]
            col = C("#f2f0ea") if tod == "noon" else (C("#8ea3c4") if tod == "night" else C("#ffe2cf"))
            cv.fill(cv.ellipses([(x, y - 1.5, 2.6, 2.3) for x, y in sel]), col)
    return fg


def acacia_bank(y0, amp, blades, trees, seed=1, canopy=None):
    """Grass bank plus umbrella-thorn silhouettes (flat crowns), rooted on the bank line.
    canopy=(y, roofs): a band of round shade-tree crowns (Moshi's town) with a few iron roofs."""
    grass = grass_bank(y0, amp, blades, seed=seed)

    def fg(cv, p, tod):
        if canopy:
            # Moshi's town grown into the land: three rows of shade-tree crowns on rolling ground lines,
            # far rows lighter/hazier, and small flat facades whose walls sit on a row and whose feet are
            # hidden by the crowns of the row in front (no roof floats on a flat band).
            cy0, nroof = canopy[:2]
            hs = canopy[2] if len(canopy) > 2 else 1.0      # lodge size factor (near villages are bigger)
            cr = np.random.default_rng(seed + 90)
            rows = [(cy0 - 4.0, 0.55, mix(p["near"], p["bank"], 0.05), 0.6),
                    (cy0 + 34.0, 0.8, mix(p["near"], p["bank"], 0.3), 0.8),
                    (cy0 + 78.0, 1.0, mix(p["near"], p["bank"], 0.55), 1.0)]
            wall = {"noon": "#e8dcc4", "night": "#3d4466", "dusk": "#b49a9c"}[tod]
            roofc = {"noon": "#9a5a43", "night": "#1f2133", "dusk": "#6e4452"}[tod]
            per_row = [int(nroof * 0.45), int(nroof * 0.35), nroof - int(nroof * 0.45) - int(nroof * 0.35)]
            for k, (ry0, sc, col, amp_k) in enumerate(rows):
                xs_ = np.linspace(-80, S.FW + 80, 300)
                ph = cr.uniform(0, 6.28)
                gl = ry0 + 7 * amp_k * np.sin(xs_ / 210.0 + ph) + 3 * amp_k * np.sin(xs_ / 63.0 + 2 * ph)
                crowns, x = [], -70.0
                while x < S.FW + 70:
                    r = cr.uniform(6, 15) * sc
                    if cr.random() < 0.12:
                        x += r * cr.uniform(2.0, 4.0)        # clearings: the crown line is not a comb
                        continue
                    g = np.interp(x, xs_, gl)
                    crowns.append((x, g - r * cr.uniform(0.35, 0.7), r * cr.uniform(1.1, 1.5), r))
                    x += r * cr.uniform(1.1, 1.9)
                ground = np.concatenate([np.stack([xs_, gl], 1), [[S.FW + 80, S.FH + 60], [-80, S.FH + 60]]])
                cv.fill(np.maximum(cv.ellipses(crowns), cv.mask([ground])), col)
                # houses that stand in this row's clearing; the next row's crowns cover their feet
                walls, roofs, wins = [], [], []
                cl = canopy[3] if len(canopy) > 3 else None
                if cl:
                    # c22 (Kilimanjaro): Chagga homesteads grouped in clusters (view fractions u), each in a
                    # red-earth yard ringed by banana fans, instead of single roofs scattered along the row
                    vx0, vw_ = cv.x0, cv.w / cv.s
                    yards, fans, lanes_ = [], [], []
                    for (u, rk, nh) in cl:
                        if rk != k:
                            continue
                        cx = vx0 + u * vw_
                        g0 = float(np.interp(cx, xs_, gl))
                        yards.append((cx, g0 + 1.5 * sc, (12 + 7 * nh) * sc * hs, 3.0 * sc * hs))
                        # a red-earth lane winding down from the yard into the canopy (the next row hides its foot)
                        dirn = (1.0 if cr.random() < 0.5 else -1.0) if (len(canopy) < 5 or canopy[4] != "no_fans") else 1.0
                        ts = np.linspace(0, 1, 24)
                        lxs = cx + dirn * (8 + 30 * ts) * sc * hs + 4 * sc * np.sin(ts * 5.0)
                        lys = g0 + 1.5 * sc + ts * 34 * sc
                        lw_ = (1.3 + 0.8 * ts) * sc
                        lanes_.append(np.concatenate([np.stack([lxs - lw_, lys], 1), np.stack([lxs[::-1] + lw_[::-1], lys[::-1]], 1)]))
                        hx_l = cx + (np.arange(nh) - (nh - 1) / 2) * 21 * sc * hs + cr.uniform(-3, 3, nh) * sc
                        for hx in hx_l:
                            g = float(np.interp(hx, xs_, gl)) + cr.uniform(0.5, 3.0) * sc
                            w = cr.uniform(6, 9) * sc * hs
                            h = cr.uniform(5, 7) * sc * hs
                            walls.append(np.array([[hx - w, g], [hx + w, g], [hx + w, g - h], [hx - w, g - h]]))
                            roofs.append(np.array([[hx - w - 1.2 * sc * hs, g - h], [hx + w + 1.2 * sc * hs, g - h],
                                                   [hx + w * 0.7, g - h - 3.2 * sc * hs], [hx - w * 0.7, g - h - 3.2 * sc * hs]]))
                            if cr.random() < 0.75:
                                wins.append((hx + cr.uniform(-0.45, 0.45) * w, g - h * 0.42, 1.5 * sc * hs, 1.4 * sc * hs))
                        for _b in range(nh * 3 + 2 if (len(canopy) < 5 or canopy[4] != "no_fans") else 0):
                            bx = cx + cr.uniform(-1, 1) * (14 + 11 * nh) * sc * hs
                            g = float(np.interp(bx, xs_, gl)) + cr.uniform(1.0, 3.5) * sc
                            hb = cr.uniform(9, 15) * sc * hs
                            for a in (-0.9, -0.45, 0.0, 0.45, 0.9):
                                L = hb * cr.uniform(0.45, 0.6)
                                tx, ty = bx + np.sin(a) * L, g - hb * 0.7 - np.cos(a) * L * 0.55
                                fans.append(np.array([[bx - 0.6 * sc, g - hb * 0.6], [tx, ty - 1.2 * sc],
                                                      [tx + np.sign(a + 1e-3) * 1.5 * sc, ty + 1.0 * sc],
                                                      [bx + 0.6 * sc, g - hb * 0.6]]))
                            fans.append(np.array([[bx - 0.7 * sc, g], [bx - 0.5 * sc, g - hb * 0.65],
                                                  [bx + 0.5 * sc, g - hb * 0.65], [bx + 0.7 * sc, g]]))
                    earth = {"noon": "#a86a44", "night": "#2c3058", "dusk": "#7a4c56"}[tod]
                    fan_c = {"noon": "#7f9a4a", "night": "#1e2a50", "dusk": "#4a4a5e"}[tod]
                    if lanes_ and (len(canopy) < 5 or canopy[4] != "no_fans"):
                        cv.fill(cv.mask(lanes_), mix(C(earth), col, 0.45))
                    if yards:
                        cv.fill(cv.ellipses(yards), mix(C(earth), col, 0.55))
                    if fans:
                        cv.fill(cv.mask(fans), mix(C(fan_c), col, 0.25 * (2 - k) / 2))
                for j in range(0 if cl else per_row[k]):
                    hx = cr.uniform(60, S.FW - 60)
                    g = float(np.interp(hx, xs_, gl)) + 1.5 * sc
                    w = cr.uniform(6, 11) * sc * hs
                    h = cr.uniform(5, 8) * sc * hs
                    walls.append(np.array([[hx - w, g], [hx + w, g], [hx + w, g - h], [hx - w, g - h]]))
                    roofs.append(np.array([[hx - w - 1.2 * sc * hs, g - h], [hx + w + 1.2 * sc * hs, g - h],
                                           [hx + w * 0.7, g - h - 3.2 * sc * hs], [hx - w * 0.7, g - h - 3.2 * sc * hs]]))
                    if cr.random() < 0.75:
                        wins.append((hx + cr.uniform(-0.45, 0.45) * w, g - h * 0.42, 1.5 * sc * hs, 1.4 * sc * hs))
                if walls:
                    cv.fill(cv.mask(walls), C(wall))
                    cv.fill(cv.mask(roofs), C(roofc))
                    if tod != "noon" and wins:
                        cv.fill(cv.ellipses(wins), p.get("window", C("#ffc46b")))
        xs = np.linspace(-60, S.FW + 60, 400)
        yb = y0 + amp * np.sin(xs / 140.0 + 0.7) + 0.4 * amp * np.sin(xs / 47.0)
        rng = np.random.default_rng(seed + 50)
        polys, crowns = [], []
        for (x, h) in trees:
            g = np.interp(x, xs, yb) + 4
            lean = rng.uniform(-0.12, 0.12) * h
            tw = 0.035 * h
            top = (x + lean, g - 0.62 * h)
            polys.append(np.array([[x - tw, g], [top[0] - tw * 0.5, top[1]], [top[0] + tw * 0.5, top[1]], [x + tw, g]]))
            # two forked limbs up to a wide, flat crown
            for s in (-1, 1):
                polys.append(np.array([[top[0] - tw * 0.4, top[1] + 2], [top[0] + s * 0.28 * h, g - 0.82 * h],
                                       [top[0] + s * 0.28 * h + tw * 0.6, g - 0.82 * h], [top[0] + tw * 0.4, top[1] + 2]]))
            cw = h * rng.uniform(0.95, 1.2)
            cy = g - 0.86 * h
            for k in range(7):
                t = (k + 0.5) / 7
                crowns.append((top[0] - cw / 2 + t * cw, cy - rng.uniform(0, 0.05) * h,
                               cw * 0.13, h * rng.uniform(0.07, 0.11)))
        m = np.maximum(cv.mask(polys), cv.ellipses(crowns))
        cv.fill(m, p["detail"])
        grass(cv, p, tod)
    return fg


PEAKS = {
    "fuji": dict(
        dem_bands=True, sun={"noon": (250.0, 32.0), "night": (250.0, 32.0), "dusk": (250.0, 32.0)},
        shade_thr={"noon": 0.25, "night": 0.25, "dusk": 0.25}, blur=(6, 4), min_cells=(160, 30),
        seed=7, snow_y=438.0, skirt_y=472.0, facet_k=0.55, sky_mid=360,
        moon=(1250.0, 140.0, 15.0), windows=(330.0, 780.0, 660.0),
        clouds=[], birds=[(1130, 205, 6), (1152, 216, 4.5), (1108, 224, 4.5)],
        foreground=grass_bank(872.0, 6.0, 260, seed=2), wall_tod="dusk", app_frac=0.6, wall_frac=0.5,
        pal={},
    ),
    "matterhorn": dict(
        dem_bands=True, sun={"noon": (110.0, 30.0), "night": (110.0, 30.0), "dusk": (110.0, 30.0)},
        shade_thr={"noon": 0.5, "night": 0.5, "dusk": 0.5}, blur=(3, 2),
        seed=8, facet_k=0.18, sky_mid=330, extra_snow={1: 560.0}, snow_rim=(6.0, 34.0, 520.0, 1180.0),
        moon=(1180.0, 130.0, 14.0),
        birds=[(1040, 170, 6), (1063, 181, 4.5), (1020, 188, 4.5)],
        foreground=grass_bank(878.0, 5.0, 300, heads=3, seed=4), wall_tod="dusk", app_frac=0.6, wall_frac=0.42,
        wall_zoom=1.06, wall_y_shift=50.0, snow_calm=(3, 3, 60), squash={8: (0.5, 724.8)},
        pal={"noon": {"lit": "#8193b8", "shade": "#4a5884", "skirt": "#56607e", "skirt_sh": "#3f4868",
                      "near": "#55678a", "bank": "#3e4d6c", "detail": "#2c3854"},
             "dusk": {"near": "#4f4870", "bank": "#3e3860", "detail": "#2b2748"}},
    ),
    "everest": dict(
        dem_bands=True, sun={"noon": (240.0, 30.0), "night": (240.0, 30.0), "dusk": (250.0, 18.0)},
        shade_thr={"noon": 0.4, "night": 0.4, "dusk": 0.4}, blur=(3, 2), min_cells=(600, 30),
        seed=10, sky_mid=320, snow_max_layer=5, peak_like=(5,), snow_calm=(5, 5, 250), shade_max_layer=5,
        snow_depth={5: 45.0},   # c7: Nuptse keeps a ridge mantle; the low snowfield read as a cut-out cloud
        # c7: two hazed spurs step the plain misted lower slope of Nuptse (drawn, poster licence)
        shoulders=[([(60, 905), (180, 800), (283, 721), (423, 619), (535, 591), (646, 605), (795, 665), (935, 740)], 0.45, 0.35, 5),
                   ([(420, 905), (572, 796), (721, 721), (870, 684), (981, 665), (1074, 684), (1150, 720), (1260, 800)], 0.75, 0.35, 5)],
        # cycle 6: the near hills pressed into a thin low band (poster licence) and the view zoomed on the
        # snow wall; near tones light cool blue-grey haze instead of heavy brown
        squash={6: (0.32, 870.0), 7: (0.35, 885.0)}, reveal={6: (3, 4, 5), 7: (3, 4, 5)},
        zoom=1.18, y_shift=70.0, wall_zoom=1.12, wall_y_shift=60.0,   # eve c2: lights_front dropped (lodges carry windows)
        moon=(1110.0, 140.0, 16.0), nstars=170, valley_mist=(6, 470.0, 800.0, 0.85),
        birds=[(1060, 200, 6), (1083, 211, 4.5), (1040, 218, 4.5)],
        foreground=grass_bank(892.0, 3.0, 60, seed=5), wall_tod="dusk", app_frac=0.6, wall_frac=0.5,
        pal={"noon": {"skirt": "#5d7590", "near": "#4b6380", "bank": "#38506b", "detail": "#263a50"},
             "dusk": {"skirt": "#5e4f5c", "near": "#4c3f4b", "bank": "#2c2430", "detail": "#1c1720"}},
    ),
    "ama-dablam": dict(
        dem_bands=True, sun={"noon": (200.0, 40.0), "night": (200.0, 40.0), "dusk": (250.0, 18.0)},
        shade_thr={"noon": 0.45, "night": 0.45, "dusk": 0.45}, blur=(3, 2), min_cells=(2500, 30),
        seed=11, sky_mid=320, snow_max_layer=4, shade_max_layer=4, snow_calm=(4, 4, 900),
        moon=(1060.0, 140.0, 14.0), nstars=150,   # eve c2: lights_front dropped (stray glows on bare bank)
        birds=[(1120, 170, 6), (1143, 181, 4.5), (1100, 188, 4.5)],
        foreground=acacia_bank(748.0, 3.0, 80, [], seed=12, canopy=(712.0, 10, 1.3,
                               [(0.475, 0, 2), (0.555, 0, 3), (0.64, 0, 2)], "no_fans")),   # c22: Deboche lodges in clusters
        # cycle 6: brown spurs pressed into a low band under a valley haze; the Dablam wall is the focus
        squash={5: (0.45, 730.0), 6: (0.45, 730.0), 7: (0.15, 740.0), 8: (0.15, 745.0), 9: (0.12, 750.0)},
        reveal={5: (4,), 6: (4, 5), 7: (4, 5, 6), 8: (4, 5, 6, 7), 9: (4, 5, 6, 7, 8)},
        valley_mist=(5, 420.0, 700.0, 0.7),
        zoom=1.4, y_shift=90.0, wall_zoom=1.32, wall_y_shift=90.0,
        wall_tod="dusk", app_frac=0.6, wall_frac=0.55,
        pal={"noon": {"skirt": "#5d7590", "near": "#4b6380", "bank": "#38506b", "detail": "#263a50"},
             "dusk": {"skirt": "#6a5f84", "near": "#5a5278", "bank": "#463f66", "detail": "#2f2a4c"}},
    ),
    "table-mountain": dict(
        # Bloubergstrand across Table Bay: the massif's north face lit by a northern (southern-hemisphere) sun,
        # warm at dusk from the north-west; Cape Town's lights along the far shore at night
        dem_bands=True, sun={"noon": (10.0, 50.0), "night": (10.0, 50.0), "dusk": (325.0, 16.0)},
        shade_thr={"noon": 0.45, "night": 0.45, "dusk": 0.45}, blur=(6, 4), min_cells=(6000, 30),
        seed=12, sky_mid=380, snow_layers=False, moon=(1360.0, 270.0, 13.0), nstars=120,
        windows=(480.0, 1600.0, 656.0), win_n=150, win_r=1.15,
        birds=[(1180, 330, 6), (1203, 341, 4.5), (1160, 348, 4.5)],
        foreground=grass_bank(884.0, 4.0, 120, seed=8),
        zoom=1.15, y_shift=146.0, wall_zoom=1.15, wall_y_shift=146.0,
        wall_tod="dusk", app_frac=0.37, wall_frac=0.37,
        # c7: an open bay at 18 km is ruffled by the south-easter: no mirror (it read as blue hills on the water);
        # Lion's Head and Devil's Peak sharpened to their photo tips; pale sandstone cliffs over dark lower slopes
        no_mirror=True, ripples=40, cones=[(3, 1271.0, 0.9, 20.0), (3, 436.0, 0.7, 10.0)], skirt_y=505.0,
        city=(470.0, 1640.0, 659.0, 660.0, 790.0, 18),
        # c7: darker lower foothills (Devil's Peak's lower flank left, Signal Hill side right) step the dark slopes
        shoulders=[([(150, 660), (188, 642), (331, 594), (503, 580), (684, 623), (808, 666), (880, 690)],
                    {"noon": "#43546d", "night": "#182049", "dusk": "#3a3358"}, 0.12),
                   ([(900, 690), (999, 690), (1142, 638), (1286, 614), (1410, 622), (1500, 640)],
                    {"noon": "#3b4b63", "night": "#151b42", "dusk": "#332d50"}, 0.12)],
        pal={"noon": {"lit": "#97a4c0", "shade": "#7482a4", "skirt": "#4d6079", "skirt_sh": "#41536c"},
             "night": {"lit": "#3a4688", "skirt": "#1c2352", "skirt_sh": "#171d47"}},
    ),
    "kilimanjaro": dict(
        dem_bands=True, sun={"noon": (80.0, 35.0), "night": (80.0, 35.0), "dusk": (80.0, 35.0)},
        shade_thr={"noon": 0.3, "night": 0.3, "dusk": 0.3}, blur=(6, 4), min_cells=(3000, 30),
        seed=9, facet_k=0.35, facet_dx=150.0, sky_mid=340, belt=(511.0, 64.0), zoom=2.1, y_shift=250.0, jag=[(3, 1322.0, 1428.0, 16.0, 4)],
        near_haze=0.2, near_depth=0.35, lights_front=(420.0, 1220.0, 668.0, 16, 0.9), ridge_cap={}, belt_masses=[(520.0, 360.0, 18.0), (930.0, 380.0), (1290.0, 300.0)],
        moon=(1100.0, 280.0, 9.0),
        # c7: two lower forest shoulders (Shira side left, the eastern flank right) layer the broad flank
        shoulders=[([(380, 498), (491, 485), (581, 474), (652, 471), (735, 480), (854, 504), (967, 530)], 0.45, 0.3),
                   ([(380, 610), (600, 590), (700, 556), (790, 528), (854, 515), (967, 505), (1057, 497), (1176, 505), (1300, 512)], 0.85, 0.3)],
        birds=[(1060, 300, 4), (1075, 307, 3), (1046, 311, 3)],
        foreground=acacia_bank(700.0, 2.0, 120, [], seed=6, canopy=(640.0, 44, 1.05,
                               [(0.34, 0, 2), (0.43, 0, 3), (0.565, 0, 3), (0.665, 0, 2),
                                (0.475, 1, 3), (0.6, 1, 2), (0.53, 2, 3)])),   # c22: Chagga homestead clusters   # eve c2: larger roofs (no specks), enough of them to read as Moshi
        wall_tod="dusk", app_frac=0.38, wall_frac=0.38,
        pal={"noon": {"lit": "#6f7ea6", "shade": "#56648f", "near": "#5d7456", "bank": "#26332a",
                      "detail": "#172122", "snow": "#f2efe6", "cloud": "#e6eef4", "cloud_sh": "#bccbdc"},
             "dusk": {"near": "#2f2c4f"}},
    ),
    # eve c3: Half Dome from Glacier Point: summer granite, no snow; a sun from the south-west lights the shoulder
    # and leaves the sheer north-west face in shade; Yosemite's pines and a park lodge on the near point
    "half-dome": dict(
        dem_bands=True, snow_layers=False, sun={"noon": (215.0, 45.0), "night": (215.0, 45.0), "dusk": (250.0, 18.0)},
        shade_thr={"noon": 0.45, "night": 0.45, "dusk": 0.45}, blur=(4, 3), min_cells=(2000, 30),
        seed=13, sky_mid=330, moon=(1120.0, 150.0, 14.0), nstars=150,
        birds=[(1110, 200, 6), (1133, 211, 4.5), (1090, 218, 4.5)],
        foreground=grass_bank(960.0, 2.0, 10, seed=14),   # below the frame: the culture banks carry the foot
        wall_tod="dusk", app_frac=0.6, wall_frac=0.5,
        pal={"noon": {"lit": "#b9bcc4", "shade": "#7f8598", "skirt": "#5d7a63", "skirt_sh": "#4b6553",
                      "near": "#3f5a48", "bank": "#2f4638", "detail": "#1f3128"}},
    ),
    # eve c3: Denali from Reflection Pond: the snow wall mirrored in the kettle pond, red-gold August tundra,
    # black spruce, caribou and the green park bus on the road
    "denali": dict(
        dem_bands=True, sun={"noon": (60.0, 30.0), "night": (60.0, 30.0), "dusk": (300.0, 12.0)},
        shade_thr={"noon": 0.45, "night": 0.45, "dusk": 0.45}, blur=(4, 3), min_cells=(2500, 30),
        seed=14, sky_mid=330, moon=(1120.0, 130.0, 14.0), nstars=150, snow_max_layer=3, water_y=1400.0,   # the pond mirror showed only tundra: dropped
        squash={5: (0.7, 730.0), 6: (0.6, 730.0), 7: (0.15, 730.0), 8: (0.1, 730.0), 9: (0.08, 730.0)},
        birds=[(1100, 190, 6), (1123, 201, 4.5), (1080, 208, 4.5)],
        foreground=grass_bank(960.0, 2.0, 10, seed=15),
        wall_tod="dusk", app_frac=0.6, wall_frac=0.5,
        pal={"noon": {"skirt": "#7a6a52", "skirt_sh": "#655842", "near": "#6a5a3a", "bank": "#7a4a30",
                      "detail": "#3a2a20"}},
    ),
    # eve c3: Rainier from Reflection Lakes: glaciers mirrored in the lake, subalpine fir spires, lupine and
    # paintbrush meadow banks, the stone-and-timber Paradise Inn
    "rainier": dict(
        dem_bands=True, sun={"noon": (115.0, 30.0), "night": (115.0, 30.0), "dusk": (215.0, 14.0)},
        squash={4: (0.55, 716.0), 5: (0.3, 716.0), 6: (0.25, 716.0), 7: (0.2, 716.0), 8: (0.15, 716.0)},
        reveal={4: (3,), 5: (3, 4), 6: (3, 4, 5), 7: (3, 4, 5, 6), 8: (3, 4, 5, 6, 7)},
        valley_mist=(4, 400.0, 700.0, 0.8),
        shade_thr={"noon": 0.45, "night": 0.45, "dusk": 0.45}, blur=(4, 3), min_cells=(2500, 30),
        seed=16, sky_mid=300, moon=(1150.0, 120.0, 14.0), nstars=150, snow_max_layer=5, crest_firs=(7.0, 16.0),
        birds=[(1120, 160, 6), (1143, 171, 4.5), (1100, 178, 4.5)],
        foreground=grass_bank(960.0, 2.0, 10, seed=17),
        wall_tod="dusk", app_frac=0.6, wall_frac=0.5,
        pal={"noon": {"skirt": "#4f6a52", "skirt_sh": "#425a46", "near": "#3a5242", "bank": "#2c4234",
                      "detail": "#1c2c24"}},
    ),
}


if __name__ == "__main__":
    import culture_specs as CS
    for _n in ("fuji", "matterhorn", "kilimanjaro", "everest", "ama-dablam", "table-mountain", "half-dome", "denali", "rainier"):
        PEAKS[_n]["culture"] = getattr(CS, _n.replace("-", "_"))
    names = sys.argv[1:] or list(PEAKS)
    for n in names:
        cfg = dict(PEAKS[n])
        cfg["pal"] = cfg.get("pal") or {}
        scene.run(n, cfg)
