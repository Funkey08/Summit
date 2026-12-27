# Woodblock (shin-hanga) renderer — Track F, night 2026-12-27

Each mountain is drawn from scratch as a shin-hanga style woodblock print, after Hiroshi Yoshida
(Matterhorn Day/Night 1925, Fuji and Himalaya series) and Kawase Hasui:

- **Key block**: a carved dark or coloured outline on the main forms whose width swells and thins
  slowly along the stroke (`View.keyline`), never a hairline.
- **Colour blocks**: flat polygon fills (`View.fill`), printed a fraction of a unit off register from the key.
- **Bokashi**: smooth graded wipes across sky, water, snow and foliage (`View.bokashi`, `radial`).
- **Limited palette** per time of day (one dict per mode in each peak script).
- **Paper**: a whisper of very low-frequency washi tone (`View.paper`), no speckle.

Shapes come from the 401-sample ridges in `extension/data/mountains/<id>.json` (1600x900 design frame);
the app crop (1280x820) is the frame scaled to 820 px high and centred, like the app. Wallpapers
(2560x1600) use a tighter frame window around the summit with room for a title in the sky.

Drawing happens at 3x (app) / 2x (wallpaper) and is downsampled with LANCZOS. Masks are cropped to their
bounding box (`M`), so a few hundred strokes cost seconds, not minutes.

## Run

```
cd prototypes/render/woodblock
nice uv run --with numpy --with pillow python fuji.py
nice uv run --with numpy --with pillow python matterhorn.py
nice uv run --with pillow python sheet.py fuji matterhorn   # 320x205 thumbnail sheet for review
```

Outputs go to `~/overnight-runs/summit/nights/2026-12-27/renders/f-woodblock/`
(`<peak>-h12.00-app.png`, `<peak>-h21.00-app.png`, `wallpaper/<peak>.png`). Deterministic (fixed seeds).
About 5 s per app image, 10-25 s per wallpaper; peak memory about 0.8 GB (wallpaper).

## Files
- `woodblock.py` — shared library (View, blocks, keylines, tree-crown shapes). `yoshida_cloud` prints each
  cloud from three blocks (shade mass with bokashi, lit lobe faces shifted up-left, a carved foot line) over
  `cloud_lobes`, which builds a different irregular lobe set per seed (off-centre dome, uneven lobes, an
  upper tier, trailing streaks). Give every cloud its own seed; never reuse one shape.
- `fuji.py` — Fuji from Oishi Park, Lake Kawaguchi: November snow cap, flank cloud belt, deciduous far shore,
  Japanese maple and susuki in front; noon, moonlit night, dawn wallpaper.
- `matterhorn.py` — Matterhorn from the Riffelsee: lit east face with broken snow ledges, north face in shade
  with couloir tongues and uneven rock buttresses, Riffelhorn crag, cotton grass; noon, night, alpenglow dawn.
- `kilimanjaro.py` — Kibo from Moshi: diagonal southern icefields, continuous cloud belt, farm belt with
  homesteads, dry field with tufts, laterite road, umbrella thorns, banana plants; noon, night, dawn.
- `everest.py` — Everest from Kala Patthar after Yoshida's Himalaya series: dark summit pyramid and
  plume, Nuptse and West Shoulder with ragged shaded aretes, snow spurs rising out of a three-tier sea of
  cloud with a shaded valley gap, cairn and prayer flags; noon, night (moon on the lit side), sunset wallpaper.
- `ama_dablam.py` — Ama Dablam from Tengboche: snow tooth with the hanging glacier (Dablam), granite
  facets on the stepped left arm, near spur of tawny grass and juniper (lowered by a fifth so the peak
  leads), the meadow with a chorten, prayer flags and a stone lodge; noon, night with lit windows and
  butter lamps, dusk alpenglow wallpaper.
