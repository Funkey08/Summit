# Looks: pre-rendered scene images in the app (`summit-looks/1`)

A **look** is an art style the app can draw the scene in (Settings > Look). Colour Block (the
SummitPosterTheme renderer) is built in and the default; Pixel has its own layer format
(docs/pixel-layers.md). Every other look is a folder of finished still images, one set per peak,
rendered offline by a method (terrain, golden-age, silhouette, ...) and shipped in the bundle.
Adding a look or a peak is adding files: no Swift.

## Folder layout

```
assets/looks/
  <look>/                      # look id: lowercase, [a-z0-9-] (terrain, golden-age, silhouette, ...)
    look.json                  # manifest (below)
    <peak>/                    # catalog peak id (fuji, matterhorn, kilimanjaro, everest, ...)
      h12.00.jpg               # noon   (required)
      h21.00.jpg               # night  (required)
      h06.00.jpg               # dawn   (optional)
      h18.00.jpg               # dusk   (optional)
      trail-mask.png           # optional: where the trail may show (see Trail)
```

The bundle carries `assets/looks` as the folder resource `looks`. A peak folder with fewer than
the two required phases is ignored (the peak stays Colour Block).

### Manifest `look.json`

```json
{
  "format": "summit-looks/1",
  "id": "terrain",
  "name": "Terrain",
  "frame": "app-1280x820",
  "projection": true,
  "order": 30
}
```

- `id` = the folder name; `name` = the Settings label (plain words, no code names).
- `frame`: which frame the images are in (below). Tonight only `app-1280x820` exists.
- `projection`: `true` when the images are drawn with the app's scene projection (ray-cast from
  the scene's viewpoint with the same azimuth, fov and pxPerDeg as the mountain data), so the
  route's frame points land on the drawn mountain: the app then draws the trail and the hiker
  over the image. `false` for hand-composed images (golden-age): no trail is drawn (or a
  hand-fitted one, see Trail).
- `order`: sort key in the Settings picker (Colour Block 0, Pixel 10, then by order).
- A look appears in Settings when its manifest parses; Track G can add a direction by dropping
  in a folder with a manifest. Bundled tonight: Terrain (30), Golden-age (40), Silhouette (50),
  Gouache (60), Contour (70), Screen print (80), Paper cut (90); the Track G looks are
  `projection: false` (no route unless their method exports a `trail.json`).
- Switching the look crossfades the old picture into the new one (0.42 s, off with Reduce Motion).

## Image frame and crop

`frame: "app-1280x820"` (the only frame in `summit-looks/1`) is exactly what
`render.sh` / the method builders write as `<peak>-hHH.MM-app.png`:

- 1280 x 820 px, sRGB, no alpha, no lettering.
- It shows the scene frame's (1600 x 900 frame units) viewport for a 1280 x 820 view with the
  summit at 0.66 across: `SceneBuilder.viewport(for: 1280x820, summit:, focusX: 0.66)`, i.e.
  frame rect `x = clamp(summit.x - 0.66 * 1404.88, 0, 1600 - 1404.88)`, `y = 0`,
  `w = 1404.88`, `h = 900`. One frame unit = 1280 / 1404.88 = 0.9111 image px.
- So for a look with `projection: true`, a trail point at frame (fx, fy) sits at image
  ((fx - x) * 0.9111, fy * 0.9111).

How the app fits it to any window: the image is drawn aspect-fill (cover) in the view,
bottom-aligned (the ground is never cut; spare sky is cropped at the top), and across it keeps
the summit at the screen's `focusX` (0.64 climb, 0.66 Expedition, 0.7 summit) where the image is
wider than the view, clamped to the image's edges. The trail is drawn through the same transform.

A future frame `"frame-1600x900@2x"` (the whole 3200 x 1800 schema frame) would let the app crop
any aspect without running out of image; method builders that can render it should also keep
writing the 1280 x 820 crop so the gallery and the app stay comparable.

## Phases (time of day)

File names give the in-game hour they were rendered for: `hHH.MM.<ext>` (same tag as the render
file names). Required: `h12.00` (noon) and `h21.00` (night). Optional: `h06.00` (dawn),
`h18.00` (dusk), or any other hour.

