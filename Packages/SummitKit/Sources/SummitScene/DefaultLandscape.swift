import Foundation
import SummitCore

/// A landscape for a mountain without a hand-placed one (custom mountains), from its
/// biome (port of `defaultLandscape` in extension/lib/landscape.js).
public enum DefaultLandscape {
    static let nearMaterial: [String: String] = [
        "conifer": "forest", "alpine": "alpine", "glacier": "moraine", "granite": "granite", "savanna": "savanna",
        "fynbos": "scrub", "desert": "desert", "rainforest": "rainforest", "volcanic": "ash", "polar": "snowfield",
        "temperate": "leaf", "highland": "moor",
    ]
    static let groundMaterial: [String: String] = [
        "conifer": "meadow", "alpine": "alpine", "glacier": "moraine", "granite": "granite", "savanna": "dry", "fynbos": "scrub",
        "desert": "desert", "rainforest": "leafDark", "volcanic": "cinder", "polar": "snowfield", "temperate": "meadow", "highland": "moor",
    ]

    public static func make(for m: Mountain) -> Landscape {
        let biome = m.biome
        let water = m.water?.y
        let near = m.layers.last?.ridge ?? [Double](repeating: 700, count: 401)
        let nearMin = near.min() ?? 700
        let snowline: Double = m.snow != nil ? (biome == "glacier" ? 0.62 : biome == "alpine" ? 0.42 : 0.3) : 0
        let groundY: Double = water != nil ? 868 : 846
        var f: [JSONValue] = []
        func n(_ v: Double) -> JSONValue { .number(v) }
        func s(_ v: String) -> JSONValue { .string(v) }
        func arr(_ v: [Double]) -> JSONValue { .array(v.map(n)) }
        func add(_ o: [String: JSONValue]) { f.append(.object(o)) }
        switch biome {
        case "conifer":
            add(["type": s("canopy"), "layer": s("near"), "kind": .array([s("spruce"), s("fir")]), "size": arr([12, 24]), "rows": n(3)])
            if water == nil { add(["type": s("scatter"), "kind": s("spruce"), "y": arr([nearMin + 60, 800]), "count": n(14), "size": arr([16, 34])]) }
        case "granite":
            add(["type": s("canopy"), "layer": s("near"), "kind": .array([s("pine"), s("fir")]), "size": arr([12, 22]), "rows": n(2)])
        case "savanna":
            add(["type": s("canopy"), "layer": s("near"), "kind": s("round"), "size": arr([8, 14]), "rows": n(2), "under": s("rainforest")])
            add(["type": s("scatter"), "kind": s("acacia"), "y": arr([nearMin + 50, 820]), "count": n(12), "size": arr([16, 40])])
        case "fynbos":
            add(["type": s("scatter"), "kind": .array([s("shrub"), s("restio")]), "y": arr([nearMin + 30, 840]), "count": n(40), "size": arr([5, 14])])
        case "alpine":
            add(["type": s("scatter"), "kind": s("fir"), "y": arr([nearMin + 40, nearMin + 120]), "count": n(10), "size": arr([10, 18])])
        case "desert":
            add(["type": s("scatter"), "kind": s("shrub"), "y": arr([nearMin + 40, 840]), "count": n(16), "size": arr([4, 9])])
        case "rainforest":
            add(["type": s("canopy"), "layer": s("near"), "kind": s("round"), "size": arr([10, 18]), "rows": n(3), "under": s("rainforest")])
            add(["type": s("scatter"), "kind": .array([s("palm"), s("banana")]), "y": arr([nearMin + 60, 820]), "count": n(8), "size": arr([24, 44])])
        case "temperate":
            add(["type": s("canopy"), "layer": s("near"), "kind": .array([s("round"), s("aspen")]), "size": arr([10, 18]), "rows": n(2)])
        case "highland", "volcanic":
            add(["type": s("scatter"), "kind": s("shrub"), "y": arr([nearMin + 40, 840]), "count": n(biome == "highland" ? 10 : 6), "size": arr([4, 8])])
        default:
            break
        }
        if m.params?.village == true {
            let style = ["savanna": "tin", "glacier": "lodge", "desert": "tin", "fynbos": "cape", "rainforest": "tin", "polar": "lodge", "highland": "lodge"][biome] ?? "alpine"
            let y = water.map { $0 - 2 } ?? max(nearMin + 50, 700)
            add(["type": s("town"), "style": s(style), "from": n(180), "to": n(1420), "haze": n(0.05),
                 "rows": .array([.object(["y": n(y), "h": arr([6, 10]), "density": n(0.75)])])])
        }
        let ground = groundMaterial[biome] ?? "meadow"
        add(["type": s("ground"), "front": .bool(true), "y": n(groundY), "amp": n(10), "edges": n(30), "material": s(ground)])
        if ["alpine", "glacier", "granite", "highland", "volcanic", "polar"].contains(biome) {
            add(["type": s("boulders"), "front": .bool(true), "material": s(biome == "granite" ? "granite" : "rock"),
                 "at": .array([arr([150, groundY + 30, 16]), arr([1460, groundY + 24, 22]), arr([1330, groundY + 36, 10])])])
        }
        if biome == "conifer" {
            add(["type": s("trees"), "front": .bool(true), "kind": s("spruce"), "at": .array([arr([60, 906, 150]), arr([140, 908, 110]), arr([1530, 906, 140])])])
        }
        if biome == "savanna" {
            add(["type": s("trees"), "front": .bool(true), "kind": s("acacia"), "at": .array([arr([1440, groundY + 12, 120])])])
        }
        if biome == "conifer" || biome == "alpine" {
            add(["type": s("flowers"), "front": .bool(true), "kind": s("meadow"), "y": arr([groundY + 10, 900]), "count": n(120)])
        }
        if ["savanna", "conifer", "alpine"].contains(biome) {
            add(["type": s("grass"), "front": .bool(true), "material": s(ground), "count": n(30)])
        }
        return Landscape(fields: ["near": s(nearMaterial[biome] ?? "forest"), "snowline": n(snowline), "features": .array(f)])
    }
}
