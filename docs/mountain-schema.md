# Mountain data schema (v1)

Every peak ships as one JSON file in `extension/data/mountains/<id>.json`,
produced offline by `tools/mountains/` (real peaks) or at runtime by
`extension/lib/procedural.js` (custom mountains). The scene renderer
(`extension/lib/scene.js`) only ever sees this shape, so both sources must
match it exactly.

All drawing coordinates are in a fixed **design frame of 1600 x 900 units**
(16:9). `x` grows to the right, `y` grows downward, `(0, 0)` is the top-left.
The renderer crops this frame to whatever aspect ratio it is shown at, keeping
the summit in view.

## Layout targets for the frame

- Summit at roughly `y = 230..320` and `x = 560..1040`, leaving sky above for the
  sun, moon, stars and clouds.
- Eye level (elevation angle 0) at roughly `y = 600..700`.
- The nearest layer reaches the bottom edge (`y = 900`) somewhere, so no sky
  shows through at the bottom.
- Vertical exaggeration (`projection.pxPerDegY / projection.pxPerDegX`) between
  1.0 and 2.2. Enough drama to read well, never enough to change the
  mountain's character.

## Fields

```jsonc
{
  "schema": 1,
  "id": "fuji",                      // kebab-case, also the filename
  "name": "Mt. Fuji",
  "localName": "富士山",              // optional
  "country": "Japan",                // country of the standard route's start
  "countryCode": "JP",               // ISO 3166-1 alpha-2 ("AQ" for Antarctica); UIs draw the flag from it
  "region": "Asia",                  // geographic continent of the summit:
                                     // Africa | Asia | Europe | North America | South America | Oceania | Antarctica
  "lat": 35.3606, "lon": 138.7274,   // summit
  "elevation": 3776,                 // surveyed summit height, metres
  "minutes": 45,                     // focus-session category: 15 | 25 | 45 | 60 | 90 | 120
                                     // (DURATIONS in extension/lib/core.js and tools/mountains/peaks)
  "biome": "conifer",                // conifer | granite | alpine | savanna | fynbos | glacier | desert |
                                     // rainforest | volcanic | polar | temperate | highland
  "custom": false,

  "view": {                          // where the scene is "photographed" from
    "name": "Lake Kawaguchi",
    "lat": 35.5199, "lon": 138.7470,
    "elevation": 831,                // observer ground height, metres
    "distanceKm": 17.8               // viewpoint to summit
  },

  "projection": {
    "azimuth": 186.5,                // compass bearing of the frame centre (degrees)
    "fov": 56,                       // horizontal field of view (degrees) across 1600 units
    "pxPerDegX": 28.57,              // = 1600 / fov
    "pxPerDegY": 48.0,               // vertical scale, may exceed pxPerDegX (exaggeration)
    "horizonY": 640                  // y of elevation angle 0
  },

  "layers": [                        // FAR to NEAR. 3 to 5 layers.
    {
      "km": [30, 60],                // distance band this silhouette came from
      "ridge": [412.3, 411.8, ...]   // exactly 401 y values, at x = i * 4 (i = 0..400)
    }
  ],
  "peakLayer": 1,                    // index into layers of the layer holding the summit

  "snow": {                          // optional; null when the peak has no snow
    "lower": [null, null, 301.2, ...]  // 401 values. Snow fills from peakLayer's ridge down to
                                       // this y. null = no snow in that column.
  },

  "water": null,                     // or { "y": 652 } when a lake/sea fills the foreground.
                                     // Renderer draws water from y to the bottom and mirrors
                                     // the layers above it.

  "summit": { "x": 812.3, "y": 268.0 },

  "trail": {
    "name": "Yoshida Trail",
    "source": "OpenStreetMap",       // or "waypoints" when built from known camp coordinates
    "points": [                      // trailhead -> summit, 120 to 400 points
      [x, y, elevationMetres, visible, t]
      // visible: 1 if the point can be seen from the viewpoint, 0 if hidden behind terrain
      // t: cumulative 3D distance along the trail as a fraction 0..1 (first 0, last 1)
    ],
    "camps": [                       // named stops along the way, including the trailhead
      { "name": "Fuji Subaru Line 5th Station", "elevation": 2305, "t": 0 },
      { "name": "7th Station", "elevation": 2700, "t": 0.31 }
    ],
    "clock": [[0, 21.5], [1, 28.5]], // in-game time keyframes [t, hour]. Piecewise linear.
                                     // Hours may exceed 24 (28.5 = 04:30 next day). A steep
                                     // jump between two close t values is a night at camp.
    "date": "08-10"                  // MM-DD of a typical climbing day, for the sun's path
  },

  "attribution": [
    "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA",
    "Trail © OpenStreetMap contributors (ODbL)"
  ]
}
```

