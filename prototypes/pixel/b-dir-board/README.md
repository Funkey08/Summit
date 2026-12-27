# b-dir-board: Mt. Fuji from Lake Kawaguchi, after the "Pixel · Lakeside" concept board

Track B art-direction prototype. Starting point: the user's runner-up concept board
(`design/concepts/scenery-v2.html`, PixelRenderer 320x180, Bayer dither, 12 fps). This keeps the board's
look (stepped dithered sky bands, hard-edged three-tone cumulus sprites, rim-lit ridge, full mirror of the
scene in the lake with a row shimmer, glitter under the sun or moon, reeds, three-frame birds, 12 fps) and
rebuilds the content for the real place (REF/fuji/notes.md, ref-1..5).

## Format
- Native canvas **320x205**, scaled **x4** nearest-neighbour = **1280x820** (the app crop). Every art pixel
  is an exact 4x4 block (measure.py: 0 half-pixel blocks).
- Every pixel is an index into **one fixed palette per time of day**: day 67 entries, night 70.
  A frame uses 57 (day) / 61 (night) of them; 0 off-palette pixels. No alpha blending anywhere: the board's
  translucent water overlay is replaced by a lookup table that maps each palette colour to its tinted
  reflection *inside* the palette.
- Ramps (light -> dark): sky 7, cloud 4, snow 4, rock (scoria) 4, forest skirt 4, far-shore hills 4 +
  3 muted autumn, roof 2, wall 3, water 7, bank 5, silver grass 3, reed 2, maple 5, trunk 2; singles: sun,
  halo, window, lamp, glint, bird, hiker, trail, stars.
- Loop: **8 s, 12 fps, 96 frames**, seamless (frame 96 == frame 0, checked in measure.py).

## Layers (back to front)
1. Sky: 7 flat bands, Bayer 4x4 between neighbours (board's `paintSky`). Sun near the top edge (noon sun
   stands high in the south, notes.md #9); crescent moon at night with a stepped dithered halo.
2. Stars (night): twinkle on whole-loop harmonics; one shooting star.
3. Back cumulus sprites (board's circle-union sprite, 4 tones, flat-ish base).
4. Fuji: the real ridge `layers[2]` of `extension/data/mountains/fuji.json`, mapped from the 1600x900 frame
   to the crop (x0.911, centred) and /4. Zoned by elevation from the ridge geometry: snow above ~2,650 m with
   **radial gully fingers** to ~2,480 m (ref-2, ref-5; fingers never reach the forest), bare scoria to the
   treeline ~2,350 m, then the dark blue-green forest skirt. Radial rib/gully shading replaces the board's
   facet lit/shade split (at noon the north face is backlit, notes.md #3).
5. Flank cumulus puff on the left flank at mid-height (ref-2).
6. Trail (visible OSM points) and the hiker (orange; headlamp blink at night).
7. Far shore: wooded knolls from `layers[3]`, muted autumn crowns, and the Kodachi/Funatsu town grown into the
   shore: clusters of hipped-roof houses in two rows, 4-8 storey hotels in the east (left), trees in the gaps,
   thinning to hamlets in the west. Night: lit windows + lakeside street lamps.
8. Birds: a flock of five crosses once per loop (board's 4-frame flap sprites).
9. Lake: true mirror about the shoreline (y 151), row shimmer `sin(1.3 y + 4 phase)`, palette LUT tint,
   drifting ripple dashes (period 64 px = 64 px per loop), glitter path under the sun/moon, and at night
   broken vertical light streaks under each town light.
10. Oishi Park bank: grass bank, low lavender/kochia rows, a scarlet *Acer palmatum* framing the left (wide
    clumped umbrella; no evergreens anywhere), and ~150 silver-grass (susuki) plumes and reeds swaying in a
    travelling gust (`sin(3 phase + 0.08 x)`).

## Run
```
uv run --with pillow --with numpy python fuji_lakeside.py <out_dir> [--loop]   # stills (+ 96 frames per time)
uv run --with pillow --with numpy python measure.py <out_dir>                   # measures.json
bash run.sh <scratch_out> <NIGHT> b-dir-board                                    # everything + mp4/gif
```

## Known limits
- Clouds drift by a slow +-1..2 native px sway within the loop (a true one-way drift cannot repeat in 8 s
  without the clouds jumping). In the engine, clouds should drift one way and wrap off-screen, as on the board.
- One season (November: scarlet maples, snow cap to ~2,600 m). Other seasons would change the maple ramp and
  the snow line only.
