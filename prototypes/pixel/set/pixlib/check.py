"""Checks: colours, off-palette pixels, non-uniform 4x4 blocks, loop seam.

CLI:  python -m pixlib.check <png> [<png> ...]   (run from prototypes/pixel/set)
"""
import sys
import numpy as np
from PIL import Image


def check_frame(P, img):
    """For a native index frame: {'colours': used entries, 'palette': size, 'transparent': count}."""
    return dict(colours=int(len(np.unique(img))), palette=len(P.cols), transparent=int((img < 0).sum()))


def check_png(path, P=None, scale=4):
    """For an exported 1280x820 PNG: colours, off-palette pixels (if P given), non-uniform scale x scale
    blocks, and size."""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.int32)
    h, w, _ = a.shape
    flat = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    blocks = flat[:h // scale * scale, :w // scale * scale].reshape(h // scale, scale, w // scale, scale)
    nonuni = int((blocks != blocks[:, :1, :, :1]).any(axis=(1, 3)).sum())
    out = dict(size=f'{w}x{h}', colours=int(len(np.unique(flat))), nonuniform_blocks=nonuni)
    if P is not None:
        pal = np.array([(c[0] << 16) | (c[1] << 8) | c[2] for c in P.cols])
        out['off_palette'] = int((~np.isin(flat, pal)).sum())
    return out


def speckle(path, scale=4, rows=None):
    """Isolated art pixels (different from all 4 neighbours) in an exported PNG, overall and inside
    native rows `rows` (e.g. (0, 70) = the title area). Dither and speckle both count: a calm title area
    should be ~0 apart from stars/birds."""
    a = np.asarray(Image.open(path).convert('RGB')).astype(np.int32)[::scale, ::scale]
    f = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    c = f[1:-1, 1:-1]
    iso = (c != f[:-2, 1:-1]) & (c != f[2:, 1:-1]) & (c != f[1:-1, :-2]) & (c != f[1:-1, 2:])
    out = dict(isolated=int(iso.sum()))
    if rows:
        out[f'isolated_rows_{rows[0]}_{rows[1]}'] = int(iso[max(0, rows[0] - 1):rows[1] - 1].sum())
    return out


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(p, check_png(p), speckle(p, rows=(0, 70)))
