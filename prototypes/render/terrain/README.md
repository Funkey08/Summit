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
- sky (cycle 4): ONE smooth gradient per image (`sky_gradient`): the sky inks as stops from the lowest
  open skyline to the frame top, joined by a monotone cubic (no kinks at the stops), with a soft moon glow
  at night, and +-1 LSB triangular dither on sky and water so 8-bit steps never show (the earlier 3-4
  flat bands read as unfinished stripes to blind reviewers). `sky_grad`/`sky_stops` set it per style;
  night adds ~80 small stars and a moon placed by composition (`moon_xy`), with a broken moon path on water;
- `moonlit(style)` (cycle 4): the shared designed-night palette (blue-teal sky, cool off-white moonlit
  snow as the lightest value, near-black blue forest/rock, warm windows as the one accent) instead of
  each peak's day tinted violet;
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
- `ribs` (Everest): snow above the line, rock on steep walls (and optionally convex ribs from DEM
  curvature). At 30 m resolution the curvature ribs come out as rounded patches, so cycle 4 turns them
  off (rock only on walls > 60 deg + the summit pyramid above 7,950 m).

Table Mountain (`table_mountain.py`): from Bloubergstrand across Table Bay; the sea is the lake rule with a
probe in the bay and a weak mirror (`water_mix` ~0.9), a sand/wet-sand/foam beach as the foreground, and the
city as a ribbon of warm windows on low ground 12-24 km out at night. Exaggeration 1.15x (stated).

Cycle 6: `shade_clean` (land rules) turns compact shadow regions under `area` of the frame (elongation <
`elong`) to the mid tone, and with `lit_area` also compact lit blobs, on the materials in `mats` (default
snow). With a sun that rakes across the real faces (Everest 235/48, Ama Dablam 225/45) light and shade then
follow ribs and faces as long facets instead of rounded camouflage patches. Half Dome (`half_dome.py`, from
Glacier Point) uses it on granite (`mats=[T.ROCK]`); Denali (`denali.py`, from Reflection Pond, fov 17,
stated) uses a low north-east summer sun and swings the moon's light onto the north faces (`moon_spread`).

Cycle 7 (all opt-in, other peaks byte-identical): `forest_smooth` (land rules; `mat` FOREST or GRASS) turns
per-pixel forest/fynbos into a few large stands (box vote over `k` of the width, holes filled, stands under
`min_area` dropped); `tone_smooth` (box vote of light/shade on `mats`) gives cliffs 2-3 clean faces;
`snow_above` keeps a summit dome white; style `shadow_tilt` slants a dusk earth-shadow line. Used by Half Dome,
Table Mountain and Rainier (`rainier.py`, from Reflection Lakes: rib-rule cleavers, fir-spire crest drawn along
the forest's top edge, forest squeezed for a wide lake mirror, alpenglow wallpaper).

Cycle 8: Half Dome is repainted after the label render (`half_dome.recompose`, per-time `RECOMP_P`): the dome
zone keeps its own voted light/mid/shade in granite inks, the other walls and the far Sierra become one or two
flat inks each, and the forest is ONE dark band along the bottom with a seeded conifer-tip edge. Framing fov 28.

Cycle 9: Half Dome's dome is three straight-edged planes anchored on the summit (`recompose` `geom`: the sheer
north-west face strip, the crown above a diagonal, the shoulder; tones per time of day), replacing the voted
shade that drew a curving ghost. `forest_smooth` takes an opt-in `open` (disk opening, fraction of the width)
that removes thin tongues of a stand (Table Mountain's hooked fynbos spur); Table Mountain's cliffs are darker
with less haze. Denali (fov 20, summit 0.47/0.42) and Rainier (fov 56, summit 0.50/0.27) are reframed wider so
sky shows on both sides. Kilimanjaro's cloud belt is drawn as long scalloped banks (`cloud_belt`, default on)
instead of rows of puffs. Rainier gets an opt-in `rock_runs` label key (keep the middle part of wide rock runs
above a height), which melts small round rock patches on the summit ice. Other peaks are byte-identical (the new
keys are opt-in or per-peak).

Cycle 10: Kilimanjaro's cloud banks sit in the forest behind a nearer ridge (`cloud_feet`, default on; thinner
banks). Half Dome's `geom` takes an `organic` block (`ORGANIC` in half_dome.py): bowed face edge, sagging crown
arc, a darker lower third on the face and tapering water streaks. The moon path on water (terrain.py) is one
continuous tapering path of staggered dashes (`moon_path_style`, default "broken"; "bars" gives the old ladder).
Cycle 17: `moon_path_style="shimmer"` (Fuji, Matterhorn, Rainier, Table Mountain nights) scatters a few faint thin
dashes wide under the moon instead, so no vertical column reads as a white conifer at thumbnail; Aoraki has none.

