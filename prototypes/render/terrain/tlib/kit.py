"""Building kit (STYLE.md sec. 7): buildings drawn in the terrain style's own planes and inks.

Every building is built from flat planes like the land around it: a LIT face and a SHADE face chosen from the
scene's sun side, roof planes in two values of the roof ramp, an eave that overhangs, real openings (doors,
windows) only where they reach the grain (>= 2 app px), and a dark foot line that seats it on the ground.
No outlines. One function, `house()`, takes a culture preset; landmarks have their own functions.

Coordinates: x, base in canvas px (feet at `base`), w = total width in canvas px (front + side face).
`sun` = 'left' or 'right' (the side the light comes from in the frame). `inks` = palettes.culture_inks(c, tod).
At night pass night=True: windows light up with probability `lit` (0.6-0.8), lit window rects are returned so
the caller can add glows/streaks.
"""
import numpy as np
from PIL import ImageDraw

from . import grain

# culture presets: roof form, roof pitch (rise / half front width), wall height / width, storeys, timber upper,
# front-face share of the width, eave (fraction of w), window pattern, extras
CULTURES = dict(
    japanese=dict(roof="irimoya", pitch=0.75, wall_h=0.42, storeys=1, timber=False, front=0.42, eave=0.10,
                  win="slats", extras=("upswept",)),
    korean=dict(roof="giwa", pitch=0.70, wall_h=0.42, storeys=1, timber=False, front=0.40, eave=0.12,
                win="lattice", extras=("upswept", "pale_ridge")),
    alpine=dict(roof="gable", pitch=0.78, wall_h=0.78, storeys=3, timber=True, front=0.55, eave=0.14,
                win="rows", extras=("balcony", "stone_base", "chimney")),
    nepali=dict(roof="hip_low", pitch=0.35, wall_h=0.62, storeys=2, timber=False, front=0.45, eave=0.06,
                win="small", extras=("flags",)),
    east_african=dict(roof="cone", pitch=0.9, wall_h=0.38, storeys=1, timber=False, front=1.0, eave=0.10,
                      win="door", extras=()),
    andean=dict(roof="gable", pitch=0.45, wall_h=0.55, storeys=1, timber=False, front=0.45, eave=0.08,
                win="small", extras=("cross",)),
    north_american=dict(roof="gable", pitch=0.65, wall_h=0.55, storeys=2, timber=True, front=0.50, eave=0.08,
                        win="rows", extras=("chimney",)),
    british=dict(roof="gable", pitch=0.55, wall_h=0.55, storeys=2, timber=False, front=0.40, eave=0.04,
                 win="rows", extras=("chimney",)),
    hawaiian=dict(roof="hip", pitch=0.45, wall_h=0.45, storeys=1, timber=True, front=0.45, eave=0.12,
                  win="rows", extras=("lanai",)),
    mediterranean=dict(roof="flat_tile", pitch=0.25, wall_h=0.70, storeys=2, timber=False, front=0.50, eave=0.03,
                       win="small", extras=("wood_balcony",)),
    malay=dict(roof="gable_steep", pitch=1.0, wall_h=0.40, storeys=1, timber=True, front=0.45, eave=0.12,
               win="rows", extras=("stilts",)),
    middle_eastern=dict(roof="flat", pitch=0.0, wall_h=0.62, storeys=2, timber=False, front=0.50, eave=0.0,
                        win="arched", extras=("parapet",)),
    caucasus=dict(roof="gable", pitch=0.40, wall_h=0.60, storeys=2, timber=False, front=0.45, eave=0.06,
                  win="rows", extras=("balcony",)),
    # Inca (Machu Picchu / Huayna Picchu): fitted grey granite walls, steep ichu-grass thatch gable, trapezoid
    # door and niches, no glazed windows; drawn by _inca_house (walls lean in: the trapezoid IS the grammar)
    inca=dict(roof="thatch_steep", pitch=1.35, wall_h=0.50, storeys=1, timber=False, front=0.55, eave=0.05,
              win="niches", extras=("trapezoid",)),
    # ---- c3 culture presets (references/_culture/notes.md) ----
    # Bali (Batur / Kintamani): low plastered or paras walls, steep hip roof of black ijuk thatch or orange
    # tile with a deep overhang; temples get kit.meru / kit.candi_bentar
    balinese=dict(roof="hip", pitch=0.85, wall_h=0.40, storeys=1, timber=False, front=0.60, eave=0.12,
                  win="small", extras=()),
    # Mexico (Toluca valley): adobe / stucco cube, flat roof behind a parapet, rainwater spouts, coloured walls
    mexican=dict(roof="flat", pitch=0.0, wall_h=0.62, storeys=1, timber=False, front=0.60, eave=0.0,
                 win="small", extras=("parapet", "spouts")),
    # Morocco (Imlil, High Atlas): Berber pise / stone, flat roofs, small high windows, crenellated parapet
    moroccan=dict(roof="flat", pitch=0.0, wall_h=0.70, storeys=2, timber=False, front=0.55, eave=0.0,
                  win="small", extras=("parapet", "crenel")),
    # Ecuador (Quito / Andean villages): white lime walls, red clay-tile gable, blue or green doors
    andean_ecuador=dict(roof="gable", pitch=0.48, wall_h=0.55, storeys=1, timber=False, front=0.45, eave=0.10,
                        win="rows", extras=("chimney",)),
    # New Zealand farm (Taranaki / Aoraki): weatherboard villa, corrugated-iron roof (red or green), verandah
    nz_farm=dict(roof="hip", pitch=0.50, wall_h=0.50, storeys=1, timber=True, front=0.50, eave=0.10,
                 win="rows", extras=("chimney", "verandah")),
    # Chile (Araucania / Pucon, Mapuche country): timber house, steep shingle (tejuela) gable
    chilean_mapuche=dict(roof="gable", pitch=0.95, wall_h=0.50, storeys=2, timber=True, front=0.45, eave=0.08,
                         win="rows", extras=("chimney",)),
    # France (Chamonix): stone ground floor, timber upper storeys, wide low slate gable with deep eaves, balcony
    alpine_french=dict(roof="gable", pitch=0.55, wall_h=0.72, storeys=3, timber=True, front=0.58, eave=0.20,
                       win="rows", extras=("balcony", "stone_base", "chimney")),
    # Canadian Rockies (Mt Robson / Jasper): log lodge, steep dark shingle gable, big stone chimney
    canadian_rockies=dict(roof="gable", pitch=0.80, wall_h=0.55, storeys=2, timber=True, front=0.50, eave=0.08,
                          win="rows", extras=("chimney", "logs")),
)
CULTURES["maori_nz"] = dict(CULTURES["nz_farm"])                 # alias: NZ rural houses (marae: no stock icon)
CULTURE_NAMES = sorted(CULTURES)


