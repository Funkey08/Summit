"""Elevation sources and a composite sampler.

A `DEM` is a priority list of `Grid`s: each query point takes its height from
the first grid that covers it with valid data (national lidar first, then
Copernicus GLO-30), falls back to sea level, and finally gets any summit
correction (`Lift`) added.

Sources (all fetched on demand and cached under .cache/):
  copernicus   Copernicus DEM GLO-30 DSM, 1x1 degree COG tiles on AWS
  usgs3dep     USGS 3DEP bare-earth DEM via the ImageServer exportImage API
  swissalti3d  swisstopo swissALTI3D 2 m lidar DTM, 1 km LV95 tiles via STAC
  gsi          GSI Japan DEM PNG tiles (dem5a = 5 m laser, dem = 10 m)
"""
import io
import json
import math
import os

import numpy as np

import fetch
from geo import local_xy


class Grid:
    """Regular raster. data[i, j] is the value at (x0 + j*dx, y0 + i*dy) in the grid CRS.

    `to_xy(lat, lon) -> (x, y)` maps geographic coordinates into that CRS
    (identity lon/lat by default). Samples are bilinear; outside or NaN -> NaN.
    """

    def __init__(self, data, x0, y0, dx, dy, to_xy=None, name="grid", res_m=30.0):
        self.data = np.asarray(data, dtype=np.float32)
        self.x0, self.y0, self.dx, self.dy = x0, y0, dx, dy
        self.to_xy = to_xy
        self.name = name
        self.res_m = res_m
        self.weight = None            # optional feather raster (0 at the data edge -> 1 inside)
        self.bbox_ll = None           # optional (S, W, N, E) quick-reject box

    def set_feather(self, feather_m):
        """Blend weight that ramps from 0 at the edge of the valid data to 1
        `feather_m` metres inside, so a high-resolution source fades into the
        fallback below it instead of leaving a step at its boundary."""
        n = max(1, int(round(feather_m / self.res_m)))
        valid = ~np.isnan(self.data)
        dist = np.where(valid, float(n), 0.0).astype(np.float32)
        dist[0, :] = dist[-1, :] = 0
        dist[:, 0] = dist[:, -1] = 0
        for _ in range(n):
            nb = np.minimum(np.minimum(dist[:-2, 1:-1], dist[2:, 1:-1]), np.minimum(dist[1:-1, :-2], dist[1:-1, 2:]))
            dist[1:-1, 1:-1] = np.minimum(dist[1:-1, 1:-1], nb + 1)
        w = dist / n
        self.weight = w * w * (3 - 2 * w)  # smoothstep

    def _coords(self, lat, lon):
        if self.to_xy is None:
            x, y = lon, lat
        else:
            x, y = self.to_xy(lat, lon)
        return (x - self.x0) / self.dx, (y - self.y0) / self.dy

    def sample(self, lat, lon, with_weight=False):
        lat = np.asarray(lat, dtype=np.float64)
        lon = np.asarray(lon, dtype=np.float64)
        fj, fi = self._coords(lat, lon)
        H, W = self.data.shape
        out = np.full(fj.shape, np.nan)
        wout = np.zeros(fj.shape)
        ok = (fi >= 0) & (fi <= H - 1) & (fj >= 0) & (fj <= W - 1)
        if not ok.any():
            return (out, wout) if with_weight else out
        fi, fj = fi[ok], fj[ok]
        i0 = np.minimum(np.floor(fi).astype(np.int64), H - 2)
        j0 = np.minimum(np.floor(fj).astype(np.int64), W - 2)
        ti, tj = fi - i0, fj - j0
        for arr, dst in ((self.data, out), (self.weight, wout)):
            if arr is None:
                continue
            a, b = arr[i0, j0], arr[i0, j0 + 1]
            c, e = arr[i0 + 1, j0], arr[i0 + 1, j0 + 1]
            dst[ok] = (a * (1 - tj) + b * tj) * (1 - ti) + (c * (1 - tj) + e * tj) * ti
        if self.weight is None:
            wout[ok] = 1.0
        wout[np.isnan(out)] = 0.0
        return (out, wout) if with_weight else out


