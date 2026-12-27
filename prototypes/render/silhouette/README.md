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
    SIL_ONLY=h12 ...render.py        # only the jobs whose file name contains h12 (or h21, wallpaper)

Per-peak keys added in cycle 3: `near_haze`/`near_depth` (value steps between the bands in front of the
peak), `snow_calm=(ry, rx, min_cells)` (merges a busy snow web into calm shapes), `peak_like=(i,)` (a nearer
snow range drawn with darker rock so the peak behind separates), `wall_zoom`/`wall_y_shift` (wallpaper framing),
and `acacia_bank(..., canopy=(y, houses))` draws a town as three rows of tree crowns with houses standing on them.

Cycle 4 keys: bands.py `snow.slope_sc` (m) decides snow on the slope and curvature smoothed over that distance
(Everest 400 m, Ama Dablam 300 m; per-pixel slope gave a camouflage pattern) with `curv_clip` rescaling the
curvature; render.py `shade_max_layer` (bands nearer than it get no shade: flat calm hills), `squash={layer:
(k, base_y)}` (lowers a near wall toward a base line, Matterhorn's Riffelhorn), and `canopy=(y, houses, size)`.

Cycle 6 keys (composition + designed night): `valley_mist=(before_layer, y_top, y_bot, k)` (smooth valley haze
over the lower frame, drawn before the near layers), `lights_front=(x_a, x_b, y, n, r)` (warm lights with a soft
glow after the foreground), `ridge_cap={layer: y}`, `belt_flat_foot` (cloud belt without the ruled shadow band),
`win_r`/`win_n` (window size/count). The near hills are pressed into a thin low band with `squash` + `reveal`
(reveal takes the highest of all hiding ridges). One shared night palette in `PAL["night"]`.

Cycle 7 keys: `snow_depth={layer: px}` (keep a layer's snow within ~px under its own ridge: a ridge mantle, no
cut-out snowfields), `shoulders=[(pts, tone, haze)]` (drawn lower shoulders inside the peak layer), `belt_masses`
entries `(x, w[, foot_drop])`, `no_mirror` (open water without a mirror), `cones=[(layer, x, slope, lift)]`
(sharpen a summit the 30 m data rounds off), `city=(x_a, x_b, y, tower_x_a, tower_x_b, n)` (pale shore ribbon).

Evening cycle 1 (2026-12-27-eve): `culture.py` (motif shapes: pagoda, Japanese house, chalet, chapel, conifer,
round tree, acacia, giraffe, rondavel, chorten, yak, stone lodge, train, boat; `View` places them in fractions of
the OUTPUT view so zoom/crop never moves them out of frame; `mound` draws a framing bank) and `culture_specs.py`
(one function per peak returning back-to-front layers). render.py attaches them as `cfg["culture"]`; scene.py draws
them after the foreground. Noon sky warmed to a cream horizon, dusk to rose/orange.

Output: `~/overnight-runs/summit/nights/2026-12-27-eve/renders/f-silhouette/` -
`<peak>-h12.00-app.png`, `<peak>-h21.00-app.png` (1280x820, 3x supersampled) and
`wallpaper/<peak>.png` (2560x1600, 2x supersampled, dusk palette).
