"""Eve c2: hand-fitted golden-age trail files (summit-trail/1, 1280x820 image px) for the four flagships, plus check
overlays (accent #ff6b3d over the noon image) into $NIGHT/media. Points lie on the drawn mountain's visible faces
(approach stretches hidden by clouds/forest are left out); t runs 0..1 by length along the drawn points."""
import json
import math
import os
from PIL import Image, ImageChops, ImageDraw, ImageFilter

NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-28"
R = f"{NIGHT}/renders/golden-age"
MEDIA = f"{NIGHT}/media"
SCR = "/Users/fmava/.hermes/cache/scratch/G-1/trails"

ROUTES = {
    # Yoshida trail up the north face from between the cloud banks to the crater rim
    "fuji": [(815, 480), (800, 432), (790, 384), (772, 344), (762, 292), (746, 242), (734, 192), (724, 142), (718, 110)],
    # the Hörnli ridge: on the lit east face just left of the shade edge, from the hut at its foot
    "matterhorn": [(938, 492), (898, 452), (862, 402), (832, 350), (802, 296), (772, 242), (744, 194), (718, 160)],
    # Kibo from above the cloud belt to the crater rim (Gillman's/Uhuru)
    "kilimanjaro": [(720, 398), (734, 350), (750, 302), (770, 256), (795, 216), (820, 192)],
    # the South-East ridge on the pyramid's right skyline (the lower route is hidden behind Nuptse)
    "everest": [(902, 412), (870, 336), (836, 293), (794, 251), (760, 214), (729, 186)],
    # the Abruzzi Spur: up the shaded south-east face just inside the right skyline, over the Shoulder to the top
    "k2": [(900, 470), (905, 420), (905, 370), (895, 322), (878, 290), (856, 266), (832, 243), (806, 214), (780, 188), (746, 162)],
    # the south route: from the Bochki up the south slope to the saddle, then up the West dome (reframed 1.15x)
    # c5 (slot 3, rebuilt scene, no reframe): Barrels -> Priyut 11 -> Pastukhov rocks -> under the East dome ->
    # saddle -> West dome (elbrus.py ROUTE x 0.8)
    "elbrus": [(1040, 432), (1011, 387), (981, 344), (949, 299), (910, 258), (870, 230), (837, 211), (803, 197), (770, 173), (736, 154), (706, 143)],
    # the Goûter route: up the snow right of the Bossons to the Goûter ridge and the summit dome
    # c2 (rebuilt reference picture): up the Bossons serac foot and the lit Goûter face to the Dôme du Goûter
    # shoulder, then along the Bosses ridge (shade plane) to the summit dome
    "mont-blanc": [(975, 442), (966, 392), (951, 342), (930, 292), (905, 252), (870, 229), (830, 213), (790, 197), (754, 173), (714, 154)],
    # eve c2 (read off grid sheets): up each drawn face to its summit
    "ama-dablam": [(690, 380), (676, 330), (660, 290), (636, 250), (620, 200), (604, 146)],
    # eve c3: starts where the gorge leaves the nearer dark ridge (it ran over that ridge down to y 450)
    "table-mountain": [(711, 398), (716, 364), (720, 330), (724, 306)],
    "denali": [(510, 340), (524, 300), (550, 250), (576, 205), (600, 166)],
    "rainier": [(500, 300), (530, 260), (564, 222), (600, 192), (636, 174)],
    "half-dome": [(910, 310), (916, 260), (900, 216), (870, 194), (840, 186)],
    "aoraki": [(840, 280), (830, 230), (820, 180), (810, 132), (800, 98)],
    "mount-kenya": [(880, 350), (864, 300), (850, 232), (836, 172), (822, 122)],
    "teide": [(940, 420), (900, 340), (860, 270), (830, 220), (804, 188)],
    "kinabalu": [(660, 350), (670, 300), (684, 250), (700, 212), (716, 182)],
    "toubkal": [(660, 450), (650, 400), (636, 330), (624, 262), (612, 202)],
    "mount-whitney": [(790, 410), (784, 340), (776, 280), (768, 222), (762, 178)],
    "robson": [(720, 450), (712, 400), (704, 330), (696, 262), (690, 212)],
}


def with_t(pts):
    d = [0.0]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        d.append(d[-1] + math.hypot(x1 - x0, y1 - y0))
    return [[x, y, round(di / d[-1], 4)] for (x, y), di in zip(pts, d)]


MASK_HALF = 14  # eve c3: mask corridor half-width (image px) around the hand-fitted route


def mask_for(pts):
    """Eve c3 (lead: masks must be white only on the hero's visible faces): the hand-fitted points already lie only
    on the drawn mountain's visible faces (hidden approaches are left out), so the mask is a corridor of +-14 px
    along them and black everywhere else (sky, clouds, nearer land, motifs, foreground)."""
    m = Image.new("L", (1280, 820), 0)
    d = ImageDraw.Draw(m)
    d.line(pts, fill=255, width=2 * MASK_HALF, joint="curve")
    for x, y in (pts[0], pts[-1]):
        d.ellipse([x - MASK_HALF, y - MASK_HALF, x + MASK_HALF, y + MASK_HALF], fill=255)
    return m


def overlay(src, pts, m, out):
    """Draw the route through the mask (as the app does) over src, plus a thin outline of the mask."""
    im = Image.open(src).convert("RGB")
    line = Image.new("L", im.size, 0)
    ImageDraw.Draw(line).line(pts, fill=255, width=4, joint="curve")
    line = ImageChops.darker(line, m)
    im.paste(Image.new("RGB", im.size, "#ff6b3d"), (0, 0), line)
    edge = m.filter(ImageFilter.FIND_EDGES)
    im.paste(Image.new("RGB", im.size, "#ffffff"), (0, 0), edge.point(lambda v: 160 if v > 0 else 0))
    im.save(out)


os.makedirs(MEDIA, exist_ok=True)
os.makedirs(SCR, exist_ok=True)
import sys  # noqa: E402
ONLY = sys.argv[1:]   # c2: python trails.py mont-blanc  (only these peaks; default all)
for peak, pts in ROUTES.items():
    if ONLY and peak not in ONLY:
        continue
    doc = {"format": "summit-trail/1", "points": with_t(pts),
           "note": "golden-age: hand-fitted along the drawn mountain's visible faces (projection false); "
                   "mask = corridor along those points, black elsewhere"}
    with open(f"{R}/{peak}-trail.json", "w") as f:
        json.dump(doc, f)
    m = mask_for(pts)
    # c2: never let the corridor reach the sky (the route hugs the skyline near the summit): drop pixels of the
    # noon picture that are sky blue (b - r > 70) and above the route's lowest point
    import numpy as np  # noqa: E402
    a = np.asarray(Image.open(f"{R}/{peak}-h12.00-app.png").convert("RGB")).astype(int)
    sky = (a[..., 2] - a[..., 0]) > 70
    sky[int(max(y for _, y in pts)):] = False
    m = Image.fromarray(np.where(sky, 0, np.asarray(m)).astype(np.uint8), "L")
    m.save(f"{R}/{peak}-trail-mask.png")
    overlay(f"{R}/{peak}-h12.00-app.png", pts, m, f"{MEDIA}/golden-age-trail-{peak}.png")
    overlay(f"{R}/{peak}-h21.00-app.png", pts, m, f"{MEDIA}/golden-age-trail-{peak}-night.png")
    im = Image.open(f"{MEDIA}/golden-age-trail-{peak}.png")
    im.save(f"{SCR}/trail-{peak}.png")
    print(peak, len(pts))