class Lift:
    """Smooth summit correction: adds amount * exp(-r^2 / 2 sigma^2) around (lat, lon)."""

    def __init__(self, lat, lon, amount, sigma_m):
        self.lat, self.lon, self.amount, self.sigma = lat, lon, amount, sigma_m

    def __call__(self, lat, lon):
        x, y = local_xy(lat, lon, self.lat, self.lon)
        return self.amount * np.exp(-(x * x + y * y) / (2 * self.sigma ** 2))


class DEM:
    def __init__(self, grids, fill=0.0):
        self.grids = grids
        self.fill = fill
        self.lifts = []

    def raw(self, lat, lon):
        lat = np.asarray(lat, dtype=np.float64)
        lon = np.asarray(lon, dtype=np.float64)
        shape = np.broadcast(lat, lon).shape
        lat = np.broadcast_to(lat, shape).ravel()
        lon = np.broadcast_to(lon, shape).ravel()
        out = np.full(lat.shape, np.nan)
        # lowest priority first; each higher-priority grid is blended on top
        # with its feather weight (1 inside, fading to 0 at its data edge)
        for g in reversed(self.grids):
            sel = np.ones(lat.shape, dtype=bool)
            if getattr(g, "bbox_ll", None) is not None:
                S, W, N, E = g.bbox_ll
                sel = (lat >= S) & (lat <= N) & (lon >= W) & (lon <= E)
                if not sel.any():
                    continue
            v, w = g.sample(lat[sel], lon[sel], with_weight=True)
            base = out[sel]
            ok = ~np.isnan(v)
            ww = np.where(np.isnan(base), 1.0, w)
            base = np.where(ok, ww * np.nan_to_num(v) + (1 - ww) * np.nan_to_num(base), base)
            out[sel] = base
        out[np.isnan(out)] = self.fill
        return out.reshape(shape), lat.reshape(shape), lon.reshape(shape)

    def __call__(self, lat, lon):
        out, lat, lon = self.raw(lat, lon)
        for lift in self.lifts:
            out = out + lift(lat, lon)
        return out

    def source_at(self, lat, lon):
        """Name of the grid that supplies the height at one point."""
        tile = (math.floor(lat), math.floor(lon))
        for g in self.grids:
            v = g.sample(np.array([lat]), np.array([lon]))[0]
            if not np.isnan(v):
                if tile in getattr(g, "missing", ()):
                    continue          # an open-ocean tile, filled with 0
                if tile in getattr(g, "glo90", ()):
                    return "Copernicus GLO-90 (GLO-30 tile withheld)"
                return g.name
        return "sea level fill"


# --------------------------------------------------------------------------
# Copernicus GLO-30


def _cop_name(lat_floor, lon_floor):
    ns = "N" if lat_floor >= 0 else "S"
    ew = "E" if lon_floor >= 0 else "W"
    return f"Copernicus_DSM_COG_10_{ns}{abs(lat_floor):02d}_00_{ew}{abs(lon_floor):03d}_00_DEM"


def _read_geotiff(path):
    import tifffile
    with tifffile.TiffFile(path) as t:
        p = t.pages[0]
        a = p.asarray().astype(np.float32)
        tags = {k: p.tags[k].value for k in ("ModelPixelScaleTag", "ModelTiepointTag", "GDAL_NODATA") if k in p.tags}
        gk = t.geotiff_metadata or {}
    return a, tags, gk


GLO90 = "https://copernicus-dem-90m.s3.amazonaws.com"


