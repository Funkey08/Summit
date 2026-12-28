"""Japan detail kit sheet (g-details-a c2): every kit_japan.py element on one strip, noon and night, so builders
porting it (or the user) can see the parts on their own.

    nice uv run --with numpy --with pillow --with skia-python python kit_japan_sheet.py <out_dir>
Writes <out_dir>/g-details-a-kit-japan-noon.png and -night.png (pass the run's media dir; there is no default).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import kit_japan as kj  # noqa: E402
from poster import Svg, path, rasterise  # noqa: E402

INK = {
    "noon": dict(sky="#9ec3e6", ground="#c9a35c", maple=["#e0763e", "#c4482c", "#8e2a24", "#5a1c20"], trunk=["#6a4a3c", "#33221e"],
                 cherry=["#fbe0e4", "#f0b4c0", "#b77a92", "#6a4a52"], ctrunk=["#5c4040", "#2e1e22"],
                 verm=["#d8492c", "#b8381f", "#86281c"], roof=["#5c6070", "#3c3e4c"], deep="#262630",
                 stone=["#b4ad98", "#8f8a7a", "#6c6758", "#4c4840"], wood=["#c8a878", "#8a6644", "#5a3e2a"],
                 plaster=["#f2ece0", "#c4c2c8"], timber="#3a2c28", tile=["#8e94a2", "#6c7282", "#4a5060"],
                 reed="#6a5a32", reed2="#3e3424", grass="#dcc79a", plume="#f2ead6", coat="#2e3e66", hat="#c8b078",
                 kochia=["#e0603e", "#b83a30", "#7e2428", "#4e2a22"], win=None, refl="#1a3a66", top="#4a4a58"),
    "night": dict(sky="#1a1d55", ground="#1c1a3e", maple=["#5a3c6a", "#41295a", "#2c1c46", "#1a1232"], trunk=["#3c3060", "#120a1c"],
                  cherry=["#8a84ba", "#635d98", "#433e76", "#1c1a42"], ctrunk=["#3a3462", "#120a1c"],
                  verm=["#6a3a5a", "#4c2a4a", "#2e1a38"], roof=["#3a3c6a", "#22244a"], deep="#0c0b24",
                  stone=["#5a5a90", "#3a3a6c", "#26264e", "#161638"], wood=["#4a4472", "#2e2a54", "#1c1a3c"],
                  plaster=["#8c8cc0", "#4e4e84"], timber="#14122e", tile=["#4a4c80", "#33356a", "#22244e"],
                  reed="#16163a", reed2="#0c0b24", grass="#3a3868", plume="#8f8cc0", coat="#20224a", hat="#4a4672",
                  kochia=["#4a2e5a", "#361f4a", "#24143a", "#120a24"], win="#ffcf6a", refl="#0a0c2a", top="#24244a"),
}


def build(mode, W=1600, H=520):
    J = INK[mode]
    L = 1 if mode == "night" else -1
    s = Svg(W, H)
    s.rect(0, 0, W, H, J["sky"])
    s.p(path([(0, 420), (W, 420), (W, H), (0, H)]), J["ground"])
    kj.cherry(s, 120, 430, 300, J["cherry"], J["ctrunk"], 1, L, spread=1.5, n_limbs=7, droop=0.3)
    kj.momiji(s, 420, 430, 260, J["maple"], J["trunk"], 2, L, tiers=5, spread=1.6)
    kj.pagoda(s, 650, 430, 200, J["verm"], J["roof"], J["deep"], L, light=J["win"])
    HK = dict(plaster=J["plaster"], timber=J["timber"], tile=J["tile"], deep=J["deep"])
    kj.minka(s, 760, 430, 130, HK, 3, L, light=J["win"], storeys=2)
    kj.minka(s, 930, 430, 80, HK, 4, L, light=J["win"])
    kj.torii(s, 1110, 430, 150, J["verm"], J["deep"], L, top=J["top"])
    kj.toro(s, 1250, 430, 120, J["stone"], 5, L, light=J["win"])
    kj.kochia(s, 1330, 440, 22, J["kochia"], 6, L)
    kj.susuki(s, 1400, 460, 120, J["grass"], J["plume"], J["reed"], 7, n=9)
    kj.reeds(s, 1440, 1590, lambda x: 430, J["reed"], J["reed2"], 8, h=(20, 44))
    kj.shore_stones(s, 1000, 1240, lambda x: 470, J["stone"], 9, size=(10, 16))
    kj.rowboat(s, 1500, 500, 80, J["wood"], J["deep"], 10, -1, rower=(J["coat"], J["hat"]), refl=J["refl"])
    kj.walker(s, 1020, 436, 60, J["coat"], J["deep"], J["deep"], "#e8c09a", L, -1, parasol=("#c8402a", J["verm"][2]))
    kj.walker(s, 1060, 438, 56, "#8a6a8a", "#5a4a66", J["deep"], "#e8c09a", L, -1, towel=J["plaster"][0])
    return s.text()


if __name__ == "__main__":
    out = sys.argv[1]
    for mode in ("noon", "night"):
        p = rasterise(build(mode), 1600, 520, 1600, 520, f"{out}/g-details-a-kit-japan-{mode}.png")
        print(p)