def _poly(dr, pts, fill):
    dr.polygon([(float(a), float(b)) for a, b in pts], fill=fill)


def house(img, x, base, w, culture, inks, sun="left", night=False, lit=0.7, rng=None, flip=False, storeys=None):
    """One building of `culture`, feet at (x, base), total width w canvas px. Returns lit window rects."""
    P = dict(CULTURES[culture])
    if storeys:
        P["storeys"] = storeys
    rng = rng or np.random.default_rng(int(x * 7 + base * 13) % 2**31)
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    lit_side = sun == "left"
    # front (gable end) toward the viewer's left unless flipped; the face toward the sun is the LIT one
    wf = w * P["front"]
    ws = w - wf
    h = w * P["wall_h"] * (1 + 0.18 * (P["storeys"] - 1) / 2)
    x0 = x - w / 2
    if flip:
        xf0, xf1, xs0, xs1 = x0 + ws, x0 + w, x0, x0 + ws
    else:
        xf0, xf1, xs0, xs1 = x0, x0 + wf, x0 + wf, x0 + w
    yt = base - h
    wall, roof, wood = inks["wall"], inks["roof"], inks["wood"]
    # which face is lit: the face on the sun's side of the building
    front_lit = (not flip) == lit_side
    fcol = wall[2] if front_lit else wall[1]
    scol = wall[1] if front_lit else wall[0]
    gcol = fcol                                         # gable-end triangle: the upper storey's material
    if culture == "east_african":                      # round hut: cylinder + thatch cone
        return _round_hut(dr, x, base, w, inks, lit_side, night, lit, rng, s)
    if culture == "inca":                              # stone walls, steep thatch, trapezoid openings
        return _inca_house(dr, x, base, w, inks, lit_side, night, lit, rng, s, flip)
    if "stilts" in P["extras"]:
        st = h * 0.35
        for k in np.linspace(x0 + w * 0.08, x0 + w * 0.92, 4):
            dr.rectangle([k - max(s * 1.0, w * 0.025), base - st, k + max(s * 1.0, w * 0.025), base], fill=wood[0])
        base_w = base - st
        yt -= st
    else:
        base_w = base
    # walls
    dr.rectangle([xs0, yt, xs1, base_w], fill=scol)
    dr.rectangle([xf0, yt, xf1, base_w], fill=fcol)
    if P["timber"] or "stone_base" in P["extras"]:
        # timber upper storeys over a pale stone (or plastered) ground floor
        yb1 = base_w - h * (0.34 if "stone_base" in P["extras"] else 0.5)
        tw_f = wood[2] if front_lit else wood[1]
        tw_s = wood[1] if front_lit else wood[0]
        dr.rectangle([xs0, yt, xs1, yb1], fill=tw_s)
        dr.rectangle([xf0, yt, xf1, yb1], fill=tw_f)
        gcol = tw_f
    # roof
    eave = w * P["eave"]
    rise = (wf / 2) * P["pitch"]
    form = P["roof"]
    rr_lit, rr_mid, rr_dark = roof[2], roof[1], roof[0]
    if form in ("gable", "gable_steep", "irimoya", "giwa"):
        ax = (xf0 + xf1) / 2
        apex = (ax, yt - rise)
        # side roof plane (the long slope seen from the side): mid value; the gable's barge board edge: dark
        dxs = (xs1 - xs0) if not flip else -(xs1 - xs0)
        far = xs1 + eave if not flip else xs0 - eave
        near_e = xf1 if not flip else xf0
        _poly(dr, [apex, (apex[0] + dxs, apex[1]), (far, yt + eave * 0.35), (near_e, yt + eave * 0.35)],
              rr_lit if lit_side == (not flip) else rr_mid)
        # gable wall triangle in the front face's ink, then the barge (roof edge) band
        _poly(dr, [(xf0, yt + 0.5), apex, (xf1, yt + 0.5)], gcol)
        bw = max(s * 1.2, w * 0.035)
        lo = (xf0 - eave * 0.6, yt + eave * 0.35)
        ro = (xf1 + eave * 0.6, yt + eave * 0.35)
        _poly(dr, [lo, apex, ro, (ro[0] - bw * 0.6, ro[1] + bw * 0.5), (apex[0], apex[1] + bw),
                   (lo[0] + bw * 0.6, lo[1] + bw * 0.5)], rr_dark)
        if form in ("irimoya", "giwa"):
            # hip-and-gable: a small gable high up, the lower hip planes flaring out with upswept corners
            _poly(dr, [(xf0 - eave, yt + eave * 0.2), (xf0 + wf * 0.18, yt - rise * 0.45),
                       (xf1 - wf * 0.18, yt - rise * 0.45), (xf1 + eave, yt + eave * 0.2)], rr_mid)
            up = max(s * 1.5, w * 0.04)
            _poly(dr, [(xf0 - eave * 1.2, yt + eave * 0.2 - up), (xf0 - eave * 0.4, yt + eave * 0.35),
                       (xf0, yt + eave * 0.1)], rr_dark)
            _poly(dr, [(far + (eave * 0.5 if not flip else -eave * 0.5), yt + eave * 0.2 - up),
                       (far, yt + eave * 0.35), (far - (eave if not flip else -eave), yt + eave * 0.1)], rr_dark)
            if form == "giwa" and "pale_ridge" in P["extras"]:
                dr.rectangle([min(apex[0], apex[0] + dxs), apex[1] - s, max(apex[0], apex[0] + dxs), apex[1] + s],
                             fill=inks["wall"][2])
    elif form in ("hip", "hip_low"):
        ytop = yt - rise
        _poly(dr, [(x0 - eave, yt + eave * 0.3), (x0 + wf * 0.5, ytop), (x0 + w - wf * 0.5, ytop),
                   (x0 + w + eave, yt + eave * 0.3)], rr_mid)
        # the hip end toward the sun is lit
        if lit_side:
            _poly(dr, [(x0 - eave, yt + eave * 0.3), (x0 + wf * 0.5, ytop), (x0 + wf * 0.75, yt + eave * 0.3)], rr_lit)
        else:
            _poly(dr, [(x0 + w + eave, yt + eave * 0.3), (x0 + w - wf * 0.5, ytop), (x0 + w - wf * 0.75, yt + eave * 0.3)],
                  rr_lit)
        dr.rectangle([x0 - eave, yt + eave * 0.3 - max(s, 1), x0 + w + eave, yt + eave * 0.3 + max(s * 0.8, 1)], fill=rr_dark)
    elif form == "flat_tile":
        ytop = yt - rise
        _poly(dr, [(x0 - eave, yt + 1), (x0 + w * 0.1, ytop), (x0 + w * 0.9, ytop), (x0 + w + eave, yt + 1)], rr_lit)
        dr.rectangle([x0 - eave, yt - max(s, 1), x0 + w + eave, yt + max(s, 1)], fill=rr_dark)
    elif form == "flat":
        pw = max(s * 1.5, w * 0.05)
        dr.rectangle([x0, yt - pw, x0 + w, yt], fill=wall[2] if lit_side else wall[1])
        dr.rectangle([xs0, yt - pw, xs1, yt], fill=scol)
        if "crenel" in P["extras"]:                    # Berber kasbah: stepped merlons along the parapet
            mw = max(grain.MIN_SHAPE * s, w * 0.08)
            for mx in np.arange(x0, x0 + w - mw * 0.5, mw * 2):
                dr.rectangle([mx, yt - pw - mw * 0.9, mx + mw, yt - pw], fill=fcol if mx < xf1 else scol)
        if "spouts" in P["extras"] and w > 10 * s:     # adobe canales: dark spouts poking out under the parapet
            for sx_ in (xf0 + wf * 0.2, xf1 - wf * 0.2):
                dr.rectangle([sx_ - s, yt + s * 0.5, sx_ + s * 2.5, yt + s * 2.2], fill=wood[0])
    if "logs" in P["extras"] and h >= 8 * s:            # log lodge: dark course lines every ~3 app px
        for yy in np.arange(yt + 3 * s, base_w - 2 * s, max(3 * s, h / 7)):
            dr.rectangle([xs0, yy, xs1, yy + max(1, s * 0.8)], fill=wood[0])
            dr.rectangle([xf0, yy, xf1, yy + max(1, s * 0.8)], fill=wood[0] if front_lit else wood[0])
    if "verandah" in P["extras"] and w > 12 * s:       # NZ villa verandah: a lean-to roof band over posts
        vy = base_w - h * 0.62
        dr.rectangle([xs0, vy, xs1 + eave, vy + max(2 * s, h * 0.08)], fill=rr_mid)
        for px_ in np.linspace(xs0 + s, xs1 + eave - s, 3):
            dr.rectangle([px_ - s * 0.6, vy, px_ + s * 0.6, base_w], fill=inks["trim"])
    if "chimney" in P["extras"] and w > 9 * s:
        cx = (xs0 + xs1) / 2 + (xs1 - xs0) * 0.2
        cw = max(2 * s, w * 0.06)
        dr.rectangle([cx - cw / 2, yt - rise * 0.95, cx + cw / 2, yt - rise * 0.35], fill=rr_dark)
    if "balcony" in P["extras"] and w > 12 * s:
        yb = yt + h * 0.42
        dr.rectangle([xf0 - eave * 0.3, yb, xf1 + eave * 0.3, yb + max(1.5 * s, h * 0.06)], fill=wood[0])
    if "cross" in P["extras"] and w > 14 * s and rng.random() < 0.25:
        ax = (xf0 + xf1) / 2
        dr.rectangle([ax - s * 0.6, yt - rise - 4 * s, ax + s * 0.6, yt - rise], fill=inks["accent"])
        dr.rectangle([ax - 1.6 * s, yt - rise - 3 * s, ax + 1.6 * s, yt - rise - 2 * s], fill=inks["accent"])
    # openings: only when they reach the grain; windows in rows per storey, on both faces
    lit_rects = []
    ww = max(grain.WINDOW * s, w * 0.07)
    if w >= 9 * s and P["win"] != "door":
        rows = max(1, P["storeys"])
        hh = base_w - yt
        for face, (a, b) in ((0, (xf0, xf1)), (1, (xs0, xs1))):
            n = max(1, int((b - a) / (ww * 2.6)))
            for r in range(rows):
                cy = yt + hh * (0.25 + 0.55 * (r + 0.5) / rows) if rows > 1 else yt + hh * 0.45
                wh = ww * (1.3 if P["win"] in ("arched", "rows") else 1.0)
                for i in range(n):
                    cx = a + (b - a) * (i + 0.5) / n
                    if face == 0 and r == rows - 1 and i == n // 2 and n >= 2:
                        continue                      # leave room for the door
                    on = night and rng.random() < lit
                    col = (255, 210, 132) if on else inks["opening"]
                    if not night and P["win"] == "slats":
                        col = inks["trim"]
                    rect = [cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2]
                    dr.rectangle(rect, fill=col)
                    if on:
                        lit_rects.append(rect)
    # door on the front face, seated on the ground
    if w >= 7 * s:
        dw = max(grain.WINDOW * s, wf * 0.16)
        dx = (xf0 + xf1) / 2
        dr.rectangle([dx - dw / 2, base_w - min(h * 0.45, dw * 2.0), dx + dw / 2, base_w],
                     fill=inks["opening"] if not night else (90, 70, 60))
    # foot: a 1 app px dark seat so the house sits on its lane/ground
    dr.rectangle([x0 - eave * 0.4, base - max(s * 0.8, 1), x0 + w + eave * 0.4, base + max(s * 0.6, 1)],
                 fill=tuple(int(c * 0.6) for c in scol))
    return lit_rects


