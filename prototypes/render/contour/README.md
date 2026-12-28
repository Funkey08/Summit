# g-contour: colour contour-line art

The real terrain, ray-cast per pixel from each scene's viewpoint (cached DEM via tools/mountains, projection copied
from Track F's terrain renderer into `fcast.py`), drawn as stacked contour lines with hypsometric colour bands between
them: a coloured relief map stood on edge (Imhof colours: greens low, ochre and rust mid, violet-grey rock, white
snow). Small flat map-style glyphs (torii, houses, chalets, larches, acacias, elephants, stupas, prayer flags, yaks)
are placed by real lat/lon (hidden when occluded) or by screen position on the ground.

- `contour.py`: renderer (bands, light/shade tint, distance haze, analytic AA contour lines with crowd fade, index
  lines every 5th, quarter-step form lines on near ground, occlusion ridge lines, water ripple rows, stepped sky,
  stars and moon, snow/rock rules).
- `glyphs.py`: pictograms drawn at 4x per glyph and downsampled; `cluster()` for towns.
- `fuji.py`, `matterhorn.py`, `kilimanjaro.py`, `everest.py`, `ama_dablam.py`: per-peak palettes, framing and glyph
  lists. Near ground that the DEM leaves empty is a raised, contoured foreground bank (`crest()` + `bank()` in the
  peak script: stepped bands with parallel contour lines) carrying the big glyphs, so the frame foot stays calm;
  Kilimanjaro adds a cloud belt on its 2500-3000 m forest zone (two billowed tiers), Everest a wind plume from the drawn
  summit, a calmed Nuptse mass (`calm_near`) and the Khumbu glacier with Base Camp; Table Mountain its tablecloth
  pouring over the edge; `half_dome.py` is the Glacier Point view over a raised Merced meadow.
- Sky: one smooth monotone gradient with fine dither (`sky_smooth`, default on; False gives the old stepped sky).
- App look: `assets/looks/g-contour/` (summit-looks/1, JPEG 90) is exported from the renders by the builder's
  export script; re-export after re-rendering.

Run (from this folder):

    nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python fuji.py [app] [wall]

Output defaults to `/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/g-contour` (override with
`CONTOUR_OUT`). About 15 s per app image, 35 s per wallpaper.

Lines (cycle 4): the default `lines: "lite"` style draws only a few light index contours on the mountain (one tone
off the fill) and intermediates on the hero's upper slopes; no lines in sky, water or ground banks.
`CONTOUR_LINES=full` (or `lines="full"` in a style) restores the dense look. Per-peak opt-in keys: `snowcap` (Fuji),
`hero` (Half Dome planes), `ridge_hmin`, `contour.ceiling()` (Matterhorn title corner), `tooth()` (Ama Dablam).
