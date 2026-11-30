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
