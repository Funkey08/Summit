# golden-age: hand-composed vector travel posters

**Set rules and kit (2026-12-28, Track G):** `STYLE.md` is the binding style sheet (inks per time of day, grain of
detail with numbers, detail budget, night, motion marks); `galib.py` is the shared library (named ramps per time of
day, sky, clouds/belts, water/mirror/glints/streaks, forests by species, rock, snow caps, a building kit per culture,
settlements grown on tiers, people/animals/props, night lights, `mark(svg, name, group)` for moving layers,
`render_set` writing 1280, @2x and wallpaper); `_template.py` starts a new mountain; `mont_blanc.py` is the
reference scene (the eve version is `mont_blanc_eve.py`); `check.py` and `balance.py` measure every image and the set.
`export_looks.py <scene>` exports a finished scene to the app's layered format (`assets/looks/golden-age/<peak>/`,
summit-looks/2: back layer + one moving sprite per `galib.mark`, route from `trails.py`) and writes loop GIFs;
`check.py <scene>.py` lists soft radial glows still in a scene's source.
c3 library helpers for the audit's cross-set faults: `galib.cliff_face` (walls/crags/pillars as a few unequal
diagonal facets, never organ pipes), `galib.snow_edge` (calm lobed snow edge), `galib.moon_glitter` (sparse
moon glints; `poster.moon_path` now does the same), `galib.vary` / `galib.tussock` (seeded variation, no stamps);
check.py reports `stripes` and `repeats`.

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
  helper), the black summit pyramid with the Yellow Band and a torn wind-blown plume, a cloud sea with broad swells,
  a crest of angular boulders, the cairn and prayer-flag strings. Noon, night, dusk wallpaper.
- `ama_dablam.py` – Ama Dablam from Tengboche: the snow tooth with its stepped arms over granite ribs, the
  Lhotse-Nuptse wall at the left, the brown spur and fir forest across the gorge, the meadow with a chorten, the
  gompa's corner, birches and prayer flags. Noon, night (lit gompa), dusk wallpaper.
- `table_mountain.py` – Table Mountain from Bloubergstrand: the flat table (drawn at 0.72x the data height) under a
  tablecloth that hugs the skyline, the city ribbon, Table Bay with breakers, the beach and a restio dune. Noon,
  night (floodlit face, city lights), dusk wallpaper.

`poster.cumulus()` (cycle 2) is the shared cloud: lobes of varied size, a shaded mass with a lit mass offset toward
the light clipped onto it, so undersides are shaped; `aspect` widens the lobes, `flat` squashes the base.
`poster.cloud_mass()` (cycle 3) samples the lobes' upper envelope, rounds the cusps and tapers the ends, so the
cloud is one smooth outline with no visible circles (used by Kilimanjaro's belt, Everest's cloud sea, Ama Dablam).
- `half_dome.py` (cycle 3) – Half Dome from Glacier Point, outline drawn from ref-1 (the data ridge leans the
  face): the narrow dark north-west face with water streaks, the pale crown with exfoliation arcs ending on a wooded
  ledge, Clouds Rest behind, conifer groves and a dark forest band below, the overlook railing, manzanita and one
  Jeffrey pine. Noon, night (moonlit face, headlamps on the cables route), dusk wallpaper (alpenglow on the face).
- `denali.py` (cycle 3) – Denali from Reflection Pond: the broad white massif from the data ridge (0.6x vertical),
  low cloud belt, violet foothills, spruce tundra with a rust near band, a green sedge edge and a lit tent; the pond
  mirrors only the massif and foothills, lifted so the reflection starts at the waterline (a plain mirror showed
  mostly tundra). Noon, night (moon right, moonlit snow, glint, lit tent), dawn wallpaper.
