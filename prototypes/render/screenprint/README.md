# Screen print (Track G, g-screenprint)

Mid-century screen prints (Charley Harper, David Klein airline posters, Jim Flora): each ink is its own
plate, a coverage mask, and the plates are multiplied over cream paper, so 4 transparent inks give ~10
colours where they overlap (blue over yellow = green forest, red over yellow = orange maples, blue + red
= violet shadow) and paper shows through for snow, clouds and white walls. No gradients, no grain, no blur:
plates are drawn at 2-3x and Lanczos-downsampled for clean registered edges. A dark key plate carries the
small details (windows, people, branches, stems).

- `sp.py`: engine (`Print` with per-ink plates in the 1600x900 mountain-data frame, multiplicative
  composite, ridge loading and geometric simplification).
- `<peak>.py <out.png> <W> <H> <noon|night|dusk>`: one scene per peak; ink set per time of day
  (night: deep blue, violet, lamp yellow, key, on toned-down paper).
- `sh run.sh <peak> [wallpaper_tod]`: writes the noon and night app crops and the 2560x1600 wallpaper to
  the night's renders/g-screenprint/.

Run: `nice uv run --with numpy --with pillow python fuji.py out.png 1280 820 noon`. Deterministic, ~1 s.

Peaks: fuji, matterhorn (wallpaper `dawn`), kilimanjaro, everest, ama-dablam, table-mountain, half-dome,
denali, rainier, aoraki, mount-kenya (wallpapers `dusk`). Everest, Ama Dablam and Mount Kenya enlarge the peak layer by one factor about the
summit (poster licence). Rainier's lake is a squashed mirror of the finished print, masked by a white
"water" plate that the near bank clears; aoraki.py reuses it via `rainier.main(peak, scene_fn, bank_fn, ...)`
(its `squash` sets how much of the print the lake mirrors: Aoraki 0.24 so the snow shows near the bank).
Aoraki (`aoraki.traced`) and Mount Kenya (`kenya_massif.py`) are hand-traced from the reference photos in
app-crop pixel coordinates (1280x820, mapped to the frame), not taken from the data ridges.
App export: `assets/looks/g-screenprint/` (look.json, order 62).
