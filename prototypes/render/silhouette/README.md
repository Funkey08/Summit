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

Run (deterministic, ~20-40 s per image, < 400 MB):

    nice uv run --with numpy --with pillow python render.py fuji matterhorn

Output: `~/overnight-runs/summit/nights/2026-12-27/renders/f-silhouette/` -
`<peak>-h12.00-app.png`, `<peak>-h21.00-app.png` (1280x820, 3x supersampled) and
`wallpaper/<peak>.png` (2560x1600, 2x supersampled, dusk palette).
