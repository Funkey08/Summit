"""TEMPLATE for a new mountain of the pixel set (copy to prototypes/pixel/set/<peak-id>.py; see STYLE.md 13).

Draws: banded sky with a calm title area, sun/moon, irregular cumulus at real altitude, far value bands from
the ridge layers before the hero, the hero with snow fingers, near bands after it, a grown hamlet, trees by
species, birds; night = keyframe palette + stars + lit windows + headlamps on the trail.
Replace every 'TODO' with what the photos and notes say.

Run: nice uv run --with pillow --with numpy python prototypes/pixel/set/<peak-id>.py --out <dir> [--loop]
"""
import argparse, json, math, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixlib import (W, H, layer, put, stamp, rng, vnoise, Palette, paint_sky, paint_orb, star_field, draw_stars,
                    cloud_sprite, blit, Mountain, paint_hero, paint_band, tree, house, draw_birds, headlamp,
                    make_lut, paint_lake, waterline, Glitter,
                    save_still, save_gif, seam_diff, seam_step, check_png, check_frame, mark, export_scene)

PEAK = 'matterhorn'                 # TODO: the peak id (extension/data/mountains/<id>.json)
FRAME_MS, NF = 90, 72               # 6.5 s loop at 11.1 fps (GIF delays are whole centiseconds)
SUMMIT_FRAC = None                  # TODO: None = centred crop; 0.66 = summit at 66 % of the width
SNOW_M, ROCK_M = 3200, 2500         # TODO: snow line and treeline (m) for the climb's season
LIGHT = 'left'                      # TODO: sun side of the hero ('left', 'right', 'back')
BASE_ELEV = 1600                    # TODO: elevation (m) at the hero's foot row (horizon)

PAL = {                             # TODO: hue-shift these toward the photos (STYLE.md 2)
    'noon': dict(
        sky=['#3b78c8', '#4a8ad6', '#5f9de0', '#7bb0e6', '#98c3ec', '#b8d6f0'],
        sun='#fffbea', cloud=['#ffffff', '#e1e9f2', '#b8c8da', '#94a9c4'],
        snow=['#f7f9fc', '#d6e1ef', '#aebfda', '#8b9cc2'],
        rock=['#a08f86', '#7f7378', '#62606c', '#4a4b5c'],
        forest=['#5f7a5a', '#4a6350', '#384d43', '#283a36'],
        haze=['#a6b9d6', '#8ea5c8', '#7890b8', '#647ca6'],
        hill=['#7f8a5c', '#66734e', '#4f5c42', '#3a4636'],
        roof=['#6a4a3c', '#4a342c'], wall=['#e6dfcf', '#c4bcae', '#8f8a86', '#5e5c62'],
        win='#5f6676', lamp='#5f6676', trunk=['#5a4434', '#3a2c24'],
        bank=['#8a8a54', '#6c6e42', '#525634', '#3b4028', '#282c1c'],
        bird='#2b3446', hiker='#ff6b3d', headlamp='#ff6b3d', trail='#c8c0b4', star='#ffffff', star2='#ffffff',
        water=['#a8c9e6', '#7fb0dc', '#5b95c9', '#4a83b9', '#3c70a6', '#305e91', '#264d7c'], glint='#ffffff',
    ),
    'night': dict(
        sky=['#04070f', '#080e1e', '#0d162e', '#132040', '#1a2a50', '#24365f'],
        sun='#f1edd8', cloud=['#6c7ba3', '#55638c', '#404d75', '#2e395b'],
        snow=['#c9d5f0', '#a1afd6', '#7987b5', '#5a6795'],
        rock=['#3c4268', '#33395c', '#2a304f', '#222742'],
        forest=['#1f2a3c', '#1a2333', '#141c2b', '#0f1622'],
        haze=['#2a3862', '#243158', '#1e2a4e', '#192444'],
        hill=['#1a2230', '#151c28', '#111722', '#0d121b'],
        roof=['#1b2236', '#10141f'], wall=['#4a4f62', '#3a3f52', '#2d3244', '#23283a'],
        win='#ffcf6e', lamp='#ffaf52', trunk=['#17121a', '#0f0c12'],
        bank=['#262a26', '#1e221e', '#171a17', '#111311', '#0a0c0a'],
        bird='#9aa6c8', hiker='#fff0be', headlamp='#fff4c8', trail='#3d4566', star='#fff8e6', star2='#9aa6c8',
        water=['#3b4f80', '#2c3d6a', '#223259', '#1b2a4c', '#152241', '#101b36', '#0b142a'], glint='#f1edd8',
    ),
}
HOURS = {'noon': '12.00', 'night': '21.00'}


