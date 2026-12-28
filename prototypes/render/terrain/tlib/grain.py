"""The fixed grain of detail (STYLE.md sec. 4). Every library drawing function sizes itself through these.

Sizes are given in OUTPUT pixels of the 1280x820 app frame; `px(n, img)` converts them to the pixels of the
canvas being drawn (render scale ss and @2x / wallpaper outputs scale with the canvas height).
"""

APP_H = 820
MIN_SHAPE = 3        # smallest shape (both extents) in app px: nothing narrower or lower than 3 px
MIN_GAP = 2          # smallest gap between two shapes of one ink
MIN_STROKE = 2       # poles, trunks, masts, strings: >= 2 px wide when longer than 6 px (no hairlines)
WINDOW = 2           # smallest window/opening (2x2 app px); a house narrower than 9 px gets no windows
MIN_HOUSE_W = 5      # smallest house: 5 px wall + roof with eave (far band); smaller -> leave it out
PERSON_H = (5, 14)   # people 5-14 px tall (near band only); hiker figure 6-9 px
TREE_H = dict(far=0, middle=(6, 14), near=(16, 60))   # far: silhouettes/stands only, no single trees

# depth bands by the fraction of land height below the skyline (or by distance labels where saved)
BANDS = ("far", "middle", "near")
# per-scene detail budget (STYLE.md sec. 4.3)
BUDGET = dict(hero_landmarks=1, settlement_clusters=(0, 2, 4), kinds_of_life=(3, 6), motifs=(4, 12),
              houses=(0, 40), people=(0, 12))


def scale_of(img):
    """Canvas pixels per app pixel (2.0 for the ss=2 app render, 1.95 for the 3840x2400 wallpaper cast...)."""
    return img.size[1] / APP_H if hasattr(img, "size") else float(img) / APP_H


def px(n, img):
    """n app pixels in canvas pixels."""
    return n * scale_of(img)


def frac(n, img):
    """n app pixels as a fraction of the canvas height (motifs.py takes sizes as fractions of H)."""
    return n / APP_H
