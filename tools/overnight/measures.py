#!/usr/bin/env python3
"""Turn `summit-scene-snap --audit` raw measures into the per-peak report (run by tools/overnight/measures.sh).

    python3 tools/overnight/measures.py <raw.json> <assets.json from audit_assets.py> <out.json> [<scenes dir>]

Categories (each flag: peak, category, where = [x, y, w, h] in the 1280x820 app crop (Expedition, focus 0.5),
what, value):
  size      an instance whose size disagrees with its neighbours on one ground by more than 1.5x after the
            small-things rule (apparent = house x (metres/7)^0.75), and city blocks smaller than nearby houses.
            Foreground items that stand in front of the crest (`"stand": "front"` in the scene's foreground
            element; scene files from the 4th argument) are nearer than the crest's items: a group of their own.
  floating  an instance whose foot (the lowest painted columns of its shape) hangs over air: its own ground's
            top lies more than max(3 px, 6 % of its height) below the foot, or the ground is absent there; or a
            big item (>= 50 app px) whose uncovered flat foot is sunk more than 15 % of its height below its
            ground's line, so its bottom edge shows across the ground body (Vinson's big rock)
  layering  an instance or skyline block painted over a nearer ground (the depth audit of DepthAuditTests)
  trail     at progress 0.05 / 0.4 / 0.95: dash runs broken by hidden stretches (breaks), dash fragments
            shorter than 14 app px, isolated stray dots (hidden stretches of 1-4 points), dashes painted where a
            nearer foreground ground covers them, and dash segments that jump > 150 frame px (route points thrown
            far outside the frame; `points_far_off_frame` counts them). A hidden stretch that the line of sight
            and the ridges alone would show (audit field 6) and that runs behind a middle-ground house, tree or
            structure (field 5) is the route passing behind art, not a break: it is counted apart as
            `trail_hidden_by_art` (not in `trail`). Older dumps without those fields count every stretch.
  reuse     peaks sharing at least half their assets (audit_assets.py)
  detail    uneven detail: elements (instances, skyline blocks, art polygons, field patches) per quarter of the
            app crop; flagged when the busiest quarter holds 4x the quietest (+1) and at least 20 elements
Only things inside the app crop count. Frame coordinates are 1600x900; `where` is always in the app crop.
"""
import json, os, statistics, sys
from collections import Counter

AW, AH = 1280, 820
FH = 900                # frame height
SIZE_RATIO = 1.5
reuse = {"likely_copies": [], "per_peak": {}}
SCENES = None           # directory of the scene files (extension/data/scenes), for `stand: front` items


def front_spots(scene, viewport):
    """Where the scene's `"stand": "front"` foreground items stand: [(x, tolerance, min anchor y)] in frame units.

    Mirrors the composer: an item `x` (d) inward from the view's edge on each side of the element, its anchor
    at or below max(view bottom, frame bottom) (base below the frame); several (`n`) spread around it."""
    vx, vy, vw, vh = viewport
    out = []
    for e in (scene or {}).get("elements", []):
        if not isinstance(e, dict) or e.get("type") != "foreground":
            continue
        side = e.get("side", "right")
        sides = ["left", "right"] if side == "both" else ["left" if side == "left" else "right"]
        for n, item in enumerate(e.get("items") or []):
            if not isinstance(item, dict) or item.get("stand") != "front" or item.get("kind") == "cairn":
                continue
            d = item.get("x", 30 + n * 110)
            count = max(1, int(item.get("n", 1)))
            h = item.get("h", 180)
            spread = item.get("spread", h * 0.4) if count > 1 else 0
            for sd in sides:
                s, edge = (1, vx) if sd == "left" else (-1, vx + vw)
                out.append((edge + s * d, 3 + 1.5 * spread, max(vy + vh, FH) - 1))
    return out


def mark_front(P, scene):
    """Sets it["front"] on the fore instances that stand in front of the crest (or keeps a dump's own flag)."""
    spots = front_spots(scene, P["viewport"])
    for it in P["items"]:
        if it["k"] != "instance" or it.get("stage") != "fore" or not isinstance(it.get("support"), int):
            continue
        if it.get("front"):
            continue
        x, y = it["anchor"]
        it["front"] = any(abs(x - sx) <= tol and y >= ymin for sx, tol, ymin in spots)


def load_scene(pid):
    if not SCENES:
        return None
    path = os.path.join(SCENES, pid + ".json")
    if not os.path.exists(path):
        return None
    with open(path) as f:
        return json.load(f)


