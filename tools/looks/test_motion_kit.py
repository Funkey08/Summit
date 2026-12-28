#!/usr/bin/env python3
"""Self-checks for the motion kit (run: uv run --with pillow --with numpy python tools/looks/test_motion_kit.py).

Each helper's promise, checked on a synthetic night scene: stars only in open sky and away from the moon,
glints only on water, wrapping clouds with no seam, birds entering/leaving off-screen, windows only where given,
and every period dividing a 144 s loop."""
import math
import os
import sys
import unittest

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import layers as L  # noqa: E402
import motion_kit as mk  # noqa: E402

W, H = L.SIZE


def scene():
    """A navy sky, a triangle mountain, a lake band at y 1150-1350, near ground below."""
    im = Image.new("RGB", (W, H), (24, 26, 70))
    d = ImageDraw.Draw(im)
    d.polygon([(600, 1100), (1400, 300), (2200, 1100)], fill=(150, 150, 200))
    d.rectangle((0, 1100, W, 1150), fill=(30, 30, 50))
    d.rectangle((0, 1150, W, 1350), fill=(20, 22, 60))
    d.rectangle((0, 1350, W, H), fill=(15, 15, 25))
    return im


def divides(p, loop=144.0):
    return abs(loop / p - round(loop / p)) < 1e-6


class MotionKitTests(unittest.TestCase):
    def setUp(self):
        self.im = scene()
        self.a = np.asarray(self.im)

    def test_sky_mask_stops_at_land(self):
        m = mk.sky_mask(self.im)
        self.assertTrue(m[100, 100] and m[1000, 100])
        self.assertFalse(m[700, 1400])            # mountain
        self.assertFalse(m[1200, 100])            # lake

    def test_stars_only_in_open_sky_and_off_the_moon(self):
        moon = (2100, 220, 84)
        specs = mk.stars_from_sky(self.im, mk.sky_mask(self.im), n=80, seed=1, moon=moon)
        self.assertGreaterEqual(len(specs), 2)
        sky = mk._erode(mk.sky_mask(self.im), 10)
        n = 0
        for s in specs:
            self.assertTrue(divides(s["motion"]["period"]))
            for x, y, ph in s["motion"]["points"]:
                n += 1
                self.assertTrue(sky[int(y), int(x)], (x, y))
                self.assertGreater(math.hypot(x - moon[0], y - moon[1]), 2.2 * moon[2])
                self.assertTrue(0 <= ph < 1)
            self.assertLessEqual(max(s["image_or_frames"].size), 2)   # 1-2 px @2x dots
        self.assertGreater(n, 40)

    def test_glints_stay_on_water(self):
        water = np.zeros((H, W), bool)
        water[1150:1350] = True
        water[1200:1260, 1900:1960] = False       # a boat
        specs = mk.water_glints(self.im, water, seed=2, along=(1800, 2100))
        (s,) = specs
        self.assertEqual(len(s["image_or_frames"]), 3)
        self.assertAlmostEqual(s["motion"]["period"] * s["motion"]["fps"], 3.0, places=6)
        self.assertTrue(divides(s["motion"]["period"]))
        x0, y0 = s["motion"]["x"], s["motion"]["y"]
        lit = 0
        for f in s["image_or_frames"]:
            al = np.asarray(f)[..., 3] > 0
            ys, xs = np.nonzero(al)
            lit += len(xs)
            self.assertTrue(water[ys + y0, xs + x0].all())
        self.assertGreater(lit, 50)

    def test_cloud_drift_wraps_without_a_seam(self):
        cloud = mk.poster_cloud(500, 140, (250, 244, 226, 255), (214, 222, 230, 255), 1)
        (s,) = mk.cloud_drift(cloud, y=200, period=72)
        m = s["motion"]
        sp = dict(frames=["x"], x=m["x"], y=m["y"], w=cloud.size[0], h=cloud.size[1], motion=m)
        d0 = L.sprite_draws(sp, 0.0)
        d1 = L.sprite_draws(sp, 72.0 - 1e-9)
        self.assertAlmostEqual(d0[0]["x"], -cloud.size[0])                 # just off the left edge at t = 0
        self.assertAlmostEqual(d1[0]["x"], W, delta=1e-3)                  # just off the right edge at the loop
        self.assertAlmostEqual(m["vx"] * 72, W + cloud.size[0], places=3)

    def test_birds_enter_and_leave_off_screen(self):
        specs = mk.bird_flock([(-90, 560), (900, 470), (2680, 430)], n=4, period=36)
        self.assertEqual(len(specs), 4)
        for s in specs:
            m = s["motion"]
            self.assertEqual(len(s["image_or_frames"]), 2)
            k = m["period"] * m["fps"]
            self.assertAlmostEqual(k, round(k), places=6)
            self.assertEqual(round(k) % 2, 0)
            self.assertTrue(0 <= m["phase"] < 1)
            sp = dict(frames=["a", "b"], x=0, y=0, w=26, h=13, motion=m)
            # where each bird is at the loop seam (u = phase): any bird visible there must not jump
            x_end = L.sprite_draws(sp, 36.0 - 1e-6)[0]["x"]
            x_start = L.sprite_draws(sp, 0.0)[0]["x"]
            if abs(x_end - x_start) > 50:
                self.assertTrue(x_start + 26 < 0 or x_start > W or x_end + 26 < 0 or x_end > W)

    def test_windows_only_where_given(self):
        pts = [(400.0, 1100.0), (420.0, 1102.0), (1980.0, 1090.0), (2000.0, 1092.0), (2020.0, 1094.0)]
        specs = mk.windows_twinkle(pts, flicker=0.4, seed=3)
        drawn = []
        for s in specs:
            m = s["motion"]
            if m["type"] == "static":
                al = np.asarray(s["image_or_frames"])[..., 3] > 0
                ys, xs = np.nonzero(al)
                drawn += [(x + m["x"], y + m["y"]) for x, y in zip(xs, ys)]
            else:
                self.assertTrue(divides(m["period"]))
                drawn += [(x, y) for x, y, _ in m["points"]]
        for x, y in drawn:
            self.assertTrue(any(abs(x - px) <= 3 and abs(y - py) <= 3 for px, py in pts), (x, y))

    def test_plume_breathes_from_the_summit(self):
        (s,) = mk.summit_plume((1400, 300), length=150)
        m = s["motion"]
        self.assertEqual(m["type"], "breathe")
        self.assertTrue(divides(m["period"]))
        self.assertAlmostEqual(m["x"], 1400, delta=1)                     # starts at the tip, blows right

    def test_demo_exports_validate(self):
        here = os.path.dirname(os.path.abspath(__file__))
        root = os.path.join(os.path.dirname(os.path.dirname(here)), "assets", "looks")
        res = L.validate_all(root)
        self.assertTrue(res)
        for d in res:
            self.assertTrue(d["result"]["ok"], (d["dir"], d["result"]["errors"]))


if __name__ == "__main__":
    unittest.main()
