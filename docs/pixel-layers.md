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
- `stack`: items drawn **back to front** onto one canvas. Three types:

| type | fields | draws |
|---|---|---|
| `layer` | `name`, `png` | a full-canvas static layer; every non-255 pixel overwrites. Names by depth: `sky`, `far`, `hero`, `mid`, `near`, `water`, `foreground` (more allowed, e.g. `water-edge`). |
| `sprite` | `name`, `sheet`, `frameWidth`, `frameHeight`, `frames`, `track` | a mover. `sheet` holds `frames` frames side by side (frame k = columns `k*frameWidth ..< (k+1)*frameWidth`). `track` = list of `[k, x, y]`, one per loop frame (or a period dividing `loopFrames`: entry `f mod len(track)`): frame `k` drawn with its top-left at `(x, y)`, clipped to the canvas; `k = -1` = hidden this frame. Paths, speed, flap frames, bobbing and sway are all baked into the track by the exporter (exact, no float drift between Python and Swift). |
| `reflect` | `name`, `axis`, `fill`, `lut`, `shift` | the water mirror. Copies the canvas composed so far (`upper`), then for every row `y` in `axis ..< height`: `src = 2*axis - y - 1`; if `src < 0` the row is `fill`; else `row[x] = lut[upper[src][(x - s) mod width]]` with `s = shift[f mod len(shift)][y - axis]` (whole-pixel ripple; np.roll semantics). `lut` maps each index to its tinted reflection index (length = palette length; any other index maps to itself). |

Rules: items later in the stack cover earlier ones; a `reflect` replaces its rows entirely, so put the water's own
detail (ripples, glitter, waterline, boats) after it. Sprites under the waterline that should be mirrored go
before it. A mover that is not a rigid sprite (grass sway, ripples, glitter) is a sheet of whole frames at one
position: the exporter stores each distinct frame once (the board Fuji's grass: 96 frames over 117 x 38 px).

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
