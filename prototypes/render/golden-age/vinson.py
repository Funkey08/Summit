"""Mount Vinson (4,892 m, Antarctica) from Vinson Base Camp on the Branscomb Glacier, as a golden-age travel poster.

Run: export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age
     nice uv run --with numpy --with pillow --with skia-python python vinson.py
References (references/vinson/): notes.md (a long high wall with a broad snow plateau and ONE modest summit hump, not a
spike; Mount Shinn a sharper snow pyramid to the left; dark rock ribs slanting diagonally down the steep lower face
between white gullies; the glacier flat to the horizon with long aligned sastrugi and patches of blue ice; no plants,
no animals, no haze; deep cobalt sky, blue shadows on snow; in December the sun never sets: at 21:00 it swings west,
behind the camera, and lights the face warm gold-pink); ref-1 (base camp view: the white massif with brown-grey
diagonal ribs, a red-and-white Twin Otter on skis), ref-4 (yellow/orange dome tents, roped climbers with pulks),
ref-5 (the summit as a low snow and rock hump above the plateau); _culture/notes.md (tents, pulks, Twin Otter; no
flag needed).
h21.00 is the polar midnight-sun palette (a low warm sun on the face, deep cobalt overhead, long blue shadows), never
darkness. Moving elements are marked: lenticular, plume, twin-otter, climbers, tent-flags.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(__file__))
import galib as g  # noqa: E402

PEAK = "vinson"
SX, SY = 1000, 228
PROFILE = [(-10, 470), (140, 430), (240, 396), (300, 372), (350, 392), (470, 438), (560, 380), (640, 330), (760, 292),
           (880, 264), (950, 240), (1000, 228), (1060, 238), (1140, 262), (1260, 286), (1340, 300), (1420, 352),
           (1520, 412), (1620, 446)]
FOOT = 650   # the massif's foot on the glacier


def top(x):
    for (xa, ya), (xb, yb) in zip(PROFILE, PROFILE[1:]):
        if xa <= x <= xb:
            t = (x - xa) / (xb - xa)
            return ya + (yb - ya) * (0.5 - 0.5 * math.cos(math.pi * t))
    return PROFILE[0][1] if x < PROFILE[0][0] else PROFILE[-1][1]


# noon: deep cobalt, pure white, blue shadows; polar 21:00: the low west sun behind the camera, gold-pink snow,
# violet-blue shadows, a cobalt sky paling to rose at the horizon (never darkness)
OVER = {
    "noon": dict(sky=["#123a8e", "#2456ae", "#4c80c8", "#a8c8e6"],
                 snow=["#fbfcff", "#d8e4f6", "#a6bce0", "#7c96c8"], ice=["#bcd8f0", "#8ab8e2", "#5a90c8"],
                 rock=["#8a7a76", "#6a5a5c", "#4a3e46", "#342c36"], cloud=["#ffffff", "#dce6f6", "#b0c2e2", "#8aa0cc"]),
    "night": dict(sky=["#1a2a70", "#34489a", "#8a86c0", "#f0c4b4"],
                  snow=["#ffe6d2", "#e6bcc0", "#a69ac8", "#7a78b4"], ice=["#c8b8e4", "#9a9ad4", "#6a74b8"],
                  rock=["#a86e62", "#82525a", "#5a3c50", "#3c2a40"], cloud=["#ffe0d0", "#f0b8b4", "#b89ac4", "#8a7cb0"],
                  light="left"),
    "dawn": dict(sky=["#1c3c8c", "#3a62b0", "#a0b8dc", "#f4e0b8"],
                 snow=["#fff6e0", "#dcdcf0", "#a8b2da", "#7c88c0"], ice=["#c0dcf0", "#90b8e0", "#6090c8"],
                 rock=["#9a7a6a", "#76585a", "#523e4a", "#382c3a"], cloud=["#fff4e0", "#e8dcec", "#b8b8d8", "#8e94c4"],
                 light="left"),
}
TENT = {"noon": ["#f2b81e", "#e07a1c", "#b45a1a"], "dawn": ["#f6c040", "#e8842a", "#b05a2a"], "night": ["#ffb860", "#e8803c", "#a8543a"]}
PLANE = {"noon": ["#f6f6f2", "#c8ccd8", "#c8302a"], "dawn": ["#fff4e4", "#ccc8dc", "#cc3a2e"], "night": ["#ffe6d6", "#c8a8c0", "#d0443a"]}


def build(mode, W, H):
    P = g.palette("noon" if mode == "noon" else "dawn", **OVER[mode])
    s = g.Svg(W, H)
    lt = -1
    polar = mode == "night"
    sn = lambda i: P.ink("snow", i)  # noqa: E731
    g.sky(s, P, horizon=FOOT)
    if polar:  # the midnight sun is behind the camera: only its rose band low in the sky and a pale day moon
        s.circle(1390, 150, 22, "#fff4ec", 'fill-opacity="0.8"')
    # ---- the lenticular cap riding above the summit plateau (smooth lens, marked) and the summit's wind plume
    with g.mark(s, "lenticular", "clouds"):
        cx, cy, w, h = 1180, 150, 300, 30
        s.p(f"M{cx - w / 2:.0f},{cy:.0f} Q{cx:.0f},{cy - h * 2:.0f} {cx + w / 2:.0f},{cy:.0f} "
            f"Q{cx:.0f},{cy + h * 0.6:.0f} {cx - w / 2:.0f},{cy:.0f} Z", P.ink("cloud", 0))
        s.p(f"M{cx - w / 2:.0f},{cy:.0f} Q{cx:.0f},{cy + h * 0.6:.0f} {cx + w / 2:.0f},{cy:.0f} "
            f"Q{cx:.0f},{cy + h * 0.1:.0f} {cx - w / 2:.0f},{cy:.0f} Z", P.ink("cloud", 2))
    with g.mark(s, "plume", "clouds"):
        s.p(g.smooth_path([(1004, 226), (1080, 214), (1180, 212), (1260, 220), (1180, 224), (1080, 228), (1010, 234)]),
            P.ink("cloud", 1))

    # ---- the massif: one white wall with a broad plateau and the low summit hump, Shinn's sharper pyramid left
    sky_line = [(x, top(x)) for x in range(-10, 1621, 4)]
    body = sky_line + [(1620, FOOT + 20), (-10, FOOT + 20)]
    s.p(g.path(body), sn(0))
    hc = s.clip(g.path(body))
    s.add(f'<g clip-path="url(#{hc})">')
    # shade faces: right of each summit's fall line, stepped spur edges (blue shadows on snow)
    for (x0, pts) in [(SX, [(SX + 30, 300), (SX + 10, 380), (SX + 70, 460), (SX + 50, 560), (SX + 120, FOOT + 20), (1620, FOOT + 20), (1620, 300)]),
                      (300, [(320, 430), (306, 500), (350, 580), (340, FOOT + 20), (560, FOOT + 20), (470, 438), (350, 392)])]:
        s.p(g.path([(x0 + 2, top(x0))] + pts), sn(1))
    s.p(g.path([(1340, 300), (1360, 380), (1420, 352)]), sn(2))
    # the rock of the steep lower face (ref-1): ONE broad rock band per face hung below a calm snow mantle (its upper
    # edge in blunt bays, ~70 units under the skyline), cut into unequal ribs by white couloirs that slant down to the
    # right, narrow at the top and widening to a blunt foot; mid-value brown-grey, never black spikes
    rk = random.Random(5)
    for (xa, xb, lit_face) in [(520, 960, True), (1070, 1420, False)]:
        edge = []
        for x in range(xa, xb + 1, 30):
            u = (x - xa) / (xb - xa)
            dep = 120 + 34 * math.sin(math.pi * u * 2.2 + 0.6) ** 2 + 320 * (max(0.0, abs(u - 0.5) - 0.28) / 0.22) ** 1.4
            edge.append((x, min(FOOT + 10, top(x) + dep)))
        band = edge + [(xb, FOOT + 20), (xa, FOOT + 20)]
        s.p(g.path(band), P.ink("rock", 0 if lit_face else 1))
        bc = s.clip(g.path(band))
        s.add(f'<g clip-path="url(#{bc})">')
        # each rib's shaded flank (right of its crest line), then the couloirs between the ribs
        xs = [xa]
        while xs[-1] < xb - 60:
            xs.append(xs[-1] + rk.uniform(70, 150))
        for i, x0 in enumerate(xs):
            y0 = top(x0) + 80
            run = rk.uniform(0.3, 0.55)  # slant: down and to the right, each couloir its own angle
            # shade flank of the rib
            if lit_face:
                s.p(g.path([(x0 + 26, y0), (x0 + 50, y0), (x0 + 50 + (FOOT - y0) * run + 30, FOOT + 20),
                            (x0 + 26 + (FOOT - y0) * run, FOOT + 20)]), P.ink("rock", 1))
            # the couloir: snow, narrow at the top widening to a blunt foot of unequal width
            w0, w1 = 6, 20 + rk.uniform(0, 50)
            xf = x0 + 50 + (FOOT - y0) * run
            s.p(g.path([(x0 + 50, y0 - 20), (x0 + 50 + w0, y0 - 20), (xf + w1, FOOT + 20), (xf, FOOT + 20)]),
                sn(0) if lit_face else sn(1))
        s.add("</g>")
    # the ice fans spilling from the gullies onto the glacier: pale aprons over the ribs' feet
    for (fx, fw) in [(560, 200), (780, 160), (1000, 220), (1300, 200)]:
        s.p(g.smooth_path([(fx - fw / 2, FOOT + 20), (fx - fw * 0.2, FOOT - 24), (fx + fw * 0.15, FOOT - 30), (fx + fw / 2, FOOT + 20)]),
            sn(0) if fx < SX else sn(1))
    s.add("</g>")
    # ---- rounded foothill snow domes at the foot, dark rock only on their steepest sides
    for (dx, dy, dw, dh) in [(160, FOOT + 10, 260, 70), (1480, FOOT + 6, 300, 60)]:
        s.p(g.smooth_path([(dx - dw / 2, dy + 20), (dx - dw * 0.3, dy - dh * 0.7), (dx, dy - dh), (dx + dw * 0.3, dy - dh * 0.75),
                           (dx + dw / 2, dy + 20)]), sn(0))
        s.p(g.smooth_path([(dx + 4, dy - dh), (dx + dw * 0.3, dy - dh * 0.75), (dx + dw / 2, dy + 20), (dx + dw * 0.1, dy + 20),
                           (dx + dw * 0.12, dy - dh * 0.4)]), sn(1))
        pass  # (c4: the small rock patches on the domes read as pasted squares)

    # ---- the glacier: flat to the horizon, white, long aligned sastrugi shrinking with distance, blue-ice patches
    s.p(g.path([(-10, FOOT + 14), (1620, FOOT + 14), (1620, 1040), (-10, 1040)]), sn(0))
    s.p(g.smooth_path([(-10, 980), (400, 950), (900, 960), (1300, 930), (1620, 940), (1620, 1040), (-10, 1040)]), sn(1))
    gs = random.Random(9)
    for k in range(18):
        y = FOOT + 30 + (k / 17) ** 1.5 * 330 + gs.uniform(-8, 8)
        t = (y - FOOT) / 380
        ln = 60 + 260 * t
        th = 2.5 + 7 * t
        x = gs.uniform(-60, 1600)
        if 260 < x < 620 and y < 760:
            continue
        s.p(f"M{x:.0f},{y:.0f} Q{x + ln * 0.5:.0f},{y - th:.1f} {x + ln:.0f},{y + 2:.0f} Q{x + ln * 0.5:.0f},{y + th * 0.4:.1f} {x:.0f},{y:.0f} Z",
            sn(2) if t > 0.4 else sn(1))
    for (bx, by, bw, bh) in [(760, 700, 180, 8), (1240, 760, 240, 12), (120, 840, 260, 16)]:
        s.p(g.smooth_path([(bx - bw / 2, by), (bx - bw * 0.2, by - bh), (bx + bw * 0.3, by - bh * 0.8), (bx + bw / 2, by + 2),
                           (bx + bw * 0.1, by + bh * 0.6)]), P.ink("ice", 1))
    # ---- a nunatak breaking through the glacier at the right (notes): a dark, steep rock with snow on its ledges,
    # its foot buried in a smooth snow ramp, a blue wind scoop (moat) on its windward side -- never a card on the ice
    nx, ny = 1500, 800
    s.p(g.smooth_path([(nx - 170, ny + 6), (nx - 120, ny - 12), (nx - 96, ny - 14), (nx - 80, ny + 4), (nx - 150, ny + 12)]), sn(2))  # scoop
    s.p(g.path([(nx - 86, ny), (nx - 60, ny - 80), (nx - 30, ny - 112), (nx + 8, ny - 128), (nx + 40, ny - 104), (nx + 90, ny - 88),
                (nx + 140, ny - 60), (nx + 140, ny)]), P.ink("rock", 1))
    s.p(g.path([(nx + 8, ny - 128), (nx + 40, ny - 104), (nx + 90, ny - 88), (nx + 140, ny - 60), (nx + 140, ny), (nx + 20, ny),
                (nx + 30, ny - 60)]), P.ink("rock", 2))
    for (lx, ly, lw) in [(nx - 52, ny - 92, 70), (nx + 40, ny - 92, 96)]:  # two broad snow ledges (small dashes read as eyes)
        s.p(g.path([(lx, ly + 6), (lx + lw * 0.3, ly - 6), (lx + lw, ly - 2), (lx + lw - 10, ly + 12), (lx + 8, ly + 16)]),
            sn(0) if lx < nx + 10 else sn(1))
    s.p(g.smooth_path([(nx - 100, ny + 14), (nx - 70, ny - 22), (nx, ny - 30), (nx + 80, ny - 26), (nx + 160, ny - 10), (nx + 200, ny + 14)]), sn(0))
    s.p(g.smooth_path([(nx + 20, ny - 29), (nx + 80, ny - 26), (nx + 160, ny - 10), (nx + 200, ny + 14), (nx + 60, ny + 14)]), sn(1))
    # ---- Vinson Base Camp on the lower Branscomb: dome tents (yellow/orange) and the long cook tent, pulks
    camp = [(300, 742, 34, 0), (352, 736, 30, 1), (404, 746, 36, 0), (470, 734, 28, 1), (540, 744, 32, 0)]
    tn = TENT[mode]
    s.p(g.smooth_path([(250, 760), (330, 750), (460, 744), (600, 752), (600, 764), (250, 768)]), P.ink("ice", 0))  # trodden camp snow
    s.p(g.path([(560, 714), (640, 714), (652, 742), (548, 742)]), tn[0])                         # cook tent (Weatherhaven)
    s.p(g.smooth_path([(548, 742), (556, 716), (600, 708), (644, 716), (652, 742)]), tn[0])
    s.p(g.path([(610, 710), (644, 716), (652, 742), (610, 742)]), tn[1])
    for (tx, ty, tw, c) in camp:
        s.p(g.smooth_path([(tx - tw / 2, ty), (tx - tw * 0.42, ty - tw * 0.4), (tx, ty - tw * 0.6), (tx + tw * 0.42, ty - tw * 0.4),
                           (tx + tw / 2, ty)]), tn[c])
        s.p(g.smooth_path([(tx + 2, ty - tw * 0.6), (tx + tw * 0.42, ty - tw * 0.4), (tx + tw / 2, ty), (tx + 2, ty)]), tn[2])
    with g.mark(s, "tent-flags", "flags"):  # a marker wand flag on the ski-way edge
        s.rect(680, 700, 3, 40, P.ink("rock", 3))
        s.p(g.path([(683, 700), (700, 705), (683, 711)]), "#c8302a")
    # ---- the Twin Otter on the ski-way: white fuselage, red nose/tail, high wing, two engines, skis (ref-1)
    pl = PLANE[mode]
    with g.mark(s, "twin-otter", "boats"):
        px, py, L = 1000, 806, 230
        s.p(g.path([(px - L * 0.62, py + 12), (px + L * 0.62, py + 12), (px + L * 0.6, py + 16), (px - L * 0.6, py + 16)]), sn(2))  # shadow
        # c4 polish: a boxy fuselage (blunt nose, straight underside rising to the tail), a red cheatline under the
        # windows so the white body reads on white snow, a straight high wing with an engine nacelle and a propeller
        # disc, an upright tail fin (not a swept jet fin)
        body = [(px - L * 0.52, py - 30), (px + L * 0.34, py - 34), (px + L * 0.46, py - 26), (px + L * 0.5, py - 14),
                (px + L * 0.46, py - 2), (px - L * 0.2, py - 2), (px - L * 0.52, py - 22)]
        s.p(g.path(body), pl[0])
        s.p(g.path([(px - L * 0.2, py - 2), (px + L * 0.46, py - 2), (px + L * 0.5, py - 10), (px - L * 0.3, py - 10),
                    (px - L * 0.52, py - 22), (px - L * 0.52, py - 18)]), pl[1])                       # shaded belly
        s.p(g.path([(px - L * 0.5, py - 22), (px + L * 0.48, py - 20), (px + L * 0.49, py - 14), (px - L * 0.5, py - 17)]), pl[2])  # cheatline
        s.p(g.path([(px + L * 0.4, py - 30), (px + L * 0.46, py - 26), (px + L * 0.5, py - 14), (px + L * 0.42, py - 14)]), pl[2])  # red nose
        s.p(g.path([(px - L * 0.52, py - 30), (px - L * 0.58, py - 76), (px - L * 0.46, py - 76), (px - L * 0.38, py - 31)]), pl[2])  # tail fin
        s.p(g.path([(px - L * 0.66, py - 26), (px - L * 0.42, py - 27), (px - L * 0.42, py - 21), (px - L * 0.64, py - 21)]), pl[2])  # tailplane
        s.p(g.path([(px - L * 0.16, py - 42), (px + L * 0.3, py - 42), (px + L * 0.3, py - 34), (px - L * 0.16, py - 34)]), P.ink("rock", 1))  # wing
        s.p(g.path([(px + L * 0.06, py - 38), (px + L * 0.26, py - 38), (px + L * 0.28, py - 30), (px + L * 0.06, py - 28)]), pl[1])  # nacelle
        s.rect(px + L * 0.28, py - 48, 4, 26, P.ink("rock", 2))                                          # propeller disc
        for k in range(4):
            s.rect(px - L * 0.24 + k * 20, py - 30, 11, 7, P.ink("rock", 3))
        for (gx, gw) in [(px + L * 0.28, 40), (px - L * 0.04, 60)]:  # skis on struts
            s.rect(gx, py, 4, 10, P.ink("rock", 3))
            s.p(g.path([(gx - gw / 2, py + 10), (gx + gw / 2, py + 10), (gx + gw / 2 + 6, py + 6), (gx + gw / 2 + 6, py + 13),
                        (gx - gw / 2, py + 14)]), P.ink("rock", 2))
    # ---- climbers roped on the glacier, hauling pulks toward the face (poster scale, nearest band)
    with g.mark(s, "climbers", "people"):
        rope = [(1236, 922), (1316, 910), (1396, 898)]
        s.p(g.smooth_path(rope + [(x + 2, y + 3) for x, y in rope[::-1]]), "#c8302a")
        for (cx, cy, coat) in [(1236, 932, "#c8302a"), (1316, 920, "#f2b81e"), (1396, 908, "#2a5ab0")]:
            s.p(g.path([(cx - 40, cy + 4), (cx - 12, cy + 4), (cx - 10, cy - 8), (cx - 40, cy - 6)]), P.ink("rock", 2))  # pulk
            g.person(s, P, cx, cy + 6, 58, coat=coat, pack=True, light=lt)
    return s.text()


if __name__ == "__main__":
    if not os.environ.get("GA_OUT"):
        sys.exit("export GA_OUT=/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/golden-age first")
    g.render_set(build, PEAK, hours=("noon", "night", "dawn"), wall_mode="noon", out=os.environ["GA_OUT"], layers=True)
