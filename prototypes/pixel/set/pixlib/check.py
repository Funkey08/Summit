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


def _runs(m, min_len):
    """Runs of True along axis 0 of bool array m with length >= min_len: (count, pixels)."""
    n = px = 0
    run = np.zeros(m.shape[1], dtype=int)
    for row in list(m) + [np.zeros(m.shape[1], dtype=bool)]:
        ended = (~row) & (run >= min_len)
        n += int(ended.sum())
        px += int(run[ended].sum())
        run = np.where(row, run + 1, 0)
    return n, px


def hairlines(src, scale=4, min_len=6, h_min_len=None, rows=None, region=None):
    """1-px lines (the set bans hairlines and sticks). src: an exported PNG path (scale x scale blocks) or a
    native index/RGB array (scale ignored).

    vertical:   a pixel whose colour differs from BOTH its left and right neighbour, stacked in a column
                for >= min_len rows (combed flutes, 1-px trunks/snags/poles, scratch ribs).
    horizontal: a pixel differing from BOTH its upper and lower neighbour, in a row for >= h_min_len
                columns (default = min_len): ruled crest rims, 1-row cirrus streaks, ruled waterlines.
    rows=(y0, y1) / region=(x0, y0, x1, y1) in native px limit the count. Returns
    {'v_runs', 'v_px', 'h_runs', 'h_px', 'v_strict', 'h_strict'}: *_strict counts only lines lying on one
    surface (both neighbours the same colour: sticks, scratches, streaks); the loose counts also include 1-px
    lit/shade stripes between two surfaces (a 3-px trunk's lit edge). Deliberate 1-px features (poles, masts, a
    broken lit crest row) also count: compare before/after and say which runs are deliberate."""
    if isinstance(src, str):
        a = np.asarray(Image.open(src).convert('RGB')).astype(np.int32)[::scale, ::scale]
    else:
        a = np.asarray(src).astype(np.int32)
    if a.ndim == 3:
        a = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    if region is not None:
        x0, y0, x1, y1 = region
        a = a[y0:y1, x0:x1]
    elif rows is not None:
        a = a[rows[0]:rows[1]]
    v = np.zeros(a.shape, dtype=bool)
    v[:, 1:-1] = (a[:, 1:-1] != a[:, :-2]) & (a[:, 1:-1] != a[:, 2:])
    h = np.zeros(a.shape, dtype=bool)
    h[1:-1, :] = (a[1:-1, :] != a[:-2, :]) & (a[1:-1, :] != a[2:, :])
    vn, vp = _runs(v, min_len)
    hn, hp = _runs(h.T, h_min_len or min_len)
    # strict: the line lies on ONE surface (both neighbours the same colour): sticks, scratches, streaks;
    # the loose count also includes 1-px lit/shade stripes between two different surfaces (a trunk's lit edge)
    vs = v.copy()
    vs[:, 1:-1] &= a[:, :-2] == a[:, 2:]
    hs = h.copy()
    hs[1:-1, :] &= a[:-2, :] == a[2:, :]
    vsn, _ = _runs(vs, min_len)
    hsn, _ = _runs(hs.T, h_min_len or min_len)
    return dict(v_runs=vn, v_px=vp, h_runs=hn, h_px=hp, v_strict=vsn, h_strict=hsn)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        print(p, check_png(p), speckle(p, rows=(0, 70)), hairlines(p))
