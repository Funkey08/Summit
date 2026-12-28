# Look clips (Track M integrator, night 2026-12-28)

Scripts that capture the Golden Age / Terrain looks as the demo app (`--snapshot` frames) and turn them into
seamless GIF (960 wide, 90 ms) + MP4 (H.264 yuv420p, 1280 wide) clips in `<night>/media/`.
Paths inside point at the night's scratch folder (`~/.hermes/cache/scratch/M-2-c5`); copy them there to run.

- `plan.py` / `m-looks-in-app-plan5.py`: per look/peak/hour clip spec from `layers.json`: an exact 7.2 s loop
  (`80,11.111111111111,0,7.2`) if every sprite period (drifts included) divides 7.2 s, else one whole loop as a
  time-lapse (`80,11.111111111111,0,<loop>`).
- `m-looks-in-app-motion5.sh <plan>`: shareable runner (mkdir lock per clip). Reads the plan on fd 3 and gives every
  child `/dev/null` as stdin: in cycle 4 ffmpeg read the runner's stdin and swallowed plan text, so clips were made
  with truncated look ids ("den-age"). A failing whole-loop clip is retried once with its start moved half a loop;
  a clip that still fails the seam test is deleted.
- `m-looks-in-app-seam.py`: PASS when the last->first step changes no more pixels than the largest ordinary step.
- `m-looks-in-app-clean.py [--apply]`: delete badly named clips and clips whose seam test failed.
