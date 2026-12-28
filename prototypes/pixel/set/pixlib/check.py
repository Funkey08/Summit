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


def hairlines(src, scale=4, min_len=6, h_min_len=None, rows=None, region=None, coords=False):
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
    broken lit crest row) also count: compare before/after and say which runs are deliberate.
    coords=True adds 'v_list'/'v_strict_list' [(x, y0, len)] and 'h_list'/'h_strict_list' [(x0, y, len)] in
    native frame coordinates (x4 = app coordinates), sorted; CLI: `python -m pixlib.check --runs <png>`."""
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
    out = dict(v_runs=vn, v_px=vp, h_runs=hn, h_px=hp, v_strict=vsn, h_strict=hsn)
    if coords:
        ox = oy = 0
        if region is not None:
            ox, oy = region[0], region[1]
        elif rows is not None:
            oy = rows[0]
        # native frame coordinates (x4 for app coordinates); vertical (x, y0, len), horizontal (x0, y, len)
        out['v_list'] = [(x + ox, y + oy, n) for x, y, n in _run_list(v, min_len)]
        out['h_list'] = [(x + ox, y + oy, n) for y, x, n in _run_list(h.T, h_min_len or min_len)]
        out['v_strict_list'] = [(x + ox, y + oy, n) for x, y, n in _run_list(vs, min_len)]
        out['h_strict_list'] = [(x + ox, y + oy, n) for y, x, n in _run_list(hs.T, h_min_len or min_len)]
    return out


def _run_list(m, min_len):
    """Runs of True along axis 0 of bool array m, length >= min_len: [(col, row0, len)]."""
    res = []
    run = np.zeros(m.shape[1], dtype=int)
    for y, row in enumerate(list(m) + [np.zeros(m.shape[1], dtype=bool)]):
        for c in np.nonzero((~row) & (run >= min_len))[0]:
            res.append((int(c), int(y - run[c]), int(run[c])))
        run = np.where(row, run + 1, 0)
    return sorted(res)


def _lum(rgb):
    """Perceived lightness L* (0-100) of an (..., 3) sRGB array."""
    c = np.asarray(rgb, dtype=float) / 255.0
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    y = 0.2126 * c[..., 0] + 0.7152 * c[..., 1] + 0.0722 * c[..., 2]
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def land_skyline(a):
    """Per-column first land row of a native RGB frame (H, W, 3). Sky colours = colours covering >= 0.5 % of
    the top 12 rows, plus lower sky bands found iteratively: a colour met at the current skyline in >= 15 % of
    the columns whose top edge there is level (std <= 3 px, range <= 12 px) is a sky band (a ridge's top is
    ragged). The skyline is the first row from the top where that row and the next 3 are all non-sky (a star,
    the moon or a cloud edge does not end it)."""
    f = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    hh, ww = f.shape
    top = f[:12].ravel()
    u, n = np.unique(top, return_counts=True)
    sky = set(u[n >= 0.005 * top.size].tolist())

    def skyline():
        notsky = ~np.isin(f, list(sky))
        ok = notsky[:-3] & notsky[1:-2] & notsky[2:-1] & notsky[3:]
        sl = np.where(ok.any(axis=0), ok.argmax(axis=0), hh)
        return sl

    for _ in range(8):
        sl = skyline()
        cols = np.nonzero(sl < hh)[0]
        at = f[sl[cols], cols]
        added = False
        skyL = _lum(np.stack([(np.array(list(sky)) >> 16) & 255, (np.array(list(sky)) >> 8) & 255,
                              np.array(list(sky)) & 255], axis=-1))
        for c in np.unique(at):
            xs = cols[at == c]
            if len(xs) < 0.15 * ww:
                continue
            t = sl[xs]
            cL = float(_lum(np.array([(c >> 16) & 255, (c >> 8) & 255, c & 255])))
            # a sky band: level top edge AND a lightness close to the sky's (a flat far shore is not)
            if t.std() <= 3 and t.max() - t.min() <= 12 and np.abs(skyL - cL).min() <= 8:
                sky.add(int(c))
                added = True
        if not added:
            break
    return skyline()


def night_values(src, scale=4, merge=4.0, min_share=0.03, skyline=None, y1=None):
    """Night value structure of the land (STYLE.md §10): the land must keep >= 3 distinguishable value steps,
    far lighter than near, and must not sink into one black mass.
    src: an exported PNG (scale x scale blocks) or a native RGB array. The land = every pixel below the
    skyline (land_skyline(), or pass skyline=(W,) rows) and above y1 (default: frame bottom; pass the
    waterline to leave a lake out). Returns
      steps:    value clusters among land pixels: colours sorted by L*, neighbours closer than `merge` L* joined,
                clusters holding >= min_share of the land counted (>= 3 required); a cluster spans at most
                3 x merge L* (a long smooth ramp still counts as several steps)
      spread:   L* p90 - p10 of the land (>= 12 wanted)
      p10/p50/p90, far_L / near_L: mean L* of the upper / lower third of each column's land (far > near),
      black_share: share of land pixels with L* < 12 (one black mass if it dominates)."""
    if isinstance(src, str):
        a = np.asarray(Image.open(src).convert('RGB')).astype(np.int32)[::scale, ::scale]
    else:
        a = np.asarray(src).astype(np.int32)
    hh, ww = a.shape[:2]
    sl = land_skyline(a) if skyline is None else np.asarray(skyline, dtype=int)
    yb = hh if y1 is None else int(y1)
    ys = np.arange(hh)[:, None]
    land = (ys >= sl[None, :]) & (ys < yb)
    if not land.any():
        return dict(steps=0, spread=0.0)
    L = _lum(a)
    lv = L[land]
    f = (a[..., 0] << 16) | (a[..., 1] << 8) | a[..., 2]
    u, first, n = np.unique(f[land], return_index=True, return_counts=True)
    lu = lv[first]
    order = np.argsort(lu)
    clusters, cur, last, start = [], 0, None, None
    for i in order:
        if last is not None and (lu[i] - last >= merge or lu[i] - start >= 3 * merge):
            clusters.append(cur)
            cur, start = 0, None
        if start is None:
            start = lu[i]
        cur += n[i]
        last = lu[i]
    clusters.append(cur)
    tot = float(land.sum())
    steps = sum(1 for c in clusters if c / tot >= min_share)
    depth = np.clip(yb - sl, 1, None)
    rel = (ys - sl[None, :]) / depth[None, :]
    far = land & (rel < 1 / 3)
    near = land & (rel >= 2 / 3)
    return dict(steps=int(steps), spread=round(float(np.percentile(lv, 90) - np.percentile(lv, 10)), 1),
                p10=round(float(np.percentile(lv, 10)), 1), p50=round(float(np.percentile(lv, 50)), 1),
                p90=round(float(np.percentile(lv, 90)), 1),
                far_L=round(float(L[far].mean()), 1) if far.any() else None,
                near_L=round(float(L[near].mean()), 1) if near.any() else None,
                black_share=round(float((lv < 12).mean()), 3), land_px=int(tot))


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    runs = '--runs' in sys.argv
    nightv = '--night' in sys.argv
    for p in args:
        hl = hairlines(p, coords=runs)
        lists = {k: hl.pop(k) for k in list(hl) if k.endswith('_list')}
        print(p, check_png(p), speckle(p, rows=(0, 70)), hl)
        for k, v in lists.items():
            print(f'  {k} (native x, y, len):', v)
        if nightv or '-h21' in p or 'night' in p:
            print('  night_values', night_values(p))
