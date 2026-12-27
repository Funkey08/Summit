"""pixlib: the shared library of the Summit detailed-pixel set (Track B).

Every scene is a 320x205 array of palette indices (int16, -1 = transparent in a layer), shown at x4
nearest-neighbour = 1280x820 (the app crop). One indexed palette per time of day; no alpha anywhere.

Modules (all numpy + pillow):
  canvas   W, H, SCALE, BAYER/BY, layer(), put(), stamp(), save_still(), to_pimage()
  palette  hexrgb, ramp_from(), Palette (merge to <= 48, protect accents), blend_spec() for dawn/dusk
  sky      paint_sky() (flat bands, calm title area, dither only in low seams), paint_orb(), stars(),
           cloud_sprite() (hard-edged irregular cells), belt_offset() (periodic drift)
  terrain  Mountain (ridge layers resampled to 320 columns, app crop framing), paint_hero(), paint_band()
  water    make_lut() (reflection tint inside the palette), paint_lake() (whole-pixel mirror, broken
           waterline, ripples, glitter path by colour cycling, light streaks)
  life     tree() by species, house() with eaves, grow_town() clusters, birds(), headlamp()
  loop     render_loop(), save_gif(), seam_diff()
  check    check_frame() (colours, off-palette, non-uniform 4x4 blocks), report()

Rules live in ../STYLE.md. Start a new mountain from ../_template.py.
"""
from .canvas import W, H, SCALE, FPS, BAYER, BY, layer, put, stamp, compose, to_pimage, save_still, rng, vnoise, despeckle
from .palette import hexrgb, rgbhex, ramp_from, Palette, blend_spec
from .sky import paint_sky, paint_orb, star_field, draw_stars, cloud_sprite, blit, belt_offset
from .terrain import Mountain, paint_hero, paint_band
from .water import make_lut, paint_lake, waterline, Glitter, light_streaks
from .life import tree, house, grow_town, draw_birds, headlamp, BIRD_FRAMES
from .loop import render_loop, save_gif, seam_diff
from .check import check_frame, check_png, speckle
from .extras import flag_string, cloud_bank, stone_field
