# Writes Vinson's rock buttresses (mountain.bands over snow), snow line and faces into scenes/vinson.json.
import json, os
WT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
m = json.load(open(f"{WT}/extension/data/mountains/vinson.json"))
L = m["layers"]
hero = L[2]["ridge"]; near = L[3]["ridge"]
n = len(hero); step = 1600 / (n - 1)
def ry(r, x):
    f = x / step; i = max(0, min(len(r) - 2, int(f))); t = f - i
    return r[i] * (1 - t) + r[i + 1] * t

# Rock buttresses rising out of the snow foot (their feet sink into drift tongues, so the rock reads as running
# on under the snow; the hero's own foot cannot hide them), broad at the foot and narrowing upward to a blunt,
# slanted top, like the dark spurs of ref-1/ref-2.
# A few broad ones of different widths and some narrow short ones, at uneven gaps; none hangs from the crest
# as a thin finger. Tops that reach the crest are cut by the skyline (wide); the rest stop mid-face, blunt.
# (x of the foot centre, foot width, x of the top centre, top width, top height as a fraction of the way from
#  the foot up to the crest (1 = reaches the crest), shade side)
ribs = [
    (190, 230, 236, 78, 1.0, True),     # Shinn's face: a broad buttress to the crest
    (600, 190, 576, 62, 0.6, True),     # the wall left of the summit, stops below the crest
    (765, 120, 752, 44, 0.26, False),   # a low, blunt spur
    (930, 280, 892, 90, 1.0, True),     # the dominant buttress under the summit
    (1125, 140, 1108, 48, 0.36, False), # a medium spur
    (1262, 200, 1240, 70, 0.66, True),  # the long right wall
    (1472, 130, 1462, 44, 0.3, False),  # a short spur far right
]
FOOT = int(os.environ.get("VFOOT", "-50"))
bands = []
shades = []
for xf, wf, xt, wt, frac, shaded in ribs:
    foot = ry(near, xf) + FOOT        # just above the hero foot (bands are clipped there)
    crest = ry(hero, xt)
    ty = foot - (foot - crest) * frac
    reach = frac >= 0.999
    def edge(u, side):
        # u 0 = foot, 1 = top; width narrows faster near the top (a buttress, not a wedge)
        x = xf + (xt - xf) * u
        w = wf + (wt - wf) * (u ** 0.6)
        return x + side * w / 2, foot + (ty - foot) * u
    Lp = [edge(u, -1) for u in (0.0, 0.35, 0.7, 1.0)]
    Rp = [edge(u, 1) for u in (0.0, 0.3, 0.65, 1.0)]
    # one angular ledge step on each edge (uneven), so the sides are not ruled
    Lp[1] = (Lp[1][0] + 6, Lp[1][1]); Rp[2] = (Rp[2][0] - 5, Rp[2][1])
    if reach:
        top = [(Lp[3][0] - 4, min(ty, ry(hero, Lp[3][0])) - 60), (Rp[3][0] + 4, min(ty, ry(hero, Rp[3][0])) - 60)]
    else:
        # blunt slanted top: the left corner a little higher, a short shoulder
        top = [(Lp[3][0], ty - 6), (xt + wt * 0.1, ty - 8), (Rp[3][0], ty + 4)]
    pts = Lp[:3] + top + Rp[:3][::-1]
    # the foot sinks into the snow: two drift tongues reach up into the rock between three toes of different
    # depth, so the base reads as rock running on under the snow, not a cut edge
    fl, fr = Lp[0], Rp[0]
    hgt = foot - ty
    def fp(a, dy):
        return (fl[0] + (fr[0] - fl[0]) * a, foot + dy)
    toes = [fp(0.82, -6), fp(0.66, -min(34, hgt * 0.22)), fp(0.52, 4), fp(0.33, -min(26, hgt * 0.17)), fp(0.18, -3)]
    if len(bands) % 2:
        # every other buttress: one deep drift tongue off-centre and a shallow one, mirrored, so the feet differ
        toes = [fp(0.86, -3), fp(0.72, -min(18, hgt * 0.12)), fp(0.6, 2), fp(0.42, -min(38, hgt * 0.26)), fp(0.24, -5)]
    pts = pts + toes
    pts = [(x, y) for x, y in pts]
    bands.append({"points": [[round(a, 1), round(b, 1)] for a, b in pts], "material": "cinder", "haze": 0.22, "over": "snow"})
    if shaded:
        # shade side: from a spine right of the middle to the right edge
        sp = [(xf + wf * 0.12, foot), (xf + (xt - xf) * 0.5 + 8, foot + (ty - foot) * 0.5), (xt + wt * 0.1, ty)]
        stop = [(Rp[3][0] + 4, min(ty, ry(hero, Rp[3][0])) - 60)] if reach else [(Rp[3][0], ty + 4)]
        sh = sp[1:] + ([(sp[2][0], ty - 60)] if reach else []) + stop + Rp[:3][::-1] + [toes[0], toes[1], toes[2]]
        shades.append({"points": [[round(a, 1), round(b, 1)] for a, b in sh], "material": "cinder", "haze": 0.04, "over": "snow"})
bands += shades

p = f"{WT}/extension/data/scenes/vinson.json"
s = json.load(open(p))
mo = s["mountain"]
mo["snow"]["line"] = 1.0
mo["bands"] = bands
mo["faces"] = [
    {"x": 820, "side": "auto", "strength": 0.2, "depth": 0.26},
    {"x": 984, "side": "auto", "strength": 0.16, "depth": 0.22},
    {"x": 240, "side": "auto", "strength": 0.18, "depth": 0.32},
]
json.dump(s, open(p, "w"), indent=1, ensure_ascii=False)
open(p, "a").write("\n")
print("wrote", len(bands), "bands")
