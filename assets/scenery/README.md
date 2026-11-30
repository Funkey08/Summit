# Scenery assets

Hand-drawn vector assets for Summit's scenes. Every theme (the Poster theme
now, a Pixel theme later) draws scenes from these files; the renderer never
invents shapes of its own for trees, buildings, rocks or flags.

## File format

One SVG per variant: `<kind>/<name>.svg`, e.g. `tree/broadleaf-a.svg`.

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="-50 -112 100 114"
     data-kind="tree.broadleaf" data-height-m="11" data-lighting="left">
  <path class="trunk base" d="..."/>
  <path class="foliage base" d="..."/>      <!-- the silhouette of this material -->
  <path class="foliage shade" d="..."/>     <!-- clipped to the foliage base -->
  <path class="foliage lit" d="..."/>       <!-- clipped to the foliage base -->
  <path class="foliage line" d="..." stroke-width="1.2"/>   <!-- a drawn stroke -->
</svg>
```

- **Origin = anchor.** (0, 0) is the point that touches the ground, at the
  base centre. Up is negative y. Draw nothing below y = 2 (roots and wall
  footings may dip up to 2 units into the ground so nothing ever floats).
- **Real size.** `data-height-m` is the real height of the object. The placer
  scales every asset from its distance, so a house is never taller than the
  tree beside it unless it really is.
- **Roles, not colours.** Every path has two classes: a material (`foliage`,
  `trunk`, `wall`, `roof`, `rock`, `cloth`...) and a tone (`base`, `lit`,
  `shade`, `line`, `glow`). Themes colour them per time of day, season and
  place. `lit` and `shade` paths are clipped to the `base` path of the same
  material, so tones can be drawn loosely. `glow` paths (windows, lamps) only
  show at night.
- **Lighting.** `data-lighting="left"` means the lit tones are on the left.
  The renderer mirrors the asset when the sun is on the right.
- **Variants.** Several hand-drawn variants per kind (`-a`, `-b`, `-c`...).
  The placer adds seeded scale (about ±12%), a slight lean for plants, and a
  small tint shift, so no two neighbours are identical.

## Drawing rules

1. **No perfect geometry.** No circles, no rectangles with parallel sides,
   no evenly spaced lobes. Walls lean a fraction, roofs sag, canopies are
   lumpy and asymmetric.
2. **Three tones per material**, plus at most a few `line` strokes for the
   one detail that sells the object (bark split, corrugation, leaf rib,
   window). No outlines around shapes.
3. **Silhouette first.** An asset must read from its silhouette alone at 20
   pixels tall. Detail is for the near ground only (`-near` variants may add
   more).
4. **Real things only.** Species and building styles are the ones really at
   that place. Name the reference in the `data-ref` attribute when it is a
   specific species or regional style.
5. **Placement is clustered.** Trees grow in clumps and along water and
   gullies; houses gather along roads and on flat ground, with gardens and
   trees between them. Never in rows or grids.

## Materials

Every material a path may use, with suggested day colours (base, lit, shade,
line). The machine-readable table is `materials.json`; the specimen sheet
derives golden hour and night from it. `glow` is a tone, but windows use the
`opening glow` pair.

| Material | Day base / lit / shade | Used for |
|---|---|---|
| foliage | keyed (`data-leaf`), default #6f8f4e / #93ad62 / #4f6d3e | crowns, needles, grass, cactus |
| leaf | keyed (`data-leaf`), default #7aa04c / #9cbd62 / #5a7d3a | banana, palm and fern fronds, rosettes |
| flower | keyed (`data-flower`), default #e8c03a / #f4d868 / #c49a2a | blossom, spikes, plumes (added in v3) |
| trunk | #6b5443 / #7d6552 / #54412f | trunks, stems of groundsels, seed heads |
| branch | #5e4a3c / #6e5847 / #4a3a2e | twigs drawn over foliage |
| bark | #cbc3b3 / #e6e0d4 / #9a9284 | pale bark: birch, aspen, eucalyptus, snow gum; `data-bark="red"` (#b0583a) for Polylepis (added) |
| stem | #8aa35a / #9cb468 / #6d8746 | banana stems, flower stalks |
| wall | #ece2cf / #f6eee0 / #c9bca3 | plaster, whitewash, harling |
| stone | #a39a8c / #bdb4a5 / #7f7668 | masonry: lodges, huts, churches, Inca walls (added) |
| earth | #c08a5c / #d6a172 / #9a6a44 | rammed earth and adobe (added) |
| wood | #7a5236 / #8f6342 / #5c3c27 | timber walls, fences, boat parts (added) |
| paint | #3f7f8a / #4f939e / #326870 | painted trim, shutters, bands; tintable |
| roof | #a9a39a / #c4beb3 / #8a847b | corrugated metal; tintable per instance (`data-tint="roof"`) |
| rust | #9a5a3a / #b06a44 / #7a452c | rusted iron |
| slate | #4e5866 / #626d7c / #3a424d | slate and Japanese kawara tiles (added) |
| tile | #b8603f / #cf7550 / #934a31 | terracotta tiles, brick (added) |
| thatch | #a88a58 / #c2a26a / #86693f | Cape Dutch thatch (added) |
| metal | #8a9096 / #a6acb2 / #6a7076 | cranes, masts, bogies, water tanks (added) |
| gold | #d4a838 / #e8c25a / #a88228 | chorten spires (added) |
| glass | #7d9db0 / #a3c0cf / #5c7a8c | curtain walls (added) |
| opening | #4a4038 | windows and doors; `opening glow` = the same shape lit at night (#ffd98a) |
| livery | #c8402e / #dc5a44 / #9c3022 | hulls, trains; tintable (added) |
| sail | #f2eee4 / #fbf8f0 / #d2ccbe | sails (added) |
| cloth | #3b72b0 / #4a82c0 / #2f5f95 | prayer flags, tents, kites; tintable |
| pole | #8a7a66 / #a08e78 / #6e604f | poles, veranda posts |
| rock | #a59a8c / #c2b8a9 / #82786c | boulders, cairns; `data-rock` names the stone (granite, lava, limestone) so a theme can swap colours |
| snow | #f4f6f8 / #ffffff / #c9d4e0 | snow caps on boulders (added) |
| cloud | #f4f6f8 / #ffffff / #d0dbe4 | clouds |

**Leaf and flower keys.** `foliage` and `leaf` take their colours from a leaf
key, `flower` from a flower key, both defined in `biomes.json` (`leaf`,
`flower`). An asset names its default key in `data-leaf` / `data-flower`; the
placer may pass another one (season, place). v1/v2 assets have no
`data-leaf`; `biomes.json` → `assetLeaf` gives their defaults.

## More attributes (v3)

- `data-species`: the species or style family (`fir`, `douglas-fir`, `coconut`...).
- `data-leaf`, `data-flower`: default colour keys (above).
- `data-tint="<material>"`: that material takes a per-instance colour from the
  place's `tints` in `biomes.json` (tin roofs, tents, boats, trains, McMurdo cladding).
  `data-trim="paint"` marks a second, painted material.
- `data-tip="x y"`: an attachment point (top of a pole, chorten spire, mast,
  cairn top, darchor) for strings and prayer-flag lines.
- `data-anchor="free"`: not standing on anything (kites). `data-lines-from`
  lists the points the kite lines leave from ("x y, x y").
- `data-tile-width`: fences tile along a line; consecutive panels overlap by
  one post.
- `data-rock`, `data-bark`: see the table.
- **Winding.** v3 paths are written with every subpath clockwise, so shapes
  made of overlapping parts (a trunk and its branches, a stem and its skirt)
  fill solidly under the nonzero rule. Draw with nonzero.
- **Side walls are part of the silhouette.** Shade is clipped to the base, so
  a building's side wall appears in both `wall base` and `wall shade`.

## City assets (redrawn)

`city/block-*` and `city/highrise-a/c/d` were redrawn without window stripes (the user
rejected the Lego look): flat facades with a shaded side and a thin lit edge, and at night
only a sparse, irregular scatter of lit windows (`opening glow`). Hong Kong's landmarks are
`city/highrise-b` (Bank of China Tower), `city/ifc-a` (Two IFC) and `city/the-center-a`
(The Center). They come from `city()` in `_v3_buildings.py`; rerun `_exemplars_v3.py` after a
change (it rewrites the v3 files and merges the manifest). A whole city seen across water is
not drawn from these blocks but by the composition's `skyline` element
(docs/scene-composition.md), which uses them only as a few landmarks.

## Inventory and mapping

`manifest.json` lists every file by kind with its real height and reference.
`biomes.json` maps biomes, peaks and every landscape feature (`canopy.fir`,
`town.japan`, `scatter.kochia`, `boulders.granite`...) to asset prefixes with
leaf keys and weights; regenerate and check it with
`python3 tools/assets/biomes.py` (fails if a peak, feature kind, prefix or key
is missing). Batches are written by `_exemplars_v1.py`, `_exemplars_v2.py`
and `_exemplars_v3.py` (+ `_v3_*.py`); the SVGs are the source of truth.
Review with `python3 tools/assets/specimen.py OUT.html --time day|golden|night`
(`--fixed 200 --names tree/spruce` for close-ups).
