"""Cycle 4 (b-app-pixel): map the app routes of Table Mountain, Everest and Kilimanjaro into the pixel scenes' native
320x205 frames (as rainier/map_route.py does) and write <setdir>/<peak>/route.json, plus a visibility mask per peak
(0 visible, 255 hidden) so the route hides behind nearer ground.

App frame: bearing = azimuth + (x - 800) / pxPerDegX ; elevation angle = (horizonY - y) / pxPerDegY.
- Everest: the scene is hand-traced (telephoto), so the route is pinned at anchors the builder drew (base camp tents,
  icefall foot/top lamps, South Col lamps, summit) and each stretch between anchors keeps the app route's shape by a
  similarity transform of its endpoints. Hidden behind Nuptse and the West Shoulder, visible on the pyramid and the
  icefall/base-camp tongue.
- Kilimanjaro: x from bearing at the app's horizontal scale (native = full frame x 205/900, the builder's own horizon
  mapping), pinned at Uhuru; y from altitude with the scene's own elev_y(). Visible only on Kibo above the cloud belt.
- Table Mountain: x from bearing (same scale), centred on the table; y from altitude (sea row 132, table top 87 at
  1086 m). Visible above the city band; the tablecloth (drawn after the land) covers it on the top.
usage: python c4_map_routes.py WORKTREE PYDIR(native stills) EVEREST_SETDIR KILI_SETDIR MASKDIR
"""
import json, math, os, sys
import numpy as np
from PIL import Image

WT, PY, EVSET, KISET, MD = sys.argv[1:6]
os.makedirs(MD, exist_ok=True)
W, H = 320, 205


def load(peak):
    d = json.load(open(os.path.join(WT, 'extension/data/mountains', peak + '.json')))
    pr = d['projection']
    pts = d['trail']['points']
    ba = [(pr['azimuth'] + (p[0] - 800) / pr['pxPerDegX'], (pr['horizonY'] - p[1]) / pr['pxPerDegY']) for p in pts]
    return d, pts, ba


def write_route(peak, out, src):
    path = os.path.join(WT, 'prototypes/pixel/set', peak, 'route.json')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump({'source': src, 'points': out}, open(path, 'w'))
    xs = [p[0] for p in out]; ys = [p[1] for p in out]
    print(peak, len(out), 'points; x', round(min(xs), 1), round(max(xs), 1), 'y', round(min(ys), 1), round(max(ys), 1),
          'end', out[-1][:2])


def save_mask(peak, vis):
    m = np.where(vis, 0, 255).astype(np.uint8)
    Image.fromarray(m, 'L').save(os.path.join(MD, peak + '-trail-mask.png'))
    print(peak, 'mask visible px', int(vis.sum()))


def native(peak):
    return np.array(Image.open(os.path.join(PY, peak + '-h12.00-native.png')).convert('RGB')).astype(int)


def mod(setdir, name):
    sys.path.insert(0, setdir)
    import importlib.util
    spec = importlib.util.spec_from_file_location(name.replace('-', '_'), os.path.join(setdir, name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sys.path.pop(0)
    return m


# ------------------------------------------------------------------ Everest
d, pts, ba = load('everest')
el = [p[2] for p in pts]
sc_i = max(range(100, len(pts) - 5), key=lambda i: -abs(el[i] - 7950))     # the South Col (about 7 950 m)
anchors = [(0, (197.0, 141.0)), (24, (197.0, 131.0)), (36, (193.0, 118.0)), (sc_i, (246.0, 61.0)),
           (len(pts) - 1, (205.5, 35.0))]
ASP = 1.0
out = []
for (i0, A0), (i1, A1) in zip(anchors, anchors[1:]):
    p0 = complex(ba[i0][0], ba[i0][1] * ASP); p1 = complex(ba[i1][0], ba[i1][1] * ASP)
    q0 = complex(A0[0], -A0[1]); q1 = complex(A1[0], -A1[1])            # art y down -> flip for a similarity
    s = (q1 - q0) / (p1 - p0) if p1 != p0 else 0
    for i in range(i0, i1 + (1 if i1 == len(pts) - 1 else 0)):
        z = q0 + s * (complex(ba[i][0], ba[i][1] * ASP) - p0)
        out.append([round(z.real, 2), round(-z.imag, 2)] + list(pts[i][2:]))
write_route('everest', out, 'extension/data/mountains/everest.json trail.points, pinned at the scene\'s base camp, '
            'icefall and South Col lamps and the summit (c4_map_routes.py)')
ev = mod(EVSET, 'everest')
yy = np.arange(H)[:, None] + 0.5
NUP = np.asarray(ev.NUP)[None, :W]; WSH = np.asarray(ev.WSH)[None, :W]; FG = np.asarray(ev.FG)[None, :W]
xx = np.arange(W)[None, :]
vis = ((yy < NUP) & (yy < WSH)) | ((xx >= 186) & (xx <= 203) & (yy >= 115) & (yy < FG))
save_mask('everest', vis)

# ------------------------------------------------------------------ Kilimanjaro
d, pts, ba = load('kilimanjaro')
ki = mod(KISET, 'kilimanjaro')
pxdeg = d['projection']['pxPerDegX'] * 205 / 900
img = native('kilimanjaro')
# Uhuru = the highest rim pixel of Kibo (first non-sky row, from the scene's KIBO profile)
kibo = np.asarray(ki.KIBO)
ux = int(np.argmin(kibo[:W]))
b_end = ba[-1][0]
out = [[round(ux + 0.5 + pxdeg * (b - b_end), 2), round(float(ki.elev_y(p[2])), 2)] + list(p[2:]) for (b, a), p in zip(ba, pts)]
out[-1][1] = round(float(kibo[ux]) + 0.5, 2)
write_route('kilimanjaro', out, 'extension/data/mountains/kilimanjaro.json trail.points: x from bearing at the app scale '
            'pinned at Uhuru, y from altitude with the scene\'s elev_y (c4_map_routes.py)')
sky = {tuple(c) for c in img[:55, :].reshape(-1, 3)} | {tuple(c) for c in img[:100, :30].reshape(-1, 3)}
notsky = np.array([[tuple(img[y, x]) not in sky for x in range(W)] for y in range(H)])
vis = notsky & (yy < 101) & (yy >= kibo[None, :W] - 0.5)
save_mask('kilimanjaro', vis)

# ------------------------------------------------------------------ Table Mountain
d, pts, ba = load('table-mountain')
pxdeg = d['projection']['pxPerDegX'] * 205 / 900
img = native('table-mountain')
bmid = (min(b for b, a in ba) + max(b for b, a in ba)) / 2
out = [[round(158 + pxdeg * (b - bmid), 2), round(132 - p[2] * (132 - 87) / 1086, 2)] + list(p[2:]) for (b, a), p in zip(ba, pts)]
write_route('table-mountain', out, 'extension/data/mountains/table-mountain.json trail.points: x from bearing at the app '
            'scale centred on the table, y from altitude (sea 132, top 87 at 1086 m) (c4_map_routes.py)')
sky = {tuple(c) for c in img[:40, :].reshape(-1, 3)}
notsky = np.array([[tuple(img[y, x]) not in sky for x in range(W)] for y in range(H)])
vis = notsky & (yy < 117)
save_mask('table-mountain', vis)
