"""Shrubs, grasses and small plants (third batch). Imported by _exemplars_v3.py."""
import math
import random

from _v3_lib import add, blade, blob, crown, f1, limb, poly, side_shade, smooth_limb


def tuft(seed, n, spread, Lmin, Lmax, w, arch=0.5, cx=0.0, lean=0.0):
    """A clump of blades: returns (all blades, left-side blades for the lit tone)."""
    rnd = random.Random(seed)
    blades, lit = [], []
    for k in range(n):
        t = (k + rnd.uniform(-0.4, 0.4)) / (n - 1) * 2 - 1  # -1..1 across the clump
        ang = math.radians(t * spread + lean + rnd.uniform(-5, 5))
        L = rnd.uniform(Lmin, Lmax) * (1 - abs(t) * 0.35)
        bx = cx + t * w * 2.2
        tip = (bx + math.sin(ang) * L, -math.cos(ang) * L + abs(math.sin(ang)) * L * arch)
        mid = (bx + math.sin(ang) * L * 0.45, -math.cos(ang) * L * 0.7)
        b = blade((bx, 1.5), mid, tip, w * rnd.uniform(0.8, 1.2))
        blades.append(b)
        if t < -0.2 and rnd.random() < 0.7:
            lit.append(b)
    return blades, lit


def dome(lobes, seed, mat="foliage", shade_at=0.5, wob=0.14):
    return crown(lobes, seed, mat=mat, shade_at=shade_at, wob=wob)


def flower_spots(centres, rnd, r, mat="flower"):
    """Clustered blossoms: each centre becomes 2-4 touching blobs of different sizes."""
    out = []
    for cx, cy in centres:
        for j in range(rnd.randint(2, 4)):
            rr = r * rnd.uniform(0.6, 1.15)
            d, _ = blob(cx + rnd.uniform(-r, r) * 0.8, cy + rnd.uniform(-r, r) * 0.5, rr, rr * 0.75, rnd, 0.25, 7)
            out.append(d)
    return (f"{mat} base", " ".join(out))


def patches(lobes, rnd, k=0.72, drop=0.42, mat="flower", wob=0.34):
    """Blossom covering the upper part of each lobe as one ragged patch."""
    out = []
    for cx, cy, rx, ry in lobes:
        d, _ = blob(cx - rx * 0.12, cy - ry * drop, rx * k, ry * k * 0.62, rnd, wob, 11)
        out.append(d)
    return (f"{mat} base", " ".join(out))


