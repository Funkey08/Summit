"""Named, hue-shifted ink ramps per material and time of day (STYLE.md sec. 2).

A ramp is a list of RGB tuples DARK -> LIGHT (terrain.py's `pal` order: shadow, mid, lit). Lights lean warm
(toward yellow), shadows lean cool (toward blue) and a little more saturated; never a value-only ramp.

    from tlib import palettes as P
    P.ramp("#8a7a6c", 3)            # a 3-step ramp around a mid colour
    P.RAMPS["noon"]["rock_gneiss"]  # a named house ramp
    P.style_pal("noon", snow="snow", rock="rock_gneiss", forest="forest_spruce", grass="meadow_alpine")
    P.inks("night", "settle_alpine") # a building ink set for one culture and time of day
"""
import colorsys

TODS = ("noon", "dawn", "dusk", "night")


def hexrgb(h):
    if isinstance(h, (tuple, list)):
        return tuple(int(v) for v in h)
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def tohex(c):
    return "#%02x%02x%02x" % tuple(int(v) for v in c)


def _shift(c, dl, dh_warm, ds):
    r, g, b = [v / 255.0 for v in c]
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    # hue toward yellow (0.14) when lightening, toward blue (0.62) when darkening
    target = 0.14 if dl > 0 else 0.62
    d = ((target - h + 0.5) % 1.0) - 0.5
    h = (h + d * dh_warm) % 1.0
    l = min(0.97, max(0.03, l + dl))
    s = min(1.0, max(0.0, s + ds))
    r, g, b = colorsys.hls_to_rgb(h, l, s)
    return (int(round(r * 255)), int(round(g * 255)), int(round(b * 255)))


BIN = 12          # check.py counts inks in 12-level RGB bins; ramp() snaps each ink to its bin centre (c3)


