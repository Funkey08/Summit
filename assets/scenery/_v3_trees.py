"""Trees for every biome (third batch). Imported by _exemplars_v3.py."""
import math
import random

from _v3_lib import (add, blade, blob, conifer, crown, f1, frond_fan, limb, poly, side_shade, smooth_closed,
                     smooth_limb)


def xf_shift(d, dx, dy):
    import re
    nums = iter(re.split(r"([-\d.]+,[-\d.]+)", d))
    out = []
    for tok in nums:
        if "," in tok and tok.replace(",", "").replace("-", "").replace(".", "").isdigit():
            x, y = tok.split(",")
            out.append(f"{f1(float(x) + dx)},{f1(float(y) + dy)}")
        else:
            out.append(tok)
    return "".join(out)


def flower_patches(lobes, rnd, k=0.3, drop=0.42):
    """Blossom as loose clusters of uneven trusses on the upper lobes: each cluster is
    two to four touching blobs of different sizes, so it never reads as a dot pattern."""
    out = []
    ys = sorted(l[1] for l in lobes)
    for cx, cy, rx, ry in lobes:
        if cy > ys[len(ys) // 2] + 2 and rnd.random() < 0.35:
            continue
        x0, y0 = cx - rx * rnd.uniform(-0.2, 0.4), cy - ry * drop
        for j in range(rnd.randint(3, 5)):
            r = rx * k * rnd.uniform(0.6, 1.2)
            d, _ = blob(x0 + rnd.uniform(-rx * 0.25, rx * 0.25), y0 + rnd.uniform(-ry * 0.2, ry * 0.25), r, r * 0.75, rnd, 0.25, 7)
            out.append(d)
    return out


def trunk_shade(pts, w0, w1):
    """The shaded right half of a trunk: a thinner limb offset to the right."""
    return limb([(x + w0 * 0.22, y) for x, y in pts], w0 * 0.5, w1 * 0.5)


def pads(lobes, seed, mat="foliage", wob=0.17, n=9, lit_k=0.62, shade_dx=0.22, shade_dy=0.5):
    """Foliage pads (pines, junipers): each pad lit on its upper left, shaded on its lower right."""
    rnd = random.Random(seed)
    base, lit, shade = [], [], []
    for cx, cy, rx, ry in lobes:
        d, _ = blob(cx, cy, rx, ry, rnd, wob, n)
        base.append(d)
        s, _ = blob(cx + rx * shade_dx, cy + ry * shade_dy, rx * 1.0, ry * 0.85, rnd, wob, n)
        shade.append(s)
        l, _ = blob(cx - rx * 0.36, cy - ry * 0.52, rx * lit_k, ry * 0.5, rnd, wob, n)
        lit.append(l)
    return [(f"{mat} base", " ".join(base)), (f"{mat} shade", " ".join(shade)), (f"{mat} lit", " ".join(lit))]


# ======================================================================= conifers
def spruce(name, seed, H, n, wbase, droop, ref, h_m, species="spruce", kind="tree.spruce", trunk_h=6,
           taper=0.95, ragged=0.15, lean=0.0, leaf="conifer", gaps=(), top_w=2.0):
    rnd = random.Random(seed)
    tiers = []
    span = H - trunk_h
    for i in range(n):
        if i in gaps:
            continue
        t = i / n
        yb = -trunk_h - span * t
        th = span / n * rnd.uniform(1.6, 2.1)
        w = top_w + wbase * (1 - t) ** taper
        wl = w * rnd.uniform(1 - ragged, 1 + ragged)
        wr = w * rnd.uniform(1 - ragged, 1 + ragged)
        tiers.append((yb, th, wl, wr, droop * (1 - t * 0.6) * rnd.uniform(0.7, 1.3)))
    # leader at the top
    tiers.append((-H + span * 0.07, span * 0.09, 1.4, 1.2, 0.4))
    paths = [("trunk base", limb([(0, 2), (lean * -trunk_h, -trunk_h - 4), (lean * -H * 0.5, -H * 0.85)], 3.2 + wbase * 0.06, 0.8))]
    paths += conifer(tiers, seed, axis_lean=lean)
    add(name, kind, h_m, ref, paths, species=species, leaf=leaf)


def tree_conifers():
    # Norway spruce, Alps: tall, drooping curtains
    spruce("tree/spruce-a", 31, 118, 11, 20, 4.5, "Picea abies (Norway spruce), Alpine valleys", 30, leaf="conifer")
    spruce("tree/spruce-b", 32, 92, 9, 17, 4.0, "Picea abies, younger, ragged", 22, ragged=0.3, gaps=(6,), leaf="conifer")
    # white / Engelmann spruce: Robson valley, narrower
    spruce("tree/spruce-c", 33, 120, 12, 13, 2.6, "Picea engelmannii x glauca (interior spruce), Robson valley", 32,
           taper=1.05, leaf="conifer")
    # black spruce, Denali taiga: thin, scraggly, a club of branches at the top
    rnd = random.Random(34)
    tiers = []
    y = -8
    for i in range(10):
        w = rnd.uniform(2.5, 5.5) * (1 - i / 14)
        tiers.append((y, rnd.uniform(5, 8), w * rnd.uniform(0.6, 1.3), w * rnd.uniform(0.6, 1.3), 1.2))
        y -= rnd.uniform(5.5, 8.5)
    tiers.append((y + 2, 11, 5.5, 5, 0.8))  # the top club
    tiers.append((y - 7, 6, 2.2, 2, 0.3))
    add("tree/spruce-d", "tree.spruce", 8, "Picea mariana (black spruce), Denali taiga: thin with a top club",
        [("trunk base", limb([(0, 2), (0.6, -40), (0.2, -80)], 2.2, 0.8))] + conifer(tiers, 34), species="spruce", leaf="conifer")
    tiers = []
    y = -6
    for i in range(8):
        w = rnd.uniform(3, 6.5) * (1 - i / 11)
        tiers.append((y, rnd.uniform(5, 9), w * rnd.uniform(0.5, 1.2), w * rnd.uniform(0.7, 1.4), 1.4))
        y -= rnd.uniform(6, 9)
    tiers.append((y + 3, 9, 4, 4.5, 0.6))
    add("tree/spruce-e", "tree.spruce", 6, "Picea mariana, leaning over permafrost",
        [("trunk base", limb([(0, 2), (-2, -30), (-4, -66)], 2.2, 0.8))] + conifer(tiers, 35, axis_lean=0.05), species="spruce", leaf="conifer")

    # subalpine fir (Abies lasiocarpa): Rainier, Robson; a very narrow spire
    spruce("tree/fir-a", 41, 110, 12, 8.5, 1.2, "Abies lasiocarpa (subalpine fir), Paradise meadows", 20, species="fir",
           kind="tree.fir", taper=0.8, ragged=0.2, leaf="conifer", top_w=2.4)
    spruce("tree/fir-b", 42, 82, 10, 7.5, 1.0, "Abies lasiocarpa, short and snow-pruned", 12, species="fir", kind="tree.fir",
           taper=0.7, ragged=0.35, leaf="conifer", top_w=2.6, gaps=(4,))
    # Douglas fir (Pseudotsuga menziesii): tall, irregular open whorls, North Shore
    rnd = random.Random(43)
    tiers = []
    y = -30
    for i in range(11):
        t = i / 11
        w = 3 + 15 * (1 - t) ** 0.8
        tiers.append((y, rnd.uniform(9, 13), w * rnd.uniform(0.7, 1.25), w * rnd.uniform(0.7, 1.25), 2.5))
        y -= rnd.uniform(8, 11) if i not in (3, 7) else 13
    tiers.append((y + 4, 10, 1.8, 1.6, 0.5))
    add("tree/douglas-fir-a", "tree.fir", 55, "Pseudotsuga menziesii (coast Douglas-fir), North Shore forest",
        [("trunk base", limb([(0, 2), (0.4, -60), (0, -120)], 5, 1.2)), ("trunk shade", trunk_shade([(0, 2), (0.4, -40)], 5, 3))]
        + conifer(tiers, 43), species="douglas-fir", leaf="conifer")
    rnd = random.Random(44)
    tiers = []
    y = -24
    for i in range(9):
        t = i / 9
        w = 3 + 13 * (1 - t) ** 0.7
        tiers.append((y, rnd.uniform(8, 12), w * rnd.uniform(0.6, 1.3), w * rnd.uniform(0.6, 1.3), 2.2))
        y -= rnd.uniform(8, 12)
    tiers.append((y + 4, 9, 1.6, 1.5, 0.4))
    add("tree/douglas-fir-b", "tree.fir", 40, "Pseudotsuga menziesii, younger, flat-topped by wind",
        [("trunk base", limb([(0, 2), (-1, -50), (-1.5, -100)], 4.4, 1.2))] + conifer(tiers, 44, axis_lean=0.01),
        species="douglas-fir", leaf="conifer")
    # red fir (Abies magnifica), Glacier Point: dense, tiered, rounded top
    spruce("tree/red-fir-a", 45, 104, 11, 14, 1.6, "Abies magnifica (California red fir), Glacier Point", 40, species="fir",
           kind="tree.fir", taper=1.0, ragged=0.18, leaf="conifer", trunk_h=10)
    # Himalayan silver fir (Abies spectabilis), Tengboche and Lho: flat layered whorls
    spruce("tree/himalayan-fir-a", 46, 100, 9, 19, 0.8, "Abies spectabilis (East Himalayan fir), Tengboche forest", 30,
           species="fir", kind="tree.fir", taper=0.85, ragged=0.25, leaf="conifer", trunk_h=10, gaps=(5,))
    spruce("tree/himalayan-fir-b", 47, 76, 8, 15, 0.8, "Abies spectabilis, wind-torn", 18, species="fir", kind="tree.fir",
           taper=0.8, ragged=0.4, leaf="conifer", trunk_h=8, gaps=(3,), lean=-0.03)

    # western red cedar (Thuja plicata): broad drooping skirt, a leader that flops over
    rnd = random.Random(51)
    tiers = []
    y = -8
    for i in range(9):
        t = i / 9
        w = 4 + 20 * (1 - t) ** 1.1
        tiers.append((y, rnd.uniform(14, 18), w * rnd.uniform(0.85, 1.15), w * rnd.uniform(0.85, 1.15), 6 * (1 - t * 0.5)))
        y -= rnd.uniform(9, 11)
    paths = [("trunk base", limb([(0, 2), (0, -20)], 7, 5))] + conifer(tiers, 51)
    paths.insert(1, ("trunk base", limb([(-6, 2), (-3, -6)], 3, 1)))
    paths.append(("foliage base", smooth_limb((0, y + 6), (2, y - 4), (7, y - 2), 3, 1)))
    add("tree/cedar-a", "tree.cedar", 45, "Thuja plicata (western redcedar), Stanley Park and the North Shore",
        paths, species="cedar", leaf="conifer")
    rnd = random.Random(52)
    tiers = []
    y = -6
    for i in range(7):
        t = i / 7
        w = 4 + 15 * (1 - t) ** 1.0
        tiers.append((y, rnd.uniform(12, 16), w * rnd.uniform(0.8, 1.2), w * rnd.uniform(0.8, 1.2), 5 * (1 - t * 0.4)))
        y -= rnd.uniform(8, 10)
    paths = [("trunk base", limb([(0, 2), (0, -14)], 6, 4.5))] + conifer(tiers, 52, axis_lean=-0.02)
    paths.append(("foliage base", smooth_limb((1, y + 6), (-1, y - 3), (-6, y - 1), 2.6, 0.8)))
    add("tree/cedar-b", "tree.cedar", 30, "Thuja plicata, younger shoreline tree", paths, species="cedar", leaf="conifer")

    # Japanese cedar (Cryptomeria japonica), Hallasan: a tall narrow cone of rounded tufts
    for name, seed, h, H, w0, ref in (("tree/cryptomeria-a", 53, 30, 104, 13, "Cryptomeria japonica (sugi), Jeju mid-slope plantations"),
                                      ("tree/cryptomeria-b", 54, 22, 80, 11, "Cryptomeria japonica, younger, uneven tufts")):
        rnd = random.Random(seed)
        lobes = []
        y = -18
        k = 0
        while y > -H + 6:
            t = (-y - 18) / (H - 24)
            w = w0 * (1 - t) ** 0.85 + 2.5
            side = -1 if k % 2 == 0 else 1
            lobes.append((side * w * rnd.uniform(0.25, 0.45), y, w * rnd.uniform(0.7, 0.85), 5.2 + 2 * (1 - t)))
            lobes.append((-side * w * rnd.uniform(0.2, 0.4), y - 3.5, w * rnd.uniform(0.55, 0.7), 4.6 + 2 * (1 - t)))
            y -= rnd.uniform(6.5, 8.5)
            k += 1
        lobes.append((rnd.uniform(-0.6, 0.6), -H + 4, 2.4, 4.5))
        add(name, "tree.cedar", h, ref, [("trunk base", limb([(0, 2), (0, -H * 0.6)], w0 * 0.3, 1.2))] + pads(lobes, seed, wob=0.14, lit_k=0.55),
            species="cryptomeria", leaf="conifer")

    # podocarps at Lake Matheson: kahikatea (tall, bare trunk, small crown on top) and rimu (weeping)
    lobes = [(-8, -96, 9, 7), (4, -100, 10, 8), (-2, -110, 9, 8), (9, -92, 7, 5), (-13, -88, 6, 5), (2, -118, 6, 5)]
    p, _ = crown(lobes, 55, shade_at=0.55)
    add("tree/podocarp-a", "tree.podocarp", 50, "Dacrycarpus dacrydioides (kahikatea), Lake Matheson swamp forest",
        [("trunk base", limb([(0, 2), (0.5, -50), (-1, -96)], 5, 2)),
         ("trunk base", limb([(-0.5, -70), (-8, -86)], 1.8, 0.8)), ("trunk base", limb([(0, -78), (7, -92)], 1.6, 0.7)),
         ("trunk shade", trunk_shade([(0, 2), (0.5, -60)], 5, 3))] + p, species="kahikatea", leaf="conifer")
    lobes = [(-10, -64, 10, 9), (6, -68, 11, 10), (-2, -80, 10, 8), (12, -56, 7, 8), (-16, -54, 6, 9), (2, -50, 9, 6)]
    p, _ = crown(lobes, 56, shade_at=0.5, wob=0.2)
    add("tree/podocarp-b", "tree.podocarp", 35, "Dacrydium cupressinum (rimu), weeping branchlets",
        [("trunk base", limb([(0, 2), (1, -40), (0, -70)], 4.4, 1.6))] + p, species="rimu", leaf="conifer")

    # European larch (Larix decidua): airy cone, branches visible, gold in autumn
    rnd = random.Random(61)
    branches, tufts = [], []
    y = -14
    for i in range(9):
        t = i / 9
        w = 3 + 16 * (1 - t)
        for s in (-1, 1):
            L = w * rnd.uniform(0.7, 1.1)
            ex, ey = s * L, y + rnd.uniform(1, 4)
            branches.append(limb([(0, y - 2), (s * L * 0.5, y - 1), (ex, ey)], 1.4, 0.5))
            tufts.append((s * L * 0.55, y - 2.5 + s * rnd.uniform(0.5, 2.5), L * 0.55, 3.4 + rnd.uniform(0, 1.2)))
        y -= rnd.uniform(7.5, 9.5)
    tufts.append((0, y + 2, 3, 6))
    p = pads(tufts, 61, wob=0.22, lit_k=0.55)
    add("tree/larch-a", "tree.larch", 25, "Larix decidua (European larch), Zermatt and Chamonix slopes",
        [("trunk base", limb([(0, 2), (0, -50), (0, y)], 3.4, 0.8)), ("branch base", " ".join(branches))] + p,
        species="larch", leaf="larchGreen")
    rnd = random.Random(62)
    branches, tufts = [], []
    y = -10
    for i in range(7):
        t = i / 7
        w = 3 + 13 * (1 - t)
        for s in (-1, 1):
            if rnd.random() < 0.2:
                continue
            L = w * rnd.uniform(0.6, 1.2)
            branches.append(limb([(0.3 * i, y - 2), (s * L * 0.5, y), (s * L, y + rnd.uniform(1, 4))], 1.3, 0.5))
            tufts.append((s * L * 0.55, y - 2, L * 0.55, 3.6))
        y -= rnd.uniform(7.5, 10)
    tufts.append((2.5, y + 2, 2.6, 5))
    p = pads(tufts, 62, wob=0.22, lit_k=0.55)
    add("tree/larch-b", "tree.larch", 18, "Larix decidua, leaning old tree near the treeline",
        [("trunk base", limb([(0, 2), (1, -30), (2.5, y)], 3, 0.8)), ("branch base", " ".join(branches))] + p,
        species="larch", leaf="larchGreen")


# ======================================================================= pines
def tree_pines():
    # Swiss stone pine (Pinus cembra): dense, broad, often multi-topped
    lobes = [(-12, -30, 12, 8), (10, -32, 13, 8), (-2, -42, 14, 9), (-14, -52, 10, 8), (12, -54, 11, 8),
             (0, -64, 12, 9), (-8, -76, 9, 7), (8, -78, 7, 7), (1, -88, 6, 6)]
    add("tree/stone-pine-a", "tree.pine", 20, "Pinus cembra (Arolla pine), Riffelalp and Aiguilles Rouges",
        [("trunk base", limb([(0, 2), (-1, -30), (1, -70)], 5, 1.6)), ("trunk shade", trunk_shade([(0, 2), (-1, -22)], 5, 3.5))]
        + pads(lobes, 71), species="stone-pine", leaf="conifer")
    lobes = [(-16, -24, 11, 7), (6, -28, 12, 8), (-6, -38, 13, 8), (14, -42, 9, 7), (-14, -48, 9, 7), (2, -54, 11, 8),
             (-6, -66, 8, 6), (10, -60, 6, 5)]
    add("tree/stone-pine-b", "tree.pine", 12, "Pinus cembra, storm-broken twin top at the treeline",
        [("trunk base", limb([(0, 2), (-2, -24), (-6, -60)], 4.6, 1.4)), ("trunk base", limb([(-1, -26), (8, -44), (10, -58)], 2.4, 1))]
        + pads(lobes, 72), species="stone-pine", leaf="conifer")
    # Jeffrey pine (Pinus jeffreyi): Sierra; open crown of separate pads on stout limbs, red-brown bark
    lim = [limb([(0, 2), (0.5, -50), (-1, -112)], 6.5, 1.5), limb([(0, -46), (-14, -56), (-24, -54)], 2.4, 1),
           limb([(0, -58), (14, -64), (22, -70)], 2.4, 1), limb([(0, -72), (-12, -80), (-18, -84)], 2, 0.8),
           limb([(0, -84), (11, -92)], 1.8, 0.8), limb([(0, -36), (12, -40), (18, -38)], 2, 0.8)]
    lobes = [(-22, -58, 14, 7), (-12, -62, 10, 6), (21, -72, 14, 7), (12, -76, 10, 6), (-16, -87, 13, 7), (-6, -92, 9, 6),
             (12, -95, 12, 7), (18, -41, 11, 6), (8, -44, 8, 5), (-2, -106, 10, 8), (3, -84, 9, 5)]
    add("tree/jeffrey-pine-a", "tree.pine", 40, "Pinus jeffreyi (Jeffrey pine), Glacier Point granite rim",
        [("trunk base", " ".join(lim)), ("trunk shade", trunk_shade([(0, 2), (0.5, -50)], 6.5, 4))] + pads(lobes, 73),
        species="jeffrey-pine", leaf="pine")
    lim = [limb([(0, 2), (3, -30), (2, -66)], 6, 1.6), limb([(2, -28), (-14, -40), (-26, -42)], 2.6, 1),
           limb([(3, -40), (18, -48), (28, -46)], 2.4, 1), limb([(2, -54), (-10, -62)], 2, 0.8)]
    lobes = [(-26, -45, 14, 7), (-16, -49, 9, 6), (27, -50, 14, 7), (17, -54, 9, 6), (-11, -66, 12, 7), (5, -74, 13, 8),
             (-2, -56, 9, 5), (12, -63, 9, 6)]
    add("tree/jeffrey-pine-b", "tree.pine", 22, "Pinus jeffreyi, wind-shaped on granite",
        [("trunk base", " ".join(lim))] + pads(lobes, 74), species="jeffrey-pine", leaf="pine")
    # Himalayan blue pine (Pinus wallichiana): drooping needle tufts on level limbs
    lim = [limb([(0, 2), (0, -50), (0, -100)], 4.6, 1.2)]
    lobes = []
    y = -24
    rnd = random.Random(75)
    for i in range(7):
        for s in (-1, 1):
            L = (20 - i * 2.2) * rnd.uniform(0.7, 1.1)
            lim.append(limb([(0, y), (s * L * 0.6, y - 1), (s * L, y + 2)], 1.6, 0.6))
            lobes.append((s * L * 0.72, y + 4, L * 0.48, 6.2))
            lobes.append((s * L * 0.3, y + 2, L * 0.32, 4.6))
        y -= rnd.uniform(9, 11)
    lobes.append((0, y + 4, 4.5, 8))
    add("tree/blue-pine-a", "tree.pine", 30, "Pinus wallichiana (blue pine), Manaslu valleys around Lho",
        [("trunk base", " ".join(lim))] + pads(lobes, 75, shade_dy=0.6), species="blue-pine", leaf="pine")
    lim = [limb([(0, 2), (-2, -40), (-1, -78)], 4, 1.2)]
    lobes = []
    y = -20
    for i in range(6):
        for s in (-1, 1):
            if rnd.random() < 0.25:
                continue
            L = (18 - i * 2.4) * rnd.uniform(0.7, 1.2)
            lim.append(limb([(-1, y), (s * L * 0.6, y - 1), (s * L, y + 2)], 1.5, 0.6))
            lobes.append((s * L * 0.72, y + 4, L * 0.5, 6))
            lobes.append((s * L * 0.3, y + 2, L * 0.32, 4.4))
        y -= rnd.uniform(9, 11)
    lobes.append((-1, y + 4, 4.5, 8))
    add("tree/blue-pine-b", "tree.pine", 20, "Pinus wallichiana, younger with gaps", [("trunk base", " ".join(lim))]
        + pads(lobes, 76, shade_dy=0.6), species="blue-pine", leaf="pine")
    # Canary Island pine (Pinus canariensis): tall straight trunk, tufts all the way along
    lim = [limb([(0, 2), (1, -60), (0, -120)], 5.5, 1.2)]
    lobes = [(-7, -42, 8, 5), (7, -50, 9, 5), (-9, -60, 11, 6), (9, -70, 12, 6), (-8, -82, 12, 7), (8, -92, 11, 7), (-4, -103, 10, 7),
             (3, -113, 7, 7), (0, -78, 8, 5), (1, -58, 6, 4), (-1, -96, 7, 5)]
    add("tree/canary-pine-a", "tree.pine", 30, "Pinus canariensis (Canary Island pine), Teide's lower slopes",
        [("trunk base", " ".join(lim)), ("trunk shade", trunk_shade([(0, 2), (1, -60)], 5.5, 3.5))] + pads(lobes, 77),
        species="canary-pine", leaf="pine")
    # Japanese red pine (Pinus densiflora): leaning red trunk, cloud-pruned pads
    lim = [limb([(0, 2), (4, -20), (14, -44), (16, -70)], 5.5, 1.6), limb([(10, -36), (-6, -46), (-18, -48)], 2.4, 0.8),
           limb([(15, -54), (28, -58)], 2, 0.8)]
    lobes = [(-20, -51, 12, 5), (29, -61, 10, 5), (14, -74, 12, 6), (2, -64, 8, 4), (20, -82, 7, 4)]
    add("tree/red-pine-a", "tree.pine", 15, "Pinus densiflora (Japanese red pine), lakeside parks",
        [("trunk base", " ".join(lim))] + pads(lobes, 78), species="red-pine", leaf="pine")
    # Hartweg's pine (Pinus hartwegii): Toluca, Orizaba; rounded crown on a tall trunk
    lobes = [(-12, -66, 11, 8), (10, -68, 12, 8), (-2, -80, 13, 9), (-15, -86, 8, 7), (12, -84, 8, 7), (0, -94, 8, 6),
             (-6, -56, 9, 5), (8, -54, 8, 5)]
    add("tree/hartweg-pine-a", "tree.pine", 25, "Pinus hartwegii, the high pine of the Mexican volcanoes",
        [("trunk base", limb([(0, 2), (-1, -40), (0, -86)], 4.8, 1.4)), ("trunk shade", trunk_shade([(0, 2), (-1, -40)], 4.8, 3))]
        + pads(lobes, 79), species="hartweg-pine", leaf="pine")
    # plantation pine (Pinus radiata / patula): Quito, Kundasang
    lobes = [(-10, -70, 10, 9), (8, -74, 11, 10), (-2, -88, 11, 10), (6, -100, 7, 7), (-8, -58, 8, 6), (11, -60, 7, 6)]
    add("tree/pine-a", "tree.pine", 28, "Pinus radiata / P. patula plantations, Andes and Kundasang hills",
        [("trunk base", limb([(0, 2), (0, -60), (0, -96)], 4.6, 1.4))] + pads(lobes, 80), species="pine", leaf="pine")
    lobes = [(-8, -60, 9, 8), (9, -64, 9, 9), (0, -76, 10, 10), (-4, -88, 7, 7), (5, -50, 7, 5)]
    add("tree/pine-b", "tree.pine", 20, "Pinus patula, slender plantation tree",
        [("trunk base", limb([(0, 2), (1, -50), (0, -84)], 3.8, 1.2))] + pads(lobes, 81), species="pine", leaf="pine")


# ======================================================================= broadleaves and dry-country trees
def tree_broadleaves():
    # Lombardy poplar (Populus nigra 'Italica'): Doğubayazıt streets
    lobes = [(-3, -24, 7, 10), (3, -36, 7, 12), (-2, -50, 7, 12), (2, -64, 6, 11), (-1, -78, 5, 9), (0.5, -90, 3, 6)]
    p, _ = crown(lobes, 91, shade_at=0.45, wob=0.12)
    add("tree/poplar-a", "tree.poplar", 25, "Populus nigra 'Italica' (Lombardy poplar), eastern Anatolia",
        [("trunk base", limb([(0, 2), (0, -20)], 3, 2)), p[0], side_shade(1.2, -100, -10, random.Random(91), lean=0.0), p[2]],
        species="poplar", leaf="leafGreen")
    lobes = [(-2, -22, 6, 9), (2, -34, 7, 11), (-1, -48, 6, 11), (1, -60, 5, 9), (0, -71, 3, 6)]
    p, _ = crown(lobes, 92, shade_at=0.45, wob=0.14)
    add("tree/poplar-b", "tree.poplar", 18, "Populus nigra 'Italica', younger", [("trunk base", limb([(0, 2), (0.4, -18)], 2.6, 1.8)),
        p[0], side_shade(1.0, -80, -10, random.Random(92)), p[2]], species="poplar", leaf="leafGreen")
    # aspen (Populus tremuloides): Robson valley meadow; birch (Betula litwinowii) at Gergeti: pale trunks
    for name, seed, h, ref, sp, lobes, lean in (
            ("tree/aspen-a", 93, 18, "Populus tremuloides (trembling aspen), Robson valley meadow", "aspen",
             [(-6, -50, 9, 9), (6, -56, 10, 10), (-2, -66, 9, 9), (8, -42, 7, 6), (-8, -40, 6, 6), (1, -76, 6, 6)], 0.02),
            ("tree/aspen-b", 94, 14, "Populus tremuloides, a slim stem in a clone", "aspen",
             [(-4, -44, 7, 8), (5, -50, 8, 9), (0, -60, 7, 8), (-6, -36, 5, 5), (2, -68, 4, 5)], -0.03),
            ("tree/birch-a", 95, 15, "Betula litwinowii (Caucasian birch), the Gergeti wood below Trinity Church", "birch",
             [(-8, -40, 9, 8), (6, -46, 10, 9), (-2, -58, 10, 9), (10, -34, 6, 6), (-12, -30, 6, 5), (3, -68, 6, 6)], 0.05)):
        p, _ = crown(lobes, seed, wob=0.17)
        top = min(l[1] for l in lobes) + 4
        tr = [(0, 2), (lean * 30, -30), (lean * 60, top)]
        add(name, "tree." + sp, h, ref, [("bark base", limb(tr, 3.4, 1.2)), ("bark shade", trunk_shade(tr, 3.4, 1.2)), ("bark line", f"M {f1(-0.6)},{-12} l 1.4,-0.6 M {f1(0.8)},{-22} l -1.4,-0.5 M {f1(lean*30-0.6)},{-34} l 1.3,-0.6", 0.7)]
            + p, species=sp, leaf="leafGreen")
    # walnut (Juglans regia): Imlil's valley floor; broad, open, light
    lobes = [(-30, -36, 15, 10), (-10, -44, 18, 12), (14, -42, 17, 12), (32, -34, 13, 9), (-20, -56, 14, 10), (6, -60, 16, 11),
             (24, -52, 10, 8), (-4, -72, 11, 7)]
    p, _ = crown(lobes, 96, shade_at=0.58)
    add("tree/walnut-a", "tree.walnut", 18, "Juglans regia (walnut), Imlil and the Mizane valley floor",
        [("trunk base", " ".join([limb([(0, 2), (0, -18), (-12, -36)], 7, 2), limb([(0, -16), (14, -34)], 4, 1.5),
                                  limb([(0, -18), (2, -48)], 3, 1.2)]))] + p, species="walnut", leaf="leafGreen")
    lobes = [(-20, -30, 13, 9), (0, -36, 15, 11), (18, -32, 12, 9), (-10, -48, 12, 9), (10, -50, 11, 9), (0, -60, 8, 6)]
    p, _ = crown(lobes, 97, shade_at=0.58)
    add("tree/walnut-b", "tree.walnut", 12, "Juglans regia, younger, by a terrace wall",
        [("trunk base", " ".join([limb([(0, 2), (-1, -18), (-10, -30)], 5, 1.6), limb([(-1, -16), (10, -28)], 3, 1.2)]))] + p,
        species="walnut", leaf="leafGreen")
    # zelkova (Zelkova serrata): vase shaped, Kawaguchi streets
    lobes = [(-26, -58, 13, 11), (-8, -66, 15, 12), (12, -66, 15, 12), (28, -56, 12, 10), (-16, -80, 12, 9), (6, -84, 13, 9),
             (-4, -94, 8, 6), (22, -74, 8, 7)]
    p, _ = crown(lobes, 98, shade_at=0.6)
    add("tree/zelkova-a", "tree.zelkova", 15, "Zelkova serrata (keyaki), vase-shaped street tree, Fujikawaguchiko",
        [("trunk base", " ".join([limb([(0, 2), (0, -20), (-16, -52)], 6, 1.6), limb([(0, -18), (16, -52)], 4, 1.4),
                                  limb([(0, -20), (-2, -62)], 3, 1.2), limb([(0, -22), (8, -60)], 2.4, 1)]))] + p,
        species="zelkova", leaf="leafGreen")
    # juniper (Juniperus excelsa / thurifera): Damavand slopes, Toubkal; gnarled and patchy
    for name, seed, h, ref, lobes, tr in (
            ("tree/juniper-a", 101, 8, "Juniperus thurifera (Atlas juniper), High Atlas above Imlil",
             [(-8, -22, 10, 8), (8, -28, 11, 9), (-2, -38, 10, 9), (12, -16, 7, 6), (-14, -14, 7, 5), (2, -48, 6, 6)],
             [limb([(0, 2), (-3, -10), (2, -22)], 5, 2), limb([(-2, -8), (-12, -14)], 2.4, 1)]),
            ("tree/juniper-b", 102, 6, "Juniperus excelsa (Grecian juniper), Alborz slopes around Damavand",
             [(-12, -20, 9, 7), (4, -24, 10, 8), (16, -30, 7, 7), (-4, -34, 8, 6), (10, -40, 5, 5)],
             [limb([(0, 2), (3, -10), (12, -26)], 4.6, 1.6), limb([(2, -8), (-10, -18)], 2.6, 1)]),
            ("tree/juniper-c", 103, 4, "Juniperus, a low wind-sculpted bush-tree",
             [(-14, -10, 10, 6), (2, -14, 12, 8), (14, -10, 8, 5), (-4, -22, 7, 5)],
             [limb([(0, 2), (-2, -8)], 3.4, 2)])):
        add(name, "tree.juniper", h, ref, [("trunk base", " ".join(tr))] + pads(lobes, seed, wob=0.2), species="juniper", leaf="juniper")
    # eucalyptus (E. globulus): Quito's slopes; tall, pale trunk, clumpy drooping crown
    lim = [limb([(0, 2), (1, -50), (-4, -90)], 5, 1.4), limb([(1, -56), (12, -78), (16, -96)], 2.4, 1),
           limb([(-2, -72), (-14, -86)], 1.8, 0.8)]
    lobes = [(-14, -88, 9, 8), (-4, -100, 9, 9), (14, -96, 8, 9), (8, -108, 7, 7), (-18, -76, 6, 7), (20, -84, 5, 7), (-2, -84, 6, 5)]
    p, _ = crown(lobes, 104, shade_at=0.55, wob=0.2)
    add("tree/eucalyptus-a", "tree.eucalyptus", 40, "Eucalyptus globulus (blue gum), plantations above Quito",
        [("bark base", " ".join(lim)), ("bark shade", trunk_shade([(0, 2), (1, -50)], 5, 3)),
         ("bark line", "M -0.5,-20 l 0.6,-9 M 1.2,-38 l -0.4,-7", 0.8)] + p, species="eucalyptus", leaf="eucalyptus")
    lim = [limb([(0, 2), (-2, -40), (2, -70)], 5, 1.4), limb([(-1, -44), (-12, -60)], 2.4, 0.9)]
    lobes = [(-12, -62, 8, 8), (2, -76, 9, 9), (10, -66, 7, 7), (-4, -86, 6, 6), (-6, -70, 5, 5)]
    p, _ = crown(lobes, 105, wob=0.2)
    add("tree/eucalyptus-b", "tree.eucalyptus", 28, "Eucalyptus globulus, younger, thin crown",
        [("bark base", " ".join(lim)), ("bark shade", trunk_shade([(0, 2), (-2, -40), (2, -70)], 4.2, 1.2))] + p, species="eucalyptus", leaf="eucalyptus")
    # snow gum (Eucalyptus pauciflora subsp. niphophila): twisted multi-stems, streaked bark
    lim = [limb([(-2, 2), (-6, -12), (-16, -24), (-20, -34)], 4.5, 1.4), limb([(2, 2), (4, -14), (2, -28), (8, -40)], 4, 1.2),
           limb([(0, 2), (10, -10), (20, -20)], 3, 1)]
    lobes = [(-20, -36, 11, 7), (6, -42, 12, 8), (22, -24, 9, 6), (-6, -48, 9, 6), (-10, -30, 6, 4)]
    p, _ = crown(lobes, 106, wob=0.2)
    add("tree/snow-gum-a", "tree.eucalyptus", 7, "Eucalyptus pauciflora subsp. niphophila (snow gum), below Kosciuszko",
        [("bark base", " ".join(lim)), ("bark line", "M -5,-8 C -6,-12 -9,-18 -13,-22 M 4,-6 C 4,-14 3,-20 3,-26", 0.7)] + p,
        species="snow-gum", leaf="eucalyptus")
    lim = [limb([(0, 2), (-4, -14), (2, -26), (-2, -36)], 4, 1.2), limb([(-2, -10), (-14, -20)], 2.2, 0.8)]
    lobes = [(-14, -24, 9, 6), (2, -38, 10, 7), (12, -30, 7, 6), (-4, -28, 6, 4)]
    p, _ = crown(lobes, 107, wob=0.2)
    add("tree/snow-gum-b", "tree.eucalyptus", 5, "Eucalyptus pauciflora, single crooked stem",
        [("bark base", " ".join(lim)), ("bark line", "M -2,-6 C -3,-10 -2,-16 0,-22", 0.7)] + p, species="snow-gum", leaf="eucalyptus")
    # rhododendron tree (Rhododendron arboreum): Tengboche; gnarled, dense, red flower trusses
    lim = [limb([(0, 2), (-4, -10), (-10, -22)], 4.4, 1.4), limb([(-1, -6), (8, -16), (14, -24)], 3.4, 1.2)]
    lobes = [(-16, -26, 11, 8), (2, -30, 13, 9), (16, -26, 9, 7), (-6, -40, 10, 7), (8, -42, 8, 6)]
    p, _ = crown(lobes, 108, shade_at=0.55)
    rnd = random.Random(108)
    fl = flower_patches(lobes, rnd)
    add("tree/rhododendron-a", "tree.rhododendron", 8, "Rhododendron arboreum (lali guras), Tengboche forest in flower",
        [("trunk base", " ".join(lim))] + p + [("flower base", " ".join(fl))], species="rhododendron", leaf="leafDark", flower="rhododendron")
    lim = [limb([(0, 2), (2, -10), (-2, -18)], 3.6, 1.2)]
    lobes = [(-10, -20, 9, 7), (6, -22, 10, 8), (-2, -32, 8, 6), (14, -16, 6, 5)]
    p, _ = crown(lobes, 109)
    fl = flower_patches(lobes, rnd)
    add("tree/rhododendron-b", "tree.rhododendron", 5, "Rhododendron arboreum, a bushy young tree",
        [("trunk base", " ".join(lim))] + p + [("flower base", " ".join(fl))], species="rhododendron", leaf="leafDark", flower="rhododendron")
    # giant heather (Erica trimera / arborea): Rwenzori, moss-hung, gnarled
    lim = [limb([(0, 2), (-3, -14), (-8, -30), (-6, -46)], 4, 1.2), limb([(-2, -12), (8, -24), (10, -40)], 3, 1),
           limb([(-6, -26), (-16, -34)], 2, 0.8)]
    lobes = [(-8, -48, 7, 6), (10, -42, 6, 6), (-16, -36, 6, 5), (2, -32, 5, 4), (-4, -20, 4, 3)]
    p = pads(lobes, 110, wob=0.24)
    moss = []
    for x, y, L in ((-6, -44, 10), (10, -38, 9), (-15, -33, 8), (2, -28, 7)):
        moss.append(smooth_limb((x - 1, y), (x - 2, y + L * 0.5), (x - 1, y + L), 2.4, 0.6))
    add("tree/giant-heather-a", "tree.heather", 9, "Erica trimera (giant heather), moss-hung, Bujuku valley, Rwenzori",
        [("trunk base", " ".join(lim))] + p + [("foliage base", " ".join(moss))], species="giant-heather", leaf="moss")
    lim = [limb([(0, 2), (4, -12), (2, -26), (6, -36)], 3.4, 1), limb([(3, -16), (-8, -26)], 2.2, 0.8)]
    lobes = [(6, -38, 6, 5), (-9, -28, 6, 5), (0, -22, 4, 3)]
    p = pads(lobes, 111, wob=0.24)
    moss = [smooth_limb((5, -34), (4, -28), (5, -22), 2, 0.5), smooth_limb((-9, -25), (-10, -20), (-9, -15), 2, 0.5)]
    add("tree/giant-heather-b", "tree.heather", 6, "Erica trimera, younger, bearded with Usnea",
        [("trunk base", " ".join(lim))] + p + [("foliage base", " ".join(moss))], species="giant-heather", leaf="moss")
    # Polylepis (queñua): twisted, peeling red bark, small dark crown, Andes above the treeline
    lim = [limb([(0, 2), (-3, -8), (0, -16), (-4, -26)], 4, 1.4), limb([(1, 2), (5, -8), (4, -18), (9, -26)], 3, 1),
           limb([(-1, -14), (-10, -20)], 1.8, 0.7)]
    lobes = [(-6, -30, 9, 6), (8, -30, 8, 6), (-12, -22, 6, 4), (2, -36, 6, 4)]
    add("tree/polylepis-a", "tree.polylepis", 5, "Polylepis (queñua), high Andean woodland patches",
        [("bark base", " ".join(lim)), ("bark line", "M -1,-4 l 2,-1.5 M 4,-10 l -1.6,-1.2 M -2,-18 l 1.8,-1.4", 0.7)]
        + pads(lobes, 112, wob=0.22), species="polylepis", leaf="leafDark", extra={"bark": "red"})
    # kiawe (Prosopis pallida): Diamond Head's dry slopes; wide, flat, multi-stemmed
    lim = [limb([(-2, 2), (-6, -10), (-20, -22)], 4, 1.4), limb([(2, 2), (6, -12), (18, -24)], 4, 1.4), limb([(0, 2), (0, -20)], 3, 1.2)]
    lobes = [(-30, -24, 12, 6), (-12, -28, 13, 7), (8, -30, 13, 7), (26, -26, 11, 6), (-2, -36, 10, 5), (-20, -32, 7, 4)]
    p, _ = crown(lobes, 113, shade_at=0.5, wob=0.2)
    add("tree/kiawe-a", "tree.kiawe", 9, "Prosopis pallida (kiawe), the dry slopes of Lēʻahi",
        [("trunk base", " ".join(lim))] + p, species="kiawe", leaf="dryGreen")
    # banyan (Ficus benghalensis / Ficus spp.): Batur shore, Sigiriya; huge crown, aerial roots
    lim = [limb([(0, 2), (0, -24)], 12, 8), limb([(-2, -20), (-30, -34)], 5, 2), limb([(2, -20), (32, -36)], 5, 2),
           limb([(-22, 2), (-22, -30)], 1.6, 1.4), limb([(20, 2), (21, -32)], 1.6, 1.4), limb([(-34, 1), (-33, -32)], 1.2, 1)]
    lobes = [(-44, -38, 18, 10), (-20, -46, 22, 14), (6, -50, 22, 15), (32, -44, 20, 12), (52, -36, 13, 8),
             (-30, -60, 15, 10), (0, -66, 18, 11), (24, -60, 15, 10)]
    p, _ = crown(lobes, 114, shade_at=0.55)
    add("tree/banyan-a", "tree.banyan", 20, "Ficus benghalensis (banyan), village and temple tree, Bali and Sri Lanka",
        [("trunk base", " ".join(lim)), ("trunk shade", trunk_shade([(0, 2), (0, -22)], 12, 9))] + p, species="banyan", leaf="leafDark")
    # frangipani (Plumeria): Sigiriya gardens, Waikīkī; stubby forked limbs, leaf rosettes, white blossom
    lim = [limb([(0, 2), (0, -10)], 4, 3.2), limb([(0, -9), (-10, -20), (-14, -30)], 2.6, 1.6), limb([(0, -9), (8, -22), (14, -28)], 2.6, 1.6),
           limb([(0, -10), (2, -26), (0, -34)], 2.4, 1.6), limb([(-10, -20), (-20, -24)], 2, 1.4)]
    lobes = [(-15, -32, 7, 4.5), (15, -30, 7, 4.5), (0, -37, 7, 4.5), (-21, -26, 5, 3.5)]
    p, _ = crown(lobes, 115, shade_at=0.6, wob=0.22)
    rnd = random.Random(115)
    fl = flower_patches(lobes[:3], rnd, k=0.2, drop=0.55)
    add("tree/frangipani-a", "tree.frangipani", 5, "Plumeria (frangipani, araliya), Sigiriya water gardens",
        [("trunk base", " ".join(lim))] + p + [("flower base", " ".join(fl))], species="frangipani", leaf="leafGreen", flower="frangipani")
    # rainforest emergents and canopy trees: tall clean bole, buttress, broad flat crown
    for name, seed, h, ref, lobes, lim in (
            ("tree/rainforest-a", 116, 45, "Dipterocarp emergent (Shorea / Dryobalanops), Kinabalu foothills",
             [(-30, -108, 15, 8), (-10, -114, 18, 10), (14, -112, 17, 10), (32, -104, 12, 7), (0, -124, 12, 7), (-20, -98, 9, 5)],
             [limb([(0, 2), (0.5, -60), (0, -104)], 6, 3), limb([(0, -100), (-24, -106)], 2.6, 1), limb([(0, -100), (26, -104)], 2.6, 1),
              poly([(-10, 2), (-2, -14), (-1, 2)]), poly([(9, 2), (2, -16), (1, 2)])]),
            ("tree/rainforest-b", 117, 30, "Montane rainforest canopy tree, Kilimanjaro and Mount Kenya forest belt",
             [(-24, -62, 14, 10), (-4, -70, 17, 12), (18, -64, 14, 10), (-14, -80, 11, 8), (8, -84, 12, 8), (28, -54, 8, 6)],
             [limb([(0, 2), (-1, -40), (-4, -62)], 5, 2), limb([(-1, -44), (14, -62)], 2.6, 1), poly([(-8, 2), (-2, -10), (-1, 2)])]),
            ("tree/rainforest-c", 118, 25, "Cloud-forest tree with epiphytes, Machu Picchu and Carstensz foothills",
             [(-16, -50, 12, 9), (2, -56, 14, 10), (18, -48, 10, 8), (-6, -66, 10, 8), (10, -68, 8, 6)],
             [limb([(0, 2), (2, -30), (-2, -52)], 4.4, 1.6), limb([(2, -28), (16, -44)], 2.2, 0.9), limb([(1, -36), (-12, -46)], 2, 0.8)])):
        p, _ = crown(lobes, seed, shade_at=0.55)
        add(name, "tree.rainforest", h, ref, [("trunk base", " ".join(lim))] + p, species="rainforest", leaf="leafDark")


# ======================================================================= palms, tree ferns and Afroalpine giants
def tree_tropical():
    rnd = random.Random(121)
    # coconut palms: tall, curved, leaning trunks; drooping fronds with notched edges
    for name, seed, h, lean, H, ref in (("tree/coconut-a", 121, 20, 18, 110, "Cocos nucifera, Waikīkī beach"),
                                         ("tree/coconut-b", 122, 15, -26, 84, "Cocos nucifera, leaning over the sand"),
                                         ("tree/coconut-c", 123, 12, 6, 66, "Cocos nucifera, younger, upright")):
        rnd = random.Random(seed)
        top = (lean, -H)
        trunk = smooth_limb((0, 2), (lean * 0.15, -H * 0.55), top, 5, 2.8, 14)
        specs = []
        for k in range(9):
            ang = -150 + k * 37 + rnd.uniform(-10, 10)
            L = H * rnd.uniform(0.32, 0.42)
            droop = L * (0.25 + 0.45 * abs(math.sin(math.radians(ang))))
            specs.append((ang, L, droop))
        fr = frond_fan(top[0], top[1], specs, rnd, w=4.2, teeth=7, tooth=0.65)
        nuts = []
        for dx, dy in ((-2.5, 2.5), (1.5, 3.2), (3.5, 1.4)):
            d, _ = blob(top[0] + dx, top[1] + dy, 2.2, 2.0, rnd, 0.1, 7)
            nuts.append(d)
        rings = " ".join(f"M {f1(lean * (t ** 1.6) - 2)},{f1(-H * t)} l 4,0.6" for t in (0.2, 0.36, 0.52, 0.68))
        add(name, "tree.palm", h, ref, [("trunk base", trunk), ("trunk line", rings, 0.6), ("leaf base", " ".join(fr)),
             ("leaf shade", poly([(top[0] - 80, top[1] + 3), (top[0] + 80, top[1] + 1), (top[0] + 80, top[1] + 80), (top[0] - 80, top[1] + 80)])),
             ("leaf lit", " ".join(fr[2:5])), ("stem base", " ".join(nuts))], species="coconut", leaf="palm")
    # date palms: straight trunk with leaf-base texture, stiff upright fronds, dense crown
    for name, seed, h, H, ref in (("tree/date-palm-a", 124, 18, 100, "Phoenix dactylifera, the monastery garden at St Catherine's"),
                                  ("tree/date-palm-b", 125, 10, 62, "Phoenix dactylifera, young, with old fronds hanging")):
        rnd = random.Random(seed)
        top = (rnd.uniform(-2, 2), -H)
        trunk = limb([(0, 2), (top[0] * 0.5, -H * 0.5), top], 6, 4.6)
        specs = [(-120 + k * 30 + rnd.uniform(-8, 8), H * rnd.uniform(0.26, 0.34), H * 0.06 * abs(k - 4)) for k in range(9)]
        specs += [(-160 + rnd.uniform(-8, 8), H * 0.24, H * 0.2), (160 + rnd.uniform(-8, 8), H * 0.22, H * 0.18)]
        fr = frond_fan(top[0], top[1], specs, rnd, w=3.2, teeth=9, tooth=0.5)
        ticks = " ".join(f"M {f1(top[0] * t - 3)},{f1(-H * t)} l 3,-1.6 l 3,1.6" for t in (0.15, 0.3, 0.45, 0.6, 0.75))
        add(name, "tree.palm", h, ref, [("trunk base", trunk), ("trunk shade", limb([(1.6, 2), (top[0] * 0.5 + 1.6, -H * 0.5), (top[0] + 1.4, -H)], 2.6, 2)),
             ("trunk line", ticks, 0.6), ("leaf base", " ".join(fr)),
             ("leaf shade", poly([(top[0] - 60, top[1] + 4), (top[0] + 60, top[1]), (top[0] + 60, top[1] + 60), (top[0] - 60, top[1] + 60)])),
             ("leaf lit", " ".join(fr[1:4]))], species="date-palm", leaf="palmDusty")
    # royal / areca palms for Sigiriya and Moshi gardens: slim, feathery
    rnd = random.Random(126)
    H = 80
    top = (4, -H)
    fr = frond_fan(top[0], top[1], [(-100, 26, 14), (-55, 28, 8), (-15, 26, 4), (25, 28, 6), (70, 27, 12), (115, 24, 16)], rnd, 3.4, 8, 0.55)
    add("tree/areca-palm-a", "tree.palm", 12, "Areca catechu / Roystonea, garden palms in Sri Lanka and Moshi",
        [("trunk base", smooth_limb((0, 2), (3, -40), top, 3.2, 2.2)), ("stem base", limb([(top[0], top[1] + 12), top], 3.6, 3)),
         ("leaf base", " ".join(fr)), ("leaf shade", poly([(top[0] - 60, top[1] + 2), (top[0] + 60, top[1]), (top[0] + 60, top[1] + 40), (top[0] - 60, top[1] + 40)])),
         ("leaf lit", " ".join(fr[1:3]))], species="areca", leaf="palm")

    # tree ferns (Cyathea / Dicksonia): shaggy trunk, a crown of arching lacy fronds
    for name, seed, h, H, lean, ref, lf in (
            ("tree/tree-fern-a", 131, 6, 60, 6, "Cyathea (tree fern), Kinabalu and Kilimanjaro montane forest", "fern"),
            ("tree/tree-fern-b", 132, 4, 42, -5, "Cyathea / Dicksonia, a younger fern by a stream (Taranaki, Lake Matheson)", "fern")):
        rnd = random.Random(seed)
        top = (lean, -H)
        specs = []
        for k in range(11):
            ang = -140 + k * 28 + rnd.uniform(-7, 7)
            L = H * rnd.uniform(0.42, 0.56)
            specs.append((ang, L, L * (0.3 + 0.55 * abs(math.sin(math.radians(ang))))))
        fr = frond_fan(top[0], top[1], specs, rnd, w=3.6, teeth=13, tooth=0.6, both=True, n=40)
        shag = " ".join(f"M {f1(lean * t - 2.5)},{f1(-H * t)} l 2.5,1.5 l 2.5,-1.5" for t in (0.25, 0.45, 0.65, 0.82))
        add(name, "tree.treefern", h, ref, [("trunk base", smooth_limb((0, 2), (lean * 0.3, -H * 0.5), top, 5, 4)), ("trunk line", shag, 0.6),
             ("leaf base", " ".join(fr)), ("leaf shade", poly([(top[0] - 60, top[1] + 2), (top[0] + 60, top[1] - 1), (top[0] + 60, top[1] + 60), (top[0] - 60, top[1] + 60)])),
             ("leaf lit", " ".join(fr[1:4]))], species="tree-fern", leaf=lf)

    # giant groundsel (Dendrosenecio kilimanjari / adnivalis): stout stems wrapped in a skirt of dead leaves,
    # each crowned by a cabbage-like rosette of broad leaves
    def rosette(cx, cy, r, rnd):
        leaves = []
        n = 9
        for k in range(n):
            a = math.radians(-160 + k * (140 / (n - 1)) + rnd.uniform(-6, 6))
            L = r * rnd.uniform(0.85, 1.15) * (0.8 if abs(math.degrees(a) + 90) < 30 else 1.0)
            tip = (cx + math.cos(a) * L * 1.15, cy + math.sin(a) * L * 0.95)
            mid = (cx + math.cos(a) * L * 0.6, cy + math.sin(a) * L * 0.6 - 1.2)
            leaves.append(blade((cx, cy + 1), mid, tip, r * 0.34))
        d, _ = blob(cx, cy - r * 0.2, r * 0.55, r * 0.42, rnd, 0.1, 8)
        return leaves + [d]

    for name, seed, h, ref, stems in (
            ("plant/groundsel-a", 141, 5, "Dendrosenecio kilimanjari (giant groundsel), Barranco and Kibo's moorland",
             [((0, 2), (-3, -26), (-13, -44)), ((-1, -24), (7, -34), (11, -50)), ((-1, -28), (-1, -46), (0, -62))]),
            ("plant/groundsel-b", 142, 3.5, "Dendrosenecio adnivalis, Rwenzori: a two-headed stem in the bog",
             [((0, 2), (1, -22), (-7, -36)), ((1, -20), (7, -30), (9, -42))]),
            ("plant/groundsel-c", 143, 2, "Dendrosenecio keniodendron, Mount Kenya: a young single rosette on a short stem",
             [((0, 2), (0.5, -8), (1, -18))])):
        rnd = random.Random(seed)
        stems_d, skirts, heads, shades, lits = [], [], [], [], []
        for p0, p1, p2 in stems:
            stems_d.append(smooth_limb(p0, p1, p2, 7, 5.5))
            # the shaggy skirt of dead leaves under the head, ragged at the bottom
            L = min(18, (p0[1] - p2[1]) * 0.55)
            sk = [(p2[0] - 4.6, p2[1] - 2), (p2[0] + 4.6, p2[1] - 2)]
            for k in range(6):
                t = k / 5
                sk.append((p2[0] + 4.6 - 9.2 * t + rnd.uniform(-0.4, 0.4), p2[1] + L * (0.75 + 0.25 * ((k % 2) * 1.0)) + rnd.uniform(-1, 1)))
            skirts.append(poly(sk))
            heads += rosette(p2[0], p2[1] - 3, 9 if len(stems) > 1 else 10, rnd)
            sd, _ = blob(p2[0] + 5, p2[1] + 1, 12, 6, rnd, 0.15, 8)
            shades.append(sd)
            ld, _ = blob(p2[0] - 6, p2[1] - 10, 6, 4, rnd, 0.2, 8)
            lits.append(ld)
        add(name, "plant.groundsel", h, ref, [("trunk base", " ".join(stems_d + skirts)),
             ("trunk shade", " ".join(xf_shift(sk, 2.2, 0) for sk in skirts)),
             ("trunk line", " ".join(f"M {f1(s[2][0] - 2.5)},{f1(s[2][1] + 3)} l 0.6,6 M {f1(s[2][0] + 1.5)},{f1(s[2][1] + 4)} l 0.4,7" for s in stems), 0.6),
             ("leaf base", " ".join(heads)), ("leaf shade", " ".join(shades)), ("leaf lit", " ".join(lits))],
            species="groundsel", leaf="groundsel")
    # giant lobelia (Lobelia deckenii / telekii): a feathery, tapering spike over a cabbage rosette
    for name, seed, h, H, w, ref in (("plant/lobelia-a", 151, 2.5, 50, 5.6, "Lobelia deckenii (giant lobelia), Mount Kenya and Kilimanjaro"),
                                      ("plant/lobelia-b", 152, 1.6, 34, 4.6, "Lobelia telekii, a slimmer woolly spike")):
        rnd = random.Random(seed)
        left, right = [], []
        n = 18
        for k in range(n + 1):
            t = k / n
            ww = w * (1 - t * 0.35 - max(0, t - 0.8) * 2.2) * (1.07 if k % 2 else 0.97)
            y = -9 - (H - 10) * t
            left.append((-ww + rnd.uniform(-0.3, 0.3), y))
            right.append((ww * rnd.uniform(0.92, 1.06), y - 1.2))
        column = poly(left + [(-w * 0.2, -H - 1.5), (0.3, -H - 2.2), (w * 0.25, -H - 1.4)] + right[::-1])
        ros = []
        for k in range(11):
            a = math.radians(-172 + k * 16.4 + rnd.uniform(-4, 4))
            L = rnd.uniform(9, 12)
            ros.append(blade((0, 0), (math.cos(a) * L * 0.55, math.sin(a) * L * 0.7 - 2), (math.cos(a) * L, math.sin(a) * L * 0.75 - 1), 2.8))
        add(name, "plant.lobelia", h, ref, [("leaf base", " ".join(ros)), ("leaf shade", poly([(0, -14), (16, -14), (16, 2), (0, 2)])),
             ("foliage base", column),
             side_shade(0.8, -H - 4, 2, rnd, lean=0.04, wig=0.6),
             ("foliage lit", poly([(-w * 0.95, -11), (-w * 0.5, -H * 0.82), (-w * 0.2, -H * 0.8), (-w * 0.45, -11)]))],
            species="lobelia", leaf="lobelia")
    # cardón (Echinopsis atacamensis / Trichocereus): Andean columnar cactus
    for name, seed, h, arms, ref in (("plant/cardon-a", 161, 6, [((0, -40), (-14, -42), (-14, -64)), ((0, -52), (12, -54), (12, -72))],
                                      "Echinopsis atacamensis (cardón), Andean puna and the Aconcagua approaches"),
                                     ("plant/cardon-b", 162, 3, [((0, -26), (9, -28), (9, -40))], "Echinopsis, young cardón with one arm")):
        trunk = limb([(0, 2), (0.5, -40), (0, -84 if len(arms) > 1 else -54)], 9, 8)
        ap = [smooth_limb(a, (b[0], a[1] + 2), c, 6.4, 6.0) for a, b, c in arms]
        tops = " ".join(poly([(x - 3, y), (x - 1.5, y - 2.6), (x + 1.5, y - 2.6), (x + 3, y)]) for x, y in [a[2] for a in arms] + [(0, -84 if len(arms) > 1 else -54)])
        ribs = "M -1.6,0 L -1.2,-78 M 2,0 L 2.2,-78" if len(arms) > 1 else "M -1.4,0 L -1.2,-50 M 2,0 L 2.2,-50"
        add(name, "plant.cactus", h, ref, [("foliage base", " ".join([trunk] + ap + [tops])),
             side_shade(1.5, -90, 2, random.Random(seed), wig=0.6), ("foliage line", ribs, 0.6)], species="cardon", leaf="cactus")


def build():
    tree_conifers()
    tree_pines()
    tree_broadleaves()
    tree_tropical()