- `table_mountain.py` — Table Mountain from Bloubergstrand: the data's vertical stretch flattened to 0.65 so the
  massif keeps its real 5.5:1 width, tablecloth cloud hanging in broad lobes, sandstone cliff band, city
  ribbon with the CBD towers, ships, breakers and black rocks; noon, night with city lights and a moon path, dusk.
- `half_dome.py` — Half Dome from Glacier Point: the sheer face and the buttress below it as one shade plane
  with water streaks, a lit crown block, the east shoulder's forest as two printed greens with a spire edge,
  Tenaya Canyon forest, overlook apron with railing and a manzanita mass framing the corner; noon, night
  (moon on the right lights the crown, headlamps on the cables), sunset alpenglow on the face.
- `denali.py` — Denali from Reflection Pond: broad snow massif with zigzag shade planes on each summit's left
  flank, front-range rock peaks rising into the snow's foot, brown foothills, tundra and braided river, the
  pond mirroring everything above the horizon (squeezed by 0.5 so the summit's mirror fits), a sedge bank;
  noon, night with a lit tent, dusk alpenglow.
- `rainier.py` — Rainier from Reflection Lakes: glacier dome with radiating glacier tongues over purple-grey
  rock, Gibraltar Rock's cleaver, Little Tahoma, a subalpine fir wall (spires, two greens, white snags; drawn
  70 px lower than the data so more mountain shows), the lake mirror (squeezed 0.4); noon, night with Camp
  Muir's lights, dawn wallpaper.
- `aoraki.py` — Aoraki and Tasman from Lake Matheson: the snowy pair in a dark V between a foothill and a
  podocarp forest wall, kahikatea spires of varied height on the far shore, the whole scene mirrored in the
  tannin-dark lake (unsqueezed), flax in the corner; noon, moonlit night, dawn wallpaper.
- `mount_kenya.py` — Mount Kenya from the Mackinder Valley: Batian and Nelion (split by the Gate of the Mists),
  Point John and Lenana as grey-brown rock towers with shade faces and snow only in couloirs, pale scree fans,
  olive moorland walls dotted with giant groundsels, a flat tussock floor with the stream, Shipton's Camp at
  the valley head (lit at night), groundsels, lobelias and silver everlasting in the foreground sized by
  distance; noon, moonlit night, dusk alpenglow wallpaper.
- `teide.py` — Teide from El Portillo: the cone printed 1.22x about its summit (true shape), winter snow in
  gully ribbons of uneven length, width and spacing, the pale Piton cap, Montana Blanca, a dark lava band with
  rust tops, the ochre floor with retama domes sized by distance, lava blocks and dry tajinaste spikes, the
  visitor centre (lit at night); noon, moonlit night, dusk wallpaper.
- Everest (c6): the summit pyramid is snow split into a lit and a shaded face with rock strata (not a dark cap);
  the cloud sea carries two cloud masses at different depths instead of rows of puffs.
- `kinabalu.py` (c7) — Kinabalu from Kundasang: the granite plateau with crenellated spires (slender ones by
  South Peak, a blunt knob at Low's Peak), shade faces, a few broad water streaks, a pale south-west slab, a
  zigzag rock foot with gully tongues into the dark montane forest and a cloud-forest fringe, farm hills with a
  cluster of tin-roofed houses (lit at night), a dry lawn with a road and a Norfolk pine; noon, moonlit night,
  sunrise wallpaper (the granite orange-gold, ref-1).
- c7 fixes: `wb.flat_bank()` prints Yoshida's flat-bottomed layered clouds (stacked slabs with a cut-flat
  base) and replaces puff lenses on Everest, Table Mountain and Ama Dablam; Everest's strata are thick broken
  bands to the skyline; Aoraki stands clearly above Tasman; Table Mountain's skyline is traced from ref-1 so
  Devil's Peak and Lion's Head frame the table; Ama Dablam's near spur is lower with a lit crest.
