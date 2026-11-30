# tools/mountains: real-mountain data pipeline

Builds `extension/data/mountains/<id>.json` and `extension/data/catalog.json`
for the eight starter peaks, following `docs/mountain-schema.md` exactly.
Everything is computed offline from open elevation models and trail data;
only the small JSON files ship with the extension.

## Run it

```bash
cd tools/mountains
# build all peaks (or name some: python build.py fuji matterhorn)
uv run --with numpy --with pillow --with tifffile --with imagecodecs --with pyproj python build.py
# check every invariant and layout target (stdlib only; exits 1 on failure)
python3 validate.py
# Node checks of the main invariants (from the repo root)
node --test tests/
```

The first build downloads about 1 GB of elevation tiles plus one Overpass
response per peak. Everything is cached outside the repo, in
`~/Library/Caches/Summit/mountains` (override with `SUMMIT_CACHE`), because the
repo lives in a synced OneDrive folder. Once the cache is warm, a full rebuild
runs offline and reproduces the shipped files byte for byte.
`build.py` also rewrites `build_report.md` (human-readable) and
`build_report.json` (read by `validate.py` for the summit-height rule).

Visual check (WebKit blocks modules and `fetch` on `file://`, so serve the folder):

```bash
python3 tools/devserver.py 8766 extension &     # from the repo root; sends no-store
~/.hermes/cache/webkit_snapshot "http://127.0.0.1:8766/dev/scenes.html?real=fuji,matterhorn&p=0.05,0.5,0.98" out.png 1400 1700 6
```

## Files

| File | Role |
|---|---|
| `peaks.py` | One config per peak: viewpoint, frame, distance bands, elevation sources, snow, water, route legs, camps, clock, sources. |
| `build.py` | Runs a config end to end and writes the JSON, the catalog and the report. |
| `validate.py` | Checks every invariant and layout target in the schema doc, the catalog against the files, and the summit-height rule. |
| `dem.py` | Elevation sources (Copernicus GLO-30, USGS 3DEP, swissALTI3D, GSI) composited by priority with feathered edges, plus the Gaussian summit `Lift`. |
| `scene.py` | Projection, ray-cast into distance bands with soft edges, slope-aware snow, line-of-sight visibility, water line. |
| `trail.py` | One Overpass query per peak (paths plus named huts, camps and peaks), OSM routing through via points, densify. |
| `fetch.py`, `geo.py`, `sun.py` | Cached downloads, spherical geometry, sunrise and sunset in solar time. |
| `explore_osm.py`, `debug_route.py`, `probe_view.py`, `view_search.py` | Helpers used while writing configs: list named OSM places, show where route points snap, print the DEM around a viewpoint (to find lake shores), score candidate viewpoints. |

## How a scene is made

1. **Elevation model.** Sources are blended by priority: national lidar or
   laser DEMs where they exist, Copernicus GLO-30 everywhere else. Each
   higher-priority grid fades into the next over a few hundred metres, so
   there is no step at its boundary.
2. **Summit check.** The highest DEM point near the surveyed summit is
   compared with the surveyed height. If it is more than 8 m off, a smooth
   Gaussian lift raises the summit area; the lift amount is iterated until
   the lifted maximum sits on the surveyed height.
3. **Projection.** The frame is placed so the summit lands on the configured
   `summit_x` / `summit_y`; `pxPerDegY` follows from the horizon and summit
   rows, `pxPerDegX` from the fov. Both are kept inside the layout targets.
4. **Ray-cast.** 1,604 rays (four per ridge sample, max-pooled so summits
   stay sharp), sampled every 10 m near the viewer, every 8 m around the
   summit, and every 0.15 % of the distance beyond. Each layer is the
   highest elevation angle in its distance band. A fixed band edge would
   slice through a slope and draw a fake contour line, so each edge moves,
   within a window, to the distance where the terrain is on average lowest
   (a valley). One distance is used across the whole frame; choosing per
   column flipped ridges between bands and left rectangular steps.
5. **Layer order.** Layers run far to near. The renderer hazes layers by
   their index, so every scene has exactly one foreground band in front of
   the peak band and two bands behind it; the peak is always the
   second-nearest layer.
6. **Snow.** A sample is snow when it is above a snowline that varies with
   low-frequency spatial noise, rises on sun-facing slopes and rises
   steeply with slope (rock faces shed snow). The lower edge is traced down
   the visible face of the peak band, median-filtered, lightly blurred and
   tapered at the ends of each patch, so there are no comb edges.
7. **Water.** For lake and sea views the observer stands on the shore; the
   water line is the elevation angle of the far shore along the summit
   azimuth.
