"""Writes assets/scenery/biomes.json: the mapping the scene renderer uses to
pick assets per biome, per peak and per landscape feature, plus the leaf and
flower colour keys. Then checks coverage: every peak id in the catalog, every
feature type and kind in extension/data/landscapes/*.json, every asset prefix
(must match at least one SVG) and every leaf/flower key.

Run: python3 tools/assets/biomes.py   (exits non-zero if anything is missing)

Schema
  biomes.<biome>   = {trees: [[assetPrefix, leafKey, weight]...], shrubs: [...], ground: "...", notes}
  places.<peakId>  = {trees: [...], shrubs: [...], buildings: [prefixes], notes,
                      kinds: {landscapeKind: [[assetPrefix, leafKey, weight]...]} (overrides features for this place),
                      seasons: {spring|summer|autumn|winter: [[assetPrefix, leafKey, weight]...]} (optional),
                      tints: {material: [colours]} (optional per-instance colours)}
  features.<type>[.<kind>] = [[assetPrefix, leafKey or null, weight]...]
  leaf.<key> = [base, lit, shade] day colours;  flower.<key> likewise.
An assetPrefix like "tree/maple" matches tree/maple-a.svg, tree/maple-b.svg...
"""
import glob
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from colours import FLOWER, LEAF  # noqa: E402

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(REPO, "assets", "scenery", "biomes.json")


def T(*rows):
    """rows of (prefix, leaf, weight) -> lists"""
    return [list(r) for r in rows]


# ------------------------------------------------------------------ per-biome defaults
BIOMES = {
    "alpine": dict(trees=T(("tree/larch", "larchGreen", 2), ("tree/stone-pine", "conifer", 2), ("tree/spruce-a", "conifer", 1), ("tree/spruce-b", "conifer", 1)),
                   shrubs=T(("plant/tussock-b", "snowGrass", 3), ("plant/wildflowers-b", "meadow", 1), ("shrub/heather", "heather", 1)),
                   ground="alpine", notes="Above or at the treeline: few trees, mostly grass, flowers and boulders."),
    "conifer": dict(trees=T(("tree/fir-a", "conifer", 3), ("tree/fir-b", "conifer", 2), ("tree/spruce-c", "conifer", 2), ("tree/douglas-fir", "conifer", 2), ("tree/cedar", "conifer", 2)),
                    shrubs=T(("shrub/shrub-c", "leafDark", 2), ("plant/lupine", "meadow", 1)), ground="forest"),
    "desert": dict(trees=T(), shrubs=T(("shrub/desert", "sage", 3), ("plant/tussock-c", "ichu", 1)), ground="desert",
                   notes="No trees; sparse shrubs and stones."),
    "fynbos": dict(trees=T(("tree/pine-a", "pine", 1)), shrubs=T(("shrub/restio", "fynbos", 3), ("shrub/protea", "fynbos", 2), ("shrub/fynbos-a", "fynbos", 3)),
                   ground="scrub"),
    "glacier": dict(trees=T(), shrubs=T(("plant/tussock-a", "tussockGold", 1)), ground="moraine",
                    notes="Ice, moraine and rock: boulders, scree, cairns; no trees."),
    "granite": dict(trees=T(("tree/jeffrey-pine", "pine", 3), ("tree/red-fir", "conifer", 2)), shrubs=T(("shrub/sagebrush", "sage", 2)), ground="granite"),
    "highland": dict(trees=T(("tree/broadleaf", "leafGreen", 2), ("tree/birch", "leafGreen", 2)), shrubs=T(("shrub/gorse", "gorse", 2), ("shrub/heather", "heather", 2), ("plant/tussock-a", "tussockGold", 1)),
                     ground="moor"),
    "polar": dict(trees=T(), shrubs=T(), ground="snowfield", notes="Nothing grows: snow, ice, dark scree."),
    "rainforest": dict(trees=T(("tree/rainforest", "leafDark", 4), ("tree/tree-fern", "fern", 2), ("tree/banyan", "leafDark", 1), ("tree/areca-palm", "palm", 1)),
                       shrubs=T(("shrub/shrub-c", "leafDark", 2), ("plant/banana", "banana", 1)), ground="leafDark"),
    "savanna": dict(trees=T(("tree/acacia", "dryGreen", 4), ("tree/mango", "leafDark", 1)), shrubs=T(("shrub/shrub-b", "dryGreen", 2), ("plant/tussock-a", "tussockGold", 1)),
                    ground="dry"),
    "temperate": dict(trees=T(("tree/broadleaf", "leafGreen", 3), ("tree/maple", "leafGreen", 2), ("tree/cryptomeria", "conifer", 1)),
                      shrubs=T(("shrub/shrub-a", "leafGreen", 2), ("plant/silvergrass", "tussockGold", 1)), ground="meadow"),
    "volcanic": dict(trees=T(("tree/broadleaf", "leafGreen", 2), ("tree/pine-a", "pine", 1)), shrubs=T(("shrub/shrub-b", "dryGreen", 2), ("plant/tussock-a", "tussockGold", 1)),
                     ground="cinder"),
}

