"""Per-peak configuration for build.py, one module per batch of peaks.

Every module in this package defines `PEAKS = {id: dict(...)}` and may define
`ATTRIBUTION = {key: text}` for new data sources. Modules are merged in name
order; an id or attribution key defined twice with different text is an error.
A module that fails to import is skipped with a warning, so one half-written
config cannot break a build of other peaks (the build then refuses ids that
are missing).

Config keys (see starter.py for complete examples):
  name, localName (optional), country, country_code (ISO 3166-1 alpha-2;
  "AQ" for Antarctica), region (continent), lat, lon (surveyed summit),
  elevation (surveyed, m), minutes (one of DURATIONS), biome (BIOMES),
  start_elevation, view, frame, bands, soft, dem, snow, water, route_bbox,
  places, legs, prefer/avoid (regexes for OSM way names), trail_name, camps,
  clock, tz, date, attribution, trail_sources, and optional lift settings.

Coordinates and heights come from the sources named in each `trail_sources`
list. Route legs:
  ("osm",  [place, place, ...])  shortest path through the OSM path network,
                                 forced through every listed place in order
  ("line", [place, place, ...])  straight segments between published waypoints
  ("gpx",  {url, from, [to]})    a published GPS track (ascent part only)
Camps: (name, place | "@elev:<m>" | "summit", published elevation or None for DEM).
Clock: (0 | 1 | camp name | (camp name, dt), civil hour or sun expression).
"""
import importlib
import pkgutil
import sys

# Focus-session lengths in minutes. Must match DURATIONS in extension/lib/core.js
# (tests/catalog.test.mjs checks the shipped catalog against it).
DURATIONS = (15, 25, 45, 60, 90, 120)
BIOMES = ("conifer", "granite", "alpine", "savanna", "fynbos", "glacier", "desert",
          "rainforest", "volcanic", "polar", "temperate", "highland")
REGIONS = ("Africa", "Asia", "Europe", "North America", "South America", "Oceania", "Antarctica")

ATTRIBUTION = {}
PEAKS = {}
BROKEN = {}

for _info in sorted(pkgutil.iter_modules(__path__), key=lambda i: i.name):
    try:
        _mod = importlib.import_module(f"{__name__}.{_info.name}")
    except Exception as _e:  # keep other batches buildable
        BROKEN[_info.name] = repr(_e)
        print(f"warning: peaks/{_info.name}.py failed to import: {_e!r}", file=sys.stderr)
        continue
    for _k, _v in getattr(_mod, "ATTRIBUTION", {}).items():
        if _k in ATTRIBUTION and ATTRIBUTION[_k] != _v:
            raise ValueError(f"attribution key {_k!r} defined twice with different text ({_info.name})")
        ATTRIBUTION[_k] = _v
    for _pid, _cfg in getattr(_mod, "PEAKS", {}).items():
        if _pid in PEAKS:
            raise ValueError(f"peak {_pid!r} defined twice ({_info.name})")
        _cfg["_module"] = _info.name
        PEAKS[_pid] = _cfg
