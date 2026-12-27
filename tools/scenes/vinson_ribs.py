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
# (x at crest, length, lean = dx over the length, top width, foot width)
ribs = [
    # Shinn's shoulder (left peak, crest ~240): one big face-rib and a short one
    (215, 160, -80, 62, 20), (150, 85, -45, 22, 12),
    # the wall left of the summit: two buttresses of unequal length
    (480, 175, -95, 58, 20), (600, 120, -60, 30, 14), (655, 70, -30, 20, 12),
    # under the summit and the right summit
    (900, 205, 105, 70, 22), (1035, 150, 75, 40, 16),
    # the long right wall: wide-spaced, shorter
    (1180, 140, 70, 46, 18), (1260, 75, 35, 20, 12), (1440, 110, 55, 36, 14),
]
bands = []
for k, (x0, length, lean, wt, wb) in enumerate(ribs):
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
        w = wt + (wb * 1.3 - wt) * min(1, u / 0.4) if u < 0.4 else wb * 1.3 + (wb - wb * 1.3) * (u - 0.4) / 0.6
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