def build():
    # ------------------------------------------------------------ grasses
    for name, seed, h, n, spread, L0, L1, w, arch, leaf, ref in (
            ("plant/tussock-a", 201, 0.6, 38, 58, 14, 22, 0.75, 0.6, "tussockGold", "Tussock grass clump (Festuca / Chionochloa), moorland and páramo"),
            ("plant/tussock-b", 202, 0.45, 30, 66, 10, 16, 0.7, 0.75, "snowGrass", "Poa (snow grass), Kosciuszko herbfield"),
            ("plant/tussock-c", 203, 0.9, 44, 42, 18, 28, 0.65, 0.4, "ichu", "Jarava ichu (ichu bunchgrass), Andean puna and páramo"),
            ("plant/tussock-d", 204, 0.8, 40, 62, 15, 24, 0.8, 0.65, "tussockRed", "Chionochloa rubra (red tussock), Pouākai Range"),
            ("plant/tussock-e", 205, 0.5, 26, 52, 9, 15, 0.9, 0.55, "sedge", "Carex runssoroensis (tussock sedge), Rwenzori and Mount Kenya bogs")):
        blades, lit = tuft(seed, n, spread, L0, L1, w, arch)
        rnd = random.Random(seed)
        add(name, "plant.tussock", h, ref, [("foliage base", " ".join(blades)), side_shade(1.5, -40, 3, rnd, wig=1.5),
            ("foliage lit", " ".join(lit))], species="tussock", leaf=leaf)
    # Japanese silver grass (Miscanthus sinensis): Sangumburi's autumn field
    for name, seed, h in (("plant/silvergrass-a", 211, 1.6), ("plant/silvergrass-b", 212, 1.2)):
        rnd = random.Random(seed)
        blades, lit = tuft(seed, 16, 45, 22, 34, 1.3, 0.6)
        plumes = []
        for k in range(rnd.randint(4, 6)):
            x0 = rnd.uniform(-6, 6)
            top = (x0 + rnd.uniform(-10, 10), -rnd.uniform(40, 52))
            plumes.append(smooth_limb((x0, 0), ((x0 + top[0]) / 2, (top[1]) * 0.6), top, 0.8, 0.6))
            plumes.append(blade((top[0], top[1] + 12), (top[0] + rnd.uniform(-1, 3), top[1] + 4), (top[0] + rnd.uniform(1, 5), top[1] - 4), 2.6))
        add(name, "plant.silvergrass", h, "Miscanthus sinensis (susuki / eogsae), the silver-grass field at Sangumburi",
            [("foliage base", " ".join(blades)), side_shade(1.5, -40, 3, rnd), ("foliage lit", " ".join(lit)),
             ("flower base", " ".join(plumes))], species="silvergrass", leaf="tussockGold", flower="cotton")
    # reeds: lake shores, Cotopaxi's lagoon, Bloubergstrand dunes
    for name, seed, h, ref in (("plant/reeds-a", 221, 1.8, "Reed bed (Schoenoplectus californicus, totora), Limpiopungo lagoon"),
                               ("plant/reeds-b", 222, 1.0, "Dune reeds and restios (Thamnochortus), Bloubergstrand")):
        blades, lit = tuft(seed, 34, 16, 30 if h > 1.5 else 18, 44 if h > 1.5 else 26, 0.55, 0.1)
        rnd = random.Random(seed)
        heads = []
        for k in range(5 if h > 1.5 else 3):
            x0 = rnd.uniform(-4, 4)
            top = (x0 + rnd.uniform(-5, 5), -rnd.uniform(34, 46) * (h / 1.8))
            heads.append(smooth_limb((x0, 1.5), (x0 + (top[0] - x0) * 0.3, top[1] * 0.5), top, 0.7, 0.5))
            heads.append(blade((top[0], top[1] + 6), (top[0] + 0.4, top[1] + 2), (top[0] + 0.9, top[1] - 2), 1.7))
        add(name, "plant.reeds", h, ref, [("foliage base", " ".join(blades)), side_shade(1, -50, 3, rnd), ("foliage lit", " ".join(lit)),
             ("trunk base", " ".join(heads[1::2])), ("stem base", " ".join(heads[0::2]))], species="reed", leaf="reed")
    # restios (Restionaceae): fynbos clumps of upright, jointed stems with brown tips
    for name, seed, h, n in (("shrub/restio-a", 231, 1.2, 26), ("shrub/restio-b", 232, 0.8, 18)):
        rnd = random.Random(seed)
        stems, tips, lit = [], [], []
        for k in range(n):
            t = k / (n - 1) * 2 - 1
            x0 = t * 5
            L = rnd.uniform(26, 38) * (h / 1.2) * (1 - abs(t) * 0.3)
            top = (x0 + t * 10 + rnd.uniform(-2, 2), -L)
            stems.append(smooth_limb((x0, 1.5), (x0 + t * 3, -L * 0.5), top, 1.3, 0.6))
            tips.append(blade((top[0] - t * 1.2, top[1] + 5), (top[0] - t * 0.6, top[1] + 2), top, 1.3))
            if t < -0.3:
                lit.append(stems[-1])
        add(name, "shrub.restio", h, "Restionaceae (Cape reeds: Elegia, Thamnochortus), Table Mountain fynbos",
            [("foliage base", " ".join(stems)), side_shade(1, -50, 3, rnd), ("foliage lit", " ".join(lit)), ("trunk base", " ".join(tips))],
            species="restio", leaf="fynbos")

    # ------------------------------------------------------------ cushions and domes
    for name, seed, h, lobes, leaf in (
            ("plant/kochia-a", 241, 0.9, [(0, -14, 11, 14), (-4, -24, 7, 8), (3, -8, 10, 7)], "kochiaGreen"),
            ("plant/kochia-b", 242, 0.7, [(0, -11, 12, 11), (3, -18, 7, 6), (-4, -7, 9, 6)], "kochiaRed"),
            ("plant/kochia-c", 243, 1.0, [(0, -16, 9, 16), (1, -27, 6, 7), (-1, -8, 9, 7)], "kochiaGreen")):
        p, _ = dome(lobes, seed, shade_at=0.55, wob=0.06)
        add(name, "plant.kochia", h, "Bassia scoparia (kochia, hōkigi), Oishi Park, Lake Kawaguchi", p, species="kochia", leaf=leaf)
    for name, seed, h, n in (("plant/lavender-a", 251, 0.6, 6), ("plant/lavender-b", 252, 0.5, 4)):
        rnd = random.Random(seed)
        lobes, fl = [], []
        x = -n * 7
        for k in range(n):
            w = rnd.uniform(7, 9)
            lobes.append((x + w, -4.5, w * 1.02, 4.8))
            d, _ = blob(x + w - 0.6, -9.5, w * 0.98, 4.6, rnd, 0.14, 11)
            fl.append(d)
            x += w * 1.7
        p, _ = dome(lobes, seed, shade_at=0.6, wob=0.08)
        add(name, "plant.lavender", h, "Lavandula (lavender rows), Oishi Park and Yagisaki Park",
            p + [("flower base", " ".join(fl)), ("flower shade", poly([(-200, -8.5), (200, -9.5), (200, 0), (-200, 0)])),
                 ("flower lit", " ".join(blob(l[0] - 4, l[1] - 8.6, l[2] * 0.5, 1.6, rnd, 0.1, 8)[0] for l in lobes))],
            species="lavender", leaf="lavender", flower="lavender")
    for name, seed, h, lobes, leaf, ref in (
            ("shrub/shrub-a", 261, 1.2, [(-10, -8, 9, 7), (4, -11, 11, 9), (14, -6, 7, 6), (-2, -18, 7, 6)], "leafGreen", "Low broadleaf shrub (generic)"),
            ("shrub/shrub-b", 262, 0.8, [(-12, -6, 9, 6), (0, -9, 10, 8), (11, -5, 8, 5)], "dryGreen", "Dry-country shrub, spreading"),
            ("shrub/shrub-c", 263, 1.6, [(-6, -10, 8, 9), (6, -14, 9, 11), (-1, -24, 7, 7), (12, -6, 6, 5)], "leafDark", "Upright evergreen shrub (forest edge)"),
            ("shrub/fynbos-a", 264, 1.0, [(-14, -6, 8, 6), (-4, -10, 9, 8), (8, -9, 9, 7), (17, -5, 6, 5), (2, -17, 6, 5)], "fynbos", "Mixed fynbos shrubs (Erica, Phylica), Cape lowlands")):
        p, _ = dome(lobes, seed, wob=0.2)
        add(name, "shrub." + ("fynbos" if "fynbos" in name else "low"), h, ref, [("branch base", limb([(0, 2), (0, -5)], 2, 1))] + p, leaf=leaf)
    for name, seed, h, heads in (("shrub/protea-a", 271, 1.4, [(-8, -30), (9, -34), (2, -40)]), ("shrub/protea-b", 272, 1.0, [(-4, -26), (8, -22)])):
        lobes = [(-10, -14, 10, 9), (6, -16, 11, 10), (-2, -26, 9, 8), (14, -10, 6, 6)] if len(heads) > 2 else [(-8, -11, 9, 8), (6, -12, 9, 8), (0, -20, 7, 6)]
        p, _ = dome(lobes, seed, wob=0.22)
        fl = []
        for x, y in heads:
            fl.append(poly([(x - 4.5, y), (x - 5.5, y - 6), (x - 3, y - 4.5), (x - 2, y - 8.5), (x, y - 5.5), (x + 2, y - 8.8),
                            (x + 3, y - 4.6), (x + 5.4, y - 6.2), (x + 4.4, y), (x + 1, y + 2.4), (x - 1.4, y + 2.4)]))
        add(name, "shrub.protea", h, "Protea repens (sugarbush), Table Mountain fynbos",
            p + [("flower base", " ".join(fl)), ("flower shade", " ".join(poly([(x + 0.5, y - 9), (x + 6, y - 9), (x + 6, y + 3), (x + 0.5, y + 3)]) for x, y in heads))],
            species="protea", leaf="fynbos", flower="protea")
    for name, seed, h, lobes in (("shrub/gorse-a", 281, 1.5, [(-12, -9, 10, 9), (2, -14, 12, 12), (14, -8, 8, 8), (-3, -26, 8, 7), (8, -22, 6, 6)]),
                                 ("shrub/gorse-b", 282, 1.0, [(-9, -7, 9, 7), (5, -10, 10, 9), (-1, -18, 7, 6)])):
        rnd = random.Random(seed)
        p, _ = dome(lobes, seed, wob=0.26)
        fl = patches(lobes, rnd, k=0.6, drop=0.38)
        add(name, "shrub.gorse", h, "Ulex europaeus (gorse, whin), Holyrood Park", p + [fl], species="gorse", leaf="gorse", flower="gorse")
    for name, seed, h, lobes in (("shrub/heather-a", 291, 0.5, [(-12, -5, 10, 5), (2, -6, 11, 6), (14, -4, 7, 4)]),
                                 ("shrub/heather-b", 292, 0.4, [(-8, -4, 8, 4.5), (6, -5, 9, 5)])):
        rnd = random.Random(seed)
        p, _ = dome(lobes, seed, wob=0.2)
        fl = patches(lobes, rnd, k=0.62, drop=0.42, wob=0.36)
        add(name, "shrub.heather", h, "Calluna vulgaris (ling heather), Highland moor", p + [fl],
            species="heather", leaf="heather", flower="heather")
    for name, seed, h, lobes in (("shrub/sagebrush-a", 301, 1.0, [(-10, -12, 9, 6), (3, -15, 10, 7), (13, -11, 7, 5), (-3, -21, 6, 4)]),
                                 ("shrub/sagebrush-b", 302, 0.7, [(-7, -10, 8, 5), (6, -11, 8, 6), (0, -16, 5, 4)])):
        p, _ = dome(lobes, seed, wob=0.24)
        legs = " ".join([limb([(0, 2), (-2, -6), (-6, -10)], 1.6, 0.6), limb([(1, 2), (3, -6), (8, -9)], 1.4, 0.6), limb([(0, 1), (0.5, -9)], 1.2, 0.5)])
        add(name, "shrub.sagebrush", h, "Artemisia tridentata (big sagebrush), Owens Valley and the Alabama Hills",
            [("branch base", legs)] + p, species="sagebrush", leaf="sage")
    for name, seed, h, lobes in (("shrub/retama-a", 311, 2.0, [(-14, -14, 12, 12), (4, -18, 15, 16), (18, -12, 9, 10), (-4, -32, 10, 8)]),
                                 ("shrub/retama-b", 312, 1.3, [(-8, -10, 10, 9), (7, -12, 11, 11), (0, -22, 8, 6)])):
        p, _ = dome(lobes, seed, wob=0.12)
        twigs = " ".join(f"M {f1(l[0] - l[2] * 0.5)},{f1(l[1] + l[3] * 0.2)} L {f1(l[0] - l[2] * 0.25)},{f1(l[1] - l[3] * 0.3)}" for l in lobes[:3])
        add(name, "shrub.retama", h, "Spartocytisus supranubius (retama del Teide), Las Cañadas",
            p + [("foliage line", twigs, 0.6)], species="retama", leaf="retama", flower="retama")
    rnd = random.Random(321)
    p, _ = dome([(-9, -8, 9, 8), (5, -10, 10, 9), (-2, -18, 7, 6), (13, -6, 6, 5)], 321, wob=0.22)
    add("shrub/everlasting-a", "shrub.everlasting", 1.0, "Helichrysum (everlasting), Mackinder and Teleki valleys",
        p + [flower_spots([(-5, -17)], rnd, 1.6)], species="everlasting", leaf="silver", flower="everlasting")
    p, _ = dome([(-6, -6, 7, 6), (5, -7, 7, 6), (0, -13, 5, 4)], 322, wob=0.22)
    add("shrub/everlasting-b", "shrub.everlasting", 0.7, "Helichrysum, a small cushion between boulders",
        p, species="everlasting", leaf="silver", flower="everlasting")
    for name, seed, h, lobes in (("shrub/desert-a", 331, 0.6, [(-9, -4, 7, 4.5), (3, -6, 8, 6), (12, -3, 5, 3.5)]),
                                 ("shrub/desert-b", 332, 0.4, [(-6, -3, 6, 3.5), (5, -4, 6, 4.5)])):
        rnd = random.Random(seed)
        twigs = []
        for k in range(6):
            x0 = rnd.uniform(-8, 10)
            twigs.append(limb([(x0, -3), (x0 + rnd.uniform(-3, 3), -8 - rnd.uniform(0, 3)), (x0 + rnd.uniform(-6, 6), -10 - rnd.uniform(0, 4))], 0.7, 0.25))
        p, _ = dome(lobes, seed, wob=0.34)
        add(name, "shrub.desert", h, "Desert shrubs of the Sinai granite (Artemisia judaica, Zilla spinosa)",
            p + [("bark base", " ".join(twigs))], species="desert-shrub", leaf="sage")
    rnd = random.Random(341)
    p, _ = dome([(-10, -10, 8, 6), (6, -12, 9, 7), (-4, -20, 8, 6), (8, -24, 6, 5), (0, -30, 5, 4), (14, -8, 5, 4)], 341, wob=0.2)
    add("shrub/coffee-a", "shrub.coffee", 2.2, "Coffea arabica, Chagga home gardens on Kilimanjaro's lower slopes",
        [("trunk base", limb([(0, 2), (0, -26)], 2.2, 1))] + p,
        species="coffee", leaf="coffee", flower="coffee")
    p, _ = dome([(-8, -8, 7, 5), (5, -10, 7, 6), (-1, -17, 6, 5)], 342, wob=0.2)
    add("shrub/coffee-b", "shrub.coffee", 1.5, "Coffea arabica, young bush", [("trunk base", limb([(0, 2), (0, -14)], 1.8, 1))] + p,
        species="coffee", leaf="coffee", flower="coffee")

    # ------------------------------------------------------------ flowers and spikes
    for name, seed, h, H in (("plant/tajinaste-a", 351, 2.5, 56), ("plant/tajinaste-b", 352, 1.8, 40)):
        rnd = random.Random(seed)
        left, right = [], []
        n = 14
        for k in range(n + 1):
            t = k / n
            w = 6.2 * (1 - t) ** 0.8 * (1.1 if k % 2 else 0.92) + 0.4
            y = -8 - (H - 8) * t
            left.append((-w + rnd.uniform(-0.3, 0.3), y))
            right.append((w + rnd.uniform(-0.3, 0.3), y - 1))
        spike = poly(left + right[::-1])
        ros = [blade((0, 0), (math.cos(a) * 6, math.sin(a) * 4 - 3), (math.cos(a) * 11, math.sin(a) * 5 - 1), 2.4)
               for a in [math.radians(-175 + k * 21 + rnd.uniform(-4, 4)) for k in range(9)]]
        add(name, "plant.tajinaste", h, "Echium wildpretii (tajinaste rojo), Teide National Park",
            [("leaf base", " ".join(ros)), ("flower base", spike), side_shade(0.8, -H - 3, 2, rnd, mat="flower", lean=0.05, wig=0.5),
             ("flower lit", poly([(-5.2, -10), (-1.6, -H * 0.8), (-0.6, -H * 0.78), (-2.8, -10)]))],
            species="tajinaste", leaf="silver", flower="tajinaste")
    rnd = random.Random(361)
    stems, tufts = [], []
    for k in range(7):
        x0 = rnd.uniform(-5, 5)
        top = (x0 + rnd.uniform(-4, 4), -rnd.uniform(16, 26))
        stems.append(smooth_limb((x0, 1.5), (x0, top[1] * 0.5), top, 0.7, 0.5))
        d, _ = blob(top[0], top[1] - 1.8, 2.2, 2.6, rnd, 0.25, 7)
        tufts.append(d)
    blades, lit = tuft(362, 8, 35, 6, 10, 0.8, 0.4)
    add("plant/cottongrass-a", "plant.cottongrass", 0.35, "Eriophorum scheuchzeri (cotton grass), Riffelsee shore",
        [("foliage base", " ".join(blades)), ("stem base", " ".join(stems)), ("flower base", " ".join(tufts))],
        species="cottongrass", leaf="sedge", flower="cotton")
    for name, seed, h, fk, spikes, ref in (("plant/lupine-a", 371, 0.6, "lupine", 4, "Lupinus latifolius (broadleaf lupine), Paradise meadows"),
                                           ("plant/paintbrush-a", 372, 0.5, "paintbrush", 3, "Castilleja (scarlet and magenta paintbrush), Mount Rainier")):
        rnd = random.Random(seed)
        lv, _ = dome([(-6, -5, 6, 4), (5, -6, 6, 5), (0, -9, 4, 3)], seed, wob=0.25)
        sp, st = [], []
        for k in range(spikes):
            x = -6 + k * 12 / max(1, spikes - 1) + rnd.uniform(-1.5, 1.5)
            top = -rnd.uniform(20, 28) if fk == "lupine" else -rnd.uniform(16, 22)
            st.append(limb([(x, -6), (x + rnd.uniform(-1, 1), top + 4)], 0.9, 0.6))
            if fk == "lupine":
                sp.append(poly([(x - 2.6, top + 12), (x - 1.8, top + 4), (x - 0.4, top - 1), (x + 0.6, top - 1), (x + 2, top + 4), (x + 2.8, top + 12)]))
            else:
                sp.append(poly([(x - 2.4, top + 6), (x - 1.6, top), (x + 0.2, top - 1.6), (x + 1.8, top), (x + 2.6, top + 6), (x, top + 7)]))
        add(name, "plant." + fk, h, ref, [("stem base", " ".join(st))] + lv + [("flower base", " ".join(sp)),
            side_shade(1, -40, 0, rnd, mat="flower", wig=0.3)], species=fk, leaf="meadow", flower=fk)
    for name, seed, h, fk, ref in (("plant/wildflowers-a", 381, 0.3, "billyButton", "Craspedia (billy buttons) and Celmisia (snow daisies), Kosciuszko herbfield"),
                                   ("plant/wildflowers-b", 382, 0.4, "meadow", "Alpine meadow flowers (buttercups, arnica), Kazbek and Robson meadows"),
                                   ("plant/wildflowers-c", 383, 0.3, "daisy", "Celmisia (snow daisies), Kosciuszko; ox-eye daisies elsewhere")):
        rnd = random.Random(seed)
        lv, _ = dome([(-9, -4, 8, 4), (3, -5, 9, 5), (13, -3, 5, 3)], seed, wob=0.25)
        st, heads = [], []
        for k in range(5):
            x = rnd.uniform(-12, 14)
            top = -rnd.uniform(9, 15)
            st.append(limb([(x, -3), (x + rnd.uniform(-1.5, 1.5), top)], 0.7, 0.5))
            heads.append((x, top - 1))
        add(name, "plant.wildflowers", h, ref, [("stem base", " ".join(st))] + lv + [flower_spots(heads, rnd, 1.5)],
            species="wildflowers", leaf="meadow", flower=fk)
