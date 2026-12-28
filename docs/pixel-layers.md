# Pixel layers (`summit-pixel-layers/1`)

The format the app reads to show a mountain in the Pixel look. Mountains are authored in Python (pixlib,
`prototypes/pixel/set/<peak>.py`) and exported to this format; the app only composes layers
(`PixelLayerScene` in `SummitPixelTheme`), so a new mountain is a new folder, never new Swift.
Reference exporter: `prototypes/pixel/export/board_fuji_export.py` (board Fuji -> `assets/pixel/fuji/`).
Reference compositor: `compose()` in the same file (the Swift loader does exactly this).

## Where

`assets/pixel/<peak-id>/`, next to `assets/scenery/`. Why there and not `extension/data/`: these are binary art
assets the Mac app bundles like the block look's SVGs; `extension/data/` is JSON shared with the Safari extension,
which never draws the pixel look. The app shows the Pixel look for a peak only when this folder exists
(`PixelLayerScene.exists(at:)`); otherwise it stays on Colour Block.

```
assets/pixel/fuji/
  palettes.json            keyframe palettes, which layer set each uses, phase -> keyframe
  noon/                    one layer set = one index layout
    motion.json            fps, loop length, colour cycles, the stack (back to front)
    layers/sky.png ...     static layers, 320x205
    sprites/birds.png ...  sprite sheets (frames side by side)
  night/ ...
```

## Pixels

- Every PNG is **8-bit indexed** (colour type 3, bit depth 8), **non-interlaced** (PIL `Image.fromarray(a, 'P')`
  then `save`). Only the indices matter; the PNG's own palette is a preview and is ignored.
- Index **255 is transparent** in every layer and sheet (`palettes.json` `transparent`). Palettes therefore hold at
  most 255 entries (the style asks for 32-48). No alpha, no partial transparency.
- Canvas: `width` x `height` art pixels (320 x 205), shown at an integer scale (x4 = 1280 x 820).

## `palettes.json`

```json
{
  "format": "summit-pixel-layers/1",
  "width": 320, "height": 205, "transparent": 255,
  "default": "noon",
  "keyframes": {
    "noon":  {"set": "noon",  "colors": ["8fb8d8", "..."]},
    "night": {"set": "night", "colors": ["0f1a2e", "..."]}
  },
  "phases": {"night": "night", "blue": "night", "dawn": "noon", "goldenAM": "noon", "day": "noon",
             "goldenPM": "noon", "dusk": "noon"},
  "sweep": null
}
```

- `keyframes`: name -> `colors` (index i = `colors[i]`, `rrggbb` hex) and `set` (the layer-set folder whose indices
  this palette colours). Usual names: `noon`, `night`, plus `dawn`, `dusk` when the scene has them.
- **Picking the keyframe for an in-game hour**: the app's sky model gives the phase for the mountain and hour
  (`SkyState(mountain:hour:)`: `from`, `to`, `blend`); the phase is `from` when `blend < 0.5`, else `to`
  (the phases: `night, blue, dawn, goldenAM, day, goldenPM, dusk`). `phases[phase]` names the keyframe; a missing
  phase uses `default`. The whole palette switches at that moment: **never blend two palettes in RGB** (warm and
  cool keyframes meet as beige).
- Keyframes that share one `set` share one index layout and may change **ink by ink**: `"sweep": {"minutes": 40,
  "rank": [r0, r1, ...]}` (one rank per index, lower switches first; sky first, ground last) switches entries one
  by one over the last `minutes` before the phase change. `null` = whole switch. Keyframes with different sets
  always switch whole. (Loader v1 implements the whole switch; `sweep` is reserved, exporters write `null`.)

## `<set>/motion.json`

```json
{"fps": 12, "loopFrames": 96, "cycles": [], "stack": [ {...}, ... ]}
```

- The loop is `loopFrames` frames at `fps` (<= 12). The frame shown at animation time `t` seconds is
  `f = floor(t * fps) mod loopFrames`. Everything is periodic in the loop: frame `loopFrames` == frame 0.
- `cycles`: colour cycling, applied to the resolved palette: `{"start": 40, "length": 4, "stepsPerSecond": 3,
  "reverse": false, "phase": 0}` rotates entries `start ..< start+length` (engine `ColorCycle`). For a seamless
  loop, `stepsPerSecond * loopFrames / fps` must be a multiple of `length`.
- `stack`: items drawn **back to front** onto one canvas. Four types:

