# golden-age: hand-composed vector travel posters

Each mountain is drawn as an SVG written from Python, in the manner of the Swiss and French golden-age
travel posters (Emil Cardinaux's 1908 *Zermatt* Matterhorn, Roger Broders' PLM posters): a few large flat
colour masses, smooth gradients only in the sky and water, the peak cut into two or three big lit and shaded
facets, a strong diagonal foreground frame, and room for a title. No text is drawn.

- `poster.py` – shared library: SVG builder (gradients, clip paths), Douglas-Peucker simplification of the true
  401-sample ridge from `extension/data/mountains/<id>.json`, lake mirroring, stars, and the rasteriser
  (skia-python's SVG renderer at 2x, Lanczos downsample).
- `fuji.py` – Mt. Fuji from Oishi Park, Lake Kawaguchi: three-facet cone with a frayed snow cap, flank cumulus,
  far shore with hotels, mirror lake, susuki grass, a stone lantern and an autumn Japanese maple (no evergreens).
  Noon, night (moon, stars, lit windows and lantern), dusk wallpaper (alpenglow from the west).
- `matterhorn.py` – the Matterhorn from the Riffelsee: lit east face with a lattice of snow ledges, blue north face,
  hooked summit block, banner cloud, the dark Riffelhorn crag as the diagonal frame, Gornergrat train, cotton grass.
  Noon, night (moonlit north face, lit Hornli hut and train windows), dawn wallpaper (alpenglow on the east face).
- `contact_sheet.py` – 320x205 thumbnails and full-res crops for the finish checklist.
- `kilimanjaro.py` – Kibo from Moshi: level crater crest, glacier tongues, one continuous cloud belt, Moshi roofs,
  red laterite road, umbrella thorns and banana leaves. Noon, night, dawn wallpaper.
- `everest.py` – Everest from Kala Patthar: Nuptse and the West Shoulder as white faceted walls (generic `facets()`
  helper), the black summit pyramid with the Yellow Band and plume, a cloud sea in the Khumbu, the cairn and
  prayer-flag strings. Noon, night, dusk wallpaper.

Run (deterministic, ~1-3 s per image, well under 1 GB):

    nice uv run --with numpy --with pillow --with skia-python python fuji.py
    nice uv run --with numpy --with pillow --with skia-python python matterhorn.py

Outputs go to `/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-golden-age/`
(`<peak>-h12.00-app.png`, `<peak>-h21.00-app.png` at 1280x820, `wallpaper/<peak>.png` at 2560x1600).
cairosvg is not usable here (no system libcairo), so skia-python is the rasteriser.