class Scene:
    def __init__(self, tod):
        self.night = night = tod == 'night'
        self.P = P = Palette(PAL[tod], keep_apart=[{'rock', 'forest'}])
        self.M = M = Mountain(PEAK, summit_frac=SUMMIT_FRAC)
        self.bottom = bottom = H if M.water_y is None else M.water_y
        hz = int(min(H - 20, M.horizon_y))
        self.sky = layer()
        paint_sky(P, self.sky, hz, calm=70)
        self.orb = (262, 26, 4.6) if night else (268, 14, 5.5)      # TODO: keep it out of the title corner
        paint_orb(P, self.sky, *self.orb, crescent=night)
        self.skyset = set(P.ramp('sky'))
        # far bands: every ridge layer before the hero, far = light haze steps
        self.land = layer()
        mask = np.zeros((H, W), dtype=np.uint8)
        for i in range(M.peak_layer):
            paint_band(P, self.land, M.ridges[i], bottom, 'haze', seed=60 + i, bump=0.6)
        paint_hero(P, self.land, mask, M, bottom,
                   zones=[('snow', SNOW_M, 220), ('rock', ROCK_M, 150), ('forest', -1e9, 0)],
                   light=LIGHT, base_elev=BASE_ELEV, fingers=500)
        self.hero_mask = mask.copy()
        for i in range(M.peak_layer + 1, len(M.ridges)):
            paint_band(P, self.land, np.maximum(M.ridges[i], 0), bottom, 'hill' if i == len(M.ridges) - 1 else 'forest',
                       seed=70 + i)
        # clouds at real altitude (TODO from photos); never in the title corner (x < 120, y < 70)
        r = rng(19)
        self.clouds = [dict(x=x, y=y, band=b, spr=cloud_sprite(P, r, w, h)) for (x, y, w, h, b) in
                       ((190, 40, 40, 10, 'back'), (40, 96, 34, 9, 'flank'))]
        # a hamlet grown on the near band (TODO: real buildings from the photos)
        self.near = layer()
        self.lights = []
        top = M.ridges[-1]
        cx = 60
        gy = int(min(bottom - 3, top[cx] + 8))
        for k, (dx, w) in enumerate(((0, 5), (7, 4), (13, 6), (22, 4))):
            house(self.near, cx + dx, gy + (k % 2), w, 3, P, roof='gable', night=night, lights=self.lights, r=r)
        for x in range(30, 300, 9):                                     # trees by species on the near band
            ty = int(min(bottom - 1, top[x] + 4 + r.random() * 6))
            tree(self.near, x + r.random() * 4, ty, 6 + int(r.random() * 4), 'conifer', P.ramp('forest'),
                 P.ramp('trunk'), r)
        self.stars = star_field(5, 120, 110)
        # water (if the view has a lake) and a foreground bank (TODO: real foreground from the photos)
        if M.water_y is not None:
            self.lut = make_lut(P, ['water', 'snow', 'rock', 'forest', 'hill'])
            self.edge = waterline(P, night=night)
            self.glitter = Glitter(P, self.orb[0], bottom + 3, H - 14, n=24, seed=1000)
        self.fg = layer()
        nz = vnoise(83)
        bank = P.ramp('bank')
        for x in range(W):
            t = 194 + int(round((nz(x * 0.05) - 0.5) * 5))
            for y in range(t, H):
                d = y - t
                self.fg[y, x] = bank[0 if d == 0 else 1 if d < 3 else 2 if d < 7 else 3]

    def frame(self, fi):
        # mark(name, img) closes a stage for the app exporter (no-op otherwise): same names, same order every frame
        P, night, M = self.P, self.night, self.M
        img = self.sky.copy()
        mark('sky', img)
        if night:
            draw_stars(P, img, self.stars, fi, NF, below=np.minimum(M.hero, H - 1).astype(int), sky=self.skyset)
        mark('stars', img)
        for c in self.clouds:
            if c['band'] == 'back':
                blit(img, c['spr'], c['x'], c['y'])
        mark('clouds-back', img)
        stamp(img, self.land)
        mark('hero', img)
        for c in self.clouds:
            if c['band'] == 'flank':
                blit(img, c['spr'], c['x'], c['y'])
        mark('cloud-flank', img)
        # trail + climbers: by day one hiker; at night a string of headlamps if the real climb is at night
        for i, (x, y, vis, p) in enumerate(M.trail):
            if i % 3 == 0 and vis and 0 <= x < W and 0 <= y < H and self.hero_mask[int(y), int(x)]:
                img[int(y), int(x)] = P('trail')
        for j, p in enumerate((0.55,) if not night else (0.35, 0.5, 0.62)):
            hx, hy = (int(round(v)) for v in M.trail_point(p))
            if night:
                headlamp(img, P, hx, hy - 1, fi + j * 7)
            else:
                put(img, hx, hy - 1, P('hiker'))
                put(img, hx, hy, P('hiker'))
        mark('trail', img)
        stamp(img, self.near)
        mark('near', img)
        draw_birds(img, P('bird'), fi, NF, 60, ymax=self.bottom)
        mark('birds', img)
        if self.M.water_y is not None:      # a lake: whole-pixel mirror, broken waterline, glitter
            upper = img.copy()
            paint_lake(P, img, upper, self.bottom, self.lut, fi, NF, edge=self.edge, night=night)   # marks 'water'
            mark('water-detail', img)
            self.glitter.draw(img, fi)
            mark('glitter', img)
        stamp(img, self.fg)
        mark('foreground', img)
        return img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True)
    ap.add_argument('--loop', action='store_true')
    ap.add_argument('--export', default=None, help='write the app layer folder (summit-pixel-layers/1) here')
    ap.add_argument('--check', action='store_true', help='with --export: recompose every loop frame from the files')
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.export:
        print('export', export_scene(lambda tod: Scene(tod), {'noon': 'noon', 'night': 'night'}, a.export, NF,
                                     FRAME_MS, check=a.check))
    stats = {}
    for tod in ('noon', 'night'):
        sc = Scene(tod)
        f0 = sc.frame(0)
        app, _ = save_still(sc.P, f0, a.out, PEAK, HOURS[tod])
        stats[tod] = dict(check_frame(sc.P, f0), **check_png(app, sc.P))
        if a.loop:
            frames = [sc.frame(fi) for fi in range(NF)]
            stats[tod]['seam_pixels'] = seam_diff(frames, sc.frame(NF))
            stats[tod]['seam_step'] = seam_step(frames)          # last->first step must be <= the max step
            save_gif(sc.P, frames, os.path.join(a.out, f'b-pixel-{PEAK}{"" if tod == "noon" else "-night"}-loop.gif'),
                     frame_ms=FRAME_MS)
    json.dump(stats, open(os.path.join(a.out, 'stats.json'), 'w'), indent=1)
    print(json.dumps(stats))


if __name__ == '__main__':
    main()
