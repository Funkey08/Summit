# Writes Vinson's rock ribs (mountain.bands over snow), snow line and faces into scenes/vinson.json.
import json, os
WT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
m = json.load(open(f"{WT}/extension/data/mountains/vinson.json"))
L = m["layers"]
hero = L[2]["ridge"]; near = L[3]["ridge"]
n = len(hero); step = 1600 / (n - 1)
def ry(r, x):
    f = x / step; i = max(0, min(len(r) - 2, int(f))); t = f - i
    return r[i] * (1 - t) + r[i + 1] * t

# Rock buttresses: long strips leaving the crest and running down the fall line, parallel within a face,
# with snow gullies between, ending blunt and cut on a slant (ref-1, ref-2; notes: "diagonal dark ribs").
# Like ref-1: a few dominant buttresses (broad rock masses under the crest, of different widths) and some thin
# or short ribs, at uneven gaps, so the face never reads as an even curtain.
# (x at crest, length, lean = dx over the length, top width, foot width, neck = where the mass has narrowed,
#  shade = paint a darker shade side on the side away from the light, the right)
ribs = [
    # Shinn's face: one broad buttress and a short stub left of it
    (232, 170, -70, 112, 30, 0.6, True), (128, 58, -22, 18, 11, 0.4, False),
    # the wall left of the summit: a medium buttress, a short stub further right
    (515, 150, -62, 78, 24, 0.5, True), (648, 52, -18, 16, 10, 0.4, False),
    # under the summit: the dominant buttress, then one long thin diagonal rib (ref-1's right rib)
    (902, 228, 96, 132, 34, 0.62, True), (1048, 165, 100, 30, 18, 0.3, False),
    # the long right wall: one medium buttress, one short rib far right
    (1196, 122, 56, 66, 22, 0.5, True), (1452, 78, 34, 30, 13, 0.4, False),
]
bands = []
shades = []
for k, (x0, length, lean, wt, wb, neck, shaded) in enumerate(ribs):
    top = ry(hero, x0)
    floor = ry(near, x0 + lean) - 40
    yb = min(top + length, floor)
    lr = yb - top
    xb = x0 + lean * lr / length
    sgn = 1 if lean > 0 else -1
    # spine at fractions with a small bend; widths taper from wt to wb, one angular step per edge
    def at(u, side):
        x = x0 + (xb - x0) * (u ** 1.15)
        # a rock face under the crest that narrows into a rib by ~40% of the way down
        w = wt + (wb * 1.3 - wt) * (u / neck) if u < neck else wb * 1.3 + (wb - wb * 1.3) * (u - neck) / (1 - neck)
        return x + side * w / 2, top + lr * u
    L1 = [at(u, -1) for u in (0.0, 0.38, 0.62, 1.0)]
    R1 = [at(u, 1) for u in (0.0, 0.3, 0.7, 1.0)]
    # angular notch: a ledge step on the gully side
    R1[2] = (R1[2][0] - 5 * sgn, R1[2][1])
    L1[1] = (L1[1][0] + 4 * sgn, L1[1][1])
    # blunt foot cut on a slant (downhill corner lower)
    cut = 9 if k % 2 else 6
    if sgn > 0:
        R1[3] = (R1[3][0], R1[3][1] + cut)
        L1[3] = (L1[3][0], L1[3][1] - cut * 0.4)
    else:
        L1[3] = (L1[3][0], L1[3][1] + cut)
        R1[3] = (R1[3][0], R1[3][1] - cut * 0.4)
    pts = [(L1[0][0] - 6, min(top, ry(hero, L1[0][0] - 6)) - 60), (R1[0][0] + 6, min(top, ry(hero, R1[0][0] + 6)) - 60)] + R1 + L1[::-1]
    bands.append({"points": [[round(a, 1), round(b, 1)] for a, b in pts], "material": "cinder", "haze": 0.22, "over": "snow"})
    if shaded:
        # shade side: from an angular spine just right of the middle to the right edge, same foot
        sp = [at(u, 0.15 if u < 0.5 else 0.05) for u in (0.0, 0.45, 0.8)]
        sp[1] = (sp[1][0] + 6, sp[1][1])
        foot = ((R1[3][0] + L1[3][0]) / 2 + 2, (R1[3][1] + L1[3][1]) / 2)
        top_pts = [(sp[0][0], top - 60), (R1[0][0] + 6, min(top, ry(hero, R1[0][0] + 6)) - 60)]
        sh = top_pts + R1 + [foot, sp[2], sp[1]]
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
print("wrote", len(bands), "ribs")
