"""galib: the shared golden-age library (STYLE.md is the rule book; this is the kit).

    import galib as g
    P = g.palette("noon")                     # named hue-shifted ramps for one time of day
    s = g.Svg(W, H)
    g.sky(s, P, horizon=760)
    with g.mark(s, "clouds-high", "clouds"):  # a moving element: its own group, exportable as a layer
        g.cloud_mass(s, ...)

API stability: builders merge this file; names are only ever ADDED, never renamed. Everything from poster.py
(Svg, path, smooth_path, dp, cloud_mass, cumulus, mirror, moon_path, stars, rasterise, load_peak, ridge_pts)
is re-exported unchanged, so old scenes keep working.

Design frame: 1600 wide (app view 1600x1025 -> 1280x820, x0.8). STYLE.md grain numbers are in 1280 app px;
`APX` converts: design units = app px / 0.8. The smallest land shape is GRAIN_D design units (5 app px).
"""
import colorsys
import math
import os
import random
import re
from contextlib import contextmanager

from poster import (APP, OUT, WALL, Svg, blob, cloud_mass, cumulus, dp, load_peak, mirror, moon_path, path,  # noqa
                    rasterise, ridge_pts, smooth_path, stars)

APX = 1 / 0.8            # design units per app px (1600 design -> 1280 app)
GRAIN_D = 5 * APX        # smallest land shape side (5 app px = 6.25 design units)
GAP_D = 3 * APX          # smallest gap between two shapes of one ink (3 app px)
ACCENT_D = 2 * APX       # smallest accent (window dash, lamp, star, flag stripe, person's head): 2 app px
MOTION_GROUPS = ("clouds", "glints", "smoke", "flags", "birds", "trains", "boats", "lights", "stars", "people",
                 "animals", "water")


# ======================================================================== colour
def hx(c):
    c = c.lstrip("#")
    return tuple(int(c[k:k + 2], 16) / 255 for k in (0, 2, 4))


def hexc(rgb):
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02x}" for v in rgb)


def mix(a, b, t):
    """Mix two hex colours (t=0 -> a, t=1 -> b): the only way a scene makes an in-between ink."""
    A, B = hx(a), hx(b)
    return hexc([A[k] * (1 - t) + B[k] * t for k in range(3)])


def ramp_from(mid, n=4, spread=0.42, hue_shift=0.045, sat_shift=0.10):
    """A hue-shifted ramp light -> dark around `mid` (STYLE.md 2): lights lean warm (toward yellow), shadows lean
    cool (toward blue) and a bit more saturated. Never a ramp that only changes value."""
    h, l, s = colorsys.rgb_to_hls(*hx(mid))
    out = []
    for i in range(n):
        t = (i / (n - 1)) * 2 - 1 if n > 1 else 0       # -1 light .. +1 dark
        li = max(0.03, min(0.97, l - t * spread * (0.5 if t < 0 else 0.55)))
        # warm = toward hue 1/6 (yellow), cool = toward 2/3 (blue)
        target = 1 / 6 if t < 0 else 2 / 3
        dh = ((target - h + 0.5) % 1) - 0.5
        hi = (h + dh * hue_shift * abs(t) * 4) % 1
        si = max(0, min(1, s + sat_shift * t))
        out.append(hexc(colorsys.hls_to_rgb(hi, li, si)))
    return out


class Palette(dict):
    """Named ramps for one time of day: P['snow'] -> [light .. dark]; P.ink('snow', 0); P['win'] -> accent."""

    def __init__(self, tod, ramps):
        super().__init__(ramps)
        self.tod = tod
        self.night = tod == "night"

    def ink(self, name, step=0):
        v = self[name]
        if isinstance(v, str):
            return v
        return v[max(0, min(len(v) - 1, step))]

    def lit(self, name):
        return self.ink(name, 0)

    def body(self, name):
        v = self[name]
        return v if isinstance(v, str) else v[min(1, len(v) - 1)]

    def shade(self, name):
        v = self[name]
        return v if isinstance(v, str) else v[min(2, len(v) - 1)]

    def deep(self, name):
        v = self[name]
        return v if isinstance(v, str) else v[-1]

    def count(self):
        return sum(1 if isinstance(v, str) else len(v) for k, v in self.items() if not k.startswith("_"))


# The base ramps (STYLE.md 2). A scene copies one and overrides ramps toward its photos:
#   P = g.palette("noon", rock=g.ramp_from("#7a6a5e"), forest=...)
# Keys and ramp lengths are the same in every time of day, so a scene can draw once with P[...] for all hours.
_BASE = {
    "noon": dict(
        sky=["#1c4c9c", "#4f86c8", "#9cc0e2", "#e4ecee"],           # top -> horizon (gradient stops)
        cloud=["#fffdf6", "#e8ecf2", "#b8c6dc", "#8e9ec0"],         # lit, body, underside, deep underside
        snow=["#fdfcf6", "#e6ecf4", "#b9c6e2", "#8f9ec8"],          # pure white only on the hero's lit faces
        ice=["#e4f0f6", "#bcd6e8", "#8fb2d4"],
        rock=["#8a8698", "#5f6078", "#43435e", "#2c2c46"],
        granite=["#d6b494", "#b48e74", "#7e6070", "#5e4a5a"],
        far=["#c4d2e6", "#a6b8d6", "#8ea2c8"],                      # far ranges: light, low contrast
        hill=["#8fa47a", "#6e8a64", "#4f6c58", "#3a5248"],          # middle ground
        conifer=["#5a7a50", "#3a5a44", "#26443a", "#1a3030"],
        broadleaf=["#a8b858", "#7a9a48", "#557a40", "#3a5636"],
        palm=["#9ab850", "#6a9440", "#467038", "#2e4e30"],
        meadow=["#b8c46a", "#93a854", "#738a48", "#566c40"],
        earth=["#d8b47a", "#b88e5a", "#8e6a48", "#664c38"],
        sand=["#f0dcae", "#dcc08a", "#b89c70"],
        water=["#9ed0dc", "#5ea6c0", "#2e7a9e", "#1c5478"],
        wall=["#f6ecd6", "#e2d2b4", "#b8a68e", "#8e7c6c"],          # whitewash/plaster; lit, front, shade, deep
        stone=["#d6ccb8", "#b0a490", "#867c6e", "#605a52"],
        wood=["#a8724a", "#7e5236", "#5a3a28", "#3c2820"],
        roof=["#c8644a", "#a04a3a", "#76362e", "#522624"],          # terracotta/red tin
        slate=["#8a90a0", "#6a7084", "#4c5266", "#363a4e"],
        thatch=["#d8b870", "#b8964e", "#8e7040", "#64502e"],
        tin=["#c8ccd0", "#a0a6b0", "#7a8090", "#5a6070"],
        win="#2c2a3a", lamp="#ffd27a", glow="#ffcf6a", glint="#ffffff", sun="#fff4d6", moon="#fbf3d6",
        star="#f4efd8", hiker="#c8302a", trail="#e8d8b0", flag_red="#d22a2a", flag_white="#ffffff",
        flag_blue="#2a4aa8", flag_yellow="#f0c020", flag_green="#2a8a4a", smoke="#e8e4dc", bird="#2a2a3a",
        light="left"),
    "dawn": dict(
        sky=["#2a2f7c", "#7a62a6", "#e8a090", "#f7c891"],
        cloud=["#ffe4cc", "#e8b8b0", "#a690b8", "#6e6496"],
        snow=["#ffe8d4", "#f2c4b8", "#a596c8", "#7a72a8"],
        ice=["#f4d4c8", "#c4b0cc", "#8a84b4"],
        rock=["#8e6a78", "#6a4a62", "#4a3a5a", "#2e2844"],
        granite=["#d89a82", "#b0786e", "#6e4e62", "#4e3a56"],
        far=["#c8a8c0", "#a690b4", "#8a7cac"],
        hill=["#8a7a84", "#6a6078", "#4e4a68", "#383654"],
        conifer=["#4e4c62", "#383852", "#2a2a44", "#1e1e36"],
        broadleaf=["#8a7a6a", "#6a5e5e", "#4e4652", "#383444"],
        palm=["#7a7a62", "#5a5a56", "#424250", "#30303e"],
        meadow=["#a08a78", "#82706c", "#665a60", "#4c4454"],
        earth=["#d89a78", "#b07a66", "#86605a", "#5e4650"],
        sand=["#f0c8a8", "#d4a890", "#aa8680"],
        water=["#d8a8b0", "#a08ab4", "#6e6a9e", "#4a4a80"],
        wall=["#ffd8c4", "#e8b8a8", "#a88e9c", "#7a6a84"],
        stone=["#dcb4a8", "#b49290", "#86707c", "#5e5266"],
        wood=["#a0684e", "#7a4a40", "#563236", "#3a242c"],
        roof=["#d06a5a", "#a04c4a", "#743844", "#502836"],
        slate=["#8e7e9a", "#6c6086", "#4e4670", "#36325a"],
        thatch=["#d8a878", "#b0845e", "#86644e", "#5e4640"],
        tin=["#dcc0c0", "#b09aa8", "#86788e", "#5e5672"],
        win="#3a2a44", lamp="#ffd27a", glow="#ffcf6a", glint="#fff0d8", sun="#fff0c8", moon="#fbf3d6",
        star="#f4efd8", hiker="#d0443a", trail="#e8c0a8", flag_red="#d0443a", flag_white="#ffe8d8",
        flag_blue="#3a4aa0", flag_yellow="#f0b040", flag_green="#2a7a5a", smoke="#e8d0d0", bird="#2a2034",
        light="left"),
    "night": dict(
        sky=["#070a26", "#141850", "#262a68", "#3a3a7a"],
        cloud=["#8a90c4", "#5a6098", "#383e74", "#262a58"],
        snow=["#d4dcf8", "#a4aee0", "#6a72b0", "#4a5290"],          # moonlit snow: the brightest land value
        ice=["#b4c0e8", "#8a96cc", "#5e68a4"],
        rock=["#3a3e6e", "#2a2e5c", "#1e2048", "#14163a"],
        granite=["#4a4878", "#3a3a6c", "#262654", "#1c1c46"],
        far=["#4a5088", "#3c427a", "#30366c"],                      # far: the lightest land step after snow
        hill=["#2a3064", "#222856", "#1a1e48", "#14183c"],          # middle: one step darker
        conifer=["#1e2450", "#161a42", "#101436", "#0c0e2c"],       # near: darkest, never pure black
        broadleaf=["#262a54", "#1c2048", "#14183c", "#0e1232"],
        palm=["#242a52", "#1a2046", "#12163a", "#0c1030"],
        meadow=["#262c5a", "#1e234c", "#171b40", "#111434"],
        earth=["#30305c", "#26264e", "#1c1c42", "#141436"],
        sand=["#4a4a7a", "#3a3a6a", "#2c2c58"],
        water=["#2e3a78", "#1e2c62", "#142050", "#0c143a"],
        wall=["#5a5c8c", "#44467a", "#30325e", "#22244a"],
        stone=["#4a4c7c", "#3a3c6a", "#2a2c56", "#1e2046"],
        wood=["#2e2a52", "#221f44", "#181636", "#100e2a"],
        roof=["#3e3258", "#30284c", "#24203e", "#1a1832"],
        slate=["#383c6a", "#2c305a", "#20244a", "#181a3c"],
        thatch=["#44406a", "#36345a", "#2a284a", "#1e1c3c"],
        tin=["#4a4e80", "#3a3e6e", "#2c305c", "#20244c"],
        win="#ffcf6a", lamp="#ffe09a", glow="#ffcf6a", glint="#fbf3d6", sun="#fff4d6", moon="#fbf3d6",
        star="#f4efd8", hiker="#ffe09a", trail="#3a3e6e", flag_red="#3a2048", flag_white="#7a7eb8",
        flag_blue="#1c2050", flag_yellow="#4a4458", flag_green="#1a3040", smoke="#5a5e90", bird="#8a90c4",
        light="left"),
}
# dusk = dawn's ramps warmed toward orange, the sun on the other side by default
_BASE["dusk"] = {k: ([mix(c, "#ff9a5a", 0.12) for c in v] if isinstance(v, list) else v)
                 for k, v in _BASE["dawn"].items()}
_BASE["dusk"]["light"] = "right"
TODS = ("noon", "dawn", "dusk", "night")
WINDOW_LIT_SHARE = 0.7   # STYLE.md 10: 60-80 % of windows lit at night