def _fill_from_glo90(mosaic, la, lo, r0, r1, c0, c1, dx, dy):
    """Fill one missing GLO-30 tile from the GLO-90 tile, bilinearly resampled.

    The public GLO-30 release withholds some land tiles (Armenia, Azerbaijan),
    while GLO-90 has them. Returns the tile name, or None if GLO-90 lacks it too
    (open ocean).
    """
    name = _cop_name(la, lo).replace("_COG_10_", "_COG_30_")
    path = fetch.cache_path("copernicus90", name + ".tif")
    try:
        fetch.download(f"{GLO90}/{name}/{name}.tif", path)
    except fetch.NotFound:
        return None
    a, tags, _ = _read_geotiff(path)
    sx, sy = tags["ModelPixelScaleTag"][:2]
    tlon, tlat = tags["ModelTiepointTag"][3:5]
    # mosaic pixels whose centres fall inside this 1 x 1 degree tile
    rr0 = max(math.ceil((90 - (la + 1)) / dy - 1e-9), r0)
    rr1 = min(math.floor((90 - la) / dy + 1e-9), r1)
    cc0 = max(math.ceil((lo + 180) / dx - 1e-9), c0)
    cc1 = min(math.floor((lo + 1 + 180) / dx + 1e-9), c1)
    if rr0 > rr1 or cc0 > cc1:
        return name
    lats = 90 - np.arange(rr0, rr1 + 1) * dy
    lons = np.arange(cc0, cc1 + 1) * dx - 180
    H, Wd = a.shape
    fr = np.clip((tlat - lats) / sy, 0, H - 1)   # PixelIsPoint tie point
    fc = np.clip((lons - tlon) / sx, 0, Wd - 1)
    i0 = np.minimum(np.floor(fr).astype(int), H - 2)
    j0 = np.minimum(np.floor(fc).astype(int), Wd - 2)
    ti = (fr - i0)[:, None]
    tj = (fc - j0)[None, :]
    I, J = i0[:, None], j0[None, :]
    v = ((1 - ti) * (1 - tj) * a[I, J] + (1 - ti) * tj * a[I, J + 1]
         + ti * (1 - tj) * a[I + 1, J] + ti * tj * a[I + 1, J + 1])
    mosaic[rr0 - r0:rr1 - r0 + 1, cc0 - c0:cc1 - c0 + 1] = v
    return name


def copernicus(bbox):
    """Mosaic of Copernicus GLO-30 tiles covering bbox = (S, W, N, E).

    Tiles GLO-30 withholds come from GLO-90; tiles missing from both are open
    ocean and read as sea level. `g.missing` lists those, and `g.glo90` the
    tiles that came from GLO-90, so the build can refuse a summit in either.
    """
    S, W, N, E = bbox
    lat_tiles = range(math.floor(S), math.floor(N) + 1)
    lon_tiles = range(math.floor(W), math.floor(E) + 1)
    # pixel spacing depends on latitude zone; all our scenes stay inside one zone
    dy = 1 / 3600
    zone_lat = max(abs(S), abs(N))
    dx = 1 / 3600 * (1 if zone_lat < 50 else 1.5 if zone_lat < 60 else 2 if zone_lat < 70 else 3)
    # global pixel index of a centre: row = (90 - lat)/dy, col = (lon + 180)/dx
    r0 = math.floor((90 - N) / dy) - 2
    r1 = math.ceil((90 - S) / dy) + 2
    c0 = math.floor((W + 180) / dx) - 2
    c1 = math.ceil((E + 180) / dx) + 2
    mosaic = np.zeros((r1 - r0 + 1, c1 - c0 + 1), dtype=np.float32)  # missing tiles = ocean
    used = []
    missing = []
    glo90 = []
    for la in lat_tiles:
        for lo in lon_tiles:
            name = _cop_name(la, lo)
            path = fetch.cache_path("copernicus", name + ".tif")
            try:
                fetch.download(f"https://copernicus-dem-30m.s3.amazonaws.com/{name}/{name}.tif", path)
            except fetch.NotFound:
                n90 = _fill_from_glo90(mosaic, la, lo, r0, r1, c0, c1, dx, dy)
                if n90:
                    used.append(n90)
                    glo90.append((la, lo))
                else:
                    missing.append((la, lo))
                continue
            a, tags, gk = _read_geotiff(path)
            sx, sy = tags["ModelPixelScaleTag"][:2]
            tlon, tlat = tags["ModelTiepointTag"][3:5]
            assert abs(sx - dx) < 1e-9 and abs(sy - dy) < 1e-9, (name, sx, sy)
            # PixelIsPoint: the tie point is the centre of pixel (0, 0)
            gr = round((90 - tlat) / dy)
            gc = round((tlon + 180) / dx)
            H, Wd = a.shape
            rr0, rr1 = max(gr, r0), min(gr + H - 1, r1)
            cc0, cc1 = max(gc, c0), min(gc + Wd - 1, c1)
            if rr0 > rr1 or cc0 > cc1:
                continue
            mosaic[rr0 - r0:rr1 - r0 + 1, cc0 - c0:cc1 - c0 + 1] = a[rr0 - gr:rr1 - gr + 1, cc0 - gc:cc1 - gc + 1]
            used.append(name)
    x0 = c0 * dx - 180
    y0 = 90 - r0 * dy
    res = dy * 111320
    g = Grid(mosaic, x0, y0, dx, -dy, name="Copernicus GLO-30" + (" (GLO-90 where withheld)" if glo90 else ""), res_m=res)
    g.tiles = used
    g.missing = missing
    g.glo90 = glo90
    return g


