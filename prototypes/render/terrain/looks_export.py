"""Export a finished terrain mountain into Track M's layered looks format (summit-looks/2, docs/looks-format.md)
from its tlib.motion marks, plus a seamless preview GIF.

    cd prototypes/render/terrain
    TERRAIN_OUT=$NIGHT/renders/terrain nice uv run --with numpy --with pillow --with scipy --with tifffile \
        --with imagecodecs --with pyproj python looks_export.py <peak_id> [--gif $NIGHT/media/terrain-<peak>-loop.gif]

What it does: replays the scene's main() for the app noon + night with TERRAIN_LOOKS=1 (tlib.motion then leaves
every marked layer OUT of the still, so the still is the clean back layer) and T.render writing the 2560x1640
canvas unresized into a scratch dir (your renders are never touched). Each mark becomes a sprite above `back`,
its alpha cut where later still drawing covers it (the image before the mark vs the final image), its motion
mapped from the terrain kind to a summit-looks/2 type (table in STYLE.md sec. 10). Night stars that the terrain
painted into the sky are lifted out of the back into one twinkle sprite. The route comes from <peak>-trail.json.
Writes assets/looks/terrain/<peak>/ (layers.json, h12.00/, h21.00/, flattened stills), validates with seams.
With --gif: a 7.2 s (80 x 90 ms) preview of the noon in which items slower than the GIF loop (crossings of
18-72 s) are held still, so the GIF repeats exactly; the app plays the full 72 s loop.
"""
import importlib
import json
import os
import sys

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "tools", "looks"))

LOOP = 72.0
ALLOWED = [0.9, 1.8, 3.6, 4.5, 7.2, 9.0, 14.4, 18.0, 36.0, 72.0]     # divide 72 and are whole 90 ms frames
GIF_LOOP = 7.2
# cycle 5 (t-details): the detailed four replay their detail-C scripts
MODS = {"matterhorn": "matterhorn_c", "fuji": "fuji_c", "kilimanjaro": "kilimanjaro_c", "rainier": "rainier_c"}


def q(p):
    return min(ALLOWED, key=lambda a: abs(np.log(a / float(p))))


def components(alpha, min_px=1):
    from scipy.ndimage import label, find_objects
    lab, n = label(alpha > 0)
    return [sl for sl in find_objects(lab) if sl is not None]


def wave_frames(sprite, n, amp, axis="y", anchor="left", rng=None):
    """n frames of a sprite rippled by a travelling sine: flags (rows shift vertically, growing away from the pole
    on the left), water (rows shift sideways), grass (columns lean, growing with height above the foot)."""
    a = np.asarray(sprite)
    h, w = a.shape[:2]
    out = []
    for k in range(n):
        ph = 2 * np.pi * k / n
        b = np.zeros_like(a)
        if axis == "y":                                  # flag: column x shifted vertically
            for x in range(w):
                d = int(round(amp * (x / max(1, w - 1)) * np.sin(2 * np.pi * x / max(8, w * 0.8) - ph)))
                b[:, x] = np.roll(a[:, x], d, axis=0)
        elif axis == "x":                                # water: row y shifted sideways
            for y in range(h):
                d = int(round(amp * np.sin(2 * np.pi * y / 7.0 + ph)))
                b[y] = np.roll(a[y], d, axis=0)
        else:                                            # sway: rows lean with height above the bottom
            for y in range(h):
                d = int(round(amp * ((h - 1 - y) / max(1, h - 1)) * np.sin(ph)))
                b[y] = np.roll(a[y], d, axis=0)
        out.append(Image.fromarray(b, "RGBA"))
    return out


