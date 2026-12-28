# Looks: pre-rendered scene images in the app (`summit-looks/1`, layered + animated `summit-looks/2`)

`summit-looks/1` (still images, below) keeps working unchanged. A peak folder that also holds a
`layers.json` is played as `summit-looks/2` (layers + moving sprites, see
[the summit-looks/2 section](#summit-looks2-layered-animated-looks) at the end).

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
  in a folder with a manifest. Bundled on this branch (night 2026-12-28, Track M): Terrain (30) and
  Golden Age (40), plus the hidden `demo-motion` (summit-looks/2 demo); Silhouette, Gouache, Contour,
  Screen print and Paper cut stay on their own branches to keep the app small. A manifest with
  `"hidden": true` is left out of Settings.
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
  the hiker, hiker dot at the interpolated point). The climb's progress walks the WHOLE route by its
  real t (visible and hidden stretches alike, `LookRoute.pace`): at 40% the hiker is 40% of the way up
  even when only the top of the route shows. The dashes carry a crisp dark keyline (the same dash
  1 pt wider underneath, 55% ink; no blur) so white dashes read on snow and pale sky. Methods export it as
  `<renders>/<peak>-trail.json`; `import_renders.py` copies it to `<peak>/trail.json`.
- `trail-mask.png` (optional, read with `trail.json`): 1280 x 820, 8-bit grey; white = the trail
  may show, black = hidden (near ground, trees, a foreground drawn over the route). The app walks
  the route in 1 px steps and keeps only the samples on mask >= 128, so the dashes, the walked
  (accent) line and the hiker all obey the same mask pixels (a view-level luminance mask was not
  applied in the app). The hiker is solid where the mask is >= 128 at its point, an accent ring
  (outlined, as Colour Block draws it behind a ridge) where it is under nearer ground inside the
  picture, and not drawn off the picture. Once the hiker has walked a stretch in view and gone out
  of view again, a small outlined marker (white centre, accent ring, dark keyline) stays at the last
  point in view it passed, and the walked line ends there (`LookRoute.lastSeen`); before it has been
  in view at all, the ring/no-marker rule above holds (snapshot env `SUMMIT_HIDDEN_WALKER=ahead`
  marks where it will come into view instead, which is the summit on Half Dome at 40%; `ring` keeps
  the plain Colour Block rule). Without a mask the whole route shows. Exported as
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

Busy ground: an image look's "busy map" = pixels of the quarter-size picture (placed as the view
places it) whose colour jumps by >= 84 (RGB sum) to the next pixel right or below (palm fronds, rock
teeth, roofs, kites, people on a beach; `BackdropTone.busyShare` gives the share under any rect).
By day and at night, when the climb's printed block (readout, trail line, facts, task) sits where that
share is >= 0.10, or where an anchored moving sprite (anything but a `drift` cloud or a `path` flyer:
prayer flags, banners, surf; `BackdropTone.anchoredSprites`) overlaps it, every line keeps its own
placed ink and gets a crisp 1 pt keyline in that ink's opposite (`PrintKeyline` per line, four
radius-0 copies, no blur). The plan ticket (open or closed) reads the same map under its block.
Colour Block never does (no map).
A first try that moved the block to the calmest band made Diamond Head worse (it climbed onto the
palms and towers, contrast 0.57 -> 0.28 of target): water ripples and beach people count as busy too.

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
time so the climb shot's in-game hour is `h`. `SUMMIT_SNAPSHOT_FRAMES=n,fps[,start[,span]]`
(summit-looks/2) writes n PNG frames of the climb screen's scene at clock t = start + i / fps, or
t = start + i * span / n when `span` is given. A clip that loops seamlessly: every motion repeats
after the phase's `loop` (144 s), so either time-lapse one whole loop (`n,fps,0,144`: frame n would
equal frame 0; clouds then cross fast) or, for real-time clips, capture a sub-loop whose length every
NON-drift period divides (demo Fuji: 0.9, 3.6, 4.5, 7.2 and 36 s -> 36 s = `400,11.111,0` at 90 ms
frames) and accept that drifting clouds (72/144 s) move on (they never seam-pop, they just don't
return). `start` begins the clip anywhere. `SUMMIT_NO_PRECOMPOSE=1` draws every still layer per frame (for
timing the pre-compose).