# --------------------------------------------------------------------------
# USGS 3DEP (bare earth, best available resolution, served by an ArcGIS ImageServer)

THREEDEP = "https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage"


def usgs3dep(bbox, res_m):
    S, W, N, E = bbox
    latc = (S + N) / 2
    width = int(round((E - W) * 111320 * math.cos(math.radians(latc)) / res_m))
    height = int(round((N - S) * 111320 / res_m))
    assert width <= 8000 and height <= 8000, "3DEP request too large; split the bbox"
    key = f"3dep_{S:.5f}_{W:.5f}_{N:.5f}_{E:.5f}_{width}x{height}"
    meta_path = fetch.cache_path("usgs3dep", key + ".json")
    tif_path = fetch.cache_path("usgs3dep", key + ".tif")
    if not (os.path.exists(meta_path) and os.path.exists(tif_path)):
        url = (f"{THREEDEP}?bbox={W},{S},{E},{N}&bboxSR=4326&imageSR=4326&size={width},{height}"
               f"&format=tiff&pixelType=F32&noData=-9999&interpolation=RSP_BilinearInterpolation"
               f"&compression=LZ77&f=json")
        tmp = f"{meta_path}.{os.getpid()}.tmp"
        if os.path.exists(tmp):
            os.remove(tmp)
        fetch.download(url, tmp)
        with open(tmp) as f:
            meta = json.load(f)
        if "href" not in meta:
            os.remove(tmp)
            raise RuntimeError(f"3DEP export failed: {meta}")
        fetch.download(meta["href"], tif_path)
        os.replace(tmp, meta_path)
    with open(meta_path) as f:
        meta = json.load(f)
    a, tags, gk = _read_geotiff(tif_path)
    a[(a < -1000) | (a > 9000)] = np.nan
    ext = meta["extent"]
    Hh, Ww = a.shape
    dx = (ext["xmax"] - ext["xmin"]) / Ww
    dy = (ext["ymax"] - ext["ymin"]) / Hh
    # pixel-is-area: centres half a pixel in from the extent
    return Grid(a, ext["xmin"] + dx / 2, ext["ymax"] - dy / 2, dx, -dy,
                name=f"USGS 3DEP ({res_m:g} m)", res_m=res_m)


# --------------------------------------------------------------------------
# swissALTI3D (swisstopo lidar DTM), LV95 1 km tiles

STAC = "https://data.geo.admin.ch/api/stac/v0.9/collections/ch.swisstopo.swissalti3d/items"


def _lv95():
    from pyproj import Transformer
    tr = Transformer.from_crs("EPSG:4326", "EPSG:2056", always_xy=True)

    def to_xy(lat, lon):
        x, y = tr.transform(np.asarray(lon), np.asarray(lat))
        return np.asarray(x), np.asarray(y)
    return to_xy


def swissalti3d(bbox):
    S, W, N, E = bbox
    items = []
    url = f"{STAC}?bbox={W},{S},{E},{N}&limit=100"
    page = 0
    while url:
        page += 1
        data = fetch.get_json(url, f"stac_{S:.4f}_{W:.4f}_{N:.4f}_{E:.4f}_p{page}.json")
        items += data["features"]
        url = next((l["href"] for l in data.get("links", []) if l.get("rel") == "next"), None)
    newest = {}
    for it in items:
        _, year, tile = it["id"].split("_")
        asset = next((v["href"] for k, v in it["assets"].items() if k.endswith("_2_2056_5728.tif")), None)
        if asset and (tile not in newest or int(year) > newest[tile][0]):
            newest[tile] = (int(year), asset)
    if not newest:
        raise RuntimeError("no swissALTI3D tiles in bbox")
    es = [int(t.split("-")[0]) for t in newest]
    ns = [int(t.split("-")[1]) for t in newest]
    e0, e1, n0, n1 = min(es), max(es), min(ns), max(ns)
    res = 2.0
    per = int(1000 / res)
    mosaic = np.full(((n1 - n0 + 1) * per, (e1 - e0 + 1) * per), np.nan, dtype=np.float32)
    years = {}
    for tile, (year, href) in sorted(newest.items()):
        path = fetch.cache_path("swissalti3d", href.rsplit("/", 1)[1])
        fetch.download(href, path, quiet=True)
        a, tags, gk = _read_geotiff(path)
        nod = tags.get("GDAL_NODATA")
        if nod is not None:
            a[a == float(nod)] = np.nan
        a[a < -100] = np.nan
        te, tn = (int(v) for v in tile.split("-"))
        r = (n1 - tn) * per
        c = (te - e0) * per
        mosaic[r:r + per, c:c + per] = a[:per, :per]
        years[year] = years.get(year, 0) + 1
    # pixel-is-area: first centre is 1 m in from the tile's NW corner
    x0 = e0 * 1000 + res / 2
    y0 = (n1 + 1) * 1000 - res / 2
    g = Grid(mosaic, x0, y0, res, -res, to_xy=_lv95(), name="swissALTI3D 2 m", res_m=res)
    g.tiles = len(newest)
    g.years = years
    return g