def palette(tod, **over):
    """The base ramps for one time of day, with scene overrides (a hex string or a ramp list per key)."""
    base = dict(_BASE[tod])
    for k, v in over.items():
        base[k] = v
    return Palette(tod, base)


def night_of(day_over):
    """Turn a scene's noon override ramps into night ones (moonlit: blue-violet, value pressed down in steps).
    Use only as a starting point: STYLE.md asks for a designed night, tune by eye."""
    out = {}
    for k, v in day_over.items():
        if isinstance(v, list):
            out[k] = [mix(mix(c, "#1a1e52", 0.72), "#000010", 0.06 * i) for i, c in enumerate(v)]
        else:
            out[k] = v
    return out


# ======================================================================== motion marks
@contextmanager
def mark(svg, name, group):
    """Tag a moving element (STYLE.md 12). Everything drawn inside goes into one SVG group with comment delimiters,
    so `split_layers()` can cut it out as its own layer later. Groups: clouds, glints, smoke, flags, birds, trains,
    boats, lights, stars, people, animals, water. Marks never nest and never change the still image."""
    assert group in MOTION_GROUPS, group
    if not hasattr(svg, "marks"):
        svg.marks = []
    svg.marks.append((name, group))
    svg.add(f'<!--mark:{name}:{group}--><g id="m-{name}" data-motion="{group}">')
    try:
        yield
    finally:
        svg.add(f'</g><!--/mark:{name}-->')


_MARK_RE = re.compile(r'<!--mark:([^:]+):([^-]+)-->(.*?)<!--/mark:\1-->', re.S)


def split_layers(svg_text):
    """-> (static svg text with every marked group removed, {name: (group, svg text with only that group)})."""
    marks = {m.group(1): m.group(2) for m in _MARK_RE.finditer(svg_text)}
    static = _MARK_RE.sub("", svg_text)
    layers = {}
    for name, group in marks.items():
        def keep(m, name=name):
            return m.group(0) if m.group(1) == name else ""
        only = _MARK_RE.sub(keep, svg_text)
        # strip everything outside <defs> and the kept group
        body = re.search(r'<!--mark:' + re.escape(name) + r':.*?<!--/mark:' + re.escape(name) + r'-->', only, re.S)
        head = only[: only.index("</defs>") + 7]
        layers[name] = (group, head + body.group(0) + "</svg>")
    return static, layers


# ======================================================================== sky
def sky(svg, P, horizon=760, y0=0):
    """Smooth gradient sky (the only gradients allowed are sky and water): P['sky'] top -> horizon."""
    st = P["sky"]
    stops = [(round(i / (len(st) - 1), 3), c) for i, c in enumerate(st)]
    svg.rect(-20, -20, svg.w + 40, svg.h + 40, svg.vgrad(stops, y0, horizon))


def sun_disc(svg, P, x, y, r=34):
    """A crisp flat disc, no halo (STYLE.md 3)."""
    svg.circle(x, y, r, P["sun"])


def glow(svg, x, y, R, colour, a0=0.3, steps=3):
    """A light's glow as STEPPED crisp rings (STYLE.md 3: no blur, no soft radial glows in scenery): `steps`
    concentric flat discs out to radius R, each adding a little alpha, so the light falls off in hard-edged steps
    like a printed halo. Replaces a radial-gradient circle glow (svg.rgrad stops a0 -> 0)."""
    # c3: even stepped rings read as soft blurred halos to image-only auditors (148-fault audit, most nights).
    # A light is now printed as ONE crisp flat disc: small lights (windows, lamps, tents, headlamps; R < 80) get a
    # tight disc (<= 2.2x a lamp, never wider than 9 design units); big ones (R >= 80) draw nothing (see below).
    # `steps` is kept for the API and ignored.
    if R < 80:
        svg.circle(x, y, min(R * 0.34, 9.0), colour, f'fill-opacity="{min(0.55, a0 * 1.4):.3f}"')
    # R >= 80 (moon halos, town/camp floodlight pools): nothing. A flat translucent disc that big reads as a pasted
    # circle on the ground (K2 camp, c3); the moon draws its own tight halo in `moon()`.


def moon(svg, P, x, y, r=34, crescent=True, halo=True, phase=None, tilt=0.0):
    """The night moon: a flat disc (or a crescent drawn as one shape, lit side toward -x) with one faint halo of
    stepped crisp rings (`glow`; the user banned soft glows, so no radial gradient).

    c5 (set stamp: every night had the same crescent in a dark ring at the upper middle): pass `phase` (lit
    fraction 0.12-1.0: thin crescent, half, gibbous, full) and `tilt` (degrees; the lit limb points toward -x
    rotated by tilt, e.g. 70-90 = an equatorial 'boat' crescent) for a moon of the place; `moon_for(peak)` picks
    phase/tilt/size/halo per scene. With phase set there is no halo unless halo="disc" (one faint disc).
    phase=None keeps the old drawing byte-identical."""
    if phase is not None:
        _moon_phase(svg, P, x, y, r, phase, tilt, halo == "disc")
        return
    if halo:   # c3: one tight crisp halo disc (no rings, no soft glow)
        svg.circle(x, y, r * 1.32, P["moon"], 'fill-opacity="0.13"')
    if crescent:
        # outer arc on the lit side, inner arc of a larger radius back: one crescent path, no painted bite
        a = math.radians(62)
        x1, y1 = x + r * math.cos(a), y - r * math.sin(a)
        x2, y2 = x + r * math.cos(a), y + r * math.sin(a)
        ri = r * 1.12
        svg.p(f"M{x1:.1f},{y1:.1f} A{r:.1f},{r:.1f} 0 1 0 {x2:.1f},{y2:.1f} A{ri:.1f},{ri:.1f} 0 0 1 {x1:.1f},{y1:.1f} Z",
              P["moon"])
    else:
        svg.circle(x, y, r, P["moon"])


def _moon_phase(svg, P, x, y, r, k, tilt, halo):
    """One flat shape for a moon of lit fraction k: the lit limb (a half circle) + the terminator (a half
    ellipse, rx = r|2k-1|, bulging toward the limb for a crescent, away for a gibbous). No dark ring."""
    if halo:
        svg.circle(x, y, r * 1.25, P["moon"], 'fill-opacity="0.10"')
    if k >= 0.97:
        svg.circle(x, y, r, P["moon"])
        return
    k = max(0.1, k)
    rx = max(0.5, r * abs(2 * k - 1))
    sweep = 1 if k < 0.5 else 0
    d = (f"M{x:.1f},{y - r:.1f} A{r:.1f},{r:.1f} 0 0 0 {x:.1f},{y + r:.1f} "
         f"A{rx:.1f},{r:.1f} 0 0 {sweep} {x:.1f},{y - r:.1f} Z")
    svg.add(f'<g transform="rotate({tilt:.1f} {x:.1f} {y:.1f})">')
    svg.p(d, P["moon"])
    svg.add("</g>")


MOON_KINDS = [  # (lit fraction, tilt deg, radius scale, halo): varied so no two neighbours share one moon.
    # c5: gibbous phases (0.6-0.9) read as eggs/potatoes at app size; use crescents, halves and full discs only
    (0.22, 25, 0.85, False), (0.5, -15, 1.0, False), (0.4, 10, 1.05, False), (1.0, 0, 0.9, False),
    (0.35, 60, 0.9, False), (1.0, 0, 0.75, "disc"), (0.15, -40, 0.8, False), (0.3, 200, 1.0, False),
]


def moon_for(peak, latitude=None):
    """Per-scene moon parameters (dict for moon(**...)): phase/tilt/size from the peak id (stable), so the set's
    nights stop sharing one crescent. Near the equator (|latitude| < 15) the crescent lies on its back (tilt ~80)."""
    h = sum((i + 1) * ord(c) for i, c in enumerate(peak))
    k, tilt, rs, halo = MOON_KINDS[h % len(MOON_KINDS)]
    if latitude is not None and abs(latitude) < 15 and k < 0.6:
        tilt = -80 if latitude >= 0 else -100  # lit limb down toward the set sun: horns up (a 'boat')
    return dict(phase=k, tilt=tilt, r=34 * rs, halo=halo)


def night_sky(svg, P, seed, n=220, ymax=560, avoid=None, moon_xy=None, moon_kw=None):
    """Stars (marked) + the moon. Sparkle stars and all stars brighter than half are kept out of the title box."""
    g = random.Random(seed)
    with mark(svg, "stars", "stars"):
        for _ in range(n):
            x, y = g.uniform(0, svg.w), ymax * (g.random() ** 1.6)
            r = g.choice([1.3, 1.5, 1.8, 2.2, 2.8])
            a = g.uniform(0.45, 1.0)
            if avoid and avoid(x, y):
                continue
            if in_title(x, y, svg.w, svg.h) and (r > 2 or a > 0.7):
                continue
            svg.circle(x, y, r, P["star"], f'fill-opacity="{a:.2f}"')
            if r > 2.5:
                svg.p(f"M{x - 7},{y} L{x},{y - 1.2} L{x + 7},{y} L{x},{y + 1.2} Z "
                      f"M{x},{y - 7} L{x + 1.2},{y} L{x},{y + 7} L{x - 1.2},{y} Z", P["star"], f'fill-opacity="{a * 0.8:.2f}"')
    if moon_xy:
        moon(svg, P, *moon_xy, **(moon_kw or {}))


def title_box(W=1600, H=1025):
    """The calm title area in design units: upper-left 40 % x 35 %. Nothing busy goes here."""
    return (0, 0, W * 0.40, H * 0.35)


def in_title(x, y, W=1600, H=1025):
    x0, y0, x1, y1 = title_box(W, H)
    return x0 <= x <= x1 and y0 <= y <= y1


# ======================================================================== clouds
def belt(svg, P, y, x0=-60, x1=1660, h=46, seed=1, light=-1, fill_to=None, name="belt", tiers=2):
    """A cloud belt edge to edge (ends off-frame) in billowed tiers, its body filled down behind the next nearer
    land (`fill_to`), so no lens or mound ends float (STYLE.md 7). Marked as a moving cloud group."""
    g = random.Random(seed)
    with mark(svg, name, "clouds"):
        if fill_to:
            svg.rect(x0, y, x1 - x0, fill_to - y, P.ink("cloud", 2))
        for t in range(tiers):
            yy = y + t * h * 0.55
            x = x0
            while x < x1:
                w = g.uniform(3.2, 5.5) * h
                cloud_mass(svg, x + w / 2, yy, w, h * g.uniform(0.8, 1.15), g.randrange(10 ** 6),
                           P.ink("cloud", 0 if t == 0 else 1), P.ink("cloud", 2), light=light)
                x += w * g.uniform(0.55, 0.8)


