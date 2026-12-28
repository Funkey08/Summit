# Summit detailed-pixel set: STYLE.md

The style sheet for every mountain in the Track B pixel set. Base: the board Fuji (night/2026-12-26/b-dir-board),
enriched with the craft direction (irregular cloud cells, eaves, snow fingers, hue-shifted ramps). The reference
mountain is `fuji.py`; the shared code is `pixlib/`; start a new peak from `_template.py`. Binding rules come from
the craft guide (`references/_pixel/notes.md` section 0) and the user's taste lines in the night brief.

## 1. Grid and scale
- Native canvas **320 x 205** art pixels, exported at **exactly x4** nearest-neighbour = 1280x820 (the app crop).
  Every 4x4 block is one colour (`pixlib.check_png` -> `nonuniform_blocks == 0`).
- No sub-pixel anything: positions are whole art pixels, motion moves whole pixels, no rotation, no scaling.
- Framing: the summit is the focal point, at about 50-66 % of the width (`Mountain(id, summit_frac=...)`; the
  board Fuji is centred because the cone is symmetric and the photo is). The upper-left or upper-right
  quarter (rows 0-70, 120 columns) stays calm for a title: flat sky bands only, no cloud, no orb, no birds.
- Ridges come from `extension/data/mountains/<id>.json` (`Mountain.ridges`, far -> near, resampled to 320
  columns); correct them against the photos, never invent a profile.

## 2. Palette
- **One indexed palette per time of day, 32-48 entries** (`Palette(spec)` merges to <= 48), a frame uses
  32-48 of them, **0 off-palette pixels**, no alpha, no anti-aliasing, no blending at draw time.
- Colours are **named ramps**, light -> dark, **3-5 steps, hue-shifted**: lights lean warm (toward yellow),
  shadows lean cool (toward blue) and a bit more saturated (`ramp_from(mid)` builds one). Never a ramp that only
  changes value.
- Usual ramps: sky 6-7, cloud 4, snow 4, rock 4, forest/scrub 4, far hills 4 (+2-3 muted seasonal), roof 2,
  wall 3-4, water 7, bank 5, plus single accents: sun, glint, win, lamp, hiker, star, star2, bird, trail.
  Accents are protected from merging (`palette.PROTECT`). Keep planes that must read apart in `keep_apart`
  (e.g. `{'rock', 'forest'}`).
- **Time of day = palette keyframes**, same keys and ramp lengths: `noon` and `night` always; dawn/dusk start
  from `blend_spec(noon, night, t, tint='#ff9a5a', tint_amt=...)` and are then hand-tuned. Only add an
  hour when the real climb has a famous dawn/dusk (e.g. goraiko, alpenglow).

## 3. Sky and title area
- `paint_sky(P, img, bottom, calm=70)`: flat bands, darkest at the top, palest at the horizon. Band edges
  undulate gently (no ruled lines). **No dither above row 70** (the title area). Below it, a 4-row ordered
  (Bayer) seam where two bands meet: the only dither in a sky.
- New scenes pass **`clamp=True`** (cycle 3): a band bound that lands at ~68-74 otherwise puts its seam dither
  (plus the band wave) into the title rows (Half Dome had 41 isolated px at rows 68-70). With clamp, rows above
  `calm` always get the hard band edge. Default False only so existing stills stay byte-identical.
- Sun and moon: a **crisp flat disc** (moon a crescent), 4-6 px radius. **No halo, no glow, no dithered ring.**
- Stars (night only): 1 px, two tones (`star`, `star2`), twinkle on whole-loop harmonics, never over land or
  cloud, sparser near the horizon.

## 4. Outline rule
- **No black outlines anywhere.** Shapes are separated by value and hue (a lit rim row on a ridge, a shaded
  underside on a cloud, a darker end wall on a house). The only "lines" are real things one pixel wide
  (masts, posts, trunks, prayer-flag strings), always drawn in a ramp colour of their own surface.
- No hairlines of a single different colour along long edges (no pale ruled waterline, no rim on every crown).

## 5. Value bands (depth)
- Far is light and low-contrast, near is dark and high-contrast. Each distance band uses its own ramp:
  sky > far haze ranges > hero mountain > far hills/shore > mid ground > foreground bank.