def _round_hut(dr, x, base, w, inks, lit_side, night, lit, rng, s):
    wall, roof = inks["wall"], inks["roof"]
    hw = w * 0.32
    dr.rectangle([x - w / 2, base - hw, x + w / 2, base], fill=wall[1])
    if lit_side:
        dr.rectangle([x - w / 2, base - hw, x - w * 0.05, base], fill=wall[2])
    else:
        dr.rectangle([x + w * 0.05, base - hw, x + w / 2, base], fill=wall[2])
    apex = (x + (-1 if lit_side else 1) * w * 0.04, base - hw - w * 0.62)
    _poly(dr, [(x - w * 0.6, base - hw + w * 0.06), apex, (x + w * 0.6, base - hw + w * 0.06)], roof[1])
    if lit_side:
        _poly(dr, [(x - w * 0.6, base - hw + w * 0.06), apex, (x - w * 0.05, base - hw + w * 0.06)], roof[2])
    else:
        _poly(dr, [(x + w * 0.6, base - hw + w * 0.06), apex, (x + w * 0.05, base - hw + w * 0.06)], roof[2])
    dw = max(grain.WINDOW * s, w * 0.12)
    on = night and rng.random() < lit
    rect = [x - dw / 2, base - hw * 0.75, x + dw / 2, base]
    dr.rectangle(rect, fill=(255, 196, 120) if on else inks["opening"])
    return [rect] if on else []