# --------------------------------------------------------------------------
# GSI Japan elevation tiles (PNG encoded, 0.01 m units)


def _merc_px(lat, lon, z):
    n = 256 * 2 ** z
    x = (np.asarray(lon) + 180.0) / 360.0 * n
    lr = np.radians(np.asarray(lat))
    y = (1 - np.log(np.tan(lr) + 1 / np.cos(lr)) / math.pi) / 2 * n
    return x, y


def gsi(bbox, layer="dem5a_png", z=15):
    from PIL import Image
    S, W, N, E = bbox
    x0p, y0p = _merc_px(N, W, z)
    x1p, y1p = _merc_px(S, E, z)
    tx0, tx1 = int(x0p // 256), int(x1p // 256)
    ty0, ty1 = int(y0p // 256), int(y1p // 256)
    mosaic = np.full(((ty1 - ty0 + 1) * 256, (tx1 - tx0 + 1) * 256), np.nan, dtype=np.float32)
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            path = fetch.cache_path("gsi", layer, f"{z}_{tx}_{ty}.png")
            try:
                fetch.download(f"https://cyberjapandata.gsi.go.jp/xyz/{layer}/{z}/{tx}/{ty}.png", path, quiet=True)
            except fetch.NotFound:
                continue
            rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.int64)
            v = rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2]
            h = np.where(v < 2 ** 23, v, v - 2 ** 24).astype(np.float64) * 0.01
            h[v == 2 ** 23] = np.nan
            mosaic[(ty - ty0) * 256:(ty - ty0 + 1) * 256, (tx - tx0) * 256:(tx - tx0 + 1) * 256] = h

    def to_xy(lat, lon):
        return _merc_px(lat, lon, z)
    res = 40075016.0 / (256 * 2 ** z) * math.cos(math.radians((S + N) / 2))
    return Grid(mosaic, tx0 * 256 + 0.5, ty0 * 256 + 0.5, 1.0, 1.0, to_xy=to_xy,
                name=f"GSI {layer.replace('_png', '')}", res_m=res)


# --------------------------------------------------------------------------


def build(sources, scene_bbox, log=print):
    """Build a DEM from a peak's source list: [(kind, {options}), ...], highest priority first.

    Options: bbox (S, W, N, E; default the scene bbox), res (3DEP metres),
    layer/z (GSI), feather (metres over which the grid fades into the next).
    """
    grids = []
    for kind, opt in sources:
        bbox = opt.get("bbox", scene_bbox)
        if kind == "copernicus":
            g = copernicus(bbox)
        elif kind == "usgs3dep":
            g = usgs3dep(bbox, opt.get("res", 10))
        elif kind == "swissalti3d":
            g = swissalti3d(bbox)
        elif kind == "gsi":
            g = gsi(bbox, opt.get("layer", "dem5a_png"), opt.get("z", 15))
        else:
            raise ValueError(kind)
        g.bbox_ll = tuple(bbox) if kind != "copernicus" else None
        if opt.get("feather"):
            g.set_feather(opt["feather"])
        valid = float(np.mean(~np.isnan(g.data)))
        log(f"    DEM {g.name}: {g.data.shape[1]}x{g.data.shape[0]} px, {valid * 100:.0f}% valid")
        grids.append(g)
    return DEM(grids)