# ------------------------------------------------------------------ feature defaults (any place)
F = {
    # canopies (forest bands) and scattered trees, by the kind words the landscape files use
    "canopy": T(("tree/broadleaf", "leafGreen", 3), ("tree/fir-a", "conifer", 1)),
    "canopy.round": T(("tree/broadleaf", "leafGreen", 4), ("tree/mango", "leafDark", 1), ("tree/walnut", "leafGreen", 1)),
    "canopy.cedar": T(("tree/cedar", "conifer", 3), ("tree/cryptomeria", "conifer", 1)),
    "canopy.fir": T(("tree/fir-a", "conifer", 3), ("tree/fir-b", "conifer", 2), ("tree/red-fir", "conifer", 1)),
    "canopy.spruce": T(("tree/spruce-c", "conifer", 3), ("tree/spruce-a", "conifer", 1)),
    "canopy.pine": T(("tree/pine-a", "pine", 2), ("tree/pine-b", "pine", 2)),
    "canopy.aspen": T(("tree/aspen", "leafGreen", 3), ("tree/birch", "leafGreen", 1)),
    "canopy.banana": T(("plant/banana", "banana", 1)),
    "canopy.palm": T(("tree/coconut", "palm", 3), ("tree/areca-palm", "palm", 1)),
    "scatter": T(("shrub/shrub-a", "leafGreen", 1)),
    "scatter.acacia": T(("tree/acacia", "dryGreen", 1)),
    "scatter.aspen": T(("tree/aspen", "leafGreen", 1)),
    "scatter.fir": T(("tree/fir-a", "conifer", 2), ("tree/red-fir", "conifer", 1)),
    "scatter.kochia": T(("plant/kochia-a", "kochiaGreen", 2), ("plant/kochia-c", "kochiaGreen", 2), ("plant/kochia-b", "kochiaRed", 1)),
    "scatter.pine": T(("tree/pine", "pine", 1)),
    "scatter.restio": T(("shrub/restio", "fynbos", 1)),
    "scatter.round": T(("tree/broadleaf", "leafGreen", 2), ("shrub/shrub-a", "leafGreen", 1)),
    "scatter.shrub": T(("shrub/shrub-a", "leafGreen", 1), ("shrub/shrub-b", "dryGreen", 1)),
    "scatter.spruce": T(("tree/spruce-c", "conifer", 2), ("tree/spruce-d", "conifer", 1)),
    "trees": T(("tree/broadleaf", "leafGreen", 1)),
    "trees.banana": T(("plant/banana", "banana", 1)),
    "trees.cedar": T(("tree/cedar", "conifer", 1)),
    "trees.fir": T(("tree/fir-a", "conifer", 1)),
    "trees.palm": T(("tree/coconut", "palm", 1)),
    "trees.pine": T(("tree/pine", "pine", 1)),
    "trees.redpine": T(("tree/red-pine", "pine", 1)),
    "trees.round": T(("tree/broadleaf", "leafGreen", 1)),
    "trees.spruce": T(("tree/spruce-c", "conifer", 1)),
    # trees mixed into town rows (row.trees in the landscape files)
    "town.trees.aspen": T(("tree/poplar", "leafGreen", 2), ("tree/aspen", "leafGreen", 1)),
    "town.trees.banana": T(("plant/banana", "banana", 1)),
    "town.trees.cedar": T(("tree/cedar", "conifer", 1)),
    "town.trees.fir": T(("tree/douglas-fir", "conifer", 1)),
    "town.trees.flame": T(("tree/flame", "flame", 1)),
    "town.trees.palm": T(("tree/areca-palm", "palm", 1), ("tree/coconut", "palm", 1)),
    "town.trees.pine": T(("tree/pine", "pine", 1)),
    "town.trees.round": T(("tree/broadleaf", "leafGreen", 1)),
    # towns by style
    "town": T(("house/highland", None, 1)),
    "town.alpine": T(("house/chalet", None, 1)),
    "town.cape": T(("house/cape-a", None, 3), ("house/cape-b", None, 1), ("house/cape-dutch", None, 1)),
    "town.city": T(("city/block", None, 1)),
    "town.japan": T(("house/japan", None, 6), ("structure/torii", None, 1)),
    "town.lodge": T(("house/lodge", None, 1)),
    "town.tin": T(("house/tin", None, 2), ("house/moshi", None, 1)),
    "city": T(("city/block", None, 3), ("city/highrise", None, 1)),
    # water, air, rails
    "boats": T(("boat/sail", None, 1)),
    "boats.sail": T(("boat/sail", None, 3), ("boat/catamaran", None, 1)),
    "boats.ship": T(("boat/ship", None, 2), ("boat/ferry", None, 1)),
    "kites": T(("cloth/kite", None, 1)),
    "rail": T(("vehicle/railcar", None, 1)),
    "fence": T(("structure/fence", None, 1)),
    "flags": T(("cloth/prayer-flag", None, 4), ("structure/flag-pole", None, 1), ("structure/darchor", None, 1)),
    "headlamps": [],
    # landmarks
    "landmark": T(("rock/cairn", None, 1)),
    "landmark.cairn": T(("rock/cairn", None, 1)),
    "landmark.chorten": T(("structure/chorten", None, 1)),
    "landmark.church": T(("structure/gergeti", None, 1)),
    # flowers and grass
    "flowers": T(("plant/wildflowers", "meadow", 1)),
    "flowers.cotton": T(("plant/cottongrass", "sedge", 1)),
    "flowers.lavender": T(("plant/lavender", "lavender", 1)),
    "flowers.lupine": T(("plant/lupine", "meadow", 1)),
    "flowers.meadow": T(("plant/wildflowers-b", "meadow", 2), ("plant/wildflowers-c", "meadow", 1)),
    "flowers.paintbrush": T(("plant/paintbrush", "meadow", 1)),
    "flowers.wild": T(("plant/wildflowers-a", "meadow", 2), ("plant/wildflowers-c", "meadow", 1)),
    "grass": T(("plant/tussock-a", "tussockGold", 1)),
    "grass.alpine": T(("plant/tussock-b", "snowGrass", 2), ("plant/cottongrass", "sedge", 1)),
    "grass.dry": T(("plant/tussock-c", "ichu", 1)),
    "grass.meadow": T(("plant/tussock-b", "meadow", 2), ("plant/wildflowers-b", "meadow", 1)),
    "grass.moor": T(("plant/tussock-a", "tussockGold", 2), ("shrub/heather", "heather", 1)),
    "grass.tussock": T(("plant/tussock-a", "tussockGold", 2), ("plant/tussock-c", "ichu", 1)),
    # boulders by ground material
    "boulders": T(("rock/boulder", None, 1)),
    "boulders.cinder": T(("rock/lava", None, 2), ("rock/scree", None, 1)),
    "boulders.desert": T(("rock/granite-pile", None, 1), ("rock/boulder-a", None, 1)),
    "boulders.granite": T(("rock/granite-pile", None, 2), ("rock/boulder-c", None, 2), ("rock/boulder-a", None, 1)),
    "boulders.rock": T(("rock/boulder-a", None, 2), ("rock/boulder-b", None, 2), ("rock/scree", None, 1)),
    "boulders.snowfield": T(("rock/snowy", None, 1)),
    "boulders.soil": T(("rock/boulder-b", None, 2), ("rock/scree", None, 1)),
}
# ground and band materials are painted by the renderer; these are optional cover scatters on them
GROUND_COVER = {
    "alpine": T(("plant/tussock-b", "snowGrass", 1)), "cinder": T(("rock/scree", None, 1)), "concrete": [], "desert": T(("shrub/desert-b", "sage", 1)),
    "dry": T(("plant/tussock-c", "ichu", 1)), "farm": T(("shrub/shrub-b", "dryGreen", 1)), "grass": T(("plant/tussock-b", "meadow", 1)),
    "ice": [], "leafDark": T(("shrub/shrub-c", "leafDark", 1)), "meadow": T(("plant/wildflowers-b", "meadow", 1)), "moor": T(("shrub/heather", "heather", 1)),
    "moraine": T(("rock/scree", None, 1)), "rock": T(("rock/scree", None, 1)), "sand": T(("plant/reeds-b", "reed", 1)), "snowfield": T(("rock/snowy", None, 1)),
    "soil": T(("rock/scree", None, 1)), "tussock": T(("plant/tussock-a", "tussockGold", 1)), "wetsand": [],
    "granite": T(("rock/boulder-c", None, 1)), "forest": T(("shrub/shrub-c", "leafDark", 1)), "scrub": T(("shrub/fynbos-a", "fynbos", 1)),
}
for m, rows in GROUND_COVER.items():
    F["ground." + m] = rows
    F["band." + m] = rows