def top_at(sf, x):
    top = sf["top"]
    f = max(0.0, min(len(top) - 1 - 0.001, (x + 40) / 4))
    i = int(f)
    a, b = top[i], top[i + 1]
    if a >= 999 and b < 999:
        return b
    if b >= 999 and a < 999:
        return a
    return a + (b - a) * (f - i)


def peak_report(P):
    app = P["app"]
    k, ox, oy = app["scale"], app["ox"], app["oy"]

    def to_app(b):
        return [round(b[0] * k + ox), round(b[1] * k + oy), round(b[2] * k), round(b[3] * k)]

    def visible(b):
        a = to_app(b)
        return a[0] + a[2] > 0 and a[0] < AW and a[1] + a[3] > 0 and a[1] < AH

    def pt_app(x, y):
        return (x * k + ox, y * k + oy)

    S = P["surfaces"]
    items = P["items"]
    flags = []
    pid = P["id"]
    mark_front(P, load_scene(pid))

    def flag(cat, box, what, value, frame_box=True):
        flags.append({"peak": pid, "category": cat, "where": to_app(box) if frame_box else box, "what": what, "value": value})

    inst = [it for it in items if it["k"] == "instance" and "box" in it and visible(it["box"])]
    # ---- 1. sizes: px height / (metres / 7)^0.75 = the house height that item implies; neighbours on one ground
    for it in inst:
        it["eq"] = it["box"][3] / max(0.05, (it["heightM"] / 7) ** 0.75)
    # one group per ground; items standing in front of a crest are nearer than its items: a group of their own
    by_ground = {}
    for it in inst:
        if isinstance(it.get("support"), int):
            by_ground.setdefault((it["support"], bool(it.get("front"))), []).append(it)
    size_n = 0
    for (g, front), lst in by_ground.items():
        for it in lst:
            x, y = it["anchor"]
            nb = [o["eq"] for o in lst if o is not it and abs(o["anchor"][1] - y) <= 25 and abs(o["anchor"][0] - x) <= 260]
            if len(nb) < 2:
                continue
            med = statistics.median(nb)
            r = it["eq"] / med if med > 0 else 1
            it["implied_m"] = round(7 * (it["box"][3] / med) ** (4 / 3), 1) if med > 0 else None
            if r > SIZE_RATIO or r < 1 / SIZE_RATIO:
                size_n += 1
                flag("size", it["box"], f"{it['asset']} {'in front of' if front else 'on'} {S[g]['name']}: {it['box'][3]:.0f} px for {it['heightM']:g} m, "
                     f"{r:.2f}x its {len(nb)} neighbours (house-equivalent {it['eq']:.0f} vs {med:.0f} px)", round(r, 2))
    houses = [it for it in inst if "house" in it["asset"] or it["asset"].startswith("structure/") and it["heightM"] <= 12]
    for it in items:
        if it["k"] != "skyline":
            continue
        bs = [b for b in it["buildings"] if visible(b["box"])]
        if not bs:
            continue
        tall = max(b["box"][3] for b in bs)
        x0 = min(b["box"][0] for b in bs); x1 = max(b["box"][0] + b["box"][2] for b in bs)
        base = max(b["box"][1] + b["box"][3] for b in bs)
        near = [h["box"][3] for h in houses if abs(h["anchor"][1] - base) <= 60 and x0 - 300 <= h["anchor"][0] <= x1 + 300]
        if near:
            hp = statistics.median(near)
            it["implied_m"] = round(7 * (tall / hp) ** (4 / 3), 1)
            if tall < hp * 1.2:
                size_n += 1
                flag("size", [x0, base - tall, x1 - x0, tall], f"skyline layer {it['layer']}: tallest block {tall:.0f} px vs "
                     f"houses nearby {hp:.0f} px (implies {it['implied_m']} m)", round(tall / hp, 2))
    # ---- 2. floating: the foot (lowest painted columns of the shape) must meet its own ground's line where it
    # shows. Air under it (ground line lower than the foot, or no ground) = hanging; the foot sunk far below
    # the line with its flat bottom left uncovered (no nearer ground painted over it) = resting on nothing.
    grounds_after = []          # (stage rank, order, surface index) of every ground shape
    for g in items:
        if g["k"] == "ground" and g["surface"] >= 0:
            grounds_after.append(((0 if g["stage"] == "mid" else 1), g["order"], g["surface"]))

    def covered(it, x, y):
        rank = 0 if it["stage"] == "mid" else 1
        for gr, go, si in grounds_after:
            if (gr, go) <= (rank, it["order"]):
                continue
            sf = S[si]
            if sf["x"][0] <= x <= sf["x"][1]:
                t = top_at(sf, x)
                if t < 999 and t < y - 1 and (sf["bottom"] is None or sf["bottom"] >= y):
                    return True
        return False

    float_n = 0
    for it in inst:
        if not isinstance(it.get("support"), int):
            continue
        sf = S[it["support"]]
        h = it["box"][3]
        ax, ay = it["anchor"]
        t = top_at(sf, ax)
        reason = None
        if ay < t - 3 and not covered(it, ax, ay):
            reason, val = f"anchor {t - ay:.0f} px above {sf['name']}", round(t - ay, 1)
        elif "foot" in it and [b for _, b in it["foot"] if b is not None] and \
                max(b for _, b in it["foot"] if b is not None) * k + oy <= AH:   # a foot below the crop never shows
            cols = [(x, b) for x, b in it["foot"] if b is not None]
            if cols:
                low = max(b for _, b in cols)
                tol = max(1.5, 0.05 * h)
                if ay > low + tol:      # the sampled columns missed a narrow trunk/stem that reaches the anchor
                    cols = []
                foot = [(x, b) for x, b in cols if b >= low - tol and 0 <= x * k + ox <= AW and b * k + oy <= AH
                        and not covered(it, x, b)]
                gaps = []
                for x, b in foot:
                    inside = sf["x"][0] <= x <= sf["x"][1] and top_at(sf, x) < 999
                    gaps.append(top_at(sf, x) - b if inside else 999)
                lim = max(3, 0.06 * h)
                bad = [g for g in gaps if g > lim]
                sink = sorted(-g for g in gaps if g < 999)
                if bad and len(bad) * 3 >= len(gaps):
                    val = round(min(max(bad), 999), 1)
                    reason = f"{len(bad)}/{len(gaps)} visible foot columns over air, gap up to {val:g} px under it on {sf['name']}"
                elif (h * k >= 50 and len(sink) >= 3 and len(sink) * 2 >= len(cols)
                      and sink[len(sink) // 2] > max(12, 0.15 * h)):
                    val = round(sink[len(sink) // 2], 1)
                    reason = (f"flat foot sunk {val:g} px (median of {len(sink)} uncovered columns) below the line of "
                              f"{sf['name']}: its bottom edge shows across the ground, resting on nothing")
        if reason:
            float_n += 1
            flag("floating", it["box"], f"{it['asset']} ({h:.0f} px tall): {reason}", val)
    # ---- 3. layering
    layer_n = 0
    for it in items:
        if it["k"] == "instance" and "over" in it and "box" in it and visible(it["box"]):
            layer_n += 1
            flag("layering", it["box"], f"{it['asset']} painted over nearer ground {it['over']}", 1)
        if it["k"] == "skyline":
            for b in it["buildings"]:
                if "over" in b and visible(b["box"]):
                    layer_n += 1
                    flag("layering", b["box"], f"skyline layer {it['layer']} block painted over nearer ground {b['over']}", 1)
    # ---- 4. trail
    trail = {}
    trail_n = art_n = 0
    for prog, pts in sorted(P["trail"].items()):
        A = [(pt_app(p[0], p[1]), p[2] == 1 and p[4] == 0, p[4] == 1) for p in pts]
        inside = [0 <= a[0] <= AW and 0 <= a[1] <= AH for a, _, _ in A]
        runs = []          # (drawn?, [indices])
        for i, (a, d, hid) in enumerate(A):
            if not inside[i]:
                continue
            drawn = pts[i][2] == 1
            if runs and runs[-1][0] == drawn and runs[-1][1][-1] == i - 1:
                runs[-1][1].append(i)
            else:
                runs.append((drawn, [i]))

        def length(ix):
            return sum(((A[j][0][0] - A[j - 1][0][0]) ** 2 + (A[j][0][1] - A[j - 1][0][1]) ** 2) ** 0.5 for j in ix[1:])

        def bbox(ix):
            xs = [A[j][0][0] for j in ix]; ys = [A[j][0][1] for j in ix]
            return [round(min(xs)), round(min(ys)), round(max(xs) - min(xs)) + 1, round(max(ys) - min(ys)) + 1]

        dash = [r for d, r in runs if d]
        breaks = frags = strays = art = 0

        def behind_art(ix):
            """A hidden stretch the line of sight and ridges alone would show, passing behind a standing outline."""
            return (all(len(pts[j]) > 6 and pts[j][6] == 1 for j in ix)
                    and any(pts[j][5] == 1 for j in ix))

        for n, (d, ix) in enumerate(runs):
            mid = 0 < n < len(runs) - 1
            if d and length(ix) < 14 and len(dash) > 1:
                frags += 1
                flag("trail", bbox(ix), f"p{prog}: dash fragment {length(ix):.0f} px long", round(length(ix), 1), frame_box=False)
            if not d and mid and behind_art(ix):
                art += 1
                flag("trail_hidden_by_art", bbox(ix), f"p{prog}: {len(ix)} hidden points ({length(ix):.0f} px) behind "
                     f"middle-ground houses/trees ({sum(1 for j in ix if pts[j][5] == 1)} inside their outlines); "
                     "the ridges alone would show them", round(length(ix), 1), frame_box=False)
            elif not d and mid:
                breaks += 1
                if len(ix) <= 4:
                    strays += 1
                    flag("trail", bbox(ix), f"p{prog}: stray dots ({len(ix)} hidden points) between dash runs", len(ix), frame_box=False)
                else:
                    flag("trail", bbox(ix), f"p{prog}: dashes stop mid-route; {len(ix)} hidden points ({length(ix):.0f} px) "
                         "drawn as sparse dots before the dashes resume", round(length(ix), 1), frame_box=False)
        hid = [i for i, a in enumerate(A) if a[2] and inside[i]]
        if hid:
            flag("trail", bbox(hid), f"p{prog}: {len(hid)} dash points painted under a nearer foreground ground", len(hid), frame_box=False)
        # route points thrown far outside the frame, and dash segments that jump (a straight dash line drawn
        # between two far-apart points, often to or from such a thrown point)
        jumps = 0
        for i in range(1, len(pts)):
            a, b = pts[i - 1], pts[i]
            if a[2] == 1 and b[2] == 1 and ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5 > 150:
                (x0, y0), (x1, y1) = A[i - 1][0], A[i][0]
                bx0, by0, bx1, by1 = max(0, min(x0, x1)), max(0, min(y0, y1)), min(AW, max(x0, x1)), min(AH, max(y0, y1))
                if bx1 > bx0 and by1 >= by0:
                    if True:
                        jumps += 1
                        flag("trail", [round(bx0), round(by0), round(bx1 - bx0) + 1, round(by1 - by0) + 1],
                             f"p{prog}: dash segment jumps between route points {i - 1} and {i} "
                             f"(frame {a[0]:.0f},{a[1]:.0f} -> {b[0]:.0f},{b[1]:.0f})", round(((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5), frame_box=False)
        trail[prog] = {"points": sum(inside), "dash_runs": len(dash), "breaks": breaks, "fragments": frags, "stray_dots": strays,
                       "hidden_by_art": art, "hidden_by_fore": len(hid), "jumps": jumps,
                       "points_far_off_frame": sum(1 for p in pts if not (-1600 <= p[0] <= 3200 and -900 <= p[1] <= 1800))}
        # the hiker's centre inside the app crop and not painted over by a nearer fore ground; absent in older dumps
        h = P.get("hiker", {}).get(prog)
        if h is not None:
            on = bool(h) and 0 <= pt_app(h[0], h[1])[0] <= AW and 0 <= pt_app(h[0], h[1])[1] <= AH
            trail[prog]["hiker_on_screen"] = int(on)
            seen = on and not (len(h) > 3 and h[3] == 1)
            trail[prog]["hiker_seen"] = int(seen)
            if not seen:
                flag("trail", [0, 0, AW, AH], f"p{prog}: hiker " + ("under a nearer foreground" if on else "off screen")
                     + (f" (frame {h[0]:.0f},{h[1]:.0f})" if h else ""), 1, frame_box=False)
        if prog == "0.40":
            trail_n = breaks + frags + jumps + (1 if hid else 0)
            art_n = art
    # ---- 6. detail per quarter of the app crop
    quarters = [0, 0, 0, 0]
    per_ground = Counter()

    def add(xf, yf, n=1):
        ax_, ay_ = pt_app(xf, yf)
        if 0 <= ax_ < AW and 0 <= ay_ < AH:
            quarters[int(ax_ // (AW / 4))] += n
            return True
        return False

    for it in items:
        if it["k"] == "instance" and "box" in it:
            b = it["box"]
            if add(b[0] + b[2] / 2, b[1] + b[3]) and isinstance(it.get("support"), int):
                per_ground[S[it["support"]]["name"]] += 1
        elif it["k"] == "skyline":
            for b in it["buildings"]:
                add(b["box"][0] + b["box"][2] / 2, b["box"][1] + b["box"][3])
        elif it["k"] == "art":
            for p in it["polys"]:
                add(p[0], p[1])
        elif it["k"] == "patches":
            b = it["box"]
            add(b[0] + b[2] / 2, b[1] + b[3] / 2, it["n"])
    detail_n = 0
    lo, hi = min(quarters), max(quarters)
    if hi >= 20 and (hi + 1) / (lo + 1) >= 4:
        detail_n = 1
        q = quarters.index(lo)
        flags.append({"peak": pid, "category": "detail", "where": [q * 320, 0, 320, AH],
                      "what": f"detail per quarter of the app crop {quarters}: quietest quarter {q + 1} vs busiest {quarters.index(hi) + 1}",
                      "value": round((hi + 1) / (lo + 1), 2)})
    # ---- 5. reuse
    pairs = [p for p in reuse["likely_copies"] if pid in (p[1], p[2])]
    for j, a, b, common in pairs:
        if a == pid:
            flags.append({"peak": pid, "category": "reuse", "where": None, "what": f"shares {j:.0%} of its assets with {b}: {', '.join(common)}", "value": j})
    counts = {"size": size_n, "floating": float_n, "layering": layer_n, "trail": trail_n, "reuse": len(pairs), "detail": detail_n,
              "trail_hidden_by_art": art_n}
    kinds = Counter(it["k"] for it in items)
    return {
        "composed": P["composed"], "counts": counts,
        "inventory": {"instances": len(inst), "by_kind": dict(Counter(it["asset"].split("/")[0] for it in inst)),
                      "front_items": [it["asset"] for it in inst if it.get("front")],
                      "skyline_blocks": sum(len(it["buildings"]) for it in items if it["k"] == "skyline"),
                      "art_groups": kinds.get("art", 0), "grounds": kinds.get("ground", 0)},
        "trail": trail, "detail_quarters": quarters, "detail_per_ground": dict(per_ground.most_common()),
        "assets_used": len(reuse["per_peak"].get(pid, [])), "flags": flags,
    }


import math


def severity(f):
    """A rough rank for the top list: magnitude x sqrt(visible area in the app crop)."""
    w = f["where"]
    if not w:
        return 0
    x0, y0 = max(0, w[0]), max(0, w[1])
    x1, y1 = min(AW, w[0] + w[2]), min(AH, w[1] + w[3])
    area = max(0, x1 - x0) * max(0, y1 - y0)
    c, v = f["category"], f["value"] or 0
    if c == "trail" and not f["what"].startswith("p0.40"):
        return 0
    m = {"size": abs(math.log(max(1e-3, v))), "floating": min(3, v / 20), "layering": 0.5,
         "trail": min(1.5, v / 400) if "dashes stop" in f["what"] else (min(3, v / 20) if "under a nearer" in f["what"] else 0.5),
         "detail": 0}.get(c, 0)
    if c == "detail":
        return round(80 * math.log(max(1, v)), 1)       # a whole quarter: rank by the imbalance alone
    return round(m * math.sqrt(area), 1)


def main(argv):
    global reuse, SCENES
    raw = json.load(open(argv[1]))
    reuse = json.load(open(argv[2]))
    OUT = argv[3]
    SCENES = argv[4] if len(argv) > 4 else None
    report = {"_about": {"source": "summit-scene-snap --audit + tools/overnight/measures.py", "crop": "1280x820 app crop, focus 0.5, noon",
                         "frame": "1600x900", "size_rule": "apparent = house x (metres/7)^0.75; flagged beyond 1.5x",
                         "front_items": "foreground items with \"stand\": \"front\" are sized among themselves, not with the crest"
                                        + ("" if SCENES else " (no scene files given: not found)"),
                         "trail_hidden_by_art": "hidden stretches the ridges alone would show, behind middle-ground houses/trees; "
                                                "not in `trail`",
                         "severity": "magnitude x sqrt(visible app area); only a rough rank for _top"}}
    totals = Counter()
    allflags = []
    for P in raw["peaks"]:
        r = peak_report(P)
        for f in r["flags"]:
            f["severity"] = severity(f)
        allflags += r["flags"]
        report[P["id"]] = r
        totals.update(r["counts"])
    report["_top"] = sorted(allflags, key=lambda f: -f["severity"])[:30]
    report["_totals"] = dict(totals)
    report["_totals"]["reuse"] = len(reuse["likely_copies"])
    report["_totals"]["peaks"] = len(raw["peaks"])
    json.dump(report, open(OUT, "w"), indent=1)
    print(f"{len(raw['peaks'])} peaks -> {OUT}")
    print("totals:", json.dumps(report["_totals"]))


if __name__ == "__main__":
    main(sys.argv)