## Catalog

`extension/data/catalog.json` lists every shipped peak without the heavy
arrays, for pickers and the world map:

```jsonc
{
  "schema": 1,
  "mountains": [
    { "id": "fuji", "name": "Mt. Fuji", "country": "Japan", "region": "Asia",
      "lat": 35.3606, "lon": 138.7274, "elevation": 3776, "minutes": 45,
      "trail": "Yoshida Trail", "startElevation": 2305, "biome": "conifer",
      "view": "Lake Kawaguchi", "clockStart": 21.5, "clockEnd": 28.5 }
  ]
}
```

## Landscapes

`extension/data/landscapes/<id>.json` is hand-authored, not built by the
pipeline. It describes what is really in front of each view, and the app
merges it into the mountain as `landscape`. A peak without a file gets a
landscape derived from its biome (`defaultLandscape` in lib/landscape.js).
The vocabulary is semantic (a town in a given style, forests by species,
railways, boats), so any visual theme can draw it in its own way. All positions are frame
units (1600 x 900).

```jsonc
{
  "near": "rainforest",      // material of the nearest layer (palette.js MATERIALS)
  "snowline": 0.2,           // snow cap depth as a fraction of summit-to-horizon; 0 = none
  "nearSnow": 0.42,          // optional snow on a mountainous near layer (Nuptse)
  "reflect": false,          // optional: no mirrored peak (wide bays)
  "plume": false,            // optional: no summit snow plume
  "features": [              // drawn in order; "front": true = in front of the lake
    { "type": "canopy", "layer": "near", "kind": ["fir", "spruce"], "size": [12, 26], "rows": 4,
      "top": 470, "bottom": "water", "depth": 26 },          // forest on a ridge or below a treeline
    { "type": "town", "style": "tin", "rows": [{ "y": 750, "h": [7, 11], "trees": ["palm"] }],
      "landmarks": [{ "kind": "minaret", "x": 1170, "h": 74, "row": 1 }] },
    { "type": "rail", "path": [[x, y], ...], "loco": "trainRed", "colors": ["freight"], "cars": 14 }
  ]
}
```

Feature types: `canopy`, `band` (another material above a line within a
layer), `scatter` (trees spread over a band), `trees` (placed trees),
`ground`, `town` (styles `japan`, `tin`, `alpine`, `lodge`, `cape`), `city`
(low-rise, a business district, cranes, landmarks), `flowers` (`lavender`,
`lupine`, `paintbrush`, `cotton`, `meadow`), `boulders`, `fence`, `landmark`
(`minaret`, `church`, `stadium`, `cairn`, `chorten`), and moving ones:
`rail`, `boats`, `kites`, `flags` (prayer flags), `headlamps` (other
climbers' lamps along the trail at night), `grass`. Tree kinds: `fir`,
`spruce`, `cedar`, `pine`, `redpine`, `round`, `flame`, `jacaranda`,
`blossom`, `aspen`, `acacia`, `palm`, `banana`, `shrub`, `kochia`, `restio`.

## Invariants (checked by `tools/mountains/validate.py` and `tests/`)

- Every `ridge` and `snow.lower` has exactly 401 entries; all numbers are finite.
- `layers` run far to near, and `peakLayer` is a valid index.
- The minimum `ridge` value of `peakLayer` lies within 20 units of `summit.y`.
- Trail `t` starts at 0, ends at 1 and never decreases. The last point is the
  summit (within 25 units of `summit`). The first camp has `t = 0`.
- Trail elevations start near the first camp's elevation and end within 1.5 %
  of `elevation`.
- `clock` starts at `t = 0`, ends at `t = 1`, with hours non-decreasing.
- For real peaks: the summit height measured in the elevation data is within
  1.5 % of the surveyed `elevation`, or a summit correction was applied and is
  noted in the build report.

## Fictional peaks

A peak drawn by hand with no elevation data (Death Mountain, from The Legend of
Zelda) uses the same schema plus `"fictional": true` and a `"source"` string
saying what it was drawn from. Its `region` is `"Fictional"`, its `country` the
fictional land (`"Hyrule"`) and its `countryCode` a user-assigned ISO code
(`"XH"`; the app draws a plain swatch for a code without a flag). It has no
build report, so validate.py skips the summit-height check for it; every other
invariant holds. Its ridges, trail and composition come from one generator
script (`tools/scenes/death_mountain.py`), not from `build.py`.