The app takes the climb's in-game hour `h` (trail clock + set-off shift, mod 24) and treats the
phases as a ring on the 24-hour clock. Each image "holds" from its own hour until 1.5 h before
the next phase's hour; in that last 1.5 h it crossfades linearly into the next. With only noon
and night: noon holds 12:00-19:30, crossfades to night 19:30-21:00, night holds 21:00-10:30
(next day), crossfades to noon 10:30-12:00. A change of peak or look also crossfades
(0.42 s, as Colour Block). A dawn image at 06:00 would hold 06:00-10:30 instead.

Night here means the designed night (moon or stars, lit windows): renders at 21:00.

## Trail

- `trail.json` (optional, any look; read in v1): the route as the METHOD projected it,
  `{"format": "summit-trail/1", "points": [[x, y, t], ...]}` in 1280 x 820 image px, t = route
  progress 0...1 (sorted by t on load). When present it wins over the projection path: the app
  draws it through the same cover transform as the image (dashed ahead, accent walked line up to
  the climb's progress, hiker dot at the interpolated point). Methods export it as
  `<renders>/<peak>-trail.json`; `import_renders.py` copies it to `<peak>/trail.json`.
- `trail-mask.png` (optional, read with `trail.json`): 1280 x 820, 8-bit grey; white = the trail
  may show, black = hidden (near ground, trees, a foreground drawn over the route). The app walks
  the route in 1 px steps and keeps only the samples on mask >= 128, so the dashes, the walked
  (accent) line and the hiker all obey the same mask pixels (a view-level luminance mask was not
  applied in the app); the hiker is drawn only where the mask is
  >= 128 at its point (never half-cut). Without a mask the whole route shows. Exported as
  `<renders>/<peak>-trail-mask.png`, imported to `<peak>/trail-mask.png`.
- `projection: true` without `trail.json`: the app draws the route from the mountain data's trail
  points through the image transform above (the Colour Block visible runs; no mask).
- `projection: false` without `trail.json`: no trail, the hiker is not drawn (the UI's progress
  readout still shows the climb).

## UI ink and title tone

The UI's ink choice (dark print vs cream) and its contrast/edge checks sample the look's own
image (the phase in force, at quarter size, placed like the view) instead of the Colour Block
render. Title keep-outs come from the picture too: its skyline per column (first colour jump from
the sky that lasts 3+ rows: land, clouds, moon) replaces the scene's ridge line wherever the
picture shows land (the picture covers the window; the scene's own ridges squeezed titles). A soft jump (colour
distance under 72) that more than a quarter of the columns share within +-3 rows is a painted sky
band (gouache, paper-cut stepped skies), not land, and the search goes on below it. At night the
picture's moon is the largest round, compact blob of bright pixels in the upper half (lit snow is
wide and ragged, stars are a pixel or two); the Colour Block moon, sun and clouds are not used for
image looks.

A route from the app projection (no `trail.json`) is clipped below the picture's own skyline
(lasting jump over 8+ quarter-size rows), so it never crosses the picture's sky.

## File format and size budget

- JPEG, quality 88-90, 4:4:4 chroma (no subsampling: flat poster colours bleed at 4:2:0),
  progressive off. A 1280 x 820 poster image is ~150-350 KB. A look whose images are flat
  colour may instead ship palettized PNG (<= 256 colours) if smaller: the app accepts `.jpg`
  and `.png` for every phase (jpg wins if both exist).
- Budget: under ~60 MB for all looks together tonight (about 3 looks x 20 peaks x 2 phases x
  300 KB = 36 MB). `tools/looks/import_renders.py` reports the total.

## Importing renders

```
python3 tools/looks/import_renders.py <renders dir> <look> [--name "Golden-age"] [--no-projection]
```

reads `<renders dir>/<peak>-hHH.MM-app.png` (exactly 1280 x 820; others are skipped with a
note), writes `assets/looks/<look>/<peak>/hHH.MM.jpg` and `look.json`, copies
`<peak>-trail.json` / `<peak>-trail-mask.png` when the method exported them, and prints the per-look
size and which peaks carry a trail. Re-running replaces the look's images (re-import after the method builders re-render).
Run `app/generate.sh` only when adding the `looks` resource the first time.

## Snapshots

`SUMMIT_SNAPSHOT_LOOK=<look id>` (`colourblock`, `pixel`, `terrain`, `golden-age`/`goldenage`,
`silhouette`, or any manifest id) renders every `--snapshot` shot in that look;
`SUMMIT_SNAPSHOT_PEAK=<id>` picks the plan peak; `SUMMIT_SNAPSHOT_HOUR=<h>` shifts the set-off
time so the climb shot's in-game hour is `h`.
