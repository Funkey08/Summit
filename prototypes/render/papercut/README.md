# g-papercut: layered paper-cut diorama

Each depth band is one sheet of flat coloured card (no gradients inside a sheet) with a crisp
anti-aliased cut edge and a hard offset shadow (a translucent dark copy of the silhouette shifted
down-right, no blur) on the sheet behind. The mountain sheet carries separately cut snow and shade
pieces; near sheets carry small cut-paper motifs of the place. Night swaps to dark papers, a cut
moon, stars and warm yellow paper behind window holes. Matches the app's field-notebook shadows.

- `paper.py`: shared library (Scene of polygon pieces, supersampled render with per-piece shadow
  masks, geometry helpers, ridge loader from extension/data/mountains/<id>.json).
- `fuji.py`, `matterhorn.py`, `kilimanjaro.py`, `everest.py`, `ama-dablam.py`, `table-mountain.py`, `half-dome.py`,
  `denali.py`, `rainier.py`, `aoraki.py`, `mount-kenya.py`, `teide.py`: one script per peak with NOON, NIGHT and DAWN
  palettes (later peaks reuse helpers from `everest.py`/`denali.py`: `smooth`, `runs`, `slope_shade`, `yak`, `spruce`).
  `DAWN` carries `dawn=True`, which draws a low sun at the horizon glow (behind the land on some peaks).
- Shading rule: shade is cut as straight-edged planes per face, snow ends parallel to the skyline with blunt
  triangular glacier tongues; round shade lobes and sine-modulated rock cards read as blobs.
- `export_look.py`: copies the app crops into `assets/looks/g-papercut/` (summit-looks/1).

Run (deterministic, ~1-3 s per peak):

    R=/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/g-papercut
    nice uv run --with numpy --with pillow python fuji.py $R/fuji-h12.00-app.png $R/fuji-h21.00-app.png $R/wallpaper/fuji.png

App ready crops are 1280x820 (3x supersampled); wallpapers 2560x1600 (design space 1280x820 scaled 2x,
top 20 design px of sky cropped) in a dawn/dusk palette (`DAWN` in each script).

App look export (summit-looks/1, JPEG q90 4:4:4) into `assets/looks/g-papercut/`:

    nice uv run --with pillow python export_look.py $R
