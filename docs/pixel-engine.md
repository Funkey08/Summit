# Pixel engine (`SummitPixelTheme`)

The engine the pixel look runs on. It owns everything that must be the same for every pixel art direction:
an indexed canvas, keyframe palettes resolved for any hour, integer scaling, a frame clock and whole-pixel
motion, plus the deterministic checks (craft guide `references/_pixel/notes.md`, rule 10). An art direction
owns only its index layout, its keyframe palettes, its static drawing and its movers.

It reads `SummitCore` (mountain data, `SkyState`) and `SummitScene` (`Season`, `SceneBuilder.viewport`)
and changes nothing in them: the Colour Block renders stay byte-identical. No UI is wired yet.

## Types

| Type | What it does |
|---|---|
| `PixelCanvas` | `width x height` art pixels, `UInt8` palette indices. `fillSpan`, `fillRows`, `fillRect`, `fillColumns` (ridge layers), `fillPolygon` (scanline, pixel centres, even-odd, hard steps), `ditherSpan` / `ditherBand` (4x4 Bayer between two indices, fixed to the grid), `blit(PixelSprite)` with a transparent index and `flipX`, `remap`. |
| `PixelSprite` | Small indexed image; `init(rows: ["#..", ...], key:)` for hand-drawn sprites. |
| `PixelPalette`, `PixelColor` | At most 256 opaque sRGB entries. |
| `PaletteBook` | Keyframe palettes keyed by `PaletteKey(phase, season?)` (season falls back to the all-season keyframe). `palette(for: SkyState, season:)` resolves the hour: `.hold` takes the keyframe, `.blend` mixes entry by entry (night/blue, golden/day), `.sweep` switches entries one by one in `rank` order (default index order: sky first, ground last), so warm and cool keyframes never meet as beige. The result is always one palette with the same entry count, so every pixel stays on-palette. |
| `PixelLayout.fit(windowWidth:windowHeight:)` | `scale = max(4, floor(min(W/320, H/205)))`, canvas `ceil(W/scale) x ceil(H/scale)`: the canvas grows, the pixel never goes fractional. 1280x820 -> 320x205 x4; 1100x720 -> 275x180 x4; 2560x1640 -> 320x205 x8. |
| `PixelCanvas.rgba(palette:scale:crop:)`, `.image(...)` | Nearest-neighbour upscale built byte by byte (no CoreGraphics resample, `shouldInterpolate: false`); every art pixel is an exact `scale x scale` block. |
| `FrameClock` | `frame(at:)` = floor(seconds x fps); `time(ofFrame:)`; `pause(at:)` / `resume(at:)` skip hidden time. Pure value type with explicit timestamps, so snapshots are deterministic. |
| `ColorCycle` | Ferrari colour cycling: rotates `length` entries from `start` at `stepsPerSecond` (with `reverse`, `phase`). `isSeamless(loopSeconds:)` checks a loop closes. |
| `PixelMotion` | Whole-pixel movers: `sway` (grass tips, 3-4 ping-pong poses), `drift` (clouds, real drift on the app's unbounded clock), `loopDrift` (there-and-back drift that closes a short loop), `flapFrame` (3 bird frames), `circle` (soaring birds), `ripple` (row offsets for reflections), `hash01` (per-object phase, no global RNG). |
| `PixelScene` | The protocol a direction implements: `width`, `height`, `palette(at: PixelTime)`, `draw(into:at:)`. |
| `PixelRenderer.render(_:at:scale:crop:measure:)` | One frame: draw, resolve the palette, upscale, and (with `measure`) `PixelFrameStats`: indices used, palette size, colours in the image, off-palette pixels, broken blocks. |
| `PixelDemoScene` | The proof scene (not an art direction): a peak's ridge layers projected onto the grid, stepped sky with dither seams, snow cap, lake with whole-pixel reflection and colour-cycled shimmer and glitter, grass tufts, clouds, circling birds, stars and moon at night. 40 palette entries in five keyframes. |

## How a direction plugs in

1. Fix an index layout by role (sky first, ground last, cycling ranges in one block, accents that refuse the dark
   last) and write it as constants, as `PixelDemoScene.Ix` does.
2. Author keyframe palettes (`PixelPalette(hex: [...])`, all the same length) for at least `.night`, `.blue`,
   `.dawn`/`.dusk`, `.goldenAM`/`.goldenPM` and `.day`; add `PaletteKey(.day, .autumn)` and friends where the
   season shows (foliage and ground ramps; snow-only pixels get their own indices). Build a `PaletteBook`.
3. Implement `PixelScene`: draw the static layers with the canvas primitives (cache them in the scene and copy
   the canvas before the movers if drawing gets expensive), then the movers from `PixelMotion` at
   `time.seconds`. `palette(at:)` = `book.palette(for: SkyState(mountain:hour:), season:)` then each
   `ColorCycle.apply`.
4. For a looping export, pass the loop length to the scene and pick periods that divide it; the tests check
   `ColorCycle.isSeamless` and that frame `N` equals frame 0.
5. Render: `summit-scene-snap --pixel --direction <slug> ...` (`demo` is the default; add a case to the switch in
   `summit-scene-snap/main.swift` for each ported direction).

## Ported directions

| Slug | Scene | Source | Match |
|---|---|---|---|
| `craft` | `CraftFujiScene` (Fuji only, 320x205, 59 indices, day + night keyframes, 3 cycling ranges, 8 s loop) | `prototypes/pixel/b-dir-craft/fuji_pixel.py` | 0 art pixels differ from the prototype in all 96 noon and 96 night loop frames (`compare.py`, `compare_frames.py` there) |
| `board` | `BoardFujiScene` (Fuji from Lake Kawaguchi, 320x205, two 48-entry palettes with different index layouts, noon or night chosen whole, 96-frame 8 s loop) | `prototypes/pixel/b-dir-board/fuji_lakeside.py` (cycle 2) | 0 art pixels differ in both stills and all 96 noon and 96 night loop frames (`compare_port.sh`, `compare_frames_board.py` there) |
| `--layers DIR` | `PixelLayerScene`: any mountain exported to the layer format (docs/pixel-layers.md); no Swift per mountain | `assets/pixel/fuji` from `prototypes/pixel/export/board_fuji_export.py` | 0 art pixels differ from the board prototype in both stills and all 192 loop frames |

`BoardFujiScene` draws its placements from numpy's `default_rng`, so the port carries `NumpyRandom` (SeedSequence +
PCG64 + `random()`, bit for bit; pure-Python spec `prototypes/pixel/b-dir-board/np_pcg_ref.py`). Its palette merge
runs at init as in the prototype; noon and night have different index layouts, so `palette(at:)` never blends them.

