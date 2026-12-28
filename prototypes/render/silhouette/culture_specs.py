"""Per-peak culture specs (eve c1): which landmarks and life stand where, as silhouettes.
Each spec(V, p, tod) returns back-to-front [(kind, geometry, colour)]; u/v are view fractions."""
import numpy as np
import culture as K
from silhouette import hexc as C, mix


def T(tod, noon, night, dusk):
    return C({"noon": noon, "night": night, "dusk": dusk}[tod])


def _windows(V, pts, tod, p, r=0.32):
    if tod == "noon":
        return []
    return [("ell", [(V.cv.x0 + u * V.vw, V.cv.y0 + v * V.vh, r * V.k, r * 0.8 * V.k) for u, v in pts],
             p.get("window", C("#ffc46b")))]


def flags_on_string(V, a, b, sag, n, cols, size):
    """Prayer flags on a sagging string from a to b (view fractions): a thin line and n flat flags."""
    (ua, va), (ub, vb) = a, b
    t = np.linspace(0, 1, 60)
    u = ua + (ub - ua) * t
    v = va + (vb - va) * t + sag * 4 * t * (1 - t)
    x = V.cv.x0 + u * V.vw
    y = V.cv.y0 + v * V.vh
    lw = 0.12 * V.k
    line = [np.concatenate([np.stack([x, y - lw], 1), np.stack([x[::-1], y[::-1] + lw], 1)])]
    out = [("poly", line, cols[-1])]
    by_col = {}
    for k in range(n):
        tk = (k + 0.6) / (n + 0.2)
        xk, yk = np.interp(tk, t, x), np.interp(tk, t, y)
        w, h = size * V.k, size * 1.25 * V.k
        by_col.setdefault(k % 5, []).append(np.array([[xk - w / 2, yk], [xk + w / 2, yk], [xk + w / 2, yk + h],
                                                      [xk - w / 2, yk + h]]))
    for c, polys in by_col.items():
        out.append(("poly", polys, cols[c]))
    return out


