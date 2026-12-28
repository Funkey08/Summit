"""g-details-b c4 (Matterhorn only; own file so kit_photos_alps.py and galib.py stay untouched):

wood_smoke: a chimney plume as ONE drifting ribbon (audit: the smoke was a column of grey circles, 'beads'): it
leaves the chimney thin and upright, bends downwind, widens and thins out, its edges gently waved, and breaks into
a detached, fainter wisp; two values (a lit upper side over the body), flat inks, marked as smoke.
"""
import math
import random

import galib
from poster import smooth_path


def wood_smoke(svg, col, x, y, h=40, seed=0, name="smoke", wind=1, lit=None):
    g = random.Random(seed)
    with galib.mark(svg, name, "smoke"):
        n = 9
        left, right, centre = [], [], []
        for i in range(n + 1):
            t = i / n
            cx = x + wind * (h * 0.9) * t ** 1.6 + math.sin(t * 5.0 + seed) * 1.2
            cy = y - h * (t ** 0.8)
            w = 1.4 + 7.5 * t ** 1.2
            wav = math.sin(t * 9 + seed) * 0.8 * t
            centre.append((cx, cy))
            left.append((cx - w * 0.5 + wav, cy - w * 0.25 * wind))
            right.append((cx + w * 0.5 + wav, cy + w * 0.35 * wind))
        body = smooth_path(left[:-1] + [centre[-1]] + right[:-1][::-1], close=True)
        svg.p(body, col, 'fill-opacity="0.62"')
        if lit:
            top = smooth_path(left[2:-1] + [centre[-1]] + [(px, py + 1.0) for px, py in centre[2:-1]][::-1], close=True)
            svg.p(top, lit, 'fill-opacity="0.5"')
        # a detached wisp beyond the tip, fainter
        ex, ey = centre[-1]
        L = h * 0.45
        svg.p(smooth_path([(ex + wind * 3, ey - 2), (ex + wind * L * 0.5, ey - 6 - g.uniform(0, 3)), (ex + wind * L, ey - 5),
                           (ex + wind * L * 0.55, ey - 2.5), (ex + wind * 4, ey + 1)], close=True), col, 'fill-opacity="0.35"')
