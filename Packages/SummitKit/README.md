# SummitKit

Summit's UI-free Swift core (macOS 15+, Swift 6, no dependencies).

- **SummitCore**: a faithful port of `extension/lib` (core.js, sky.js, the sun
  phases of palette.js, noise.js, procedural.js, names.js), the Codable mountain
  schema (`docs/mountain-schema.md`), sessions, the logbook and `MountainLibrary`,
  which loads `extension/data`. No colours: themes turn `SkyState` into colours.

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
