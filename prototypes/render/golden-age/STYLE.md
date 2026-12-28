# Golden-age set: STYLE.md

The style sheet for every mountain in the Track G golden-age set (Swiss and French railway posters, 1900-1939:
Cardinaux, Broders, Matter, the PLM and SBB posters). It is the pixel set's STYLE.md translated to a vector poster:
the same method (one sheet, one library, one reference mountain, one template, measured grain), different medium.
The shared code is `galib.py` (on top of `poster.py`); start a new mountain from `_template.py`; measure with
`check.py` and `balance.py`. The reference mountain is `mont_blanc.py` (section 15).

Rules marked **(measured)** are checked by `check.py`/`balance.py`; numbers come from measuring last evening's 19
images (`$NIGHT/tracks/G/check-baseline-eve.json`), so every rule is achievable: most of the 19 already meet it.

## 1. Frame, outputs and scale
- Design frame **1600 units wide**; app view 1600x1025 -> **1280x820** (x0.8) and **@2x 2560x1640 (always)**;
  wallpaper view 1600x1000 -> 2560x1600. `galib.render_set(build, peak, hours=("noon", "night"), wall_mode=...)`
  writes `<peak>-hHH.MM-app.png`, `<peak>-hHH.MM-app@2x.png` and `wallpaper/<peak>.png`. Noon h12.00 and night
  h21.00 required; dawn h06.00 / dusk h18.00 only where the real climb has a famous one. Always `export GA_OUT`.
- In code, 1 app px = 1.25 design units (`galib.APX`). All grain numbers below are app px at 1280x820; at @2x they
  double. Rendering: skia at 2x, Lanczos down (crisp, anti-aliased). No blur filters, ever.
- The summit is the focal point at **55-70 % of the width**; the mountain is the hero, never small (bring the
  foreground up and nearer, or scale the ridge about its summit by one factor in x and y; never stretch y alone).
- Skyline: data ridge (`extension/data/mountains/<id>.json`) corrected against the viewpoint photo; where they
  disagree, hand-trace the skyline from the photo (ref px mapped by the summit + one scale).
- No lettering, no flag emojis, no logos. Clean rectangular flags in flat colours.

## 2. Inks (palette) and time of day
- **Named ramps per time of day** (`galib.palette(tod, **overrides)`): every colour is a step of a named ramp,
  light -> dark, 3-4 steps, **hue-shifted** (lights warm toward yellow, shadows cool toward blue and a bit more
  saturated: `galib.ramp_from(mid)` builds one). Never a ramp that only changes value.
- Base ramps (same keys and lengths in noon, dawn, dusk, night, so a scene draws once with `P[...]`): sky (4
  gradient stops), cloud, snow, ice, rock, granite, far, hill, conifer, broadleaf, palm, meadow, earth, sand, water,
  wall, stone, wood, roof, slate, thatch, tin; accents win, lamp, glow, glint, sun, moon, star, hiker, trail,
  flag_*, smoke, bird. A scene overrides only the ramps its photos need (rock colour, vegetation, roofs).
- **Noon**: clear blue sky, white snow, warm lit planes, cool blue-violet shade planes.
  **Dawn**: indigo -> rose -> apricot sky, snow peach on the lit side, shade violet.
  **Dusk**: dawn warmed toward orange, sun on the other side (`light="right"` by default).
  **Night**: its own moonlit palette (navy -> violet sky, snow pale lavender = brightest land value), never a
  darkened day (section 11).
- **Ink budget (measured)**: a frame shows **16-26 flat inks at noon** (measured 12-25, median 19) and
  **6-20 at night, counted in 32-level bins** (dark moonlit inks merge in 16-level bins; measured 5-27, median 12 on
  the 27 nights of 04:20; nights below 6 read as one dark mass); a sky or water gradient counts as one
  ink. Accents (windows, flags, flowers, hiker) are inks too and count. More than 26 at noon = a busy, un-poster
  look; fewer than 15 = a flat, unfinished look (Aoraki 12, Mount Kenya 14, Half Dome 14, Kinabalu 15).
