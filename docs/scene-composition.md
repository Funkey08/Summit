# Scene composition (extension/data/scenes/&lt;id&gt;.json)

A **composition** is a hand-made scene for one peak: a few deliberate elements, placed by
eye in the 1600 x 900 design frame, drawn with the designed assets in `assets/scenery/`.
It replaces the old landscape rows (`canopy`, `town`, `city`, `scatter`...) of
`extension/data/landscapes/<id>.json`, which were written for the old web renderer and turn
into speckle, Lego skylines and walls of identical shapes in the asset renderer.

The bar is the approved concept board, `design/concepts/assets-v1.part.js` (`kawaguchi()`,
`moshi()`, `everest()`). The vocabulary below is that board's code, made data. The reference
compositions are `fuji.json`, `kilimanjaro.json`, `everest.json` and `victoria-peak.json`;
copy the one closest to your view and change it.

- The app loads `data/scenes/*.json` next to the `scenery` folder (the app bundles
  `extension/data` as `data`); `summit-scene-snap` and the tests read `extension/data/scenes`.
- A peak **with** a composition is drawn from it only: its landscape's features are ignored
  (the landscape's `snowline`, `near` and `reflect` still serve as defaults). A peak
  **without** one falls back to the landscape features. Custom (sketched) mountains never
  use compositions.
- Ridges, the trail, the sky, sun, moon and stars come from the mountain data, never from
  the composition. The composition adds everything else.

## Coordinates and the app's crop

Everything is in frame units: x 0...1600, y 0...900, y down. `summit.x/y`, `water.y` and
`projection.horizonY` are in the mountain file. The app never shows the whole frame:
Expedition is a 1280 x 820 window, so it shows a 1405 x 900 slice with the summit at 66 %
across (`focusX` 0.66; the climb uses 0.64, the summit screen 0.7), and the plan card
covers the lower left (about x 4-38 %, y 41-87 % of the view). So:

- Put the composition's interest **right of the card and around the summit**. Elements
  under the card are never seen in Expedition (they are in the climb view, where the card is
  smaller).
- Place framing elements relative to the visible view, not the frame: `"x": "right-30"`,
  `"left+40"`, `"center"`, `"summit+200"` are resolved against the actual crop.
- Check with `summit-scene-snap --compare --card` (below), never only at 1600 x 900.

## File

```json
{
  "note": "Which view this is and what is really there (the author's reference).",
  "mountain": { ... },
  "water": { ... },
  "species": { "name": table, ... },
  "clouds": [ ... ],
  "birds": [ ... ],
  "elements": [ ... ]
}
```

**The route** comes from the mountain data. Where it passes behind a middle-ground house, tree or
structure (a placed asset, or a town/wood shape inked `roof.*`, `wall.*` or `leaf.*`, never meadows,
fields or lanes) above that thing's foot, it is hidden like a stretch behind a ridge (sparse dots, no
dashes, no walked line); a nearer ground drawn over the thing, or the ground its art is clipped to, limits
the outline to what is really seen, and gaps shorter than one dash are widened so they never draw as a stray
dot. `"routeFrom": t` (0...1, top level, optional) is for a route that sets off beside or behind the
viewpoint and first crosses the near ground (Aconcagua from Horcones, Arthur's Seat from Holyrood): the
route is drawn only from that fraction of its length, where it enters the middle distance (camps before
it are not drawn). Pick t from the route points
(`--trail-stats P --dump` and the mountain file's `trail` t values): the start of the first run that lies
on the middle-distance slopes.

`"routeEdits": [{"from": i, "to": j, "points": [[x, y, visible], ...]}]` (top level, optional) redraws
stretches of the route where the data's line reads wrong from this view: an out-and-back spur to a church
(Kazbek), a hidden loop past a village or points that fall on the near layer between lifted ones and draw a
hairpin (Toubkal). Points i...j of the mountain file's route (indices into the data, so ranges never shift)
are replaced by the given frame points (raw, before `exaggeration`; visible 1/0); their elevation and t are
interpolated between points i-1 and j+1, so camps, clock and pacing keep the data's t. The mountain data
(and the JS golden fixtures checked against it) stay untouched. `"routeLeadup": [[x, y, visible], ...]` (frame
points in walking order) draws the approach to the data's first point where the data starts mid-face
(Matterhorn: from the Hörnli hut, so the line now climbs from the near bank's edge up the ridge foot to the hut);
its points get t below 0, so camps and clock keep the data's t.

**The walk is paced along the route as it is seen.** The session's progress is the share walked of the
drawn route in view: the dash segments inside the viewport (inset by the hiker's margin) and not under a
nearer foreground, chained in route order. So the hiker always stands on a drawn dash, and the walked line
(the dashes up to the hiker turned solid accent) always ends at the hiker, from the first seen dash at the
start to the last one at the end, even where the real route's first half is behind ridges, houses or trees
(Everest, Cho Oyu, Denali). Only a route with no drawn dash in view falls back to the hiker held at the
route point in view nearest its progress. **Front clouds hide the route:** its dots, dashes, walked line and
camps are not drawn where a cloud bank drifting in front of the mountain is (the hiker and the summit flag
stay on top). **Camps are tents ahead only:** a camp the hiker has already reached is not drawn (it sits on the
walked line, where a filled triangle reads as an arrowhead); camps still ahead keep their pale tents. **The walk comes out of hiding with a lead-in:** where a walked run starts right after a stretch
hidden behind a ridge, that stretch's last 90 frame units are dotted in the accent instead of the faint label
dots, fading in toward the walked line (`TrailModel.walkEmerges`, `leadIn`), so the walk never starts from
nothing on an open face. A run that starts where the drawn route starts (the data's first point, the frame
edge, `routeFrom`) has no lead-in, nor one coming out from behind middle-ground houses or trees (points marked
`behindArt`): accent dots would be painted over the roofs and crowns; there the faint hidden-route dots are left
out too, so no dot sits on a roof or crown. Where a route's first drawn stretch lies
flat along a cloud bank or the valley floor (Fuji's 5th-station traverse, Half Dome's valley trail), the scene's
`routeFrom` starts it where it climbs out of the cloud or from behind the pine.

### `mountain` (all optional)

| key | meaning | default |
|---|---|---|
| `snow.line` | snow cap depth as a fraction from the summit to the water (or the frame bottom) | landscape `snowline`, else 0.3 for a snowy peak |
| `snow.streaks` | number of gully streaks (one long, the rest shorter) | 1 per 40 snowy columns, 2-6 |
| `snow.wander` | amplitude of the slow edge wave | 12 |
| `snow.streakLength` | streak length factor | 1 |
| `snow.seed` | varies the edge | 41 |
| `snow.lobes` | opt-in: the cap's outline placed from the photographs instead of the streaked cap (may be seasonal). `at`: `[[x, halfWidth, depth], ...]` in frame units, broad cosine lobes (depth > 0 reaches down) and bays (< 0), clamped to depth <= half width and half width >= 30 so nothing reads as a fang or a drip; `islands`: `[[x, y, w, h, tilt?], ...]` rock emerging from the snow, cut out of it (both snow tones): a rib down the fall line, broad at its foot, `tilt` leaning it along its ridge (dx per dy). Use few and large, only where the photos show rock inside the snow; elsewhere a bay reads better (small symmetric outcrops look pasted on); `fields`: `[[x0, x1], ...]` separate ice fields on a bare summit (no snow outside; each field thins out to the ridge at its ends); `[x0, x1, depth]` lays the field along the skyline at that depth instead of down to the snow line (flat ice bands on a sloping rim or flank: Kibo's rim and southern icefields; prefer this to `patches`, whose lenses read as fangs at app size); `patches`: `[[x, y, length, thickness, slope], ...]` stand-alone ice fields off the cap (Kibo's diagonal tongues, ledges on Everest's dark pyramid), a lens laid along `slope` (dy per dx), fuller at its upper end; `cap: false` draws no cap, only the patches (a bare rock summit with a few snow streaks: Mount Kenya's Lenana); `wander`: slow edge wave (4); `taper`: frame units over which each snow run's ends (where the cap's edge meets the skyline, not at the frame's sides) close onto the skyline, so a cap ends in a sliver instead of a small vertical step (0 = off; 28-40 on Cho Oyu and Cotopaxi); `profile`: `"angular"` draws every lobe and bay as a blunt trapezoid (straight sides, a flat front over the middle 45 % of its width) instead of a cosine bump, so with `wander` 0 the edge reads as glacier fronts and flat ledges (Everest, Elbrus, Toubkal); absent = the cosine lobes, unchanged; keep >= ~30 px of rock between tongues. Replaces `streaks`/`streakLength`. Used on Kilimanjaro, Rainier, Cotopaxi, Ararat, Villarrica, Toubkal, Everest, Denali, Cho Oyu, Mount Kenya, Kazbek, Teide (winter), Fuji, Matterhorn, Mont Blanc, Ojos del Salado, Huayna Potosí. Keep tongue depth near half the width or less (deeper reads as drips), and keep the edge above the near ridge (a hidden edge reads as a ruled band) | none |
| `faceProminence` | min prominence for a shaded face on the hero | 40 |
| `shade` | how dark the shaded faces are: 0 = the lit tone, 1 = the full shade ink. "A little block shading" | 0.5 |
| `farShade`, `near.shade` | the same for the far ranges and the near layer | `shade` |
| `faceDepth` | stop every hero face this fraction of the way from its summit to the base (it tapers to a point) | full height |
| `faces` | hand-placed faces, replacing `faceProminence` (see below) | auto |
| `exaggeration` | vertical relief of the far ranges and the hero about the horizon, 1.0-2.0 (low-relief views); near layers keep their height | 1.0 |
| `relief` | scales EVERY layer's height above the horizon, 0.5-1, to take back the projection's built-in vertical stretch (true proportions) | 1.0 |
| `forest` | rows of soft crowns along the slope's contours (see below) | none |
| `facets` | `false` removes the small mid-tone facets | true |
| `material` | repaint the hero in a material (a forested peak: `"leaf"`, `"rainforest"`), with `materialHaze` | rock |
| `near.material` | the nearest ridge layer: `"hills"` = the board's calm olive-grey band; any palette material | landscape `near` |
| `near.rock` | draw the nearest layer as rock with faces (Nuptse) | from the material |
| `near.snow` | patchy snow on a rocky near layer, fraction | 0 |
| `near.streaks` | gully streaks on that snow | auto |
| `near.lobes` | opt-in: that snow's outline placed like `snow.lobes` (same keys: `at`, `islands`, `fields`, `taper`, `wander`, `profile`; frame units) instead of the streaked cap's level lower edge, so a snowy near wall (Nuptse, the West Shoulder) ends in tongues and bays; needs `near.snow` | none |
| `near.faceDepth` | stop near-layer faces this far below their top | full height when `rock: true` |
| `plume` | summit snow plume (only peaks over 4500 m with snow) | landscape `plume` |

Any value in `mountain` (and most element fields) may be a **seasonal object**, see *Seasons*.

**Shaded faces.** Each face runs from a summit down the side away from the light. Its inner edge
is a spur ridge: it leaves the summit steeply, bends outward as it falls, and wanders in one or
two slow bends with a few small steps. It is never a ruler line. The default strength is a
gentle step (`shade` 0.5). Fuji keeps the board's one clear shaded side with `"shade": 0.9`.
`faces` places the faces by hand: one face per entry, on the summit or shoulder nearest `x`.
`side` is `"auto"` (away from the light), `"left"` or `"right"`. `strength` overrides `shade`
for that face. `depth` (0-1) stops the face part of the way down, and the face tapers to a point.
`lean` (0-2, dx per dy; default 0) swings the spur out along the ridge from the summit, so the light/shade
split through a snow cap follows the ridge the photographs show instead of running straight down
(Kilimanjaro, Rainier, Ararat, Villarrica use 0.55-0.6); the small facets on that summit lean with it.
```json
"mountain": {
  "shade": 0.45,
  "faces": [{ "x": 640, "side": "auto", "strength": 0.5, "depth": 0.6 },
            { "x": 1010, "side": "right", "strength": 0.3, "depth": 0.35 }]
}
```

**Relief.** `"exaggeration": 1.5` lifts the hero and the far ranges away from the horizon by 1.5.
The near foothills keep their height, so more of the mountain shows over them. Use it for
low-relief views that render as flat bands (Kosciuszko 1.4, Nevado de Toluca 1.4, Rucu
Pichincha 1.45, Ojos del Salado 1.5). The value is clamped to 1-2, and the summit always stays
60 units inside the frame. It does not help a view whose crest already fills the frame, such as
Whitney's escarpment.

**True proportions (`relief`).** The mountain data bakes a vertical stretch into the projection
(`pxPerDegY / pxPerDegX`, up to 1.8 for low views), and `exaggeration` multiplies it. Broad, low landforms then
read as peaks: Table Mountain was drawn 1.8x taller than it looks, Ben Nevis and Hallasan about 1.5x. `"relief":
0.6` scales every layer (near ones too, so the hero never sinks behind its foothills), the snow, the summit and
the trail about the horizon line; sizes follow, because the metre scale comes from the summit's height. Choose
it so that the total stretch, `pxPerDegY / pxPerDegX x exaggeration x relief`, is about 1.1 (the summit's angle
above eye level from the viewpoint, as in the photographs). Frame-unit fields that sit on the land above the
horizon (`bank` points, `plain` `edge`/`y0`, `town` `rows`, hero `band` `below`) do not move by themselves:
scale them the same way, y' = horizonY - (horizonY - y) x relief. Used by Table Mountain 0.6, Hallasan 0.7 and
Ben Nevis 0.76; Robson simply drops its `exaggeration`.

**Forested slopes.** `forest` covers a big forested slope with rows of soft, lumpy crowns that
follow its contours. It never draws a speckle of tiny trees. `from` and `to` are fractions of the
layer's height, from its top (0) down to the base (1). `leaf` is a leaf key and may be
seasonal. `crown` sets the crown size in frame units; crowns grow by `grow` per row. `wander`
is how much the tree line waves. `x: [from, to]` limits the forest to a range, and `haze`
fades it. `layer` is `"hero"` (default) or `"near"`. `"kind": "conifer"` (opt-in) draws each crown as a narrow
pointed spire, so the forest's top edge is a ragged line of fir and spruce tips instead of soft lumps (Rainier's
subalpine fir wall across Reflection Lake, Robson's spruce valley walls below their rock); leave it out for
broadleaf and mixed woods, whose round crowns are the default.
```json
"mountain": { "material": "leaf", "forest": { "from": 0.1, "to": 1.0, "leaf": "leafDark", "crown": 10, "haze": 0.3 } }
```

**A hand-drawn outline (`profile`) and coloured areas (`bands`).** When the DEM smears a landform (Sigiriya's
sheer inselberg comes out of the 30 m DEM as a dome), `profile: [[x, y], ...]` redraws the hero's ridge over its
x range (sorted by x, straight segments; the DEM ridge stays outside it, so start and end on it). `bands:
[{"points": [[x, y]...], "material": "soil", "haze": 0.1}]` paints areas of another material on the hero, clipped
to it: stains down a cliff, a gallery's plaster band. Generator: `tools/scenes/sigiriya_garden.py`.
A band with `"over": "snow"` is painted after the snow cap instead of under it: rock ribs that leave the crest
and run down a snow face (Vinson: `snow.line` 1.0 makes the whole wall white, then a few broad `cinder` buttresses of
different widths, each with a darker shade band (same material, lower haze) on one side, and some thin or short ribs at
uneven gaps, all narrowing into blunt slanted feet in the snow; even, alike ribs read as a curtain, needle feet as icicles). End such ribs well above the near ridge: a rock band
whose lower edge is cut by a nearer ridge reads as a floating slab.
A band with `"over": true` is drawn over the hero's snow cap instead of under it: dark rock ribs and cleavers
standing out of a glacier cap (Rainier: Gibraltar Rock and the Kautz and Success cleavers in `cinder`, their
feet on the cap's lower edge). Without it nothing changes.
When the landmark stands on the first near layer instead (Mount Kenya: Batian and Nelion, 4.3 km, are nearer than
the hero Point Lenana), `near.profile` and `near.bands` do the same on that layer (Batian's twin spires with the
Gate of the Mists notch from the photographs, dark `roofDark` couloirs with `"material": "ice"` only in their heads,
Point John and Point Peter as sunlit `soil` spikes in front, and one `moraine` scree slope with short tongues up the
gullies; bands paint in list order, so the scree goes after the spikes and the moorland band last).

**Sliding the crop (`view.shift`).** The app crops the 1600 x 900 frame around the summit; when a landmark every
photograph shows lies outside that crop, a top-level `"view": {"shift": 180}` (frame units) slides it sideways,
clamped to the frame and keeping the summit 40 units inside (Table Mountain: Lion's Head at frame x 1500 joins
Devil's Peak, as from Bloubergstrand). Full-frame renders (16:9 and wider) are unchanged.

### `water` (lakes and harbours; the mountain file decides whether there is water)

`{"reflect": true, "wind": 9, "glitter": true}`: the mirrored peak (switch it off for a busy
harbour), the number of wind-line rows, the sun or moon glitter path. `"mirrorTint"` (0-1, default 0.36) is how
far the mirrored mountain is mixed toward the water ink: raise it (Rainier 0.62) when a white peak mirrored near
the shore reads as a pale sandbar instead of water.

Lake mirrors seen across a wide lake (opt-in; scenes without these keys render byte-identically):
`"mirrorTo": 785` squeezes the mirror about the waterline so the mirrored summit lands at that frame y (1600x900
frame), just above the near shore, so the whole peak shows upside down, snow cap pointing down. By default the
mirror is fitted to the frame bottom, and behind a near bank only the mirrored lower slopes and cloud belt show,
which viewers read as pale upright shapes along the shore. `"mirrorClouds": false` drops the mirrored front
clouds (squeezed, they read as white lenses stuck on the water). Set `mirrorTo` about 15-20 px above the near
shore under the summit's x; Fuji 785, Matterhorn 820, Huayna Potosí 790, Damavand 820, Villarrica 785
(branch a-mirrors; a-unique-photos adds `mirrorTint` in the same function).

### `species`: named tables

A table is a weighted list of `[asset prefix, leaf key, weight]` (`"tree/maple"` matches
`tree/maple-a`, `-b`...; leaf keys are `PosterPalette.leaf` / biomes.json `leaf`). A
**seasonal** table is an object `{"spring": [...], "summer": [...], "autumn": [...],
"winter": [...]}`; a missing season falls back (winter → autumn → summer). Elements name a
table (`"species": "shore"`) or give one inline.

```json
"shore": {
  "spring": [["tree/sakura", "sakura", 5], ["tree/broadleaf", "fresh", 3], ["tree/maple", "fresh", 1.5]],
  "autumn": [["tree/maple", "mapleRed", 3], ["tree/maple", "mapleOrange", 2.4], ["tree/ginkgo", "ginkgo", 1.4]]
}
```

### `clouds`: at their real altitude

`{"asset": "cloud/stratus-a", "alt": 2250, "f": 1, "x": 1010, "front": true, "mirror": true,
"flip": false, "day": false, "night": true, "scale": 1}`

- `alt` metres; `f` distance factor (1 = the mountain's distance, larger = farther, so lower,
  smaller and hazier). The builder puts it at `horizonY - (alt - view.elevation) * pxPerM / f`.
- `front`: between the mountain and the land (a belt on the flank, a cloud sea in the valley);
  otherwise behind the hero. `mirror`: also in the lake.
- At night clouds are fewer (one belt piece, at most three in all; `"night": true` keeps one,
  `"day": true` drops one), 18 % smaller, soft and moonlit. Mark the belt piece you want at
  night with `"night": true`.
- Use real cloud levels: Fuji's flank belt 2200-2500 m, Kilimanjaro's belt on the forest zone
  2500-2900 m with Kibo's snow above, a valley cloud sea below a high viewpoint (Everest
  4950-5050 m). Never over the summit.

### `birds`

`{"kind": "soar", "cx": 1010, "cy": 560, "R": 130, "om": 0.16, "a0": 0.4, "w": 26}` (a raptor
circling; kites, lammergeiers) or `{"kind": "flock", "n": 6, "x0": 300, "y0": 712, "v": 34,
"spread": 26, "w": 9, "seed": 4}` (small birds crossing). No birds at night (automatic).
Local species: black kites over Kawaguchi, choughs and a lammergeier at Everest.

## Seasons

- **Seasonal values.** A number, string or list may be an object keyed by season:
  `{"winter": 0.7, "spring": 0.35, "default": 0.3}`. A missing season falls back to
  `default`, then to the nearest season (winter → autumn → summer → spring; spring → summer →
  autumn ...). This works for `mountain.snow.line`, `snow.streaks`, `shade`, `material`,
  `near.material`, `near.snow`, and for element fields such as `ink`, `mix`, `material`,
  `points` and `asset`.
- **Element filter.** `"seasons": ["summer", "autumn"]` keeps an element to those seasons. A
  seasonal `asset` that is `null` in a season drops the element in that season.
- **Winter ground.** `"winterGround": "snow"` (snow-dusted), `"straw"` (dry winter grass) or
  `"frost"` covers the vegetated grounds in winter. It applies to banks, plains, fields and
  vegetated near layers, not to roads, sand, rock or forest. Set it for the whole composition at
  the top level, or per element (`"none"` turns it off for one element).
```json
{
  "winterGround": "straw",
  "mountain": { "snow": { "line": { "winter": 0.55, "spring": 0.2, "default": 0.04 } } },
  "elements": [
    { "type": "bank", "name": "bank", "ink": { "summer": "ground1", "autumn": "mat.tussock" }, "points": [[-20, 820], [1620, 830]] },
    { "type": "rocks", "on": "bank", "seasons": ["winter"], "species": [["rock/snowy-a", null, 1]], "at": [[600, 10]] },
    { "type": "framing", "on": "bank", "side": "left", "scale": 30, "asset": { "summer": "tent/dome-a", "winter": null } }
  ]
}
```

## Night and blue hour (automatic)

Night is a moonlit poster, not one navy colour. The land keeps its day colours, moonlit: values
are compressed into a dark range in the same order, and part of the chroma is kept and cooled.
Greens become a dark green-blue, sand and plaster a muted ochre, and red rock a quiet mauve.
The mountains are a slate grey-violet, lighter than the land in front, and the far ranges are
hazier. The nearest grounds fall a step darker. Slopes facing the moon catch a thin moonlit
rim, and snow glows pale blue. Lit windows, tents and headlamps get a small halo of two stepped
rings, never a blur. The blue hour (about 6 h and 18 h at mid latitudes) uses the same mapping,
brighter, under a luminous blue sky with a lavender horizon. The sky is a fine stepped gradient,
so polar and blue-hour skies show no hard colour steps.

## Elements

Drawn in order and depth-sorted by their ground line. Things standing at or behind the
lake's shore are mid ground (behind the water and the trail); the rest is in front.

### Ground

**`bank`**: a hand-drawn ground line filled to the frame bottom (a lake bank, a crest, a
promenade). Smoothed through the points; extended to the frame sides.
```json
{ "type": "bank", "name": "bank", "ink": "ground1",
  "points": [[-20, 812], [140, 806], [300, 818], [460, 838], [620, 860], [800, 872], [1000, 868], [1200, 852], [1380, 836], [1620, 828]] }
```
`ink` is a theme ink: `ground0-3`, `field0-3`, `road`, `rock0-2`, `M.rock.2` (asset rock),
`mat.concrete` (a landscape material), `leaf.<key>.<0-2>`. `"mix": ["ground2", 0.5]` blends a
second ink. `scale` sets the default frame units per metre for things on it (12).
Draw the line by hand: a gentle rise toward one side, a dip; never a ruler line, never noise.
A `plain` takes `depth` to move it in the drawing order (Sigiriya's garden plain draws after the far tree band
whose line lies just below its far edge). `"sharp": true` on a bank skips the smoothing: straight edges and crisp corners for built things (a walled
pool, a paved path; Sigiriya's water garden). The spline overshoots at sharp corners into little
ears and loops, and doubled corner points make it worse. The points are sorted by x, so a side
can lean outward going down but never back inward.

**`plain`**: flat land seen in depth (savanna, farmland, a valley floor). `t` = 0 at the far
edge `y0`, 1 below the frame (`y1`); `y = y0 + (y1-y0) * t^power + wobble`. `scale: [far, near]`
frame units per metre at t = 0 and t = 1 (the board's Moshi: `[1.6, 13.6]`). `edge` points
draw its far edge (default: a soft wave). Elements on a plain use `t` instead of y.
```json
{ "type": "plain", "name": "plain", "y0": 690, "y1": 940, "power": 1.5, "wobble": 8, "scale": [1.6, 13.6], "ink": "ground0" }
```

**`fields`**: hand-drawn field patches on a plain, larger and fewer toward the viewer
(`rows` 7, `density` 0.62, `t` range, `inks`).

**`road`**: a road winding toward the viewer on a plain, widening as it nears (`width:
[far, near]`). Either the board's curve (`x`, `swing`, `freq`, `drift`) or `points: [[x, t], ...]`.

**`river`**: water lying on a plain or a bank. It is narrow in the distance and wide near the
viewer, with the sky reflected in it and a few long streaks of light. On a plain the points are
`[x, t]` and the width follows the plain's perspective; on a bank they are `[x, dy]` below its
line. `width: [far, near]` is in frame units. `reflect: false` drops the sky reflection.
List the river **after** its ground; a river whose named ground is missing is skipped
(`river.on`).
```json
{ "type": "river", "on": "plain", "points": [[980, 0.0], [1010, 0.2], [900, 0.5], [820, 1.0]], "width": [2, 30], "reflect": true }
```

**`farBand`**: a soft lumpy silhouette in a hazed leaf colour with a few standout crowns,
never thousands of trees. `along: "water"` (a lake's far shore; mirrored), `"near"` (the
foot of the mountain, on the nearest ridge line; `depth` makes it a strip) or a fixed `y`.
`leaf` (seasonal object allowed) and `tone` (0 base, 1 lit, 2 shade) pick the colour, `haze`
fades it; `crowns` (about 20-35), `species`, `scale: [min, max]` frame units per metre,
`crownHaze`. `height`, `amp`, `jitter`, `step` shape the lumps. `sizes` (opt-in, default none)
multiplies the scale per species by asset prefix, `{"tree/cryptomeria": 0.75}`, so a mixed table
keeps one house-equivalent (tall trees at about (7 / metres)^0.25 of the broadleaves).

### Plants and trees

**`clump`**: n trees of a table around x with a gaussian `spread`. On a bank: `scale` frame
units per metre and `sink: [min, max]` below the bank line (2-12; the spread in depth is what
keeps a clump from being a row). On a plain: `t` and `tSpread`, the scale comes from the plain.
`size` (opt-in, default 1) multiplies the clump's scale. One clump has one px/m, so a table mixing
species of very different heights (30 m cryptomeria with 5 m maples) can't follow the house rule;
split it into per-species clumps and give the tall ones `size` = (7 / metres)^0.25 (0.72 for 26 m).
```json
{ "type": "clump", "on": "bank", "x": 140, "n": 8, "spread": 110, "scale": 19, "species": "shore" }
```
**`framing`**: one big tree (or rock, `asset`) at an edge of the *visible* view, partly
cropped, the nearest thing in the scene. `side`, `inset`, `scale` (the board: 34 for a 10 m
tree on a lake bank, 20 for an acacia on a plain), `companions` for a few smaller ones.

**`foreground`**: a near crest drawn large at one edge of the visible view (`side`: `left`,
`right` or `both`), carrying one to three big local things. It does the board's framing, so the
nearest part of the view is never a tiny, sparse strip. `rise` is the crest's height above the
view's bottom, and `reach` the share of the view's width it covers (0.36). `points: [[d, dy]...]`
draws the crest by hand (`d` inward from the edge). `ink`, `material`, `mix` and `winterGround`
work as on a bank. Each item takes an `asset` (seasonal allowed) or `species`, `h` (height in
frame units), `x` (distance inward from the edge), `n` and `spread`, `lean`, `seasons`, or
`"kind": "cairn"`. The crest and its things are drawn in front of everything else. Other elements
can stand on it by its `name` (default `foreground`).
Its things are *seated* (trees excepted: they stand on a narrow trunk): each is clipped to the
region above the crest line, so the part sunk into
the crest stays buried and no flat bottom edge ever shows across the crest's body. On a slope, a
flat-based thing (anything but a tree) also sinks to the crest's lowest point under the middle of
its width, at most a fifth of its height, so no corner hangs over air. `"seat": false` on an item
turns this off. Rocks of a `rocks` element 40+ units tall on a bank and a cairn's base stone are
seated in their ground the same way (small stones keep their whole outline).
Layering: `"stand": "front"` on an item stands it IN FRONT of the crest instead, on the nearest
ground just below the frame: its base runs below the frame's bottom (`sink`, default 0.12 x its
height), it is not clipped, and it overlaps the crest's edge. Use it for one or two things per scene
(a big rock, a plant clump) so the foreground mixes things in front of the near hill with things
seated on or behind it; it is nearer than the crest, so draw it a little larger than the crest's
own things of the same kind, and put it where the crest is low (toward its inner end) so it reads
against the hill's edge rather than covering it. A front item stands on its own crest's ground, so to put
one at the OTHER frame edge, give that edge its own low lip (a second `foreground` with `side` the other way,
`rise` 25-40, its own `name`) carrying the front item plus a smaller seated thing behind it (Damavand, Mount
Kenya, Cotopaxi, Everest, Elbrus, Aconcagua, Ararat); a front item placed far beyond its crest's span counts as
floating. Give such a lip `"shade": 0.22` (the crest's darkening, default 0.06) so it reads as its own near band
against the plain behind, which often shares its ink. Vary the edge and the kind
(tree, rock, plant clump) between scenes, and let the item be cropped by the frame edge like a photographer's
foreground.
`"tint"` on an item (e.g. `"mat.cinder"`, `"mat.ash"`, `"mat.moraine"`) paints that item's rock in the
place's own rock colour (species tints only reach foliage); a cairn takes `tint` the same way.
```json
{ "type": "foreground", "side": "left", "rise": 100, "reach": 0.38, "ink": "ground2",
  "items": [{ "asset": "tree/snow-gum", "h": 230, "x": 50 }, { "asset": "rock/granite-pile-a", "h": 60, "x": 190 },
            { "asset": { "summer": "tent/dome-a", "winter": null }, "h": 40, "x": 300 }] }
```
The builder checks foreground scale. When nothing taller than about 90 frame units stands in the
nearest 15 % of the view, it adds a note, `foreground.small`, to `SceneModel.notes`.
`summit-scene-snap` prints these notes (`note <id>: ...`). Fix one with a `foreground` element or
a big `framing` tree.

**`scatter`**: lone trees in the open on a plain, more of them far away (`t = u^power * tMax`),
with a minimum distance (never a row). `avoid: [[x, t, dx]]` keeps them off a village. `size` (default 1)
multiplies the plain's metre scale, to put the trees on the scale of a `town` drawn with its own grid unit
(Toluca's field eucalyptus use 0.5, so a 40 m tree stands about 3.7 houses tall, as the scale rule asks).

### People's places

**`village`**: clusters of houses on a plain or along a bank, each house with a garden
(bananas, vegetables) and now and then a shade tree; sizes follow depth; a `gap` keeps houses
apart so they never stack into a block.
```json
{ "type": "village", "on": "plain", "houses": "house/moshi",
  "at": [[860, 0.16, 8], [330, 0.34, 7], [1250, 0.52, 6], [620, 0.74, 4]],
  "roofs": { "roof.rust": 0.55 }, "walls": ["wall.peach", "wall.mint", "wall.ochre"], "wallChance": 0.35,
  "gardens": "banana", "garden": [1, 3], "shade": "shade", "shadeChance": 0.6, "spread": [60, 220], "gap": 24 }
```
On a plain each cluster is `[x, t, n]`; on a bank `[x, n]` (with `scale`). Roof keys:
`roof.rust|tin|teal|red|blue|green|dark|brown|grey`; wall keys:
`wall.white|cream|peach|mint|ochre|wood|stone|concrete`. Use the region's houses
(`house/japan`, `house/moshi`, `house/tibetan`, `house/chalet`, `house/andean`...).

**`skyline`**: a city across water or a plain, drawn as stepped silhouettes in depth
layers, hazed by distance, sparse warm windows at night (and their broken reflections in the
water), with a few landmark towers from the asset library.
```json
{ "type": "skyline", "y": 664.5, "from": -20, "to": 1620, "lights": 0.22,
  "tones": [["wall.cream", 3], ["wall.concrete", 3], ["glass", 2.4], ["wall.stone", 1.4]],
  "layers": [
    { "haze": 0.42, "slope": { "rows": 4, "reach": 0.3 }, "mass": true, "height": [16, 34], "width": [8, 16], "gap": [-4, 1], "lift": 3, "tones": [["glass", 1]] },
    { "haze": 0.22, "profile": [[-20, 34], [620, 70], [960, 80], [1620, 28]], "width": [10, 24], "gap": [3, 14], "lift": 1.5 },
    { "haze": 0.06, "height": [7, 16], "width": [20, 52], "gap": [16, 70], "lift": 1.2 },
    { "haze": 0.04, "height": [1.4, 2.6], "width": [60, 170], "gap": [0, 0], "lift": 0, "detail": 0, "lit": 0, "tones": [["wall.stone", 1]] }
  ],
  "landmarks": [ { "asset": "city/highrise-b", "x": 277, "h": 132, "layer": 1 } ] }
```
Per layer: `height: [min, max]` (frame units), or `profile: [[x, h]...]` (a skyline that
peaks where the real towers are), or `climb` (a fraction of the hero's height above the base),
or `slope: {rows, reach}` (rows of buildings standing on the hero's slope up to `reach` of the
way; Hong Kong's Mid-Levels). `mass: true` draws a layer as one flat-toned stepped mass (the
city behind the city). `width`, `gap` (negative = overlapping), `lift` (frame units above the
base: farther layers higher), `tall` (share of 20-45 % taller buildings), `windows` (window
size), `detail` (0 = no shade/lit edge), `lit` (share of buildings lit at night),
`roofs` (weights of `flat`, `setback`, `boxes`, `slant`, `mast`, `crown`, `twin`), `tones`.
Neighbours share a tone for a few buildings (one block, one era), so streets read as runs.
`look: "blocks"` draws every building of the detailed layers the way a grid town draws its blocks (front face,
side face toward `vanish`, roof seen from above below `horizon` or a cornice above it, setback tiers and roof boxes
as boxes, sparse punched windows by day, floor bands on glass), in the towns' inks, so a city and the villages of
one view read as one hand (the user's choice, "cities like the towns", option A). `mass` and `detail: 0` layers
stay flat silhouettes behind. A layer `on` a ground (with `t` on a plain) stands its towers on it in the town's
drawing order, and leaves out the ones a nearer ground would hide.
**Size towers against their neighbours**: at one distance, a 7 m house, a 22 m palm and a tower share one metre
scale, with small things drawn larger than true so they read and the exaggeration fading for big ones: tower =
house height x (metres / 7)^0.75, so a 25-storey tower stands about six houses tall and stays modest against the
mountain (`tools/scenes/cities_a.py`: Lonsdale under Grouse sized from the town's own floor height, Waikiki's
condos against Kapiolani's palms, Quito's towers against the houses on Pichincha's slope). Where no houses share the
city's distance (a skyline across a harbour), towers of 100 m and more take their true angular size from the view,
px = atan(metres / distance) x pxPerDegY, at each district's own distance (`tools/scenes/vp_city.py`: Two IFC rises
above Victoria Peak from the Avenue of Stars, as in the photographs; boats sized the same way per lane).
Landmarks: `city/highrise-b` (Bank of China Tower), `city/ifc-a` (Two IFC),
`city/the-center-a` (The Center), `city/highrise-a/c/d` and `city/block-a..d` (generic).
**Scale towers by real distance and keep the mountain readable**: the hero's ridge must stay visible between
and above the towers. Hong Kong once scaled its landmarks down (to about 30 % of true, though this line said 55-65 %);
since 2026-12-26 it uses true size, so its city climbs the Peak as in the photographs (a lower level is a user pick).

**Villages and towns grown into the land (`town`).** A settlement seen from a distance is one place grown
into its ground, never a set of buildings: prefer `town` to `village` (one detailed house icon per house reads
as pasted on) and to a grounded `skyline` (rows of houses read as copied and pasted along a line). The town is
flat block art in theme inks: lanes and fields are laid first, houses gather in 2-D clusters along the lanes
(a dense core, fraying edges, single farmsteads), neighbours share roof colours, and yards, walls, orchards
and big trees fill the gaps and half hide the houses. References: `kazbek.json` (Gergeti, `slope`),
`ararat.json` (Doğubayazıt, `grid`), `nevado-de-toluca.json` (Metepec, `grid` with a near edge and a plaza).

Lengths of the art (house widths, jitters, tree sizes) are the concept board's view units times `size`
(`1.0976` = 1/0.911 turns 1280 x 820 view units into frame units); positions are frame coordinates.

`"layout": "slope"`, a mountain village on a hillside bank (`on`):
```json
{ "type": "town", "layout": "slope", "on": "hill", "size": 1.0976, "haze": 0.06, "seed": 7,
  "contour": { "axis": 689, "bow": [[757, 0.000355], [878, 0.000082]] },
  "fields": { "from": 702, "to": 807, "x": [569, 1161] },
  "lanes": [[832, 711, 1046], [858, 569, 997], [807, 821, 1068]],
  "road": [[514, 891], [624, 869], [722, 855]], "roadHouses": [536, 909],
  "cores": [[838, 834, 132, 44]], "farmsteads": { "n": 12, "x": [580, 1106], "c": [768, 867] },
  "walls": [["wall.stone.1", 2.4], ["wall.cream.0", 2]], "roofSets": [[["roof.tin.0", 3], ["roof.rust.0", 1]], [["roof.red.0", 2]]],
  "winterRoofs": [["snow", 5], ["roof.rust.0", 0.6]],
  "trees": { "walnut": { "autumn": "olive", "default": "deep" }, "fruit": "green", "birch": "green" } }
```
- `contour`: the hill's contours, `y = c - bow(c) * (x - axis)^2` (lowest under the axis, rising toward the
  flanks); `bow` is interpolated over `c`. Field strips, lanes (`[c, xFrom, xTo]`) and farmsteads (`c` range)
  follow these contours, so the village wraps round its hill.
- `fields`: hay strips between contours from `from` to `to` across `x`, fraying toward the ends, with
  hedgerows and a few hedge trees; `tones` overrides their inks (`["ground", w, shift, mixKey, amount]`).
- `road`: a winding road (points), with houses along `roadHouses` [x0, x1]. `cores`: `[x, y, rx, ry, weight]`
  where clusters are biggest.
- `walls`, `roofSets` (one set per cluster: neighbours share a roof), `winterRoofs` (when the ground is
  under snow): weighted `[ink, weight, shift]` lists. `trees`: leaf keys (seasonal allowed).

`"layout": "grid"`, a town on a plain in perspective (`on` a bank or plain under it):
```json
{ "type": "town", "layout": "grid", "on": "irrigated", "size": 1.0976, "seed": 11,
  "horizon": 649.8, "vanish": 757.3, "unit": 228.3, "column": 150, "rows": [671.7, 679.4, 688.1, ...],
  "fieldsTo": 768.3, "bottom": 911, "x": [-40, 1640], "edge": [[x, y], ...], "nearEdge": [[x, y], ...],
  "streets": [-9, -6, -4, -2.4, -1, 0.3, 1.6, 3, 4.6, 6.5, 9], "windbreaks": [[-6.5, 671.7, 757.3]],
  "avenue": [0.3, 702.4, 867, 14], "minarets": [[496, 781, 92]], "plazas": [[700, 722, 46, 15]],
  "floors": [1, 2, 2, 3], "flat": 0.68, "heaters": 0.55, "tank": "roof.dark.0", "tall": "poplar",
  "walls": [...], "flatRoofs": [...], "pitchedRoofs": [...], "fields": [...], "ground": "mat.dry",
  "trees": { "poplar": ["deep", "green"], "garden": ["green", "deep"] } }
```
- Depth: `f(y) = (y - horizon) / unit` scales everything at y (match it to the plain's own scale); streets
  and field columns (`column` wide at f = 1, numbered k) run to the vanishing point x `vanish`. On a real plain
  below the eye, `horizon` is the projection's `horizonY` (a horizon above it inflates the far rows most), and
  `unit = 8.5 x size / 3 x eye height / K` draws every house K times true size (Quito: eye 70 m, K 1.75).
- `rows`: the depth rows of lots (gaps growing toward the viewer). `edge`: the town's far edge (make it
  irregular, with fields reaching in); `nearEdge`: where fields begin again toward the viewer (keep a town in
  the middle distance: flat-toned blocks near the viewer read as Lego). `fieldsTo`: field plots in perspective
  outside the town up to this y.
- Lots are blocks (flat concrete roofs with tanks and solar heaters, `flat` share; else tin hip roofs), garden
  lots (fruit trees, a stand of tall trees, perhaps a house at the back), trees over the roofs; outlying
  farmsteads (`outlying`), windbreaks `[k, yFrom, yTo]` and a double `avenue` `[k, yFrom, yTo, offset]` of tall
  trees, `minarets` `[x, y, h]`, open `plazas` `[x, y, rx, ry]` in front of a landmark church. `tall`:
  `poplar` (Lombardy poplars), `round` (ash, eucalyptus) or `conifer` (firs, cedars, pines).

Trees, lights and special looks (both layouts unless noted):
- `"trees": false` draws no trees and no garden lots (Tibet, the Altiplano, a polar station).
  `trees.evergreen: true` keeps them leafy in winter; conifer, pine, cedar, palm, mango, olive, scrub, shrub,
  acacia, restio, rainforest and kochia leaves never go bare. Grid tree lists accept seasonal objects.
- `lights`: the share of windows lit at night (0.2; a city 0.45-0.6). Lit windows are at least about two frame
  units, so a far village still shows.
- Slope: `treeShare` (share of the village's trees kept), `flat` (share of flat roofs) with `flatRoofs`
  (earth and concrete roofs of Moroccan or Andean villages; `"ground"` is the ground's own colour).
- Grid: `gardens` (share of garden lots, 0.24), `tallShare` (share of the tall trees), `treeScale`, `roofMax`
  (cap on pitched roof height, for raised viewpoints) and `ruins: true` (roofless walls with grass inside, no
  windows: an archaeological site).
- Wall inks for painted metal cladding: `wall.blue|green|red|brown.<0-2>`.

Drawing order and visibility (both layouts):
- Houses and town trees draw right after their ground, by y among themselves; on a plain they start after
  the plain's own patches, road and river, so a road never paints over a house.
- Trees and landmarks (instances) standing on a town's ground are ordered by y among its houses, unless a
  nearer ground covers their foot (they then read as standing on that nearer ground and keep their own y).
- A house whose walls a nearer ground (one already in the elements list) would hide is left out, since it
  would show as a roof alone. Keep `rows`, `bottom` and the slope's lanes above nearer banks anyway: the
  houses are culled, not moved, so a town laid out behind a bank thins out.

### Greens: balancing the other hills

When a village hill is detailed, the slopes around it need the same kind of life, or the village reads as
the only lived-in place. Draw it as flat shapes in the scene's greens; never texture the mountain itself.
Each element lies `on` a bank, a plain (`[x, t]` positions), a foreground crest, or a ridge layer:
`"ridge:near"`, `"ridge:<index>"` (clipped to the part of the layer no nearer ridge hides, drawn before every
bank in front of it).

- **`wood`**: many packed, overlapping crowns filling two or three lobes that lie along the slope, dense
  inside and fraying into single trees at the edge; one flat body, a lit rim on the sunny side, a darker foot.
  `lobes: [[x, dy, rx, ry, tilt?], ...]` (dy below the ground line; tilt defaults to the slope),
  `crown` (frame units), `leaf` (seasonal: `{"autumn": "dry", "winter": "winterBare", "default": "deep"}`),
  `density` (4.2), `fringe` (0.7), `kind: "conifer"` (each crown a narrow spire: plantations, fir and pine
  woods; round crowns in a dark conifer leaf read as a speckle of dots). One big wood, one middle, one small:
  never a row of equal woods.
- **`meadows`**: irregular, round-ended patches lying along the slope. `patches: [[x, dy, rx, ry, kind,
  amount?, tilt?], ...]`, kind `hay` (warm, light), `pasture` (cool), `rough` (deep), `dry`, `green`
  (irrigated) or an ink key; each is the ground's own colour moved toward that tone, so it keeps its place at
  every hour. Left out under winter snow (`"winter": true` keeps them). Keep patches flat on a plain
  (ry a third of the plain's depth step), or they read as ponds.
- **`scrub`**: a belt of shrubs just under a crest, its top a run of small crowns (`from`, `to`, `top`,
  `bottom`, `crown`, `leaf`).
- **`grove`**: small groups of hand-cut trees, `at: [[x, dy, n], ...]`, `kind` `round` / `birch` / `poplar` /
  `cushion` (sage, thyme), `h: [min, max]`, `spread: [sx, sy]`, `leaf` (a key or a list). Broadleaf trees
  stand bare in winter only where the composition has a `winterGround` (a temperate winter).

Failures to avoid: one big polygon per wood reads as a leaf; a single strip down the fall line reads as a
caterpillar; too few crowns for the area reads as dots; lens patches with pointed ends read as stripes;
hazed far woods read as speckle; a wood on a far slope that runs behind a nearer bank gets cut off by it
(put it `on` the nearer ground instead).

**Grounded skylines.** A `skyline` layer can also stand its buildings on a bank or plain (a city district
on a slope; for villages and towns use `town`, above). A layer with
`on` stands each house on that bank or plain instead of the flat base line:
```json
{ "type": "skyline", "name": "gergeti-houses", "on": "gergeti", "lights": 0.12,
  "tones": [["wall.stone", 3], ["wall.concrete", 1.6], ["wall.cream", 0.8]],
  "roofTones": { "winter": [["snow", 5], ["roof.rust", 0.6]], "default": [["roof.rust", 3], ["roof.green", 2], ["roof.blue", 2], ["roof.tin", 2.5]] },
  "pitch": [0.3, 0.5],
  "layers": [
    { "from": 640, "to": 860, "metres": true, "scale": 3.4, "sink": [0, 4], "height": [4.5, 7], "width": [6, 10], "gap": [-3, 1.5],
      "haze": 0.12, "roofs": { "flat": 0, "setback": 0, "boxes": 0, "slant": 0, "mast": 0, "crown": 0, "twin": 0, "gable": 0.4, "hip": 0.35, "saddle": 0.25 } },
    { "from": 700, "to": 800, "metres": true, "scale": 3.4, "sink": [-15, -10], "height": [4.5, 6.5], "width": [6, 9], "gap": [-1, 4], "haze": 0.14, "roofs": { ... } }
  ] }
```
A grounded layer also takes `profile` (heights by x, as on a flat base), so a district of towers on a plain peaks
where the real towers are (Quito's La Carolina, `tools/scenes/rucu_city.py`). Never stand a city that lies across a
plain on a fixed base line near the horizon: a plain point at y is eye height x fy / (y - horizonY) away, so a base
line at the horizon is infinitely far. Stand it `on` the plain at its real distance and size it from the town's
house there (tower = house x (metres / 7)^0.75).
- `on` (element or layer) names a bank or plain; on a plain give the layer's `t`. Each house stands
  at the ground's lowest point under it, sunk by `sink: [min, max]` (negative lifts a row up the
  slope behind, onto the ground drawn there), and its height is measured from the uphill side.
  Each house is its own depth item, so trees on the same ground stand in front of the houses above
  them and behind the ones below. Layers in one element make terraces: vary `sink` and `from/to`.
- `metres: true` reads `height`, `width` and `gap` in metres at the ground's scale (`scale`
  overrides a bank's default). `homes: true` lights one window on some floors at night instead of
  a tower's window grid (one- and two-storey houses).
- Pitched roofs are roof kinds in `roofs`: `gable` (the gable end toward the viewer), `hip` (the
  eave side of a hipped roof, the hip away from the light in shade), `saddle` (the eave side of a
  gabled roof). Zero the city kinds explicitly, since they have default weights. `roofTones`
  (weighted, may be seasonal; `snow` is a valid tone) colours them, `pitch` sets their slope.
- Keep a town in the middle distance. Flat-toned houses read as massed roofs far away and as big
  boxes near the viewer (Metepec's near clusters were pulled back to t 0.46 for this). Mix tree
  clumps in among the rows, some behind, some in front.
- Check that nothing at a later `fore` stage paints over the ground a town stands on: a fore-stage
  bank drawn over mid-stage rows hides the whole town, trees included (Ararat's old `townground`).

**`landmark`**: one named asset (`asset` or `kind`: torii, chorten, church, minaret,
monastery, gergeti, darchor) at `x` on a bank or plain, `h` frame units tall (or `scale`).

**`boats`**: `{"lanes": [{"asset": "boat/ferry-a", "y": 712, "size": 9, "period": 230,
"reverse": false, "offset": 0}]}`, sizes by distance (farther lanes higher and smaller).

**`plan`**: flat built shapes lying on a ground, in frame coordinates, drawn right after the ground and before
anything standing on it, clipped to its visible part: pools, basins, paved courts, brick terraces, steps.
`{"type": "plan", "on": "gardens", "shapes": [{"ink": "water", "mix": ["sky1", 0.18], "points": [[x, y]...]}]}`
(`ink` is a theme ink; `"ground"` as an ink or a mix means the ground's own colour). Work out the perspective in a
generator: for an eye at h metres, y = horizon + (h - z) * fy / D and x = vanish + X * fx / D for a point X metres
across, D ahead and z up (fx, fy: the projection's px per radian). Sigiriya's water gardens are the reference
(`tools/scenes/sigiriya_garden.py`): a laterite path, sunken brick pools showing their far wall and a strip of
water, brick pavilion bases at the entrance, all at one eye-level scale with the trees on the same plain.

### Rocks, cairns and flags (everything that hangs is held)

**`rocks`**: boulders `at: [[x, scale], ...]` on a bank (or `[[x, t, scale]]` on a plain), or
`n` random ones in `from`/`to` with `scale: [min, max]`; `sink` (number or `[min, max]`)
spreads them in depth below the bank line.

**`cairn`**: stacked boulders of decreasing size, slightly off-axis (`stones: [[scale,
offset]...]`, the board's five by default; `size` scales it, `sink` pushes the base into the
ground). Its top is an anchor named `name` (default `"cairn"`). `stone` swaps the boulders for
one rock asset stacked by its own height (`"rock/flat-stone-a"`: Elbrus's dark volcanic slabs,
`"rock/flat-stone-b"`: Everest's grey moraine slabs), so two peaks' cairns never share a shape.
Peaks give each place its own rock shapes: `rock/volcanic-slabs-a`, `volcanic-slab-b` (Elbrus),
`moraine-blocks-a` (Everest), `nunatak-a` (Vinson, a dark outcrop rising from a snow ramp).

**`pole`**: a prayer-flag pole steadied by two stones (`scale` 42, `rotation`); its tip is an
anchor named `name` (default `"pole"`). The stones take the pole's scale x 0.19 / x 0.14, which makes
them 2-3 px on a pole drawn at a small px/m; `stones` (opt-in, px per metre) sizes them with their
neighbours instead (the 1.1 m stone at `stones`, the 1.6 m one at x 0.74): on the house rule,
`stones` = the ground's house-equivalent x 0.226.

**`flagStrings`**: `{"strings": [{"from": "cairn", "to": "pole", "sag": 70}, {"from": "cairn",
"fromOffset": [3, 4], "to": [1540, 960], "sag": 40}]}`. Each end is an anchor name or a point
**outside the frame** (x < 0, x > 1600 or y > 900). Any other end makes the builder drop the
string (listed in `SceneModel.skipped` as `flags.unsupported`). `fromOffset`/`toOffset`
(at most 5 units) ties a string a little lower on the stone or shaft. Flags flutter along a
catenary, each at its own angle, with gusts. A cloth is `size` px per metre of cloth (default 115)
and hang `spacing` apart; the opt-in `sizeTo` sets the size at the `to` end (linear along the
string), so a string running away from the viewer shrinks with distance (absent = one size).

### Other

`kites` (kitesurfers on the water: `lane` y values, `x: [from, to]`, `count`, `height` of the kite
above the rider, `size`, `period`, `reach`), `headlamps` (`every`: climbers' lamps along the trail at night, with a small halo), `grass` (swaying tufts at the
bottom edge, `count`, `h`, `material`), and `feature` (`{"type": "feature", "feature": {...}}`
embeds one old landscape feature, such as a `rail` or `lavender` rows, for things the
vocabulary does not cover yet. Use sparingly and check it.)

## Art rules: human-made, not AI copy-paste

1. **One focal point.** The summit. Everything else leads to it or frames it. The mountain
   dominates: no tower, tree or cloud competes with the peak's silhouette.
2. **Foreground framing.** One big element cropped by an edge of the view (a tree, an acacia,
   a cairn), a near bank or crest, then the middle distance. The board's scenes all do this.
3. **Clusters with gaps.** Trees grow in clumps of different sizes (8, 3, 4, 2: never 4, 4,
   4, 4); houses gather in villages along a road with gardens and open ground between them.
   Leave empty space; emptiness is what makes the clusters read.
4. **Size by distance.** Scale from the depth (`plain` scales) or a deliberate `scale` per
   clump; farther = smaller, hazier, higher on the page. Nothing big in the far distance.
5. **Restraint.** About 20-60 placed assets in a lake or mountain scene, up to about 150
   in a village plain; a far shore is one silhouette plus about 30 crowns, never a carpet.
   The mountain gets a little block shading (one shaded face per real summit), never texture.
6. **Varied silhouettes.** Mix species and variants in a weighted table; let the season drive
   the colour (maples red in autumn, sakura pink in spring); a skyline steps irregularly with
   a few landmarks, flat tops mostly, rare masts and crowns.
7. **No uniform repetition.** No rows of identical shapes, no evenly spaced anything, no
   window stripes, no comb of equal snow streaks.
8. **No noise speckle.** A tree smaller than about 6 px in the app crop is noise: draw a
   band instead.
9. **No Lego.** No boxes in the foreground, no big beige blocks; a city across water is hazed
   and small, with its windows lit sparsely at night.
10. **Real things.** Local species and buildings only (no evergreens at Lake Kawaguchi,
    acacias and bananas at Moshi, lungta on a Khumbu cairn); clouds at their real altitude;
    reflections and glitter under the real sun or moon (automatic).
11. **Everything stands or hangs on something.** Strings end on anchors or off-frame; houses
    and trees stand on a bank or plain (the builder's ground check enforces it).

## Checklist for each peak

1. Read the mountain file (summit, water, horizon, layers) and the old landscape note: what is
   really in this view? Pick the board vignette closest to it (lake: `fuji.json`; plain with
   villages: `kilimanjaro.json`; high rocky viewpoint: `everest.json`; city: `victoria-peak.json`).
2. Write the composition: mountain options (snow cap present on every snowy peak), the near
   bank or plain, one framing element, 2-5 clumps or villages, a far band if there is a far
   shore, clouds at real altitudes, local birds.
3. Render the app crop at four hours and the seasons:
   ```bash
   summit-scene-snap --compare --card --peaks <id> --out DIR                # 6, 12, 18, 22 h, focus 0.66
   summit-scene-snap --compare --card --peaks <id> --season spring --out DIR
   summit-scene-snap --peaks <id> --hours 12 --size 1600x900 --out DIR      # the whole frame
   ```
4. Look at every tile as a harsh art director: *could this pass for an AI-generated
   copy-paste asset?* Check: focal point clear and visible right of the card; a framing
   element; clusters with gaps; no rows, stripes, speckle or Lego; snow cap calm with a few
   gullies of different lengths; night clouds soft; sun or moon glitter under the disc; no
   floating or unsupported things (`unsupported 0` in the tool's output); nothing in
   `skipped`; no `note` lines (foreground scale). Check the 22 h and 6 h tiles as carefully
   as noon: layers separate by value, greens and rock keep their hue, and windows glow.
5. Iterate until it is at least as good as the board. Run `swift test` (every composition is
   built at four hours and checked for grounded instances and supported strings).

## Tools

- `summit-scene-snap --compare [--card] [--focus 0.66] [--hours 6,12,18,22] [--season S]
  [--tile 640x410] --peaks a,b --out DIR`: one sheet per run, rows = peaks, columns = hours, at
  the Expedition crop (1280 x 820, summit at 66 %); `--card` shades the plan card's area. The
  full-size tiles are written next to it as `<id>-h<hour>[-season]-app.png`.
- `--focus F` and `--season S` also work for single renders and `--sheet`; `--no-scenes`
  renders the old landscape features for a before/after.
- `--dump` lists every placed instance, cloud and flag string.
- `--audit OUT.json` renders nothing: it dumps raw measures of every scene at the Expedition crop
  (1280 x 820, focus 0.5, noon): surfaces, every mid/fore item in drawing order (instances with frame
  box, metres, px per metre and foot profile; skyline blocks; towers; art polygons), the nearer ground
  each is painted over, and the trail at progress 0.05, 0.4, 0.95. `tools/overnight/measures.sh
  <worktree> <out.json>` builds it and writes the per-peak report (sizes after the small-things rule,
  floating feet, layering, trail breaks and jumps, asset reuse, detail per quarter) to compare branches.
  Each trail point also says whether it lies inside a middle-ground house/tree/structure outline (placed
  trees, houses, structures, city blocks, shrubs; town/wood art inked roof, wall or leaf) and whether the
  line of sight and the ridges alone would show it; a hidden stretch that only such outlines explain counts
  as `trail_hidden_by_art`, not as a trail break. Foreground items with `"stand": "front"` are sized as
  their own group (nearer than the crest's items), read from the scene files.