## summit-looks/2: layered, animated looks

Same look folder, same `look.json` (its `format` may say `summit-looks/2`; a v1 manifest is fine;
`"hidden": true` keeps a look out of Settings, reachable only through `SUMMIT_SNAPSHOT_LOOK`).
A peak folder is v2 when it holds `layers.json`; it then wins over the v1 stills for that peak. The
exporter writes the v1 stills too (`hHH.MM.jpg`, 1280x820, the composition at t = 0 without the
route), so the gallery, the UI ink sampling and older builds keep working from the same folder.

Exporter, validator and preview: `tools/looks/layers.py` (run with
`uv run --with pillow --with numpy python`). Its `sprite_draws` and `phase_weights` ARE the spec;
the app mirrors them line by line (tests check both on the same sample values).

```
assets/looks/<look>/<peak>/
  layers.json            # below
  h12.00.jpg  h21.00.jpg # flattened v1 stills (written by the exporter)
  h12.00/                # one folder per phase: back.jpg, <layer>.png, <sprite>.png | <sprite>-NN.png
  h21.00/
```

### Canvas

2560 x 1640 px = the v1 `app-1280x820` frame at @2x (same crop: summit at 0.66, same cover /
bottom-aligned / focusX fit in the app). Every coordinate below is canvas px, origin top-left.

### layers.json (Fuji, noon + night, shortened)

```json
{
 "format": "summit-looks/2", "size": [2560, 1640], "peak": "fuji", "look": "golden-age",
 "route": {"slot": "back", "points": [[1630, 960, 0.0], [1560, 584, 0.5113], [1436, 220, 1.0]]},
 "phases": {
  "h12.00": {
   "loop": 144,
   "layers": [
    {"name": "back", "file": "h12.00/back.jpg", "x": 0, "y": 0, "w": 2560, "h": 1640},
    {"name": "near", "file": "h12.00/near.png", "x": 0, "y": 1312, "w": 2560, "h": 328}
   ],
   "sprites": [
    {"name": "cloud-high", "z": "back", "frames": ["h12.00/cloud-high.png"], "x": -560, "y": 170,
     "w": 487, "h": 122, "motion": {"type": "drift", "vx": 43.333, "period": 72}},
    {"name": "cloud-cap", "z": "back", "frames": ["h12.00/cloud-cap.png"], "x": 1330, "y": 150,
     "w": 280, "h": 77, "motion": {"type": "bob", "ax": 10, "ay": 4, "period": 9}},
    {"name": "flag", "z": "near", "frames": ["h12.00/flag-00.png", "h12.00/flag-01.png", "h12.00/flag-02.png"],
     "x": 300, "y": 1400, "w": 40, "h": 30, "motion": {"type": "frames", "fps": 6, "period": 1.5}}
   ]
  },
  "h21.00": {"loop": 144, "layers": ["..."], "sprites": [
    {"name": "stars", "z": "back", "frames": ["h21.00/stars.png"], "x": 0, "y": 0, "w": 10, "h": 10,
     "motion": {"type": "twinkle", "period": 4.5, "min": 0.2, "max": 1.0,
                "points": [[212.5, 88.0, 0.31], [1880.0, 140.2, 0.77]]}}]}
 }
}
```

- `phases`: keys `hHH.MM` = the in-game hour (dawn `h06.00`, noon `h12.00`, dusk `h18.00`, night
  `h21.00`; noon and night required, any other hour allowed). Each phase is self-contained.
- `layers`: still layers, back to front, names free (sky, far, hero, middle, water, near,
  foreground...). The first is the back layer: full canvas, opaque JPEG (q88, 4:4:4). Every other
  layer is a PNG with alpha, cropped to its alpha bbox, placed at `x, y` with size `w, h`.
