"""Renders Summit's icons with Pillow (supersampled, then downscaled).

- extension/icons/icon-{48,96,128,256,512}.png  full-colour extension icon
- extension/icons/toolbar-{16,19,32,38,48}.png   monochrome template glyph (alpha only)
- tools/icons/out/app-1024.png                   master for the Mac app icon set

Run: uv run --with pillow python tools/icons/make_icons.py
"""
import os

from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
EXT_ICONS = os.path.join(ROOT, "extension", "icons")
OUT = os.path.join(HERE, "out")
S = 2048  # working size


def lerp(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def hexc(h, a=255):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), a)


def vertical_gradient(size, stops):
    w, h = size
    img = Image.new("RGBA", size)
    px = img.load()
    for y in range(h):
        t = y / (h - 1)
        for i in range(len(stops) - 1):
            t0, c0 = stops[i]
            t1, c1 = stops[i + 1]
            if t0 <= t <= t1:
                c = lerp(c0, c1, (t - t0) / (t1 - t0))
                break
        for x in range(w):
            px[x, y] = c
    return img


def squircle_mask(size, radius_frac=0.225, inset=0.0):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    pad = int(size * inset)
    d.rounded_rectangle([pad, pad, size - 1 - pad, size - 1 - pad], radius=int((size - 2 * pad) * radius_frac), fill=255)
    return m


def app_icon(inset=0.0):
    """Full-colour icon. inset > 0 leaves the transparent margin macOS app icons use."""
    sky = vertical_gradient((S, S), [
        (0.0, hexc("#1b2f5e")), (0.42, hexc("#5d6fa6")), (0.66, hexc("#e9a483")), (0.78, hexc("#f6c99a")), (1.0, hexc("#f6c99a")),
    ])
    art = sky.copy()
    d = ImageDraw.Draw(art)
    # sun glow on the horizon, behind the peak
    glow = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    cx, cy = int(S * 0.68), int(S * 0.62)
    for r, a in ((520, 40), (360, 70), (220, 120)):
        gd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 176, 112, a))
    glow = glow.filter(ImageFilter.GaussianBlur(90))
    art.alpha_composite(glow)
    d = ImageDraw.Draw(art)
    d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], fill=hexc("#ffd9a8"))
    # far ridge
    far = [(0, 1330), (300, 1150), (520, 1240), (760, 1080), (980, 1190), (1240, 1100), (1500, 1210), (1780, 1060), (2048, 1180), (2048, 2048), (0, 2048)]
    d.polygon(far, fill=hexc("#8d8fb5"))
    # main peak (a horn, a little left of centre)
    peak = [(160, 2048), (560, 1480), (760, 1180), (900, 900), (1000, 600), (1045, 470), (1110, 560), (1200, 760), (1290, 840), (1420, 1080), (1640, 1380), (1960, 2048)]
    d.polygon(peak, fill=hexc("#3b4f72"))
    # shadow face
    shade = [(1045, 470), (1110, 560), (1200, 760), (1290, 840), (1420, 1080), (1640, 1380), (1960, 2048), (1180, 2048), (1120, 1300), (1070, 900)]
    d.polygon(shade, fill=hexc("#2c3d5c"))
    # snow cap
    snow = [(900, 900), (1000, 600), (1045, 470), (1110, 560), (1200, 760), (1250, 820), (1180, 880), (1130, 830), (1075, 940), (1020, 860), (960, 960)]
    d.polygon(snow, fill=hexc("#fbf6ee"))
    snow_shade = [(1045, 470), (1110, 560), (1200, 760), (1250, 820), (1180, 880), (1130, 830), (1075, 940), (1060, 700)]
    d.polygon(snow_shade, fill=hexc("#d9d4e2"))
    # foreground hills with a few conifers
    fg = [(0, 1720), (260, 1640), (520, 1700), (820, 1620), (1120, 1700), (1420, 1640), (1720, 1720), (2048, 1650), (2048, 2048), (0, 2048)]
    d.polygon(fg, fill=hexc("#1f3446"))
    for x, base, hgt in ((180, 1660, 210), (300, 1650, 150), (1560, 1680, 190), (1700, 1700, 140), (1840, 1675, 230)):
        w = hgt * 0.38
        d.polygon([(x, base - hgt), (x + w / 2, base + 4), (x - w / 2, base + 4)], fill=hexc("#1f3446"))
    # summit flag in the accent colour
    d.line([(1045, 470), (1045, 300)], fill=hexc("#fbf6ee"), width=22)
    d.polygon([(1056, 300), (1210, 345), (1056, 392)], fill=hexc("#ff6b3d"))
    mask = squircle_mask(S, inset=inset)
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(art, (0, 0), mask)
    if inset:
        # soft drop shadow like system app icons
        sh = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        sm = squircle_mask(S, inset=inset).filter(ImageFilter.GaussianBlur(28))
        sh.putalpha(sm.point(lambda v: int(v * 0.35)))
        sh = sh.transform(sh.size, Image.AFFINE, (1, 0, 0, 0, 1, -18))
        base = Image.new("RGBA", (S, S), (0, 0, 0, 0))
        base.alpha_composite(sh)
        base.alpha_composite(out)
        out = base
    return out


def toolbar_glyph():
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    # two-peak mountain, same shape as the wordmark
    pts = [(80, 1640), (760, 520), (1060, 960), (1360, 380), (1968, 1640)]
    d.polygon(pts, fill=(0, 0, 0, 255))
    # snow notch cut out of the high peak so it reads at 16 px
    d.polygon([(1360, 380), (1530, 660), (1440, 610), (1360, 700), (1280, 610), (1210, 640)], fill=(0, 0, 0, 0))
    return img


def save_sizes(img, sizes, pattern):
    for s in sizes:
        img.resize((s, s), Image.LANCZOS).save(pattern.format(s))


def main():
    os.makedirs(EXT_ICONS, exist_ok=True)
    os.makedirs(OUT, exist_ok=True)
    save_sizes(app_icon(), [48, 96, 128, 256, 512], os.path.join(EXT_ICONS, "icon-{}.png"))
    save_sizes(toolbar_glyph(), [16, 19, 32, 38, 48], os.path.join(EXT_ICONS, "toolbar-{}.png"))
    master = app_icon(inset=0.098)
    master.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "app-1024.png"))
    print("icons written to", EXT_ICONS, "and", OUT)


if __name__ == "__main__":
    main()
