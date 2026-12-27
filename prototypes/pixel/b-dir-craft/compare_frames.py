"""Compare two frame folders (0000.png ...) art pixel by art pixel; print per-folder totals.

Run:  uv run --with pillow python compare_frames.py DIR_A DIR_B [--scale 4]
"""
import os
import sys

from PIL import Image


def art(path, scale):
    im = Image.open(path).convert('RGB')
    w, h = im.size[0] // scale, im.size[1] // scale
    p = im.load()
    return [p[x * scale + scale // 2, y * scale + scale // 2] for y in range(h) for x in range(w)]


def main():
    a, b = sys.argv[1], sys.argv[2]
    scale = int(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 4
    names = sorted(n for n in os.listdir(a) if n.endswith('.png'))
    total, worst, bad = 0, 0, []
    for n in names:
        pa, pb = art(os.path.join(a, n), scale), art(os.path.join(b, n), scale)
        d = sum(1 for u, v in zip(pa, pb) if u != v)
        total += d
        worst = max(worst, d)
        if d:
            bad.append((n, d))
    print('frames %d, differing art pixels total %d, worst frame %d, frames with differences %d %s'
          % (len(names), total, worst, len(bad), bad[:8]))


if __name__ == '__main__':
    main()
