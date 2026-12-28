#!/usr/bin/env python3
"""Import a method's app renders into the bundle as an image look (docs/looks-format.md).

usage: python3 tools/looks/import_renders.py <renders dir> <look> [--name NAME] [--no-projection] [--order N]
                                             [--peaks a,b] [--quality 89]

Reads <renders dir>/<peak>-hHH.MM-app.png (exactly 1280x820; others are skipped), writes
assets/looks/<look>/<peak>/hHH.MM.jpg (JPEG q89, 4:4:4) and assets/looks/<look>/look.json, and prints
the look's size. Re-running replaces the look's images. Needs Pillow: run through
`uv run --with pillow python tools/looks/import_renders.py ...` (the script re-execs itself that way when
Pillow is missing).
"""
import json
import os
import re
import shutil
import subprocess
import sys

try:
    from PIL import Image
except ImportError:  # re-run under uv with Pillow
    if os.environ.get("LOOKS_IMPORT_REEXEC"):
        sys.exit("Pillow missing")
    os.environ["LOOKS_IMPORT_REEXEC"] = "1"
    sys.exit(subprocess.call(["uv", "run", "--with", "pillow", "python", __file__] + sys.argv[1:]))

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
DEFAULTS = {  # look id -> (display name, shares the app projection, picker order)
    "terrain": ("Terrain", True, 30),
    "golden-age": ("Golden-age", False, 40),
    "silhouette": ("Silhouette", True, 50),
    # Track G directions: hand-composed, projection unknown -> no route unless a trail.json ships.
    "gouache": ("Gouache", False, 60),
    "contour": ("Contour", False, 70),
    "screen-print": ("Screen print", False, 80),
    "paper-cut": ("Paper cut", False, 90),
}
PAT = re.compile(r"^(?P<peak>.+)-h(?P<h>\d\d\.\d\d)-app\.png$")


def main(argv):
    args = [a for a in argv if not a.startswith("--")]
    opts = {}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a in ("--name", "--order", "--peaks", "--quality"):
            opts[a] = argv[i + 1]; i += 2; continue
        if a == "--no-projection":
            opts[a] = True
        i += 1
    args = [a for a in args if a not in opts.values()]
    if len(args) != 2:
        sys.exit(__doc__)
    src, look = args
    if not re.fullmatch(r"[a-z0-9-]+", look):
        sys.exit("look id must be [a-z0-9-]+")
    name, proj, order = DEFAULTS.get(look, (look.replace("-", " ").capitalize(), True, 60))
    name = opts.get("--name", name)
    if "--no-projection" in opts:
        proj = False
    order = float(opts.get("--order", order))
    only = set(opts["--peaks"].split(",")) if "--peaks" in opts else None
    q = int(opts.get("--quality", 89))

    out = os.path.join(ROOT, "assets", "looks", look)
    if os.path.isdir(out):
        # Replace the v1 stills and trails only; summit-looks/2 peaks (layers.json + phase folders) stay.
        for dp, dirs, fs in os.walk(out):
            if os.path.isfile(os.path.join(dp, "layers.json")):
                dirs[:] = []
                for x in fs:
                    if re.fullmatch(r"h\d\d\.\d\d\.(jpg|png)|trail\.json|trail-mask\.png", x):
                        os.remove(os.path.join(dp, x))
                continue
            for x in fs:
                if x != "look.json" or dp != out:
                    os.remove(os.path.join(dp, x))
    os.makedirs(out, exist_ok=True)
    n, skipped, peaks = 0, [], {}
    for f in sorted(os.listdir(src)):
        m = PAT.match(f)
        if not m:
            continue
        peak, h = m["peak"], m["h"]
        if only and peak not in only:
            continue
        im = Image.open(os.path.join(src, f))
        if im.size != (1280, 820):
            skipped.append(f"{f} {im.size}")
            continue
        d = os.path.join(out, peak)
        os.makedirs(d, exist_ok=True)
        im.convert("RGB").save(os.path.join(d, f"h{h}.jpg"), "JPEG", quality=q, subsampling=0, optimize=True)
        peaks.setdefault(peak, []).append(h)
        n += 1
    # A peak needs noon and night (two phases) or the app ignores it.
    for peak, hs in list(peaks.items()):
        if len(hs) < 2:
            if os.path.isfile(os.path.join(out, peak, "layers.json")):
                os.remove(os.path.join(out, peak, f"h{hs[0]}.jpg"))
            else:
                shutil.rmtree(os.path.join(out, peak))
            skipped.append(f"{peak}: only {hs}")
            del peaks[peak]
            n -= len(hs)
    # The method's own route and its mask (docs/looks-format.md, Trail), when it exported them.
    trails = []
    for peak in peaks:
        tj = os.path.join(src, f"{peak}-trail.json")
        if not os.path.isfile(tj):
            continue
        try:
            data = json.load(open(tj))
            pts = [p for p in data.get("points", []) if len(p) >= 3]
        except (ValueError, OSError) as e:
            skipped.append(f"{peak}-trail.json: {e}")
            continue
        if len(pts) < 2:
            skipped.append(f"{peak}-trail.json: fewer than 2 points")
            continue
        with open(os.path.join(out, peak, "trail.json"), "w") as fh:
            json.dump({"format": "summit-trail/1", "points": pts}, fh)
        tm = os.path.join(src, f"{peak}-trail-mask.png")
        if os.path.isfile(tm):
            m = Image.open(tm)
            if m.size == (1280, 820):
                m.convert("L").save(os.path.join(out, peak, "trail-mask.png"), optimize=True)
                trails.append(peak + "+mask")
            else:
                skipped.append(f"{peak}-trail-mask.png {m.size}")
                trails.append(peak)
        else:
            trails.append(peak)
    manifest = {"format": "summit-looks/1", "id": look, "name": name, "frame": "app-1280x820",
                "projection": proj, "order": order}
    with open(os.path.join(out, "look.json"), "w") as fh:
        json.dump(manifest, fh, indent=2)
        fh.write("\n")
    size = sum(os.path.getsize(os.path.join(dp, x)) for dp, _, fs in os.walk(out) for x in fs)
    total = sum(os.path.getsize(os.path.join(dp, x)) for dp, _, fs in os.walk(os.path.dirname(out)) for x in fs)
    print(f"{look}: {n} images, {len(peaks)} peaks ({', '.join(sorted(peaks))}), {size / 1e6:.1f} MB; "
          f"all looks {total / 1e6:.1f} MB")
    print(f"  trails: {', '.join(trails) if trails else 'none'}")
    for s in skipped:
        print("  skipped", s)


if __name__ == "__main__":
    main(sys.argv[1:])
