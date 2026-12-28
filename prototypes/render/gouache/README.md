# g-gouache: storybook gouache illustration

Each mountain is a full-resolution flat illustration built from crisp anti-aliased vector shapes (skia-python) in
stepped, opaque, gouache-like tones: 2-4 flat values per surface, no outlines, no blur, no noise. It keeps the pixel
set's density (small specific things of the place in every depth band), its limited palette per time of day and its
value bands, but with smooth edges instead of a pixel grid. Hero skylines are traced from
`extension/data/mountains/<id>.json` (`ridge_points` in `gouache.py`: Fuji, Matterhorn) or hand-traced from the
reference photo by the summit point and one scale (Everest, Kilimanjaro, Ama Dablam).

- `gouache.py` shared helpers (colours, smooth paths, clipping, ridge tracing, `sky_bands` uneven stepped sky, PNG save).
- `fuji.py`, `matterhorn.py`, `kilimanjaro.py`, `everest.py`, `ama_dablam.py` (peak id `ama-dablam`),
  `table_mountain.py` (peak id `table-mountain`), `half_dome.py` (peak id `half-dome`), `denali.py`, `rainier.py`,
  `aoraki.py` (Lake Matheson; `dusk` = the pink dawn): one scene per
  mountain, three palettes each (`noon`, `night`, `dusk`). Deterministic (seeded).
- `render_all.sh [out_dir]`: noon + night app crops (1280x820) and the dusk wallpaper (2560x1600) per peak.
- `export_look.py <renders dir> <worktree> <peak>...`: writes the app look `assets/looks/g-gouache/` (JPEG q90 +
  `look.json`, format `summit-looks/1`, name "Storybook").

Run one image: `nice uv run --with skia-python --with numpy python fuji.py noon out.png 1280 820`.
Each image renders in under 0.5 s and uses well under 300 MB.
