"""Export the board Fuji (prototypes/pixel/b-dir-board/fuji_lakeside.py) to the pixel layer format
(docs/pixel-layers.md): indexed 320x205 layers, sprite sheets with per-frame tracks, a reflection item, palettes.

Run:  nice uv run --with pillow --with numpy python prototypes/pixel/export/board_fuji_export.py --out assets/pixel/fuji
      [--check]   recompose every loop frame from the written files and compare with Scene.frame (0 must differ)

The prototype's frame() is replayed stage by stage. Static stages are written from the prototype's own arrays;
each animated stage is recorded as the pixels it writes in each loop frame (cropped to the union box, identical
frames stored once), which is exact for any motion the prototype draws.
"""
import json, math, os, sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'b-dir-board'))
import fuji_lakeside as F  # noqa: E402

W, H, NF, FPS = F.W, F.H, F.NF, F.FPS
T = 255  # transparent index


def save_indexed(path, arr, cols):
    im = Image.fromarray(arr.astype(np.uint8), 'P')
    flat = []
    for c in cols:
        flat += list(c)
    im.putpalette(flat + [0] * (768 - len(flat)))
    im.save(path, optimize=False)


def as_layer(a):
    out = np.where(a >= 0, a, T).astype(np.int16)
    return out


class Stages:
    """The prototype's Scene.frame split into the stages of the stack (same code, same order)."""

    def __init__(self, sc):
        self.sc = sc

    def stars(self, img, fi):
        sc, P = self.sc, self.sc.P
        ph = 2 * math.pi * fi / NF
        if not sc.night:
            return
        for (x, y, b, sp) in sc.stars:
            if y >= F.FUJI[min(W - 1, x)] - 1 or img[y, x] == P('sun'):
                continue
            tw = math.sin(ph * (1 + int(b * 3)) + sp) > 0.3
            if b > 0.55 or tw:
                img[y, x] = P('star') if (b > 0.8 and tw) else P('star2')
        if 10 <= fi < 16:
            k = fi - 10
            for j in range(4):
                xx, yy = 60 + k * 6 - j, 20 + k * 2 - j // 2
                if j < 3 and 0 <= xx < W:
                    img[yy, xx] = P('star') if j == 0 else P('star2')

    def back_clouds(self, img, fi):
        ph = 2 * math.pi * fi / NF
        for c in self.sc.clouds:
            dx = int(round(1.5 * math.sin(ph + c['ph']) + (0.5 if c['band'] == 'back' else 0)))
            if c['band'] == 'back':
                F.blit(img, c['spr'], c['x'] + dx, c['y'])

    def flank_cloud(self, img, fi):
        ph = 2 * math.pi * fi / NF
        for c in self.sc.clouds:
            if c['band'] == 'flank':
                dx = int(round(1.5 * math.sin(ph + c['ph'])))
                F.blit(img, c['spr'], c['x'] + dx, c['y'])

    def trail(self, img, fi):
        sc, P, night = self.sc, self.sc.P, self.sc.night
        hx, hy, hi = sc.trail_point(0.55)
        for i, ((x, y), vis, pp) in enumerate(sc.trail):
            if i % 3 == 0 and vis and 0 <= int(x) < W and img[int(y), int(x)] != P('cloud', 0):
                img[int(round(y)), int(round(x))] = P('trail')
        hx, hy = int(round(hx)), int(round(hy))
        img[hy - 1, hx] = P('hiker')
        img[hy, hx] = P('hiker') if not night else P('trail')
        if night and (fi // 6) % 4 != 3:
            img[hy - 1, hx + 1] = P('hiker')

    def birds(self, img, fi):
        P = self.sc.P
        ph = 2 * math.pi * fi / NF
        u = fi / NF
        bx0 = -20 + u * (W + 60)
        flock = ((0, 0), (-7, 3), (-12, -2), (-17, 5), (-21, 1))
        frames = [[(-2, -1), (2, -1), (-1, 0), (1, 0), (0, 0)], [(-2, 0), (-1, 0), (1, 0), (2, 0), (0, 0)],
                  [(-1, 0), (1, 0), (0, 0), (-2, 1), (2, 1)], [(-2, 0), (-1, 0), (1, 0), (2, 0), (0, 0)]]
        for i, (dx, dy) in enumerate(flock):
            x = int(round(bx0 + dx))
            y = int(round(40 + dy + 1.2 * math.sin(ph * 4 + i)))
            f = (fi // 2 + i) % 4
            for ex, ey in frames[f]:
                if 0 <= x + ex < W and 0 <= y + ey < F.WATER_Y:
                    img[y + ey, x + ex] = P('bird')

    def shift(self, fi, y):
        ph = 2 * math.pi * fi / NF
        dy = y - F.WATER_Y
        return int(round(math.sin(y * 1.3 + ph * 4) * (0.35 + dy * 0.06)))

    def reflect(self, img, fi):
        sc = self.sc
        water = sc.P.ramp('water')
        upper = img.copy()
        for y in range(F.WATER_Y, H):
            src = 2 * F.WATER_Y - y - 1
            if src < 0:
                row = np.full(W, water[5], dtype=np.int16)
            else:
                row = sc.lut[np.roll(upper[src], self.shift(fi, y))]
            img[y] = row

    def ripples(self, img, fi):
        night, water = self.sc.night, self.sc.P.ramp('water')
        for y in range(F.WATER_Y, H):
            dy = y - F.WATER_Y
            drift = (fi * 2 // 3) if y % 2 else -(fi * 2 // 3)
            for x in range(W):
                n = (x + drift + (y * 37) % 64) % 64
                if dy > 7 and n < 1 + dy // 10:
                    img[y, x] = water[1] if not night else water[2]
                elif dy > 10 and 30 <= n < 31 + dy // 10 and y % 3 == 0:
                    img[y, x] = water[5]

    def edge_layer(self):
        sc = self.sc
        a = np.full((H, W), T, dtype=np.int16)
        e = sc.edge >= 0
        a[F.WATER_Y, e] = sc.edge[e]
        d = sc.edge_post >= 0
        a[F.WATER_Y + 1, d] = sc.edge_post[d]
        return a

    def glitter(self, img, fi):
        sc, P, night = self.sc, self.sc.P, self.sc.night
        water = P.ramp('water')
        gr = F.rng(1000 + (fi // 2) % (NF // 2))
        for k in range(26 if not night else 18):
            yy = F.WATER_Y + 2 + int(gr.random() ** 1.4 * (H - F.WATER_Y - 4))
            spread = 6 + (yy - F.WATER_Y) * 0.9
            xx = int(round(sc.orb_x + (gr.random() - 0.5) * 2 * spread))
            ln = 1 + int(gr.random() * 4)
            for j in range(ln):
                if 0 <= xx + j < W:
                    img[yy, xx + j] = P('glint') if j < ln - 1 or ln == 1 else water[0]

    def streaks(self, img, fi):
        sc, P = self.sc, self.sc.P
        if not sc.night:
            return
        water = P.ramp('water')
        ph = 2 * math.pi * fi / NF
        lr = F.rng(3000 + (fi // 3) % (NF // 3))
        for (lx, ly) in sc.lights:
            ln = 6 + 2 * (F.WATER_Y - ly) + int(lr.random() * 7)
            for yy in range(F.WATER_Y + 1, min(H, F.WATER_Y + 1 + ln)):
                if lr.random() < 0.85 - 0.6 * (yy - F.WATER_Y) / ln:
                    xx = lx + int(round(math.sin(yy * 1.3 + ph * 4) * 0.6))
                    if 0 <= xx < W:
                        img[yy, xx] = P('lamp') if (yy - F.WATER_Y) < 4 else P('win') if lr.random() < 0.5 else water[0]

    def boat(self, img, fi):
        P, night = self.sc.P, self.sc.night
        if night:
            return
        water = P.ramp('water')
        ph = 2 * math.pi * fi / NF
        bob = 1 if math.sin(ph * 2) > 0.3 else 0
        bx, by = 214, 167 + bob
        hull = P('wall', 0)
        for x in range(bx, bx + 7):
            img[by, x] = hull
        img[by, bx + 6] = P('wall', 1)
        for x in range(bx, bx + 7):
            img[by + 1, x] = P('roof', 1)
        for x in range(bx + 1, bx + 6):
            img[by + 2, x] = water[6]
        img[by - 1, bx + 2] = P('roof', 1)
        img[by - 1, bx + 3] = P('hiker')
        img[by - 2, bx + 3] = P('trunk', 0)

    def crown(self, img, fi):
        sc = self.sc
        ph = 2 * math.pi * fi / NF
        cs = int(round(0.6 * math.sin(ph * 2)))
        cm = sc.crown >= 0
        ys, xs = np.nonzero(cm)
        for y, x in zip(ys, xs):
            xx = x + (cs if y < 140 else 0)
            if 0 <= xx < W:
                img[y, xx] = sc.crown[y, x]

    def grass(self, img, fi):
        sc, P = self.sc, self.sc.P
        ph = 2 * math.pi * fi / NF
        sus, reed, bank = P.ramp('susuki'), P.ramp('reed'), P.ramp('bank')
        for b in sc.blades:
            for k in range(b['h']):
                sway = int(round(math.sin(ph * 3 + b['ph']) * (k / b['h']) ** 1.5 * 2.2))
                x, y = b['x'] + sway, b['base'] - k
                if not (0 <= x < W and 0 <= y < H):
                    continue
                if b['reed']:
                    c = reed[0] if k % 3 else reed[1]
                elif b['plume'] and k >= b['h'] - 3:
                    c = sus[0] if k == b['h'] - 1 else sus[1] if k == b['h'] - 2 else sus[2]
                    if x + 1 < W and k == b['h'] - 2:
                        img[y, x + 1] = sus[2]
                else:
                    c = bank[0] if k > b['h'] // 2 else bank[1]
                img[y, x] = c


def build_set(sc, setdir):
    """Writes one layer set (one index layout) and returns its motion dict."""
    os.makedirs(os.path.join(setdir, 'layers'), exist_ok=True)
    os.makedirs(os.path.join(setdir, 'sprites'), exist_ok=True)
    P = sc.P
    st = Stages(sc)
    shore = sc.shore.copy()
    shore[shore == -2] = P.ramp('water')[4]
    statics = {
        'sky': sc.sky.copy(),            # sky bands, sun or moon
        'hero': sc.fuji,                 # the cone
        'far': shore,                    # far shore: town, trees, inlets
        'water-edge': st.edge_layer(),   # calm runs and jetties on the waterline
        'foreground': sc.fg,             # bank, maple trunk
    }
    # the stack, back to front: (kind, name, stage function or None)
    plan = [('layer', 'sky'), ('anim', 'stars', st.stars), ('anim', 'clouds-back', st.back_clouds),
            ('layer', 'hero'), ('anim', 'cloud-flank', st.flank_cloud), ('anim', 'trail', st.trail),
            ('layer', 'far'), ('anim', 'birds', st.birds), ('reflect', 'water', None),
            ('anim', 'ripples', st.ripples), ('layer', 'water-edge'), ('anim', 'glitter', st.glitter),
            ('anim', 'light-streaks', st.streaks), ('anim', 'boat', st.boat), ('layer', 'foreground'),
            ('anim', 'maple-crown', st.crown), ('anim', 'grass', st.grass)]
    # replay every frame stage by stage, recording what each animated stage writes
    writes = {p[1]: [] for p in plan if p[0] == 'anim'}
    shifts = []
    for fi in range(NF):
        img = np.full((H, W), -1, dtype=np.int16)
        for p in plan:
            if p[0] == 'layer':
                a = as_layer(statics[p[1]])
                m = a != T
                img[m] = a[m]
            elif p[0] == 'reflect':
                st.reflect(img, fi)
            else:
                before = img.copy()
                p[2](img, fi)
                writes[p[1]].append(np.where(img != before, img, T))
        assert (img == sc.frame(fi)).all(), f'stage replay differs at frame {fi}'
        shifts.append([st.shift(fi, y) for y in range(F.WATER_Y, H)])
    stack = []
    for p in plan:
        if p[0] == 'layer':
            path = f'layers/{p[1]}.png'
            save_indexed(os.path.join(setdir, path), as_layer(statics[p[1]]), P.cols)
            stack.append({'type': 'layer', 'name': p[1], 'png': path})
        elif p[0] == 'reflect':
            stack.append({'type': 'reflect', 'name': 'water', 'axis': F.WATER_Y,
                          'fill': int(P.ramp('water')[5]), 'lut': [int(v) for v in sc.lut],
                          'shift': shifts})
        else:
            fr = writes[p[1]]
            used = np.zeros((H, W), bool)
            for a in fr:
                used |= a != T
            if not used.any():
                continue
            ys, xs = np.nonzero(used)
            y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
            uniq, track = [], []
            keys = {}
            for a in fr:
                c = a[y0:y1, x0:x1]
                if not (c != T).any():
                    track.append([-1, 0, 0])
                    continue
                k = c.tobytes()
                if k not in keys:
                    keys[k] = len(uniq)
                    uniq.append(c)
                track.append([keys[k], int(x0), int(y0)])
            # one track entry per loop frame; shorten to the smallest period that repeats
            for per in range(1, NF + 1):
                if NF % per == 0 and all(track[i] == track[i % per] for i in range(NF)):
                    track = track[:per]
                    break
            fw, fh = int(x1 - x0), int(y1 - y0)
            sheet = np.concatenate(uniq, axis=1)
            path = f'sprites/{p[1]}.png'
            save_indexed(os.path.join(setdir, path), sheet, P.cols)
            stack.append({'type': 'sprite', 'name': p[1], 'sheet': path, 'frameWidth': fw, 'frameHeight': fh,
                          'frames': len(uniq), 'track': track})
    return {'fps': FPS, 'loopFrames': NF, 'cycles': [], 'stack': stack}


def compose(setdir, motion, fi):
    """Reference compositor for the format (what the Swift PixelLayerScene does)."""
    img = np.full((H, W), 0, dtype=np.int16)
    for it in motion['stack']:
        if it['type'] == 'layer':
            a = np.array(Image.open(os.path.join(setdir, it['png'])))
            m = a != T
            img[m] = a[m]
        elif it['type'] == 'sprite':
            k, x0, y0 = it['track'][fi % len(it['track'])]
            if k < 0:
                continue
            s = np.array(Image.open(os.path.join(setdir, it['sheet'])))
            fw, fh = it['frameWidth'], it['frameHeight']
            c = s[:, k * fw:(k + 1) * fw]
            for y in range(fh):
                for x in range(fw):
                    if c[y, x] != T and 0 <= x0 + x < W and 0 <= y0 + y < H:
                        img[y0 + y, x0 + x] = c[y, x]
        elif it['type'] == 'reflect':
            ax = it['axis']
            sh = it['shift'][fi % len(it['shift'])]
            lut = np.array(it['lut'])
            upper = img.copy()
            for y in range(ax, H):
                src = 2 * ax - y - 1
                img[y] = it['fill'] if src < 0 else lut[np.roll(upper[src], sh[y - ax])]
    return img


def main():
    out = sys.argv[sys.argv.index('--out') + 1]
    os.makedirs(out, exist_ok=True)
    keyframes, motions = {}, {}
    for tod, name in (('day', 'noon'), ('night', 'night')):
        sc = F.Scene(tod)
        setdir = os.path.join(out, name)
        motion = build_set(sc, setdir)
        json.dump(motion, open(os.path.join(setdir, 'motion.json'), 'w'), separators=(',', ':'))
        motions[name] = (sc, setdir, motion)
        keyframes[name] = {'set': name, 'colors': ['%02x%02x%02x' % tuple(c) for c in sc.P.cols]}
    pal = {'format': 'summit-pixel-layers/1', 'width': W, 'height': H, 'transparent': T,
           'default': 'noon', 'keyframes': keyframes,
           'phases': {'night': 'night', 'blue': 'night', 'dawn': 'noon', 'goldenAM': 'noon', 'day': 'noon',
                      'goldenPM': 'noon', 'dusk': 'noon'},
           'sweep': None}
    json.dump(pal, open(os.path.join(out, 'palettes.json'), 'w'), indent=1)
    print('wrote', out)
    if '--check' in sys.argv:
        for name, (sc, setdir, motion) in motions.items():
            bad = 0
            for fi in range(NF):
                bad += int((compose(setdir, motion, fi) != sc.frame(fi)).sum())
            print(f'{name}: {NF} frames recomposed from the files, {bad} pixels differ')


if __name__ == '__main__':
    main()