def cloud(svg, P, cx, cy, w, h, seed, name, light=-1, tone=0, kind="cumulus"):
    """One poster cloud, marked. tone 0 = near/bright, 1 = far/greyer.

    c5 (set stamp: one flat-bottomed cumulus lens in 8 of 11 reviewed scenes): pick a `kind` per place/weather:
      "cumulus" - the old single mass (default, byte-identical);
      "tower"   - a building cumulus: 2-3 masses stacked and stepping toward the light (tropics, afternoon
                  mountains), the upper ones drawn first so the lower mass hides their undersides;
      "street"  - a fair-weather cloud street: 3-5 puffs shrinking and greying toward the horizon (wide valleys,
                  plains, sea skies); `w` is the street's length, `h` the nearest puff's height;
      "streaks" - alto-stratus/cirrus bands: 2-4 long thin tapered streaks staggered in height, the top one lit
                  (Alps in fine weather, deserts, polar skies); no rounded top at all.
    """
    g = random.Random(seed * 7919 + 13)
    lit, under = P.ink("cloud", tone), P.ink("cloud", tone + 2)
    with mark(svg, name, "clouds"):
        if kind == "tower":
            nt = g.choice([2, 3])
            parts = []
            for i in range(nt):
                f = 1 - 0.28 * i
                parts.append((cx - light * w * 0.12 * i + g.uniform(-0.05, 0.05) * w, cy - h * 0.62 * i * g.uniform(0.9, 1.1),
                              w * f * g.uniform(0.55, 0.7) if i else w, h * (1.05 if i else 1.0), seed * 31 + i))
            d = None
            for (px, py, pw, ph, sd) in reversed(parts):
                d = cloud_mass(svg, px, py, pw, ph, sd, lit, under, light=light, aspect=1.15)
            return d
        if kind == "street":
            n = g.choice([3, 4, 5])
            x = cx - w / 2
            d = None
            for i in range(n):
                f = 1 - 0.55 * i / max(1, n - 1)
                pw = h * g.uniform(2.6, 3.6) * f
                t = min(1, tone + (1 if i >= n // 2 else 0))
                d = cloud_mass(svg, x + pw / 2, cy + h * 0.35 * i, pw, h * f, seed * 17 + i,
                               P.ink("cloud", t), P.ink("cloud", t + 2), light=light)
                x += pw + w / n * g.uniform(0.15, 0.4)
            return d
        if kind == "streaks":
            # c5 review: 4 equal streaks at equal spacing read as a ladder of lenses; now 2-3 streaks in an
            # echelon (each lower one shifted downwind and much shorter), uneven gaps, wavy undersides
            n = g.choice([2, 3])
            d = None
            yy, xs = cy, cx - w / 2
            for i in range(n):
                L = w * (1.0, g.uniform(0.5, 0.65), g.uniform(0.25, 0.38))[i]
                x0 = xs
                th = h * g.uniform(0.34, 0.46) * (1 - 0.18 * i)
                ph = g.uniform(0, 6)
                m = 28
                top, bot = [], []
                for k in range(m + 1):
                    t = k / m
                    env = math.sin(math.pi * t ** 0.8) ** 0.7 * (1 - 0.4 * t)  # blunt head, long thinning tail
                    bump = 0.75 + 0.35 * max(0.0, math.cos(t * L / 46.0 + ph)) ** 2  # broad billows on the top only
                    top.append((x0 + L * t, yy - th * env * bump))
                    bot.append((x0 + L * t, yy + th * env * (0.25 + 0.15 * math.sin(t * 11 + ph * 2))))
                d = smooth_path(top + bot[::-1])
                svg.p(d, P.ink("cloud", min(2, tone + (0 if i == 0 else 1))))
                yy += h * g.uniform(0.75, 1.4)
                xs += -light * L * g.uniform(0.25, 0.45)
            return d
        return cloud_mass(svg, cx, cy, w, h, seed, lit, under, light=light)


# ======================================================================== water
def lake(svg, P, wy, H=None, mirror_from=None, tint_alpha=0.55, name="lake"):
    """Water: a vertical gradient (allowed: water) plus, if `mirror_from` (an svg.mark() index taken BEFORE the sky
    when the sky should mirror too) is given, a mirror of everything drawn since, tinted toward the water."""
    H = H or svg.h
    svg.rect(-10, wy, svg.w + 20, H - wy + 10, svg.vgrad([(0, P.ink("water", 0)), (1, P.ink("water", 2))], wy, H))
    if mirror_from is not None:
        mirror(svg, mirror_from, wy, P.ink("water", 2), tint_alpha)


def waterline(svg, P, wy, seed=1, ink=None, x0=-10, x1=1610):
    """A broken waterline: short calm runs at varied heights, never one ruled line (STYLE.md 8)."""
    g = random.Random(seed)
    pts = [(x0, wy + 3)]
    x = x0
    while x < x1:
        pts.append((x, wy - g.uniform(0, 3.5)))
        x += g.uniform(12, 34)
    pts += [(x1, wy + 3)]
    svg.p(path(pts + [(x1, wy + 5), (x0, wy + 5)]), ink or P.deep("hill"))


def glints(svg, P, cx, y0, y1, w0, w1, seed, name="glints", n=None):
    """Sun or moon glints on water: sparse thin lens dashes, denser and smaller far, longer near (marked)."""
    g = random.Random(seed)
    n = n or int((y1 - y0) * 0.5)
    with mark(svg, name, "glints"):
        for _ in range(n):
            t = g.random() ** 1.4
            y = y0 + (y1 - y0) * t
            hw = (w0 + (w1 - w0) * t) / 2
            x = cx + g.gauss(0, 0.45) * hw
            ln = max(GRAIN_D * 0.8, (4 + 14 * t) * g.uniform(0.6, 1.3))
            th = max(1.2, 1.0 + 1.6 * t)
            svg.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - th:.1f} {x + ln / 2:.1f},{y:.1f} "
                  f"Q{x:.1f},{y + th * 0.7:.1f} {x - ln / 2:.1f},{y:.1f} Z", P["glint"],
                  f'fill-opacity="{0.55 + 0.4 * (1 - t):.2f}"')


def streaks(svg, P, lights, wy, H=None, name="streaks", seed=3):
    """Night: one broken vertical streak in the water under each lit window/lamp: lights = [(x, y) or (x, y, brightness)]."""
    H = H or svg.h
    g = random.Random(seed)
    with mark(svg, name, "glints"):
        for lt_ in lights:
            x, yl, b = (lt_ + (1.0,))[:3]
            ln = min(H - wy, (wy - yl) * 1.6 + 30) * b
            y = wy + 3
            while y < wy + ln:
                seg = g.uniform(3, 8)
                w = 3.2 * (1 - (y - wy) / max(ln, 1)) + 1.4
                svg.rect(x - w / 2 + g.uniform(-1.5, 1.5), y, w, seg, P["glow"],
                         f'fill-opacity="{0.75 * (1 - (y - wy) / max(ln, 1)):.2f}"')
                y += seg + g.uniform(2, 6)


# ======================================================================== forests by species
def _side(P):
    return -1 if P.get("light", "left") == "left" else 1


def conifer(svg, x, y, h, lit, shade, light=-1, w=0.30, tiers=0):
    """A spruce/fir spire: one silhouette, lit half on the sun side, shade half on the other. `tiers` > 0 gives
    stepped branch tiers (Himalayan fir, Japanese cedar); 0 a plain spire (spruce)."""
    hw = h * w
    if tiers:
        pts = [(x, y - h)]
        for k in range(tiers):
            t = (k + 1) / tiers
            yy = y - h + h * t * 0.92
            pts.append((x + hw * t, yy))
            if k < tiers - 1:
                pts.append((x + hw * t * 0.55, yy - h * 0.02))
        pts += [(x + hw, y), (x - hw, y)]
        left = [(x - (px - x), py) for px, py in pts[1:-2][::-1]]
        poly = pts[:-2] + [(x + hw, y), (x - hw, y)] + left
    else:
        poly = [(x, y - h), (x + hw, y), (x - hw, y)]
    svg.p(path(poly), shade)
    # lit half: the sun side from the tip down
    if light < 0:
        svg.p(path([(x, y - h), (x, y), (x - hw, y)]), lit)
    else:
        svg.p(path([(x, y - h), (x + hw, y), (x, y)]), lit)


def broadleaf(svg, x, y, h, lit, shade, light=-1, seed=0, trunk=None, crown=0.7):
    """A broadleaf tree (oak, beech, maple, walnut, birch with trunk ink): a lumpy crown on a short trunk, shade
    mass with a lit mass offset toward the sun and clipped to it."""
    g = random.Random(seed)
    r = h * crown * 0.5
    cy = y - h + r
    if trunk:
        svg.rect(x - h * 0.04 - 0.8, cy, h * 0.08 + 1.6, y - cy, trunk)
    d = blob(x, cy, r * 1.05, r, g, n=9, jitter=0.16)
    svg.p(d, shade)
    cid = svg.clip(d)
    svg.add(f'<g clip-path="url(#{cid})">')
    svg.p(blob(x + light * r * 0.35, cy - r * 0.3, r * 0.95, r * 0.85, g, n=8, jitter=0.18), lit)
    svg.add("</g>")


def palm(svg, x, y, h, lit, shade, trunk, light=-1, seed=0, lean=0.12):
    """A coconut/royal palm: a curved trunk (>= GRAIN wide) and 6-8 drooping fronds as lit/shade leaf shapes."""
    g = random.Random(seed)
    tx, ty = x + lean * h, y - h
    tw = max(GRAIN_D * 0.5, h * 0.045)
    svg.p(f"M{x - tw:.1f},{y:.1f} Q{x + lean * h * 0.2 - tw:.1f},{y - h * 0.5:.1f} {tx - tw * 0.7:.1f},{ty:.1f} "
          f"L{tx + tw * 0.7:.1f},{ty:.1f} Q{x + lean * h * 0.2 + tw:.1f},{y - h * 0.5:.1f} {x + tw:.1f},{y:.1f} Z",
          trunk)
    n = g.randint(6, 8)
    for k in range(n):
        a = math.pi * (k / (n - 1)) + g.uniform(-0.15, 0.15)
        ln = h * g.uniform(0.32, 0.45)
        ex, ey = tx - math.cos(a) * ln, ty + abs(math.sin(a - math.pi / 2)) * ln * 0.25 + ln * 0.18
        mx_, my_ = (tx + ex) / 2, min(ty, ey) - ln * 0.22
        col = lit if (math.cos(a) > 0) == (light < 0) else shade
        svg.p(f"M{tx:.1f},{ty:.1f} Q{mx_:.1f},{my_ - ln * 0.08:.1f} {ex:.1f},{ey:.1f} "
              f"Q{mx_:.1f},{my_ + ln * 0.12:.1f} {tx:.1f},{ty + 2:.1f} Z", col)


def acacia(svg, x, y, h, lit, shade, trunk, light=-1, seed=0):
    """The umbrella thorn: forked trunk, flat crown 1.6-2x as wide as tall in 1-3 slabs, dark underside."""
    g = random.Random(seed)
    w = h * g.uniform(1.6, 2.0)
    ct = y - h
    tw = max(GRAIN_D * 0.45, h * 0.05)
    svg.p(path([(x - tw, y), (x - tw * 0.6, ct + h * 0.4), (x - w * 0.22, ct + h * 0.14), (x - w * 0.18, ct + h * 0.1),
                (x, ct + h * 0.34), (x + w * 0.2, ct + h * 0.1), (x + w * 0.24, ct + h * 0.14),
                (x + tw * 0.6, ct + h * 0.4), (x + tw, y)]), trunk)
    for k in range(g.randint(1, 3)):
        sx = x + g.uniform(-0.18, 0.18) * w
        sw = w * g.uniform(0.55, 1.0) / (1 + 0.3 * k)
        sy = ct + k * h * 0.08
        slab = [(sx - sw / 2, sy + h * 0.14), (sx - sw * 0.4, sy), (sx + sw * 0.4, sy - h * 0.02),
                (sx + sw / 2, sy + h * 0.12)]
        svg.p(smooth_path(slab), shade)
        svg.p(smooth_path([(sx - sw * 0.45 - light * 4, sy + h * 0.05), (sx - sw * 0.38, sy - 1),
                           (sx + sw * 0.38, sy - h * 0.03), (sx + sw * 0.42 + light * 4, sy + h * 0.04)]), lit)


def bare_tree(svg, x, y, h, ink, seed=0):
    """A winter poplar/walnut: a few tapered limbs (each >= ACCENT wide at its base), no twigs."""
    g = random.Random(seed)
    tw = max(ACCENT_D * 0.6, h * 0.05)
    svg.p(path([(x - tw, y), (x - tw * 0.3, y - h), (x + tw * 0.3, y - h), (x + tw, y)]), ink)
    for k in range(4):
        by = y - h * g.uniform(0.35, 0.8)
        sd = 1 if k % 2 else -1
        ex, ey = x + sd * h * g.uniform(0.15, 0.3), by - h * g.uniform(0.2, 0.35)
        svg.p(path([(x - 1, by), (ex, ey), (ex + sd * 1.2, ey + 1), (x + 1, by + 3)]), ink)


SPECIES = {}  # name -> (drawer, ramp key, h/w hint); scenes register their own variants with species()


def species(name, drawer, ramp, **kw):
    """Register a place's species (a pine in Canada is not the pine in Japan): species('sugi', conifer,
    'conifer', w=0.22, tiers=5). Then draw it with tree(svg, P, 'sugi', x, y, h)."""
    SPECIES[name] = (drawer, ramp, kw)


species("spruce", conifer, "conifer", w=0.28)
species("fir", conifer, "conifer", w=0.34, tiers=4)
species("larch", conifer, "meadow", w=0.30)
species("cedar", conifer, "conifer", w=0.24, tiers=5)
species("oak", broadleaf, "broadleaf")
species("maple", broadleaf, "broadleaf", crown=0.75)
species("birch", broadleaf, "broadleaf", crown=0.55)