def lift_stars(back, sky):
    """Stars painted into the night sky: small bright components above a smooth sky. Returns (clean back,
    star sprite RGBA, cells)."""
    from scipy.ndimage import median_filter, label, find_objects
    a = np.asarray(back).astype(np.int16)
    L = a.mean(axis=2)
    med = median_filter(L, 9)
    m = (L - med > 30) & sky
    lab, n = label(m)
    cells = []
    keep = np.zeros_like(m)
    for i, sl in enumerate(find_objects(lab)):
        hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if hh <= 10 and ww <= 10:
            keep[sl] |= lab[sl] == i + 1
    from scipy.ndimage import binary_dilation
    keep = binary_dilation(keep, iterations=1) & sky
    if not keep.any():
        return back, None, []
    medc = np.stack([median_filter(a[..., c], 9) for c in range(3)], -1)
    clean = np.where(keep[..., None], medc, a).astype(np.uint8)
    spr = np.zeros(a.shape[:2] + (4,), np.uint8)
    spr[..., :3] = a.astype(np.uint8)
    spr[..., 3] = np.where(keep, 255, 0)
    lab2, _ = label(keep)
    return Image.fromarray(clean), Image.fromarray(spr, "RGBA"), find_objects(lab2)


def sprite_specs(mo, final, W, H, gif=False):
    """Map a Motion's marks to LookExport sprites: list of (name, frames, motion, alpha)."""
    rng = np.random.default_rng(7)
    out = []
    F = np.asarray(final.convert("RGB")).astype(np.int16)
    for it in mo.items:
        name, kind, bb = it["name"], it["kind"], it["bbox"]
        if not bb:
            continue
        lay = np.array(mo.layers[name])
        if name in mo.before:                          # cut where later still drawing covers the mark
            S = np.asarray(mo.before[name]).astype(np.int16)
            cov = np.abs(F - S).sum(axis=2) > 0
            lay[..., 3] = np.where(cov, 0, lay[..., 3])
        x0, y0, x1, y1 = Image.fromarray(lay, "RGBA").getbbox() or (0, 0, 0, 0)
        if x1 <= x0:
            continue
        crop = Image.fromarray(lay[y0:y1, x0:x1], "RGBA")
        w, h = crop.size
        P = q(it["period_s"])
        frames, m = crop, None
        if kind == "drift":
            P = LOOP
            m = dict(type="drift", vx=(W + w + 40) / P, vy=0, period=P, x=x0, y=y0)
        elif kind in ("puff", "smoke"):
            P = 7.2 if kind == "puff" else 3.6
            anchor = [0.0, 0.5] if kind == "puff" else [0.5, 1.0]
            if kind == "puff" and w > 0.5 * W:             # a full-width belt breathes about its centre (anchored at
                anchor = [0.5, 0.5]                        # x 0 its right end slid ~40 px: Kilimanjaro c4)
            # phase 0.25: the size is at rest (derivative 0) at t = 0, so the loop seam, where every `frames`
            # sprite restarts at once, does not also carry a breathe step (keeps last->first <= ordinary steps)
            m = dict(type="breathe", amp=0.035 if kind == "puff" else 0.07, anchor=anchor, period=P, phase=0.25,
                     x=x0, y=y0)
        elif kind == "flutter":
            frames = wave_frames(crop, 3, amp=max(2, h * 0.08), axis="y")
            m = dict(type="frames", fps=3 / 1.8, period=1.8, x=x0, y=y0)
        elif kind in ("shimmer",):
            frames = wave_frames(crop, 4, amp=2, axis="x")
            m = dict(type="frames", fps=4 / 3.6, period=3.6, x=x0, y=y0)
        elif kind == "sway":
            frames = wave_frames(crop, 4, amp=max(2, it.get("amp_px", 1) * 2), axis="sway")
            m = dict(type="frames", fps=4 / 3.6, period=3.6, x=x0, y=y0)
        elif kind == "bob":
            m = dict(type="bob", ax=0, ay=3, period=q(it["period_s"]), x=x0, y=y0)
        elif kind in ("twinkle", "glint", "blink"):
            cells = []
            for sl in components(np.asarray(crop)[..., 3]):
                cells.append([sl[1].start, sl[0].start, sl[1].stop - sl[1].start, sl[0].stop - sl[0].start,
                              min(0.999, round(float(rng.random()), 3))])
            P = 3.6 if kind != "blink" else 1.8
            lo = {"twinkle": 0.55, "glint": 0.1, "blink": 0.15}[kind]
            m = dict(type="twinkle", period=P, min=lo, max=1.0, cells=cells[:400], x=x0, y=y0)
        elif kind == "cross":
            p = it.get("path") or [[0, 0], [1, 0]]
            if isinstance(p, dict):                        # tlib.motion dx/dy (frame fractions): a track through
                cx_, cy_ = (x0 + x1) / 2 / W, (y0 + y1) / 2 / H     # the sprite's centre (slot 3, night 12-28;
                dx_, dy_ = float(p.get("dx", 0.2)), float(p.get("dy", 0.0))   # slot 5's direction-only form merged here)
                if abs(dx_) + abs(dy_) < 1e-9:
                    dx_ = 0.2
                p = [[cx_ - dx_ / 2, cy_ - dy_ / 2], [cx_ + dx_ / 2, cy_ + dy_ / 2]]
            p0 = np.array([p[0][0] * W, p[0][1] * H])
            p1 = np.array([p[-1][0] * W, p[-1][1] * H])
            c = np.array([(x0 + x1) / 2, (y0 + y1) / 2])
            d = p1 - p0
            Ld = float(np.hypot(*d)) or 1.0
            u = d / Ld
            if it.get("depth") == "sky":                   # open crossing, off-screen at both ends
                mg = np.hypot(w, h) / 2 + 12

                def exit_len(sign):
                    ts = []
                    for k in (0, 1):
                        v = sign * u[k]
                        if abs(v) > 1e-6:
                            lim = (-mg if v < 0 else (W if k == 0 else H) + mg)
                            ts.append((lim - c[k]) / v)
                    return max(0.0, min(t for t in ts if t > 0)) if ts else 0.0
                tb, tf = exit_len(-1), exit_len(1)
                pts = [list(map(float, c - u * tb)), list(map(float, c + u * tf))]
                m = dict(type="path", points=pts, period=P, phase=round(tb / (tb + tf), 4))
            else:                                          # shuttle along its track and back (trains, walkers)
                f = float(np.clip(np.dot(c - p0, u) / Ld, 0, 1))
                a_, b_ = c - u * f * Ld, c + u * (1 - f) * Ld
                pts = [list(map(float, a_)), list(map(float, b_)), list(map(float, a_))]
                m = dict(type="path", points=pts, closed=True, period=max(P, 36.0), phase=round(f / 2, 4))
            m.update(x=x0, y=y0)
        else:
            m = dict(type="static", x=x0, y=y0)
        if gif and m["type"] != "static" and abs(GIF_LOOP / m["period"] - round(GIF_LOOP / m["period"])) > 1e-6:
            m = dict(type="static", x=x0, y=y0)          # slower than the GIF loop: held still in the preview
        out.append((name, frames, m))
    return out


