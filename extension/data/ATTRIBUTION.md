# Data sources and licences

The mountain scenes in `mountains/*.json` are derived offline (by
`tools/mountains`) from the sources below. No elevation model ships with the
extension; only silhouettes, snow edges and projected trail lines derived from
them. Each mountain file also lists its own sources in `attribution`.

## Elevation models

| Source | Used for | Licence and required credit |
|---|---|---|
| **Copernicus DEM GLO-30** | All eight peaks (everywhere outside national data; the only source for Table Mountain, Robson, Kilimanjaro and Everest) | Copernicus DEM licence: free use with attribution. "Copernicus DEM GLO-30 © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018, provided under COPERNICUS by the European Union and ESA." Accessed via the AWS Open Data registry. |
| **swissALTI3D** (swisstopo, 2 m lidar DTM) | Matterhorn | Open government data under the swisstopo terms of use for free geodata: free use, source must be credited. "swissALTI3D © swisstopo." |
| **USGS 3D Elevation Program (3DEP)** | Half Dome (3 m and 10 m), Mount Rainier (5 m) | Public domain (U.S. Government work). Credit: "U.S. Geological Survey, 3D Elevation Program." |
| **GSI elevation tiles** (Geospatial Information Authority of Japan; DEM5A laser and DEM10B) | Mt. Fuji | GSI Content Terms of Use (compatible with CC BY 4.0): use with source credit. "出典：国土地理院 / Source: Geospatial Information Authority of Japan." |

## Trails, huts and camps

| Source | Used for | Licence and required credit |
|---|---|---|
| **OpenStreetMap** | Trail geometry for Table Mountain, Half Dome, Mt. Fuji, Mount Rainier, Kilimanjaro and the Berg Lake Trail on Mount Robson; hut, camp and station positions for all peaks except Robson's hut | © OpenStreetMap contributors, Open Database License (ODbL) 1.0. Attribution required. The projected trail lines are a derived database; if they are redistributed as data, they must be offered under the ODbL. |
| **FKT GPS track**, Mount Robson South Face (Michael Burke, 5 September 2024, fastestknowntime.com) | Robson's climbers' route above Kinney Lake and the Ralph Forster Hut position | Publicly posted GPS track; no licence stated. Attributed in `robson.json`. Replace it with an openly licensed track if one becomes available. |
| **7summits.com** Everest (Nepal route) waypoint table | Cross-check of Everest camp positions (OSM camp nodes are used) | Factual coordinates; credited. |
| **Backpacker magazine**, Mount Rainier Disappointment Cleaver route guide (UTM waypoints) | Position of the top of the Disappointment Cleaver; cross-check of Camp Muir and Ingraham Flats | Factual coordinates; credited. |

Published heights used for camps and the in-game clocks come from Wikipedia,
the US National Park Service (Mount Rainier route brief), Kilimanjaro National
Park signboards, the Canadian Alpine Journal (1971, Ralph Forster Hut) and the
route descriptions listed in `tools/mountains/README.md`.