Cycle 11: Kilimanjaro's banks are billows of varied size (`cloud_billow`, default on), each lit only in a sun-side
crescent over a half-lit rim, the lower billows dimmer. Rainier's night takes its moonlight from the day's side
(`moon_spread` 190), so the dome reads as moonlit snow instead of dark blotches.

Cycle 12: Aoraki from Lake Matheson (`aoraki.py`). Exaggeration 1.3 puts the lake ~12 deg below the summit, out of
frame; `aoraki.fold` casts a taller frame and compresses every row below the Divide's foot so the forest and lake
fit (then `squash` widens the lake as for Rainier). Kahikatea spires use `rainier.spires` with opt-in `hr`/`gap`/
`forest_col` (colour from the column's forest, not the water below) and are mirrored about the shore
(`aoraki.mirror_spires`). `ripple_every` (style, default 60) thins the lake's ripple strokes. Kilimanjaro's belt
values live in `kilimanjaro.BELT` (uneven gaps, height wander, thickness, `seat` = share hidden by the nearer ridge).

Cycle 13: Kilimanjaro's belt lies on the mountain's flank (`BELT` alt 2,900-3,500 m at 22 km, `feet=False` = no
nearer ridge, so the forest slope shows below it; `rag` ragged underside, `lift_cap` + `smooth` round the lobe cusps,
`envelope` slow swell, `body` = thickness under the lumps); `FRAME` fov 26 / summit_x 0.52 shows the east shoulder.
Matterhorn: `matterhorn.NearFlat` (opt-in via `NEAR`, poster licence) wraps the DEM so ground within `d1`..`d2` m of
the eye is scaled toward the lake level by `k` (the Riffelhorn wall frames instead of filling a third of the frame);
`cottongrass()` (`COTTON`) draws clumped heads at varied depth instead of heads on blade tips. Everest: flag strings
ending on the crest tie to a stake in a stone pile (`flag_stake`, default on). Fuji noon: deeper sky, lighter cap.

Clean-up: everything is a label image rendered at 2x (1.5x for wallpapers),
mode-filtered, then every region under ~65 final pixels is merged into its
nearest large neighbour (`despeckle`), and only then coloured and downsampled.

## Run

    cd prototypes/render/terrain
    nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python fuji.py
    nice uv run --with numpy --with pillow --with scipy --with tifffile --with imagecodecs --with pyproj python matterhorn.py
    # same for kilimanjaro.py, everest.py, ama_dablam.py, table_mountain.py, half_dome.py, denali.py, rainier.py, aoraki.py

`app` / `wall` arguments render only the 1280x820 noon+night pair or the
2560x1600 dawn/dusk wallpaper. Output: `$TERRAIN_OUT` (default `overnight-runs/summit/nights/2026-12-27/renders/f-terrain/`;
set it for the afternoon folder `nights/2026-12-27-pm/...`).
About 10-45 s per peak for all three images with a warm DEM cache, peak memory ~650 MB.

Vertical exaggeration: Fuji 1.3x (the app uses ~1.18x), Matterhorn 1.0x (none).

## Cycle 14: indigo moonlit nights

`terrain.moonlit()` now returns `moonlit_indigo()` (env `TERRAIN_NIGHT=teal` gives the cycle-4..13 blue-teal
night back): indigo-to-violet sky with a lighter horizon band, the moon scaled by `moon_scale` (1.7) with a
pale `halo2` ring over the glow, moonlit snow (238,240,252) the lightest value, shade snow deep blue,
rock/forest violet-black. Per-peak night `pal` overrides (Everest, Half Dome, Table Mountain, Kilimanjaro clouds)
were retinted to the same hues. New opt-in keys: `snow.radial` (radial gully stripes around the summit:
`n`, `amp` m, `sharp`, `twist`, `seed`; Fuji) and `shade_clean.mid_area` (compact mid-tone holes in lit snow ->
lit; Everest night). Everest: fov 37, summit_x 0.42; its night is lit from the noon's south-west side.

## Cycle 15: night value structure, Everest noon snow

- Half Dome night: `recompose` takes an `inks` override per time of day; at night the canyon walls are one deep
  indigo and the High Sierra a mid violet, so the moonlit face and the shoulder are the two light planes.
- Table Mountain night: the sandstone `rock` inks lifted (shade face a clear mid violet) and the city ribbon
  denser (`lights` n 320, 24 clusters). Lower `tone_edges` (0.25/0.5) were tried: blotchy, not kept.
- Kilimanjaro night: belt `cloud` inks with a wider step (lit rims (178,180,228) over a deep (66,68,128) body).
- Everest noon: `snow` mid/shade inks bluer and darker, so the big faces read as light / half-light / shadow.
- Tried, not kept: a deeper Fuji forest ink at noon (the haze washes it out; no visible gain).

## Cycle 16 (Aoraki audit fixes)
- Lake: `ripple_every` 1e9 (no ripple strokes) and `moon_path=False` at night: Lake Matheson is a mirror.
- Shore: `aoraki.canopy` draws rounded podocarp crowns (lognormal sizes, uneven heights) along the forest
  crest; `rainier.spires` only for a few kahikatea (gap 0.03-0.11 H).
- Snow: `shade_clean` area 0.004 / lit_area 0.002 (was 0.03 / 0.012, which flattened whole faces into one
  mid-tone mass). Looser `ribs` rules (walls 36 deg, ribs 26 deg) turned Aoraki to bare rock: not kept.
- Front ranges: `treeline` 1700, `forest_slope` 75: the white Divide sits in a dark bush V (ref-1).
- `rock_flat_deg` (new, opt-in in `terrain.labels`): rock regions on snow whose long axis lies within N deg of
  horizontal become snow (a flat sliver across a saddle read as a floating strip). No other peak uses it.
- Dusk snow mid ink (250,212,192): no rose double-print edge along the lit faces.

## Cycle 18 (Kilimanjaro middle ground)
- `kilimanjaro.midground` (style key `mid`): under the belt, the montane forest as one dark band (top follows the
  belt's smoothed underside, seeded crown tips), then two foothill spurs (`RIDGE_GEO`, each with a `fall` x range
  where its crest dives below the plain) that cross; optional lit step under each crest (`rims`, thicker on
  `rim_side`, from `rim_from`). Noon steps forest -> green spur -> olive scrub -> ochre plain; night lights only
  the moon side (right) and the plain; dawn warm rims on the east.
- Plain acacias at one scale (size 0.40 x (y - 0.815) H); a few flat shadow lanes on the plain (`lanes`); by day
  and dawn small hamlets (`village` = wall, roof inks) among row-sized acacias at the night's light groups.
- `grass_rock_below` (new, opt-in in `terrain.labels`): rock below that height becomes GRASS (Kilimanjaro 4000:
  no purple patches on the low moorland). No other peak uses it.

Evening 2026-12-27, cycle 1: place colours and cultural motifs.
- Each flagship file ends with an "evening cycle 1" block that overrides DAY/NIGHT/DAWN (DUSK) inks with the
  place's own colours (Fuji: red-brown scoria, spring greens, jade lake; Matterhorn: meadow greens, grey-ochre
  gneiss, turquoise tarn; Kilimanjaro: red-brown lava, montane green, tawny savanna; Everest: brown/ochre moraine
  crest) and adds a `cult` ink dict per time of day, then wraps `extras` (`_base_extras`) to draw motifs.