def tree(svg, P, kind, x, y, h, seed=0, step=0):
    """One tree of a registered species, lit from the scene's sun; `step` darkens it by depth (0 near-lit)."""
    drawer, rk, kw = SPECIES[kind]
    lit, shade = P.ink(rk, step), P.ink(rk, step + 2)
    lt = _side(P)
    if drawer is conifer:
        conifer(svg, x, y, h, lit, shade, lt, **kw)
    elif drawer is broadleaf:
        broadleaf(svg, x, y, h, lit, shade, lt, seed=seed, trunk=P.deep("wood"), **kw)
    elif drawer is palm:
        palm(svg, x, y, h, lit, shade, P.body("wood"), lt, seed=seed, **kw)
    elif drawer is acacia:
        acacia(svg, x, y, h, lit, shade, P.deep("wood"), lt, seed=seed, **kw)
    else:
        drawer(svg, P, x, y, h, seed=seed, **kw)


def stand_edge(x0, x1, base, seed, height=(14, 28), width=(9, 14), group=(3, 7), gap=(10, 40)):
    """The ragged top of a conifer stand as a polyline: spires in groups with bare gaps, every tree its own height,
    lower toward a group's ends (never a regular zigzag). `base(x)` = the stand's ground line."""
    g = random.Random(seed)
    pts = [(x0, base(x0))]
    x = x0
    while x < x1:
        n = g.randint(*group)
        prev = 0.0
        for k in range(n):
            # c3 (audit: forest edges read as an even sawtooth comb): unequal crown widths, and the notch between
            # two crowns only 30-65 % down the shorter one (crowns overlap in a mass), full depth only at a group end
            w = g.uniform(*width) * g.choice([0.8, 1.0, 1.0, 1.3, 1.7])
            u = math.sin(math.pi * (k + 0.5) / n) ** 0.5
            hh = g.uniform(*height) * (0.55 + 0.45 * u)
            notch = 0.0 if k == 0 else min(prev, hh) * g.uniform(0.35, 0.7)
            pts += [(x, base(x) - notch), (x + w / 2, base(x + w / 2) - hh)]
            prev = hh
            x += w
        pts.append((x, base(x)))
        x += g.uniform(*gap)
        pts.append((x, base(x)))
    return pts


def forest_band(svg, P, x0, x1, base, foot, seed, ramp="conifer", step=0, light=-1, gullies=3, name=None,
                lit_min=10, **edge):
    """A forest stand as a band: ragged spire top (stand_edge), body down to `foot(x)`, a lit side on the sun-facing
    flanks of spires taller than `lit_min` (light=0: no lit faces), crownless darker gullies and a few clearings
    (never a flat green slab or camouflage blobs; STYLE.md 10). Returns the top polyline."""
    top = stand_edge(x0, x1, base, seed, **edge)
    body = top + [(x1, foot(x1)), (x0, foot(x0))]
    svg.p(path(body), P.ink(ramp, step + 1))
    cid = svg.clip(path(body))
    svg.add(f'<g clip-path="url(#{cid})">')
    # lit faces of the tips: each tall spire's sun-side half, run down into the body (never a thin sliver)
    for (ax, ay), (bx, by) in zip(top, top[1:]):
        # c3: the lit half ends on a slanted terminator at valley height (a vertical lit edge under each tip read
        # as a ratchet of steps once crowns overlap)
        if by < ay - lit_min and light < 0:  # rising edge = left flank, lit from the left
            svg.p(path([(ax, ay), (bx, by), (bx + (bx - ax) * 0.2, ay + 2), (ax, ay + 2)]), P.ink(ramp, step))
        elif by > ay + lit_min and light > 0:
            svg.p(path([(ax, ay), (bx, by), (bx, by + 2), (ax - (bx - ax) * 0.2, by + 2)]), P.ink(ramp, step))
    g = random.Random(seed + 7)
    for _ in range(gullies):
        # a crownless darker gully: narrow where it leaves the tips, widening to a blunt foot, never to the frame
        gx = g.uniform(x0 + 40, x1 - 40)
        gw = g.uniform(10, 18)
        gt = base(gx) + g.uniform(14, 30)
        ln = g.uniform(50, 110)
        svg.p(smooth_path([(gx - gw * 0.2, gt), (gx + gw * 0.25, gt + 4), (gx + gw * 0.8, gt + ln * 0.7),
                           (gx + gw * 0.3, gt + ln), (gx - gw * 0.6, gt + ln * 0.8)]), P.ink(ramp, step + 2))
    svg.add("</g>")
    return top


# ======================================================================== rock
def rock_face(svg, pts, lit, shade, light=-1, faces=None):
    """A rock mass cut into lit and shaded facets: fill with `lit`, then each face polygon in `shade`. `faces` are
    hand-traced polygons (anchored at the skyline, feet hidden in the next layer) -- never noise speckle."""
    svg.p(path(pts), lit)
    if faces:
        cid = svg.clip(path(pts))
        svg.add(f'<g clip-path="url(#{cid})">')
        for f in faces:
            svg.p(path(f), shade)
        svg.add("</g>")


def ledges(svg, x0, x1, top, ink, seed, n=4, depth=(20, 140), thick=(GRAIN_D, GRAIN_D * 1.8), lean=0.06):
    """Strata/ledges across a face: each anchored at the skyline (cut by it) or tapering to nothing at both ends,
    thinning with depth below `top(x)`, at uneven gaps (no zebra, no ladder)."""
    g = random.Random(seed)
    for _ in range(n):
        d = g.uniform(*depth)
        a, b = g.uniform(x0, x1 - 60), 0
        b = min(x1, a + g.uniform(60, 220))
        th = g.uniform(*thick) * (1.2 - 0.5 * d / depth[1])
        up = [(x, top(x) + d + lean * (x - a)) for x in range(int(a), int(b), 8)]
        if len(up) < 2:
            continue
        lo = [(x, y + th * math.sin(math.pi * (x - a) / max(b - a, 1)) ** 0.6) for x, y in up[::-1]]
        svg.p(path(up + lo), ink)


def scree_apron(svg, x0, x1, top_y, foot_y, ink, lit, seed, light=-1):
    """One pale apron under a cliff, already wide where it leaves the rock, with a few streaks (never cones)."""
    g = random.Random(seed)
    w = x1 - x0
    pts = [(x0, top_y + g.uniform(0, 6))]
    for k in range(1, 6):
        pts.append((x0 + w * k / 6, top_y + g.uniform(-4, 8)))
    pts += [(x1, top_y), (x1 + w * 0.25, foot_y), (x0 - w * 0.25, foot_y)]
    svg.p(smooth_path(pts), ink)
    for k in range(3):
        sx = x0 + w * g.uniform(0.15, 0.85)
        svg.p(path([(sx, top_y + 4), (sx + light * -1 * 3 + 3, top_y + 4), (sx + (sx - (x0 + x1) / 2) * 0.3 + 6, foot_y - 4),
                    (sx + (sx - (x0 + x1) / 2) * 0.3 - 4, foot_y - 4)]), lit)


def boulder(svg, x, y, r, lit, shade, seed=0, light=-1):
    """A near stone: flat slab, tall block or rounded lump (per seed), lit top facet toward the sun."""
    g = random.Random(seed)
    kind = g.randrange(3)
    sx, sy = [(1.35, 0.6), (0.85, 1.3), (1.0, 1.0)][kind]
    sx *= g.uniform(0.85, 1.15)
    sy *= g.uniform(0.85, 1.15)
    out = [(-1.3, 0), (-1, -0.7), (0.2, -1), (1.2, -0.5), (1.4, 0)]
    top = [(-1, -0.7), (0.2, -1), (1.2, -0.5), (0, -0.4)]
    f = -light
    svg.p(path([(x + a * r * sx * f, y + b * r * sy) for a, b in out]), shade)
    svg.p(path([(x + a * r * sx * f, y + b * r * sy) for a, b in top]), lit)


# ======================================================================== snow
def snow_cap(svg, top, x0, x1, depth, ink, seed, step=4, tongue=(6, 22), width=(30, 90), gap=(30, 70)):
    """A calm snow mantle hung from the skyline `top(x)` with `depth(x)` below it, its lower edge in blunt
    trapezoid tongues (>= 30 px rock between, never pointed icicles or drips; STYLE.md 9). Returns the polygon."""
    g = random.Random(seed)
    up = [(x, top(x) - 1) for x in range(int(x0), int(x1) + 1, step)]
    edge = []
    x = float(x1)
    while x > x0:
        d = depth(x)
        w = g.uniform(*width)
        edge += [(x, top(x) + d), (x - w * 0.25, top(x - w * 0.25) + d + g.uniform(*tongue)),
                 (x - w * 0.7, top(x - w * 0.7) + d + g.uniform(*tongue)), (x - w, top(x - w) + d)]
        x -= w + g.uniform(*gap)
    edge = [((ex, ey) if ex >= x0 else (x0, top(x0) + depth(x0))) for ex, ey in edge] + [(x0, top(x0) + depth(x0))]
    poly = up + edge
    svg.p(path(poly), ink)
    return poly


# ======================================================================== buildings (STYLE.md 9)
def _wins(svg, P, xs, y, w, h, night, rng, lit_share=WINDOW_LIT_SHARE):
    """Openings as dashes: dark by day, warm when lit at night (60-80 % lit). Returns lit window centres."""
    out = []
    for x in xs:
        if night:
            if rng.random() < lit_share:
                svg.rect(x, y, w, h, P["win"])
                out.append((x + w / 2, y + h / 2))
            else:
                svg.rect(x, y, w, h, P.deep("wall"))
        else:
            svg.rect(x, y, w, h, P["win"])
    return out


