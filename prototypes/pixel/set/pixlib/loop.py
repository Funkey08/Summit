"""Loops: render frames, export GIF, check the seam (frame nf must equal frame 0)."""
import numpy as np
from PIL import Image
from .canvas import to_pimage, FPS


def render_loop(frame_fn, nf):
    """[frame_fn(fi) for fi in range(nf)] plus the seam frame frame_fn(nf). Returns (frames, seam_frame)."""
    return [frame_fn(fi) for fi in range(nf)], frame_fn(nf)


def seam_diff(frames, seam_frame):
    """Pixels differing between frame 0 and frame N (must be 0 for a seamless loop)."""
    return int((frames[0] != seam_frame).sum())


def save_gif(P, frames, path, fps=FPS, scale=4):
    """Indexed GIF at scale (default x4 = 1280x820), looping forever, one fixed palette."""
    ims = [to_pimage(P, f, scale) for f in frames]
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=int(round(1000 / fps)), loop=0,
                optimize=False, disposal=1)
    return path
