"""Trail geometry: OpenStreetMap routing plus known-waypoint legs.

A peak's route is a list of legs, each either
  ("osm",  [p0, p1, ...])  shortest path through the OSM path network,
                           forced through every listed point in order
  ("line", [p0, p1, ...])  straight great-circle segments between known
                           waypoints (glacier and climbing routes that OSM
                           does not map)
where every point is a key into the peak's `places` table or a (lat, lon).
The legs are concatenated trailhead -> summit.
"""
import heapq
import math
from collections import defaultdict

import numpy as np

import fetch
from geo import destination, inverse

WALK = {"path", "footway", "steps", "track", "bridleway", "pedestrian", "via_ferrata", "cycleway"}
ROAD = {"residential", "unclassified", "service", "living_street", "tertiary", "secondary", "road"}
NEVER = {"motorway", "motorway_link", "trunk", "trunk_link", "construction", "proposed", "raceway", "elevator"}


def fetch_network(bbox):
    S, W, N, E = bbox
    q = (f'[out:json][timeout:180];(way["highway"]({S:.4f},{W:.4f},{N:.4f},{E:.4f}););'
         f'out body;>;out skel qt;')
    return fetch.overpass(q)


def fetch_area(bbox):
    """One Overpass query per peak: the path network plus named huts, camps,
    peaks, saddles and viewpoints (for camp positions). Cached on disk."""
    S, W, N, E = bbox
    b = f"({S:.4f},{W:.4f},{N:.4f},{E:.4f})"
    q = (f'[out:json][timeout:240];('
         f'way["highway"]{b};'
         f'node["natural"~"^(peak|saddle|volcano)$"]{b};'
         f'nwr["tourism"~"^(alpine_hut|wilderness_hut|camp_site|viewpoint|information)$"]["name"]{b};'
         f'nwr["amenity"~"^(shelter|ranger_station)$"]["name"]{b};'
         f'node["place"]["name"]{b};'
         f');out body;>;out skel qt;')
    return fetch.overpass(q)


def pois(osm):
    """Named point features (nodes, and ways reduced to their node centroid)."""
    coord = {e["id"]: (e["lat"], e["lon"]) for e in osm["elements"] if e["type"] == "node"}
    out = []
    for e in osm["elements"]:
        t = e.get("tags") or {}
        if "name" not in t or ("highway" in t and e["type"] == "way"):
            continue
        if e["type"] == "node":
            la, lo = e["lat"], e["lon"]
        elif e["type"] == "way":
            pts = [coord[n] for n in e.get("nodes", []) if n in coord]
            if not pts:
                continue
            la = sum(p[0] for p in pts) / len(pts)
            lo = sum(p[1] for p in pts) / len(pts)
        else:
            continue
        out.append({"name": t["name"], "lat": la, "lon": lo, "tags": t, "id": f'{e["type"]}/{e["id"]}'})
    return out


