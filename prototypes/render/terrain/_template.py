"""TEMPLATE for a new terrain mountain (copy to <peak_id_with_underscores>.py; see STYLE.md).

Run (one render at a time, always with the night's output folder):
  cd prototypes/render/terrain && TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow \
     --with scipy --with tifffile --with imagecodecs --with pyproj python <peak>.py [app] [wall] [dawn]
Then: trail_export.py <peak-id> (TRAIL_MEDIA, TRAIL_SCRATCH set) and check.py on the new images.

Order of work (STYLE.md sec. 12): viewpoint from the data -> framing (summit 55-70% of width, calm upper-left
sky, calm foot) -> land rules (snow by the climb's season, treeline, forest/grass) -> palettes (named ramps) ->
repaint pass (forest stands, rock aprons) -> settlements on tiers -> life -> designed night -> motion marks.
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import terrain as T  # noqa: E402
from tlib import forests, kit, life, motion, night, palettes as P, settle, sky, water  # noqa: E402,F401

PEAK = "matterhorn"            # catalog id (extension/data/mountains/<id>.json, tools/mountains/peaks/*.py)
CULTURE = "alpine"             # kit.CULTURE_NAMES; pick from references/_culture/notes.md
SUN = "left"                   # the frame side the noon light comes from (rake it across the faces, never behind you)

# ---- 1. viewpoint + framing -------------------------------------------------------------------------------
# The viewpoint is the data's (PEAKS[PEAK]['view']); never move it. Frame with fov / exaggeration / summit_x/y:
#   summit_x 0.55-0.70 (app crop keeps the summit right of centre), summit_y so the summit sits 0.22-0.32 down.
#   exag ~1.0-1.2 (never shrink the peak; bring the foreground up instead).
FRAME = dict(fov=40.0, exag=1.0, summit_x=0.60, summit_y=0.27, dmax_km=40, d0=4.0)

# ---- 2. land rules (terrain.materials keys; see README.md for every option) --------------------------------
LAND = dict(
    treeline=2200, forest_slope=40, grass_slope=4.0, grass_below=2300,
    snow=dict(line=3300, amp=140, wavelength_m=1100, slope_lo=30, slope_max=52, slope_m_per_deg=24,
              sun_az=180, aspect_m=180, seed=11),
    haze_km=[1.5, 6.0, 12.0], lake_tol=1.2, lake_max_m=800, mode=9, min_area=700,
    forest_smooth=dict(k=0.03, thr=0.5),            # calm stands instead of map blotches
    shade_clean=dict(area=0.006, lit_area=0.002),   # no round blobs on snow
)

# ---- 3. palettes: named ramps per time of day (palettes.RAMPS), overridden here only by name --------------
MATS = dict(snow="snow", rock="rock_gneiss", forest="forest_spruce", grass="meadow_alpine")


def day_style(tod="noon"):
    return dict(
        sun_az=140, sun_alt=50, tone_edges=[0.55, 0.84],
        sky_grad=[(236, 232, 214), (176, 208, 230), (110, 160, 214), (72, 124, 196)], sky_stops=[0, 0.12, 0.45, 1],
        sky=[(236, 232, 214)] * 8, haze=(160, 182, 212), haze_amt=[0.0, 0.2, 0.36, 0.5], snow_haze=0.2,
        pal=P.style_pal(tod, **MATS),
        water=P.RAMPS[tod]["water_lake"][1], water_mix=0.42, water_dark=0.94, ripple=(240, 240, 230),
        bank=P.RAMPS[tod]["forest_spruce"][0], tuft=P.RAMPS[tod]["meadow_alpine"][0], tod=tod,
    )


DAY = day_style("noon")
# night: the house indigo night, lit from the noon's side (moon on that side, right of x 640)
NIGHT = T.moonlit(dict(DAY, stars=True, moon=(0.0, 20.0, 11.0), moon_xy=(0.82, 0.16)),
                  moon_light=False, tod="night")
DAWN = None                     # only if the real climb has a famous dawn/dusk: dict(day_style("dawn"), shadow_below=..)


# ---- 4-8. the repaint pass: everything drawn over the DEM print, back to front ------------------------------
def extras(style, mo):
    tod = style.get("tod", "noon")
    is_night = tod == "night"

    def f(img, sc, lab, ss):
        W, H = img.size
        # (a) cloud belt / banner: moving -> its own layer + mark
        # lay = mo.layer(img); sky.cloud_belt(lay, 0, W, H * 0.55, 30, P.RAMPS[tod]['cloud'], SUN, seed=2)
        # img = mo.mark('cloud-belt', lay, img, dict(kind='drift', period_s=120, path=dict(dx=0.05)), depth='hero')
        # (b) forest stands by species on the land's forest zone (middle band: stands; near band: trees)
        ground = lambda x: H * 0.86 + 0.02 * H * np.sin(x / W * 6)          # noqa: E731  your bank / knoll line
        forests.stand(img, 0.0, W * 0.3, lambda x: ground(x) - H * 0.06, ground, "spruce",
                      P.RAMPS[tod]["forest_spruce"], sun=SUN, tree_h=14, seed=3)
        # (c) settlement grown on tiers, one scale per band (house_w in APP px at this ground row)
        lit = settle.grow(img, ground, 0.66, 0.92, CULTURE, P.culture_inks(CULTURE, tod), house_w=18, sun=SUN,
                          seed=5, tree=("larch", P.RAMPS[tod]["forest_larch"]), lane=P.RAMPS[tod]["lane"][1],
                          night=is_night, lit=0.7)
        # (d) life: 3-6 kinds (people, animals, boats, birds, flags, smoke); moving ones marked
        # (e) night: glows behind lit windows, lamps, streaks on water (marked 'twinkle'/'shimmer')
        if is_night and lit:
            night.glows(img, lit)
            # lay = mo.layer(img); water.streaks(lay, lab == T.WATER_L, [((a+c)/2, d) for a,b,c,d in lit], night.WINDOW)
            # img = mo.mark('window-streaks', lay, img, dict(kind='shimmer', period_s=4), depth='water')
        return img
    return f


def scene():
    return T.Scene(PEAK, **FRAME)


def main():
    t0 = time.time()
    sc = scene()
    which = sys.argv[1:] or ["app", "wall"]
    shots = [("h12.00", DAY), ("h21.00", NIGHT)] + ([("h06.00", DAWN)] if DAWN else [])
    if "app" in which:
        sc.cast(2560, 1640)
        for hour, st in shots:
            mo = motion.Motion(PEAK, hour)
            T.render(sc, st, LAND, (1280, 820), 2, f"{T.OUT}/{PEAK}-{hour}-app.png", extras(st, mo))
            mo.save(T.OUT, scale_to=(1280, 820))      # skipped automatically under TRAIL_CAPTURE=1
            # any other per-hour side file you write here MUST be guarded: trail_export.py replays main() for
            # the noon only (TRAIL_CAPTURE=1) and would overwrite it, e.g.
            # if os.environ.get("TRAIL_CAPTURE") != "1": crop.save(f"{T.OUT}/{PEAK}-{hour}-debug.png")
    if "wall" in which:                                   # wallpaper 2560x1600 (noon unless the scene has a dawn)
        sc.cast(3840, 2400)
        st = DAWN or DAY
        T.render(sc, st, LAND, (2560, 1600), 1.5, f"{T.OUT}/wallpaper/{PEAK}.png", extras(st, motion.Motion(PEAK, "wall")))
    print(f"total {time.time() - t0:.0f}s")


if __name__ == "__main__":
    main()
