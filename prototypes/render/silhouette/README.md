# Silhouette method (Track F, night 2026-12-27)

Layered-silhouette travel-poster wallpapers in the manner of Olly Moss's Firewatch key art and
macOS/Alto-style dynamic wallpapers: flat depth layers, each one colour with a gentle vertical
gradient that steps in value with distance (aerial perspective), a hero peak split into one lit and
one shadow facet with a flat snow cap, a dithered sky gradient, a mirrored lake and a few crisp
details (grass tufts, birds, stars, moon path, lit windows on the far shore at night).

Every ridge is real geography: the layers are the 401-sample ridgelines in
`extension/data/mountains/<id>.json` (ray-cast offline from the elevation tiles).

- `silhouette.py` - canvas (supersampled float RGB in 1600x900 frame units), polygon/ellipse
  coverage masks via Pillow, box downsample, 4x4 ordered dither (no banding).
- `scene.py` - colour scripts (noon / night / dusk) and the generic layered scene.
- `render.py` - per-peak configs (snow, facet slope, moon, windows, foreground) and the entry point.

- `bands.py` - (cycle 2) ray-casts 9-11 distance bands from the cached elevation tiles with the app's
  own projection (tools/mountains: dem, scene.raycast), and for every band's visible ground stores the
  ground normal and a snow flag per screen pixel. Snow = altitude line lowered in gullies (concave
  ground) and raised on ribs, never on rock steeper than `slope_max`. Cached in
  `~/.hermes/cache/scratch/summit-night/F-silhouette/<id>-bands.{json,npz}` (~35 s, ~830 MB peak).
  Peaks with `dem_bands=True` in render.py use these layers; light/shade facets come from the normals
  and a per-peak sun direction (Hörnli ridge on the Matterhorn, real gullies on Fuji), islands smaller
  than `min_cells` are dropped (needs scipy).

Run (deterministic, ~10-50 s per image):

    nice uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python bands.py fuji matterhorn
    nice uv run --with numpy --with pillow --with scipy python render.py fuji matterhorn
    SIL_OUT=/some/dir ...render.py   # render somewhere else (scratch) first

Output: `~/overnight-runs/summit/nights/2026-12-27/renders/f-silhouette/` -
`<peak>-h12.00-app.png`, `<peak>-h21.00-app.png` (1280x820, 3x supersampled) and
`wallpaper/<peak>.png` (2560x1600, 2x supersampled, dusk palette).