8. **Trail.** Route legs are OSM shortest paths forced through published
   via points, straight legs between published waypoints, or the ascent
   half of a published GPS track. The polyline is densified to 10 m, draped
   on the DEM, projected, tested for line of sight (visibility runs shorter
   than 80 m are merged into their neighbours), and simplified in screen
   space plus elevation and `t` to at most 380 points. The last point is the
   summit itself. `t` is cumulative 3D distance.
9. **Clock.** Configs give wall-clock times from route descriptions. The
   output is local apparent solar time, because the renderer's sun model
   (`extension/lib/sky.js`) treats clock hours as solar time; the conversion
   uses the time-zone offset, longitude and equation of time. Nights at camp
   are a jump between two keyframes 0.001 apart in `t`.

## Per-peak sources

| Peak | Viewpoint | Elevation data | Trail | Camps and times |
|---|---|---|---|---|
| Table Mountain | Bloubergstrand beach, across Table Bay (sea) | Copernicus GLO-30 | OSM: Platteklip Gorge path from Tafelberg Road, plateau path to Maclear's Beacon | Maclear's Beacon position from OSM and Wikipedia. Late afternoon to sunset on 15 January. |
| Half Dome | Glacier Point | USGS 3DEP at 3 m near the dome and 10 m around it, Copernicus beyond | OSM: Mist Trail, John Muir Trail, Half Dome Trail, The Cables from Happy Isles | Places from OSM; Sub Dome placed where the route reaches 2,400 m. |
| Mt. Fuji | Oishi Park, north shore of Lake Kawaguchi (lake) | GSI dem5a (5 m laser) on the cone, GSI dem (10 m) around it, Copernicus beyond | OSM: 吉田ルート「上り」 (Yoshida ascent trail) and the crater-rim path to Kengamine | Stations and huts from OSM; 6th Station placed at its published 2,390 m. Overnight "bullet" climb to arrive before sunrise. |
| Matterhorn | East shore of Riffelsee (lake) | swissALTI3D 2 m lidar, Copernicus beyond (Italian side) | Waypoints: OSM nodes Hörnlihütte, Gelbes Band, P3746, Solvayhütte, Schulter, summit | Guided parties leave the hut at 04:20 CEST. |
| Mount Rainier | South shore of Reflection Lakes (lake) | USGS 3DEP 5 m, Copernicus beyond | OSM: Skyline Trail, Pebble Creek Trail, Camp Muir Route, Disappointment Cleaver Route | Camps from OSM, cross-checked against the Backpacker route guide's UTM waypoints (Camp Muir agrees within 5 m); Cleaver top from Backpacker; Pebble Creek at 7,200 ft (NPS route brief). Night at Camp Muir. |
| Mount Robson | Mount Robson Visitor Centre | Copernicus GLO-30 with a +38 m summit lift | OSM Berg Lake Trail to Kinney Lake, then the ascent half of the published FKT GPS track of the South Face (M. Burke, 5 Sept 2024) | Ralph Forster Hut at the track position 2 h 15 min in (the reported hut arrival time) and 2,500 m (Canadian Alpine Journal 1971: about 8,200 ft). Night at the hut. |
| Kilimanjaro | Moshi | Copernicus GLO-30 with a +9 m summit lift | OSM paths of the Machame Route through every camp | Camp positions from OSM, heights from the park signboards. Five nights; summit night from Barafu at 23:30, Uhuru near sunrise. |
| Mount Everest | Kala Patthar | Copernicus GLO-30 with a +119 m lift centred on the surveyed summit (sigma 220 m) | Waypoints: OSM camp nodes (Base Camp, Camps 1 to 3, South Col, the Balcony, South Summit), cross-checked with the 7summits.com waypoint table | Khumbu Icefall stop placed where the route reaches 5,650 m. Summit push leaves the South Col at 21:00, summit about 06:30. |

## Known limitations

- **Half Dome's trailhead is out of frame.** From Glacier Point, Happy Isles
  lies 34 degrees below eye level, but the layout targets (horizon row
  600 to 700, summit row 230 to 320) limit the frame to about 7 degrees below
  eye level. About half of the trail (Happy Isles to beyond Nevada Fall) is
  below the frame. `view_search.py` found no viewpoint that keeps the Mist
  Trail both in frame and in line of sight; Columbia Rock keeps it fully in
  frame but hides 96 % of it and shows Half Dome small. Glacier Point was
  kept because it is the recognisable view.
- **Global DEMs smear sharp summits.** Robson and Everest need large lifts
  (see `build_report.md`). Everest's GLO-30 summit is a broad dome 130 m from
  the surveyed point, so its lift is centred on the surveyed summit.
- **Snow is a single cap per column** on the peak layer only (the renderer's
  model): snowfields lower on a face that do not connect to the ridge, and
  snow on nearer layers (Nuptse in front of Everest), are not drawn.
- **Robson's GPS track** comes from a public FKT submission whose licence is
  not stated; it is attributed, simplified to a few hundred screen points,
  and used for the climbers' route only.