- `motifs.py`: flat screen-print shapes standing on a ground line (sizes as fractions of H): `knoll`, `pagoda`,
  `jp_house`, `blossom_tree`, `conifer`, `chalet`, `chapel`, `round_hut`, `thorn_fence`, `giraffe`, `elephant`,
  `chorten` (returns its spire top for flag strings), `yak`, `stone_lodge`, `flag_string`.
- Fuji: Chureito-style pagoda + cherry blossom on a headland, low tiled roofs on the right shore. Matterhorn:
  Valais chalets, a white chapel and larches on a meadow knoll. Kilimanjaro: Maasai boma, giraffes, elephants.
  Everest: chorten at the flag pole (strings tied at its spire), stone lodge, yaks. Table Mountain noon:
  sandstone/fynbos colours, kitesurfers and a lifeguard hut (night/dusk unchanged). Half Dome noon: warm granite
  and pine greens (night/dusk unchanged).

Evening cycle 2:
- App trail export (`trail_export.py`, format summit-trail/1): runs each peak's own main() for the noon (to scratch;
  byte-identical to the published noon, so the camera is the poster's), turns the data route (frame px in the app
  projection + elevation) back into az / angle / ground point, and projects it through the poster camera (incl.
  the lake squash row map). Writes `<peak>-trail.json` (1280x820 px + t) and `<peak>-trail-mask.png` (mountain land
  within 2.5 km of the route, minus sky, water, whatever the peak's motifs/banks/clouds paint, minus a corridor along
  stretches a nearer ridge hides) plus a check image per peak. Re-run after any noon re-render.
