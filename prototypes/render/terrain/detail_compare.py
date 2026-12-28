"""One comparison sheet per peak for the terrain-details review: before | A | C | pixel set (STYLE 17).

Usage (in prototypes/render/terrain):
  NIGHT=<run dir> uv run --with numpy --with pillow --with scipy python detail_compare.py PEAK [PEAK ...]
      [--near x,y] [--hero x,y] [--out DIR]

Rows (every tile 640x410 = the 1280x820 app image at half size, with a label bar above each row):
  1  noon  (h12.00): before | A | C | pixel set
  2  night (h21.00): before | A | C | pixel set
  3  near ground at 2x (a 320x205 app-px window, nearest-neighbour), noon: before | A | C
  4  the mountain at 2x (320x205 window), noon: before | A | C
The 2x windows are the same app-px box for every version (`CROPS` per peak, or --near/--hero top-left x,y);
they are drawn as red boxes on the noon tiles. Labels carry the file's modification time (HH:MM) so the sheet
says which render it shows.

Sources (NIGHT = $NIGHT, default the 2026-12-28-pm run):
  before  $NIGHT/renders/terrain-1228/     A  $NIGHT/renders/t-details-a/     C  $NIGHT/renders/t-details/
  pixel   /Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/b-pixel-set/
Output: $NIGHT/media/t-compare-<peak>.png (2560 px wide) and t-compare-<peak>-small.png (1280 px wide).
A missing image becomes a grey tile marked "missing".
"""
import os
import sys
import time

from PIL import Image, ImageDraw, ImageFont

NIGHT = os.environ.get("NIGHT", "/Users/fmava/overnight-runs/summit/nights/2026-12-28-pm")
PIXEL = "/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve/renders/b-pixel-set"
VERSIONS = [  # (key, label, dir)
    ("before", "BEFORE (last night's terrain)", os.path.join(NIGHT, "renders/terrain-1228")),
    ("A", "A (from posters)", os.path.join(NIGHT, "renders/t-details-a")),
    ("C", "C (blind-review pick)", os.path.join(NIGHT, "renders/t-details")),
    ("pixel", "PIXEL SET (balance target)", PIXEL),
]
TW, TH, BAR = 640, 410, 34
CW, CH = 320, 205  # 2x windows in app px
# top-left (x, y) of the 2x windows in app px; same box for every version of a peak
CROPS = {
    "matterhorn": dict(near=(940, 600), hero=(630, 215)),
    "fuji": dict(near=(880, 610), hero=(610, 140)),
    "kilimanjaro": dict(near=(500, 610), hero=(530, 280)),
    "rainier": dict(near=(500, 610), hero=(414, 200)),
}
# detail.py --hero-box per peak (x, y, w, h app px): the hero mountain mass from the summit row down to its foot
# (cloud belt / forest line). One box for every terrain version (before, A, B, C share the camera); the pixel set
# has its own framing, so it gets its own box on its own mountain. Drawn in yellow on the noon tiles.
HERO_BOX = {
    "matterhorn": dict(terrain=(600, 224, 380, 230), pixel=(640, 140, 330, 230)),
    "fuji": dict(terrain=(560, 146, 420, 220), pixel=(440, 252, 400, 150)),
    "kilimanjaro": dict(terrain=(420, 292, 660, 190), pixel=(420, 240, 660, 180)),
    "rainier": dict(terrain=(330, 212, 620, 150), pixel=(480, 88, 640, 130)),
}


def font(size):
    for p in ("/System/Library/Fonts/Helvetica.ttc", "/System/Library/Fonts/SFNS.ttf",
              "/Library/Fonts/Arial.ttf"):
        if os.path.exists(p):
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


F = font(20)
FB = font(24)


def load(d, peak, hour):
    p = os.path.join(d, f"{peak}-h{hour}-app.png")
    if not os.path.exists(p):
        return None, None
    im = Image.open(p).convert("RGB")
    if im.size != (1280, 820):
        im = im.resize((1280, 820), Image.LANCZOS)
    return im, time.strftime("%H:%M", time.localtime(os.path.getmtime(p)))


