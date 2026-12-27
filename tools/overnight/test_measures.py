#!/usr/bin/env python3
"""Tests for tools/overnight/measures.py (run by tools/overnight/test.sh, or `python3 tools/overnight/test_measures.py`).

Synthetic audit dumps check that (1) a hidden route stretch behind a middle-ground house/tree that the ridges alone
would show is counted as `trail_hidden_by_art`, not as a trail break, while a stretch behind a ridge stays a break
(and older dumps without the fields count every stretch), and (2) foreground items with `"stand": "front"` form
their own size group instead of being compared with the crest's items.
"""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import measures  # noqa: E402


def peak(trail=None, items=None, crest_y=895.0):
    return {
        "id": "testpeak", "composed": True, "viewport": [160, 80, 1280, 820],
        "app": {"scale": 1.0, "ox": -160.0, "oy": -80.0},
        "surfaces": [{"name": "crest", "kind": "ground", "x": [-40, 1640], "bottom": None, "top": [crest_y] * 421}],
        "items": items or [], "trail": trail or {},
    }


def route(hidden_art=(), hidden_ridge=(), old=False):
    """A straight route of 80 points across the crop; `hidden_*` index ranges are hidden by art or by a ridge."""
    pts = []
    for i in range(80):
        x, y = 300 + i * 12, 400
        art, ridge = i in hidden_art, i in hidden_ridge
        p = [x, y, 0 if (art or ridge) else 1, i / 79, 0]
        if not old:
            p += [1 if (art and i % 2 == 0) else 0, 0 if ridge else 1]
        pts.append(p)
    return pts


def inst(asset, x, y, h, metres, front=None, order=0):
    d = {"k": "instance", "stage": "fore", "order": order, "asset": asset, "anchor": [x, y], "support": 0,
         "box": [x - h / 4, y - h, h / 2, h], "heightM": metres}
    if front is not None:
        d["front"] = front
    return d


class TrailHiddenByArt(unittest.TestCase):
    def test_art_stretch_is_not_a_break(self):
        r = measures.peak_report(peak({"0.40": route(hidden_art=range(20, 30), hidden_ridge=range(50, 60))}))
        t = r["trail"]["0.40"]
        self.assertEqual(t["hidden_by_art"], 1)
        self.assertEqual(t["breaks"], 1)              # the ridge stretch
        self.assertEqual(r["counts"]["trail"], 1)
        self.assertEqual(r["counts"]["trail_hidden_by_art"], 1)
        cats = [f["category"] for f in r["flags"]]
        self.assertEqual(cats.count("trail_hidden_by_art"), 1)

    def test_stretch_partly_behind_a_ridge_stays_a_break(self):
        pts = route(hidden_art=range(20, 30))
        pts[25][6] = 0                                # the ridges alone hide one point of it
        r = measures.peak_report(peak({"0.40": pts}))
        self.assertEqual(r["trail"]["0.40"]["breaks"], 1)
        self.assertEqual(r["counts"]["trail_hidden_by_art"], 0)

    def test_stretch_outside_any_outline_stays_a_break(self):
        pts = route(hidden_art=range(20, 30))
        for p in pts:
            p[5] = 0
        r = measures.peak_report(peak({"0.40": pts}))
        self.assertEqual(r["trail"]["0.40"]["breaks"], 1)

    def test_old_dumps_count_every_stretch(self):
        r = measures.peak_report(peak({"0.40": route(hidden_art=range(20, 30), hidden_ridge=range(50, 60), old=True)}))
        self.assertEqual(r["counts"]["trail"], 2)
        self.assertEqual(r["counts"]["trail_hidden_by_art"], 0)


class FrontItemsOwnSizeGroup(unittest.TestCase):
    def crest_items(self):
        # three crest rocks on one metre scale (1 m drawn 40 px) and a big rock standing in front (1 m drawn 120 px)
        return [inst("rock/a", 1000, 897, 40, 1, order=1), inst("rock/b", 1100, 896, 40, 1, order=2),
                inst("rock/c", 1200, 898, 42, 1, order=3), inst("rock/big", 1050, 908, 120, 1, order=4)]

    scene = {"elements": [{"type": "foreground", "side": "right", "items": [
        {"asset": "rock/a", "h": 40, "x": 440}, {"asset": "rock/big", "h": 120, "x": 390, "stand": "front"}]}]}

    def run_with(self, scene):
        with tempfile.TemporaryDirectory() as d:
            if scene is not None:
                with open(os.path.join(d, "testpeak.json"), "w") as f:
                    json.dump(scene, f)
            measures.SCENES = d
            try:
                return measures.peak_report(peak(items=self.crest_items()))
            finally:
                measures.SCENES = None

    def test_front_item_found_from_the_scene(self):
        r = self.run_with(self.scene)        # view right edge 1440: x 390 inward -> 1050
        self.assertEqual(r["inventory"]["front_items"], ["rock/big"])
        self.assertEqual(r["counts"]["size"], 0)

    def test_without_stand_front_it_is_a_crest_neighbour(self):
        r = self.run_with(None)
        self.assertEqual(r["inventory"]["front_items"], [])
        self.assertGreaterEqual(r["counts"]["size"], 1)
        self.assertTrue(any("rock/big on crest" in f["what"] for f in r["flags"] if f["category"] == "size"))

    def test_front_spot_mirrors_the_composer(self):
        # x inward from the view's right edge; the anchor at or below the frame's bottom (crest items stand above)
        spots = measures.front_spots(self.scene, [160, 80, 1280, 820])
        self.assertEqual(len(spots), 1)
        x, tol, ymin = spots[0]
        self.assertAlmostEqual(x, 1050)
        self.assertEqual(ymin, 899)


if __name__ == "__main__":
    unittest.main(verbosity=1)
