"""Rock structure painted after the label clean-up (STYLE.md sec. 5.2): scree aprons under cliffs and ledge
lines across faces, in the rock ramp's own inks. Never noise speckle. Big structure (faces, ribs, aretes) comes
from the DEM light bands + terrain.py's `ribs`/`rock_elong`/`tone_smooth`; these only add what the DEM misses.
"""
import numpy as np
from PIL import ImageDraw

from . import grain


def apron(img, x, y_top, y_bot, half_top, inks, seed=1):
    """One pale scree apron per gully: already wide where it leaves the rock (half-width ~ dy^0.7), radial
    streaks in the ramp's lit ink, rock colour between aprons. inks = [shade, mid, lit]."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    dr = ImageDraw.Draw(img)
    ys = np.linspace(y_top, y_bot, 12)
    half = half_top + (ys - y_top) ** 0.7 * 1.4
    left = [(x - hh + rng.normal(0, s), y) for hh, y in zip(half, ys)]
    right = [(x + hh + rng.normal(0, s), y) for hh, y in zip(half[::-1], ys[::-1])]
    dr.polygon(left + right, fill=inks[1])
    for k in range(3):
        o = rng.uniform(-0.6, 0.6)
        dr.polygon([(x + o * half_top, y_top), (x + o * half[-1] - 1.2 * s, y_bot), (x + o * half[-1] + 1.2 * s, y_bot)],
                   fill=inks[2])


def ledges(img, mask, inks, period=14.0, tilt=0.08, seed=2, keep=0.55):
    """Broken ledge lines across a rock face mask (bool HxW, canvas px): 2 app px tall shade lines following a
    tilt, each ledge its own length; only `keep` of every line drawn (no zebra)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    H, W = mask.shape
    arr = np.asarray(img).copy()
    yy, xx = np.mgrid[0:H, 0:W]
    ph = (yy + tilt * xx) / (period * s)
    line = (ph % 1.0) < (2.0 / period)
    nz = np.sin(xx / (40 * s) + np.floor(ph) * 2.3) > (1 - 2 * keep)
    m = mask & line & nz
    arr[m] = inks[0]
    from PIL import Image
    return Image.fromarray(arr)
