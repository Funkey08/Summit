# Low-poly posters (Track F, night 2026-12-27)

The real terrain, cut into flat-coloured facets.

1. `bands.py` (copied from the silhouette method) ray-casts the cached DEM from the app's viewpoint and projection
   into 9-11 depth bands: per band a skyline and, per screen pixel, the ground normal and a snow flag (altitude line
   lowered in gullies, no snow on steep rock). Outputs `<id>-bands.{json,npz}` in the scratch dir.
2. `lowpoly.py` cuts each band into a jittered triangle mesh in screen space (cells 40-60 frame px on far ranges,
   15-16 px on the summit's band), gives every triangle ONE flat colour: the mean normal under it lit by a designed
   sun or moon (quantized to 6-7 steps), snow blended in by the facet's snow share (3 steps), then an atmospheric
   value step per band (haze). The band skyline is simplified with Douglas-Peucker into straight facet edges.
   No outlines. Sky: one monotone gradient with +-1 LSB dither; at night a moon disc with a soft halo and stars.
   Lakes mirror the faceted land about the shore (squeezed) and tint toward the water; a low faceted bank closes
   the bottom edge; a few warm windows at night.
3. `peaks.py` holds per-peak config (bands' cells/haze/materials, light per hour, palettes, lake, crop).
   Optional per band: `cap` decides snow by shape instead of the per-pixel snow flags (a summit cap above a
   wavy line, minus facets steeper than `steep`, plus a `mantle` of `mdepth` px under the band's skyline),
   per mesh cell so edges step in quads (used on Matterhorn, Everest and Kilimanjaro drafts); `squash`
   (base_y, k) presses a near band toward the frame bottom at draw time; `calm` lights bare (non-snow) facets
   below an optional line from heavily smoothed normals in `steps` value steps, so ground reads as one or two
   planes instead of a patchwork (Matterhorn).
4. Nights use `NIGHT_DESIGN` in `peaks.py` (indigo sky to a violet horizon, `sky_gam`, a large haloed moon,
   `star_*` density/brightness, dark foreground inks); `windows.refl` gives each lamp one fading streak in the
   lake. Lamps and stars scale with the output size.

Run (renders 1280x820 noon/night and a 2560x1600 wallpaper into the scratch dir, ~1-4 s each):

    cd prototypes/render/lowpoly
    nice uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj --with scipy python bands.py fuji   # once per peak (edit SCRATCH)
    nice uv run --with numpy --with pillow python lowpoly.py fuji noon night wall