F["ground"] = []
F["band"] = []

# ------------------------------------------------------------------ per peak
P = {}


def place(pid, trees=(), shrubs=(), buildings=(), notes="", kinds=None, seasons=None, tints=None):
    P[pid] = {"trees": [list(t) for t in trees], "shrubs": [list(s) for s in shrubs], "buildings": list(buildings), "notes": notes}
    if kinds:
        P[pid]["kinds"] = {k: [list(r) for r in v] for k, v in kinds.items()}
    if seasons:
        P[pid]["seasons"] = {k: [list(r) for r in v] for k, v in seasons.items()}
    if tints:
        P[pid]["tints"] = tints


TIN_ROOFS = {"roof": ["#2f6fb0", "#3f8a5a", "#c8402e", "#3f8f9a", "#a9a39a"]}
TENTS = {"cloth": ["#e0a630", "#d0582c", "#c8402e", "#2f6fb0", "#3f8a5a"]}
PRAYER = {"cloth": ["#2f6fb0", "#f2eee4", "#c8402e", "#3f8a5a", "#e0b430"]}

place("observation-hill", buildings=["house/station"], notes="McMurdo Station: long low painted buildings (blue, green, tan); dark volcanic scree; no plants.",
      kinds={"town.lodge": T(("house/station", None, 1)), "boulders.cinder": T(("rock/lava", None, 2), ("rock/scree", None, 2))},
      tints={"paint": ["#3a6f9a", "#4f7d54", "#b08850", "#8a4a3a"]})
place("diamond-head", trees=T(("tree/coconut", "palm", 5), ("tree/kiawe", "dryGreen", 2), ("tree/banyan", "leafDark", 1), ("tree/broadleaf-a", "leafGreen", 1), ("tree/frangipani", "leafGreen", 1)),
      buildings=["city/highrise-c"], notes="Waikīkī: coconut palms on the sand, monkeypod and banyan in Kapiʻolani Park, kiawe scrub on Lēʻahi's dry slopes; catamarans off the beach.",
      kinds={"canopy.round": T(("tree/banyan", "leafDark", 1), ("tree/broadleaf-a", "leafGreen", 2), ("tree/kiawe", "dryGreen", 2)), "boats.sail": T(("boat/catamaran", None, 1))})
place("arthurs-seat", trees=T(("tree/broadleaf", "leafGreen", 4), ("tree/birch", "leafGreen", 1)), shrubs=T(("shrub/gorse", "gorse", 4), ("plant/tussock-a", "tussockGold", 1)),
      notes="Calton Hill and Holyrood Park: sycamore, beech and ash below the road, gorse (whin) in yellow flower on the crags.")
place("sigiriya", trees=T(("tree/rainforest", "leafDark", 3), ("tree/banyan", "leafDark", 2), ("tree/mango", "leafDark", 2), ("tree/frangipani", "leafGreen", 1), ("tree/areca-palm", "palm", 1)),
      shrubs=T(("shrub/shrub-c", "leafDark", 2)), notes="Dry-zone forest around Lion Rock, shade trees (mango, banyan, frangipani) and palms in the water gardens.",
      kinds={"canopy.round": T(("tree/rainforest", "leafDark", 3), ("tree/banyan", "leafDark", 1), ("tree/mango", "leafDark", 2))})
place("victoria-peak", trees=T(("tree/rainforest-b", "leafDark", 3), ("tree/banyan", "leafDark", 1)), buildings=["city/highrise", "city/block-c"],
      notes="Victoria Harbour: Central and Admiralty towers; the Star Ferry and ships; secondary forest on the Peak above the towers.",
      kinds={"boats.ship": T(("boat/ferry", None, 2), ("boat/ship", None, 1)), "city": T(("city/highrise", None, 3), ("city/block-c", None, 1))})
place("table-mountain", trees=T(("tree/broadleaf-a", "leafGreen", 1), ("tree/pine-a", "pine", 1)), shrubs=T(("shrub/restio", "fynbos", 3), ("shrub/protea", "fynbos", 2), ("shrub/fynbos-a", "fynbos", 2)),
      buildings=["house/cape-a", "house/cape-b", "house/cape-dutch", "city/block-a", "city/block-b", "city/highrise-d", "structure/crane"],
      notes="City Bowl houses and the CBD; harbour cranes; dune reeds and restios at Bloubergstrand; kitesurfers; fynbos on the lower slopes.",
      kinds={"scatter.shrub": T(("shrub/protea", "fynbos", 1), ("shrub/fynbos-a", "fynbos", 2)), "scatter.restio": T(("shrub/restio", "fynbos", 2), ("plant/reeds-b", "reed", 1))},
      tints={"roof": ["#c8402e", "#8a8f94", "#3f6f8a"], "cloth": ["#e04a3a", "#2f6fb0", "#e0a630", "#3fae8a"]})
