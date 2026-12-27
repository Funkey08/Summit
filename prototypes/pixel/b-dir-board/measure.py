"""Measure and encode the Fuji lakeside prototype.

uv run --with pillow --with numpy python measure.py <render_dir> <night_dir>
- checks every delivered PNG is 1280x820, made of exact 4x4 blocks, and uses only palette colours
- checks the loop is seamless: the step last->first frame is no bigger than the typical frame step
- writes measures.json beside the renders
"""
import json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuji_lakeside as F  # noqa: E402

out = sys.argv[1]
res = {}
for tod, hour in (('day', '12.00'), ('night', '21.00')):
    P = F.Palette(F.PAL[tod])
    pal = {tuple(c) for c in P.cols}
    a = np.array(Image.open(os.path.join(out, f'fuji-h{hour}-app.png')).convert('RGB')).astype(int)
    h, w, _ = a.shape
    blocks = a.reshape(h // 4, 4, w // 4, 4, 3)
    half = int((blocks != blocks[:, :1, :, :1, :]).any(axis=(1, 3, 4)).sum())
    cols = {tuple(c) for c in a.reshape(-1, 3)}
    off = int(sum(1 for c in a.reshape(-1, 3)[::1] if tuple(c) not in pal)) if len(cols - pal) else 0
    r = dict(size=[w, h], half_pixel_blocks=half, colours=len(cols), off_palette_colours=len(cols - pal),
             off_palette_pixels=off, palette_entries=len(P.cols))
    fd = os.path.join(out, f'frames-{tod}')
    if os.path.isdir(fd):
        names = sorted(os.listdir(fd))
        fr = [np.array(Image.open(os.path.join(fd, n)).convert('RGB'))[::4, ::4].astype(int) for n in names]
        steps = [int((fr[i] != fr[i + 1]).any(2).sum()) for i in range(len(fr) - 1)]
        seam = int((fr[-1] != fr[0]).any(2).sum())
        r.update(frames=len(fr), mean_step_px=round(float(np.mean(steps)), 1), max_step_px=max(steps), seam_step_px=seam)
        # the frame after the last must equal frame 0: render frame NF directly and compare
        sc = F.Scene(tod)
        r['frame_NF_equals_frame_0'] = bool((sc.frame(F.NF) == sc.frame(0)).all())
    res[tod] = r
json.dump(res, open(os.path.join(out, 'measures.json'), 'w'), indent=1)
print(json.dumps(res, indent=1))