def snap(c, b=BIN):
    """An ink moved to the centre of its check.py bin (12 k + 6): neighbouring inks and their anti-aliased edges
    then fall in the same few bins, so fewer off-ink pixels are counted."""
    return tuple(int(min(255, (int(v) // b) * b + b // 2)) for v in c)


def ramp(mid, n=3, step=0.13, hue=0.10, sat=0.04, snapped=True):
    """n inks dark -> light around `mid` (hex or rgb): each step `step` in HLS lightness, hue pulled `hue` of the
    way to blue (darker) / yellow (lighter), darker steps `sat` more saturated. snapped=True (default since c3)
    moves every ink to its check.py bin centre (<= 6 levels per channel)."""
    c = hexrgb(mid)
    k = (n - 1) / 2.0
    out = []
    for i in range(n):
        o = i - k
        if o == 0:
            out.append(c)
        else:
            out.append(_shift(c, o * step, abs(o) * hue, -o * sat))
    return [snap(v) for v in out] if snapped else out


# ---- night variety (c3): one designed night per place, still inside STYLE.md sec. 9 (indigo house night, moon
# right of x 640, moonlit snow brightest). night_look(peak) gives a deterministic moon position / phase and a
# small sky/land tint so 25 nights stop being one copy; pass its values into terrain.moonlit / sky.moon.
NIGHT_TINTS = dict(
    indigo=(40, 40, 92), teal=(28, 58, 86), violet=(58, 40, 96), slate=(44, 52, 78), plum=(64, 36, 80),
)


def night_look(peak, tint=None, phase=None):
    """{'moon_xy': (x 0.62-0.90, y 0.10-0.22), 'phase': 'full'|'gibbous'|'half'|'crescent', 'tint': rgb,
    'tint_name': str, 'tint_amt': 0.06-0.12}; deterministic per peak id; tint/phase may be forced."""
    import zlib
    h = zlib.crc32(peak.encode())
    names = sorted(NIGHT_TINTS)
    tname = tint or names[h % len(names)]
    phases = ["full", "gibbous", "half", "crescent"]
    return dict(moon_xy=(0.62 + 0.28 * ((h >> 4) % 100) / 99, 0.10 + 0.12 * ((h >> 11) % 100) / 99),
                phase=phase or phases[(h >> 17) % 4], tint=NIGHT_TINTS[tname], tint_name=tname,
                tint_amt=0.06 + 0.06 * ((h >> 21) % 100) / 99)


def tint_style(style, look):
    """Shift a night style's sky / haze / land ramps a small step toward the place's night tint (keeps values)."""
    t, a = look["tint"], look["tint_amt"]
    out = dict(style)
    for k in ("sky", "sky_grad"):
        if k in out and out[k]:
            out[k] = [mix(c, t, a) for c in out[k]]
    if "haze" in out:
        out["haze"] = mix(out["haze"], t, a)
    if "pal" in out:
        out["pal"] = {m: [mix(c, t, a * 0.6) for c in r] for m, r in out["pal"].items()}
    out["moon_xy"] = look["moon_xy"]
    return out


def mix(c, d, t):
    return tuple(int(round(c[i] * (1 - t) + d[i] * t)) for i in range(3))


# ---- the house ramps. Mid colours per time of day; ramps built by ramp(). Scene files override by name.
_MID = {
    "noon": dict(
        snow=("#e2eaf4", 0.10, 0.05), ice=("#cfe2ee", 0.10, 0.05),
        rock_gneiss=("#8a766a", 0.13, 0.10), rock_granite=("#9a948a", 0.13, 0.08),
        rock_volcanic=("#6e5a56", 0.12, 0.10), rock_sandstone=("#b08a66", 0.12, 0.10),
        rock_limestone=("#b4ae9e", 0.12, 0.08),
        forest_spruce=("#2e5a44", 0.09, 0.12), forest_larch=("#4f7a46", 0.10, 0.12),
        forest_pine=("#3a5e3e", 0.09, 0.12), forest_broadleaf=("#4a7a3c", 0.10, 0.12),
        forest_cedar=("#2f5446", 0.09, 0.12), forest_tropical=("#2f6a3a", 0.10, 0.12),
        forest_acacia=("#7a8a4a", 0.10, 0.12), forest_cherry=("#f0b4c4", 0.08, 0.06),
        forest_maple=("#c4502e", 0.10, 0.10), forest_fynbos=("#7a8458", 0.10, 0.10),
        meadow_alpine=("#78a448", 0.11, 0.10), meadow_dry=("#b4a464", 0.11, 0.10),
        moor=("#8a8458", 0.10, 0.10), paddy=("#86b050", 0.10, 0.10),
        water_lake=("#3a8aa0", 0.11, 0.08), water_sea=("#2e6e9a", 0.11, 0.08),
        cloud=("#e8ecf0", 0.08, 0.06), lane=("#c8b48c", 0.08, 0.06), field_gold=("#d0b860", 0.09, 0.08),
    ),
    "dawn": dict(
        snow=("#f2c8c0", 0.10, 0.05), ice=("#e0c4cc", 0.10, 0.05),
        rock_gneiss=("#9a6a6a", 0.13, 0.10), rock_granite=("#a08088", 0.13, 0.08),
        rock_volcanic=("#7a5260", 0.12, 0.10), rock_sandstone=("#c07a62", 0.12, 0.10),
        rock_limestone=("#bc9a9a", 0.12, 0.08),
        forest_spruce=("#34504e", 0.09, 0.12), forest_larch=("#506650", 0.10, 0.12),
        forest_pine=("#3a5048", 0.09, 0.12), forest_broadleaf=("#4c6248", 0.10, 0.12),
        forest_cedar=("#324a4c", 0.09, 0.12), forest_tropical=("#345a4a", 0.10, 0.12),
        forest_acacia=("#7a7458", 0.10, 0.12), forest_cherry=("#e8a8bc", 0.08, 0.06),
        forest_maple=("#b4483e", 0.10, 0.10), forest_fynbos=("#76705e", 0.10, 0.10),
        meadow_alpine=("#6c8458", 0.11, 0.10), meadow_dry=("#a88a6c", 0.11, 0.10),
        moor=("#7c7062", 0.10, 0.10), paddy=("#78905c", 0.10, 0.10),
        water_lake=("#5a6e9a", 0.11, 0.08), water_sea=("#4a5e92", 0.11, 0.08),
        cloud=("#f4d4cc", 0.08, 0.06), lane=("#c4a090", 0.08, 0.06), field_gold=("#c89a6c", 0.09, 0.08),
    ),
}
# dusk = dawn warmed toward orange, night = the moonlit indigo house night (terrain.moonlit_indigo values)
_MID["dusk"] = {k: (tohex(mix(hexrgb(v[0]), (236, 150, 96), 0.10)), v[1], v[2]) for k, v in _MID["dawn"].items()}
_NIGHT_MID = dict(
    snow=("#b8bcec", 0.16, 0.04), ice=("#a4aadc", 0.14, 0.04),
    rock_gneiss=("#2e2e60", 0.06, 0.06), rock_granite=("#34346a", 0.06, 0.06),
    rock_volcanic=("#2c2858", 0.06, 0.06), rock_sandstone=("#3c3264", 0.06, 0.06),
    rock_limestone=("#3a3a70", 0.06, 0.06),
    forest_spruce=("#141a40", 0.035, 0.04), forest_larch=("#161e44", 0.035, 0.04),
    forest_pine=("#141a40", 0.035, 0.04), forest_broadleaf=("#181e44", 0.035, 0.04),
    forest_cedar=("#121a3e", 0.035, 0.04), forest_tropical=("#121c40", 0.035, 0.04),
    forest_acacia=("#1e2048", 0.035, 0.04), forest_cherry=("#5a5a96", 0.06, 0.04),
    forest_maple=("#3a2450", 0.05, 0.04), forest_fynbos=("#1e2248", 0.035, 0.04),
    meadow_alpine=("#1e2a50", 0.04, 0.04), meadow_dry=("#262a54", 0.04, 0.04),
    moor=("#22264e", 0.04, 0.04), paddy=("#1e2a52", 0.04, 0.04),
    water_lake=("#1c1e52", 0.05, 0.04), water_sea=("#1a1c50", 0.05, 0.04),
    cloud=("#8688c8", 0.10, 0.04), lane=("#3a3a6a", 0.05, 0.04), field_gold=("#34345e", 0.05, 0.04),
)
_MID["night"] = _NIGHT_MID

RAMPS = {tod: {name: ramp(m, 3, step=s, hue=h) for name, (m, s, h) in mats.items()} for tod, mats in _MID.items()}

# accents (single inks, protected): never used for land
ACCENT = dict(
    window_lit=(255, 210, 132), window_warm=(255, 186, 104), lamp=(255, 228, 170), headlamp=(255, 246, 214),
    glint=(255, 252, 236), star=(252, 248, 228), moon=(252, 246, 222), hiker=(255, 107, 61),
    flag=[(46, 92, 170), (246, 244, 236), (200, 48, 44), (52, 140, 80), (240, 196, 40)],   # blue white red green yellow
)


def style_pal(tod, **mats):
    """terrain.py `pal` dict from named ramps: style_pal('noon', snow='snow', rock='rock_gneiss', ...)."""
    return {k: list(RAMPS[tod][v]) for k, v in mats.items()}


# ---- building inks per culture. Every entry is a dict of named inks per time of day; the kit picks the lit or
# shade plane from the scene's sun side. Night windows come from ACCENT. Colours from references/_culture/notes.md.
def _b(wall, roof, trim, wood=None, opening="#2a2630", accent=None):
    return dict(wall=ramp(wall, 3, 0.12, 0.08), roof=ramp(roof, 3, 0.10, 0.10), trim=hexrgb(trim),
                wood=ramp(wood or trim, 3, 0.10, 0.10), opening=hexrgb(opening),
                accent=hexrgb(accent) if accent else hexrgb(trim))


CULTURE_INKS_NOON = dict(
    japanese=_b("#ece4d4", "#4a4c58", "#3a3030", wood="#5a4234", accent="#c8402c"),
    alpine=_b("#ece6d8", "#6e6c74", "#5a3424", wood="#7a4428", accent="#c8402c"),
    nepali=_b("#eeeae0", "#4c6a8a", "#6a2a26", wood="#6a4430", accent="#d4a028"),
    east_african=_b("#b0805a", "#a08a5a", "#5a3a26", wood="#6a4a30", accent="#c03a2a"),
    andean=_b("#c49a72", "#b05a3a", "#4a3226", wood="#5e4030", accent="#2c6aa8"),
    north_american=_b("#d4c8b0", "#5a4a40", "#3e3a36", wood="#8a5a3a", accent="#b03a2e"),
    british=_b("#9a948a", "#4e5058", "#3a3632", wood="#5a4a3a", accent="#2a4a6a"),
    hawaiian=_b("#e8e0cc", "#6a7a5a", "#3a3a30", wood="#7a5a3a", accent="#c84a3a"),
    mediterranean=_b("#f2eee4", "#b4643e", "#3a3a40", wood="#6a4a34", accent="#2a6ab0"),
    malay=_b("#a07a52", "#6a5a44", "#3e2e22", wood="#7a5432", accent="#c8a030"),
    korean=_b("#ece6d8", "#3e4248", "#6a2e28", wood="#7a4e34", accent="#2c7a6a"),
    middle_eastern=_b("#d8c4a0", "#c0aa84", "#5a4a3a", wood="#6a5038", accent="#2e7aa0"),
    caucasus=_b("#c8b49a", "#8a5a44", "#4a3a30", wood="#6a4a34", accent="#a83a30"),
    # Inca: Machu Picchu granite (warm grey) and golden ichu thatch, dark doorways
    inca=_b("#a49e92", "#b8954e", "#3a3430", wood="#6a5232", opening="#2a2624", accent="#c8a030"),
    # c3 cultures (references/_culture/notes.md)
    balinese=_b("#c8b49a", "#2e2a2a", "#3a2a22", wood="#6a4430", opening="#2a2220", accent="#d4a030"),  # paras + ijuk
    mexican=_b("#e8c88a", "#c87850", "#4a3428", wood="#6a4430", opening="#2e2a30", accent="#2c7a9a"),   # ochre adobe
    moroccan=_b("#c88a5e", "#b47a52", "#4a2e22", wood="#5a3a28", opening="#2a201c", accent="#2a7a6a"),  # Atlas pise
    andean_ecuador=_b("#f0ece0", "#b0583a", "#3a3a40", wood="#6a4a34", opening="#2a2c34", accent="#2c6aa8"),
    nz_farm=_b("#ece6d6", "#a8443a", "#3e3e3a", wood="#e4dccc", opening="#2c3034", accent="#2e6a4a"),   # villa, red iron
    chilean_mapuche=_b("#b08a64", "#6a5a50", "#3e2e24", wood="#8a6440", opening="#2a2420", accent="#2a4a8a"),
    alpine_french=_b("#d8d0c0", "#5a5c66", "#4a3024", wood="#7a5034", opening="#2a2628", accent="#2a4a8a"),
    canadian_rockies=_b("#9a7a58", "#4a4440", "#3a2e26", wood="#8a6038", opening="#2a2624", accent="#b03a2e"),
)
CULTURE_INKS_NOON["maori_nz"] = CULTURE_INKS_NOON["nz_farm"]


def culture_inks(culture, tod):
    """Building inks of one culture at one time of day (dawn/dusk warmed, night moonlit indigo)."""
    base = CULTURE_INKS_NOON[culture]
    if tod == "noon":
        return base
    if tod in ("dawn", "dusk"):
        tint, amt = ((246, 170, 150), 0.22) if tod == "dawn" else ((236, 140, 90), 0.24)
        f = lambda c: mix(c, tint, amt)  # noqa: E731
    else:
        # night: every plane moves down the value scale toward the indigo night, lit wall stays readable
        f = lambda c: mix((int(c[0] * 0.30), int(c[1] * 0.30), int(c[2] * 0.42) + 18), (40, 40, 92), 0.35)  # noqa: E731
    out = {}
    for k, v in base.items():
        out[k] = [f(c) for c in v] if isinstance(v, list) else f(v)
    return out


def table_md():
    """STYLE.md helper: markdown table of every house ramp per time of day."""
    lines = ["| ramp | " + " | ".join(TODS) + " |", "|---|" + "---|" * len(TODS)]
    for name in RAMPS["noon"]:
        lines.append(f"| {name} | " + " | ".join(" ".join(tohex(c) for c in RAMPS[t][name]) for t in TODS) + " |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(table_md())