- `sprites`: moving items. `z` = the layer it is drawn just above. `frames` = one or more
  equal-size RGBA PNGs (`w`, `h`); `x, y` = top-left at t = 0; `alpha` (optional, default 1).
- Draw order: for each layer in order: the layer, then the route + hiker if `route.slot` is that
  layer, then the sprites whose `z` is that layer (file order: clouds above the slot pass in front of
  the route). Nearer layers then hide the route with no mask.
- `route` (optional, peak-wide, every phase must have a layer named `slot`): `points` =
  `[x, y, t]` in canvas px, t = route progress 0..1 ascending (terrain: from its trail export x 2;
  golden-age: hand-fitted or omitted). The app draws dashes ahead, the accent walked line and the
  hiker there, paced along the route like the v1 `trail.json`. Without `route`, the app still draws a
  route: the peak folder's v1 `trail.json` (+ `trail-mask.png`) when present, else its own projected
  route (cut where the scene hides it, clipped below the noon still's skyline so no dash crosses the
  picture's sky, and with stretches under 96 image px dropped: no route rather than a stub;
  `LookRoute.longRuns`), at the default slot = the layer just before the nearest (last)
  layer (the back layer when a phase has one layer; `layers.py default_route_slot`), masked by the
  layers above that slot.
- `cloudsClearTitle` (optional, top level, default true): every `drift` sprite with `vx` (cloud
  belts) is moved out of the poster title's band (canvas y 120-440; was 330 before cycle 4) when the look loads, just below
  it, or just above when that is the smaller move and fits (`LayeredLook.clearTitleY` = layers.py
  `clear_title_y`); the exporter's flattened stills use the same rule, so the title is fitted to the
  sky the clouds really leave free. `false` keeps the art's own y (clouds then cross the title).