- c8 fixes: Everest's summit pyramid carries one Yellow Band from skyline to skyline (the short dark strata are
  gone); Kinabalu's towers rise up out of the plateau and forested spurs climb into the granite (no rock
  tongues hanging down); Ama Dablam's ice-shelf lens is left out; Table Mountain is framed tighter and taller.
  Clouds: Fuji, Kilimanjaro, Matterhorn, Denali, Rainier and Half Dome now print `wb.flat_bank` layered banks
  (Fuji's flank belt sits inside the cone); Matterhorn's snow ledges grow from the ridge edge; Mount Kenya
  loses its floating ledge flecks and crag dashes. Every script except teide.py honours `WB_OUT`.
- c9 fixes: Everest's valley is a cloud sea of overlapping billowed tiers (the flat sea read as a lake with cloud
  stickers) and its Yellow Band is broader, tilted and fades into the face; Table Mountain's table is bare grey
  sandstone (the tablecloth read as snow); Aoraki is re-traced as Tasman's pyramid beside Aoraki's long tilted
  summit ridge; Kinabalu loses the out-of-scale pine and its forest gets spur flanks; Fuji's lake mirror is
  squeezed per view so the cone and cap are mirrored; Teide's retama grow in stands;
  Ama Dablam's arm has one lit tower face; Matterhorn's cotton grass is in uneven clumps; Mount Kenya's last
  lobed cumulus is a layered bank. All scripts now honour `WB_OUT`.
- The c7-edited scripts (everest, aoraki, table_mountain, ama_dablam, kinabalu) honour `WB_OUT=<folder>` to
  render drafts somewhere other than the night folder (the folder needs a `wallpaper/` subfolder).
- Keylines are a darker shade of the neighbouring fill (navy-violet on snow, never black) and thin
  (about 1.0-1.2 px at app size), as in Yoshida's prints.
- `sheet.py` — review contact sheet (`python sheet.py fuji matterhorn kilimanjaro everest ama-dablam`).
- Nights (cycle 10): `woodblock.night_sky()` prints a three-stop indigo -> violet-blue -> moon-haze sky, and
  `woodblock.moon_path()` cuts the moon's glitter as one tapering broken path (never a ladder of bars). A night
  is designed, not the day darkened: the flank facing the moon is printed a value lighter than the shade side,
  and a few warm windows or lamps glow where people live (Fuji village, Hornli hut, Kilimanjaro farms).
- Moon paths (cycle 11): `woodblock.moon_column(..., fine=True)` prints the glitter as ONE continuous tapering
  column of fine rows with stepped broken edges, a faint body, a narrow bright core and a few edge glints (Fuji,
  Matterhorn, Table Mountain, Denali). The dash version still read as a ladder at app size; coarse rows with a
  wide core read as stacked slabs at 2x.
- `mount_whitney.py` (cycle 12) — Mount Whitney from Movie Road, Alabama Hills: the crest is hand-traced from
  the computed angles in references/mount-whitney/notes.md (the data ridge is soft humps): Lone Pine Peak nearer
  on the left, granite needles, Whitney's flat block, Russell's double top. Snow is a mantle under the plain crest
  with blunt couloir tongues (`snow_mantle`), the needles and the summit block stay bare rock; boulder heaps
  (`tor`) are flat two-tone pillows on a dark varnish ground; sagebrush as low domes. Noon, moonlit night (van
  window, headlamps), dawn wallpaper.
- Cycle 12: Kinabalu night has a moonlit lawn, a moonlit farm-hill rim and lit window panes; Matterhorn's
  Riffelhorn crag is lower and printed with stepped lit ledges (four nested blocks) in every mode.
- Cycle 18: Everest's cloud sea is three billowed tiers shaded by depth below each tier's own (smoothed) top
  (`everest.contour_wipe`), so no ruled bands sit between the rows; the Yellow Band is a thin stratum that bends at
  the summit spine, darker on the shade face, cut by two snow couloirs; flutes are printed lighter (`FLUTE_K`) and
  the summit plume widens downwind and fades into the sky (`PLUME_FAN`).
