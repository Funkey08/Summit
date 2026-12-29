"""4K stills of a golden-age scene: 3840x2460 (the 1280x820 app frame at 3x), noon and night by default.

usage (run from prototypes/render/golden-age of your worktree):
    uv run -q --with numpy --with pillow --with skia-python python hd_still.py \
        <peak> <outdir> [noon,night]
The scene module's FRAME = (k, py) is used (else export_looks.EVE_FRAMES[peak]).
"""
import importlib
import os
import sys

sys.path.insert(0, os.getcwd())
peak, out = sys.argv[1], sys.argv[2]
modes = sys.argv[3].split(",") if len(sys.argv) > 3 else ["noon", "night"]
M = importlib.import_module(peak)
from poster import rasterise  # noqa: E402
frame = getattr(M, "FRAME", None)
if not isinstance(frame, tuple):
    import export_looks
    frame = export_looks.EVE_FRAMES.get(peak)
os.makedirs(out, exist_ok=True)
for mode in modes:
    for k in list(getattr(M, "ANIM", {}) or {}):
        M.ANIM.pop(k)
    svg = M.build(mode, 1600, 1025)
    p = os.path.join(out, f"{peak}-golden-age-{mode}-3840x2460.png")
    rasterise(svg, 1600, 1025, 3840, 2460, p, frame=frame)
    print(p)
