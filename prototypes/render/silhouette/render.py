"""Render the silhouette set.  nice uv run --with numpy --with pillow python render.py [peak ...]"""
import sys
import numpy as np
import silhouette as S
from silhouette import hexc as C, mix
import scene


def grass_bank(y0, amp, blades, heads=None, seed=1):
    def fg(cv, p, tod):
        rng = np.random.default_rng(seed)
        xs = np.linspace(-60, S.FW + 60, 400)
        yb = y0 + amp * np.sin(xs / 140.0 + 0.7) + 0.4 * amp * np.sin(xs / 47.0)
        poly = np.concatenate([np.stack([xs, yb], 1), [[S.FW + 60, S.FH + 60], [-60, S.FH + 60]]])
        polys = [poly]
        tips = []
        k = 0
        while k < blades:
            # tufts: 5-9 blades from one root, denser and taller toward the corners
            u = rng.random()
            x = (u ** 1.8) * S.FW * 0.5
            if rng.random() < 0.5:
                x = S.FW - x
            edge = min(x, S.FW - x) / (S.FW / 2)
            hh = rng.uniform(16, 34) * (1.7 - 1.2 * edge)
            base = np.interp(x, xs, yb) + 6
            for j in range(int(rng.integers(5, 10))):
                h = hh * rng.uniform(0.55, 1.0)
                lean = (j - 4) * 0.09 * h + rng.uniform(-0.1, 0.1) * h
                w = rng.uniform(0.9, 1.6)
                xb = x + rng.uniform(-3, 3)
                polys.append(np.array([[xb - w, base], [xb + lean, base - h], [xb + w, base]]))
                tips.append((xb + lean, base - h))
                k += 1
        cv.fill(cv.mask(polys), p["detail"])
        if heads:
            sel = [t for i, t in enumerate(tips) if i % heads == 0]
            col = C("#f2f0ea") if tod == "noon" else (C("#8ea3c4") if tod == "night" else C("#ffe2cf"))
            cv.fill(cv.ellipses([(x, y - 1.5, 2.6, 2.3) for x, y in sel]), col)
    return fg


PEAKS = {
    "fuji": dict(
        seed=7, snow_y=438.0, skirt_y=472.0, facet_k=0.55, sky_mid=360,
        moon=(430.0, 150.0, 15.0), windows=(330.0, 780.0, 660.0), nstars=420,
        clouds=[], birds=[(1130, 205, 6), (1152, 216, 4.5), (1108, 224, 4.5)],
        foreground=grass_bank(872.0, 6.0, 260, seed=2), wall_tod="dusk", app_frac=0.6, wall_frac=0.5,
        pal={},
    ),
    "matterhorn": dict(
        seed=8, facet_k=0.18, sky_mid=330, extra_snow={1: 560.0}, snow_rim=(6.0, 34.0, 520.0, 1180.0),
        moon=(1180.0, 130.0, 14.0), nstars=480,
        birds=[(1040, 170, 6), (1063, 181, 4.5), (1020, 188, 4.5)],
        foreground=grass_bank(878.0, 5.0, 300, heads=3, seed=4), wall_tod="dusk", app_frac=0.6, wall_frac=0.5,
        pal={"noon": {"lit": "#8193b8", "shade": "#4a5884", "skirt": "#56607e", "skirt_sh": "#3f4868",
                      "near": "#8a7b5c", "bank": "#4b4436", "detail": "#24251f"},
             "night": {"near": "#141c30"}},
    ),
}


if __name__ == "__main__":
    names = sys.argv[1:] or list(PEAKS)
    for n in names:
        cfg = dict(PEAKS[n])
        cfg["pal"] = cfg.get("pal") or {}
        scene.run(n, cfg)
