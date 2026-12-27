# pixlib: the shared pixel library of the Summit pixel set

numpy + pillow. Rules: `../STYLE.md`. Reference scene: `../fuji.py`. New peak: copy `../_template.py`.

```python
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # in prototypes/pixel/set/<id>.py
from pixlib import *
P = Palette(spec, keep_apart=[{'rock', 'forest'}])  # named ramps light->dark, merged to <= 48 entries
M = Mountain('fuji', summit_frac=None)               # ridges resampled to 320 cols, M.sx/sy, M.water_y, M.trail
sky = layer(); paint_sky(P, sky, M.water_y, calm=70); paint_orb(P, sky, 276, 11, 5.5)
land = layer(); mask = np.zeros((H, W), np.uint8)
paint_hero(P, land, mask, M, M.water_y, zones=[('snow', 2700, 260), ('rock', 2300, 200), ('forest', -1e9, 0)], light='back', base_elev=830)
paint_band(P, land, M.ridges[3], M.water_y, 'hill')  # far value band
spr = cloud_sprite(P, rng(1), 40, 11); blit(img, spr, x, y)
tree(img, x, base, h, 'broadleaf'|'conifer'|'palm'|'acacia'|'bare', ramp, trunk, r)
house(img, x, base, w, h, P, roof='hip'|'gable'|'flat', night=..., lights=list, r=r, storeys=True)
grow_town(img, P, r, base, x0, x1, tiers=2, tree_ramp=..., trunk=...)
lut = make_lut(P, ['water', 'snow', 'rock', 'forest', 'hill'])
paint_lake(P, img, upper, wy, lut, fi, nf, edge=waterline(P)); Glitter(P, sun_x, wy+3, H-16).draw(img, fi)
light_streaks(P, img, lights, wy, fi, nf); draw_stars(P, img, star_field(5), fi, nf)
draw_birds(img, P('bird'), fi, nf, y); headlamp(img, P, x, y, fi)
save_still(P, img, out, peak, '12.00')               # -app.png 1280x820 + -native.png 320x205
save_gif(P, frames, path); seam_diff(frames, frame_fn(nf)) == 0
check_png(path, P)  # {'colours', 'nonuniform_blocks', 'off_palette', 'size'}
```

Palette keyframes: one spec per hour (`noon`, `night`; `blend_spec(noon, night, t, tint, amt)` as a dawn/dusk
starting point). Required accent names when used: `sun`, `glint`, `win`, `lamp`, `star`, `star2`, `bird`,
`hiker`, `headlamp`, `trail`; ramps `sky`, `cloud`, `water` (7 steps), `wall` (3-4), `roof` (2).