place("grouse-mountain", trees=T(("tree/douglas-fir", "conifer", 3), ("tree/cedar", "conifer", 3), ("tree/fir-a", "conifer", 1)), buildings=["house/westcoast"],
      notes="North Shore: Douglas-fir and western redcedar forest; timber houses and low mid-rises on the waterfront; freighters in Burrard Inlet.",
      kinds={"town.cape": T(("house/westcoast", None, 1)), "town.trees.cedar": T(("tree/cedar", "conifer", 1)), "town.trees.fir": T(("tree/douglas-fir", "conifer", 1))})
place("huayna-picchu", trees=T(("tree/rainforest-c", "leafDark", 3), ("tree/tree-fern", "fern", 1)), buildings=["house/inca"],
      notes="Machu Picchu: roofless Inca granite buildings and terraces below cloud forest. The landscape's town.city rows here are ruins.",
      kinds={"town.city": T(("house/inca", None, 1)), "canopy.round": T(("tree/rainforest-c", "leafDark", 3), ("tree/tree-fern", "fern", 1))})
place("ben-nevis", trees=T(("tree/birch", "leafGreen", 3), ("tree/broadleaf", "leafGreen", 2), ("tree/stone-pine-a", "conifer", 0.5)), shrubs=T(("shrub/heather", "heather", 3), ("shrub/gorse", "gorse", 1)),
      buildings=["house/highland"], notes="Corpach and Caol: white harled houses with slate roofs; birch and alder by the water; heather moor on Ben Nevis's flanks. (Scots pine stands in for the stone pine.)",
      kinds={"town": T(("house/highland", None, 1))})
place("mount-batur", trees=T(("plant/banana", "banana", 3), ("tree/banyan", "leafDark", 1), ("tree/coconut", "palm", 1), ("tree/mango", "leafDark", 1)),
      buildings=["house/tin-b"], notes="Toya Bungkah and Trunyan: rendered houses with tin roofs in gardens of banana, coconut and mango; a banyan on the shore; jukung outriggers on the lake.",
      kinds={"town.tin": T(("house/tin-b", None, 1)), "boats.ship": T(("boat/jukung", None, 2), ("boat/rowing", None, 1)), "trees.round": T(("tree/banyan", "leafDark", 1)),
             "canopy.round": T(("tree/mango", "leafDark", 2), ("tree/rainforest-b", "leafDark", 1))}, tints=TIN_ROOFS)
place("hallasan", trees=T(("tree/cryptomeria", "conifer", 2), ("tree/maple", "mapleRed", 2), ("tree/broadleaf", "zelkovaRust", 2), ("tree/zelkova", "mapleOrange", 1)),
      shrubs=T(("plant/silvergrass", "tussockGold", 4)), notes="Sangumburi in autumn: Japanese cedar plantations and broadleaf woods (maple, zelkova, oak) turning; the silver-grass field.",
      kinds={"canopy.cedar": T(("tree/cryptomeria", "conifer", 1)), "trees.cedar": T(("tree/cryptomeria", "conifer", 1)),
             "canopy.round": T(("tree/maple", "mapleRed", 2), ("tree/broadleaf", "zelkovaRust", 2), ("tree/zelkova", "mapleOrange", 1), ("tree/broadleaf", "leafGreen", 1)),
             "grass": T(("plant/silvergrass", "tussockGold", 1))})
place("kosciuszko", shrubs=T(("plant/tussock-b", "snowGrass", 4), ("plant/wildflowers-a", "meadow", 2), ("plant/wildflowers-c", "meadow", 1)),
      notes="Above the treeline: snow grass, billy buttons and snow daisies, granite boulders. No trees (snow gums only lower down).",
      kinds={"boulders.granite": T(("rock/boulder-c", None, 2), ("rock/granite-pile-b", None, 1))})
place("mount-sinai", trees=T(("tree/date-palm", "palmDusty", 1)), shrubs=T(("shrub/desert", "sage", 3)), buildings=["structure/monastery"],
      notes="Bare granite with a few desert shrubs; St Catherine's Monastery and its garden date palms lie below the frame.",
      kinds={"scatter.shrub": T(("shrub/desert", "sage", 1)), "boulders.desert": T(("rock/granite-pile", None, 1), ("rock/boulder-a", None, 1))})
place("half-dome", trees=T(("tree/jeffrey-pine", "pine", 3), ("tree/red-fir", "conifer", 3)), shrubs=T(("shrub/shrub-b", "dryGreen", 1)),
      notes="Glacier Point: Jeffrey pines and red firs on granite; Tenaya Canyon forest below.",
      kinds={"canopy.fir": T(("tree/red-fir", "conifer", 1)), "canopy.pine": T(("tree/jeffrey-pine", "pine", 1)), "scatter.fir": T(("tree/red-fir", "conifer", 1)),
             "scatter.pine": T(("tree/jeffrey-pine", "pine", 1)), "trees.fir": T(("tree/red-fir", "conifer", 1)), "trees.pine": T(("tree/jeffrey-pine", "pine", 1))})
place("nevado-de-toluca", trees=T(("tree/hartweg-pine", "pine", 3), ("tree/eucalyptus", "eucalyptus", 2), ("tree/jacaranda", "jacaranda", 1), ("tree/broadleaf", "leafGreen", 2)),
      buildings=["house/mexico"], notes="Metepec: flat-roofed painted houses with ash, jacaranda and eucalyptus; farmland; Hartweg's pine forest on the volcano.",
      kinds={"canopy.pine": T(("tree/hartweg-pine", "pine", 1)), "town.cape": T(("house/mexico", None, 1)),
             "scatter.round": T(("tree/broadleaf", "leafGreen", 2), ("tree/eucalyptus", "eucalyptus", 1)), "town.trees.round": T(("tree/jacaranda", "jacaranda", 1), ("tree/broadleaf", "leafGreen", 2))},
      tints={"paint": ["#c8504a", "#e0a630", "#3f7f8a", "#7a4fa0", "#e8d8b8"]})