def house(svg, P, x, y, w, h, roof="gable", wall="wall", roofk="roof", pitch=0.42, eave=0.12, side=0.38,
          wins=2, door=True, seed=0, light=None, culture=None):
    """The generic house in the poster's language: a lit front plane and a shaded side plane (sun from
    P['light'] unless `light`), a real roof form with eaves overhanging both sides, openings as dashes.
    roof: gable | hip | flat | pyramid | curved (East Asian) | shed | dome | none. (x, y) = front-left foot.
    Returns the list of lit window centres (night) for streaks/glows."""
    rng = random.Random(seed)
    lt = light if light is not None else _side(P)
    night = P.night
    sw = w * side                         # side wall width (perspective)
    sx = x + w if lt < 0 else x - sw      # side plane on the side away from the sun
    lit_front, shade_side = P.ink(wall, 0), P.ink(wall, 2)
    small = w < GRAIN_D * 3               # far houses: fewer, bigger planes (no sub-grain slivers)
    rise = 0.0 if small else sw * 0.25
    svg.rect(x, y - h, w, h, P.ink(wall, 1) if lt > 0 else lit_front)
    svg.p(path([(sx, y - h) if lt < 0 else (sx + sw, y - h), (sx + sw, y - h - rise) if lt < 0 else (sx, y - h - rise),
                (sx + sw, y - rise) if lt < 0 else (sx, y - rise), (sx, y) if lt < 0 else (sx + sw, y)]),
          shade_side)
    e = w * eave
    rl, rs = P.ink(roofk, 0), P.ink(roofk, 2)
    top = y - h
    if roof in ("gable", "shed"):
        ph = w * pitch if roof == "gable" else w * pitch * 0.5
        # the front gable triangle (eave line + ridge), roof plane running back over the side wall
        svg.p(path([(x - e, top + 1), (x + w / 2, top - ph), (x + w + e, top + 1)]), rl if lt < 0 else rs)
        bx = x + w + e if lt < 0 else x - e
        svg.p(path([(x + w / 2, top - ph), (x + w / 2 - lt * sw, top - ph - rise),
                    (bx - lt * sw, top + 1 - rise), (bx, top + 1)]), rs if lt < 0 else rl)
        if not small:
            svg.p(path([(x + w * 0.12, top), (x + w / 2, top - ph * 0.72), (x + w * 0.88, top)]),
                  P.ink(wall, 1) if roof == "gable" else lit_front)  # the gable wall under the eaves
    elif roof == "hip":
        ph = w * pitch * 0.8
        svg.p(path([(x - e, top + 1), (x + w * 0.25, top - ph), (x + w * 0.75, top - ph), (x + w + e, top + 1)]), rl)
        svg.p(path([(x + w * 0.75, top - ph) if lt < 0 else (x + w * 0.25, top - ph),
                    (x + w + e, top + 1) if lt < 0 else (x - e, top + 1),
                    (x + w + e + sw, top + 1 - sw * 0.25) if lt < 0 else (x - e - sw, top + 1 - sw * 0.25),
                    (x + w * 0.75 + sw * 0.7, top - ph - sw * 0.2) if lt < 0 else (x + w * 0.25 - sw * 0.7, top - ph - sw * 0.2)]), rs)
    elif roof == "pyramid":
        ph = w * pitch
        svg.p(path([(x - e, top + 1), (x + w / 2, top - ph), (x + w + e, top + 1)]), rl)
        svg.p(path([(x + w / 2, top - ph), (x + w + e, top + 1) if lt < 0 else (x - e, top + 1),
                    (sx + (sw if lt < 0 else 0), top + 1 - sw * 0.25)]), rs)
    elif roof == "curved":
        ph = w * pitch * 0.7
        svg.p(f"M{x - e * 2.2:.1f},{top - ph * 0.05:.1f} Q{x + w * 0.2:.1f},{top - ph * 0.25:.1f} {x + w * 0.3:.1f},{top - ph:.1f} "
              f"L{x + w * 0.7:.1f},{top - ph:.1f} Q{x + w * 0.8:.1f},{top - ph * 0.25:.1f} {x + w + e * 2.2:.1f},{top - ph * 0.05:.1f} "
              f"L{x + w + e:.1f},{top + 2:.1f} L{x - e:.1f},{top + 2:.1f} Z", rs)
        svg.p(f"M{x - e * 2.2:.1f},{top - ph * 0.05:.1f} Q{x + w * 0.2:.1f},{top - ph * 0.25:.1f} {x + w * 0.3:.1f},{top - ph:.1f} "
              f"L{x + w * 0.7:.1f},{top - ph:.1f} L{x + w * 0.5:.1f},{top - ph * 0.35:.1f} L{x - e:.1f},{top - ph * 0.02:.1f} Z", rl)
        svg.rect(x + w * 0.28, top - ph - max(2.0, ph * 0.12), w * 0.44, max(2.0, ph * 0.12), rs)  # ridge beam
    elif roof == "flat":
        svg.rect(x - e * 0.4, top - max(GRAIN_D * 0.5, h * 0.1), w + e * 0.8, max(GRAIN_D * 0.5, h * 0.1), P.ink(wall, 0))
        svg.rect(x - e * 0.4, top - 1, w + e * 0.8, 2.2, P.ink(wall, 2))  # parapet shadow line (>= ACCENT)
    elif roof == "dome":
        r = w * 0.36
        svg.p(f"M{x + w / 2 - r:.1f},{top:.1f} A{r:.1f},{r * 1.05:.1f} 0 0 1 {x + w / 2 + r:.1f},{top:.1f} Z", rl)
        svg.p(f"M{x + w / 2:.1f},{top - r * 1.05:.1f} A{r:.1f},{r * 1.05:.1f} 0 0 1 {x + w / 2 + r:.1f},{top:.1f} "
              f"L{x + w / 2 + r * 0.2:.1f},{top:.1f} Z" if lt < 0 else
              f"M{x + w / 2:.1f},{top - r * 1.05:.1f} A{r:.1f},{r * 1.05:.1f} 0 0 0 {x + w / 2 - r:.1f},{top:.1f} "
              f"L{x + w / 2 - r * 0.2:.1f},{top:.1f} Z", rs)
    # openings: window dashes on the front, a door
    lights = []
    # day: openings only on houses big enough to carry them (>= 3 GRAIN); night: lit windows on every house
    if wins and (w >= GRAIN_D * 3 or (night and w >= GRAIN_D * 1.2)):
        ww, wh = max(ACCENT_D, w * 0.12), max(ACCENT_D, h * 0.22)
        if w < GRAIN_D * 3:
            wins = 1
            if night:   # c2: a small far house at night shows ONE clear warm window (a 2 px dot vanished)
                ww, wh = max(ACCENT_D * 1.6, w * 0.32), max(ACCENT_D * 1.3, h * 0.26)
        xs = [x + w * (k + 0.5) / wins - ww / 2 for k in range(wins)]
        lights += _wins(svg, P, xs, y - h * 0.68, ww, wh, night, rng)
    if door and w >= GRAIN_D * 3:
        dw = max(ACCENT_D, w * 0.16)
        svg.rect(x + w * 0.5 - dw / 2 + rng.uniform(-0.2, 0.2) * w, y - h * 0.42, dw, h * 0.42,
                 P["win"] if night and rng.random() < 0.3 else P.deep(wall))
    return lights


# culture -> house() keyword presets + extra drawer. Scenes may add their own with culture_kit(name, ...).
CULTURES = {
    "alpine_chalet": dict(roof="gable", wall="wall", roofk="slate", pitch=0.38, eave=0.22, side=0.42),
    "alpine_wood": dict(roof="gable", wall="wood", roofk="slate", pitch=0.36, eave=0.24, side=0.42),
    "andean_adobe": dict(roof="shed", wall="earth", roofk="tin", pitch=0.3, eave=0.08, side=0.35, wins=1),
    "nepali_stone": dict(roof="flat", wall="stone", roofk="slate", eave=0.05, side=0.4, wins=2),
    "nepali_slate": dict(roof="gable", wall="stone", roofk="slate", pitch=0.3, eave=0.12, side=0.4),
    "japanese": dict(roof="curved", wall="wall", roofk="slate", pitch=0.55, eave=0.2, side=0.36),
    "korean": dict(roof="curved", wall="wall", roofk="slate", pitch=0.5, eave=0.24, side=0.34),
    "british_stone": dict(roof="gable", wall="stone", roofk="slate", pitch=0.5, eave=0.06, side=0.5, wins=2),
    "hawaiian": dict(roof="hip", wall="wall", roofk="tin", pitch=0.35, eave=0.2, side=0.4),
    "tropical_stilt": dict(roof="hip", wall="wood", roofk="thatch", pitch=0.55, eave=0.26, side=0.4),
    "homestead": dict(roof="hip", wall="wall", roofk="tin", pitch=0.3, eave=0.3, side=0.45),
    "caucasus": dict(roof="gable", wall="stone", roofk="roof", pitch=0.3, eave=0.08, side=0.4),
    "middle_east": dict(roof="flat", wall="earth", roofk="earth", eave=0.04, side=0.4, wins=1),
    "balinese": dict(roof="pyramid", wall="earth", roofk="thatch", pitch=0.7, eave=0.25, side=0.38, wins=0),
    "sri_lankan": dict(roof="hip", wall="wall", roofk="roof", pitch=0.4, eave=0.22, side=0.4),
    "antarctic_hut": dict(roof="gable", wall="roof", roofk="tin", pitch=0.3, eave=0.06, side=0.5, wins=1),
    "mediterranean": dict(roof="hip", wall="wall", roofk="roof", pitch=0.3, eave=0.08, side=0.4),
    "african_tin": dict(roof="hip", wall="earth", roofk="tin", pitch=0.3, eave=0.12, side=0.4, wins=1),
    "rondavel": dict(roof="pyramid", wall="earth", roofk="thatch", pitch=0.6, eave=0.2, side=0.0, wins=0),
    "nordic": dict(roof="gable", wall="roof", roofk="slate", pitch=0.55, eave=0.1, side=0.45),
}


def building(svg, P, culture, x, y, w, h=None, seed=0, **over):
    """A house of one culture (CULTURES presets for house()); h defaults to the culture's proportion."""
    kw = dict(CULTURES[culture])
    kw.update(over)
    h = h or w * (0.62 if kw.get("roof") != "flat" else 0.7)
    if seed and "pitch" not in over:   # c3: seeded per-house variation (never identical stamped chalets)
        v = random.Random(seed * 7919 + 17)
        w, h = w * v.uniform(0.9, 1.1), h * v.uniform(0.88, 1.12)
        if "pitch" in kw:
            kw["pitch"] = kw["pitch"] * v.uniform(0.88, 1.12)
    return house(svg, P, x, y, w, h, seed=seed, **kw)


def culture_kit(name, **kw):
    CULTURES[name] = kw


def balcony(svg, P, x, y, w, ink=None):
    """A chalet's carved balcony as two lines of light (STYLE.md: poster details, never texture)."""
    ink = ink or P.ink("wood", 0)
    svg.rect(x, y, w, max(2.0, ACCENT_D * 0.8), ink)
    svg.rect(x, y + ACCENT_D * 2.2, w, max(2.0, ACCENT_D * 0.8), ink)


def chorten(svg, P, x, y, s, seed=0):
    """A Tibetan/Nepali chorten: stepped white base, dome, gilded spire with a top finial; lit/shade halves."""
    lt = _side(P)
    lit, sh = P.ink("wall", 0), P.ink("wall", 2)
    for k, (bw, bh) in enumerate([(1.0, 0.18), (0.8, 0.14), (0.62, 0.12)]):
        yy = y - sum(b for _, b in [(1.0, 0.18), (0.8, 0.14), (0.62, 0.12)][:k]) * s
        svg.rect(x - bw * s / 2, yy - bh * s, bw * s, bh * s, lit)
        svg.rect(x + (0 if lt < 0 else -bw * s / 2), yy - bh * s, bw * s / 2, bh * s, sh)
    by = y - 0.44 * s
    r = 0.26 * s
    svg.p(f"M{x - r:.1f},{by:.1f} A{r:.1f},{r:.1f} 0 0 1 {x + r:.1f},{by:.1f} Z", lit)
    svg.p(f"M{x:.1f},{by - r:.1f} A{r:.1f},{r:.1f} 0 0 1 {x + r:.1f},{by:.1f} L{x:.1f},{by:.1f} Z" if lt < 0 else
          f"M{x:.1f},{by - r:.1f} A{r:.1f},{r:.1f} 0 0 0 {x - r:.1f},{by:.1f} L{x:.1f},{by:.1f} Z", sh)
    gold = "#d8a83a" if not P.night else "#6a5a5a"
    svg.p(path([(x - 0.07 * s, by - r * 0.9), (x, by - r - 0.38 * s), (x + 0.07 * s, by - r * 0.9)]), gold)
    svg.circle(x, by - r - 0.4 * s, max(1.6, 0.03 * s), gold)


def gompa(svg, P, x, y, w, seed=0):
    """A Himalayan monastery: whitewashed block with a red-ochre band under a gilded roof, window rows."""
    lights = house(svg, P, x, y, w, w * 0.55, roof="flat", wall="wall", roofk="roof", side=0.3, wins=4, door=True,
                   seed=seed)
    band = "#8e2a2a" if not P.night else "#2e2040"
    svg.rect(x - 1, y - w * 0.55 - max(GRAIN_D * 0.6, w * 0.08), w + 2, max(GRAIN_D * 0.6, w * 0.08), band)
    gold = "#d8a83a" if not P.night else "#5a5060"
    rw = w * 0.4
    svg.p(path([(x + w / 2 - rw / 2, y - w * 0.63), (x + w / 2, y - w * 0.82), (x + w / 2 + rw / 2, y - w * 0.63)]), gold)
    return lights


def stupa(svg, P, x, y, s):
    """A Sri Lankan dagoba / Nepali stupa: bell dome on a plinth, square harmika, spire."""
    lt = _side(P)
    lit, sh = P.ink("wall", 0), P.ink("wall", 2)
    svg.rect(x - 0.6 * s, y - 0.12 * s, 1.2 * s, 0.12 * s, sh)
    r = 0.48 * s
    by = y - 0.12 * s
    svg.p(f"M{x - r:.1f},{by:.1f} C{x - r:.1f},{by - r * 1.3:.1f} {x + r:.1f},{by - r * 1.3:.1f} {x + r:.1f},{by:.1f} Z", lit)
    svg.p(f"M{x:.1f},{by - r * 0.98:.1f} C{x + r * 0.6:.1f},{by - r * 0.98:.1f} {x + r:.1f},{by - r * 0.6:.1f} {x + r:.1f},{by:.1f} "
          f"L{x + r * 0.15:.1f},{by:.1f} Z" if lt < 0 else
          f"M{x:.1f},{by - r * 0.98:.1f} C{x - r * 0.6:.1f},{by - r * 0.98:.1f} {x - r:.1f},{by - r * 0.6:.1f} {x - r:.1f},{by:.1f} "
          f"L{x - r * 0.15:.1f},{by:.1f} Z", sh)
    svg.rect(x - 0.12 * s, by - r * 1.05 - 0.12 * s, 0.24 * s, 0.12 * s, lit)
    svg.p(path([(x - 0.08 * s, by - r * 1.05 - 0.12 * s), (x, by - r - 0.55 * s), (x + 0.08 * s, by - r * 1.05 - 0.12 * s)]),
          "#d8a83a" if not P.night else "#5a5060")