`CraftFujiScene` keeps the prototype's arithmetic so the port is exact: its integer hash (`craftHash`), Python's
`round` (half to even, `pyRound`), floor division and modulo (`pyDiv`, `pyMod`, `pyFMod`). It reads Fuji's ridge
layers the way the prototype does (1600-frame ridge -> app crop x0.911, offset 88.6, /4), not through
`SceneBuilder.viewport`. Every phase that is not night or blue hour shows the day keyframe (the prototype has only
noon and 21:00); dawn, golden and dusk keyframes are the next step if the user picks this direction.

## Commands

```bash
# 1280x820 stills (320x205 x4) and checks per frame
summit-scene-snap --pixel --peaks fuji --hours 12,21 --out DIR          # DIR/fuji-h12.00-app.png ...
# a loop: N frames at F fps (movers close at N/F seconds, or --loop S)
summit-scene-snap --pixel-frames 96 --fps 12 --peaks fuji --hours 12 --out DIR   # DIR/fuji-h12.00-frames/0000.png ...
tools/overnight/pixel_anim.sh DIR/fuji-h12.00-frames OUT/fuji-loop 12   # OUT/fuji-loop.mp4 + .gif, nearest neighbour, no dither
```

Measured on the demo (Fuji, release build, M-series MacBook): about 20-27 ms per 1280x820 frame including
the upscale and the checks; 27-32 colours per frame against a 40-entry palette; 0 off-palette pixels; 0 broken
blocks. The 320x205 draw alone is a small part of that; the app should upscale on the GPU (a `CALayer` with
`magnificationFilter = .nearest`) rather than through `rgba`.

## Known limits

- In a short exported loop clouds drift there and back (`loopDrift`), because a real drift at 0.5-2 px/s cannot
  close in 8 s; in the app the clock is unbounded and `drift` never reverses.
- Palette blends mix in sRGB; keep `.blend` for close pairs only, as `SkyState` already does.
