"""Motion marks (STYLE.md sec. 10): every moving thing is drawn by its own function into its own RGBA layer and
registered here, so Track M's layered looks format can export it; the still image is the composite.

    from tlib import motion
    mo = motion.Motion("matterhorn", "h12.00")
    lay = mo.layer(img)                       # transparent RGBA canvas the size of img
    draw_cloud_belt(lay, ...)                 # draw ONLY the moving thing into it
    img = mo.mark("cloud-belt", lay, img, dict(kind="drift", period_s=90, path=dict(dx=0.08)))
    ...
    mo.save(out_dir)                          # <peak>-<hour>-motion.json (+ layers/<name>.png with TERRAIN_LAYERS=1)

Motion kinds (spec["kind"]): drift (cloud belt, dx frac of width per period, wraps), puff (banner/cap cloud
breathing in place), shimmer (water rows, amplitude px), glint (cells blinking), twinkle (stars/windows: rate),
flutter (flags), smoke (rise + fade), cross (birds/boats/trains along `path` points, then off-frame), bob (boats),
sway (grass/leaves, amplitude px), blink (headlamps). Always give `period_s`; Track M owns the playback.
The layer is stored at the canvas size of the still (an @2x render's layers are @2x).
"""
import json
import os

import numpy as np
from PIL import Image

KINDS = {"drift", "puff", "shimmer", "glint", "twinkle", "flutter", "smoke", "cross", "bob", "sway", "blink"}
REGISTRY = []          # every Motion made in this process (looks_export.py reads them back after main())


def exporting():
    """TERRAIN_LOOKS=1 (set by looks_export.py): marks are NOT composited into the still, so the still is the
    clean back layer, and each mark keeps the image as it was before it (occlusion by later drawing)."""
    return os.environ.get("TERRAIN_LOOKS") == "1"


class Motion:
    def __init__(self, peak, hour, size=None):
        self.peak, self.hour = peak, hour
        self.items = []
        self.layers = {}
        self.before = {}
        self.size = size
        REGISTRY.append(self)

    def layer(self, img):
        return Image.new("RGBA", img.size, (0, 0, 0, 0))

    def mark(self, name, layer, img, spec, depth=None):
        """Composite `layer` over `img`, record it. `depth` names the still layer it sits in front of
        (e.g. 'sky', 'hero', 'water', 'foreground')."""
        kind = spec.get("kind")
        if kind not in KINDS:
            raise ValueError(f"motion kind {kind!r} not in {sorted(KINDS)}")
        if "period_s" not in spec:
            raise ValueError("motion spec needs period_s")
        bb = layer.getbbox()
        self.items.append(dict(name=name, depth=depth, bbox=list(bb) if bb else None, **spec))
        self.layers[name] = layer
        self.size = img.size
        if exporting():
            self.before[name] = img.convert("RGB").copy()
            return img
        base = img.convert("RGBA")
        base.alpha_composite(layer)
        return base.convert("RGB")

    def manifest(self):
        return {"format": "summit-terrain-motion/1", "peak": self.peak, "hour": self.hour,
                "size": list(self.size) if self.size else None, "items": self.items}

    def save(self, out_dir, scale_to=None):
        """Write the manifest; with TERRAIN_LAYERS=1 also each layer as PNG (resized to `scale_to`).
        Skipped while trail_export.py replays the scene (TRAIL_CAPTURE=1), which renders the noon only."""
        if os.environ.get("TRAIL_CAPTURE") == "1":
            return None
        os.makedirs(out_dir, exist_ok=True)
        man = self.manifest()
        if scale_to and self.size and tuple(scale_to) != tuple(self.size):
            k = scale_to[0] / self.size[0]
            for it in man["items"]:
                if it["bbox"]:
                    it["bbox"] = [int(round(v * k)) for v in it["bbox"]]
            man["size"] = list(scale_to)
        if os.environ.get("TERRAIN_LAYERS") == "1":
            ld = os.path.join(out_dir, "layers", f"{self.peak}-{self.hour}")
            os.makedirs(ld, exist_ok=True)
            for name, lay in self.layers.items():
                im = lay.resize(tuple(scale_to), Image.LANCZOS) if scale_to else lay
                im.save(os.path.join(ld, f"{name}.png"))
        p = os.path.join(out_dir, f"{self.peak}-{self.hour}-motion.json")
        with open(p, "w") as f:
            json.dump(man, f, indent=1)
        return p


def count_marks(manifest_path):
    with open(manifest_path) as f:
        return len(json.load(f)["items"])


def alpha_of(layer):
    return np.asarray(layer)[..., 3]


def mark_diff(mo, name, with_img, without_img, spec, depth=None, inks=None, tol=60):
    """Mark a moving thing that an OLD scene paints straight into the still (no own layer): render the scene's
    extras twice, `with_img` (as the still) and `without_img` (the thing switched off); the layer is `with_img`
    where the two differ (and, with `inks`, only pixels within `tol` RGB of the segment between the first two
    inks: keeps a nearer ridge drawn with the thing out of the sprite). The back = `without_img` under the layer,
    `with_img` elsewhere, so back + layer == with_img exactly: the still stays byte-identical."""
    A = np.asarray(with_img.convert("RGB"))
    B = np.asarray(without_img.convert("RGB"))
    m = (A != B).any(axis=2)
    if inks is not None and len(inks) >= 2:
        c0, c1 = np.array(inks[0], np.float32), np.array(inks[1], np.float32)
        d = c1 - c0
        t = np.clip(((A.astype(np.float32) - c0) @ d) / max(1e-6, float(d @ d)), 0, 1)
        dist = np.linalg.norm(A.astype(np.float32) - (c0 + t[..., None] * d), axis=2)
        m &= dist < tol
    L = np.zeros(A.shape[:2] + (4,), np.uint8)
    L[..., :3] = A
    L[..., 3] = m.astype(np.uint8) * 255
    back = Image.fromarray(np.where(m[..., None], B, A), "RGB")
    return mo.mark(name, Image.fromarray(L, "RGBA"), back, spec, depth)