def _inca_house(dr, x, base, w, inks, lit_side, night, lit, rng, s, flip=False):
    """Inca house (wayrona/kancha type): walls of fitted granite leaning inward (front gable end a trapezoid),
    a steep ichu thatch gable twice the wall height, a trapezoid door and one or two trapezoid niches, a pale
    course line every ~1/3 of the wall (the fitted blocks read as courses, never as speckle)."""
    wall, roof = inks["wall"], inks["roof"]
    wf = w * 0.55
    ws = w - wf
    h = w * 0.50
    x0 = x - w / 2
    xf0, xf1 = (x0, x0 + wf) if not flip else (x0 + ws, x0 + w)
    xs0, xs1 = (x0 + wf, x0 + w) if not flip else (x0, x0 + ws)
    lean = wf * 0.06                                     # Inca batter: walls lean in ~6 % of the front width
    yt = base - h
    front_lit = (not flip) == lit_side
    fcol = wall[2] if front_lit else wall[1]
    scol = wall[1] if front_lit else wall[0]
    _poly(dr, [(xs0, base), (xs1, base), (xs1 - (lean if not flip else -lean), yt), (xs0, yt)], scol)
    _poly(dr, [(xf0, base), (xf1, base), (xf1 - lean, yt), (xf0 + lean, yt)], fcol)
    # courses: 2 slightly darker lines across the front (>= 2 app px apart, 1 app px thick)
    for k in (0.36, 0.70):
        yy = base - h * k
        if h * 0.33 >= 3 * s:
            dr.rectangle([xf0 + lean * k + s, yy - s * 0.5, xf1 - lean * k - s, yy + s * 0.5],
                         fill=wall[1] if front_lit else wall[0])
    # steep thatch gable: front triangle in stone (gable walls are stone), thatch planes above
    ax = (xf0 + xf1) / 2
    rise = (wf / 2) * 1.35
    apex = (ax, yt - rise)
    _poly(dr, [(xf0 + lean, yt + 0.5), apex, (xf1 - lean, yt + 0.5)], fcol)
    eave = w * 0.06
    dxs = (xs1 - xs0) if not flip else -(xs1 - xs0)
    far = (xs1 + eave) if not flip else (xs0 - eave)
    near_e = xf1 if not flip else xf0
    _poly(dr, [apex, (apex[0] + dxs, apex[1]), (far, yt + eave * 0.6), (near_e, yt + eave * 0.6)],
          roof[2] if lit_side == (not flip) else roof[1])
    bw = max(s * 2.0, w * 0.06)                          # thick thatch edge over the gable (ichu bundles)
    lo, ro = (xf0 - eave, yt + eave * 0.6), (xf1 + eave, yt + eave * 0.6)
    _poly(dr, [lo, apex, ro, (ro[0] - bw * 0.7, ro[1] + bw * 0.4), (apex[0], apex[1] + bw * 1.2),
               (lo[0] + bw * 0.7, lo[1] + bw * 0.4)], roof[0])
    # trapezoid door (narrower at the top) and a niche beside it
    dw = max(grain.WINDOW * s * 1.5, wf * 0.24)
    dh = min(h * 0.72, dw * 2.1)
    dx = (xf0 + xf1) / 2
    on = night and rng.random() < lit
    dcol = (255, 196, 120) if on else inks["opening"]
    _poly(dr, [(dx - dw / 2, base), (dx + dw / 2, base), (dx + dw * 0.32, base - dh), (dx - dw * 0.32, base - dh)], dcol)
    out = [[dx - dw / 2, base - dh, dx + dw / 2, base]] if on else []
    nw = max(grain.WINDOW * s, wf * 0.10)
    if xs1 - xs0 >= nw * 3:
        nx = (xs0 + xs1) / 2
        ny = base - h * 0.55
        _poly(dr, [(nx - nw / 2, ny + nw), (nx + nw / 2, ny + nw), (nx + nw * 0.32, ny - nw * 0.6),
                   (nx - nw * 0.32, ny - nw * 0.6)], inks["opening"])
    dr.rectangle([x0 - eave * 0.4, base - max(s * 0.8, 1), x0 + w + eave * 0.4, base + max(s * 0.6, 1)],
                 fill=tuple(int(c * 0.6) for c in scol))
    return out