# ------------------------------------------------------------------ Fuji from Lake Kawaguchi / Chureito
def fuji(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    # far shore: a village of low hipped roofs grown along the shoreline (clusters, gaps)
    houses = []
    rng = np.random.default_rng(3)
    shore_pts = []
    for u0, n in ((0.56, 4), (0.66, 5), (0.79, 4)):
        for j in range(n):
            u = u0 + j * 0.011 + rng.uniform(-0.002, 0.002)
            w, h = rng.uniform(1.6, 2.4), rng.uniform(1.3, 1.8)
            houses += V.place(K.jroof_house(w, h), u, 0.735)
            shore_pts.append((u, 0.735 - 0.005))
    out.append(("poly", houses, mix(mid, far, 0.35)))
    out += _windows(V, shore_pts[::2], tod, p, 0.22)
    # eve c2: the lake carries life: the village roofs mirrored in the still water under the shore, and at
    # night each lit window drops one warm streak into the lake
    refl = []
    for P in houses:
        q = np.array(P, float).copy()
        q[:, 1] = 2 * (V.cv.y0 + 0.737 * V.vh) - q[:, 1]
        refl.append(q)
    out.append(("poly", refl, mix(mix(mid, far, 0.35), p["water"][1], 0.35)))
    if tod != "noon":
        streaks = []
        for u, v in shore_pts[::2]:
            x = V.cv.x0 + u * V.vw
            y = V.cv.y0 + 0.739 * V.vh
            L = V.vh * (0.03 + 0.02 * ((u * 97) % 1))
            w = 0.16 * V.k
            streaks.append(np.array([[x - w, y], [x + w, y], [x + w * 0.4, y + L], [x - w * 0.4, y + L]]))
        out.append(("poly", streaks, mix(p.get("window", C("#ffc46b")), p["water"][0], 0.35)))
    # a torii gate standing in the shallows on the right, with its reflection broken by ripples
    tor = T(tod, "#cf4a2e", "#4b2d5c", "#b8443a")
    tu, tv, th = 0.785, 0.885, 9.0
    # the reflection is cut into wavering slices (water between them), shorter than the gate, fading out
    bands = []
    y = tv + 0.002
    k = 0
    while y < tv + 0.075:
        hgt = 0.0075 - 0.0009 * k
        dx = 0.004 * (1 if k % 2 else -1)
        bands.append(np.array([[V.cv.x0 + (tu - 0.06 + dx) * V.vw, V.cv.y0 + y * V.vh],
                               [V.cv.x0 + (tu + 0.06 + dx) * V.vw, V.cv.y0 + y * V.vh],
                               [V.cv.x0 + (tu + 0.06 + dx) * V.vw, V.cv.y0 + (y + hgt) * V.vh],
                               [V.cv.x0 + (tu - 0.06 + dx) * V.vw, V.cv.y0 + (y + hgt) * V.vh]]))
        y += hgt + 0.004 + 0.0012 * k
        k += 1
    out.append(("clip", (V.place(K.mirrored(K.torii(th)), tu, tv), bands), mix(tor, p["water"][1], 0.6)))
    out.append(("poly", V.place(K.torii(th), tu, tv), tor))
    # a second, smaller boat further out toward the right shore
    out.append(("poly", V.place(K.boat(5.0), 0.865, 0.80),
                mix(far, p["ripple"], 0.25) if tod == "night" else mix(mid, far, 0.3)))   # moonlit hull at night
    out += _windows(V, [(0.867, 0.795)], tod, p, 0.25)
    # a lake boat on the water with its cabin light at night
    out.append(("poly", V.place(K.boat(8.0), 0.68, 0.86), mid))
    out += _windows(V, [(0.684, 0.852)], tod, p, 0.35)
    # left: the Chureito hill with the five-storey pagoda among cherry blossom
    hill, prof = V.mound([(-0.03, 0.77), (0.05, 0.70), (0.13, 0.715), (0.22, 0.80), (0.30, 0.90), (0.38, 1.03)])
    out.append(("poly", [hill], near))
    sak = T(tod, "#f4b9c8", "#5d5a9a", "#f2a3b2")
    sak_sh = T(tod, "#d98aa4", "#4a477f", "#c97c98")
    trunks, crowns, crowns_sh = [], [], []
    for u, h, s in ((0.025, 16.0, 2), (0.20, 12.0, 5), (0.245, 9.0, 8)):
        tr, cr = K.round_tree(h, s)
        g = K.ground(prof, u)
        trunks += V.place(tr, u, g + 0.004)
        crowns += V.place_e(cr, u, g + 0.004)
        crowns_sh += V.place_e([(x + 0.04 * h, y + 0.05 * h, rx, ry * 0.7) for x, y, rx, ry in cr], u, g + 0.004)
    out.append(("poly", V.place(K.pagoda(25.0), 0.115, K.ground(prof, 0.115) + 0.006), near))
    pag_red = T(tod, "#b8402f", "#2b2552", "#7e2f3c")
    out.append(("poly", V.place([K._R(-0.5, -6.0, 0.5, -1.0)], 0.115, K.ground(prof, 0.115) + 0.006), pag_red))
    out.append(("poly", trunks, near))          # eve c2: trunks first, blossom over the branch tips
    out.append(("ell", crowns_sh, sak_sh))
    out.append(("ell", crowns, sak))
    out += _windows(V, [(0.115, K.ground(prof, 0.115) - 0.035), (0.115, K.ground(prof, 0.115) - 0.085)], tod, p, 0.35)
    # right corner: a red maple (momiji) on a low bank
    bank, prof2 = V.mound([(0.80, 1.03), (0.88, 0.93), (0.95, 0.885), (1.03, 0.88)])
    out.append(("poly", [bank], near))
    tr, cr = K.round_tree(15.0, 11)
    g = K.ground(prof2, 0.955)
    out.append(("poly", V.place(tr, 0.955, g + 0.004), near))
    out.append(("ell", V.place_e(cr, 0.955, g + 0.004), T(tod, "#c9472f", "#4b3a76", "#b84a4a")))
    return out


# ------------------------------------------------------------------ Matterhorn from the Riffelsee
def matterhorn(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    # Gornergrat rack train along the shore under the Riffelhorn
    tv = 0.802
    bodies, wins, pants = K.train(26.0, 3.6, 3)
    out.append(("poly", [np.array([[V.cv.x0 - 10, V.cv.y0 + (tv + 0.003) * V.vh],
                                   [V.cv.x0 + 0.34 * V.vw, V.cv.y0 + (tv + 0.003) * V.vh],
                                   [V.cv.x0 + 0.34 * V.vw, V.cv.y0 + (tv + 0.008) * V.vh],
                                   [V.cv.x0 - 10, V.cv.y0 + (tv + 0.008) * V.vh]])], near))
    out.append(("poly", V.place(pants, 0.16, tv), near))
    out.append(("poly", V.place(bodies, 0.16, tv), T(tod, "#c8302a", "#6a2a4a", "#a8333f")))
    out.append(("poly", V.place(wins, 0.16, tv), T(tod, "#f3e6cf", "#ffc46b", "#ffd6a0")))
    # right: a hamlet bank (chapel, chalets, golden larches)
    bank, prof = V.mound([(0.60, 1.03), (0.70, 0.90), (0.80, 0.855), (0.90, 0.845), (1.03, 0.83)])
    larch = T(tod, "#c58f35", "#2a2f66", "#8e5a4f")
    lar = []
    for u, h in ((0.705, 12.0), (0.735, 9.0), (0.975, 16.0), (0.995, 12.0), (0.845, 8.0)):
        lar += V.place(K.conifer(h, 0.22), u, K.ground(prof, u) + 0.006)
    out.append(("poly", lar, larch))
    out.append(("poly", [bank], near))
    wall = T(tod, "#6b4a35", "#1b1f4a", "#4a3044")
    roof = T(tod, "#3a4050", "#121535", "#2a2440")
    bld_w, bld_r, wpts = [], [], []
    for u, w, h in ((0.87, 8.0, 7.8), (0.925, 6.8, 6.6), (0.975, 8.6, 8.4)):
        g = K.ground(prof, u) + 0.004
        q = K.chalet(w, h)
        bld_w += V.place(q[:1], u, g)
        bld_r += V.place(q[1:], u, g)
        wpts.append((u, g - 0.022))
    out.append(("poly", bld_w, wall))
    out.append(("poly", bld_r, roof))
    g = K.ground(prof, 0.79) + 0.004
    out.append(("poly", V.place(K.chapel(18.0), 0.79, g), T(tod, "#efe8da", "#8f97c8", "#e8c2b4")))
    out.append(("poly", V.place([np.array([[1.6, -14.6], [3.5, -20.0], [5.4, -14.6]])], 0.79, g, 18.0 / 20.0), roof))
    wpts.append((0.79, g - 0.045))
    out += _windows(V, wpts, tod, p, 0.35)
    return out


# ------------------------------------------------------------------ Kilimanjaro from the Moshi side
def kilimanjaro(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    grass = T(tod, "#b48a45", "#1b2150", "#5a3f55")
    grass_sh = T(tod, "#8d6a37", "#141a44", "#463047")
    left, pl = V.mound([(-0.03, 0.88), (0.08, 0.855), (0.2, 0.865), (0.30, 0.92), (0.38, 1.03)])
    right, pr = V.mound([(0.62, 1.03), (0.72, 0.93), (0.84, 0.875), (1.03, 0.865)])
    out.append(("poly", [left, right], grass))
    lo, _ = V.mound([(-0.03, 0.95), (0.1, 0.94), (0.25, 0.97), (0.3, 1.03)])
    ro, _ = V.mound([(0.7, 1.03), (0.82, 0.96), (1.03, 0.95)])
    out.append(("poly", [lo, ro], grass_sh))
    # round huts of a boma on the right bank
    hw, hr = [], []
    for u, w, h in ((0.725, 6.6, 6.8), (0.77, 5.4, 5.8), (0.808, 6.0, 6.2)):
        q = K.rondavel(w, h)
        g = K.ground(pr, u) + 0.004
        hw += V.place(q[:1], u, g)
        hr += V.place(q[1:], u, g)
    out.append(("poly", hw, T(tod, "#a8643f", "#232a5c", "#6a4050")))
    out.append(("poly", hr, T(tod, "#5e4426", "#141a44", "#3a2838")))
    out += _windows(V, [(0.765, K.ground(pr, 0.765) - 0.012)], tod, p, 0.3)
    # umbrella acacias and giraffes
    tr, cr = [], []
    for u, h, s, pr_ in ((0.055, 17.0, 1, pl), (0.905, 21.0, 2, pr), (0.965, 12.0, 3, pr), (0.27, 9.0, 4, pl)):
        a, b = K.acacia(h, s)
        g = K.ground(pr_, u) + 0.005
        tr += V.place(a, u, g)
        cr += V.place_e(b, u, g)
    gir = V.place(K.giraffe(15.0, 1), 0.15, K.ground(pl, 0.15) + 0.004)
    gir += V.place(K.giraffe(11.5, -1), 0.205, K.ground(pl, 0.205) + 0.004)
    gir += V.place(K.giraffe(13.0, -1), 0.855, K.ground(pr, 0.855) + 0.004)
    out.append(("poly", tr + gir, near))
    out.append(("ell", cr, near))
    return out


# ------------------------------------------------------------------ Ama Dablam from Tengboche
def gompa(w, h):
    """Tengboche monastery: whitewashed two-storey hall, dark-red top band, wide gilded roof with a finial."""
    walls = [K._R(-w / 2, -h * 0.62, w / 2, 0), K._R(-w * 0.3, -h * 0.8, w * 0.3, -h * 0.62)]
    band = [K._R(-w / 2, -h * 0.62, w / 2, -h * 0.54), K._R(-w * 0.3, -h * 0.8, w * 0.3, -h * 0.74)]
    roof = [np.array([[-w * 0.6, -h * 0.6], [-w * 0.42, -h * 0.68], [w * 0.42, -h * 0.68], [w * 0.6, -h * 0.6]]),
            np.array([[-w * 0.38, -h * 0.79], [-w * 0.22, -h * 0.9], [w * 0.22, -h * 0.9], [w * 0.38, -h * 0.79]]),
            np.array([[-w * 0.03, -h * 0.9], [0, -h], [w * 0.03, -h * 0.9]])]
    wins = [K._R(x - w * 0.025, -h * 0.4, x + w * 0.025, -h * 0.28) for x in np.linspace(-w * 0.38, w * 0.38, 7)]
    return walls, band, roof, wins


def ama_dablam(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    left, pl = V.mound([(-0.03, 0.83), (0.06, 0.815), (0.2, 0.82), (0.3, 0.86), (0.38, 0.93), (0.46, 1.03)])
    right, pr = V.mound([(0.66, 1.03), (0.76, 0.92), (0.88, 0.885), (1.03, 0.875)])
    out.append(("poly", [left, right], T(tod, "#4f5e52", "#1a2152", "#3e3450")))
    # rhododendron bushes (red blossom) on both banks
    bush, bloom = [], []
    rng = np.random.default_rng(21)
    for u, prof in ((0.04, pl), (0.075, pl), (0.27, pl), (0.31, pl), (0.80, pr), (0.95, pr)):   # eve c2: off the left edge
        g = K.ground(prof, u)
        for j in range(4):
            x = rng.uniform(-1.2, 1.2)
            bush.append((x, -1.4 - rng.uniform(0, 1.2), rng.uniform(1.6, 2.4), rng.uniform(1.2, 1.7)))
        bloom += V.place_e([(rng.uniform(-1.6, 1.6), -rng.uniform(1.6, 3.4), 0.45, 0.4) for _ in range(6)], u, g + 0.004)
        out.append(("ell", V.place_e(bush, u, g + 0.004), T(tod, "#2c4a3a", "#141b44", "#2a2440")))
        bush = []
    out.append(("ell", bloom, T(tod, "#d2403a", "#4a3266", "#c24a5a")))
    # Tengboche monastery on the left bank, prayer flags from a pole to its roof
    ug = 0.15
    gg = K.ground(pl, ug) + 0.006
    walls, band, roof, wins = gompa(22.0, 14.0)
    out.append(("poly", V.place(walls, ug, gg), T(tod, "#efe8da", "#9ca5d6", "#f2cdbd")))
    out.append(("poly", V.place(band, ug, gg), T(tod, "#8a2f2a", "#3a2a5a", "#6a2a3a")))
    out.append(("poly", V.place(roof, ug, gg), T(tod, "#c89a34", "#6a6490", "#d09a5a")))
    out.append(("poly", V.place(wins, ug, gg), T(tod, "#3a2a26", "#ffb54f", "#ffc46b")))
    up = 0.29
    gp = K.ground(pl, up) + 0.004
    out.append(("poly", V.place([K._R(-0.18, -15.0, 0.18, 0)], up, gp), near))
    fc = [T(tod, "#2f6cc0", "#3d4f9a", "#4a62a8"), T(tod, "#f4f1e6", "#9aa2cf", "#f2d8cc"),
          T(tod, "#c8342c", "#5a3060", "#b8404a"), T(tod, "#2f9a5a", "#2f5a6a", "#4f7a5a"),
          T(tod, "#f2c230", "#8a7a6a", "#f0b050"), near]
    out += flags_on_string(V, (up, gp - 0.15), (ug + 0.035, gg - 0.12), 0.03, 9, fc, 1.5)
    out += flags_on_string(V, (up, gp - 0.15), (0.40, K.ground(pl, 0.40) - 0.004), 0.03, 7, fc, 1.5)
    # lodges on the right bank
    stone = T(tod, "#8a7a66", "#2a3066", "#5a4a5a")
    walls, wpts, roofs = [], [], {}
    for u, w, h, rc in ((0.84, 9.0, 5.0, ("#2f6aa8", "#28306a", "#44507a")),
                        (0.91, 10.0, 5.6, ("#b8402f", "#3a2a5a", "#8a3a48"))):
        g = K.ground(pr, u) + 0.004
        wq, rq = K.stone_lodge(w, h)
        walls += V.place(wq, u, g)
        roofs.setdefault(rc, []).extend(V.place(rq, u, g))
        wpts += [(u - 0.008, g - 0.014), (u + 0.008, g - 0.014)]
    out.append(("poly", walls, stone))
    for rc, q in roofs.items():
        out.append(("poly", q, T(tod, *rc)))
    out += _windows(V, wpts + [(ug, gg - 0.045)], tod, p, 0.3)
    return out


# ------------------------------------------------------------------ Table Mountain from Bloubergstrand
def table_mountain(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    sand = T(tod, "#d8c08e", "#1e2654", "#6a4a5a")
    fyn = T(tod, "#4e6a4a", "#141b44", "#2f2a48")
    left, pl = V.mound([(-0.03, 0.90), (0.08, 0.875), (0.18, 0.89), (0.28, 0.95), (0.34, 1.03)])
    right, pr = V.mound([(0.66, 1.03), (0.76, 0.915), (0.88, 0.885), (1.03, 0.88)])
    out.append(("poly", [left, right], sand))
    # fynbos tufts along the dune crests
    tufts = []
    rng = np.random.default_rng(41)
    for prof, a, b in ((pl, 0.0, 0.26), (pr, 0.74, 1.0)):
        for u in np.sort(rng.uniform(a, b, 9)):
            g = K.ground(prof, u)
            tufts += V.place_e([(rng.uniform(-0.8, 0.8), 0.2, rng.uniform(1.6, 2.8), rng.uniform(0.7, 1.1)),
                                (rng.uniform(-1.5, 1.5), 0.4, rng.uniform(1.0, 1.8), rng.uniform(0.5, 0.8))], u, g + 0.004)
    out.append(("ell", tufts, fyn))
    # Cape Dutch farmhouse on the right dune: whitewashed walls, curved central gable, dark thatch
    u, g = 0.87, K.ground(pr, 0.87) + 0.004
    w, h = 14.0, 5.0
    wall = [K._R(-w / 2, -h * 0.55, w / 2, 0)]
    gable = [np.array([[-1.8, -h * 0.5], [-1.8, -h * 1.05], [-1.0, -h * 1.25], [0, -h * 1.45], [1.0, -h * 1.25],
                       [1.8, -h * 1.05], [1.8, -h * 0.5]])]
    thatch = [np.array([[-w * 0.53, -h * 0.5], [-w * 0.4, -h], [w * 0.4, -h], [w * 0.53, -h * 0.5]])]
    out.append(("poly", V.place(thatch, u, g), T(tod, "#4a3a2a", "#141a40", "#2e2436")))
    out.append(("poly", V.place(wall + gable, u, g), T(tod, "#f2ece0", "#9aa3d4", "#f0cbbc")))
    out.append(("poly", V.place([K._R(x - 0.5, -h * 0.42, x + 0.5, -h * 0.12) for x in (-5, -3, 3, 5)]
                                + [K._R(-0.7, -h * 0.5, 0.7, 0)], u, g), T(tod, "#3a4a3a", "#ffb54f", "#ffc46b")))
    # kitesurfers off Blouberg (the beach's signature) and a yacht on the bay
    if tod != "night":
        kites = []
        for (ku, kv, s, col) in ((0.46, 0.60, 1.0, "#e8452c"), (0.58, 0.63, 0.8, "#f2b632"), (0.37, 0.66, 0.7, "#2f8ac0")):
            cx, cy = V.cv.x0 + ku * V.vw, V.cv.y0 + kv * V.vh
            th = np.linspace(np.pi * 1.1, np.pi * 1.9, 24)
            R1, R2 = 3.2 * s * V.k, 2.5 * s * V.k
            arc = np.concatenate([np.stack([cx + R1 * np.cos(th), cy + R1 * np.sin(th) + R1], 1),
                                  np.stack([cx + R2 * np.cos(th[::-1]), cy + R2 * np.sin(th[::-1]) + R1 * 1.02], 1)])
            out.append(("poly", [arc], C(col)))
            rider_u, rider_v = ku + 0.025 * s, kv + 0.13
            lx = V.cv.x0 + rider_u * V.vw
            ly = V.cv.y0 + rider_v * V.vh
            kites.append(np.array([[cx, cy], [lx, ly - 2.0 * V.k * s], [lx + 0.2, ly - 2.0 * V.k * s], [cx + 0.3, cy]]))
            kites += V.place([K._R(-0.3, -2.2, 0.3, 0), K._R(-1.4, 0, 1.4, 0.3)], rider_u, rider_v, s)
        out.append(("poly", kites, near))
    yu, yv = 0.62, 0.79
    sail = [np.array([[0, -0.2], [0, -7.0], [2.6, -0.2]]), np.array([[-0.3, -0.2], [-0.3, -5.6], [-2.2, -0.2]])]
    out.append(("poly", V.place(sail, yu, yv), T(tod, "#f6f1e6", "#8f99cc", "#f6d2bf")))
    out.append(("poly", V.place([np.array([[-3.2, 0], [3.4, 0], [2.6, 0.9], [-2.6, 0.9]])], yu, yv), mid))
    out += _windows(V, [(yu, yv - 0.004)], tod, p, 0.25)
    return out


# ------------------------------------------------------------------ Everest from Kala Patthar / Gorak Shep
def everest(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    left, pl = V.mound([(-0.03, 0.82), (0.08, 0.80), (0.2, 0.80), (0.28, 0.82), (0.36, 0.88), (0.46, 1.03)])
    right, pr = V.mound([(0.58, 1.03), (0.70, 0.905), (0.82, 0.865), (0.93, 0.855), (1.03, 0.85)])
    # eve c2: warm brown moraine (not plain grey) with a lit crest rim, boulders, and dry-stone yak walls
    rim = T(tod, "#a08b72", "#2a3266", "#6a5260")
    out.append(("poly", [left, right], rim))
    left2, _ = V.mound([(-0.03, 0.832), (0.08, 0.812), (0.2, 0.812), (0.28, 0.832), (0.36, 0.892), (0.46, 1.04)])
    right2, _ = V.mound([(0.58, 1.04), (0.70, 0.917), (0.82, 0.877), (0.93, 0.867), (1.03, 0.862)])
    out.append(("poly", [left2, right2], T(tod, "#7d6a56", "#1d2456", "#4a3a4c")))
    br = np.random.default_rng(23)
    stones = []
    for _ in range(26):
        u = br.uniform(0.62, 1.0) if br.random() < 0.6 else br.uniform(0.0, 0.36)
        prof = pr if u > 0.5 else pl
        v = K.ground(prof, u) + br.uniform(0.035, 0.13)
        rx = br.uniform(0.5, 1.4)
        stones.append((V.cv.x0 + u * V.vw, V.cv.y0 + v * V.vh, rx * V.k, rx * 0.5 * V.k))
    out.append(("ell", stones, T(tod, "#5e4f42", "#171c47", "#3a2c3e")))
    wall_c = T(tod, "#b29c80", "#2f3870", "#76606a")
    wall_sh = T(tod, "#5e4f42", "#171c47", "#3a2c3e")
    walls_q, caps, shades = [], [], []
    wr = np.random.default_rng(29)
    # a few short field walls (segments with gaps, rough stone tops), not long rails
    for (ua, ub, dv) in ((0.665, 0.74, 0.05), (0.765, 0.86, 0.042), (0.89, 0.985, 0.038), (0.73, 0.83, 0.10),
                         (0.86, 0.95, 0.092)):
        us = np.linspace(ua, ub, 40)
        vs = np.array([K.ground(pr, u) for u in us]) + dv
        x = V.cv.x0 + us * V.vw
        y = V.cv.y0 + vs * V.vh
        hgt = 1.25 * V.k
        walls_q.append(np.concatenate([np.stack([x, y - hgt], 1), np.stack([x[::-1], y[::-1]], 1)]))
        shades.append(np.concatenate([np.stack([x, y - 0.1 * V.k], 1), np.stack([x[::-1], y[::-1] + 0.5 * V.k], 1)]))
        k = 0
        while k < 40:
            r_ = wr.uniform(0.35, 0.75) * V.k
            caps.append((x[k], y[k] - hgt + wr.uniform(-0.1, 0.25) * V.k, r_, r_ * 0.7))
            k += int(wr.integers(1, 3))
    out.append(("poly", shades, wall_sh))
    out.append(("poly", walls_q, wall_c))
    out.append(("ell", caps, wall_c))
    # chorten (whitewashed) with prayer-flag strings from its spire
    uc = 0.265
    gc = K.ground(pl, uc) + 0.006
    cp, ce = K.chorten(27.0)
    white = T(tod, "#efe7d6", "#a7b0dd", "#f4cdbd")
    out.append(("poly", V.place(cp, uc, gc), white))
    out.append(("ell", V.place_e(ce, uc, gc), white))
    out.append(("poly", V.place([K._R(-1.6, -13.2, 1.6, -12.2)], uc, gc, 27.0 / 24.0), T(tod, "#c8962f", "#5d5a8f", "#c98d5a")))
    top = (uc, gc - 0.255)
    fc = [T(tod, "#2f6cc0", "#3d4f9a", "#4a62a8"), T(tod, "#f4f1e6", "#9aa2cf", "#f2d8cc"),
          T(tod, "#c8342c", "#5a3060", "#b8404a"), T(tod, "#2f9a5a", "#2f5a6a", "#4f7a5a"),
          T(tod, "#f2c230", "#8a7a6a", "#f0b050")]
    fc.append(near)
    out += flags_on_string(V, top, (0.08, K.ground(pl, 0.08) - 0.005), 0.03, 11, fc[:5] + [near], 1.7)
    out += flags_on_string(V, top, (0.40, K.ground(pl, 0.40) - 0.004), 0.04, 11, fc[:5] + [near], 1.7)
    # yaks grazing on the moraine
    yk = V.place(K.yak(6.0, 1), 0.12, K.ground(pl, 0.12) + 0.004) + V.place(K.yak(5.2, -1), 0.20,
                                                                             K.ground(pl, 0.20) + 0.004)
    out.append(("poly", yk, near))
    # Gorak Shep lodges: stone blocks with coloured tin roofs
    stone = T(tod, "#8a7a66", "#2a3066", "#5a4a5a")
    walls, wpts = [], []
    roofs = {}
    for u, w, h, rc in ((0.75, 10.0, 5.4, ("#2f6aa8", "#28306a", "#44507a")),
                        (0.845, 11.5, 6.2, ("#b8402f", "#3a2a5a", "#8a3a48")),
                        (0.935, 8.5, 4.8, ("#2f8a6a", "#22325f", "#3f5a5a"))):
        g = K.ground(pr, u) + 0.004
        wq, rq = K.stone_lodge(w, h)
        walls += V.place(wq, u, g)
        roofs.setdefault(rc, []).extend(V.place(rq, u, g))
        wpts += [(u - 0.008, g - 0.014), (u + 0.008, g - 0.014)]
    out.append(("poly", walls, stone))
    for rc, q in roofs.items():
        out.append(("poly", q, T(tod, *rc)))
    out += _windows(V, wpts, tod, p, 0.3)
    return out


# ------------------------------------------------------------------ Half Dome from Glacier Point (eve c3)
def _pine(h, seed):
    """Jeffrey / ponderosa pine: a tall straight trunk with a few flat-topped tufted crown clumps."""
    rng = np.random.default_rng(seed)
    trunk = [np.array([[-0.035 * h, 0], [-0.02 * h, -0.95 * h], [0.02 * h, -0.95 * h], [0.035 * h, 0]])]
    limbs, clumps = [], []
    for k, (t, side) in enumerate(((0.42, -1), (0.52, 1), (0.62, -1), (0.72, 1), (0.82, -1), (0.92, 1))):
        y = -t * h
        L = h * (0.26 - 0.15 * (t - 0.42)) * rng.uniform(0.8, 1.15)
        x1 = side * L
        limbs.append(np.array([[0, y + 0.012 * h], [x1, y - 0.06 * h], [x1, y - 0.045 * h], [0, y - 0.012 * h]]))
        for j in range(4):
            clumps.append((x1 * rng.uniform(0.35, 1.05), y - 0.07 * h + rng.uniform(-0.025, 0.02) * h,
                           h * rng.uniform(0.07, 0.10), h * rng.uniform(0.045, 0.06)))
    clumps.append((0.0, -0.98 * h, 0.08 * h, 0.06 * h))
    return trunk + limbs, clumps


def half_dome(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    forest = T(tod, "#2c4536", "#131a42", "#2a2440")
    forest_lit = T(tod, "#3d5a44", "#1a2250", "#3a2f4a")
    # the forest of Tenaya Canyon's floor between the two banks: a hazier far row burying the dome's foot,
    # then one row of fir tips (calm, low)
    tips = []
    rng = np.random.default_rng(31)
    u = 0.27
    while u < 0.86:
        h = rng.uniform(8.0, 13.0)
        tips += V.place(K.conifer(h, 0.3, 4), u, 0.935 + 0.02 * np.sin(u * 9.0) + rng.uniform(-0.004, 0.006))
        u += rng.uniform(0.007, 0.012)
    uu = np.linspace(0.26, 0.88, 40)
    band, _ = V.mound([(float(a), 0.935 + 0.02 * np.sin(a * 9.0) - 0.012) for a in uu])
    tips.append(band)
    out.append(("poly", tips, T(tod, "#5c7a66", "#1c2458", "#4a4060")))
    tips = []
    u = 0.26
    while u < 0.80:
        h = rng.uniform(7.0, 11.0)
        tips += V.place(K.conifer(h, 0.3, 4), u, 1.0 + rng.uniform(-0.004, 0.006))
        u += rng.uniform(0.008, 0.014)
    band, _ = V.mound([(0.25, 0.985), (0.81, 0.985)])
    tips.append(band)
    out.append(("poly", tips, forest_lit))
    # right: a forested bank (red firs) with a park ranger cabin (brown logs, green roof)
    right, pr = V.mound([(0.66, 1.03), (0.76, 0.915), (0.88, 0.88), (1.03, 0.87)])
    firs = []
    for u_, h in ((0.745, 15.0), (0.775, 19.0), (0.80, 14.0), (0.925, 18.0), (0.95, 13.0), (1.0, 20.0)):
        firs += V.place(K.conifer(h, 0.27), u_, K.ground(pr, u_) + 0.006)
    out.append(("poly", firs, forest_lit))
    out.append(("poly", [right], forest))
    ug = 0.865
    g = K.ground(pr, ug) + 0.004
    q = K.chalet(15.0, 12.5)
    out.append(("poly", V.place(q[:1], ug, g), T(tod, "#7a4e2e", "#262a5c", "#5a3a3e")))
    out.append(("poly", V.place(q[1:], ug, g), T(tod, "#3f6a45", "#151c46", "#2f3a44")))
    out.append(("poly", V.place([K._R(3.0, -12.5, 4.6, -8.0)], ug, g), T(tod, "#8a8478", "#232858", "#4a4050")))
    lit_win = V.place([K._R(-5.2, -6.2, -3.0, -3.8), K._R(3.0, -6.2, 5.2, -3.8)], ug, g)
    out.append(("poly", lit_win, C("#3a2a20") if tod == "noon" else p.get("window", C("#ffc46b"))))
    pt, pc = _pine(50.0, 41)
    out.append(("poly", V.place(pt, 0.975, K.ground(pr, 0.975) + 0.006), T(tod, "#5a3e2c", "#141a40", "#3a2838")))
    out.append(("ell", V.place_e(pc, 0.975, K.ground(pr, 0.975) + 0.006), forest))
    # left: Glacier Point's granite apron, the brown overlook railing and two big Jeffrey pines
    left, pl = V.mound([(-0.03, 0.80), (0.08, 0.79), (0.19, 0.805), (0.29, 0.85), (0.36, 0.93), (0.42, 1.03)])
    out.append(("poly", [left], T(tod, "#a9a498", "#2b3268", "#6c5c70")))
    slab, _ = V.mound([(-0.03, 0.90), (0.1, 0.875), (0.22, 0.89), (0.3, 0.95), (0.34, 1.03)])
    out.append(("poly", [slab], T(tod, "#8f8b82", "#232a5c", "#5a4c62")))
    rail = T(tod, "#6a4a32", "#141a40", "#3a2838")
    us = np.linspace(0.18, 0.31, 9)
    top = [(float(u_), K.ground(pl, float(u_)) - 0.028) for u_ in us]
    xs = np.array([V.cv.x0 + a * V.vw for a, _ in top])
    ys = np.array([V.cv.y0 + b * V.vh for _, b in top])
    lw = 0.14 * V.k
    railp = [np.concatenate([np.stack([xs, ys - lw], 1), np.stack([xs[::-1], ys[::-1] + lw], 1)])]
    ys2 = ys + 0.011 * V.vh
    railp.append(np.concatenate([np.stack([xs, ys2 - lw * 0.8], 1), np.stack([xs[::-1], ys2[::-1] + lw * 0.8], 1)]))
    for u_ in us:
        railp += V.place([K._R(-0.18, -3.0, 0.18, 0)], float(u_), K.ground(pl, float(u_)) + 0.003)
    out.append(("poly", railp, rail))
    for u_, h, s in ((0.075, 46.0, 43), (0.155, 34.0, 44)):
        pt, pc = _pine(h, s)
        gg = K.ground(pl, u_) + 0.006
        out.append(("poly", V.place(pt, u_, gg), T(tod, "#6a4630", "#151a40", "#3e2a38")))
        out.append(("ell", V.place_e(pc, u_, gg), T(tod, "#30503a", "#121842", "#2c2444")))
    # manzanita bushes on the apron (red-brown stems, green leaves)
    bush = []
    for u_ in (0.215, 0.26, 0.085):
        gg = K.ground(pl, u_) + 0.004
        bush += V.place_e([(rng.uniform(-1.5, 1.5), -1.3 - rng.uniform(0, 0.8), rng.uniform(1.8, 2.6),
                            rng.uniform(1.1, 1.5)) for _ in range(3)], u_, gg)
    out.append(("ell", bush, T(tod, "#4f6a44", "#161d48", "#3a3448")))
    return out


# ------------------------------------------------------------------ Denali from the Wonder Lake tundra (eve c3)
def _spruce(h, seed):
    """Black spruce: a thin, ragged spire (club top), drawn as one polygon."""
    rng = np.random.default_rng(seed)
    n = 14
    left, right = [], []
    for k in range(n + 1):
        t = k / n
        y = -t * h
        w = (0.075 * h) * (1 - t) ** 0.9 * rng.uniform(0.45, 1.3) + 0.01 * h
        if 0.82 < t < 0.95:
            w *= 1.6                                   # the club top black spruce carry
        left.append((-w, y))
        right.append((w, y))
    return [np.array(left + right[::-1] + [(0.02 * h, 0.0), (-0.02 * h, 0.0)])]


def _caribou(h, face=1):
    s = h / 10.0
    body = [np.array([[-4 * s, -6 * s], [3 * s, -6.3 * s], [4.2 * s, -5.2 * s], [3.6 * s, -3.6 * s],
                      [-3.8 * s, -3.6 * s], [-4.6 * s, -4.8 * s]])]
    legs = [K._R(x * s, -3.8 * s, (x + 0.6) * s, 0) for x in (-3.6, -2.6, 2.4, 3.3)]
    neck = [np.array([[3 * s, -6 * s], [5.2 * s, -8.4 * s], [6.4 * s, -8.2 * s], [6.6 * s, -7.4 * s],
                      [4.6 * s, -5.0 * s]])]
    def stroke(pts, w):
        P = np.array(pts, float) * s
        d = np.gradient(P, axis=0)
        nrm = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-9)
        ww = np.linspace(w, w * 0.45, len(P))[:, None] * s
        return np.concatenate([P + nrm * ww, (P - nrm * ww)[::-1]])

    # caribou antlers: long beams sweeping back then forward at the tips, a brow tine forward
    ant = [stroke([(5.4, -8.3), (4.6, -9.8), (4.0, -11.4), (4.3, -12.8), (5.2, -13.6)], 0.32),
           stroke([(4.4, -10.4), (5.6, -11.0), (6.2, -10.6)], 0.22),
           stroke([(5.9, -8.4), (5.6, -10.0), (5.5, -11.6), (6.1, -12.9), (7.0, -13.3)], 0.3),
           stroke([(5.7, -9.2), (6.8, -9.4), (7.2, -8.9)], 0.2)]
    out = body + legs + neck + ant
    if face < 0:
        out = [q * np.array([-1, 1]) for q in out]
    return out


def denali(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    tundra = T(tod, "#9a4f2c", "#1a2150", "#5a3448")
    tundra2 = T(tod, "#b8743a", "#20285a", "#704058")
    spruce = T(tod, "#26362c", "#10163c", "#221c34")
    # the braided McKinley River bar seen edge-on: one long pale gravel band with silty channels (behind the knolls)
    uu = np.linspace(-0.03, 1.03, 90)
    rr = np.random.default_rng(57)
    top = 0.80 + 0.004 * np.sin(uu * 23.0) + rr.uniform(-0.0015, 0.0015, len(uu))
    bot = 0.818 + 0.003 * np.sin(uu * 17.0 + 1.0)
    X = V.cv.x0 + uu * V.vw
    out.append(("poly", [np.concatenate([np.stack([X, V.cv.y0 + top * V.vh], 1),
                                         np.stack([X[::-1], V.cv.y0 + bot[::-1] * V.vh], 1)])],
                T(tod, "#b9b09a", "#2c3468", "#8a6a7a")))
    chan = []
    for c0, c1, vc in ((0.05, 0.42, 0.806), (0.3, 0.78, 0.811), (0.62, 1.03, 0.807)):
        cu = np.linspace(c0, c1, 30)
        w = 0.0022 * np.sin(np.pi * (cu - c0) / (c1 - c0)) + 0.0004
        cx = V.cv.x0 + cu * V.vw
        cy = V.cv.y0 + (vc + 0.002 * np.sin(cu * 31.0)) * V.vh
        chan.append(np.concatenate([np.stack([cx, cy - w * V.vh], 1), np.stack([cx[::-1], cy[::-1] + w[::-1] * V.vh], 1)]))
    out.append(("poly", chan, T(tod, "#7f98a8", "#3a4a8a", "#9a7a96")))
    # c22: Reflection Pond between the knolls: a squeezed mirror (K 0.3) so the snow wall, not the tundra,
    # fills the water; a dark-ish shore lip, two calm wind lanes
    sv = 0.829
    pu = np.linspace(0.14, 0.86, 70)
    pr_ = np.random.default_rng(58)
    ptop = sv + 0.0025 * np.sin(pu * 41.0) + pr_.uniform(-0.0008, 0.0008, len(pu))
    ptop = ptop + 0.06 * np.clip((0.26 - pu) / 0.12, 0, 1) ** 1.5 + 0.06 * np.clip((pu - 0.74) / 0.12, 0, 1) ** 1.5
    PX = V.cv.x0 + pu * V.vw
    pond = np.concatenate([np.stack([PX, V.cv.y0 + ptop * V.vh], 1),
                           [[V.cv.x0 + 0.7 * V.vw, V.cv.y0 + 1.05 * V.vh], [V.cv.x0 + 0.3 * V.vw, V.cv.y0 + 1.05 * V.vh]]])
    wat = p["water"]
    out.append(("mirror", ([pond], V.cv.y0 + sv * V.vh, 0.3, (0.6, 0.3)), wat))
    lip = np.concatenate([np.stack([PX, V.cv.y0 + ptop * V.vh - 0.8], 1),
                          np.stack([PX[::-1], V.cv.y0 + ptop[::-1] * V.vh + 1.3], 1)])
    out.append(("poly", [lip], T(tod, "#5a3a26", "#141a40", "#3e2a3a")))
    lanes = []
    for lv, l0, l1 in ((0.875, 0.33, 0.6), (0.915, 0.4, 0.69)):
        lu = np.linspace(l0, l1, 30)
        lw = 0.0016 * np.sin(np.pi * (lu - l0) / (l1 - l0)) ** 0.7
        lx_ = V.cv.x0 + lu * V.vw
        ly_ = V.cv.y0 + (lv + 0.002 * np.sin(lu * 19.0)) * V.vh
        lanes.append(np.concatenate([np.stack([lx_, ly_ - lw * V.vh], 1), np.stack([lx_[::-1], ly_[::-1] + lw[::-1] * V.vh], 1)]))
    out.append(("poly", lanes, T(tod, "#c4d4dc", "#5a66a8", "#c8a8b8")))
    left, pl = V.mound([(-0.03, 0.86), (0.08, 0.845), (0.2, 0.86), (0.3, 0.9), (0.38, 0.96), (0.44, 1.03)])
    right, pr = V.mound([(0.58, 1.03), (0.66, 0.93), (0.78, 0.885), (0.9, 0.875), (1.03, 0.87)])
    sp = []
    rng = np.random.default_rng(51)
    for u_, h in ((0.02, 30.0), (0.045, 22.0), (0.07, 26.0), (0.29, 14.0), (0.31, 18.0), (0.33, 12.0),
                  (0.62, 13.0), (0.645, 17.0), (0.95, 28.0), (0.975, 20.0), (1.0, 25.0)):
        prof = pl if u_ < 0.5 else pr
        sp += V.place(_spruce(h, int(u_ * 1000)), u_, K.ground(prof, u_) + 0.006)
    out.append(("poly", sp, spruce))
    out.append(("poly", [left, right], tundra))
    # c22: autumn tundra life on the knolls: willow / dwarf-birch thickets in olive and gold drifts (wide flat
    # clumps in clusters, smaller up the slope), fireweed spikes in magenta, a lit rim step along each crest
    tr = np.random.default_rng(59)
    rim = []
    for prof, u0, u1 in ((pl, -0.03, 0.42), (pr, 0.6, 1.03)):
        ru_ = np.linspace(u0, u1, 50)
        gv = np.array([K.ground(prof, float(u_)) for u_ in ru_])
        dv = 0.012 + 0.004 * np.sin(ru_ * 37.0)
        rx_ = V.cv.x0 + ru_ * V.vw
        rim.append(np.concatenate([np.stack([rx_, V.cv.y0 + gv * V.vh], 1),
                                   np.stack([rx_[::-1], V.cv.y0 + (gv + dv)[::-1] * V.vh], 1)]))
    out.append(("poly", rim, T(tod, "#b05a32", "#222a5c", "#6a3e52")))
    wil, bir, fw = [], [], []
    for prof, u0, u1, n in ((pl, 0.0, 0.36, 6), (pr, 0.64, 1.0, 6)):
        for _ in range(n):
            cu = tr.uniform(u0, u1)
            gv = K.ground(prof, cu) + tr.uniform(0.025, 0.075)
            if gv > 0.985:
                continue
            sz = 0.8 + 0.8 * (gv - 0.84) / 0.15
            # one drift = a row of overlapping flat lobes lying along the slope (no single round blobs)
            span = tr.uniform(0.04, 0.09)
            dg = (K.ground(prof, cu + span / 2) - K.ground(prof, cu - span / 2))
            tgt = wil if tr.random() < 0.5 else bir
            for _k in range(9):
                f = (_k + 0.5) / 9 - 0.5
                u_ = cu + f * span
                g = gv + f * dg + tr.uniform(-0.002, 0.002)
                env = np.cos(np.pi * f) ** 0.6
                tgt.append((V.cv.x0 + u_ * V.vw, V.cv.y0 + g * V.vh, tr.uniform(1.6, 2.4) * sz * V.k,
                            (0.35 + 0.45 * env) * sz * V.k))
            if tr.random() < 0.7:
                for _k in range(int(tr.integers(10, 18))):
                    f = tr.uniform(-0.45, 0.45)
                    u_ = cu + f * span * 0.8
                    g = gv + f * dg - tr.uniform(0.004, 0.012) * sz
                    fw.append((V.cv.x0 + u_ * V.vw, V.cv.y0 + g * V.vh, 0.17 * sz * V.k, tr.uniform(0.5, 0.9) * sz * V.k))
    out.append(("ell", wil, T(tod, "#7c5e2a", "#1c2452", "#4a3c4a")))
    out.append(("ell", bir, T(tod, "#b98236", "#262e60", "#7a4e50")))
    out.append(("ell", fw, T(tod, "#b8456e", "#323068", "#9a4a70")))
    lo, _ = V.mound([(-0.03, 0.93), (0.12, 0.915), (0.26, 0.95), (0.34, 1.03)])
    ro, _ = V.mound([(0.66, 1.03), (0.8, 0.95), (1.03, 0.94)])
    out.append(("poly", [lo, ro], tundra2))
    # caribou on the left knoll
    cb = V.place(_caribou(9.5, 1), 0.15, K.ground(pl, 0.16) + 0.004) + \
        V.place(_caribou(8.0, -1), 0.225, K.ground(pl, 0.225) + 0.004)
    out.append(("poly", cb, T(tod, "#4a3624", "#3a4486", "#3a2838")))   # moonlit at night (was lost on the knoll)
    # the park road (gravel) across the right knoll with the green park bus
    ru = np.linspace(0.6, 1.03, 30)
    rv = np.array([K.ground(pr, float(u_)) + 0.012 + 0.01 * (u_ - 0.6) for u_ in ru])
    xs = V.cv.x0 + ru * V.vw
    ys = V.cv.y0 + rv * V.vh
    road = [np.concatenate([np.stack([xs, ys], 1), np.stack([xs[::-1], ys[::-1] + 0.012 * V.vh], 1)])]
    out.append(("poly", road, T(tod, "#c9b48e", "#2a3066", "#7a6070")))
    ub = 0.83
    gb = float(np.interp(ub, ru, rv)) + 0.008
    body = [K._R(-7.5, -5.2, 7.5, -0.9), np.array([[-7.5, -5.2], [-6.8, -5.9], [7.0, -5.9], [7.5, -5.2]])]
    out.append(("poly", V.place(body, ub, gb), T(tod, "#4a7a3a", "#1e2a58", "#3a4a48")))
    out.append(("poly", V.place([K._R(-7.0, -6.1, 7.0, -5.6)], ub, gb), T(tod, "#efe9dc", "#8a92c8", "#e0c4b8")))
    wins = [K._R(-6.6 + 2.1 * k, -4.6, -5.1 + 2.1 * k, -3.2) for k in range(6)]
    out.append(("poly", V.place(wins, ub, gb), T(tod, "#2c3a3a", "#ffc46b", "#ffd08a")))
    wheels = [(-5.0, -0.8, 0.95, 0.95), (4.6, -0.8, 0.95, 0.95)]
    out.append(("ell", V.place_e(wheels, ub, gb), T(tod, "#1e2222", "#0c1030", "#1a1428")))
    return out


# ------------------------------------------------------------------ Rainier from Reflection Lakes (eve c3)
def _paradise_inn(w, h):
    """Paradise Inn: a long stone foot, timber walls, a steep shingled main gable and dormers."""
    foot = K._R(-w / 2, -h * 0.18, w / 2, 0)
    wall = K._R(-w * 0.46, -h * 0.45, w * 0.46, -h * 0.18)
    roof = np.array([[-w * 0.52, -h * 0.42], [-w * 0.2, -h], [w * 0.2, -h], [w * 0.52, -h * 0.42]])
    dorm = [np.array([[x - w * 0.05, -h * 0.6], [x, -h * 0.78], [x + w * 0.05, -h * 0.6]]) for x in (-w * 0.3, w * 0.3)]
    return [foot], [wall], [roof], dorm


def rainier(V, p, tod):
    far, mid, near, win = K.tones(p, tod)
    out = []
    fir = T(tod, "#24382c", "#10163c", "#221c34")
    meadow = T(tod, "#5f7a3e", "#1a2150", "#4a3c58")
    meadow2 = T(tod, "#7a8f45", "#20285a", "#5a4864")
    left, pl = V.mound([(-0.03, 0.86), (0.08, 0.85), (0.2, 0.87), (0.3, 0.92), (0.38, 0.98), (0.42, 1.03)])
    right, pr = V.mound([(0.6, 1.03), (0.68, 0.92), (0.8, 0.875), (0.92, 0.865), (1.03, 0.86)])
    trees = []
    for u_, h in ((0.01, 34.0), (0.04, 26.0), (0.065, 30.0), (0.27, 15.0), (0.295, 19.0),
                  (0.66, 14.0), (0.685, 18.0), (0.955, 30.0), (0.985, 24.0), (1.01, 28.0)):
        prof = pl if u_ < 0.5 else pr
        trees += V.place(K.conifer(h, 0.17, 7), u_, K.ground(prof, u_) + 0.006)
    out.append(("poly", trees, fir))
    out.append(("poly", [left, right], meadow))
    lo, plo = V.mound([(-0.03, 0.93), (0.12, 0.915), (0.26, 0.95), (0.34, 1.03)])
    ro, pro = V.mound([(0.68, 1.03), (0.8, 0.95), (1.03, 0.94)])
    out.append(("poly", [lo, ro], meadow2))
    # lupine (blue-violet) and paintbrush (red) drifts in the meadow banks
    rng = np.random.default_rng(61)
    lup, pb = [], []
    for prof, u0, u1 in ((pl, 0.0, 0.34), (plo, 0.0, 0.3), (pr, 0.66, 1.0), (pro, 0.74, 1.0)):
        for _ in range(14):
            u_ = rng.uniform(u0, u1)
            g = K.ground(prof, u_) + rng.uniform(0.008, 0.03)
            if g > 1.0:
                continue
            (lup if rng.random() < 0.6 else pb).append((0.0, 0.0, rng.uniform(0.45, 0.8), rng.uniform(0.3, 0.45),
                                                       u_, g))
    out.append(("ell", [e for x, y, rx, ry, u_, g in lup for e in V.place_e([(x, y, rx, ry)], u_, g)],
                T(tod, "#6a5cc8", "#2a2c6a", "#6a4a8a")))
    out.append(("ell", [e for x, y, rx, ry, u_, g in pb for e in V.place_e([(x, y, rx, ry)], u_, g)],
                T(tod, "#d8452f", "#3a2a5a", "#c84a4a")))
    # Paradise Inn on the right bank (poster licence: it stands up the road at Paradise)
    ui = 0.875
    gi = K.ground(pr, ui) + 0.005
    foot, wall, roof, dorm = _paradise_inn(19.0, 9.0)
    out.append(("poly", V.place(foot, ui, gi), T(tod, "#8a8478", "#262c5e", "#5a4c5e")))
    out.append(("poly", V.place(wall, ui, gi), T(tod, "#7a5236", "#1e2454", "#4a3440")))
    out.append(("poly", V.place(roof, ui, gi), T(tod, "#4a5a4c", "#151b46", "#2e2a40")))
    out.append(("poly", V.place(dorm, ui, gi), T(tod, "#3a4a3e", "#12183e", "#262238")))
    wins = [K._R(-7.6 + 2.5 * k, -3.3, -6.5 + 2.5 * k, -2.2) for k in range(6)]
    out.append(("poly", V.place(wins, ui, gi), T(tod, "#2a2420", "#ffc46b", "#ffd08a")))
    return out
