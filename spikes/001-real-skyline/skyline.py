"""Spike 001: can we draw real mountain skylines from open elevation data?

Ray-casts the horizon from a real viewpoint through AWS Terrain Tiles
(Terrarium PNG encoding, free, no API key) and emits layered silhouettes
(far ridges pale, near ridges dark) as SVG.

Run:  uv run --with numpy --with pillow python skyline.py
"""
import io
import json
import math
import os
import urllib.request

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, ".cache")
R_EARTH = 6371000.0
R_EFF = R_EARTH / (1 - 0.13)  # standard atmospheric refraction

VIEWS = {
    "fuji": dict(
        name="Mt. Fuji", subtitle="from Lake Kawaguchi, 17.8 km",
        lat=35.5199, lon=138.7470, eye=2.0,
        az=186.5, fov=56, max_km=60, zoom=12,
        bands_km=[0.3, 3, 8, 30, 60], snow_m=3250,
    ),
    "matterhorn": dict(
        name="Matterhorn", subtitle="from Riffelsee, 7.7 km",
        lat=45.9876, lon=7.7563, eye=2.0,
        az=258.0, fov=50, max_km=40, zoom=12,
        bands_km=[0.2, 2, 5, 12, 40], snow_m=3600,
    ),
}


def lonlat_to_px(lon, lat, z):
    n = 256 * 2 ** z
    x = (lon + 180.0) / 360.0 * n
    lat_r = np.radians(lat)
    y = (1 - np.log(np.tan(lat_r) + 1 / np.cos(lat_r)) / math.pi) / 2 * n
    return x, y


def fetch_tile(z, x, y):
    os.makedirs(CACHE, exist_ok=True)
    path = os.path.join(CACHE, f"{z}_{x}_{y}.png")
    if not os.path.exists(path):
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
        with urllib.request.urlopen(url, timeout=30) as r:
            data = r.read()
        with open(path, "wb") as f:
            f.write(data)
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.float64)
    return rgb[..., 0] * 256 + rgb[..., 1] + rgb[..., 2] / 256 - 32768


def destination(lat, lon, az_deg, d_m):
    p1, l1 = math.radians(lat), math.radians(lon)
    th = np.radians(az_deg)[:, None]
    dl = (d_m / R_EARTH)[None, :]
    p2 = np.arcsin(np.sin(p1) * np.cos(dl) + np.cos(p1) * np.sin(dl) * np.cos(th))
    l2 = l1 + np.arctan2(np.sin(th) * np.sin(dl) * np.cos(p1), np.cos(dl) - np.sin(p1) * np.sin(p2))
    return np.degrees(p2), np.degrees(l2)


def render(key, v, n_az=900, W=1600, H=640):
    az = np.linspace(v["az"] - v["fov"] / 2, v["az"] + v["fov"] / 2, n_az)
    # distance samples: fine up close, geometric further out
    d, cur = [], v["bands_km"][0] * 1000
    while cur < v["max_km"] * 1000:
        d.append(cur)
        cur += max(20.0, cur * 0.0025)
    d = np.array(d)
    lat, lon = destination(v["lat"], v["lon"], az, d)

    z = v["zoom"]
    px, py = lonlat_to_px(lon, lat, z)
    tx0, tx1 = int(px.min() // 256), int(px.max() // 256)
    ty0, ty1 = int(py.min() // 256), int(py.max() // 256)
    mosaic = np.zeros(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256))
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            mosaic[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = fetch_tile(z, tx, ty)
    n_tiles = (tx1 - tx0 + 1) * (ty1 - ty0 + 1)

    def sample(px, py):
        x, y = px - tx0 * 256, py - ty0 * 256
        x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
        fx, fy = x - x0, y - y0
        x0 = np.clip(x0, 0, mosaic.shape[1] - 2); y0 = np.clip(y0, 0, mosaic.shape[0] - 2)
        a, b = mosaic[y0, x0], mosaic[y0, x0 + 1]
        c, e = mosaic[y0 + 1, x0], mosaic[y0 + 1, x0 + 1]
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + e * fx) * fy

    elev = sample(px, py)
    ox, oy = lonlat_to_px(np.array([v["lon"]]), np.array([v["lat"]]), z)
    h0 = float(sample(ox, oy)[0]) + v["eye"]
    rel = elev - d[None, :] ** 2 / (2 * R_EFF) - h0
    ang = np.degrees(np.arctan2(rel, d[None, :]))  # (n_az, n_d)

    # one silhouette per distance band; nearer bands are drawn on top
    layers = []
    edges = [e * 1000 for e in v["bands_km"]]
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (d >= lo) & (d < hi)
        a = ang[:, m]
        i = a.argmax(axis=1)
        layers.append(dict(lo=lo, hi=hi, ang=a.max(axis=1),
                           elev=elev[:, m][np.arange(n_az), i], dist=d[m][i]))

    peak_layer = max(layers, key=lambda L: L["ang"].max())
    top = max(L["ang"].max() for L in layers)
    bottom = min(np.percentile(L["ang"], 5) for L in layers)
    span = top - bottom
    scale = (H * 0.78) / span  # px per degree (vertical exaggeration-free would be W/fov)
    exag = scale / (W / v["fov"])
    y_of = lambda a: H * 0.14 + (top - a) * scale
    x_of = lambda i: i / (n_az - 1) * W

    def path_for(a):
        pts = " ".join(f"{x_of(i):.1f},{y_of(a[i]):.1f}" for i in range(n_az))
        return f"M0,{H} L{pts} L{W},{H} Z"

    # snow: region of the peak layer above the snow elevation, measured at the skyline point's distance
    snow_ang = np.degrees(np.arctan2(v["snow_m"] - peak_layer["dist"] ** 2 / (2 * R_EFF) - h0, peak_layer["dist"]))
    snow_idx = np.where(peak_layer["ang"] > snow_ang)[0]
    snow_path = ""
    if len(snow_idx):
        upper = [f"{x_of(i):.1f},{y_of(peak_layer['ang'][i]):.1f}" for i in snow_idx]
        rng = np.random.default_rng(7)
        lower = [f"{x_of(i):.1f},{y_of(snow_ang[i]) + rng.uniform(-6, 10):.1f}" for i in snow_idx[::-1]]
        snow_path = "M" + " L".join(upper + lower) + " Z"

    i_peak = int(peak_layer["ang"].argmax())
    return dict(key=key, name=v["name"], subtitle=v["subtitle"], W=W, H=H,
                layers=[path_for(L["ang"]) for L in layers][::-1],  # far first
                peak_index=len(layers) - 1 - layers.index(peak_layer),
                snow=snow_path, n_tiles=n_tiles,
                peak_x=x_of(i_peak), peak_y=y_of(peak_layer["ang"][i_peak]),
                peak_elev=float(peak_layer["elev"][i_peak]), peak_dist=float(peak_layer["dist"][i_peak]),
                h0=h0, exag=exag)


if __name__ == "__main__":
    out = {}
    for k, v in VIEWS.items():
        r = render(k, v)
        out[k] = r
        print(f"{k}: {r['n_tiles']} tiles, observer {r['h0']:.0f} m, skyline peak {r['peak_elev']:.0f} m "
              f"at {r['peak_dist']/1000:.1f} km, vertical exaggeration x{r['exag']:.2f}")
    with open(os.path.join(HERE, "skylines.json"), "w") as f:
        json.dump(out, f)