class Network:
    def __init__(self, osm, prefer=None, avoid=None):
        import re
        pref = re.compile(prefer, re.I) if prefer else None
        avd = re.compile(avoid, re.I) if avoid else None
        self.coord = {}
        for e in osm["elements"]:
            if e["type"] == "node":
                self.coord[e["id"]] = (e["lat"], e["lon"])
        self.adj = defaultdict(list)
        self.ways = 0
        for e in osm["elements"]:
            if e["type"] != "way":
                continue
            t = e.get("tags", {})
            hw = t.get("highway", "")
            if hw in NEVER:
                continue
            if t.get("access") in ("private",) and hw not in WALK:
                continue
            f = 1.0 if hw in WALK else 3.0 if hw in ROAD else 6.0
            label = " ".join(t.get(k, "") for k in ("name", "name:en", "name:ja", "ref", "description", "sac_scale"))
            if pref and pref.search(label):
                f *= 0.45
            if avd and avd.search(label):
                f *= 4.0
            self.ways += 1
            nd = [n for n in e["nodes"] if n in self.coord]
            for a, b in zip(nd[:-1], nd[1:]):
                (la, lo), (lb, lob) = self.coord[a], self.coord[b]
                _, d = inverse(la, lo, lb, lob)
                d = float(d)
                self.adj[a].append((b, d * f))
                self.adj[b].append((a, d * f))
        self.ids = np.array([n for n in self.coord if n in self.adj])
        self._keep_largest_component()
        self.lat = np.array([self.coord[n][0] for n in self.ids])
        self.lon = np.array([self.coord[n][1] for n in self.ids])

    def _keep_largest_component(self):
        """Snap only to the main connected network (hut footways and parking
        loops form tiny islands that would make routing fail)."""
        comp = {}
        best, best_size = None, 0
        for n in self.ids:
            n = int(n)
            if n in comp:
                continue
            stack, members = [n], []
            comp[n] = n
            while stack:
                u = stack.pop()
                members.append(u)
                for v, _ in self.adj[u]:
                    if v not in comp:
                        comp[v] = n
                        stack.append(v)
            if len(members) > best_size:
                best, best_size = n, len(members)
        self.ids = np.array([n for n in self.ids if comp[int(n)] == best])

    def nearest(self, lat, lon):
        _, d = inverse(lat, lon, self.lat, self.lon)
        i = int(np.argmin(d))
        return int(self.ids[i]), float(d[i])

    def shortest(self, a, b):
        dist = {a: 0.0}
        prev = {}
        pq = [(0.0, a)]
        while pq:
            c, u = heapq.heappop(pq)
            if u == b:
                break
            if c > dist.get(u, math.inf):
                continue
            for v, w in self.adj[u]:
                nc = c + w
                if nc < dist.get(v, math.inf):
                    dist[v] = nc
                    prev[v] = u
                    heapq.heappush(pq, (nc, v))
        if b not in dist:
            raise RuntimeError(f"no OSM path between nodes {a} and {b}")
        path = [b]
        while path[-1] != a:
            path.append(prev[path[-1]])
        return path[::-1]


def _pt(p, places):
    if isinstance(p, str):
        pl = places[p]
        return (pl[0], pl[1])
    return (p[0], p[1])


def build_route(legs, places, osm=None, prefer=None, avoid=None, snap_tol=250.0, log=print):
    """Concatenate legs into one (lat, lon) polyline.

    Returns (lat, lon, notes, kinds) where kinds[i] is the leg kind ("osm" or
    "line") that produced point i.
    """
    pts = []
    kinds = []
    notes = []
    net = None
    for kind, seq in legs:
        coords = [_pt(p, places) for p in seq]
        if kind == "line":
            seg = coords
        elif kind == "osm":
            if net is None:
                net = Network(osm, prefer, avoid)
                log(f"    OSM network: {net.ways} ways, {len(net.ids)} routable nodes")
            nodes = []
            for name, (la, lo) in zip(seq, coords):
                n, d = net.nearest(la, lo)
                if d > snap_tol:
                    raise RuntimeError(f"route point {name!r} is {d:.0f} m from the OSM path network")
                nodes.append(n)
                notes.append(f"{name if isinstance(name, str) else 'pt'} snapped {d:.0f} m")
            seg = []
            for a, b in zip(nodes[:-1], nodes[1:]):
                path = net.shortest(a, b)
                part = [net.coord[n] for n in path]
                seg += part if not seg else part[1:]
        else:
            raise ValueError(kind)
        if pts and seg:
            # join legs: drop a duplicate junction point
            _, gap = inverse(pts[-1][0], pts[-1][1], seg[0][0], seg[0][1])
            if gap < 1:
                seg = seg[1:]
        pts += seg
        kinds += [kind] * len(seg)
    lat = np.array([p[0] for p in pts])
    lon = np.array([p[1] for p in pts])
    return lat, lon, notes, kinds


def densify(lat, lon, step=10.0, kinds=None):
    """Insert points so no segment is longer than `step` metres (great-circle)."""
    out_lat, out_lon = [lat[0]], [lon[0]]
    out_k = [kinds[0]] if kinds is not None else None
    for i in range(1, len(lat)):
        az, d = inverse(lat[i - 1], lon[i - 1], lat[i], lon[i])
        n = max(1, int(math.ceil(float(d) / step)))
        if n > 1:
            fr = np.arange(1, n) / n
            la, lo = destination(lat[i - 1], lon[i - 1], float(az), fr * float(d))
            out_lat += list(la)
            out_lon += list(lo)
            if out_k is not None:
                out_k += [kinds[i]] * (n - 1)
        out_lat.append(lat[i])
        out_lon.append(lon[i])
        if out_k is not None:
            out_k.append(kinds[i])
    if out_k is not None:
        return np.array(out_lat), np.array(out_lon), out_k
    return np.array(out_lat), np.array(out_lon)
