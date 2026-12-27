# b-dir-bold: Fuji from Lake Kawaguchi, the opposite pixel direction

An art-direction prototype for Summit's pixel look. It takes the other route from the 320x205 /
32-48 colour / no-outline directions, on five axes:

| Axis | This prototype | The usual direction |
|---|---|---|
| Resolution | **256x164 native, x5** = 1280x820 exactly (chunky, poster-like pixels) | 320x205 x4 |
| Palette | **16 entries**, one index image for noon and night; time of day = palette swap | 32-48 per scene |
| Dithering | **4x4 Bayer ordered dither as texture**: sky band seams and the treeline; the snow mirror keeps a scanline texture (every other row one ramp step darker). Cycle 2: the cone-foot haze is a flat stepped band, and every dark land index mirrors as one calm pair (water mid + long water-deep ripple runs, fewer near the far shore) | sparing |
| Outlines | **selective 1px ink** on near objects only (maples, bank lip): 1.4 % of pixels | none |
| Composition | **Sakasa-Fuji**: waterline at row 88 of 164, the full-height mirror of the cone fills the lower half; the inverted snow cap shows just above the bank | horizon low, short reflection |

## Palette (index: role, noon -> night)
0 ink, 1 forest skirt/deep, 2 scoria, 3 cone light, 4 snow shade, 5 snow/cloud, 6-8 sky deep/mid/low,
9-10 water deep/mid, 11 far-shore hills, 12-13 susuki straw/plume, 14 maple scarlet,
15 windows (cream by day, lamp yellow by night: the palette swap lights the town).
Night adds an overlay drawn with the same 16 indices: stars, moon and its glitter path.

## Layers (far to near)
sky (dithered bands) -> drifting altocumulus band (period 64 px per 8 s loop, forms and dissolves
through a hard-threshold envelope) -> cumulus puffs (boiling edges) -> Fuji (ridge = layer 2 of
`extension/data/mountains/fuji.json`, mapped frame -> app crop -> native) with late-November cap to
~2,650 m, radial gully lines and four fingers -> far-shore knolls (layer 3, halved) and the
Kodachi/Funatsu town (4-5 px hip-roofed houses and one low wide hotel in clusters, autumn trees on
stems in the gaps; denser east/left) -> summit snow plume (hard-edged, puffs travel 2 periods per
loop) -> lake mirror with integer ripple shifts, calm two-tone land mirror, sparse wind dashes, and
at night broken lamp streaks under lit windows -> near bank, Japanese maples (scarlet, outlined), susuki clumps (sway), birds.
No conifers anywhere.

## Run
```
prototypes/pixel/b-dir-bold/build.sh [NIGHT_DIR]      # frames, mp4 + gif loop, night loop, measures
uv run --with pillow --with numpy python prototypes/pixel/b-dir-bold/scene.py OUTDIR   # stills only
uv run --with pillow --with numpy python prototypes/pixel/b-dir-bold/measure.py RENDERDIR [FRAMES]
```
Loop: 96 frames at 12 fps = 8 s; every motion is periodic in the loop (measure: `seam_diff_px` 0).
