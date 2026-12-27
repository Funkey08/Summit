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
