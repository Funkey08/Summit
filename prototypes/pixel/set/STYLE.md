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

## 9. Trees, houses, people: scale per distance
- One metre scale per distance band: houses, trees, boats and towers at one distance agree with each other.
  Compute px = metres / distance x (pxPerDegY / 57.3) / 4 for native pixels; at 1.5 km a 7 m house is
  ~2-3 px of wall + 1-2 px roof, a 4-8 storey hotel 5-10 px.
- Trees by **species** (`tree(..., species)`): broadleaf, conifer, palm, acacia, bare. Never green everywhere:
  seasonal colours from the notes, muted with distance. Respect bans (no evergreens around Lake Kawaguchi).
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

## 11. Motion and loops
- At most **12 fps**, whole-pixel steps. Loops are **4-8 s** (Fuji: 8 s, 96 frames).
- Every motion is periodic in the loop: phases are `2 pi fi / nf` harmonics, seeded variation is
  `seed + (fi // k) % (nf // k)`, ripples drift their pattern period, birds cross once and are off-screen at the
  seam (`draw_birds`, 3 flap frames: up, level, down, level).
- Allowed motion: water ripples and glitter, grass/reed sway, a 1 px leaf sway, a boat bob, birds, twinkling
  stars, a blinking headlamp, a cloud belt per section 7. Not allowed: swaying clouds, moving mountains,
  anything sub-pixel.
- **Seam check**: render frame `nf` and compare with frame 0 (`seam_diff`): must be 0 pixels.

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
7. A designed night (moon/stars, lit windows, headlamps if the climb is at night).
8. Consistent with this sheet: grid, outline rule, sky, clouds, water.
Ask "could this pass for AI-generated copy-paste?" and fix until the answer is no.

## 12a. Shared helpers for recurring features (pixlib.extras)
- **Prayer flags** (`flag_string(img, P, a, b, sag, flags)`): a sagging string between two anchors you draw
  (pole, cairn, roof, rock); 1x2 px flags every 2 px in the five colours, every third fluttering 1 px. Strings
  at different angles and heights; never a string lying along the ground, never a loose end.
- **Cloud banks** (`cloud_bank(P, seed, w, h, gaps)`): a long belt (Kilimanjaro's forest cloud, valley fog)
  built from cell cumulus of varied height with real breaks, never one scalloped strip.
- **Stone fields** (`stone_field(img, P, y0, y1)`): boulders growing toward the viewer, varied shapes from
  round to blocky, lit top-left; paint the gravel ground first. Never a tiled pavement of equal polygons.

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
