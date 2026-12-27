"""Export any pixel-set mountain script that has a `Scene(tod)` class (tod 'day'/'night') to the app's layer format,
without stage marks: everything frame() draws becomes one 'top' stage (static -> layer, else a sprite sheet of its
distinct frames), plus a reflect item where paint_lake is used. Exact (check_set: 0 differing pixels) but larger than
a marked export; builders should add mark() calls and their own --export later.

usage (from a scratch copy of prototypes/pixel/set at the branch head):
  python export_unmarked.py SETDIR SCRIPT.py OUTDIR --nf 64 --frame-ms 90
"""
import argparse
import importlib.util
import json
import os
import sys

ap = argparse.ArgumentParser()
ap.add_argument('setdir')
ap.add_argument('script')
ap.add_argument('out')
ap.add_argument('--nf', type=int, default=None)
ap.add_argument('--frame-ms', type=int, default=None)
a = ap.parse_args()
sys.path.insert(0, os.path.abspath(a.setdir))
spec = importlib.util.spec_from_file_location('peak_scene', os.path.join(a.setdir, a.script))
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
from pixlib.export import export_scene, folder_bytes  # noqa: E402

nf = a.nf or getattr(mod, 'NF')
fms = a.frame_ms or getattr(mod, 'FRAME_MS', None) or int(round(1000 / getattr(mod, 'FPS')))
res = export_scene(lambda tod: mod.Scene(tod), {'noon': 'day', 'night': 'night'}, a.out, nf, fms, check=True)
print(json.dumps({'export': res, 'nf': nf, 'frame_ms': fms, 'bytes': folder_bytes(a.out)}))