def terrace(img, x0, x1, base, unit_w, inks, storeys=2, sun="left", night=False, lit=0.7, seed=1, tenement=False,
            step=0.0):
    """British row: a TERRACE of joined 2-storey houses (Fort William high street: harled/painted fronts in 2-3
    alternating wall inks, one continuous slate roof with chimney stacks on the party walls, sash windows in
    regular rows, doors at the street) or, with tenement=True, a 4-storey stone TENEMENT block (Edinburgh Old
    Town: flat ashlar front, tall regular windows, crow-stepped gable end on the sun side, stacks on the ridge).
    One flat facade band like the Victoria Peak / Diamond Head skylines: few inks, no per-house roofs.
    `step` (canvas px per unit) lets a terrace climb a street. Returns lit window rects."""
    rng = np.random.default_rng(seed)
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    L = sun == "left"
    wall, roof = inks["wall"], inks["roof"]
    storeys = 4 if tenement else storeys
    fh = unit_w * (0.62 if not tenement else 0.40) * storeys
    n = max(1, int(round((x1 - x0) / unit_w)))
    uw = (x1 - x0) / n
    tones = [wall[2], wall[1], (wall[2] if tenement else tuple(min(255, c + 14) for c in wall[1]))]
    lit_rects = []
    ww = max(grain.WINDOW * s, uw * 0.16)
    wh = ww * 1.7
    rise = fh * (0.28 if not tenement else 0.22)
    for i in range(n):
        a, b = x0 + i * uw, x0 + (i + 1) * uw
        bb = base - i * step
        top = bb - fh
        col = tones[0] if tenement else tones[int(rng.integers(0, 3))]
        dr.rectangle([a, top, b + 0.5, bb], fill=col)
        # roof: one slate plane over each unit (continuous band), stacks on party walls
        _poly(dr, [(a - 0.5, top), (a + uw * 0.18, top - rise), (b + uw * 0.18 + 0.5, top - rise), (b + 0.5, top)],
              roof[1])
        if i % (1 if tenement else 2) == 0:
            cw = max(grain.MIN_SHAPE * s, uw * 0.12)
            dr.rectangle([a - cw / 2 + uw * 0.18, top - rise - cw * 0.9, a + cw / 2 + uw * 0.18, top - rise * 0.5],
                         fill=roof[0])
        cols = 2 if uw < 14 * s else 3
        for r in range(storeys):
            cy = top + fh * (r + 0.55) / storeys
            for k in range(cols):
                cx = a + uw * (k + 0.5) / cols
                if r == storeys - 1 and k == 0 and not tenement:
                    continue                                    # the door's place
                on = night and rng.random() < lit
                rect = [cx - ww / 2, cy - wh / 2, cx + ww / 2, cy + wh / 2]
                dr.rectangle(rect, fill=(255, 210, 132) if on else inks["opening"])
                if on:
                    lit_rects.append(rect)
        if not tenement:
            dw = max(grain.WINDOW * s, uw * 0.16)
            dx = a + uw / (2 * cols)
            dr.rectangle([dx - dw / 2, bb - fh / storeys * 0.7, dx + dw / 2, bb], fill=inks["accent"])
    # the end wall toward the sun: shade plane on the far end, crow steps on a tenement's lit gable
    endx = x0 if L else x1
    ew = uw * 0.35
    ytop = base - (0 if L else (n - 1) * step) - fh
    side = [endx - ew, ytop, endx, base - (0 if L else (n - 1) * step)] if L else \
           [endx, ytop, endx + ew, base - (n - 1) * step]
    dr.rectangle(side, fill=wall[2] if L else wall[0])
    if tenement:
        st = max(grain.MIN_SHAPE * s, ew / 3)
        for j in range(3):
            xa = side[0] + j * st if L else side[2] - (j + 1) * st
            dr.rectangle([xa, ytop - rise * (j + 1) / 3, xa + st, ytop], fill=wall[2] if L else wall[0])
    dr.rectangle([x0, base - max(s * 0.8, 1), x1, base + max(s * 0.6, 1)], fill=tuple(int(c * 0.55) for c in wall[0]))
    return lit_rects