place("rucu-pichincha", trees=T(("tree/eucalyptus", "eucalyptus", 4), ("tree/pine-a", "pine", 2), ("tree/broadleaf", "leafGreen", 1)),
      shrubs=T(("plant/tussock-c", "ichu", 2)), buildings=["house/andean", "city/highrise-d", "city/block-a", "city/block-b"],
      notes="Quito: low-rise blocks, colonial roofs and the north-centre towers; eucalyptus and pine plantations; páramo above.",
      kinds={"town.cape": T(("house/andean", None, 3), ("house/mexico-a", None, 1)), "city": T(("city/highrise-d", None, 2), ("city/block-a", None, 2), ("city/block-b", None, 1)),
             "canopy.round": T(("tree/eucalyptus", "eucalyptus", 1)), "canopy.pine": T(("tree/pine", "pine", 1)), "trees.round": T(("tree/eucalyptus", "eucalyptus", 1))},
      tints={"paint": ["#3f7f8a", "#c8504a", "#e0c060", "#e8d8b8"]})
place("taranaki", trees=T(("tree/podocarp", "conifer", 2), ("tree/tree-fern", "fern", 2), ("tree/broadleaf-b", "leafDark", 2)), shrubs=T(("plant/tussock-d", "tussockRed", 4), ("shrub/shrub-c", "leafDark", 1)),
      notes="Pouākai: red tussock around the tarn, leatherwood scrub, kāmahi and podocarp forest on the lower slopes.",
      kinds={"canopy.cedar": T(("tree/podocarp", "conifer", 1)), "canopy.round": T(("tree/broadleaf-b", "leafDark", 2), ("tree/tree-fern", "fern", 1)),
             "scatter.shrub": T(("shrub/shrub-c", "leafDark", 1), ("plant/tussock-d", "tussockRed", 2)), "grass.tussock": T(("plant/tussock-d", "tussockRed", 1))})
place("villarrica", trees=T(("tree/broadleaf", "leafDark", 3), ("tree/podocarp-b", "conifer", 1)), buildings=["house/chalet-b"],
      notes="Pucón: southern beech (coigüe) forest, timber chalets at the marina, sailing boats on La Poza.",
      kinds={"town.alpine": T(("house/chalet-b", None, 1)), "canopy.round": T(("tree/broadleaf", "leafDark", 1))})
place("teide", shrubs=T(("shrub/retama", "retama", 5), ("plant/tajinaste", "silver", 1)), trees=T(("tree/canary-pine", "pine", 1)),
      notes="Las Cañadas: retama domes on pumice, a few tajinaste spikes, dark lava blocks. Canary pines only on the lower slopes, outside this view.",
      kinds={"scatter.shrub": T(("shrub/retama", "retama", 5), ("plant/tajinaste", "silver", 1)), "boulders.desert": T(("rock/lava", None, 1))})
place("fuji", trees=T(("tree/maple", "leafGreen", 3), ("tree/sakura", "leafGreen", 2), ("tree/zelkova", "leafGreen", 2), ("tree/broadleaf", "leafGreen", 2), ("tree/ginkgo", "leafGreen", 1)),
      shrubs=T(("plant/kochia", "kochiaGreen", 3), ("plant/lavender", "lavender", 3)), buildings=["house/japan", "structure/torii"],
      notes="Lake Kawaguchi: NO evergreens (the user's rule) even where the landscape file says cedar or redpine: maples, cherries, zelkova and ginkgo. Lavender rows and kochia in Oishi Park; houses with kawara roofs; sailboats and hire boats.",
      kinds={"canopy.cedar": T(("tree/zelkova", "leafGreen", 1), ("tree/broadleaf", "leafGreen", 1)), "canopy.round": T(("tree/maple", "leafGreen", 2), ("tree/sakura", "leafGreen", 1), ("tree/broadleaf", "leafGreen", 2)),
             "trees.redpine": T(("tree/zelkova", "leafGreen", 1), ("tree/maple-a", "leafGreen", 1)), "trees.cedar": T(("tree/zelkova", "leafGreen", 1)),
             "town.trees.cedar": T(("tree/ginkgo", "leafGreen", 1), ("tree/zelkova", "leafGreen", 1)), "town.trees.round": T(("tree/maple", "leafGreen", 1), ("tree/sakura", "leafGreen", 1)),
             "boats.sail": T(("boat/sail", None, 3), ("boat/rowing", None, 1))},
      seasons={"spring": T(("tree/sakura", "sakura", 5), ("tree/maple", "leafSpring", 2), ("tree/zelkova", "leafSpring", 2), ("tree/ginkgo", "leafSpring", 1)),
               "summer": T(("tree/maple", "leafGreen", 3), ("tree/sakura", "leafGreen", 2), ("tree/zelkova", "leafGreen", 2), ("tree/ginkgo", "leafGreen", 1)),
               "autumn": T(("tree/maple", "mapleRed", 4), ("tree/maple", "mapleOrange", 2), ("tree/ginkgo", "ginkgoGold", 2), ("tree/zelkova", "zelkovaRust", 2), ("tree/broadleaf", "leafGreen", 1)),
               "winter": T(("tree/zelkova", "zelkovaRust", 1), ("tree/broadleaf", "olive", 1))},
      tints={"paint": ["#c8442e"]})
place("kinabalu", trees=T(("tree/pine", "pine", 3), ("plant/banana", "banana", 2), ("tree/rainforest", "leafDark", 2), ("tree/tree-fern", "fern", 1)),
      buildings=["house/tin-a"], notes="Kundasang: farmed hills, coloured tin roofs, pines on the hill, montane rainforest on Kinabalu's slopes.",
      kinds={"town.tin": T(("house/tin-a", None, 1)), "trees.pine": T(("tree/pine", "pine", 1))}, tints=TIN_ROOFS)
