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
- sky: 3-4 flat bands of UNEQUAL height measured from the lowest open skyline up (narrow at the
  horizon, the top band wide and flat for a title); night adds ~90 small stars and a moon placed by
  composition (`moon_xy`), with a broken moon path on lake water;
- dawn/dusk light: only ground above a threshold is lit, and the threshold follows the ground
  (geographic noise + east-facing ribs stay lit lower), so the alpenglow edge is not a ruler line;
- `flat_tone` gives calm materials (Fuji's forest skirt) one ink per haze step; `rock_above` keeps a
  wind-swept summit pyramid dark (Everest); `refl_k` squeezes the lake mirror so a thin strip of
  water still reflects the peak (poster licence, Fuji);
- summit lift: `Scene` applies the same Gaussian summit Lift as `tools/mountains/build.py` (Everest +119 m);
- lake: a mirrored copy of the scene about the lake horizon, tinted, with flat ripple strokes (the
  per-column shore colour is median-smoothed along x so it cannot streak);
- a flat dark shore bank with grass tufts (cotton grass at the Riffelsee) as the poster foreground;
- lake framing (`squash` + `refl_fit`, Fuji): the foothill bands between the cone's foot and the far
  shore are squeezed and the freed rows become lake; the mirror is fitted so the water from the shore
  to the bank shows the whole cone (poster licence);
- designed nights (`moon_light`): the light comes from the moon's side of the frame (about 80 degrees off
  the view axis at the frame edge), so the moon-side faces are lit; `lights` draws small warm windows in
  irregular clusters (auto-placed on gentle low ground, or hand-placed `groups`; `after` draws them over
  the foreground), e.g. Fujikawaguchiko's shore, Riffelalp, Moshi's villages, Tengboche; Everest has a lit tent;
- `ribs` (Everest noon/night): snow above the line, rock on steep walls and on convex ribs from DEM
  curvature. At 30 m resolution the ribs still come out as rounded patches (open fault).

Clean-up: everything is a label image rendered at 2x (1.5x for wallpapers),
mode-filtered, then every region under ~65 final pixels is merged into its
nearest large neighbour (`despeckle`), and only then coloured and downsampled.

## Run

    cd prototypes/render/terrain
    nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python fuji.py
    nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python matterhorn.py
    # same for kilimanjaro.py, everest.py, ama_dablam.py

`app` / `wall` arguments render only the 1280x820 noon+night pair or the
2560x1600 dawn/dusk wallpaper. Output: `overnight-runs/summit/nights/2026-12-27/renders/f-terrain/`.
About 10-45 s per peak for all three images with a warm DEM cache, peak memory ~650 MB.

Vertical exaggeration: Fuji 1.3x (the app uses ~1.18x), Matterhorn 1.0x (none).
