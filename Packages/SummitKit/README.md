# SummitKit

Summit's UI-free Swift core (macOS 15+, Swift 6, no dependencies).

- **SummitCore**: a faithful port of `extension/lib` (core.js, sky.js, the sun
  phases of palette.js, noise.js, procedural.js, names.js), the Codable mountain
  schema (`docs/mountain-schema.md`), sessions, the logbook and `MountainLibrary`,
  which loads `extension/data`. No colours: themes turn `SkyState` into colours.
- **SummitBlocking** (AppKit): `BlockPlan`, `AppBlocker` (hides blocked apps via
  NSWorkspace, never quits them), `TrailClosedOverlay` (panel mechanics; the app
  supplies the SwiftUI view), `AppGroups` (verified bundle ids), the `WebBlocker`
  protocol with `HostsPFWebBlocker` (client of the root helper) and
  `HelperInstaller` (one admin prompt via AppleScript).
- **SummitBlockDaemonCore** (Foundation only): everything the root helper does —
  request validation, the grow-only merge rules, the marked `/etc/hosts` section,
  the pf anchor and `pf.conf` hook, expiry and the status file. Paths, commands
  and the clock are injected, so tests never touch the real system.
- **summit-blockd**: the LaunchDaemon (`--sandbox DIR` for a dry run without root).
- **summit-blockctl**: a CLI for manual tests; see
  `Sources/SummitBlocking/MANUAL_TEST.md`.
- **SummitScene** (Foundation + CoreGraphics): the renderer-agnostic scene layer.
  `AssetLibrary(directory:)` loads the designed SVG assets (`assets/scenery`,
  plus `biomes.json` and `materials.json` when present) through a small SVG
  reader (`SVGPath.parse`: M/L/H/V/C/S/Q/T/A/Z, absolute and relative).
  `SceneBuilder(assets:).build(mountain:landscape:progress:hour:season:seed:size:)`
  returns a deterministic `SceneModel`: sky state, sun and moon, RDP ridge layers
  with one shaded face per real summit and snow caps from the landscape's
  `snowline`, water with reflection, wind lines and glitter, depth-sorted asset
  instances standing on named ground surfaces, clouds at their real altitude,
  birds, prayer-flag strings with supported ends, the trail and hiker.
  `FeatureMapping` maps landscape vocabulary and biomes onto asset families
  (biomes.json first, then built-in tables; unknown kinds are skipped and listed
  in `SceneModel.skipped`). Lake Kawaguchi never gets evergreens.
- **SummitPosterTheme** (SwiftUI + CoreGraphics): the Colour Block theme.
  `PosterRenderer` draws a `SceneModel` into any y-down `CGContext` (static
  layers cached by `PosterLayerCache`); `PosterPalette` holds the inks per sky
  phase and blends them like palette.js (OKLab for smooth pairs, ink by ink for
  warm-cool changes). Views: `MountainSceneView(scene:assets:)`,
  `ClimbSceneView(library:assets:mountainID:progress:now:season:)` (TimelineView,
  still under Reduce Motion) and `MountainSceneThumbnail`.
- **summit-scene-snap**: renders PNGs for visual review, e.g.
  `summit-scene-snap --peaks fuji,everest --hours 5,12,19.2 --progress 0.4 --out DIR --size 1600x900`
  or a contact sheet of every peak: `--sheet --hours 12 --size 400x225 --cols 6`
  (`--dump` lists instances, clouds and flag strings).

Build with `--scratch-path ~/.hermes/cache/scratch/...` so `.build` stays out of OneDrive.

## Tests

```bash
swift test                                   # in Packages/SummitKit
```

The golden fixtures in `Tests/fixtures/*.json` are the JavaScript's own outputs.
Regenerate them after any change to those JS modules or to `extension/data`:

```bash
node Tests/fixtures/make_golden.mjs          # Node 22+
```

Noise, names, "Surprise me" and generated mountains must match bit for bit
(the generator's outputs are rounded, so libm's last-bit differences from V8
never show). Raw sun positions use a 1e-9 relative tolerance.

Porting rules that keep the JS and Swift identical: 32-bit maths with wrapping
UInt32 ops (`Math.imul`, `>>> 0`), the value-noise table stored as `Float`
(JS `Float32Array`), `JS.round` for `Math.round` (ties up, -0 kept), `JS.hypot`
for V8's `Math.hypot` (normalised Kahan sum, not libm's), `JS.string` for
number-to-string in seeds, and UTF-16 code units for string hashing and slicing.