place("toubkal", trees=T(("tree/walnut", "leafGreen", 4), ("tree/juniper", "juniper", 1), ("tree/poplar", "leafGreen", 1)), shrubs=T(("shrub/shrub-b", "dryGreen", 1)),
      buildings=["house/berber"], notes="Imlil and Aroumd: rammed-earth flat-roofed houses stepped up the slope, walnut groves on the valley floor, junipers higher up.",
      kinds={"town.cape": T(("house/berber", None, 1)), "scatter.round": T(("tree/walnut", "leafGreen", 1)), "trees.round": T(("tree/walnut", "leafGreen", 1)),
             "town.trees.round": T(("tree/walnut", "leafGreen", 2), ("tree/poplar", "leafGreen", 1))})
place("mount-whitney", shrubs=T(("shrub/sagebrush", "sage", 5), ("shrub/desert-a", "sage", 1)),
      notes="Alabama Hills: rounded granite tors and sagebrush; no trees in front (the Sierra's pines are far up the slope).",
      kinds={"scatter.shrub": T(("shrub/sagebrush", "sage", 1)), "boulders.granite": T(("rock/granite-pile", None, 3), ("rock/boulder-c", None, 1))})
place("matterhorn", shrubs=T(("plant/cottongrass", "sedge", 3), ("plant/tussock-b", "snowGrass", 2)),
      notes="Riffelsee, above the treeline: cotton grass, alpine grass, boulders, the red Gornergrat railcars.",
      kinds={"rail": T(("vehicle/railcar-a", None, 1), ("vehicle/railcar-b", None, 1))}, tints={"livery": ["#c8402e"]})
place("aoraki", trees=T(("tree/podocarp", "conifer", 4), ("tree/tree-fern", "fern", 2), ("tree/broadleaf-b", "leafDark", 1)),
      notes="Lake Matheson: kahikatea and rimu around the mirror lake, tree ferns at the water's edge.",
      kinds={"canopy.cedar": T(("tree/podocarp", "conifer", 1)), "trees.cedar": T(("tree/podocarp-a", "conifer", 1)), "canopy.round": T(("tree/broadleaf-b", "leafDark", 2), ("tree/tree-fern", "fern", 1))})
place("robson", trees=T(("tree/spruce-c", "conifer", 4), ("tree/fir-a", "conifer", 2), ("tree/aspen", "leafGreen", 2)), shrubs=T(("plant/wildflowers-b", "meadow", 2)),
      notes="Interior spruce and subalpine fir forest, an aspen meadow, the CN mainline with a long red freight, a split-rail fence at the visitor centre.",
      kinds={"rail": T(("vehicle/loco-a", None, 1), ("vehicle/freight-a", None, 6)), "fence": T(("structure/fence-a", None, 2), ("structure/fence-b", None, 1))},
      tints={"livery": ["#c8402e", "#3a3a3a", "#8a4a3a", "#3f6f8a"]})
place("rainier", trees=T(("tree/fir-a", "conifer", 4), ("tree/fir-b", "conifer", 2), ("tree/spruce-c", "coniferBlue", 1)), shrubs=T(("plant/lupine", "meadow", 2), ("plant/paintbrush", "meadow", 2)),
      notes="Reflection Lakes: subalpine fir and mountain hemlock, lupine and paintbrush meadows.",
      kinds={"canopy.spruce": T(("tree/spruce-c", "coniferBlue", 1)), "trees.fir": T(("tree/fir-a", "conifer", 1))})
place("mont-blanc", shrubs=T(("plant/tussock-b", "snowGrass", 3), ("plant/wildflowers-b", "meadow", 1)), buildings=["house/refuge-a"],
      notes="Refuge du Lac Blanc terrace: gneiss boulders, alpine grass; larch and stone pine only far below.")
place("mount-kenya", shrubs=T(("shrub/everlasting", "silver", 3), ("plant/groundsel", "groundsel", 2), ("plant/lobelia", "lobelia", 2), ("plant/tussock-e", "sedge", 3)),
      notes="Mackinder Valley: tussock moorland, everlasting bushes, giant groundsels and giant lobelias (now drawn), moraine boulders.",
      kinds={"scatter.shrub": T(("shrub/everlasting", "silver", 3), ("plant/groundsel", "groundsel", 2), ("plant/lobelia", "lobelia", 2)), "grass": T(("plant/tussock-e", "sedge", 1))})
place("damavand", shrubs=T(("plant/tussock-c", "ichu", 2), ("shrub/desert-a", "sage", 1)),
      notes="Lar valley in summer: bare steppe with grass tussocks and thorn cushions; no trees.", kinds={"grass.alpine": T(("plant/tussock-c", "ichu", 1))})
place("elbrus", notes="Peak of Three Seas: rock and scree only; the pines of the Baksan valley are out of view.")
place("cotopaxi", trees=T(("tree/polylepis", "leafDark", 1)), shrubs=T(("plant/tussock-c", "ichu", 4), ("plant/reeds-a", "reed", 2)),
      notes="Limpiopungo: golden páramo bunchgrass, reed beds at the lagoon, a rare queñua.",
      kinds={"scatter.restio": T(("plant/tussock-c", "ichu", 3), ("plant/reeds-a", "reed", 1)), "grass.tussock": T(("plant/tussock-c", "ichu", 1))})
place("carstensz", shrubs=T(("plant/tussock-a", "tussockGold", 2), ("plant/tussock-e", "sedge", 2)),
      notes="Lakes Valley at 4,200 m: limestone boulders, tussock grass; no trees.", kinds={"boulders.rock": T(("rock/limestone", None, 1))})
place("kazbek", trees=T(("tree/birch", "leafGreen", 4), ("tree/aspen", "leafGreen", 1)), shrubs=T(("plant/wildflowers-b", "meadow", 3)), buildings=["structure/gergeti", "house/tin-c"],
      notes="Gergeti Trinity Church on its hill, the birch wood below it, Gergeti's stone houses with tin roofs, a July meadow.",
      kinds={"canopy.aspen": T(("tree/birch", "leafGreen", 1)), "town.lodge": T(("house/tin-c", None, 1)), "landmark.church": T(("structure/gergeti", None, 1))},
      tints={"roof": ["#a9a39a", "#8a4a3a", "#3f6f8a", "#5a7a4a"]})