- Playback: the app draws each run of still layers between route/sprite slots
  (`LayeredLook.staticRuns`) once into one image per phase (over the run's bounding box) and draws
  that per frame instead of every layer.
- `loop` (s): every sprite's `period` divides it, so the whole phase repeats seamlessly after
  `loop` seconds. Pick periods so that `loop` is a whole number of 90 ms GIF frames (a multiple of
  0.9 s: 9, 18, 36, 72, 144) for exact GIF loops.

### Motion (t = seconds since the scene appeared; u = frac(t / period + phase), phase default 0)

Every sprite yields draws (frame, x, y, w, h, alpha); positions are floats, the app draws sub-pixel.
If a sprite has n > 1 frames, frame = floor(u_0 * period * fps + 1e-6) mod n with u_0 = frac(t / period)
(`period * fps` must be a whole multiple of n), for any motion type; else frame 0.

| type | keys | draws |
|---|---|---|
| `static` | - | (x, y) |
| `frames` | `fps`, `period` | (x, y), frames cycling: flags, smoke, glints, waterfalls |
| `drift` | `vx`, `vy` (px/s), `period` | p = (x, y) + u * (vx, vy) * period, plus a copy at p - (vx, vy) * period. Span = v * period = frame width + sprite width (+ margin) so the item leaves on one side as its copy enters: cloud belts |
| `bob` | `ax`, `ay` (px), `period`, `phase` | (x, y) + (ax, ay) * sin(2 pi u): summit clouds, boats |
| `breathe` | `amp` (0.03), `anchor` ([0.5, 1] of the sprite), `period`, `phase` | scale k = 1 + amp * sin(2 pi u) about the anchor: size (w k, h k) at anchor - anchor_frac * size: billowing clouds |
| `path` | `points` [[x, y], ...], `period`, `phase` | sprite centre at arc-length fraction u of the polyline: trains, cable cars, birds, boats. Start and end off-screen (or `closed` with first = last) or the item jumps at the seam (validate warns) |
| `twinkle` | `period`, `min` (0.15), `max` (1), `points` [[x, y, phase]] and/or `cells` [[sx, sy, w, h, phase]] | alpha = min + (max - min) * (0.5 - 0.5 cos(2 pi frac(t / period + phase))). `points`: the sprite stamped centred on each point (stars, lamps). `cells`: sub-rects of the sprite drawn in place at (x + sx, y + sy), each with its own phase (windows of a lit town: one mask PNG) |

Phase crossfade (exactly the v1 ring, `ImageLooks.blend`): phases sorted by hour on a 24 h ring; at
in-game hour h (the climb's look hour from the trail clock, **mod 24**) the phase in force a is the last
whose hour is <= h (else the day's last), b the next; span = hours from a to b (wrapping),
f = min(1.5, span / 2), s = clamp((h - (b - f)) / f, 0, 1), w = s^2 (3 - 2 s): a draws at full under b
at opacity w. Both phases play their motion on the same clock t.

With only noon + night, the day holds until 19:30 and becomes night by 21:00 (at 20:00 about a
quarter of the night shows: a faint moon over a slightly dimmed day); night holds until 10:30 and
becomes day by 12:00. Dawn (`h06.00`) and dusk (`h18.00`) phases are optional: export them and the
ring picks them up with no app change (noon -> dusk from 16:30, dusk -> night from 19:30, night ->
dawn from 04:30).

### Budgets

- Size: <= 6 MB per peak per look, all phases and files (validate fails above). Keep sprites
  small; a near layer that spans the width is the biggest PNG (~0.3-0.5 MB).
- Memory on screen: layers and sprite frames are decoded once per phase as CGImages (w x h x 4
  bytes); <= 48 MB decoded per phase (validate fails above; the demo Fuji is 20 MB), and the app
  keeps only the phases with weight > 0 (at most 2, while crossfading) plus nothing else: <= 96 MB.
- Frame rate: the app ticks motion at <= 30 fps (TimelineView), paused when the window is hidden
  or minimised, and draws t = 0 (static) with Reduce Motion.

### Exporter (Python)

```python
from layers import LookExport, validate, preview_gif   # tools/looks/layers.py
ex = LookExport("fuji", "golden-age", "noon")          # or "night", "dawn", "dusk", "h07.30"
ex.add_layer("back", back_rgb, opaque=True)             # full 2560x1640 array or PIL image
ex.add_layer("near", near_rgba)                         # full size; auto-cropped to its alpha bbox
ex.add_sprite("cloud", cloud_rgba, motion={"type": "drift", "x": -560, "y": 170, "vx": 3120 / 72, "period": 72}, z="back")
ex.set_route([[1630, 960], [1436, 220]], slot="back")  # [x, y] (t by arc length) or [x, y, t]
# or ex.set_route_from_trail("<renders>/fuji-trail.json", slot="middle")  # a 1280x820 trail export, x2
ex.write("assets/looks/golden-age/fuji")                # merges with the peak's other phases
print(validate("assets/looks/golden-age/fuji", seam=True))
preview_gif("assets/looks/golden-age/fuji", "fuji.gif", seconds=9, fps=11, phase="h12.00", scale=0.5)
```

- `write` replaces that phase's folder, merges `layers.json`, writes the flattened still and a
  `look.json` if none exists. `set_loop(s)` sets `loop` (default: the smallest common multiple of the
  periods).
- `validate(dir, seam=False)`: schema, files and their sizes, alpha, canvas bounds, z/slot names,
  required phases, budgets, periods dividing `loop`, frame counts, twinkle phases in [0, 1), open
  paths on screen (warning). With `seam=True` it also plays every phase over its whole loop at 1/8
  scale in 90 ms steps and fails if t = loop differs from t = 0 or the last->first step changes
  more pixels than the largest ordinary step.
- `preview_gif` composes exactly the app's draw list (`draw_order` + `sprite_draws`) at `scale`
  (positions rounded to the preview pixel; the route as a plain accent line + hiker at 0.4) with
  90 ms frames (GIF delays are whole centiseconds), and returns per-step changed-pixel counts.
- Demo / self-test: `uv run --with pillow --with numpy python tools/looks/layers.py demo
  assets/looks <gif dir>` splits golden-age Fuji into back + near layers and adds the motion kit's
  pieces (cloud belts, summit plume, birds at noon; stars, town lights, lake glints at night; look
  `demo-motion`, hidden in Settings),
  validates with seams and writes both GIFs.
- `tools/looks/import_renders.py` (v1) re-imports stills only and leaves `layers.json` and phase
  folders alone.
- `layers.py validate-all assets/looks [--seam]` checks every v2 peak folder and names the failing
  file and error per line (exit 1 on any failure); the SummitKit tests run the same checks.

### Motion kit (`tools/looks/motion_kit.py`)

One line each gives a scene life. Every helper returns a list of sprite specs for
`ex.add_sprites(specs, z="<layer>")`; all motion is periodic in the loop (periods are multiples of
0.9 s; pick `loop` 72 or 144) and every pixel is hard-edged (no blur, no glow: alpha only fades whole
dots and dashes).

```python
import motion_kit as mk                                   # tools/looks/motion_kit.py
sky = mk.sky_mask(night_rgb)                              # or your own bool (H, W) sky mask
ex.add_sprites(mk.stars_from_sky(night_rgb, sky, n=80, seed=3, moon=(2100, 220, 84)), z="sky")
ex.add_sprites(mk.windows_twinkle([(452, 1092), (470, 1090)]), z="town")   # YOUR lit windows only
ex.add_sprites(mk.water_glints(night_rgb, lake_mask, seed=5, along=(1830, 2070)), z="water")
ex.add_sprites(mk.bird_flock([(-90, 560), (900, 470), (2680, 430)], n=4, period=36), z="sky")
ex.add_sprites(mk.cloud_drift(mk.poster_cloud(520, 150, light, shade, seed=1), y=170, period=72), z="sky")
ex.add_sprites(mk.summit_plume((1446, 214), length=170), z="hero")
```

| helper | what moves | notes |
|---|---|---|
| `stars_from_sky(rgb, sky_mask, n, seed, moon=(cx, cy, r), margin=10, period=4.5)` | 3 twinkle sprites (hard 1-2 px @2x dots: bright 2 px, dim 2 px, fine 1 px), per-star phase | only on the sky mask eroded by `margin` px, never within 2.2 r of the moon; denser in darker sky; >= 28 px apart |
| `windows_twinkle(points, color, size=4, flicker=0.18, period=3.6)` | a steady static sprite of hard squares + a few (18%) that fade 45-100% | the points must be windows the art drew (a light with no house under it at noon is a fault) |
| `water_glints(rgb, water_mask, seed, along=(x0, x1), frames=3, fps=10/3)` | a 3-frame `frames` sprite (0.9 s) of 2 px tall dashes on irregular fine rows | each dash lies wholly on the mask; with `along`, densest and longest at the column's middle, sparse at its edges (not a ladder); colour = its own water pixel lifted toward `tint` |
| `bird_flock(path_points, n=4, period=36, span=26)` | n birds on `path` with 2 angular wing frames, a loose V, half beating in counter-step | start and end the path off-screen; the flock crosses once per period |
| `cloud_drift(cloud_rgba, y, period, canvas_w=2560, start=0, direction=1)` | one `drift` sprite, span = canvas + sprite width | leaves one side exactly as its copy enters the other: no seam; `poster_cloud(w, h, light, shade, seed)` makes a hard-edged poster cloud. The app's poster title sits top left (about canvas y 120-330, x < 1100) and is placed on the still at t = 0. By default (`cloudsClearTitle`) a drifting cloud overlapping canvas y 120-330 is moved just below/above that band on load |
| `summit_plume(summit, length=150, direction=1, period=7.2, amp=0.06)` | a low wedge of angular snow tongues that breathes about the summit end | `summit` = the tip in canvas px |

The demo Fuji (`layers.py demo`, look `demo-motion`) uses all six; preview GIFs of each are in the
night's `media/m-looks-motion-kit-*.gif`. Self-checks (each helper's promise on a synthetic scene, plus
validate-all on assets/looks): `uv run --with pillow --with numpy python tools/looks/test_motion_kit.py`.