def export(peak, look_dir, trail, gif_path=None):
    import layers as LY
    import terrain as T
    from tlib import motion
    os.environ["TERRAIN_LOOKS"] = "1"
    scratch = os.environ.get("LOOKS_SCRATCH", f"/Users/fmava/.hermes/cache/scratch/summit-night/T-1/looks/{peak}")
    os.makedirs(scratch, exist_ok=True)
    saved = {}
    orig = T.render

    def render(sc, style, m, out_size, ss, path, extras=None, log=print):   # full canvas, never resized
        base = os.path.basename(path)
        if "-app" not in base:
            return None
        p = os.path.join(scratch, base)
        orig(sc, style, m, (int(out_size[0] * ss), int(out_size[1] * ss)), ss, p, extras, log)
        # cycle 5: keep the canvas as drawn (before any post pass such as detail C's screen print), so a sprite's
        # alpha is cut only where later DRAWING covers it, not wherever the print changed an ink
        import shutil
        shutil.copy(p, p[:-4] + "-raw.png")
        saved[base.split("-")[-2] if False else base] = p
        return p
    T.render = render
    T.OUT = scratch
    mod = importlib.import_module(MODS.get(peak, peak.replace("-", "_")))
    # a scene without a DAWN style is replayed for noon + night only (no dawn is invented for it)
    sys.argv = [mod.__file__, "app"] + (["dawn"] if hasattr(mod, "DAWN") else [])
    mod.main()
    report = {}
    for mo in motion.REGISTRY:
        if mo.hour not in ("h12.00", "h21.00", "h06.00", "h18.00"):
            continue
        p = next((v for k, v in saved.items() if f"-{mo.hour}-app" in k), None)
        if not p:
            continue
        for g in ([False, True] if gif_path and mo.hour == "h12.00" else [False]):
            back = Image.open(p).convert("RGB")
            if back.size != LY.SIZE:                   # an ss=1 render: lift everything to the @2x canvas
                back = back.resize(LY.SIZE, Image.LANCZOS)
                for k_ in list(mo.layers):
                    mo.layers[k_] = mo.layers[k_].resize(LY.SIZE, Image.LANCZOS)
                for k_ in list(mo.before):
                    mo.before[k_] = mo.before[k_].resize(LY.SIZE, Image.LANCZOS)
            W, H = back.size
            ex = LY.LookExport(peak, "terrain", mo.hour)
            star = None
            if mo.hour == "h21.00" and not any(it["name"] == "stars" and it["bbox"] for it in mo.items):
                # (a scene that marks its own `stars` sprite keeps them out of the back already: Rainier)
                import motion_kit as mk
                back, star, cells = lift_stars(back, mk.sky_mask(np.asarray(back)))
            ex.add_layer("back", back, opaque=True)
            if star is not None:
                rng = np.random.default_rng(3)
                bb = star.getbbox()
                cr = star.crop(bb)
                cl = [[sl[1].start - bb[0], sl[0].start - bb[1], sl[1].stop - sl[1].start, sl[0].stop - sl[0].start,
                       min(0.999, round(float(rng.random()), 3))] for sl in cells]
                ex.add_sprite("stars", cr, motion=dict(type="twinkle", period=4.5, min=0.3, max=1.0, cells=cl),
                              x=bb[0], y=bb[1], z="back")
            final = Image.open(p[:-4] + "-raw.png" if os.path.exists(p[:-4] + "-raw.png") else p).convert("RGB")
            if final.size != LY.SIZE:
                final = final.resize(LY.SIZE, Image.LANCZOS)
            for name, frames, m in sprite_specs(mo, final, W, H, gif=g):
                x, y = m.pop("x"), m.pop("y")
                ex.add_sprite(name, frames, motion=m, x=x, y=y, z="back")
            if os.path.exists(trail):
                ex.set_route_from_trail(trail, slot="back")
            ex.set_loop(GIF_LOOP if g else LOOP)
            out = os.path.join(scratch, "gif", peak) if g else look_dir
            ex.write(out)
            if g:
                r = LY.preview_gif(out, gif_path, seconds=GIF_LOOP, fps=11, phase="h12.00", scale=0.5, route=False)
                report["gif"] = dict(path=gif_path, **r)
        report[mo.hour] = [it["name"] + ":" + it["kind"] for it in mo.items if it["bbox"]]
    report["validate"] = LY.validate(look_dir, seam=True)
    return report


def main():
    peak = sys.argv[1]
    gif = sys.argv[sys.argv.index("--gif") + 1] if "--gif" in sys.argv else None
    renders = os.environ.get("TERRAIN_OUT", "/Users/fmava/overnight-runs/summit/nights/2026-12-28/renders/terrain")
    look_dir = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else \
        os.path.join(ROOT, "assets", "looks", "terrain", peak)
    r = export(peak, look_dir, os.path.join(renders, f"{peak}-trail.json"), gif)
    print(json.dumps(r, indent=1, default=str)[:4000])


if __name__ == "__main__":
    main()
