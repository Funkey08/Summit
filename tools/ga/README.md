# tools/ga: Golden Age rebuild runs

Helpers for the overnight Golden Age runs (see the summit-overnight skill). They work on macOS and on Windows
(git-bash); run Python ones with `uv run -q --with pillow --with numpy python tools/ga/<script>`.

| Script | What it does |
|---|---|
| `setup_run.py --stop HH:MM [--name N] [--slots 3] [--heavy 2] [--build-min 60] [--dry-run]` | Sets up a run: integration worktree `~/Code/summit-night/ga-set`, slot worktrees, `~/overnight-runs/summit/nights/<name>/` (state, queue of 45 peaks, standards, rendered lead and wrap-up prompts), `~/overnight-runs/summit/current-run.txt`, and `jobs-to-create.json` (the cron jobs to create). Copies references/canaries from OneDrive `Summit Overnight/handoff/` when missing. Safe to re-run. |
| `prompts/lead-G.md`, `lead-R.md`, `wrapup.md` | Prompt templates with `{PLACEHOLDERS}` that `setup_run.py` fills in. |
| `ga_queue.py show \| claim <slot> \| set <peak> <status> [note]` | The shared peak queue with lock-protected claims. |
| `heavy.sh <cmd...>` | Runs a heavy job (export, 4K, video) holding one of `GA_HEAVY_SLOTS` (default 2) machine-wide slots. |
| `ga_merge.sh <branch>` | Merges a finished peak branch into the integration worktree, one merge at a time; aborts on conflict. |
| `mcrop.py IMG OUTDIR name:x0,y0,x1,y1[:scale] ...` | Region crops for inspection. |
| `frames_strip.py OUT x0,y0,x1,y1 f1.png f2.png ...` | The same crop of several frames stacked into one strip. |
| `ba_sheet.py BEFORE AFTER OUT` | Before/after sheet. |
| `strip.py "glob" OUT [scale]`, `refsheet.py OUT img...` | Contact sheets of sprite frames / reference photos. |
| `lookrep.py export.json` | Summary of an `export_anim_look.py` report (seams, validation, sprites). |
| `seam_dbg.py LOOKDIR PHASE SPRITE COVER[,COVER2]` | Pixels of a path sprite left uncovered at its loop ends. |
| `seam_frames.py LOOKDIR PHASE SPRITE OUTPREFIX u1,u2 [crop] [scale]` | Composed look frames at path fractions u. |
| `imgdiff.py A B` | Pixel comparison (identical, or mean/max difference). |
| `runpaths.py` | Shared paths: the run directory (`GA_NIGHT` or `current-run.txt`) and the OneDrive folder. |

Environment overrides: `GA_NIGHT` (run directory), `GA_LOCKS` (lock folder), `GA_HEAVY_SLOTS`, `GA_SET_WT`
(integration worktree), `FFMPEG` (used by `tools/looks/look_video.py`).
