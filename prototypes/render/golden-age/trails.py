"""Eve c2: hand-fitted golden-age trail files (summit-trail/1, 1280x820 image px) for the four flagships, plus check
overlays (accent #ff6b3d over the noon image) into $NIGHT/media. Points lie on the drawn mountain's visible faces
(approach stretches hidden by clouds/forest are left out); t runs 0..1 by length along the drawn points."""
import json
import math
import os
from PIL import Image, ImageDraw

NIGHT = "/Users/fmava/overnight-runs/summit/nights/2026-12-27-eve"
R = f"{NIGHT}/renders/f-golden-age"
MEDIA = f"{NIGHT}/media"
SCR = "/Users/fmava/.hermes/cache/scratch/summit-night/F-golden-age-eve"

ROUTES = {
    # Yoshida trail up the north face from between the cloud banks to the crater rim
    "fuji": [(815, 480), (800, 432), (790, 384), (772, 344), (762, 292), (746, 242), (734, 192), (724, 142), (718, 110)],
    # the Hörnli ridge: on the lit east face just left of the shade edge, from the hut at its foot
    "matterhorn": [(945, 500), (898, 452), (862, 402), (832, 350), (802, 296), (772, 242), (744, 194), (718, 160)],
    # Kibo from above the cloud belt to the crater rim (Gillman's/Uhuru)
    "kilimanjaro": [(720, 398), (734, 350), (750, 302), (770, 256), (795, 216), (820, 192)],
    # the South-East ridge on the pyramid's right skyline (the lower route is hidden behind Nuptse)
    "everest": [(902, 412), (870, 336), (836, 293), (794, 251), (760, 214), (729, 186)],
    # the Abruzzi Spur: up the shaded south-east face just inside the right skyline, over the Shoulder to the top
    "k2": [(900, 470), (905, 420), (905, 370), (895, 322), (878, 290), (856, 266), (832, 243), (806, 214), (780, 188), (746, 162)],
    # the south route: from the Bochki up the south slope to the saddle, then up the West dome (reframed 1.15x)
    "elbrus": [(1058, 454), (1021, 394), (975, 330), (929, 275), (883, 220), (851, 189), (791, 165), (745, 149), (704, 139)],
    # the Goûter route: up the snow right of the Bossons to the Goûter ridge and the summit dome
    "mont-blanc": [(1010, 430), (990, 380), (960, 330), (920, 292), (880, 264), (840, 238), (800, 205), (760, 182), (718, 160)],
    # eve c2 (read off grid sheets): up each drawn face to its summit
    "ama-dablam": [(690, 380), (676, 330), (660, 290), (636, 250), (620, 200), (604, 146)],
    "table-mountain": [(700, 450), (710, 400), (716, 364), (720, 330), (724, 306)],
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


os.makedirs(MEDIA, exist_ok=True)
for peak, pts in ROUTES.items():
    doc = {"format": "summit-trail/1", "points": with_t(pts),
           "note": "golden-age: hand-fitted along the drawn mountain (projection false); no mask needed"}
    with open(f"{R}/{peak}-trail.json", "w") as f:
        json.dump(doc, f)
    im = Image.open(f"{R}/{peak}-h12.00-app.png").convert("RGB")
    dr = ImageDraw.Draw(im)
    dr.line(pts, fill="#ff6b3d", width=4, joint="curve")
    x, y = pts[len(pts) // 2]
    dr.ellipse([x - 6, y - 6, x + 6, y + 6], outline="#ff6b3d", width=3)
    out = f"{MEDIA}/f-golden-age-trail-{peak}.png"
    im.save(out)
    im.save(f"{SCR}/trail-{peak}.png")
    print(out, len(pts))
