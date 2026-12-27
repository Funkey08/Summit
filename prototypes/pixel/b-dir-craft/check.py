"""Deterministic checks (craft guide rule 10) for the b-dir-craft prototype.

uv run --with pillow python check.py RENDERDIR FRAMESDIR
Prints JSON: size, integer scale (every 4x4 block uniform), colours per frame, palette entries,
off-palette pixels, loop seamlessness (render at t = LOOP_S equals t = 0)."""
import json
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fuji_pixel as fp  # noqa: E402


def block_faults(im, s):
    px = im.load()
    w, h = im.size
    bad = 0
    for by in range(0, h, s):
        for bx in range(0, w, s):
            c = px[bx, by]
            for y in range(by, by + s):
                for x in range(bx, bx + s):
                    if px[x, y] != c:
                        bad += 1
                        break
                else:
                    continue
                break
    return bad


def frame_stats(path, pal):
    im = Image.open(path).convert('RGB')
    cols = im.getcolors(1 << 20)
    palset = set(pal)
    off = sum(n for n, c in cols if c not in palset)
    return {'size': list(im.size), 'colours': len(cols), 'off_palette_px': off,
            'non_uniform_4x4_blocks': block_faults(im, fp.SCALE)}


def main():
    rdir, fdir = sys.argv[1], sys.argv[2]
    out = {'native': [fp.W, fp.H], 'scale': fp.SCALE, 'palette_entries': len(fp.NAMES),
           'cycling_entries': sum(len(r) for r, _ in fp.CYCLES),
           'cycles': [[len(r), rate] for r, rate in fp.CYCLES]}
    dpal = fp.build_palette(fp.DAY, fp.DAY_R1, fp.DAY_R2, fp.DAY_R3, 0.0)
    npal = fp.build_palette(fp.NIGHT, fp.NIGHT_R1, fp.NIGHT_R2, fp.NIGHT_R3, 0.0)
    out['distinct_palette_colours_day'] = len(set(dpal))
    out['distinct_palette_colours_night'] = len(set(npal))
    out['h12'] = frame_stats(os.path.join(rdir, 'fuji-h12.00-app.png'), dpal)
    out['h21'] = frame_stats(os.path.join(rdir, 'fuji-h21.00-app.png'), npal)
    frames = sorted(f for f in os.listdir(fdir) if f.endswith('.png'))
    sc = fp.Scene()
    cmax, cmin, offt, badt = 0, 999, 0, 0
    for i, f in enumerate(frames):
        t = i / float(fp.FPS)
        pal = fp.build_palette(fp.DAY, fp.DAY_R1, fp.DAY_R2, fp.DAY_R3, t)
        st = frame_stats(os.path.join(fdir, f), pal) if i % 8 == 0 else None
        if st:
            cmax, cmin = max(cmax, st['colours']), min(cmin, st['colours'])
            offt += st['off_palette_px']
            badt += st['non_uniform_4x4_blocks']
    a = fp.render(sc, 0.0, False)
    b = fp.render(sc, fp.LOOP_S, False)
    out['loop'] = {'frames': len(frames), 'fps': fp.FPS, 'seconds': len(frames) / float(fp.FPS),
                   'colours_per_frame_min_max_sampled': [cmin, cmax], 'off_palette_px_sampled': offt,
                   'non_uniform_blocks_sampled': badt,
                   'seamless_t_end_equals_t0': a.tobytes() == b.tobytes() and a.getpalette() == b.getpalette()}
    # distinct frames: does anything move?
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main()
