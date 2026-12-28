"""Final detail table for the terrain-details comparison: detail.py + check.py on every version of every peak.

Usage (in prototypes/render/terrain):
  NIGHT=<run dir> uv run --with numpy --with pillow --with scipy python detail_table.py OUT.json OUT.md [PEAK ...]

Versions: before (terrain-1228), A (t-details-a), B (t-details-b, where present), C (t-details), pixel set;
hours 12.00 and 21.00. detail.py runs with the peak's `--hero-box` from detail_compare.HERO_BOX (one box for every
terrain version, the pixel set's own box on its own mountain). Results are cached in OUT.json by file mtime, so a
re-run only measures images that changed.

Columns (STYLE 17 targets): blocky_fg (<= 0.15), grain = near med_area / hero2 med_area (<= 0.75; > 1 = the
foreground is coarser than the mountain), edge n/h = near / hero2 edge density (0.7-1.6), carpet = largest band
share of even same-size mark tiles (<= 0.10), check = check.py PASS or its FAIL list.
"""
import json
import os
import sys

import check
import detail
from detail_compare import HERO_BOX, NIGHT, PIXEL

VERS = [("before", os.path.join(NIGHT, "renders/terrain-1228")), ("A", os.path.join(NIGHT, "renders/t-details-a")),
        ("B", os.path.join(NIGHT, "renders/t-details-b")), ("C", os.path.join(NIGHT, "renders/t-details")),
        ("pixel", PIXEL)]
PEAKS = ["matterhorn", "fuji", "kilimanjaro", "rainier"]


def key_row(peak, ver, hour, p, dm, ck):
    cp = dm.get("carpet") or {}
    cmax = max(((v["share"], b) for b, v in cp.items() if v and v.get("tiles")), default=(0.0, "-"))
    return dict(peak=peak, version=ver, hour=hour, image=p, mtime=os.path.getmtime(p),
                blocky_fg=dm.get("blocky_fg"), grain_near_hero2=dm.get("grain_ratio_hero2"),
                grain_near_hero_rows=dm.get("grain_ratio"), edge_near_hero2=dm.get("edge_near_hero2"),
                edge_middle_hero2=dm.get("edge_middle_hero2"), carpet_max=cmax[0], carpet_band=cmax[1],
                carpet={b: (v or {}).get("share") for b, v in cp.items()},
                hero_box=(dm.get("hero2") or {}).get("box"), check_fail=ck.get("fail", []),
                check_warn=ck.get("warn", []), specks=ck.get("specks"), hairlines=ck.get("hairlines"),
                grain_check=ck.get("grain"))


def fmt(v, nd=3):
    return "-" if v is None else (f"{v:.{nd}f}" if isinstance(v, float) else str(v))


def main():
    jout, mout = sys.argv[1], sys.argv[2]
    peaks = sys.argv[3:] or PEAKS
    old = {}
    if os.path.exists(jout):
        for r in json.load(open(jout)).get("rows", []):
            old[r["image"]] = r
    rows = []
    for peak in PEAKS:
        for ver, d in VERS:
            for hour in ("12.00", "21.00"):
                p = os.path.join(d, f"{peak}-h{hour}-app.png")
                if not os.path.exists(p):
                    continue
                o = old.get(p)
                if o and (peak not in peaks or abs(o["mtime"] - os.path.getmtime(p)) < 1e-3):
                    rows.append(o)
                    continue
                box = HERO_BOX[peak]["pixel" if ver == "pixel" else "terrain"]
                mt = os.path.getmtime(p)
                dm = detail.measure(p, f"{ver}", list(box))
                ck = check.check(p)
                r = key_row(peak, ver, hour, p, dm, ck)
                r["mtime"] = mt
                rows.append(r)
                print(f"{peak:11s} {ver:6s} {hour} blocky {fmt(r['blocky_fg'])} grain {fmt(r['grain_near_hero2'])} "
                      f"edge {fmt(r['edge_near_hero2'])} carpet {fmt(r['carpet_max'])}/{r['carpet_band']} "
                      f"check {'PASS' if not r['check_fail'] else 'FAIL'}", flush=True)
    json.dump(dict(format="terrain-detail-final/1", hero_boxes=HERO_BOX, rows=rows), open(jout, "w"), indent=1)
    L = ["| peak | version | hour | render | blocky_fg (<=0.15) | near grain / hero box | near grain / hero rows "
         "(<=0.75) | edge near/hero box (0.7-1.6) | carpet (<=0.10) | check.py |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    import time
    for r in rows:
        ck = "PASS" if not r["check_fail"] else "FAIL: " + "; ".join(r["check_fail"])
        L.append(f"| {r['peak']} | {r['version']} | {r['hour'][:2]} | "
                 f"{time.strftime('%H:%M', time.localtime(r['mtime']))} | {fmt(r['blocky_fg'])} | "
                 f"{fmt(r['grain_near_hero2'], 2)} | {fmt(r['grain_near_hero_rows'], 2)} | "
                 f"{fmt(r['edge_near_hero2'], 2)} | "
                 f"{fmt(r['carpet_max'], 2)} {r['carpet_band'] if r['carpet_max'] else ''} | {ck} |")
    with open(mout, "w") as f:
        f.write("\n".join(L) + "\n")
    print("wrote", jout, mout, len(rows), "rows")


if __name__ == "__main__":
    main()