- Alpha: only for the moon halo and lamp glows (STEPPED crisp rings, `galib.glow`; never a radial-gradient glow:
  the user banned blur and soft glows in scenery), glints/streaks and the mirror tint. Never translucent shade overlays
  on land (draw the shade plane as its own opaque ink).

## 3. Sky and title area
- **Smooth gradients only in the sky and in water** (`galib.sky`); everything else is flat inks.
- Sun: a crisp flat disc, no halo. Moon: a flat disc or crescent with ONE faint halo of 3 stepped crisp rings
  (`galib.moon` -> `galib.glow`); a soft radial-gradient glow (`svg.rgrad` around a moon, lamp, window or fire) is a
  soft glow and is NOT allowed: replace `svg.circle(x, y, R, svg.rgrad([(0, c, a), (1, c, 0)], ...))` by
  `galib.glow(svg, x, y, R, c, a)`.
- Stars (night): small dots and a few four-point sparkles (`galib.night_sky`), sparser toward the horizon, never
  over land, marked as `stars`.
- **Title area = upper-left 40 % x 35 %** (`galib.title_box`): sky gradient only, no cloud, no peak, no birds,
  no sparkle stars. **(measured)** edge density there <= **0.010** at noon (measured median 0.0009) and <= 0.015 at
  night (stars). Breakers now: **Mont Blanc noon 0.023** (the Aiguilles comb), Aoraki 0.010, Denali 0.011,
  Toubkal 0.010; nights: Toubkal 0.021, Whitney 0.018, Denali 0.018, Kinabalu 0.015.