place("mount-stanley", trees=T(("tree/giant-heather", "moss", 3)), shrubs=T(("plant/groundsel-b", "groundsel", 2), ("plant/lobelia-b", "lobelia", 1), ("plant/tussock-e", "sedge", 3)),
      notes="Bujuku valley: moss-hung giant heather, giant groundsels and lobelias in the bog, tussock sedge.",
      kinds={"scatter.shrub": T(("tree/giant-heather", "moss", 2), ("plant/groundsel", "groundsel", 2), ("plant/lobelia-b", "lobelia", 1))})
place("ararat", trees=T(("tree/poplar", "leafGreen", 4), ("tree/broadleaf-c", "leafGreen", 1)), buildings=["house/apartment", "house/tin-c", "structure/minaret"],
      notes="Doğubayazıt: apartment blocks with metal roofs, Lombardy poplars, two minarets; dry steppe beyond.",
      kinds={"town.tin": T(("house/apartment", None, 3), ("house/tin-c", None, 2)), "town.trees.aspen": T(("tree/poplar", "leafGreen", 1))},
      tints={"roof": ["#a9a39a", "#8a4a3a", "#c8402e", "#3f6f8a"]})
place("pico-de-orizaba", trees=T(("tree/hartweg-pine", "pine", 3), ("tree/red-fir", "conifer", 1), ("tree/eucalyptus", "eucalyptus", 1), ("tree/broadleaf", "leafGreen", 1)),
      buildings=["house/mexico"], notes="Tlachichuca: flat-roofed houses and trees at the edge of town, farmland, pine and sacred-fir forest on the foothills.",
      kinds={"town.cape": T(("house/mexico", None, 1)), "canopy.pine": T(("tree/hartweg-pine", "pine", 1)), "canopy.fir": T(("tree/red-fir", "conifer", 1))},
      tints={"paint": ["#c8504a", "#e0a630", "#3f7f8a", "#e8d8b8"]})
place("kilimanjaro", trees=T(("plant/banana", "banana", 4), ("tree/mango", "leafDark", 2), ("tree/jacaranda", "jacaranda", 1), ("tree/flame", "flame", 1), ("tree/acacia", "dryGreen", 2), ("tree/areca-palm", "palm", 1)),
      shrubs=T(("shrub/coffee", "coffee", 3), ("shrub/shrub-b", "dryGreen", 1)), buildings=["house/moshi", "structure/church-tower", "structure/minaret"],
      notes="Moshi: tin roofs among banana, mango, jacaranda and flame trees, coffee under the bananas, acacias on the plain, montane forest above; a church tower and a minaret.",
      kinds={"canopy.round": T(("tree/rainforest-b", "leafDark", 3)), "canopy.cedar": T(("tree/juniper-a", "juniper", 1), ("tree/rainforest-b", "leafDark", 2)),
             "town.tin": T(("house/moshi", None, 1)), "trees.palm": T(("tree/areca-palm", "palm", 1), ("tree/coconut-c", "palm", 1))})
place("huayna-potosi", shrubs=T(("plant/tussock-c", "ichu", 4)), notes="Laguna Milluni: ichu bunchgrass and rust-stained stones; no trees.",
      kinds={"grass": T(("plant/tussock-c", "ichu", 1))})
place("ama-dablam", trees=T(("tree/himalayan-fir", "conifer", 3), ("tree/rhododendron", "leafDark", 2), ("tree/juniper", "juniper", 1), ("tree/birch", "leafGreen", 1)),
      shrubs=T(("tree/juniper-c", "juniper", 2), ("tree/rhododendron-b", "leafDark", 1)), buildings=["house/lodge", "structure/chorten", "structure/darchor"],
      notes="Tengboche: fir, rhododendron and birch forest, lodges with blue and green tin roofs, the whitewashed chorten, prayer flags.",
      kinds={"canopy.fir": T(("tree/himalayan-fir", "conifer", 1)), "canopy.round": T(("tree/rhododendron", "leafDark", 2), ("tree/birch", "leafGreen", 1)),
             "trees.fir": T(("tree/himalayan-fir", "conifer", 1)), "scatter.round": T(("tree/rhododendron-b", "leafDark", 1), ("tree/juniper-c", "juniper", 1))},
      tints={**TIN_ROOFS, **PRAYER})
place("vinson", notes="Nimitz Glacier: ice and rock, nothing living; at most a snow-capped boulder.")
place("denali", trees=T(("tree/spruce-d", "conifer", 3), ("tree/spruce-e", "conifer", 2), ("tree/spruce-c", "conifer", 1)), shrubs=T(("shrub/shrub-b", "dryGreen", 2), ("plant/tussock-a", "tussockGold", 1)),
      notes="Wonder Lake lowlands: thin black and white spruce taiga, dwarf birch and willow tundra.",
      kinds={"scatter.spruce": T(("tree/spruce-d", "conifer", 2), ("tree/spruce-e", "conifer", 2)), "trees.spruce": T(("tree/spruce-d", "conifer", 1))})
place("ojos-del-salado", notes="Laguna Verde: bare volcanic slopes and salt; no plants.")
place("aconcagua", shrubs=T(("plant/tussock-c", "ichu", 3), ("shrub/desert-b", "sage", 1)), notes="Horcones: coirón tussocks and low cushion shrubs between moraine stones.")
place("manaslu", trees=T(("tree/blue-pine", "pine", 3), ("tree/himalayan-fir", "conifer", 3), ("tree/rhododendron", "leafDark", 1)),
      buildings=["house/lodge", "structure/chorten", "structure/darchor"], notes="Lho: blue pine and fir forest, stone lodges with coloured tin roofs, a chorten and prayer flags.",
      kinds={"canopy.pine": T(("tree/blue-pine", "pine", 1)), "canopy.fir": T(("tree/himalayan-fir", "conifer", 1)), "trees.pine": T(("tree/blue-pine", "pine", 1)),
             "trees.fir": T(("tree/himalayan-fir", "conifer", 1))}, tints={**TIN_ROOFS, **PRAYER})