def church(svg, P, x, y, w, style="alpine", seed=0):
    """A church: alpine (nave + tower with onion bulb and needle), armenian (stone nave + drum + conical dome),
    british (stone nave + square crenellated tower), andean (whitewashed twin-belfry facade)."""
    lt = _side(P)
    lights = []
    if style == "armenian":
        lights += house(svg, P, x, y, w, w * 0.55, roof="gable", wall="stone", roofk="stone", pitch=0.25, side=0.5,
                        wins=1, door=True, seed=seed)
        dx = x + w * 0.5
        dw = w * 0.36
        top = y - w * 0.55 - w * 0.12
        svg.rect(dx - dw / 2, top - w * 0.3, dw, w * 0.3, P.ink("stone", 0))
        svg.rect(dx + (0 if lt < 0 else -dw / 2), top - w * 0.3, dw / 2, w * 0.3, P.ink("stone", 2))
        svg.p(path([(dx - dw / 2 - 2, top - w * 0.3), (dx, top - w * 0.62), (dx + dw / 2 + 2, top - w * 0.3)]),
              P.ink("stone", 1))
        svg.p(path([(dx, top - w * 0.62), (dx + (dw / 2 + 2) * (-lt), top - w * 0.3), (dx, top - w * 0.3)]),
              P.ink("stone", 3))
        return lights
    if style == "andean":
        lights += house(svg, P, x, y, w, w * 0.6, roof="gable", wall="wall", roofk="roof", pitch=0.25, wins=1, seed=seed)
        for tx in (x - w * 0.05, x + w * 0.85):
            svg.rect(tx, y - w * 1.05, w * 0.2, w * 1.05, P.ink("wall", 0))
            svg.rect(tx + w * 0.06, y - w * 0.92, w * 0.08, w * 0.12, P.deep("wall"))
            svg.p(path([(tx - 1, y - w * 1.05), (tx + w * 0.1, y - w * 1.22), (tx + w * 0.2 + 1, y - w * 1.05)]),
                  P.ink("wall", 1))
        return lights
    # alpine / british: nave + tower
    lights += house(svg, P, x, y, w, w * 0.4, roof="gable", wall="wall" if style == "alpine" else "stone",
                    roofk="slate", pitch=0.34, wins=2, seed=seed)
    tx = x + w * 0.78
    tw = w * 0.26
    th = w * 1.0
    wall = "wall" if style == "alpine" else "stone"
    svg.rect(tx, y - th, tw, th, P.ink(wall, 0))
    svg.rect(tx + (tw / 2 if lt < 0 else 0), y - th, tw / 2, th, P.ink(wall, 2))
    svg.rect(tx + tw * 0.35, y - th * 0.82, tw * 0.3, max(ACCENT_D, tw * 0.35), P["win"])
    if style == "alpine":
        svg.p(smooth_path([(tx - 1, y - th), (tx - 1, y - th - tw * 0.3), (tx + tw / 2, y - th - tw * 0.75),
                           (tx + tw + 1, y - th - tw * 0.3), (tx + tw + 1, y - th)]), P.ink("slate", 1))
        svg.p(path([(tx + tw / 2 - tw * 0.12, y - th - tw * 0.7), (tx + tw / 2, y - th - tw * 1.6),
                    (tx + tw / 2 + tw * 0.12, y - th - tw * 0.7)]), P.ink("slate", 2))
    else:
        for k in range(3):
            svg.rect(tx + k * tw * 0.4, y - th - tw * 0.2, tw * 0.22, tw * 0.2, P.ink(wall, 1))
    return lights


def pagoda(svg, P, x, y, w, tiers=5):
    """A Japanese/Korean pagoda: stacked curved roofs shrinking upward, a finial."""
    lights = []
    yy = y
    for k in range(tiers):
        ww = w * (1 - k * 0.12)
        hh = w * 0.3
        lights += house(svg, P, x + (w - ww) / 2, yy, ww, hh, roof="curved", pitch=0.4, eave=0.25, side=0.25, wins=0,
                        door=False)
        yy -= hh + w * 0.14
    svg.rect(x + w / 2 - 1.2, yy - w * 0.4, 2.4, w * 0.5, P.ink("slate", 2))
    return lights


def meru(svg, P, x, y, w, tiers=7):
    """A Balinese meru: an odd number of stacked thatch roofs on a stone plinth."""
    svg.rect(x, y - w * 0.3, w, w * 0.3, P.ink("stone", 1))
    yy = y - w * 0.3
    for k in range(tiers):
        ww = w * (1.15 - k * 0.12)
        svg.p(path([(x + w / 2 - ww / 2, yy), (x + w / 2 - ww * 0.3, yy - w * 0.16), (x + w / 2 + ww * 0.3, yy - w * 0.16),
                    (x + w / 2 + ww / 2, yy)]), P.ink("thatch", 2 if k % 2 else 3))
        svg.p(path([(x + w / 2 - ww / 2, yy), (x + w / 2 - ww * 0.3, yy - w * 0.16), (x + w / 2, yy - w * 0.16),
                    (x + w / 2, yy)]), P.ink("thatch", 1))
        yy -= w * 0.2


# ======================================================================== settlements grown on tiers
def settlement(svg, P, culture, tiers, seed, tree_kind=None, lanes=True, landmark=None, fields=None):
    """A village GROWN into the land (STYLE.md 9): lanes and fields first, trees behind each tier, houses in clusters
    of 2-5 on stepped tiers, denser toward the centre, thinning to lone roofs; one scale per tier.
    tiers: list of dict(y=ground y, x0, x1, w=house width (design units, by distance), n=houses, centre=x).
    landmark: callable(svg, P) drawn in its tier order (pass a lambda calling church/gompa/stupa...).
    Returns lit window centres (for night streaks)."""
    g = random.Random(seed)
    lights = []
    for ti, t in enumerate(sorted(tiers, key=lambda t: t["y"])):
        y, x0, x1, w = t["y"], t["x0"], t["x1"], t["w"]
        cx = t.get("centre", (x0 + x1) / 2)
        if fields:
            for k in range(3):
                fx = g.uniform(x0, x1)
                fw = g.uniform(3, 7) * w
                svg.p(path([(fx, y + 1), (fx + fw, y + 1), (fx + fw + w * 0.8, y + w * 0.6), (fx - w * 0.6, y + w * 0.6)]),
                      P.ink(fields, k % 2))
        if lanes:
            # a lane: a short wedge of worn ground in the tier's centre (>= GRAIN thick, tapering ends), never a
            # ruled line across the frame
            lw = max(GRAIN_D, w * 0.35)
            span = (x1 - x0) * g.uniform(0.35, 0.55)
            la, lb = cx - span / 2, cx + span / 2
            svg.p(smooth_path([(la, y + 3), ((la + lb) / 2, y + 1 + g.uniform(-2, 2)), (lb, y + 3),
                               ((la + lb) / 2, y + 2 + lw)]),
                  t.get("lane_ink") or (P.ink("meadow", 0) if not P.night else P.ink("meadow", 2)))
        # clusters
        n = t.get("n", 8)
        cl = []
        left = n
        while left > 0:
            k = min(left, g.randint(2, 5))
            u = g.gauss(0, 0.35)
            ccx = max(x0 + w, min(x1 - w, cx + u * (x1 - x0) / 2))
            cl.append((ccx, k))
            left -= k
        items = []
        for ccx, k in cl:
            for j in range(k):
                items.append(("h", ccx + (j - k / 2) * w * g.uniform(1.05, 1.5), y - g.uniform(0, w * 0.25)))
            if tree_kind:
                for j in range(g.randint(1, 3)):
                    items.append(("t", ccx + g.uniform(-k, k) * w * 0.7, y - w * 0.35))
        # trees behind (drawn first), houses, one tree in front
        for kind, xx, yy in sorted(items, key=lambda it: (it[0] != "t", it[2])):
            if kind == "t":
                tree(svg, P, tree_kind, xx, yy, w * g.uniform(1.4, 2.2), seed=g.randrange(9999))
            else:
                ww = w * g.uniform(0.85, 1.15)
                lights += building(svg, P, culture, xx, yy, ww, seed=g.randrange(9999))
        if tree_kind and t.get("front_tree", True):
            tree(svg, P, tree_kind, g.uniform(x0, x1), y + w * 0.3, w * 2.0, seed=g.randrange(9999))
        if landmark and ti == t.get("landmark_tier", 0):
            lights += landmark(svg, P) or []
    return lights


# ======================================================================== people, animals, props
def person(svg, P, x, y, h, coat=None, pack=True, light=-1):
    """A walker/hiker at poster scale (may be drawn bigger than true): coat, head, legs; >= ACCENT parts."""
    coat = coat or P["hiker"]
    dark = P.deep("rock")
    u = h / 30
    svg.rect(x - 3.5 * u, y - 22 * u, 7 * u, 12 * u, coat)
    if pack:
        svg.rect(x + (2.5 if light > 0 else -6.5) * u, y - 21 * u, 4 * u, 9 * u, dark)
    svg.rect(x - 2.6 * u, y - 10 * u, 2.4 * u, 10 * u, dark)
    svg.rect(x + 0.6 * u, y - 10 * u, 2.4 * u, 10 * u, dark)
    svg.circle(x, y - 25.5 * u, 3.4 * u, dark)


def quadruped(svg, P, x, y, s, ink, kind="yak", facing=1, lit=None):
    """A grazing animal silhouette: yak, cow, horse, sheep, goat/ibex, llama, deer. One silhouette, optional lit back."""
    f = facing
    shapes = {
        "yak": [(-1.0, -0.55), (-0.9, -0.95), (0.2, -1.05), (0.7, -0.9), (0.95, -0.7), (1.15, -0.55), (1.1, -0.35),
                (0.8, -0.4), (0.7, 0), (0.55, 0), (0.5, -0.35), (-0.55, -0.35), (-0.6, 0), (-0.75, 0), (-0.85, -0.4)],
        "cow": [(-1.0, -0.6), (-0.9, -0.9), (0.6, -0.9), (0.8, -1.0), (1.1, -0.8), (1.05, -0.6), (0.7, -0.55), (0.65, 0),
                (0.5, 0), (0.45, -0.4), (-0.6, -0.4), (-0.65, 0), (-0.8, 0), (-0.85, -0.45)],
        "sheep": [(-0.8, -0.4), (-0.75, -0.85), (0.5, -0.9), (0.75, -0.75), (0.95, -0.8), (0.95, -0.55), (0.6, -0.4),
                  (0.55, 0), (0.42, 0), (0.4, -0.35), (-0.5, -0.35), (-0.52, 0), (-0.65, 0)],
        "llama": [(-0.8, -0.5), (-0.75, -0.85), (0.35, -0.85), (0.45, -1.7), (0.6, -1.9), (0.8, -1.75), (0.6, -1.6),
                  (0.6, -0.7), (0.55, 0), (0.42, 0), (0.4, -0.45), (-0.5, -0.45), (-0.55, 0), (-0.68, 0)],
        "goat": [(-0.9, -0.55), (-0.8, -0.85), (0.5, -0.9), (0.7, -1.2), (0.95, -1.25), (0.9, -0.9), (0.7, -0.6),
                 (0.6, 0), (0.48, 0), (0.45, -0.45), (-0.55, -0.45), (-0.6, 0), (-0.72, 0)],
        # c2: an alpine ibex: deep chest, short stout legs (four, the far pair a step in), raised head with a beard
        "ibex": [(-0.95, -0.62), (-0.85, -0.92), (-0.2, -1.0), (0.45, -1.02), (0.62, -1.3), (0.78, -1.42),
                 (1.0, -1.36), (1.02, -1.22), (0.86, -1.12), (0.84, -0.96), (0.78, -0.88), (0.72, -0.62),
                 (0.66, -0.5), (0.64, 0), (0.52, 0), (0.5, -0.4), (0.36, -0.4), (0.34, 0), (0.24, 0), (0.22, -0.44),
                 (-0.5, -0.46), (-0.52, 0), (-0.62, 0), (-0.66, -0.42), (-0.74, -0.42), (-0.76, 0), (-0.86, 0),
                 (-0.9, -0.5)],
        "horse": [(-1.0, -0.6), (-0.9, -1.0), (0.5, -1.0), (0.75, -1.5), (1.05, -1.4), (0.85, -1.05), (0.7, -0.7),
                  (0.65, 0), (0.52, 0), (0.48, -0.5), (-0.6, -0.5), (-0.65, 0), (-0.78, 0), (-0.95, -0.5)],
    }
    # c3: no two animals stamped alike (audit: identical yaks/cows): seeded by position, each body gets its own
    # length/height and some lower their head to graze.
    v = random.Random(int(x * 13.7) * 7919 + int(y * 7.3) + len(kind))
    kx, ky, graze = v.uniform(0.88, 1.14), v.uniform(0.9, 1.1), v.random() < 0.45
    pts = [(x + f * a * s * kx, y + b * s * ky + (0.55 * s * max(0.0, a - 0.55) / 0.6 if graze and a > 0.55 else 0))
           for a, b in shapes.get(kind, shapes["cow"])]
    svg.p(path(pts), ink)
    if lit:
        svg.p(path([(x - f * 0.85 * s, y - 0.9 * s), (x + f * 0.4 * s, y - 0.98 * s), (x + f * 0.4 * s, y - 0.82 * s),
                    (x - f * 0.8 * s, y - 0.78 * s)]), lit)
    if kind == "goat":  # horns
        svg.add(f'<path d="M{x + f * 0.8 * s:.1f},{y - 1.22 * s:.1f} q{-f * 0.4 * s:.1f},{-0.5 * s:.1f} '
                f'{-f * 0.7 * s:.1f},{-0.2 * s:.1f}" stroke="{ink}" stroke-width="{max(2.0, 0.12 * s):.1f}" '
                f'fill="none" stroke-linecap="round"/>')
    if kind == "ibex":  # long knobbed horns sweeping back in one tapering crescent, and a short beard
        hx, hy = x + f * 0.74 * s, y - 1.4 * s
        svg.p(path([(hx, hy), (hx - f * 0.25 * s, hy - 0.55 * s), (hx - f * 0.62 * s, hy - 0.72 * s),
                    (hx - f * 0.98 * s, hy - 0.5 * s), (hx - f * 0.66 * s, hy - 0.6 * s),
                    (hx - f * 0.34 * s, hy - 0.4 * s), (hx + f * 0.14 * s, hy + 0.02 * s)]), ink)
        svg.p(path([(x + f * 0.9 * s, y - 1.14 * s), (x + f * 0.98 * s, y - 0.92 * s), (x + f * 0.84 * s, y - 1.06 * s)]),
              ink)