| type | fields | draws |
|---|---|---|
| `layer` | `name`, `png` | a full-canvas static layer; every non-255 pixel overwrites. Names by depth: `sky`, `far`, `hero`, `mid`, `near`, `water`, `foreground` (more allowed, e.g. `water-edge`). |
| `sprite` | `name`, `sheet`, `frameWidth`, `frameHeight`, `frames`, `track` | a mover. `sheet` holds `frames` frames side by side (frame k = columns `k*frameWidth ..< (k+1)*frameWidth`). `track` = list of `[k, x, y]`, one per loop frame (or a period dividing `loopFrames`: entry `f mod len(track)`): frame `k` drawn with its top-left at `(x, y)`, clipped to the canvas; `k = -1` = hidden this frame. Paths, speed, flap frames, bobbing and sway are all baked into the track by the exporter (exact, no float drift between Python and Swift). |
| `reflect` | `name`, `axis`, `fill`, `lut`, `shift` | the water mirror. Copies the canvas composed so far (`upper`), then for every row `y` in `axis ..< height`: `src = 2*axis - y - 1`; if `src < 0` the row is `fill`; else `row[x] = lut[upper[src][(x - s) mod width]]` with `s = shift[f mod len(shift)][y - axis]` (whole-pixel ripple; np.roll semantics). `lut` maps each index to its tinted reflection index (length = palette length; any other index maps to itself). |
| `trail` | `name`, `points`, `walked`, `ahead`, `dash`, `mask`, `hiker` | the climb's route and hiker, drawn **by the app from the session's progress** (below). Draws nothing when no progress is given (snapshots of the art alone, `summit-scene-snap --layers` without `--progress`). |