- Everest: sun 213/36 + raised tone edges split the wall into faces. Kilimanjaro: heath browns, a heath zone below
  3,700 m, exaggeration 1.3. Fuji: far-shore fields, wooded knolls, house clusters (`fuji.lowlands`). Ama Dablam:
  Tengboche (`motifs.gompa`, chorten, flags, rhododendron, yaks, lodges). Table Mountain night/dusk: ships, hut,
  kites. Half Dome and Rainier night/dusk: the noon's conifers / wildflowers in each time's inks.

## Evening cycle 3 (c21)
- `trail_export.ROUTE` per-peak rules: `hide_below_t` (t or "last_run": every stretch before it black, so the line
  starts where the path comes into view on the hero) and `show_from_t` (summit stretch white on the hero's land even
  when the cast hides it). Everest 0.92, Ama Dablam last_run, Denali show 0.94, Half Dome show 0.985, Mount Kenya
  0.93. Check images are now made over the noon AND the night (`-night.png`).
- New peaks `mount_kenya.py` (Mackinder Valley; matterhorn.NearFlat lowers the near walls; rock pipes, groundsels,
  lobelias, Shipton's Camp), `teide.py` (El Portillo; retama, tajinaste rojo, lava blocks, El Piton cap),
  `kinabalu.py` (Kundasang; vegetable beds, tin-roof clusters, Araucaria).
- Table Mountain `city_bowl` (noon + dusk): flat facades on the night lights' own ground. Everest night: deep indigo
  snow, `lamp` glows on the crest only. Fuji night: automatic window specks off; the lowland houses carry the lights.

## Evening cycle 4 (c22)
- Whole-land repaints after the label render: `kinabalu.repaint` (contour terraces = floor(h / 16 m) rows x 7%-W
  parcels, forest stands in gullies/on ridge tops with crown edges, montane slope 2 inks x 3 distance zones, granite
  crown voted with a tall narrow kernel, stretched 1.6x about its foot with jagged spires), Teide cone banding (flow
  crests, soft gullies, pumice band 3380-3560 m), Mount Kenya moor depth zones + tussocks + groundsel stands + stream
  with a sedge ribbon. Teide's TF-21 road and cars; Table Mountain's city blocks taller.
- Trail export: a peak that repaints land sets `sc.paint_base` (the image after the repaint, before motifs) so the
  mask does not treat the repaint as a motif; Kinabalu sets `sc.crown_warp` and `trail_export.warp_mask`/`warp_y`
  move the mask and route points with the crown stretch.
- Night moons moved right of the title area (x 0.84-0.86) on seven peaks.