- **Calm foot** (bottom 12 %, middle 70 % of the width, under the app's plan line): one calm band. **(measured)**
  edge density <= **0.06** (median 0.017). Breakers: **Matterhorn 0.135, Fuji 0.111** (noon), Matterhorn night
  0.109, Table Mountain 0.081.

## 4. Outline and edge rule
- **No outlines.** Shapes separate by value and hue (lit plane against shade plane, lit crest against sky).
- No hairlines: no 1-px pale rim along a ridge, no ruled waterline, no single-ink stroke under 2 px along a long
  edge. Thin real things (masts, poles, flag strings, trunks) are >= 2 px at 1280 and drawn in their own ramp.
  **(measured)** strict hairlines (`check.py` `hairlines`: 1-px vertical runs >= 6 px, horizontal >= 12 px): 0-3
  (all 19 measured 0-3).
- Edges are crisp curves or straight cuts; ragged edges come from shapes (tongues, crowns, stones), never from noise.

## 5. Value bands by depth
- Far light and low-contrast, near dark and high-contrast; **the hero carries the most contrast and the only
  pure white** (lit snow, `P['snow'][0]`). Bands top to bottom: sky > far ranges (`far`) > hero > middle ground
  (`hill`, stands) > near ground (darkest ramps, step 2-3).
- Row bands used by the measures (app frame): **sky 0-30 %, far 30-50 %, mid 50-72 %, near 72-100 %.**
- Each band has its own ramp steps; two bands never share one ink across their touching edge.

## 6. Grain of detail (the fixed minimum sizes; measured)
| item | 1280x820 | @2x 2560x1640 | design units |
|---|---|---|---|
| smallest land shape (facet, stone, crown, roof plane, snow tongue) | **5 px** side | 10 px | 6.25 (`GRAIN_D`) |
| smallest accent (window dash, lamp, star, flag stripe, head, flower) | **2 px** | 4 px | 2.5 (`ACCENT_D`) |
| smallest gap between two shapes of one ink | **3 px** | 6 px | 3.75 (`GAP_D`) |
| snow/cloud lobe width | >= 12 px | 24 px | 15 |
| rock between snow tongues | >= 24 px | 48 px | 30 |
| a far house (wall + roof) | >= 6 px wide | 12 px | 7.5 |
| a person (poster scale, bigger than true allowed) | 12-30 px tall | 24-60 px | 15-38 |
- **What each depth band may carry**:
  - sky band: the sun or moon, 0-3 cloud masses or one belt, 2-5 birds, stars. Nothing in the title box.
  - far band: **silhouettes only** (ranges, far forest as a ragged edge, a far town as one roof cluster mass).
  - middle band: **clusters and stands** (forest stands with lit/shade sides and gullies, villages as clusters of
    2-5 houses, field patches, one train or road).
  - near band: **individual things** (single trees by species, people, animals, stones, flowers, a hut, a flag).
- **Small shapes (measured)**: `check.py` counts 4-24 px connected shapes per band. Set median at noon: **91**
  (range 8-283); keep each mountain within **+-35 % of the set median (60-125)**, the sky band under 20 and the far
  band under 30 (silhouettes). Busy now: **Matterhorn 283, Toubkal 253, Mont Blanc 201, Fuji 197, Robson 178**;
  sparse: **Aoraki 8**, Ama Dablam 54, Whitney 55, Mount Kenya 56.
- **Specks (measured)**: 1-3 px flecks inside another ink; median 594 at noon, keep **<= 800** (anti-alias residue
  makes a few hundred unavoidable). Breakers: **Matterhorn 2054, Fuji 1276**, Mont Blanc 956, Half Dome 955,
  Toubkal 954, Teide 871, K2 870.
- **Edge density (measured)**: share of pixels at a colour step > 24; set median at noon **0.027**; keep within
  **0.018-0.036**. Sparse: **Aoraki 0.016**, Mount Kenya 0.019; busy: **Toubkal 0.038, Rainier 0.038, Table
  Mountain 0.038**, Fuji 0.036, Matterhorn 0.036.

## 7. The detail budget per scene
- **One hero landmark** besides the mountain (a church, gompa, chorten, torii, hut, station, lighthouse).
- **2-4 settlement clusters**, or none if the place is wild (Denali, K2, Vinson: then a camp or a hut as the human
  sign). Never a row of house icons along a line.
- **3-6 kinds of life**: trees by species, people, animals, boats, trains, flags, smoke, birds, flowers.
- **8-14 motif kinds** per scene in total (measured by `balance.py`'s motif proxy). Detail evenly across the scene:
  no corner much busier than the rest (balance.py's per-band numbers).

## 8. Clouds
- One outline per cloud, no visible circles (`galib.cloud`, `poster.cloud_mass`): a lit mass over a shaded underside
  that bulges unevenly, ends tapering into the base. Never the same cloud twice in a frame (new seed each).
- Clouds at their real altitude: belts and flank clouds below the summit; the summit stays clear unless the photos
  say otherwise. A belt runs edge to edge with its ends off-frame and its body filled down behind the next nearer
  land (`galib.belt(..., fill_to=...)`); never a lens lying across a forest slope, never a mist veil under a belt.
- Banner/cap clouds stay attached to the summit and may reach into the title box only as far as ~40 % of it.
- Every cloud is marked (`clouds` group) so it can drift in the app.

## 9. Water
- Water is a smooth vertical gradient (`galib.lake`) with a mirror of what is really above it (`mirror_from` a
  `svg.mark()` taken before the things to mirror; before the sky to mirror the sky). A partial mirror is fine.
- The waterline is broken (`galib.waterline`): short calm runs at varied heights, never one ruled line.
- Glints: sparse thin lens dashes under the sun or moon, denser and smaller far, longer near (`galib.glints`,
  marked `glints`). Never rows of bars (a ladder), never a long tapering column. **Moon on water**:
  `galib.moon_glitter` (c3) only — 12-20 thin flat dashes in a narrow cone, many gaps, no body (audit c2: Diamond
  Head and Grouse moon columns read as a stray pillar); `poster.moon_path` and tapering columns are retired.
- Night: one broken vertical light streak under each lit window or lamp near water (`galib.streaks`).
- Open sea (bays): no mirror; value bands dark horizon -> lighter shore, a few whitecaps, a foam line of shapes.

## 10. Land: forests, rock, snow, meadows
- **Forests by species** (`galib.species`/`tree`, `forest_band`): each place registers its own species (spruce,
  fir, larch, cedar/sugi, oak, maple, birch, palm, acacia, poplar...). Every tree and stand has a **lit side and a
  shade side** from the scene's sun. Stands have ragged spire tops in groups with gaps, darker crownless gullies
  narrow at the top and widening to a blunt foot, clearings; **never a flat green slab or camouflage blobs**.
  Far: the stand's ragged top only. Middle: stands. Near: single trees with trunks >= 2 px.
- **Rock** (`galib.rock_face`, `ledges`, `scree_apron`, `boulder`): faces cut into lit and shaded facets
  hand-traced from the photo, anchored at the skyline with feet hidden in the next layer; ledges/strata where the
  photo shows them, uneven gaps, tapering ends; scree as one pale apron per gully (never cones); near stones as
  slab/block/lump with a lit top facet. **Never noise speckle**, never fangs or flat-topped pillars.
- **Cliffs, crags, pillars and walls are a FEW BIG FACETS OF UNEQUAL WIDTH** (`galib.cliff_face`, c3): 3-7 facets
  per wall, no two neighbours within 20 % of each other's width, boundaries leaning diagonally (never vertical
  rules), tops broken by a notch step, diagonal bedding ledges crossing 1-2 facets. **Never equal parallel strips**
  (organ pipes, combed valley walls, a crag drawn as a striped log or palisade), never radial stripes fanning from a
  summit (Ararat/Cotopaxi/Diamond Head): shade a cone with 2-4 broad spur faces instead. Measured: check.py
  `stripes` (periodic column-edge profile; flag > 0.35). Forests the same: stands of unequal width, never a comb.
- **Snow: calm caps** (`galib.snow_cap`, or `galib.snow_edge` for the calmest edge): a mantle hung from the
  skyline, its lower edge in BROAD lobes (`snow_edge`: cosine lobes 70-160 units wide, depth <= 0.22 x width,
  smooth joins) or blunt trapezoid tongues with >= 24 px of rock between, by the climb's season. Shade planes run
  spur by spur from the skyline; **no pointed icicles, no teeth, no drips, no dark slashes, no scary spikes**
  (audit c2: Ararat and Grouse snow edges read as icicle teeth); a summit dome is one calm white.
- **No stamps** (c3): every kit item drawn more than twice in a frame varies by its own seed (`galib.vary(seed)`:
  size 0.85-1.15, lean, lobe count); tussocks via `galib.tussock(..., seed, culture=puna|alpine|tropic|heath)`,
  never one starburst copied (Aconcagua and Carstensz shared one); `quadruped` varies length/height/grazing head
  by position, `building(seed=...)` varies width/height/pitch. Measured: check.py `repeats` (identical shapes;
  flag a group of >= 5).
- Meadows: flat bands with a path and flower dots (accents) where the photos show them.

## 11. Settlements and buildings (`galib.settlement`, `building`, `CULTURES`)
- **Grown on tiers**: lanes and fields first, trees behind each tier, houses in clusters of 2-5 on 2-3 stepped
  tiers, denser toward the centre, thinning to lone roofs; one tree in front at most. **One scale per tier**
  (house width by distance: px/m ~ 0.07 x (ground y - plain horizon)); a town is never smaller than the houses
  beside it; buildings consistent with each other (living things and props may be bigger than true).
- **Buildings in the poster's language**: the same lit/shade planes and inks as the land; lit from the scene's sun
  (front plane lit, side plane in the shade ink of the same ramp); **real roof forms with eaves** overhanging both
  sides; openings as dashes (dark by day, warm when lit at night). Never generic blocky boxes.
- Culture kits (`galib.CULTURES`, add your own with `culture_kit`): alpine_chalet / alpine_wood (gable, deep eaves,
  balcony as two lines of light: `balcony`), andean_adobe (earth walls, tin shed roof), nepali_stone /
  nepali_slate (flat or low slate roofs, `gompa`, `chorten`), japanese / korean (curved roofs, `pagoda`),
  british_stone (steep slate gable), hawaiian (hip tin), tropical_stilt (thatch hip), homestead (NZ/Australian:
  hip tin, wide verandah eaves), caucasus (stone, red roof; `church(..., "armenian")`), middle_east (flat earth),
  balinese (pyramid thatch, `meru`), sri_lankan (hip tile, `stupa`), antarctic_hut (red walls, tin gable),
  mediterranean, african_tin, rondavel, nordic. Landmarks: `church` (alpine, armenian, british, andean), `gompa`,
  `chorten`, `stupa`, `pagoda`, `meru`.

## 12. People, animals, props, motion marks
- People (`person`), animals (`quadruped`: yak, cow, sheep, llama, goat/ibex, horse), birds (`birds`), flags
  (`flag`, `prayer_flags`), smoke (`smoke`), trains (`train`), boats (`boat`), lamps (`lamp`), headlamps
  (`headlamps`). Bigger than true is allowed (they give the image life); buildings stay consistent.
- **Motion marks**: every moving element is drawn inside `with galib.mark(svg, name, group):` with group one of
  clouds, glints, smoke, flags, birds, trains, boats, lights, stars, people, animals, water. Marks never nest and
  never change the still. `galib.split_layers(svg_text)` -> (static svg, {name: (group, svg)}) and
  `render_set(..., layers=True)` writes them to `<out>/layers/<peak>/<hour>/` for Track M's layered format.
- Motion design: drifting cloud belts, water glints, smoke, flags, birds, trains or cable cars, boats, twinkling
  stars and windows. Not allowed: moving mountains, swaying land.
- **App export (summit-looks/2)**: `export_looks.py <scene> [--gif $NIGHT/media]` (GA_OUT set) writes
  `assets/looks/golden-age/<peak>/` (back = static picture, one sprite per mark with the motion of its group, the
  route from `<peak>-trail.json`, a `near` layer only where the trail mask hides the route; phases noon + night +
  dawn/dusk where rendered; loop 7.2 s), validates with seams and writes the noon/night loop GIFs. A sprite keeps
  only the pixels the full picture shows (occluded parts are cut), so motions stay small (bob/twinkle/breathe);
  marks must hold ONLY the moving thing (no ground under a train, no house under its lit windows), and the static
  picture must look finished without them. Override per mark with `MOTION = {name: {...}}` in the scene.

## 13. Night (designed, never a darkened day)
- Own palette (`palette("night")`), the moon on the side the facets are lit from (or the shading turns into long
  wedges), stars outside the title box.
- **Lights are crisp, never haloed** (c3): a window is a flat warm dash, a lamp/tent/headlamp a flat dot or shape;
  `galib.glow` now prints ONE tight flat disc for small lights and nothing for big radii (a flat disc that size
  reads as a pasted circle); the moon carries one tight crisp halo disc (`galib.moon`); no radial gradients, no
  stacked rings, no floodlit haze over buildings (audit c2 found soft halos on most nights). check.py `<scene>.py`
  lints `.rgrad(`.
- **Moonlit snow is the brightest land value**; **>= 3 land value steps** (far ranges lightest, middle a step
  darker, near darkest but not black); moonlit rims on the hero.
- **Lit windows where people live: 60-80 %** (`galib.WINDOW_LIT_SHARE` = 0.7, `settlement`/`house` do it), lamps
  along lanes, streaks on water under lights, **headlamps on the route where the real climb is at night**
  (Kilimanjaro, Fuji, Everest, Mount Kenya, Whitney, Elbrus, Rainier, Mont Blanc's Goûter route).
- Birds at night: left out or pale.

## 14a. Measuring (check.py, balance.py)
- `nice uv run --with numpy --with pillow --with scipy python check.py $GA_OUT/<peak>-h*-app*.png [--json f]`:
  inks (16-level bins of flat pixels, gradients merged), small shapes (4-24 px) and specks (1-3 px) per band,
  strict hairlines, title/foot edge density, night land values (`steps` >= 3, `black_share` <= 0.5) and an
  `ink_list` (mean colour, px, centre) to find minor inks to merge. Flags print at the end of each line.
  Limits: day inks 15-26 (16-level bins), night 6-20 (32-level bins); small shapes <= 125; specks <= 800; hairlines <= 3; title <= 0.010 day /
  0.015 night; foot <= 0.06. @2x and wallpaper images are measured after halving; their small-shape and speck
  limits are x1.15 (halving residue).
- c3: `stripes` (flag > 0.35: equal parallel strips found as a periodic column-edge profile; prayer flags and fences
  also score, so look at the `where` window; radial/diagonal stripes are NOT caught, judge them by eye) and
  `repeats` (flag a group of >= 5 identical non-rectangular shapes = stamps). Set scan 05:34:
  tracks/G/stripes-repeats-c3.json.
- `python balance.py [renders dir]` (~1-5 min): every finished mountain vs the set median (+-35 %) on edge density
  per band, small shapes per band, inks and a motif proxy; writes `$NIGHT/tracks/G/balance-auto.json` and the
  contact sheets `$NIGHT/media/golden-age-sheet-noon.png` / `-night.png`. First run (03:45, 27 mountains): noon
  median edge 0.032, small 99, inks 19, motifs 110. Busy: grouse-mountain +0.93, matterhorn +0.84, arthurs-seat
  +0.74, cotopaxi +0.74, diamond-head +0.64, toubkal +0.64, aconcagua +0.49, fuji +0.42; sparse: aoraki -0.75,
  mount-kenya -0.52. Night land steps < 3: aoraki (1, black 0.74), grouse-mountain (2), robson (2).
- Detail grain by depth (`detail.py`, style-agnostic, any PNG; ~3 s per image):
  `nice uv run --with numpy --with pillow --with scipy python detail.py imgs... --json out [--foot Y | --foots f.json]
  [--split 0.4] [--masks DIR] [--debug DIR]`. Bands: sky (flood from the top), hero (summit inks + the falling
  skyline; foot auto, override with --foot / --foots {"<path part>": Y}), far (land above the foot, not hero),
  middle (foot .. +40 % of the rest), near (the rest); night images borrow the noon sibling's bands. Per band:
  shapes per 10k px, median shape px, edge density, local tones (inks per 24 px tile), straight-edge share
  (`blockiness`: axis-aligned runs >= 16 px), experimental flat-primitive count/share (catches planted boxes and
  lollipop trees on before/after pairs of one scene; pixel flowers count too, so it does not rank styles); plus
  near/hero and middle/hero ratios. `--geometry REF.png` measures variants of one frame on REF's bands.
  Always open `--debug` overlays once (hero red, far yellow, middle green, near blue) and pass --foot when the
  auto foot is wrong (golden-age fuji: 490). Before numbers (noon means, 4 focus peaks): last night's golden-age
  near 6.2 shapes/10k, tones 1.5, straight 0.28 vs pixel set 17.7, 2.3, 0.22; hero 3.0 vs 15.4
  (`$NIGHT/tracks/G/detail-before.md`). Target: near and middle at least the pixel set's grain, straight share
  not above the hero's + 0.1.
- `crops.py IMG --out PREFIX [--hero]` writes 2x crops of the middle and near ground (from the @2x sibling when
  present) with 1280-frame ticks every 100 px; `crops.py pair BEFORE AFTER --out PREFIX` crops the same boxes from
  both, stacked and labelled Before / After (boxes from BEFORE's bands; --x/--w/--foot fix them by hand).

## 14. Finish checklist (each image at full size and in crops)
1. Silhouette matches the viewpoint photo (name it). 2. Snow by season, rock colour, vegetation by altitude match the
photos. 3. Summit at 55-70 %, calm title box, calm foot, far light / near dark. 4. `check.py` numbers in range
(inks, small shapes, specks, hairlines, title/foot calm), `balance.py` within +-35 % of the set median.
5. Nothing floats, drawing order right, one scale per tier. 6. The country is obvious at a glance (buildings,
landmark, flag, animals, plants of the place). 7. A designed night. 8. Every moving element marked.
Ask "could this pass for AI copy-paste?" and fix until the answer is no.

## 15. The reference mountain: Mont Blanc
`mont_blanc.py` is rebuilt on galib to this sheet. Chosen because it was the only one of last evening's 19 that a
reviewer said **reads the country at a glance** (the chalet refuge, the tricolour, the Savoyard church, the ibex),
and its view (granite needles, a broad snow dome, a forest wall, a valley town, a near slope and a lake) exercises
every part of the kit: rock, snow, forest, settlement, people, animals, water, night lights, motion marks.
Its eve faults fixed in the rebuild: the Aiguilles comb in the title box (title edge 0.023), the snow dome cut into
ruled parallel stripes, the town as a strip of icons along one line, the lake as a ruled band.
Fuji (clean, iconic, but its foot breaks the calm-foot rule at 0.111) and the Matterhorn (strong silhouette but the
busiest image of the set: 283 small shapes, 2054 specks) were the alternatives.

## 16. How to start a new mountain
1. Read `references/<id>/notes.md`, every photo, `references/_culture/notes.md` for its country, and the data json.
2. `cp _template.py <id>.py`; work through its steps (viewpoint/ridge from data corrected to photo, snow by season,
   vegetation by altitude, culture, palettes, night, motion marks).
3. Render (`export GA_OUT=...`), run `check.py` on every image and `balance.py` on the set, look at crops at full
   size against the photos, fix, repeat. Commit after every green render.
Requests for galib or this sheet go to the style keeper (slot 1) via your handoff; add helpers in your own scene
file until they are merged into galib (galib names are only added, never renamed).

## 17. Pitfalls found while building the reference (keep adding)
- Sample data ridges with `galib.ridge_fn` (interpolated). A rounded index gives a staircase; two polylines started
  at different x (rock body vs snow cap) then disagree and the rock peeks through as a dotted rim on the skyline.
- Small-shape overruns are sub-grain slivers: forest lit-flank triangles, far-house gable walls and side-roof rises,
  a lit slab top inset by 2 units. `check.py` + a red overlay of its small components finds them; galib now draws
  far houses (< 3 GRAIN wide) without those planes and forest lit faces as half-spires.
- A narrow lit wedge laid inside a big shade face reads as a pasted stripe; a needle's flank shade that stops
  mid-face with a flat end reads as a pennant; run it to the foot narrowing into a gully instead.
- Free-standing night lamps on open ground read as stray glows: place them beside lit houses (use the lights list
  `settlement`/`house` return).
- Snow lying between needles drawn as separate patches floats as white pills; hang it from the skyline at each col
  (deepest at the col, tapering up both flanks) and leave some cols bare.
- Splitting a dome's one shade face into two skyline-hung faces leaves the lit rib between them as a narrow white
  blade pointing down (reads as a tongue/zebra); keep one broad face per side unless the rib is >= 1/3 of the face.
- A snow mantle hung from a steeply falling skyline (a ramp into a col) runs down as a white wall; taper its depth
  to ~0 over the first 50 units (`depth(x) *= clamp((x - x0) / 50)`), and galib.snow_cap no longer clamps a tongue
  into a vertical edge at x0.
- Narrow lit spur strips cut into a broad shade face (summit -> forest) read as pale hanging fingers/posts, even
  along the face's fall lines (tried and reverted on Mont Blanc c2); break a big face at the skyline instead.
- A stepped glow around a tiny hut with two square windows reads as a face with eyes; give tiny lights one warm
  window dash and no glow, and keep every glow centred on a visible light source (a lit window, a lamp, a fire).
- Motion marks: a mark that holds ground or a building (train + rails, house + its lit windows) moves the ground in
  the app; mark only the moving thing. A cloud whose foot hides behind a nearer forest is cut there by the exporter,
  so it only sways 10 px (export_looks.py); clouds meant to drift far must be drawn free of occluders.
- Night inks: count them in 32-level bins (check.py); a darker night forest and a lifted plain separate the land
  into value steps better than lifting everything (Kilimanjaro c2: lifting both merged them into 2 steps).
