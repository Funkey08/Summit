#!/usr/bin/env python3
"""Wave 3, Europe: new local assets (run from assets/scenery). Imports _v3_lib read-only.

shrub/alpenrose-a, -b: Rhododendron ferrugineum (alpenrose, rhododendron ferrugineux), the low
evergreen shrub that carpets the slopes under Lac Blanc and the Riffelalp in July: a broad, dense,
dark glossy dome with rose-crimson flower trusses on its upper surface.
"""
import math, random, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _v3_lib import blob, smooth_closed, poly, f1

def alpenrose(seed, w, h, lobes, trusses):
    rnd = random.Random(seed)
    base, lit, shade, fl, fls = [], [], [], [], []
    # the dome: overlapping lobes, low and wide, the biggest a little left of centre
    for (cx, cy, rx, ry) in lobes:
        d, _ = blob(cx * w, cy * h, rx * w, ry * h, rnd, wob=0.16, n=9)
        base.append(d)
    # a lumpy ground line so it sits in the turf (dips to y = 1.5)
    gpts = [(-0.5 * w, -0.08 * h), (-0.3 * w, 1.2), (0, 1.5), (0.3 * w, 1.0), (0.5 * w, -0.1 * h), (0, -0.3 * h)]
    base.append(smooth_closed(gpts))
    # shade: the lower right of the dome, a wavering edge
    sp = [(-0.62 * w, 2.0)]
    for i in range(12):
        x = -0.62 * w + 1.24 * w * i / 11
        sp.append((x, -h * (0.22 + 0.22 * (i / 11)) + rnd.uniform(-0.05, 0.05) * h - (0.12 * h if 3 < i < 8 else 0)))
    sp.append((0.62 * w, 2.0))
    shade.append(poly(sp))
    # lit: two soft patches on the upper left
    for (cx, cy, rx, ry) in [(-0.2, -0.78, 0.14, 0.12), (0.02, -0.9, 0.1, 0.08)]:
        d, _ = blob(cx * w, cy * h, rx * w, ry * h, rnd, wob=0.2, n=7)
        lit.append(d)
    # flower trusses: small irregular heads, more on the lit top, never evenly spaced
    for (cx, cy, r) in trusses:
        d, _ = blob(cx * w + rnd.uniform(-1, 1), cy * h + rnd.uniform(-1, 1), r * w, r * w * 0.75, rnd, wob=0.25, n=7)
        fl.append(d)
        if rnd.random() < 0.6:
            d2, _ = blob(cx * w + r * w * 0.35, cy * h + r * w * 0.25, r * w * 0.5, r * w * 0.38, rnd, wob=0.2, n=6)
            fls.append(d2)
    vb_w = w * 1.3
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{f1(-vb_w / 2)} {f1(-h * 1.12)} {f1(vb_w)} {f1(h * 1.12 + 2)}" '
            f'data-kind="shrub.alpenrose" data-height-m="0.8" data-lighting="left" data-species="alpenrose" '
            f'data-leaf="conifer" data-flower="fireweed" '
            f'data-ref="Rhododendron ferrugineum (alpenrose), Aiguilles Rouges and Riffelalp, flowering in July">\n'
            f'  <path class="foliage base" d="{" ".join(base)}"/>\n'
            f'  <path class="foliage shade" d="{" ".join(shade)}"/>\n'
            f'  <path class="foliage lit" d="{" ".join(lit)}"/>\n'
            f'  <path class="flower base" d="{" ".join(fl)}"/>\n'
            f'  <path class="flower shade" d="{" ".join(fls)}"/>\n'
            f'</svg>\n')

A = {
    "shrub/alpenrose-a": alpenrose(
        511, 64, 36,
        [(-0.26, -0.42, 0.26, 0.42), (0.02, -0.6, 0.27, 0.42), (0.27, -0.4, 0.22, 0.38), (-0.42, -0.2, 0.12, 0.2), (0.42, -0.18, 0.1, 0.18)],
        [(-0.33, -0.66, 0.05), (-0.12, -0.92, 0.06), (0.06, -0.98, 0.045), (0.2, -0.78, 0.05), (-0.02, -0.7, 0.04),
         (0.36, -0.6, 0.04), (-0.4, -0.4, 0.035), (0.13, -0.52, 0.035)]),
    "shrub/alpenrose-b": alpenrose(
        877, 52, 34,
        [(-0.18, -0.5, 0.3, 0.48), (0.2, -0.46, 0.26, 0.44), (0.05, -0.75, 0.2, 0.3), (-0.4, -0.2, 0.12, 0.2)],
        [(-0.25, -0.8, 0.06), (0.0, -0.98, 0.05), (0.22, -0.78, 0.055), (-0.05, -0.68, 0.04), (0.33, -0.5, 0.04),
         (-0.38, -0.5, 0.04)]),
}

def few_lit(src, seed, keep, ref):
    """A night variant of a town building: only some windows lit (a whole town with every window lit
    reads as a lit grid). Same drawing as `src`; the `opening glow` path keeps `keep` of its windows."""
    import re
    here = os.path.dirname(os.path.abspath(__file__))
    svg = open(os.path.join(here, src + ".svg")).read()
    rnd = random.Random(seed)
    def thin(m):
        parts = [p.strip() for p in m.group(1).split("Z") if p.strip()]
        n = max(1, round(len(parts) * keep))
        idx = sorted(rnd.sample(range(len(parts)), n))
        return 'class="opening glow" d="' + " ".join(parts[i] + " Z" for i in idx) + '"'
    svg = re.sub(r'class="opening glow" d="([^"]*)"', thin, svg)
    return re.sub(r'data-ref="[^"]*"', f'data-ref="{ref}"', svg)

A["house/dogubayazit-block-a"] = few_lit("house/apartment-a", 31, 0.22,
    "Doğubayazıt: a five-storey apartment block, a few windows lit at night")
A["house/dogubayazit-block-b"] = few_lit("house/apartment-a", 47, 0.12,
    "Doğubayazıt: a five-storey apartment block, a few windows lit at night")
A["house/dogubayazit-block-c"] = few_lit("house/apartment-b", 53, 0.25,
    "Doğubayazıt: a four-storey block, a few windows lit at night")
A["house/dogubayazit-low-a"] = few_lit("house/tin-c", 61, 0.4,
    "Doğubayazıt: a low house with a tin roof, one or two windows lit at night")

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    for name, svg in A.items():
        open(os.path.join(here, name + ".svg"), "w").write(svg)
        print("wrote", name)