- The hero mountain carries the most contrast and the only pure white (snow at the lit rim).
- `paint_band()` draws a far band: lit crest row, body, darker foot; dither only inside the band body, never on
  the crest edge.
- **Lit crest rows on far forest contours are allowed** (decided, cycle 2): a 1-row lit edge counts as the band's
  lit crest row, not as a hairline, when (a) it is a step of the band's own ramp (never a foreign pale colour),
  (b) it is broken: it lights only the sun-facing runs of the contour (gaps where the crest turns away or trees
  break it), and (c) at most one lit row per band. A continuous 1-row rim along a whole contour, or a rim on
  every crown, is still a hairline.

## 6. The hero mountain
- `paint_hero(P, img, mask, M, bottom, zones, light=...)`: zones top-down, e.g. snow / rock / forest with the
  real elevations from the notes (snow line by the climb's season). Light `'left'`/`'right'` gives a lit and a
  shaded face; `'back'` (sun behind the peak) gives lit ribs and shaded gullies without a hard split.
- **Snow cap on every snowy peak**; its lower edge frays into **fingers down the gullies**, broken along their
  length, of varied length; fingers never reach the forest. The summit dome is one calm white.
- Rock colour, snow pattern and vegetation by altitude come from the reference photos and notes.

## 7. Clouds
- `cloud_sprite()`: **hard-edged cumulus of irregular cells** (each cell its own lump: lit top-left rim, body,
  shaded underside), flat base, 3-4 tones, no dither, no outline. Never dash-pattern rows, never the same
  sprite twice in one frame.
- Clouds sit at their **real altitude**: valley/orographic puffs on the flanks below the summit, fair-weather
  cumulus higher; the summit stays clear unless the photos say otherwise. Draw order: back clouds behind the
  hero, flank clouds in front of it.
- In loops, clouds **never sway**. Either they stand still (orographic flank clouds do), or a cloud belt with a
  tileable pattern of period p drifts exactly p px per loop (`belt_offset(fi, nf, p)`). One-way drift of single
  cumulus cannot repeat in 4-8 s: leave that to the live engine and say so in the peak note.
- **Banner and cap clouds** (Matterhorn's banner, Table Mountain's tablecloth, a lenticular cap) are attached to
  the summit and may **puff in place**: lobes grow and shrink, the trailing end frays and re-forms, as whole-pixel
  steps periodic in the loop (one or two whole cycles); the cloud's root never leaves the summit and the whole
  cloud never slides back and forth. A banner may reach into the title corner because it is attached to the
  peak; keep at least ~60 % of the title rows calm.
- **Sea of cloud / cloud belt** (`cloud_belt()`): flat-topped fill with irregular cumulus heaps on top (a back
  row and a lower front row, each with a lit cap), rolling in place (heaps breathe, a low swell runs along the
  top, whole cycles per loop), rounded gaps where the photos show what is behind. Never one striped band.
- **A broken belt of separate masses** (`cloud_masses(P, seed, x0, x1, base, gaps)` + `paint_masses(img,
  masses, t)`, lifted from Kilimanjaro, cycle 3): when the photos show separate cumulus masses of very different
  size sitting on a forest (Kilimanjaro, Kenya, Aoraki's west coast) rather than a flat sea, use this instead of
  `cloud_belt`: a back row of cell-sprite masses overlapping by ~half, a lower front row of small masses on their
  feet, `gaps` where the forest shows, optional loose `scraps` drawn after the land in front. Each mass rises
  and sinks 1 px on its own phase (one cycle per loop): no drift, no sway, no boil. Scraps must be large enough
  to read as cloud (>= 12x4 px) and sit in front of something; a lone 6-px puff reads as a stray.

## 8. Water
- `make_lut()` maps every palette colour to its reflection inside the palette (no alpha).
- `paint_lake()`: a **whole-pixel mirror at full height** about the waterline (a distant snow cap reflects below
  the frame: that is correct), a row shimmer that grows with distance from the shore, **calm first ~9 rows** so
  the shore's reflection reads, then sparse irregular ripple dashes drifting exactly their 64 px period per loop.
- **The waterline is broken** (`waterline()`): short calm sky-lit runs, the shore's own dark reflection
  elsewhere, jetties with posts, inlets. Never one pale ruled line across the frame.
- **Glitter path by colour cycling** (`Glitter`): fixed glint cells under the sun/moon, each cycling glint ->
  light water -> off with its own phase, widening toward the viewer. No dithered sparkle field.
- Night: broken vertical light streaks under every lit window and lamp (`light_streaks`).
- Reflections of finely textured rock (a snow lattice, lit/dark speckle) are calm: `make_lut(..., flatten={'rock':
  2, 'snow': 3})` merges neighbouring steps before the mapping, so the mirror shows one tone per group.
- **Mirror candidates** (cycle 3): `make_lut` snaps each reflection to the nearest candidate colour, so a pale
  non-water ramp (snags, meadow, sand, lichen) among the candidates can win over snow and a white peak mirrors
  as beige blotches (Rainier). Pass only water/snow/ice/rock/forest/hill/sky/cloud ramps (`MIRROR_RAMPS`), or
  `cand=[indices]` explicitly, or `pale_guard=150` (drops candidates brighter than luma 150 unless they belong to
  water/snow/ice/sky/cloud/far). Then look at the mirror at full size.
- **Glassy ponds** (Denali's Reflection Pond, Rainier's Reflection Lake on a still morning): `paint_lake(...,
  ripples=False)` draws no ripple dashes at all (add `shimmer=0` for a perfectly still mirror); draw your own
  sparse ripples on top if the scene wants a few, never use a huge `calm` as a switch.
- **Near bank in front of the reflection** (`paint_lake(..., mirror_rows=...)`): when a tall near bank stands
  between the lake and the far land, a plain mirror shows mostly the bank. Give `mirror_rows` (a list of
  `H - wy` source rows, or a function y -> source row; < 0 = open water) so that after a 2-3 row bank edge the
  lake mirrors the rows above the far land's foot. Such a lake exports as an ordinary stage (no `reflect` item).
- **Open, windy sea** (bays, oceans: Table Mountain, Diamond Head, Victoria Peak): no mirror. `paint_sea()`:
  value bands from a dark horizon to a light shore, blinking streaks and whitecaps, rolling breakers that build
  far out and die into the wash (one spacing per loop), foam lace on the shore.

## 9. Trees, houses, people: scale per distance
- One metre scale per distance band: houses, trees, boats and towers at one distance agree with each other.
  Compute px = metres / distance x (pxPerDegY / 57.3) / 4 for native pixels; at 1.5 km a 7 m house is
  ~2-3 px of wall + 1-2 px roof, a 4-8 storey hotel 5-10 px.
- Trees by **species** (`tree(..., species)`): broadleaf, conifer, palm, acacia, bare. Never green everywhere:
  seasonal colours from the notes, muted with distance. Respect bans (no evergreens around Lake Kawaguchi).
  `'acacia'` is the umbrella thorn: forked trunk, flat crown of 1-3 slabs (by height), 1.6-2x as wide as tall,
  dark underside; give it a 4-step crown ramp.
- Houses (`house()`): walls with a shaded end wall, **a 1 px eave overhanging both sides**, a hip, gable or flat
  roof, a door/window. Hotels get window rows. **No plain boxes.**
- Towns are **grown** (`grow_town()` / Fuji's far shore): lanes first, then trees behind each tier, then houses
  in clusters of 2-5 on 2-3 stepped tiers, denser toward the town centre, thinning to lone roofs. Never rows
  of identical icons, never specks: the smallest far house is 3 px wide with an eave and a roof row.
- People: 1-2 px (hiker 2 px tall in an accent colour). Boats: hull 5-8 px at mid distance.
- Everything stands on something: houses on a lane or the shore row, trees on their ground, boats on the
  water with a dark hull row and a shadow row.

## 10. Night rules
- A night is **designed**, not a darkened day: its own keyframe palette (navy sky, moonlit snow kept the
  brightest land value), a crescent moon or a starfield, **lit windows where people live** (60-80 % of
  windows), street lamps along roads, light streaks in water, **headlamps on the trail if the real climb is at
  night** (Kilimanjaro, Fuji in season, Everest summit push).
- Birds at night become pale moonlit silhouettes or are left out.
- **Night values (cycle 4, binding)**: the land must never sink into one black mass. Keep **>= 3
  distinguishable value steps** in the land at night: far ridges lightest (moonlit haze, a step below the
  night sky's horizon band), middle ground one step darker, near ground darkest but still not pure black
  (L* >= 6 on most of it), and **moonlit rims on the hero** (a 1-2 px lit crest/flank on the moon side, snow
  kept the brightest land value). Darken a day by moving each band down the ramp, never by mapping
  everything to the two darkest entries.
  Measure: `night_values(png)` (pixlib.check; the CLI prints it for every `-h21` file) finds the skyline and
  reports `steps` (value clusters of >= 3 % of the land, >= 3 required), `spread` (L* p90-p10, >= 12),
  `far_L` > `near_L` (far lighter than near; a lit town or lake at the bottom may flip it: say so),
  `black_share` (land with L* < 12; above ~0.5 the land reads as one black mass: lift the middle ground).
  Pass `y1=<waterline>` to leave a lake out of the count. Record the numbers in the peak note.

## 11. Motion and loops
- At most **12 fps**, whole-pixel steps. Loops are **4-8 s** (Fuji: 6.5 s, 72 frames of 90 ms).
- **GIF timing**: GIF stores delays in whole centiseconds, so 12 fps (83.3 ms) is written as 80 ms = 12.5 fps,
  over the cap. Use `save_gif(..., frame_ms=90)` (11.1 fps, the default) or 100 (10 fps); `save_gif` raises on
  any delay that is not whole centiseconds (`fps=12` included). Frame counts: 90 ms x 48-88, 100 ms x 40-80;
  make nf a multiple of every frame-based cycle in the scene (`(fi // 6) % 4` needs nf % 24 == 0).
- Every motion is periodic in the loop: phases are `2 pi fi / nf` harmonics, seeded variation is
  `seed + (fi // k) % (nf // k)`, ripples drift their pattern period, birds cross once and are off-screen at the
  seam (`draw_birds`, 3 flap frames: up, level, down, level).
- Allowed motion: water ripples and glitter, grass/reed sway, a 1 px leaf sway, a boat bob, birds, twinkling
  stars, a blinking headlamp, prayer-flag flutter, banner/cap clouds puffing in place, a cloud belt or sea of
  cloud rolling in place, breakers rolling in. Not allowed: swaying clouds, moving mountains, anything sub-pixel.
- **Seam rule**: `seam_diff` (frame `nf` vs frame 0) is 0 by construction whenever frame() wraps `fi % nf`, so
  it proves little. The real test is **`seam_step(frames)`: the last->first step (changed pixels from frame
  nf-1 to frame 0) must be no bigger than the largest ordinary step** (and should sit near the median). Record
  `seam`, `max` and `median` in the peak note. Typical pops: `int(t*K) % m` with K not a multiple of m,
  thresholds that all cross at t=0, a cycle whose length does not divide nf.

## 12. Finish checklist (check at full size, 1280x820)
1. Silhouette matches the photos (name the photo).
2. Snow, rock colour, vegetation match the photos and the climb's season.
3. One focal point (the summit), calm title area, far light / near dark.
4. 32-48 colours per frame, 0 off-palette, 0 non-uniform 4x4 blocks (`pixlib.check_png`).
5. Nothing floats, drawing order right, one scale per distance.
6. No speckle, no stamped repeats, no dither on edges or small objects, no hairlines, no single-pixel holes.
   Measure: `python -m pixlib.check <png>` prints `isolated` (art pixels unlike all 4 neighbours) overall and
   in the title rows; the title area should hold only stars/birds. `despeckle(layer, mask)` cleans noise-driven
   shading (paint_hero does it by default); never despeckle a layer holding stars, windows or lamps.
   **Hairlines** (cycle 3): the same CLI prints `hairlines()`: `v_runs` = 1-px-wide vertical runs >= 6 px
   (combed flutes, 1-px trunks, snags, scratch ribs) and `h_runs` = 1-row horizontal runs >= 6 px (ruled rims,
   cirrus streaks, ruled waterlines). Aim: v_runs near 0 apart from deliberate poles/masts (Everest 64 -> 3);
   compare h_runs before/after a change and name every long one that is deliberate (a broken lit crest row,
   a flag string). `hairlines(native_array, region=(x0, y0, x1, y1))` measures one area. `v_strict`/`h_strict`
   count only lines lying on ONE surface (both neighbours the same colour): sticks, scratches, streaks; these
   should be ~0. The loose counts also include 1-px lit/shade stripes between two surfaces (a 3-px trunk's lit
   edge), which are fine on small objects.
   Fixes: quantize per-column noise to 2 px (`floor(x / 2)`), trunks >= 2 px wide when taller than 6 px, snow
   ribs as 2-3 px wedges, cirrus as 2-row lenses with a broken lower edge. Radial gullies converge to 1-px
   vertical lines under a summit: `widen_hairlines(layer, mask)` makes every strict vertical run 2 px (Fuji
   strict 16 -> 6; never on layers with poles, masts or flag strings).
   `hairlines(png_or_native, coords=True)` (CLI `python -m pixlib.check --runs <png>`) also lists every run as
   `(x, y0, len)` (vertical) / `(x0, y, len)` (horizontal) in native coordinates (x4 = app coordinates).
   **Deliberate 1-3 px features (huts, refuges, stations, windows, lamps, poles, people) are drawn in a pass
   AFTER the last `despeckle()`** of every layer they sit on; a later full-layer despeckle erases them (Teide's
   refuge vanished). Confirm them with a native pixel dump after the final render.
7. A designed night (moon/stars, lit windows, headlamps if the climb is at night).
8. Consistent with this sheet: grid, outline rule, sky, clouds, water.
Ask "could this pass for AI-generated copy-paste?" and fix until the answer is no.

## 12a. Shared helpers for recurring features (pixlib.extras)
- **Prayer flags** (`flag_string(img, P, a, b, sag, flags)`): a sagging string between two anchors you draw
  (pole, cairn, roof, rock); 1x2 px flags every 2 px in the five colours, every third fluttering 1 px. Strings
  at different angles and heights; never a string lying along the ground, never a loose end.
  Near strings (a crest 5-20 m from the camera): `size=2` (2x2 flags every 3 px, poses hanging / blown flat
  2x1 / edge-on 1x2). Several strings at once: `prayer_flags(img, P, strings, t=fi/nf)` (pixlib.features):
  catenary sag, optional poles, the five colours in order (blue white red green yellow), flutter as a wave
  along each string with whole cycles per loop.
- **Hero spires from photo points** (`hero_from_points(pts, rough)`): read the summit, shoulders, notches and
  frame-edge ends off a reference photo scaled to the frame; the ridge goes straight between them with crisp
  whole-pixel roughness that fades to 0 at each measured point. `hero_flutes(img, mask, summit, lit, shade,
  only=snow)` adds fall-line flutes/ribs from the summit (Ama Dablam, Matterhorn, Machapuchare), lit side + shade
  side, widening downhill, despeckled.
- **Cloud banks** (`cloud_bank(P, seed, w, h, gaps)`): a long belt (Kilimanjaro's forest cloud, valley fog)
  built from cell cumulus of varied height with real breaks, never one scalloped strip.
- **Stone fields** (`stone_field(img, P, y0, y1)`): boulders growing toward the viewer, varied shapes from
  round to blocky, lit top-left; paint the gravel ground first. Never a tiled pavement of equal polygons.
- **Ground and wall texture** (cycle 3): `vnoise2(seed)(x, y)` is a real 2-D value noise (scalars or arrays).
  Use it for tussock, bog, gravel, lichen and moorland patches, never `n(x) + n(y)` from two 1-D noises (plaid
  bands) or `n(x/a + y*b)` (diagonal streaks). Threshold it into 2-3 flat tones; stretch x by 2-3 so patches
  lie flat in depth; despeckle the result (never over deliberate 1-px features).
- **Scenes with a fixed named palette** (matterhorn.py, aoraki.py): wrap it once in `NamedPalette(I, cols,
  ramps={...})` (pixlib.palette) instead of a per-scene `_PA` class; families like `sky0..sky4`, `cl0..cl3`
  become ramps by stem automatically. Every pixlib helper (paint_sky, cloud_sprite, make_lut with flatten,
  paint_lake, despeckle) then works on the scene's own palette; a 4-step water ramp is fine. A scene-local
  mirror table is also acceptable if it stays inside the palette.
- **Forest masks and edges** (cycle 4, pixlib.forest): threshold noise into stands, then
  `drop_small(mask, min_px)` (4-connected components under min_px removed; ~30 px for stands) so no green
  crumbs scatter over rock like camouflage (half-dome.py). The top of a conifer band is
  `conifer_edge(img, x0, x1, base, ink, seed, height=(3, 7), width=3, group=(3, 7), gap=(2, 7), lit=None)`:
  spires in groups with bare gaps between them, every tree its own height, lower toward a group's ends, 1-px
  tips of at most 2 rows; it returns the ragged top row per column. Never a regular zigzag of equal teeth.
  Far bands: width 3, height 2-5; near bands: width 5, height 5-11, `fill` rows to close the band.
- **A near bank's own reflection** (cycle 4): `bank_reflection(img, bank_top, wy, ink, rows=9)` paints the
  band of water just above a near bank's top edge in the bank's dark reflection (ragged, never above the
  waterline), so a high cloud or the moon never mirrors right at the near shore (aoraki.py).

## 13. How to start a new mountain
1. Read `references/<id>/notes.md`, look at every photo; read `extension/data/mountains/<id>.json`
   (`view`, `projection`, `layers`, `summit`, `water`, `trail`) and the block look's render
   `renders/base/<id>-h12.00-app.png`.
2. `cp prototypes/pixel/set/_template.py prototypes/pixel/set/<id>.py`; set `PEAK`, the zones (snow line,
   treeline by season), the light side, the ramps (start from the template's alpine noon/night spec and
   hue-shift toward the photos' rock and vegetation colours).
3. Run `nice uv run --with pillow --with numpy python prototypes/pixel/set/<id>.py --out <dir> [--loop]`; it
   writes the noon and night stills (app + native), stats.json and, with `--loop`, the GIF(s).
4. Look at the stills at full size, compare the silhouette with the photos, fix, repeat; then fill the
   checklist in the peak note.
Requests for pixlib or this sheet go to the style keeper (slot 1) via your handoff file; never edit them.

## 14. Export to the app (summit-pixel-layers/1)
The app plays a mountain from a layer folder `assets/pixel/<peak>/` (spec: `docs/pixel-layers.md` on branch
night/2026-12-27/b-app-pixel). `pixlib.export` writes it by recording your own `frame()`; a script opts in with
a few lines:
```python
from pixlib import mark, export_scene          # mark() is a no-op unless the exporter is recording
    def frame(self, fi):
        img = self.sky.copy();          mark('sky', img)      # stage boundaries, back to front,
        ...stars / clouds...;           mark('clouds', img)   # same names in the same order every frame
        stamp(img, self.hero);          mark('hero', img)
        ...far shore, town...;          mark('far', img)
        paint_lake(...)                 # marks the mirror itself (a `reflect` item: lut + row shifts)
        ...waterline posts, ripples;    mark('water-detail', img)
        ...foreground...;               mark('foreground', img)
        return img
# main(): --export DIR [--check]
export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night'}, DIR, NF, FRAME_MS, check=a.check)
# extra sets: export_scene(..., {'noon': 'noon', 'night': 'night', 'dawn': 'dawn'}, ...,
#             phases={'dawn': 'dawn', 'goldenAM': 'dawn'})   # overrides merged over the default phase table
```
A stage whose pixels are the same in every loop frame becomes a static layer; any other becomes a sprite sheet
(distinct frames once, a track per frame). `--check` recomposes every loop frame from the written files and
must print 0 differing pixels per set. Index 255 stays free (palettes hold <= 48). Each time of day is its own
set (noon and night draw different things). Fuji: `python prototypes/pixel/set/fuji.py --out DIR --export
assets/pixel/fuji-set --check` -> noon 0, night 0, dawn 0 differing pixels, 276 KB; the Swift player
(`summit-scene-snap --layers assets/pixel/fuji-set`) gives the same noon and night stills, 0 px different.
Builders: export to `assets/pixel/<peak>-set/` on your branch only when the lead asks; marks never change a
still.