- `rainier.py` (cycle 3) – Mount Rainier from Reflection Lakes: the broad dome from the data ridge (0.8x vertical)
  with glacier tongues and rock ribs at the snow line, Gibraltar Rock and Little Tahoma as the dark masses, a thin
  flank cloud, two walls of fir spires, the lake mirror, huckleberry thickets, lupine and one young fir. Noon, night
  (moon right, Camp Muir's lights high on the snowfield), dawn wallpaper. Cycle 4: the dome is drawn 1.2x larger
  about its summit and the fir wall pressed down, so the mountain fills the upper half.
- `aoraki.py` (cycle 4) – Aoraki and Tasman from Lake Matheson: the Divide from the data ridge drawn 1.35x about
  Aoraki's summit, a narrow snow band only on the high peaks over blue-grey rock, bush-clad foothills forming the V,
  the forest wall with emergent kahikatea, a tannin-dark lake mirroring sky and peaks, harakeke flax. Noon, night
  (moonlit snow, the moon's disc mirrored), dawn wallpaper.
- `mount_kenya.py` (cycle 4) – Mount Kenya from the Mackinder Valley, peaks drawn by hand from ref-2/ref-3:
  the Batian-Nelion block of columnar rock with ice in the couloirs, smaller spikes and Lenana, a pale scree apron,
  the moorland bench, Shipton's Camp, giant groundsels (shaggy trunks, cabbage rosettes), lobelias, Helichrysum.
  Noon, night (moon left, headlamps to Lenana, lit bunkhouse), dawn wallpaper.
- Cycle 4 fixes: Half Dome's face is broad and leaning with a short face against a wide rounded crown (no
  concentric arcs); Fuji's maple is a small corner accent (0.46x, cut by the frame).
- `teide.py` (cycle 5) – Pico del Teide from El Portillo, cone drawn by hand from ref-1/ref-3 (two-step top: La
  Rambleta shoulder and the pale Piton tip), December snow as a ragged cap breaking into long radial fingers (denser
  on the shaded north-east face), pale Montana Blanca at its left foot, a lumpy rust-topped lava band, an ochre
  lapilli floor with retama domes, dry tajinaste spikes and rust scoria blocks. Noon (sun off-frame left), night
  (moon left, one light at the Altavista refuge, lit El Portillo centre), dawn wallpaper.
- Cycle 5 fixes: Rainier's crest is lifted onto a broad convex dome (`dome_pts`), its shade bounded by a stepped
  curving glacier edge plus leaning cleaver shadows, Gibraltar Rock a ragged band; Aoraki's Divide 1.7x with a
  deeper snow band and lower foothills/forest; Denali raised 1.2x about its summit with rock wings, a stepped
  diagonal shade (`facets_zig`) and a mirror about the real shoreline.
- `kinabalu.py` (cycle 6) – Mount Kinabalu from Kundasang: the data ridge 1.15x about Low's Peak's foot and shifted
  left, a granite crown of towers (never above Low's Peak), leaning shade planes, the pale south-west slab, water
  streaks, forest belt and spurs, terraced farm hill patches with rain shelters, a coloured tin-roof town at its true
  1 km size, near houses, a road, Araucaria and a Caribbean pine. Noon, moonlit night with town lights, gold dawn
  wallpaper. No cloud belt (drawn at this size it read as a snow mound).
- Cycle 6 fixes: Teide's snow lies in uneven gully groups (wide bands, hairline streaks, streaks starting below the
  cap); Fuji's maple whole inside the frame (0.36x) with silver grass sized by distance; Half Dome's pine in from the
  edge.
- `toubkal.py` (cycle 7) – Jbel Toubkal from Imlil in December: the data ridge raised about the summit with low
  crest teeth, rock shaded spur by spur (`denali.spurs`), snow cap and couloir ribbons; the valley sides pressed
  down into an ochre V with junipers, Aroumd tiered on its spur, the Kasbah on its knoll, winter terraces with bare
  poplars and walnuts, the Mizane boulder bed. Noon, moonlit night (lit Kasbah and village), rose dawn wallpaper.
- Cycle 7 fixes: Denali's snow shaded spur by spur (`spurs`) instead of folded planes; Rainier's glaciers as
  tapering tongues between cleavers with lit faces; Aoraki raised by a bell about its summit (`focal`) so it is the
  one focal peak; the random pale ripple bars removed from every lake (moon paths kept).
- `mount_whitney.py` (cycle 8) – Mount Whitney from Movie Road in winter: a skyline hand-traced from the photos
  (Lone Pine Peak's pyramid left, the needles and Whitney's flat block centre-right, Russell right), one snow band
  under each crest with blunt tongues (`snow_band`), buttress shade running through rock and snow, the Alabama Hills'
  boulder piles shaded as one crescent per block, sagebrush, Movie Road. Noon, moonlit night with headlamps on the
  route and a camper's light, alpenglow dawn wallpaper.
- Cycle 8 fixes: Denali's face as varied flutes with two broad shaded faces (`flutes`); Rainier's dome lower with
  fewer, broader cleavers at varied heights; Toubkal's couloirs at uneven gaps and leans, its rock shaded by `flutes`.
`contact_sheet.py big <peaks...>` writes a 640-px noon/night/wallpaper sheet per peak for review.
- `robson.py` (cycle 12) – Mount Robson from the visitor centre: a skyline hand-traced from the viewpoint photo
  (steep west ridge, blunt snow summit, long level shoulder, drop to the east); the banded face drawn twice (lit,
  then shade clipped to four buttress faces) so the beds run on through the shade; each band's snow ledge thins with
  depth below the skyline and tapers out by a smooth noise (no floating dashes); valley walls with a spruce treeline
  climbing into grey rock; tawny meadow, fireweed drifts, the milky Robson River, the gabled visitor centre and a
  split-rail fence, all sized by distance. Noon, moonlit night (lit visitor-centre windows), dusk wallpaper.
Set `GA_OUT=<dir>` (with a `wallpaper/` subdir) to render drafts somewhere other than the night folder.

**Matterhorn clean-up (art/golden-age-matterhorn-clean, from g-details-b, the user's standard):** the Hornli hut is
gone; the Swiss flag waves on a slender white pole (`matterhorn_anim.swiss_flag`, 12 frames); the chimney smoke is a
billowing ribbon (24 frames); the cotton grass sways (24 frames each); the red Gornergrat train (two cars) climbs a
rack line cut into the right-hand slope, out from behind a shore knoll with larches, and leaves the frame; lake
ripples drift; north-face snow ledges start inside the face; moraine snow lies as tongues; no black cracks on small
stones. `matterhorn.ANIM` holds each frame mark's phase (u = 0 is the still), `matterhorn.FRAMES` their frame counts.
`export_matterhorn_look.py` writes the app look: frames sprites, the train and its tinted reflection on `path`
motions (36 s loop), and two occluder layers (`train-front`, `mirror-front`) found by drawing the train's swept band
in magenta (`matterhorn.PROBE_TRAIN`) and keeping the band pixels the probe leaves unchanged.

Run (deterministic, ~1-3 s per image, well under 1 GB):

    nice uv run --with numpy --with pillow --with skia-python python fuji.py
    nice uv run --with numpy --with pillow --with skia-python python matterhorn.py

Outputs go to `/Users/fmava/overnight-runs/summit/nights/2026-12-27/renders/f-golden-age/`
(`<peak>-h12.00-app.png`, `<peak>-h21.00-app.png` at 1280x820, `wallpaper/<peak>.png` at 2560x1600).
cairosvg is not usable here (no system libcairo), so skia-python is the rasteriser.