def birds(svg, P, pts, s=9, name="birds"):
    """A few birds as shallow Ms (>= ACCENT thick), marked as a moving group; never in the title box."""
    with mark(svg, name, "birds"):
        for x, y in pts:
            svg.add(f'<path d="M{x - s:.1f},{y - s * 0.2:.1f} Q{x - s * 0.5:.1f},{y - s * 0.55:.1f} {x:.1f},{y:.1f} '
                    f'Q{x + s * 0.5:.1f},{y - s * 0.55:.1f} {x + s:.1f},{y - s * 0.2:.1f}" stroke="{P["bird"]}" '
                    f'stroke-width="{max(2.4, s * 0.22):.1f}" fill="none" stroke-linecap="round"/>')


def flag(svg, P, x, y, h, colours, name="flag", vertical=True, w=None, pole=None):
    """A clean rectangular flag in flat colours on a pole (no emoji): colours = list of stripe inks, vertical
    stripes (France, Italy) or horizontal (Austria, Armenia). Marked as a flag group (it flutters)."""
    pole = pole or P.deep("wood")
    w = w or h * 0.32
    fh = w * 0.66
    if P.night:  # moonlit: the colours pressed toward the night sky (still readable, never glowing)
        colours = [mix(c, "#1a1e52", 0.62) for c in colours]
    svg.rect(x - 1.5, y - h, 3, h, pole)
    with mark(svg, name, "flags"):
        n = len(colours)
        for k, c in enumerate(colours):
            if vertical:
                svg.rect(x + 1.5 + k * w / n, y - h, w / n + 0.3, fh, c)
            else:
                svg.rect(x + 1.5, y - h + k * fh / n, w, fh / n + 0.3, c)


PRAYER = ("#2a5ac8", "#ffffff", "#d22a2a", "#2a9a4a", "#f0c020")


def prayer_flags(svg, P, a, b, sag=0.12, size=7, name="prayer-flags"):
    """A sagging string of prayer flags between two anchors you draw (pole, cairn, roof), the five colours in order
    (blue white red green yellow); night: muted. Marked (flutter)."""
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    n = max(3, int(L / (size * 1.5)))
    cols = PRAYER if not P.night else ("#24306a", "#6a70a8", "#3a2a5a", "#1e3a4e", "#4a4a5e")
    with mark(svg, name, "flags"):
        svg.add(f'<path d="M{x0:.1f},{y0:.1f} Q{(x0 + x1) / 2:.1f},{(y0 + y1) / 2 + sag * L * 2:.1f} {x1:.1f},{y1:.1f}" '
                f'stroke="{P.deep("wood")}" stroke-width="1.6" fill="none"/>')
        for k in range(1, n):
            t = k / n
            x = (1 - t) ** 2 * x0 + 2 * t * (1 - t) * (x0 + x1) / 2 + t * t * x1
            y = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * ((y0 + y1) / 2 + sag * L * 2) + t * t * y1
            svg.rect(x - size * 0.4, y, size * 0.8, size, cols[k % 5])


def smoke(svg, P, x, y, h=40, seed=0, name="smoke"):
    """A chimney/fire smoke plume as 3-4 rising soft lobes (flat inks, no blur), marked."""
    g = random.Random(seed)
    with mark(svg, name, "smoke"):
        for k in range(4):
            r = 3 + k * 2.6
            svg.circle(x + k * g.uniform(3, 7), y - k * h / 4 - r, r, P["smoke"], f'fill-opacity="{0.75 - k * 0.15:.2f}"')


def train(svg, P, x, y, cars=3, carw=46, h=16, body=None, name="train", night=None):
    """A rack/railway train: cars with a lit roof line and a row of warm window dashes, marked (it moves)."""
    auto = body is None
    body = body or "#b82a2a"
    if P.night and auto:  # moonlit default body; a scene passing its own body chooses its own night ink
        body = mix(body, "#1a1e52", 0.62)
    lights = []
    with mark(svg, name, "trains"):
        for k in range(cars):
            cx = x + k * (carw + 3)
            svg.rect(cx, y - h, carw, h, body)
            svg.rect(cx, y - h, carw, max(2.4, h * 0.16), mix(body, "#ffffff", 0.35))
            svg.rect(cx, y - 2.5, carw, 2.5, P.deep("rock"))
            for j in range(4):
                wx = cx + 5 + j * (carw - 10) / 4
                svg.rect(wx, y - h * 0.7, (carw - 10) / 4 - 3, h * 0.32, P["win"] if P.night else mix(body, "#ffffff", 0.7))
                lights.append((wx, y - h * 0.55))
    return lights


def boat(svg, P, x, y, w, hull=None, sail=None, name="boat"):
    """A boat on the water: dark hull with a shadow row, optional sail (lit/shade halves), marked (it bobs)."""
    hull = hull or P.deep("wood")
    if P.night and sail:
        sail = mix(sail, "#1a1e52", 0.55)
    with mark(svg, name, "boats"):
        svg.p(path([(x - w / 2, y - w * 0.12), (x + w / 2, y - w * 0.12), (x + w * 0.38, y), (x - w * 0.4, y)]), hull)
        svg.rect(x - w * 0.42, y, w * 0.84, max(2.0, w * 0.04), P.ink("water", 3))
        if sail:
            svg.p(path([(x, y - w * 0.12), (x, y - w * 0.9), (x + w * 0.38, y - w * 0.14)]), sail)
            svg.p(path([(x, y - w * 0.12), (x, y - w * 0.8), (x - w * 0.28, y - w * 0.14)]), mix(sail, "#000000", 0.18))


def lamp(svg, P, x, y, r=3.2, glow=True, name=None):
    """A street/hut lamp: a warm dot with a small stepped glow (two crisp rings). Night only; collect (x, y) for
    streaks."""
    if glow:
        globals()["glow"](svg, x, y, r * 3.4, P["glow"], 0.32, steps=2)
    svg.circle(x, y, r, P["lamp"])


def headlamps(svg, P, pts, name="headlamps"):
    """Climbers' headlamps on the route at night (where the real climb starts in the dark), marked (they blink)."""
    with mark(svg, name, "lights"):
        for x, y in pts:
            glow(svg, x, y, 6.5, P["lamp"], 0.36, steps=2)
            svg.circle(x, y, 2.2, P["lamp"])


def far_town(svg, P, x0, x1, y, h, seed, ramp="wall", roofk="roof", name=None):
    """A far town as ONE roof-cluster mass (far band: silhouettes only, STYLE.md 6): a lit/shade wall strip with
    a ragged roofline of gables and a few taller blocks, no windows by day; at night a scatter of warm dots
    (60-80 % lit). Returns lit points for streaks."""
    g = random.Random(seed)
    lt = _side(P)
    pts = [(x0, y)]
    x = x0
    while x < x1:
        w = g.uniform(1.6, 3.2) * GRAIN_D
        hh = h * g.uniform(0.6, 1.0) * (1.6 if g.random() < 0.12 else 1.0)
        pts += [(x, y - hh * 0.7), (x + w / 2, y - hh), (x + w, y - hh * 0.7)]
        x += w * g.uniform(0.8, 1.1)
    pts += [(x1, y)]
    svg.p(path(pts), P.ink(ramp, 1))
    # the roof planes on the sun side as one ragged lit band along the top
    roof = [(px, py + (h * 0.18 if k % 3 != 2 else 0)) for k, (px, py) in enumerate(pts[1:-1])]
    svg.p(path(pts[1:-1] + roof[::-1]), P.ink(roofk, 0 if lt < 0 else 1))
    lights = []
    if P.night:
        with mark(svg, name or f"town-lights-{seed}", "lights"):
            for _ in range(int((x1 - x0) / (GRAIN_D * 1.4))):
                if g.random() < WINDOW_LIT_SHARE:
                    lx, ly = g.uniform(x0 + 4, x1 - 4), y - g.uniform(0.15, 0.55) * h
                    svg.rect(lx, ly, ACCENT_D, ACCENT_D, P["win"])
                    lights.append((lx, ly))
    return lights


def sea(svg, P, y0, H=None, seed=1, whitecaps=14, name="sea"):
    """An open, windy bay (no mirror): value bands from a dark horizon to a lighter shore as a smooth gradient,
    whitecaps as short lens dashes (marked: they roll), a foam line of shapes at the shore is the scene's own."""
    H = H or svg.h
    svg.rect(-10, y0, svg.w + 20, H - y0 + 10, svg.vgrad([(0, P.ink("water", 2)), (1, P.ink("water", 0))], y0, H))
    g = random.Random(seed)
    with mark(svg, name + "-caps", "water"):
        for _ in range(whitecaps):
            t = g.random() ** 0.8
            y = y0 + 6 + (H - y0 - 12) * t
            ln = (6 + 26 * t) * g.uniform(0.6, 1.3)
            x = g.uniform(0, svg.w)
            th = 1.4 + 2.2 * t
            svg.p(f"M{x - ln / 2:.1f},{y:.1f} Q{x:.1f},{y - th:.1f} {x + ln / 2:.1f},{y:.1f} "
                  f"Q{x:.1f},{y + th * 0.4:.1f} {x - ln / 2:.1f},{y:.1f} Z", P.ink("cloud", 0))


def cable_car(svg, P, a, b, cabins=(0.35,), sag=0.06, cabin=10, body=None, name="cable-car"):
    """A cable car or rack/funicular line: one cable (>= 2 px) between two stations you draw, cabins hanging from it
    (marked: they move). Night: lit cabin windows."""
    (x0, y0), (x1, y1) = a, b
    L = math.hypot(x1 - x0, y1 - y0)
    mxp, myp = (x0 + x1) / 2, (y0 + y1) / 2 + sag * L
    svg.add(f'<path d="M{x0:.1f},{y0:.1f} Q{mxp:.1f},{myp:.1f} {x1:.1f},{y1:.1f}" stroke="{P.deep("rock")}" '
            f'stroke-width="{max(2.0, ACCENT_D):.1f}" fill="none"/>')
    body = body or "#d22a2a"
    with mark(svg, name, "trains"):
        for t in cabins:
            x = (1 - t) ** 2 * x0 + 2 * t * (1 - t) * mxp + t * t * x1
            y = (1 - t) ** 2 * y0 + 2 * t * (1 - t) * myp + t * t * y1
            svg.rect(x - 1, y, 2.4, cabin * 0.5, P.deep("rock"))
            svg.rect(x - cabin * 0.6, y + cabin * 0.5, cabin * 1.2, cabin, body if not P.night else mix(body, "#1a1e52", 0.6))
            svg.rect(x - cabin * 0.45, y + cabin * 0.65, cabin * 0.9, cabin * 0.35,
                     P["win"] if P.night else mix(body, "#ffffff", 0.65))


