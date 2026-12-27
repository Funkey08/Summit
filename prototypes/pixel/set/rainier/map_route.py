"""Map the app's Disappointment Cleaver route (extension/data/mountains/rainier.json, full-frame 1600x900 points)
into the pixel scene's native frame and write rainier/route.json.

App frame: bearing = azimuth + (x - 800) / pxPerDegX ; elevation angle = (horizonY - y) / pxPerDegY.
Pixel scene (traced from ref-1 at 0.32 art px per photo px): nx = 180 + 5.18 * (bearing - 346.1),
ny = 108 - 5.0 * angle  (checked: Columbia Crest -> (180, 24), Little Tahoma -> (295, 48)).
Run: python3 map_route.py <rainier.json>
"""
import json, os, sys

src = json.load(open(sys.argv[1]))
pr = src['projection']
pts = src['trail']['points']
out = []
for p in pts:
    x, y = p[0], p[1]
    bearing = pr['azimuth'] + (x - 800) / pr['pxPerDegX']
    ang = (pr['horizonY'] - y) / pr['pxPerDegY']
    nx = 180 + 5.18 * (bearing - 346.1)
    ny = 108 - 5.0 * ang
    out.append([round(nx, 2), round(ny, 2)] + list(p[2:]))
path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'route.json')
json.dump({'source': 'extension/data/mountains/rainier.json trail.points (OpenStreetMap)', 'points': out}, open(path, 'w'))
print(len(out), 'points; first', pts[0], '->', out[0], 'last', pts[-1], '->', out[-1])
for i in range(0, len(out), max(1, len(out) // 25)):
    print(i, out[i])