def missing(w, h):
    t = Image.new("RGB", (w, h), (70, 70, 70))
    ImageDraw.Draw(t).text((20, h // 2 - 12), "missing", fill=(220, 220, 220), font=FB)
    return t


def bar(w, text, sub=""):
    b = Image.new("RGB", (w, BAR), (24, 24, 28))
    d = ImageDraw.Draw(b)
    d.text((10, 5), text, fill=(245, 245, 245), font=FB if len(text) < 40 else F)
    if sub:
        d.text((w - 10 - d.textlength(sub, font=F), 8), sub, fill=(180, 180, 190), font=F)
    return b


def tile(im, boxes=(), hero=None):
    if im is None:
        return missing(TW, TH)
    t = im.resize((TW, TH), Image.LANCZOS)
    d = ImageDraw.Draw(t)
    if hero:
        x, y, w, h = hero
        d.rectangle([x // 2, y // 2, (x + w) // 2, (y + h) // 2], outline=(250, 215, 40), width=2)
    for (x, y) in boxes:
        d.rectangle([x // 2, y // 2, (x + CW) // 2, (y + CH) // 2], outline=(230, 30, 30), width=2)
    return t


def crop2x(im, x, y):
    if im is None:
        return missing(2 * CW, 2 * CH)
    return im.crop((x, y, x + CW, y + CH)).resize((2 * CW, 2 * CH), Image.NEAREST)


def sheet(peak, near=None, hero=None, out=None):
    c = CROPS.get(peak, dict(near=(480, 600), hero=(560, 80)))
    near = near or c["near"]
    hero = hero or c["hero"]
    W = 4 * TW
    rows = []
    imgs = {}
    for hour, name in (("12.00", "noon"), ("21.00", "night")):
        strip = Image.new("RGB", (W, BAR + TH), (24, 24, 28))
        for i, (key, label, d) in enumerate(VERSIONS):
            im, mt = load(d, peak, hour)
            imgs[(key, hour)] = im
            strip.paste(bar(TW, f"{label}", f"{name} {mt or ''}"), (i * TW, 0))
            hb = HERO_BOX.get(peak, {}).get("pixel" if key == "pixel" else "terrain") if hour == "12.00" else None
            strip.paste(tile(im, (near, hero) if hour == "12.00" and key != "pixel" else (), hb), (i * TW, BAR))
        rows.append(strip)
    for what, (x, y) in (("near ground", near), ("mountain", hero)):
        strip = Image.new("RGB", (W, BAR + 2 * CH), (24, 24, 28))
        for i, (key, label, d) in enumerate(VERSIONS[:3]):
            strip.paste(bar(2 * CW, f"{key}: {what} 2x", f"noon  app px {x},{y} {CW}x{CH}"), (i * 2 * CW, 0))
            strip.paste(crop2x(imgs[(key, "12.00")], x, y), (i * 2 * CW, BAR))
        # the 4th slot: the pixel set's window (its framing differs: the mountain window follows its own hero box)
        px, py = x, y
        hb = HERO_BOX.get(peak)
        if what == "mountain" and hb:
            px = max(0, min(1280 - CW, x + hb["pixel"][0] - hb["terrain"][0]))
            py = max(0, min(820 - CH, y + hb["pixel"][1] - hb["terrain"][1]))
        strip.paste(bar(2 * CW, f"pixel set: {what} 2x", f"own framing  {px},{py}"), (3 * 2 * CW, 0))
        strip.paste(crop2x(imgs[("pixel", "12.00")], px, py), (3 * 2 * CW, BAR))
        rows.append(strip)
    H = sum(r.height for r in rows) + 44
    out_im = Image.new("RGB", (W, H), (24, 24, 28))
    d = ImageDraw.Draw(out_im)
    d.text((12, 8), f"{peak.upper()}  terrain details: before | A | C | pixel set  (noon, night, 2x near and "
                    f"mountain windows; red = 2x windows, yellow = hero box)  {time.strftime('%Y-%m-%d %H:%M')}",
           fill=(255, 255, 255), font=FB)
    y = 44
    for r in rows:
        out_im.paste(r, (0, y))
        y += r.height
    out = out or os.path.join(NIGHT, "media")
    os.makedirs(out, exist_ok=True)
    p = os.path.join(out, f"t-compare-{peak}.png")
    out_im.save(p, optimize=True)
    small = out_im.resize((1280, round(H * 1280 / W)), Image.LANCZOS)
    ps = os.path.join(out, f"t-compare-{peak}-small.png")
    small.save(ps, optimize=True)
    print(p, out_im.size, "|", ps, small.size)
    return p


def main():
    args = sys.argv[1:]
    opts = {}
    for k in ("--near", "--hero", "--out"):
        if k in args:
            i = args.index(k)
            v = args[i + 1]
            opts[k[2:]] = v if k == "--out" else tuple(int(t) for t in v.split(","))
            args = args[:i] + args[i + 2:]
    for peak in args or list(CROPS):
        sheet(peak, opts.get("near"), opts.get("hero"), opts.get("out"))


if __name__ == "__main__":
    main()