# ======================================================================== render
def ridge_fn(ridge, ymap=lambda y: y, step=4.0):
    """A data ridge (samples every `step` design units) as a function x -> y, linearly interpolated. Never sample
    a ridge with a rounded index: the staircase differs between polylines started at different x and the layer
    under it peeks through as a dotted rim (Mont Blanc, 2026-12-28)."""
    n = len(ridge) - 1

    def f(x):
        u = min(float(n), max(0.0, x / step))
        i = min(n - 1, int(u))
        t = u - i
        return ymap(ridge[i] * (1 - t) + ridge[i + 1] * t)
    return f


def render_set(build, peak, hours=("noon", "night"), wall_mode=None, frame=None, out=None, layers=False,
               scratch="/Users/fmava/.hermes/cache/scratch/G-svg"):
    """Render a scene to STYLE.md's outputs: for each hour <peak>-hHH.MM-app.png (1280x820) and
    <peak>-hHH.MM-app@2x.png (2560x1640, always), plus wallpaper/<peak>.png (2560x1600) in `wall_mode`.
    `layers=True` also writes the static SVG and one SVG per marked group into <out>/layers/<peak>/."""
    import time
    out = out or OUT
    hh = {"noon": "12.00", "night": "21.00", "dawn": "06.00", "dusk": "18.00"}
    os.makedirs(scratch, exist_ok=True)
    jobs = []
    for m in hours:
        jobs.append((m, APP, f"{out}/{peak}-h{hh[m]}-app.png"))
        jobs.append((m, (APP[0], APP[1], 2560, 1640), f"{out}/{peak}-h{hh[m]}-app@2x.png"))
    if wall_mode:
        jobs.append((wall_mode, WALL, f"{out}/wallpaper/{peak}.png"))
    done = []
    cache = {}
    for mode, (vw, vh, ow, oh), dst in jobs:
        t = time.time()
        key = (mode, vw, vh)
        if key not in cache:
            cache[key] = build(mode, vw, vh)
        svg = cache[key]
        with open(f"{scratch}/{peak}-{mode}-{vw}x{vh}.svg", "w") as f:
            f.write(svg)
        rasterise(svg, vw, vh, ow, oh, dst, frame)
        if layers and ow == 1280:
            static, ls = split_layers(svg)
            d = f"{out}/layers/{peak}/{mode}"
            os.makedirs(d, exist_ok=True)
            with open(f"{d}/static.svg", "w") as f:
                f.write(static)
            for name, (group, txt) in ls.items():
                with open(f"{d}/{group}--{name}.svg", "w") as f:
                    f.write(txt)
        done.append(dst)
        print(f"{dst}  {time.time() - t:.1f}s")
    return done


# ======================================================================== c3 library helpers (audit-c2 patterns)
def _unequal(g, total, n, lo=0.45, hi=2.3):
    """n widths summing to `total`, no two neighbours within 20 % of each other (never equal parallel strips)."""
    ws = []
    for i in range(n):
        for _ in range(12):
            w = g.uniform(lo, hi)
            if not ws or not (0.8 < w / ws[-1] < 1.25):
                break
        ws.append(w)
    k = total / sum(ws)
    return [w * k for w in ws]


def cliff_face(svg, top, x0, x1, foot, lit, shade, seed, light=-1, deep=None, n=None, dip=0.16, beds=2,
               notch=18, step=6):
    """A rock wall / crag / pillar group cut into a FEW big facets of UNEQUAL width (STYLE.md 10 rock): facet
    boundaries lean diagonally (never vertical rules), shade facets alternate irregularly, each facet's top is
    broken (a notch step below the skyline), and diagonal bedding ledges (`dip` rise per unit x, all beds of one
    face share it) cross 1-`beds` facets each. `top(x)` = skyline, `foot` = y or callable (hidden by the next
    nearer layer). Returns the outline polygon. Replaces combs of equal parallel strips ("organ pipes")."""
    g = random.Random(seed)
    ft = foot if callable(foot) else (lambda x, _f=foot: _f)
    deep = deep or mix(shade, "#000000", 0.22)
    span = x1 - x0
    n = n or max(3, min(7, int(span / 150) + 2))
    xs = [x0]
    for w in _unequal(g, span, n):
        xs.append(xs[-1] + w)
    outline = [(x, top(x)) for x in _frange(x0, x1, step)] + [(x1, top(x1)), (x1, ft(x1))] + \
              [(x, ft(x)) for x in _frange(x1, x0, -step)] + [(x0, ft(x0))]
    svg.p(path(outline), lit)
    cid = svg.clip(path(outline))
    svg.add(f'<g clip-path="url(#{cid})">')
    # boundaries: diagonal, each its own lean, leaning away from the light more often than not
    base_lean = g.uniform(0.08, 0.2) * (-light)
    leans = [base_lean + g.uniform(-0.07, 0.07) for _ in xs]   # one shared lean per wall: facets never cross
    shaded = []
    for i in range(n):
        if i == 0:
            s_ = g.random() < 0.5
        else:
            s_ = (not shaded[-1]) if g.random() < 0.72 else shaded[-1]
        shaded.append(s_)
    for i in range(n):
        if not shaded[i]:
            continue
        a, b = xs[i], xs[i + 1]
        la, lb = leans[i], leans[i + 1]
        h = max(ft(a) - top(a), ft(b) - top(b), 40)
        nd = g.uniform(0.25, 1.0) * notch
        # broken top: the facet begins a stepped notch under the skyline on the lit side
        tp = [(a, top(a) + nd), (a + (b - a) * g.uniform(0.2, 0.45), top(a + (b - a) * 0.3) + nd * 0.35)]
        tp += [(x, top(x)) for x in _frange(a + (b - a) * 0.5, b, step)] + [(b, top(b))]
        bot = [(b + lb * h, ft(b) + 4), (a + la * h, ft(a) + 4)]
        svg.p(path(tp + bot), shade)
    # bedding ledges: diagonal, uneven depth, length 1-`beds` facets, tapering at both ends, deep ink
    for k in range(g.randint(2, 4)):
        i = g.randrange(n)
        j = min(n, i + g.randint(1, beds))
        a, b = xs[i] + g.uniform(0, 20), xs[j] - g.uniform(0, 20)
        if b - a < 40:
            continue
        d0 = g.uniform(0.18, 0.75) * max(30, ft((a + b) / 2) - top((a + b) / 2))
        th = g.uniform(GRAIN_D, GRAIN_D * 1.7)
        up = [(x, top(a) + d0 + dip * (x - a) * -light) for x in _frange(a, b, 8)] + [(b, top(a) + d0 + dip * (b - a) * -light)]
        lo = [(x, y + th * math.sin(math.pi * (x - a) / (b - a)) ** 0.5) for x, y in up[::-1]]
        svg.p(path(up + lo), deep)
    svg.add("</g>")
    return outline


def _frange(a, b, st):
    out, x = [], a
    if st > 0:
        while x < b:
            out.append(x)
            x += st
    else:
        while x > b:
            out.append(x)
            x += st
    return out


def snow_edge(svg, top, x0, x1, depth, ink, seed, lobe=(70, 160), amp=(0.10, 0.22), step=4, maxamp=26):
    """A CALM snow mantle (STYLE.md 10 snow): lower edge made of broad cosine lobes ((1-cos)/2, smooth joins, depth
    <= 0.22 of the lobe width and <= `maxamp`), never pointed teeth, icicles or drips. `top(x)` skyline,
    `depth(x)` mantle depth. Returns the polygon (use as a clip for snow shading)."""
    g = random.Random(seed)
    lobes, x = [], float(x0) - g.uniform(0, 40)
    while x < x1:
        w = g.uniform(*lobe)
        lobes.append((x, w, min(maxamp, w * g.uniform(*amp))))
        x += w
    def edge(xx):
        for a, w, am in lobes:
            if a <= xx < a + w:
                return top(xx) + depth(xx) + am * (1 - math.cos(2 * math.pi * (xx - a) / w)) / 2
        return top(xx) + depth(xx)
    xs = _frange(x0, x1, step) + [x1]
    poly = [(xx, top(xx) - 1) for xx in xs] + [(xx, edge(xx)) for xx in xs[::-1]]
    svg.p(path(poly), ink)   # sampled every `step`: already smooth; Catmull-Rom would overshoot at the ends
    return poly


def moon_glitter(svg, P, cx, wy, y1, seed, n=16, spread=60, name="moon-glints", colour=None):
    """Moonlight on water as SPARSE THIN GLINTS (STYLE.md 9): `n` short flat dashes scattered in a narrow cone under
    the moon (`spread` = half width at the near edge), thin (accent height), shorter and fewer far, many gaps; no
    column body, no tapering shape, no ladder of bars. Marked as glints (they twinkle)."""
    g = random.Random(seed)
    col = colour or P.get("glint", P["moon"])
    with mark(svg, name, "glints"):
        for _ in range(n):
            t = g.random() ** 0.8
            y = wy + 4 + (y1 - wy - 8) * t
            hw = 8 + spread * t
            x = cx + g.uniform(-1, 1) * hw * (0.4 + 0.6 * g.random())
            ln = max(GRAIN_D, (6 + 26 * t) * g.uniform(0.5, 1.2))
            th = ACCENT_D * (0.8 + 0.4 * t)
            svg.p(f"M{x - ln / 2:.1f},{y:.1f} L{x + ln / 2:.1f},{y:.1f} L{x + ln / 2 - 1.5:.1f},{y + th:.1f} "
                  f"L{x - ln / 2 + 1.5:.1f},{y + th:.1f} Z", col, f'fill-opacity="{0.5 + 0.45 * g.random():.2f}"')


def vary(seed, size=(0.85, 1.15), lean=(-0.14, 0.14), lobes=(3, 6)):
    """Seeded variation for any kit item (STYLE.md 12: no stamps): {'k': size factor, 'lean': x shear per unit
    height, 'lobes': count, 'g': the rng}. Use one seed per item (index + scene seed)."""
    g = random.Random(seed * 2654435761 % 4294967296)
    return {"k": g.uniform(*size), "lean": g.uniform(*lean), "lobes": g.randint(*lobes), "g": g}


def tussock(svg, x, y, h, lit, shade, seed, light=-1, culture=None):
    """A grass tussock that is never a stamp: a low shade mound plus 3-6 blade lobes of unequal height, width and
    angle, the whole clump leaning by its own seed; lit blades on the sun side. `culture` picks the grass habit:
    'puna' (ichu: tall thin fan), 'alpine' (low round), 'tropic' (broad leaves), 'heath' (dense low hummock)."""
    v = vary(seed)
    g, h = v["g"], h * v["k"]
    habit = {"puna": (1.25, 0.16, 0.55), "alpine": (0.75, 0.24, 0.35), "tropic": (1.0, 0.32, 0.45),
             "heath": (0.6, 0.3, 0.25)}.get(culture, (1.0, 0.22, 0.45))
    hk, wk, fan = habit
    h *= hk
    base_w = h * g.uniform(0.7, 1.05)
    svg.p(smooth_path([(x - base_w / 2, y + 1), (x - base_w * 0.35, y - h * 0.22), (x + base_w * 0.3, y - h * 0.26),
                       (x + base_w / 2, y + 1)]), shade)
    n = v["lobes"]
    for i in range(n):
        u = (i + g.uniform(0.2, 0.8)) / n - 0.5
        ang = u * 2 * fan + v["lean"] + g.uniform(-0.08, 0.08)
        bh = h * g.uniform(0.55, 1.0) * (1 - abs(u) * 0.5)
        bw = max(GRAIN_D * 0.9, h * wk * g.uniform(0.7, 1.2))
        bx = x + u * base_w * 0.7
        tx, ty = bx + math.sin(ang) * bh, y - math.cos(ang) * bh
        ink = lit if (u * -light) > -0.05 and g.random() < 0.8 else shade
        svg.p(path([(bx - bw / 2, y - h * 0.1), (tx - bw * 0.12, ty + bw * 0.2), (tx, ty), (bx + bw / 2, y - h * 0.1)]),
              ink)
