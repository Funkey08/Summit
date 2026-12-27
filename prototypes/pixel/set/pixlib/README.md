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
lut = make_lut(P, ['water', 'snow', 'rock', 'forest', 'hill'], flatten={'rock': 2})   # flatten: calm mirror of textured rock
paint_lake(P, img, upper, wy, lut, fi, nf, edge=waterline(P)); Glitter(P, sun_x, wy+3, H-16).draw(img, fi)
light_streaks(P, img, lights, wy, fi, nf); draw_stars(P, img, star_field(5), fi, nf)
draw_birds(img, P('bird'), fi, nf, y); headlamp(img, P, x, y, fi)
save_still(P, img, out, peak, '12.00')               # -app.png 1280x820 + -native.png 320x205
save_gif(P, frames, path, frame_ms=90)               # whole centiseconds only (fps=12 raises: GIF would play 12.5 fps)
seam_step(frames)   # {'seam', 'max', 'median', 'ok'}: last->first step must be <= the largest ordinary step
check_png(path, P)  # {'colours', 'nonuniform_blocks', 'off_palette', 'size'}
# cycle 2 (pixlib.features / extras)
flag_string(img, P, a, b, sag, FLAG_COLOURS, size=2, fi=fi)          # near flags 2x2 with flutter poses
prayer_flags(img, P, [dict(a=(x, y), b=(x, y), sag=6, size=1, poles=[(x, top, ground)])], t=fi / nf)
cloud_belt(P, img, top, bottom, t=fi / nf, gaps=0.15)                 # sea of cloud, rolls in place
paint_sea(P, img, hz, shore_rows, t=fi / nf)                         # windy open bay: breakers, wash, no mirror
ridge = hero_from_points([(x, y), ...], rough=1.0); mask = np.arange(H)[:, None] >= ridge[None, :]
hero_flutes(img, mask, (sx, sy), P('snow', 0), P('snow', 2), only=set(P.ramp('snow')))
tree(img, x, base, h, 'acacia', thorn_ramp4, trunk, r)               # tiered umbrella thorn
# app export (pixlib.export): mark('stage', img) in frame(); export_scene(make, {'noon': 'noon', 'night': 'night'}, DIR, nf, 90)
# cycle 3 (requests from the builders; every default keeps existing stills byte-identical)
hairlines(png_or_native, region=None)   # {'v_runs','v_px','h_runs','h_px','v_strict','h_strict'}: 1-px vertical / 1-row horizontal runs >= 6
widen_hairlines(layer, mask)            # strict 1-px vertical runs -> 2 px (converging gullies); not on pole/mast layers
n2 = vnoise2(seed); v = n2(x / 3, y)    # 2-D value noise (scalar or arrays) for ground/wall patches, never n(x)+n(y)
masses = cloud_masses(P, seed, x0, x1, base, gaps=[(g0, g1)], front='auto', scraps=[(x, y, w, h)])
paint_masses(img, masses, t=fi / nf); ...land...; paint_masses(img, masses, t, scraps=True)   # separate masses bob 1 px
paint_lake(..., ripples=False)          # glassy pond (shimmer=0 too for a still mirror)
paint_lake(..., mirror_rows=rows)       # rows: H-wy source rows (or fn y -> row, < 0 = open water); drops a near bank
paint_sky(P, img, bottom, calm=70, clamp=True)   # new scenes: no seam dither above `calm` whatever `bottom` is
make_lut(P, MIRROR_RAMPS_you_have, pale_guard=150)  # or cand=[indices]; keeps pale snag/meadow/sand out of a snow mirror
PA = NamedPalette(I, cols, ramps={'water': ['wa0', 'wa1', 'wa2', 'wa3']})   # fixed named palette -> pixlib helpers
# self-test: python -m pixlib.selftest_c3 [--kili kilimanjaro.py --kenya mount-kenya.py]
# cycle 4 (requests from the builders; every default keeps existing stills byte-identical)
stands = drop_small(noise_mask, 30)     # 4-connected components < 30 px removed (forest/plot crumbs)
tops = conifer_edge(img, 0, W, base_row_or_array, P('forest', 3), seed=4, height=(3, 7), width=3,
                    group=(3, 7), gap=(2, 7), lit=P('forest', 1), fill=2)   # grouped spires, per-tree heights
bank_reflection(img, bank_top, wy, P('water', 6), rows=9)   # near bank's own dark reflection above its edge
hl = hairlines(png, coords=True); hl['v_strict_list']        # [(x, y0, len)] native; CLI: --runs
night_values(night_png, y1=None)        # {'steps' (>=3), 'spread', 'far_L', 'near_L', 'black_share', ...}
export_scene(..., phases={'dawn': 'dawn', 'goldenAM': 'dawn'})   # merged over the default phase table
# self-test: python -m pixlib.selftest_c4 [--half-dome half-dome.py] [--night PNG ...]
```

Palette keyframes: one spec per hour (`noon`, `night`; `blend_spec(noon, night, t, tint, amt)` as a dawn/dusk
starting point). Required accent names when used: `sun`, `glint`, `win`, `lamp`, `star`, `star2`, `bird`,
`hiker`, `headlamp`, `trail`; ramps `sky`, `cloud`, `water` (7 steps), `wall` (3-4), `roof` (2).
