"""Compare every loop frame of the board port with the prototype, art pixel by art pixel.

Run:  uv run --with pillow python compare_frames_board.py <proto_out> <port_out> <n_frames>
proto_out holds frames-day/ and frames-night/ (fuji_lakeside.py --loop); port_out holds
fuji-h12.00-frames/ and fuji-h21.00-frames/ (summit-scene-snap --pixel-frames N --direction board).
"""
import os
import sys

from PIL import Image


def art(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size[0] // 4, im.size[1] // 4
    p = im.load()
    return im.size, [p[x * 4 + 2, y * 4 + 2] for y in range(h) for x in range(w)]


def main():
    proto, port, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
    total = 0
    for tod, hour in (('day', '12.00'), ('night', '21.00')):
        bad_frames = []
        for fi in range(n):
            sa, a = art(os.path.join(proto, 'frames-' + tod, '%04d.png' % fi))
            sb, b = art(os.path.join(port, 'fuji-h%s-frames' % hour, '%04d.png' % fi))
            d = sum(1 for u, v in zip(a, b) if u != v) if sa == sb else len(a)
            if d:
                bad_frames.append((fi, d))
            total += d
        print(tod, 'frames', n, 'with differences', len(bad_frames), bad_frames[:10])
    print('differing art pixels over all frames', total)


if __name__ == '__main__':
    main()