Rules: items later in the stack cover earlier ones; a `reflect` replaces its rows entirely, so put the water's own
detail (ripples, glitter, waterline, boats) after it. Sprites under the waterline that should be mirrored go
before it. A mover that is not a rigid sprite (grass sway, ripples, glitter) is a sheet of whole frames at one
position: the exporter stores each distinct frame once (the board Fuji's grass: 96 frames over 117 x 38 px).

### The `trail` item (route and hiker from progress)

The art is its own composition (not the block look's 1600x900 projection), so the route is stored in **art pixels**
in the folder; the app only supplies the progress (0...1) of the climb.

```json
{"type": "trail", "name": "trail",
 "points": [[189, 84, 0.0], [179, 84, 0.00624], ...],      // [x, y, progress], integers, progress ascending
 "walked": 40, "ahead": 27, "dash": [1, 2],                 // inks (indices of this set's palettes)
 "mask": "layers/trail-mask.png",                           // optional: where the route can be seen
 "hiker": {"sheet": "sprites/hiker.png", "frameWidth": 3, "frameHeight": 5, "frames": 1,
           "anchor": [1, 4], "track": [0]}}
```

- **Path**: consecutive points are joined by whole-pixel lines: with `dx, dy` the step and `n = max(|dx|, |dy|)`,
  step `j = 1...n` is `x0 + sign(dx) * ((2|dx|j + n) div 2n)` (same for y; non-negative integer division), its
  progress `p0 + (p1 - p0) * j / n`; a pixel equal to the previous one is skipped (a repeated point only raises the
  progress of the last pixel). Path index `k` counts every pixel, also hidden ones.
- **Drawing**, at progress `P`: for each path pixel on the canvas and not hidden by `mask` (index 255 = hidden): if
  its progress `<= P` it is `walked`; else, when `ahead` is not null, it is `ahead` if `k mod (on + off) < on`
  (`dash = [on, off]`); else untouched.
- **Hiker**: frame `track[f mod len(track)]` of the sheet (`-1` = hidden), drawn with its `anchor` (the feet) on the
  last visible walked pixel, or on the first visible pixel before the route comes into view (the hiker waits where the
  trail appears). Transparent 255.
- **Order**: the stack position decides what covers the route. Put it after the `reflect` (hikers are not mirrored)
  and before nearer items that should hide it; the `mask` hides it behind ground painted in the same layer
  (Rainier: the near forest is in `land`).
- Reference and tool: `prototypes/pixel/export/trail.py` (`raster`, `draw_trail`, `compose` with progress; `add` puts
  an item into every set of a folder, picking inks by nearest colour per set and building the mask from inks that
  hide the route; `render` writes the Python frame for a progress). Swift: `PixelLayerScene.Trail`, drawn when
  `PixelTime.progress` is set; the app passes the session's progress (SceneHost, hidden where the block look hides its
  trail). Rainier's route comes from the app's route (`prototypes/pixel/set/rainier/route.json`, mapped by
  `rainier/map_route.py`).

```bash
uv run --with pillow --with numpy python prototypes/pixel/export/trail.py add assets/pixel/rainier-set \
    --route prototypes/pixel/set/rainier/route.json --after water-detail --ahead \
    --hide 56755a,3f5d49,2e4a3b,213a30,172a25          # re-run after every re-export of the folder
uv run --with pillow --with numpy python prototypes/pixel/export/trail.py render assets/pixel/rainier-set \
    --hour-set noon --progress 0.4 --out x.png         # = summit-scene-snap --layers ... --hours 12 --progress 0.4
```

Routes of the other sets (all 23 sets carry a trail; pm10 added Hallasan, Robson, Mount Batur, Taranaki, Cotopaxi
and the drafts Sigiriya, Villarrica, Diamond Head, all by `fit_routes.py`, skyline fit except Villarrica's pins; since
pm10 `fit_routes.py` also hides the route wherever the noon frame shows the `sky` layer, opt out with `--allow-sky`):
- Table Mountain, Everest, Kilimanjaro: `map_routes.py` (bearing/altitude per scene, masks in `export/masks/`).
- Fuji: `fuji_trail.py` (pixlib `Mountain.trail`).
- Matterhorn, Mont Blanc, Kinabalu, Half Dome, Teide, Mount Kenya, Mount Stanley, Ama Dablam, Aoraki, Denali:
  `fit_routes.py` maps the app route into the hand-composed frame either by fitting the set's skyline to the data
  ridges (`x_app = a x + b`, `y = c y_app + d`, summit pinned) or by pins (`--summit x,y` plus `--pin i|altNNNN,x,y`
  or `--scale`); the mask keeps the route on the peak (`--rock-box`: colours of a box on the peak, minus sky colours;
  `--max-y`, `--min-x`). Per-peak arguments: `export/masks/<peak>-fit.args`; `trails_c7.sh [peak ...]` re-adds them.
- Evening (eve c3): Huayna Picchu, Ararat, Toubkal and Mount Sinai (`fit_routes.py`; Ararat by skyline fit, the
  others pinned in `masks/<peak>-fit.args`: Huayna Picchu and Mount Sinai by summit + one altitude pin along the
  drawn path, Toubkal by summit + scale with `--max-y 64` so only the final ascent over the rock/snow shows),
  Villarrica re-pinned to its redrawn crater (169,39; `--sky-to 5` because the hero layer holds the smoke plume).
- Evening (eve c5): Kazbek by summit (218,34) + `--scale 0.12`, `--max-y 64 --min-x 160` (the data's valley loops
  over the far range and the mist are hidden; the line climbs the west ridge and snow to the summit); Victoria Peak by
  summit (184,58, below the masts) with `--min-x 140 --max-y 90` and a rock box on the forest right of Two IFC, so the
  line climbs the Peak's forest and never runs over the towers' roofs or the sky.
- The walked ink is the nearest warm colour of each palette (`nearest_warm`); without a warm colour it falls back to
  the lamp/moon cream at night (Half Dome, Denali) and to the nearest colour by day (Aoraki noon: olive).

After any re-export: `bash prototypes/pixel/export/refresh_all.sh [peak ...]` (re-export from the scripts, dawn
phases, every trail, then `check_sets.sh`: each set loads in `summit-scene-snap --layers` and equals `trail.py render`
at progress 0.4 and 0.95, noon at 12:00 and night at 00:00; Denali's 21:00 is a day phase in the app), then
`skyleak.py` (route line pixels over any sky-layer pixel at progress 0.5/0.95, expect `SKY LEAK TOTAL 0`). It runs
from any cwd; previews of every fitted trail land in `$SCRATCH_OUT/prev/<peak>-0.4|0.95.png`. A new set needs one entry
in `MARKED` (or `UNMARKED`) and one `peak:land-layer:after-item` entry in `trails_c7.sh` (+ `masks/<peak>-fit.args`
if the skyline fit misses the summit).

## Which folder the app uses

The app bundles `assets/pixel/` as `pixel/` and looks a peak up with `PixelLayerScene.directory(forPeak:in:)`:
`<id>-set/` (the pixel set's pixlib export, `export_scene` in `prototypes/pixel/set/pixlib/export.py`) when present,
else `<id>/` (single exports such as the board Fuji in `fuji/`, kept for its port test). So the set's folders go in
unchanged, as the builders export them.

## Exporter contract (for pixlib)

1. One layer set per index layout; static arrays -> `layers/*.png` with -1 -> 255.
2. For each animated stage, for each loop frame, record the pixels the stage writes (compare the canvas before
   and after the stage), crop all frames to their union box, store distinct frames once, write the track.
3. Write the reflection `shift` table per loop frame (or its period) and the `lut`.
4. Self-check: recompose every loop frame from the files with `compose()` and compare with the prototype's own
   frame: **0 differing pixels** (board Fuji: 0 over 96 noon + 96 night frames).

## Commands

```bash
nice uv run --with pillow --with numpy python prototypes/pixel/export/board_fuji_export.py --out assets/pixel/fuji --check
summit-scene-snap --layers assets/pixel/fuji --peaks fuji --hours 12,21 --out DIR                 # stills
summit-scene-snap --layers assets/pixel/fuji --peaks fuji --hours 12 --pixel-frames 96 --fps 12 --out DIR
```