place("cho-oyu", shrubs=T(("plant/tussock-a", "tussockGold", 1)), buildings=["house/tibetan", "structure/darchor"],
      notes="Tingri: whitewashed flat-roofed Tibetan houses, darchor poles and prayer flags on the open plateau; no trees.",
      kinds={"town.cape": T(("house/tibetan", None, 1))}, tints=PRAYER)
place("k2", buildings=["tent/dome", "tent/tunnel", "tent/mess"], notes="Concordia: moraine, a summit-style cairn, expedition tents of the camp; no plants.",
      kinds={"boulders.rock": T(("rock/scree", None, 2), ("rock/boulder-a", None, 1))}, tints=TENTS)
place("everest", buildings=["rock/cairn"], notes="Kala Patthar: no trees; boulders, the summit cairn and prayer flags strung over the rocks.",
      kinds={"boulders.rock": T(("rock/boulder", None, 2), ("rock/scree", None, 1))}, tints=PRAYER)


def check(data):
    root = os.path.join(REPO, "assets", "scenery")
    names = [os.path.relpath(p, root)[:-4] for p in glob.glob(os.path.join(root, "*", "*.svg"))]
    errs = []

    def chk_rows(where, rows):
        for r in rows:
            prefix = r[0] if isinstance(r, list) else r
            if not any(n.startswith(prefix) for n in names):
                errs.append(f"{where}: no asset matches '{prefix}'")
            if isinstance(r, list) and len(r) > 1 and r[1] is not None and r[1] not in data["leaf"]:
                errs.append(f"{where}: unknown leaf key '{r[1]}'")

    for b, v in data["biomes"].items():
        chk_rows(f"biomes.{b}.trees", v["trees"])
        chk_rows(f"biomes.{b}.shrubs", v["shrubs"])
    for pid, v in data["places"].items():
        chk_rows(f"places.{pid}.trees", v["trees"])
        chk_rows(f"places.{pid}.shrubs", v["shrubs"])
        chk_rows(f"places.{pid}.buildings", v["buildings"])
        for k, rows in v.get("kinds", {}).items():
            chk_rows(f"places.{pid}.kinds.{k}", rows)
            if k not in data["features"]:
                errs.append(f"places.{pid}.kinds: '{k}' is not a feature key")
        for k, rows in v.get("seasons", {}).items():
            chk_rows(f"places.{pid}.seasons.{k}", rows)
    for k, rows in data["features"].items():
        chk_rows(f"features.{k}", rows)
    for name in names:
        txt = open(os.path.join(root, name + ".svg")).read()
        import re
        for attr, table in (("data-leaf", data["leaf"]), ("data-flower", data["flower"])):
            m = re.search(attr + r'="([^"]+)"', txt)
            if m and m.group(1) not in table:
                errs.append(f"{name}: {attr} '{m.group(1)}' has no colours")
    # coverage: peaks, biomes, feature types and kinds
    cat = json.load(open(os.path.join(REPO, "extension", "data", "catalog.json")))
    peaks = {m["id"]: m["biome"] for m in cat["mountains"]}
    missing_peaks = sorted(set(peaks) - set(data["places"]))
    missing_biomes = sorted(set(peaks.values()) - set(data["biomes"]))
    needed = set()
    for fn in glob.glob(os.path.join(REPO, "extension", "data", "landscapes", "*.json")):
        L = json.load(open(fn))
        for f in L.get("features", []):
            t = f["type"]
            needed.add(t)
            for key in ("kind", "style", "material"):
                v = f.get(key)
                for x in (v if isinstance(v, list) else [v] if v else []):
                    needed.add(f"{t}.{x}")
            if t == "trees":
                for a in f.get("at", []):
                    if len(a) > 3:
                        needed.add(f"trees.{a[3]}")
            if t == "town":
                for r in f.get("rows", []):
                    for x in r.get("trees", []):
                        needed.add(f"town.trees.{x}")
            if t in ("boats",):
                for x in (f.get("kind") if isinstance(f.get("kind"), list) else [f.get("kind")]):
                    needed.add(f"boats.{x}")
    missing_feats = sorted(needed - set(data["features"]))
    report = {"peaks": len(peaks), "places": len(data["places"]), "missingPeaks": missing_peaks, "missingBiomes": missing_biomes,
              "featureKeysNeeded": len(needed), "missingFeatures": missing_feats, "errors": errs}
    return report


def main():
    data = {"schema": 1,
            "note": "Mapping from biome, peak and landscape feature to scenery assets. Rows are [assetPrefix, leafKey, weight]; an assetPrefix matches every variant whose name starts with it. "
                    "Look up a feature as places.<peak>.kinds['<type>.<kind>'] first, then features['<type>.<kind>'], then features['<type>']. "
                    "Seasons (where given) replace places.<peak>.trees for that season. tints give per-instance colours for tinted materials (data-tint).",
            "biomes": BIOMES, "places": P, "features": F, "leaf": LEAF, "flower": FLOWER,
            "assetLeaf": {"tree/broadleaf": "leafGreen", "tree/maple": "leafGreen", "tree/sakura": "sakura", "tree/ginkgo": "leafGreen",
                          "tree/jacaranda": "jacaranda", "tree/flame": "flame", "tree/mango": "leafDark", "tree/acacia": "dryGreen",
                          "plant/banana": "banana"},
            "assetLeafNote": "Default leaf keys for the v1/v2 assets, which predate data-leaf. v3 assets carry data-leaf (and data-flower) themselves."}
    with open(OUT, "w") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)
        f.write("\n")
    rep = check(data)
    print(json.dumps(rep, indent=1))
    ok = not (rep["missingPeaks"] or rep["missingBiomes"] or rep["missingFeatures"] or rep["errors"])
    print("COVERAGE OK" if ok else "COVERAGE FAILED")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
