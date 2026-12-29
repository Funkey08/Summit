"""Render the Table Mountain app noon frame with every frames mark at phase u (argv[1]) to check the animation poses."""
import os
import sys

sys.path.insert(0, os.getcwd())
import table_mountain as M  # noqa: E402
from poster import rasterise  # noqa: E402

u = float(sys.argv[1])
out = sys.argv[2]
for name in M.FRAMES:
    M.ANIM[name] = u
svg = M.build("noon", 1600, 1025)
rasterise(svg, 1600, 1025, 2560, 1640, out, frame=M.FRAME)
print(out)
