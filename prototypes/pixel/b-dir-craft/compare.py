"""Compare two 1280x820 x4 pixel renders art pixel by art pixel.

Run:  uv run --with pillow python compare.py A.png B.png [--scale 4] [--diff OUT.png]

Samples the centre of every scale x scale block (one art pixel), counts art pixels whose RGB differs,
prints the count, the bounding box of the differences (art pixels) and optionally writes a diff map
(differing art pixels red over a dimmed copy of A, at native size x4).
"""
import sys

from PIL import Image


def main():
    a_path, b_path = sys.argv[1], sys.argv[2]
    scale = int(sys.argv[sys.argv.index('--scale') + 1]) if '--scale' in sys.argv else 4
    a = Image.open(a_path).convert('RGB')
    b = Image.open(b_path).convert('RGB')
    if a.size != b.size:
        print('size differs', a.size, b.size)
        sys.exit(1)
    w, h = a.size[0] // scale, a.size[1] // scale
    pa, pb = a.load(), b.load()
    diffs = []
    for y in range(h):
        for x in range(w):
            c = (x * scale + scale // 2, y * scale + scale // 2)
            if pa[c] != pb[c]:
                diffs.append((x, y))
    print('art pixels %dx%d, differing %d (%.3f%%)' % (w, h, len(diffs), 100.0 * len(diffs) / (w * h)))
    if diffs:
        xs = [d[0] for d in diffs]
        ys = [d[1] for d in diffs]
        print('bbox x %d..%d y %d..%d' % (min(xs), max(xs), min(ys), max(ys)))
        print('first', diffs[:12])
    if '--diff' in sys.argv:
        out = sys.argv[sys.argv.index('--diff') + 1]
        im = a.resize((w, h), Image.NEAREST).point(lambda v: v // 3)
        p = im.load()
        for x, y in diffs:
            p[x, y] = (255, 40, 40)
        im.resize((w * scale, h * scale), Image.NEAREST).save(out)


if __name__ == '__main__':
    main()
