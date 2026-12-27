# terrain: screen-printed park posters from real elevation data

Each mountain is ray-cast from its real viewpoint (the scene's `view` in
`tools/mountains/peaks/starter.py`) through the cached DEM tiles
(`~/Library/Caches/Summit/mountains`, readers in `tools/mountains/dem.py`):
one ray per image column, heights sampled at growing steps out to 40-80 km,
apparent elevation angles with earth curvature and standard refraction
(`geo.elevation_angle`). Per pixel the cast gives distance, height and a
slope normal (central differences whose baseline grows with distance, so far
ground is smoother).

Posterizing (`terrain.py`):
- material per pixel: snow (snowline + slope + aspect, `scene.SnowModel`),
  rock, forest (below the treeline), grass/turf (flat low ground), water (lake level);
- light: 3 flat bands (shadow / mid / lit) from the normal and a sun or moon direction;
- atmospheric depth: distance quantized into 4 haze steps, each a flat mix toward a haze colour;
- sky: 8 flat bands by angle above the horizon; night adds stars and a moon;
- lake: a mirrored copy of the scene about the lake horizon, tinted, with flat ripple strokes;
- a flat dark shore bank with grass tufts (cotton grass at the Riffelsee) as the poster foreground.

Clean-up: everything is a label image rendered at 2x (1.5x for wallpapers),
mode-filtered, then every region under ~65 final pixels is merged into its
nearest large neighbour (`despeckle`), and only then coloured and downsampled.

## Run

    cd prototypes/render/terrain
    nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python fuji.py
    nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python matterhorn.py

`app` / `wall` arguments render only the 1280x820 noon+night pair or the
2560x1600 dawn wallpaper. Output: `overnight-runs/summit/nights/2026-12-27/renders/f-terrain/`.
About 40-90 s per peak per resolution, peak memory ~650 MB.

Vertical exaggeration: Fuji 1.3x (the app uses ~1.18x), Matterhorn 1.0x (none).
