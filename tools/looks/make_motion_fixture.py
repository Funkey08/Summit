#!/usr/bin/env python3
"""Writes Packages/SummitKit/Tests/fixtures/looks-motion.json: sample sprites, times and the Python
results of sprite_draws / phase_weights, so the Swift tests check the app's maths equals the preview's.

    uv run --with pillow --with numpy python tools/looks/make_motion_fixture.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import layers  # noqa: E402

REPO = os.path.dirname(os.path.dirname(HERE))
SPRITES = [
    dict(name="still", z="back", frames=["a.png"], x=10, y=20, w=30, h=40, motion={"type": "static"}),
    dict(name="cloud", z="back", frames=["a.png"], x=-560, y=170, w=487, h=122,
         motion={"type": "drift", "vx": 3120 / 72.0, "vy": 0.5, "period": 72}),
    dict(name="cap", z="back", frames=["a.png"], x=1330, y=150, w=280, h=77, alpha=0.9,
         motion={"type": "bob", "ax": 10, "ay": 4, "period": 9, "phase": 0.25}),
    dict(name="puff", z="back", frames=["a.png"], x=400, y=300, w=200, h=100,
         motion={"type": "breathe", "amp": 0.05, "anchor": [0.5, 1.0], "period": 6}),
    dict(name="flag", z="back", frames=["f0.png", "f1.png", "f2.png"], x=300, y=1400, w=40, h=30,
         motion={"type": "frames", "fps": 6, "period": 1.5}),
    dict(name="train", z="back", frames=["t0.png", "t1.png"], x=0, y=0, w=120, h=30,
         motion={"type": "path", "points": [[-100, 1200], [900, 1150], [2700, 1180]], "period": 24, "fps": 2}),
    dict(name="stars", z="back", frames=["s.png"], x=0, y=0, w=10, h=10,
         motion={"type": "twinkle", "period": 4.5, "min": 0.2, "max": 1.0,
                 "points": [[212.5, 88.0, 0.31], [1880.0, 140.2, 0.77]]}),
    dict(name="windows", z="back", frames=["w.png"], x=1000, y=1200, w=60, h=40,
         motion={"type": "twinkle", "period": 9, "cells": [[0, 0, 10, 8, 0.0], [20, 10, 12, 8, 0.5]]}),
]
TIMES = [0.0, 0.09, 1.0, 2.25, 4.5, 8.99, 13.37, 71.99, 72.0, 143.91]
HOURS = [[12.0, 21.0], [6.0, 12.0, 18.0, 21.0], [21.0, 12.0]]
HQ = [0.0, 10.4, 10.6, 11.25, 11.9, 12.0, 19.0, 19.6, 20.25, 21.0, 23.5, 24.5, 31.38, 35.01, -1.0, 5.9, 17.0]


def main():
    cases = []
    for sp in SPRITES:
        for t in TIMES:
            cases.append(dict(sprite=sp, t=t, draws=layers.sprite_draws(sp, t)))
    blends = []
    for hs in HOURS:
        for h in HQ:
            blends.append(dict(hours=hs, hour=h, weights=layers.phase_weights(hs, h)))
    out = os.path.join(REPO, "Packages", "SummitKit", "Tests", "fixtures", "looks-motion.json")
    with open(out, "w") as fh:
        json.dump(dict(sprites=cases, blends=blends), fh, indent=1)
        fh.write("\n")
    print(out, len(cases), "draw cases,", len(blends), "blend cases")


if __name__ == "__main__":
    main()
