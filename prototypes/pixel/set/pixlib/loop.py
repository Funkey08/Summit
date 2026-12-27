"""Loops: render frames, export GIF, check the seam.

GIF timing: GIF stores each frame delay in whole centiseconds (1/100 s). 12 fps would need 83.3 ms, which a GIF
stores as 8 cs = 80 ms = 12.5 fps, over the set's 12 fps cap. So loops use `frame_ms=90` (11.1 fps, the default)
or 100 (10 fps); save_gif refuses any delay that is not a whole number of centiseconds instead of letting the
file silently play at another speed. Pick nf for a 4-8 s loop: 90 ms x 48..88 frames, 100 ms x 40..80.

Seam: frame(nf) == frame(0) is trivially true for any scene driven by `fi % nf`, so `seam_diff` alone proves
little. `seam_step` is the real test: the last->first step (pixels changed between frame nf-1 and frame 0)
must be no bigger than the largest ordinary step (frame i -> i+1). A pop at the seam (a threshold that all
crosses at t=0, `int(t*K) % m` with K not a multiple of m) shows up as a seam step far above the median.
"""
import numpy as np
from PIL import Image
from .canvas import to_pimage, FPS

FRAME_MS = 90


def render_loop(frame_fn, nf):
    """[frame_fn(fi) for fi in range(nf)] plus the seam frame frame_fn(nf). Returns (frames, seam_frame).
    The seam frame only means something if frame_fn does not wrap fi modulo nf itself."""
    return [frame_fn(fi) for fi in range(nf)], frame_fn(nf)


def seam_diff(frames, seam_frame):
    """Pixels differing between frame 0 and frame N (0 for a seamless loop; trivially 0 if frame() wraps fi)."""
    return int((frames[0] != seam_frame).sum())


def seam_step(frames):
    """The seam test that matters: changed pixels between consecutive frames, including last -> first.

    Returns {'seam': last->first changed pixels, 'max': largest ordinary step, 'median': median ordinary step,
    'ratio': seam / max, 'ok': seam <= max}. Record 'seam', 'max' and 'median' in the peak note."""
    n = len(frames)
    steps = [int((frames[i] != frames[i + 1]).sum()) for i in range(n - 1)]
    seam = int((frames[-1] != frames[0]).sum())
    mx = max(steps) if steps else 0
    med = float(np.median(steps)) if steps else 0.0
    return {'seam': seam, 'max': mx, 'median': med, 'ratio': round(seam / mx, 3) if mx else 0.0,
            'ok': seam <= mx}


def gif_delay_ms(frame_ms=None, fps=None):
    """The delay to write, in ms; raises ValueError unless it is a whole number of centiseconds."""
    if frame_ms is None:
        frame_ms = FRAME_MS if fps is None else 1000.0 / fps
    if abs(frame_ms / 10 - round(frame_ms / 10)) > 1e-9:
        raise ValueError(f'GIF delay {frame_ms:.2f} ms is not a whole number of centiseconds; GIF would store '
                         f'{int(frame_ms // 10) * 10} ms. Use frame_ms=90 (11.1 fps) or 100 (10 fps).')
    return int(round(frame_ms))


def save_gif(P, frames, path, fps=None, scale=4, frame_ms=None):
    """Indexed GIF at scale (default x4 = 1280x820), looping forever, one fixed palette.

    frame_ms: delay per frame (default 90 = 11.1 fps). `fps` is the old argument: it is accepted only when
    1000/fps is a whole number of centiseconds (10 fps, 20 fps...); fps=12 raises (see module doc)."""
    ms = gif_delay_ms(frame_ms, fps)
    ims = [to_pimage(P, f, scale) for f in frames]
    ims[0].save(path, save_all=True, append_images=ims[1:], duration=ms, loop=0,
                optimize=False, disposal=1)
    return path