def town_band(img, x0, x1, base_fn, h, inks, sun="left", night=False, lit=0.7, seed=1, roofs=True, blocks=(10, 26)):
    """A far or middle-distance TOWN as one calm band (the Victoria Peak / Diamond Head ideal: flat facades, few
    inks, one band) instead of specks or a grid of boxes: joined blocks of varied width (blocks, APP px) and
    height (0.6-1.0 h) standing on base_fn(x), each a flat facade in one of 2 wall inks with its sun-side end a
    value lighter, a roof band (pitched slate/tile line or flat parapet) only when the band is >= 6 app px tall,
    and NO day windows below 8 app px of height (windows are what turn a band into speckle). At night: lit
    windows as aligned rows of 2x2 app px squares with >= 2 px gaps (never random dots), `lit` share on.
    Returns lit window rects (for glows / water streaks)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    dr = ImageDraw.Draw(img)
    wall, roof = inks["wall"], inks["roof"]
    L = sun == "left"
    x = float(x0)
    out = []
    while x < x1:
        bw = min(rng.uniform(*blocks) * s, x1 - x)
        if bw < grain.MIN_SHAPE * s:
            break
        b = float(base_fn(x + bw / 2))
        bh = h * rng.uniform(0.6, 1.0)
        tone = wall[2] if rng.random() < 0.5 else wall[1]
        dr.rectangle([x, b - bh, x + bw + 0.5, b], fill=tone)
        ew = max(grain.MIN_SHAPE * s, bw * 0.18)        # the sun-side end of each block a value lighter/darker
        if L:
            dr.rectangle([x, b - bh, x + ew, b], fill=wall[2] if tone != wall[2] else P_lift(wall[2]))
        else:
            dr.rectangle([x + bw - ew, b - bh, x + bw, b], fill=wall[0])
        if roofs and h >= 6 * s:
            rh = max(grain.MIN_SHAPE * s * 0.7, bh * 0.16)
            if rng.random() < 0.6:
                _poly(dr, [(x - 0.5, b - bh), (x + bw * 0.2, b - bh - rh), (x + bw * 0.8, b - bh - rh),
                           (x + bw + 0.5, b - bh)], roof[1])
            else:
                dr.rectangle([x, b - bh - grain.MIN_SHAPE * s * 0.5, x + bw, b - bh], fill=roof[0])
        if night or bh >= 14 * s:
            ws = grain.WINDOW * s
            gap = ws * 2
            for yy in np.arange(b - bh + ws * 1.5, b - ws * 1.5, gap):
                for xx in np.arange(x + ws, x + bw - ws * 1.5, gap):
                    on = night and rng.random() < lit
                    if not night or on:
                        r = [xx, yy, xx + ws, yy + ws]
                        dr.rectangle(r, fill=(255, 210, 132) if on else inks["opening"])
                        if on:
                            out.append(r)
        x += bw
    return out


def P_lift(c, k=14):
    return tuple(min(255, int(v) + k) for v in c)


# ---- landmarks (one hero landmark per scene, STYLE.md sec. 4.3) -------------------------------------------
def chapel(img, x, base, h, inks, sun="left", night=False):
    """White Alpine chapel: nave + tower with an onion-less pointed spire (Valais), lit/shade faces."""
    dr = ImageDraw.Draw(img)
    wall, roof = inks["wall"], inks["roof"]
    L = sun == "left"
    nw, nh = 0.55 * h, 0.30 * h
    dr.rectangle([x, base - nh, x + nw, base], fill=wall[1] if L else wall[2])
    _poly(dr, [(x - 0.03 * h, base - nh), (x + nw * 0.5, base - nh - 0.17 * h), (x + nw + 0.03 * h, base - nh)], roof[1])
    _poly(dr, [(x + nw * 0.5, base - nh - 0.17 * h), (x + nw + 0.03 * h, base - nh), (x + nw * 0.5, base - nh)],
          roof[0] if L else roof[2])
    tw = 0.16 * h
    dr.rectangle([x - tw, base - 0.62 * h, x + 0.02 * h, base], fill=wall[2] if L else wall[1])
    dr.rectangle([x - tw * 0.35, base - 0.62 * h, x + 0.02 * h, base], fill=wall[1] if L else wall[0])
    _poly(dr, [(x - tw - 0.015 * h, base - 0.62 * h), (x - tw / 2 + 0.01 * h, base - h), (x + 0.035 * h, base - 0.62 * h)],
          roof[1])
    _poly(dr, [(x - tw / 2 + 0.01 * h, base - h), (x + 0.035 * h, base - 0.62 * h), (x - tw / 2 + 0.01 * h, base - 0.62 * h)],
          roof[0] if L else roof[2])
    b = 0.05 * h
    dr.rectangle([x - tw * 0.6, base - 0.52 * h, x - tw * 0.6 + b, base - 0.52 * h + b * 1.4],
                 fill=(255, 210, 132) if night else inks["opening"])
    return [(x - tw * 0.6, base - 0.52 * h)] if night else []


def church_tower(img, x, base, h, inks, sun="left"):
    """A taller village church (Zermatt St Mauritius type): tower with clock band and steep spire."""
    dr = ImageDraw.Draw(img)
    wall, roof = inks["wall"], inks["roof"]
    L = sun == "left"
    tw = 0.18 * h
    dr.rectangle([x - tw / 2, base - 0.6 * h, x + tw / 2, base], fill=wall[1])
    dr.rectangle([x - tw / 2, base - 0.6 * h, x, base] if L else [x, base - 0.6 * h, x + tw / 2, base], fill=wall[2])
    _poly(dr, [(x - tw / 2 - 0.01 * h, base - 0.6 * h), (x, base - h), (x + tw / 2 + 0.01 * h, base - 0.6 * h)], roof[1])
    _poly(dr, [(x, base - h), (x + (tw / 2 + 0.01 * h) * (1 if L else -1), base - 0.6 * h), (x, base - 0.6 * h)], roof[0])


def stadel(img, x, base, w, inks, sun="left"):
    """Valais Stadel / raccard granary: a dark larch-wood store on 4 stone stilts, each capped by a flat round
    stone slab (the mouse stones), under a low slate gable with deep eaves (Zermatt Hinterdorf). Lit/shade faces
    from the sun side; no windows (one small door)."""
    dr = ImageDraw.Draw(img)
    s = grain.scale_of(img)
    wood, roof = inks["wood"], inks["roof"]
    stone = inks["wall"]
    L = sun == "left"
    stilt_h = w * 0.28
    sw = max(grain.MIN_STROKE * s, w * 0.07)
    for k in (0.12, 0.38, 0.62, 0.88):
        sx = x - w / 2 + w * k
        dr.rectangle([sx - sw / 2, base - stilt_h, sx + sw / 2, base], fill=stone[1])
        dr.ellipse([sx - sw * 1.4, base - stilt_h - sw * 0.6, sx + sw * 1.4, base - stilt_h + sw * 0.3], fill=stone[2])
    yb = base - stilt_h - sw * 0.3
    h = w * 0.55
    wf = w * 0.5
    x0 = x - w / 2
    dr.rectangle([x0, yb - h, x0 + w, yb], fill=wood[0] if L else wood[1])
    dr.rectangle([x0, yb - h, x0 + wf, yb], fill=wood[1] if L else wood[0])
    for r in range(1, 4):                              # log courses as 2-tone bands (>= 2 app px apart)
        yy = yb - h * r / 4
        if h / 4 >= 3 * s:
            dr.rectangle([x0, yy - s * 0.5, x0 + w, yy + s * 0.5], fill=wood[0])
    dw = max(grain.WINDOW * s, wf * 0.2)
    dr.rectangle([x0 + wf / 2 - dw / 2, yb - h * 0.55, x0 + wf / 2 + dw / 2, yb], fill=inks["opening"])
    eave = w * 0.12
    apex = (x0 + wf / 2, yb - h - wf * 0.38)
    _poly(dr, [apex, (apex[0] + (w - wf), apex[1]), (x0 + w + eave, yb - h + eave * 0.3), (x0 + wf, yb - h + eave * 0.3)],
          roof[2] if L else roof[1])
    _poly(dr, [(x0 - eave * 0.6, yb - h + eave * 0.3), apex, (x0 + wf + eave * 0.6, yb - h + eave * 0.3)], roof[0])
    _poly(dr, [(x0 + eave * 0.1, yb - h + eave * 0.3), (apex[0], apex[1] + max(s * 1.5, w * 0.05)),
               (x0 + wf - eave * 0.1, yb - h + eave * 0.3)], wood[1] if L else wood[0])


def roofs_far(img, x0, x1, base_fn, inks, sun="left", n=8, w=None, seed=1):
    """A far village as roofs only (far band: >= MIN_HOUSE_W px, roof + one wall plane, no windows)."""
    rng = np.random.default_rng(seed)
    s = grain.scale_of(img)
    w = w or grain.MIN_HOUSE_W * s * 1.4
    dr = ImageDraw.Draw(img)
    for x in np.sort(rng.uniform(x0, x1, n)):
        b = base_fn(x)
        ww = w * rng.uniform(0.85, 1.3)
        hh = ww * 0.45
        dr.rectangle([x - ww / 2, b - hh, x + ww / 2, b], fill=inks["wall"][2 if sun == "left" else 1])
        _poly(dr, [(x - ww / 2 - s * 0.6, b - hh), (x - ww * 0.15, b - hh - ww * 0.32), (x + ww * 0.15, b - hh - ww * 0.32),
                   (x + ww / 2 + s * 0.6, b - hh)], inks["roof"][1])


from .landmarks import candi_bentar, kasbah, meru, pagoda, torii, twin_church  # noqa: E402,F401  (c3 landmarks)
