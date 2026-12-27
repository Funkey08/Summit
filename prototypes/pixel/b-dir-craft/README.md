# b-dir-craft: Mt. Fuji from Oishi Park, indexed pixel art (Track B direction prototype)

Built from the pixel craft guide (`references/_pixel/notes.md`, ten rules) and the Fuji photographs
(`references/fuji/ref-1..5.jpg`) only. Season: late November (momiji maples, buff susuki plumes,
early-winter cap on the top third). Pure Python + Pillow, no SummitKit changes.

## Run
    uv run --with pillow python fuji_pixel.py OUTDIR                      # noon + night stills
    uv run --with pillow python fuji_pixel.py OUTDIR --loop FRAMES        # + 96 noon loop frames
    uv run --with pillow python fuji_pixel.py OUTDIR --loop FRAMES --night
    uv run --with pillow python check.py OUTDIR FRAMES                    # rule-10 checks (JSON)
Then `ffmpeg -framerate 12 -i FRAMES/%04d.png -vf scale=iw:ih:flags=neighbor -c:v libx264 -pix_fmt yuv420p -crf 12 out.mp4`.
All of it at once: `bash build.sh SCRATCHDIR NIGHTDIR` (stills, noon + night loops, checks, mp4 + gif).

## Format
- Native canvas 320x205 (rule 1), x4 nearest -> 1280x820. One `bytearray` of palette indices per frame.
- Palette: 59 indexed entries (43 static roles + 16 cycling), laid out by role (sky, stars/moon, clouds,
  snow, scoria/forest, foothills, town, lake, reeds, park, maple, then cycling ranges). Noon and night
  are palette swaps over the same pixels (rule 4); only night overlays the moon glitter path and lamp
  reflections. Distinct colours: 43 at noon, 52 at night; off-palette pixels 0.
- Ramps hue-shift: shadows toward blue-violet (snow `#f4f6fd > #d3ddf2 > #a5b4dc`), lights toward yellow
  (susuki `#6b5236 > #a17d4c > #d2b077 > #eedcab`, maple `#7c1f2b > #c2352b > #ec7436`).
- Dither: only the 2-row ordered seams between the six sky bands (rule 6).

## Layers (back to front)
1. Sky bands; stars and a ringed moon (indices invisible in the noon palette).
2. Cirrocumulus patch top-left (ref-2), cells drift 1 px/s through a fixed field (8 px period -> seamless).
3. Stratus streaks right (ref-2), dashed, 2 px/s, 16 px period.
   Summit snow plume: 110 one-pixel particles blown east (left) at 4-5.5 px/s, stepping
   snow -> cloud -> pale sky as they age (no alpha), emission periodic in 8 s.
4. Fuji: real ridge from `extension/data/mountains/fuji.json` layer 2 (1600 frame -> app crop x0.911,
   offset 88.6 -> /4), flat summit at native (158, 64). Snow cap to ~2,800 m with three gully fingers;
   pale scoria band; forest skirt below the ~2,500 m treeline with tongues up the gullies; darker lower band.
5. Flank cumulus on the east flank (ref-2), static, three tones.
6. Foothills (fuji.json layer 3) + knoll (ref-1); far-shore town (Kodachi/Funatsu) in clusters, hotels
   denser east (left), shore trees as crown groups; 1 px light line at the shore.
7. Lake: broken mirror of the shore (first 7 rows), row offsets on a 4 s wave; ripple dashes that lengthen
   toward the viewer, coloured by cycling ranges R1 (6 @ 3/s), R2 (6 @ 4.5/s), R3 glitter (4 @ 4/s);
   all whole turns in 8 s.
8. Rowing boat bobbing 1 px (4 s). Two black kites soaring 8 s circles, 3 flap frames, noon only.
9. Bank: susuki tufts, bases fixed, top third sways 1 px in 4 poses on 2 / 4 / 2.67 s clocks with a
   travelling phase; lawn, promenade, lavender mounds (ref-1); momiji maple (ref-3) at the right edge,
   70 leaf clusters on three sway clocks. No evergreens.

Loop: 8 s, 12 fps, 96 frames; `check.py` verifies render(8 s) == render(0).

## Engine port (branch night/2026-12-26/b-port-craft)
`SummitPixelTheme.CraftFujiScene` is this file in Swift; `summit-scene-snap --pixel --direction craft` renders it.
Check that the port still matches (art pixel by art pixel, centre of each 4x4 block):

    uv run --with pillow python compare.py PROTO-app.png PORT-app.png [--diff DIFF.png]
    uv run --with pillow python compare_frames.py PROTO_FRAMES PORT_FRAMES
