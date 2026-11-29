# 001: real-skyline

**Question.** Given a real viewpoint and open elevation data, can we draw a
mountain skyline that is recognisably the real mountain, cheaply enough to
precompute for a catalogue of peaks?

**Approach.** `skyline.py` ray-casts the horizon from a viewpoint through AWS
Terrain Tiles (Terrarium PNGs, free, no key), correcting for earth curvature
and refraction. It splits the terrain into distance bands and keeps the
highest elevation angle per band and azimuth, which gives layered
silhouettes: far ridges pale, near ridges dark. `make_preview.py` turns the
result into `preview.html`.

```
uv run --with numpy --with pillow python skyline.py
python3 make_preview.py
```

## Results

| Peak | Viewpoint | Data source | Summit in data | True summit |
|---|---|---|---|---|
| Mt. Fuji | Lake Kawaguchi, 17.8 km | Terrarium z12 | 3,740 m | 3,776 m |
| Matterhorn | Riffelsee, 7.7 km | Terrarium z12, z13, z14 | 4,351 m | 4,478 m |
| Matterhorn | (summit sample only) | Copernicus GLO-30 | 4,330 m | 4,478 m |
| Matterhorn | (summit sample only) | swissALTI3D 2 m | 4,477 m | 4,478 m |

## Verdict: PARTIAL (validated with a known fix)

### What worked
- Fuji comes out unmistakably as Fuji, including the asymmetric shoulder and
  the foreground hills around the lake, from 64 tiles (about 5 MB).
- The layered-band rendering produces the atmospheric-depth look from the
  Summit mockup for free.

### What didn't
- Steep, needle-like peaks are flattened by global 30 to 90 m data. The
  Matterhorn loses about 130 m and reads as a rounded cone instead of its
  hooked pyramid. Raising the Terrarium zoom does not help, because the
  underlying source is coarse there.
- Copernicus GLO-30 is no better at the summit (radar shadow on steep faces).

### Surprises
- National lidar models fix it completely: swissALTI3D at 2 m puts the
  Matterhorn at 4,477 m against a true 4,478 m.

### Recommendation for the real build
- Precompute skylines offline (Python), ship them as small JSON paths, and
  render them in the extension with SVG. No elevation data ships with the app.
- Use national high-resolution models where they exist (swissALTI3D,
  USGS 3DEP, Japan GSI, IGN France) and fall back to Copernicus or Terrarium
  elsewhere, with a summit correction that lifts the peak to its surveyed
  height when the global data is short.
- Make snow depend on slope as well as elevation, so steep rock faces stay
  dark the way they look in real life.
