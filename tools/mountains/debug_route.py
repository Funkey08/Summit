"""Debug helper: show where each route place snaps in the OSM network and which
connected component it falls in.  uv run --with numpy python debug_route.py fuji"""
import sys
from collections import deque

import trail
from peaks import PEAKS


def components(net):
    comp = {}
    sizes = []
    for n in net.adj:
        if n in comp:
            continue
        cid = len(sizes)
        q = deque([n])
        comp[n] = cid
        size = 0
        while q:
            u = q.popleft()
            size += 1
            for v, _ in net.adj[u]:
                if v not in comp:
                    comp[v] = cid
                    q.append(v)
        sizes.append(size)
    return comp, sizes


def main():
    pid = sys.argv[1]
    cfg = PEAKS[pid]
    osm = trail.fetch_area(cfg["route_bbox"])
    net = trail.Network(osm, cfg.get("prefer"), cfg.get("avoid"))
    comp, sizes = components(net)
    print(f"{net.ways} ways, {len(sizes)} components, largest {sorted(sizes)[-5:]}")
    names = {}
    for e in osm["elements"]:
        if e["type"] == "way" and "highway" in e.get("tags", {}):
            for nd in e["nodes"]:
                names.setdefault(nd, set()).add(e["tags"].get("name", "") + "/" + e["tags"]["highway"])
    for key, p in cfg["places"].items():
        n, d = net.nearest(p[0], p[1])
        print(f"  {key:12s} -> node {n} at {d:5.0f} m, component {comp[n]} (size {sizes[comp[n]]}), ways {names.get(n)}")


if __name__ == "__main__":
    main()
