import Foundation

/// Maps landscape vocabulary (tree kinds, town styles, landmarks, boats, rocks, biomes)
/// onto asset families. Order of lookup for a key:
/// 1. regional overrides (real local species: no evergreens around Lake Kawaguchi),
/// 2. `assets/scenery/biomes.json` (`features[key]`, or `biomes[biome][role]`),
/// 3. the built-in table below,
/// 4. the built-in fallback chain.
/// Choices whose asset family does not exist are dropped; an empty result means "skip".
public struct FeatureMapping: Sendable {
    public let assets: AssetLibrary
    public let mountainID: String
    public let biome: String
    public let season: Season
    public let latitude: Double

    public init(assets: AssetLibrary, mountainID: String, biome: String, season: Season, latitude: Double) {
        self.assets = assets
        self.mountainID = mountainID
        self.biome = biome
        self.season = season
        self.latitude = latitude
    }

    var tropical: Bool { abs(latitude) < 24 || ["rainforest", "savanna"].contains(biome) }

    /// Asset families for a tree or plant kind from the landscape vocabulary
    /// (`fir`, `spruce`, `cedar`, `pine`, `redpine`, `round`, `flame`, `jacaranda`,
    /// `blossom`, `aspen`, `acacia`, `palm`, `banana`, `shrub`, `kochia`, `restio`).
    public func trees(_ kind: String, role: String = "trees") -> [AssetChoice] {
        if let r = regional(kind, role: role), !r.isEmpty { return r }
        if let m = assets.mapping {
            if let place = m.places[mountainID] {
                for key in ["\(role).\(kind)", "tree.\(kind)", "scatter.\(kind)", "plant.\(kind)", kind] {
                    if let c = place[key] { let a = assets.available(c.map(seasonal)); if !a.isEmpty { return a } }
                }
            }
            for key in ["tree.\(kind)", "scatter.\(kind)", "plant.\(kind)", kind] {
                if let c = m.features[key] { let a = assets.available(c.map(seasonal)); if !a.isEmpty { return a } }
            }
        }
        if let local = Self.localTrees[mountainID]?[kind] {
            let a = assets.available(local)
            if !a.isEmpty { return a }
        }
        let built = assets.available(Self.treeTable(kind, season: season, tropical: tropical))
        if !built.isEmpty { return built }
        for alt in Self.fallbacks[kind] ?? [] {
            let a = assets.available(Self.treeTable(alt, season: season, tropical: tropical))
            if !a.isEmpty { return a }
        }
        return []
    }

    /// The biome's own tree mix (custom mountains, canopy kinds without a mapping).
    public func biomeTrees(role: String = "trees") -> [AssetChoice] {
        if let m = assets.mapping, let c = m.biomes[biome]?[role] {
            let a = assets.available(c.map(seasonal))
            if !a.isEmpty { return a }
        }
        let kinds = Self.biomeKinds[biome] ?? ["round"]
        return kinds.flatMap { trees($0) }
    }

    /// House families for a town style (`japan`, `tin`, `cape`, `city`, `lodge`, `alpine`).
    public func houses(_ style: String) -> [AssetChoice] {
        if let m = assets.mapping {
            if let place = m.places[mountainID] {
                for key in ["town.\(style)", "house.\(style)", "town"] {
                    if let c = place[key] { let a = assets.available(c); if !a.isEmpty { return a } }
                }
            }
            for key in ["town.\(style)", "house.\(style)"] {
                if let c = m.features[key] { let a = assets.available(c); if !a.isEmpty { return a } }
            }
        }
        if let local = Self.localHouses[mountainID] {
            let a = assets.available(local.map { AssetChoice($0) })
            if !a.isEmpty { return a }
        }
        let own = assets.available((Self.houseTable[style] ?? []).map { AssetChoice($0) })
        if !own.isEmpty { return own }
        // any house, recoloured for the style by ``houseTints``
        for alt in ["tin", "cape", "lodge", "alpine", "japan", "city"] where alt != style {
            let a = assets.available((Self.houseTable[alt] ?? []).map { AssetChoice($0) })
            if !a.isEmpty { return a }
        }
        return Self.anyFamily(assets, "house/")
    }

    /// Landmarks (`minaret`, `church`, `stadium`, `cairn`, `chorten`).
    public func landmark(_ kind: String) -> [AssetChoice] {
        // Kazbek's church is the Gergeti Trinity Church
        if mountainID == "kazbek" && kind == "church" {
            let g = lookup(["landmark.gergeti"], ["structure/gergeti"])
            if !g.isEmpty { return g }
        }
        return lookup(["landmark.\(kind)", "structure.\(kind)"], Self.landmarkTable[kind] ?? [])
    }

    /// Fence segments.
    public func fences() -> [AssetChoice] { lookup(["fence", "structure.fence"], ["structure/fence"]) }

    /// Boats (`sail`, `ship`).
    public func boat(_ kind: String) -> [AssetChoice] {
        lookup(["boats.\(kind)", "boat.\(kind)"], Self.boatTable[kind] ?? [])
    }

    /// Rocks for a ground material.
    public func rocks(_ material: String) -> [AssetChoice] {
        lookup(["boulders.\(material)", "boulders", "rock.\(material)"], ["rock/boulder", "rock/stone", "rock/rock"])
    }

    /// Flower plants for a flower kind (`lavender`, `lupine`, `paintbrush`, `cotton`, `meadow`, `wild`).
    public func flowers(_ kind: String) -> [AssetChoice] {
        let families: [String] = [
            "meadow": ["plant/wildflowers"], "wild": ["plant/wildflowers"], "cotton": ["plant/cottongrass"],
        ][kind] ?? []
        return lookup(["flowers.\(kind)", "plant.\(kind)"], ["plant/\(kind)", "flower/\(kind)"] + families)
    }

    /// Prayer-flag poles.
    public func flagPoles() -> [AssetChoice] {
        lookup(["flags.pole", "structure.flagpole"], ["structure/flag-pole", "structure/flagpole", "structure/pole"])
    }

    /// Prayer flags.
    public func prayerFlags() -> [AssetChoice] {
        lookup(["flags.cloth", "cloth.prayerflag"], ["cloth/prayer-flag", "cloth/flag"])
    }

    /// City towers (CBD), when designed.
    public func towers() -> [AssetChoice] {
        lookup(["city.tower", "city"], ["house/tower", "building/tower", "structure/tower", "house/highrise", "building/highrise"])
    }

    /// Grass tufts as assets (static clumps; the theme adds swaying blades).
    public func grassTufts(_ material: String) -> [AssetChoice] {
        let local = mountainID == "fuji" ? ["plant/silvergrass"] : []
        let byMaterial: [String] = ["tussock", "moor", "dry", "alpine", "soil"].contains(material) ? ["plant/tussock"] : ["plant/tussock", "plant/grass"]
        return lookup(["grass.\(material)", "grass"], local + byMaterial)
    }

    func lookup(_ keys: [String], _ builtIn: [String]) -> [AssetChoice] {
        if let m = assets.mapping {
            if let place = m.places[mountainID] {
                for key in keys {
                    if let c = place[key] { let a = assets.available(c); if !a.isEmpty { return a } }
                }
            }
            for key in keys {
                if let c = m.features[key] { let a = assets.available(c); if !a.isEmpty { return a } }
            }
        }
        return assets.available(builtIn.map { AssetChoice($0) })
    }

    func seasonal(_ c: AssetChoice) -> AssetChoice {
        // a mapping may name a season-dependent leaf ("auto", "seasonal") or a per-season key "spring:fresh|autumn:mapleRed"
        guard let t = c.tint else { return c }
        if t.contains(":") {
            var out = c
            out.tint = nil
            for part in t.split(separator: "|") {
                let kv = part.split(separator: ":")
                if kv.count == 2, kv[0] == season.rawValue { out.tint = String(kv[1]) }
            }
            return out
        }
        if t == "auto" || t == "seasonal" {
            var out = c
            out.tint = Self.seasonalLeaf(season, tropical: tropical)
            return out
        }
        return c
    }

    // MARK: regional overrides

    func regional(_ kind: String, role: String) -> [AssetChoice]? {
        switch mountainID {
        case "fuji":
            // Lake Kawaguchi: no evergreens. The landscape still lists cedar and red pine;
            // draw the real lakeside trees (maples, cherries, ginkgo, zelkova) by season.
            if ["cedar", "redpine", "pine", "fir", "spruce", "round", "blossom"].contains(kind) {
                return assets.available(Self.kawaguchiShore(season))
            }
            if kind == "kochia" {
                let k = assets.available([AssetChoice("plant/kochia", season == .autumn ? "kochiaAutumn" : "kochia")])
                return k.isEmpty ? nil : k
            }
        case "kilimanjaro":
            // the montane forest belt: deep green broadleaf crowns; village gardens: mango, jacaranda, flame trees
            if kind == "cedar" || (kind == "round" && role == "canopy") {
                return assets.available([AssetChoice("tree/broadleaf", "deep", 2), AssetChoice("tree/broadleaf", "green", 1), AssetChoice("tree/mango", "mango", 1)])
            }
            if kind == "round" {
                return assets.available([AssetChoice("tree/mango", "mango", 4.5), AssetChoice("tree/jacaranda", "jacaranda", 2.7),
                                         AssetChoice("tree/flame", "flame", 1.8), AssetChoice("tree/broadleaf", "green", 1)])
            }
        default:
            break
        }
        return nil
    }

    /// Lake Kawaguchi shore trees by season (assets-v1 board `SHORE`).
    static func kawaguchiShore(_ s: Season) -> [AssetChoice] {
        switch s {
        case .spring:
            return [AssetChoice("tree/sakura", "sakura", 5), AssetChoice("tree/broadleaf", "fresh", 3), AssetChoice("tree/maple", "fresh", 1.5), AssetChoice("tree/ginkgo", "fresh", 0.6)]
        case .summer:
            return [AssetChoice("tree/broadleaf", "green", 4), AssetChoice("tree/broadleaf", "deep", 1.5), AssetChoice("tree/maple", "green", 1.6),
                    AssetChoice("tree/maple", "mapleNomura", 1), AssetChoice("tree/sakura", "deep", 1.6), AssetChoice("tree/ginkgo", "green", 0.8)]
        case .autumn:
            return [AssetChoice("tree/maple", "mapleRed", 3), AssetChoice("tree/maple", "mapleOrange", 2.4), AssetChoice("tree/ginkgo", "ginkgo", 1.4),
                    AssetChoice("tree/broadleaf", "zelkovaAutumn", 2), AssetChoice("tree/broadleaf", "green", 1), AssetChoice("tree/sakura", "sakuraAutumn", 1.4)]
        case .winter:
            return [AssetChoice("tree/broadleaf", "winterBare", 3), AssetChoice("tree/maple", "winterBare", 2), AssetChoice("tree/sakura", "winterBare", 1.5),
                    AssetChoice("tree/ginkgo", "winterBare", 0.6)]
        }
    }

    static func seasonalLeaf(_ s: Season, tropical: Bool) -> String {
        if tropical { return "green" }
        switch s {
        case .spring: return "fresh"
        case .summer: return "green"
        case .autumn: return "zelkovaAutumn"
        case .winter: return "winterBare"
        }
    }

    // MARK: built-in tables

    /// Real local species per view (used when biomes.json has no `places` entry).
    public static let localTrees: [String: [String: [AssetChoice]]] = {
        let himalaya: [String: [AssetChoice]] = [
            "fir": [AssetChoice("tree/himalayan-fir", "conifer", 3), AssetChoice("tree/blue-pine", "pine", 1)],
            "spruce": [AssetChoice("tree/himalayan-fir", "conifer", 3)], "pine": [AssetChoice("tree/blue-pine", "pine", 3)],
            "round": [AssetChoice("tree/rhododendron", "deep", 2), AssetChoice("tree/himalayan-fir", "conifer", 1)],
            "shrub": [AssetChoice("tree/juniper", "juniper", 2), AssetChoice("tree/rhododendron", "deep", 1)],
        ]
        let sierra: [String: [AssetChoice]] = [
            "pine": [AssetChoice("tree/jeffrey-pine", "pine", 3)], "fir": [AssetChoice("tree/red-fir", "conifer", 3), AssetChoice("tree/fir", "conifer", 1)],
        ]
        let eastAfrica: [String: [AssetChoice]] = [
            "shrub": [AssetChoice("plant/groundsel", nil, 2), AssetChoice("plant/lobelia", nil, 1.5), AssetChoice("tree/giant-heather", "olive", 1)],
        ]
        let mexico: [String: [AssetChoice]] = ["pine": [AssetChoice("tree/hartweg-pine", "pine", 3)], "fir": [AssetChoice("tree/hartweg-pine", "pine", 1), AssetChoice("tree/fir", "conifer", 1)]]
        let andes: [String: [AssetChoice]] = ["shrub": [AssetChoice("tree/polylepis", "olive", 1), AssetChoice("plant/tussock", nil, 2)]]
        let nz: [String: [AssetChoice]] = ["round": [AssetChoice("tree/podocarp", "deep", 2), AssetChoice("tree/broadleaf", "deep", 1)], "fir": [AssetChoice("tree/podocarp", "deep", 1)]]
        let tropicsIsland: [String: [AssetChoice]] = [
            "round": [AssetChoice("tree/rainforest", "deep", 3), AssetChoice("tree/banyan", "deep", 1), AssetChoice("tree/frangipani", "green", 0.6), AssetChoice("tree/mango", "mango", 1)],
            "palm": [AssetChoice("tree/coconut", "palm", 3), AssetChoice("tree/areca-palm", "palm", 1)],
        ]
        return [
            "everest": himalaya, "ama-dablam": himalaya, "manaslu": himalaya, "cho-oyu": himalaya, "k2": himalaya,
            "mount-whitney": sierra, "half-dome": sierra,
            "kilimanjaro": eastAfrica, "mount-kenya": eastAfrica, "mount-stanley": eastAfrica,
            "nevado-de-toluca": mexico, "pico-de-orizaba": mexico,
            "huayna-potosi": andes, "cotopaxi": andes, "rucu-pichincha": andes,
            "aoraki": nz, "taranaki": nz,
            "sigiriya": tropicsIsland, "kinabalu": tropicsIsland, "mount-batur": tropicsIsland,
            "diamond-head": ["round": [AssetChoice("tree/kiawe", "dry", 2), AssetChoice("tree/rainforest", "deep", 1)], "palm": [AssetChoice("tree/coconut", "palm", 1)]],
            "teide": ["pine": [AssetChoice("tree/canary-pine", "pine", 1)], "shrub": [AssetChoice("plant/tajinaste", nil, 1), AssetChoice("plant/retama", nil, 2)]],
            "kosciuszko": ["round": [AssetChoice("tree/eucalyptus", "eucalyptus", 1)]],
            "aconcagua": ["shrub": [AssetChoice("plant/cardon", nil, 1), AssetChoice("plant/tussock", nil, 2)]],
            "ojos-del-salado": ["shrub": [AssetChoice("plant/cardon", nil, 1), AssetChoice("plant/tussock", nil, 2)]],
            "victoria-peak": tropicsIsland,
        ]
    }()

    /// The built-in tree table (asset family, leaf palette, weight) for a kind.
    public static func treeTable(_ kind: String, season: Season, tropical: Bool) -> [AssetChoice] {
        let conifer = season == .winter ? "coniferWinter" : "conifer"
        switch kind {
        case "fir": return [AssetChoice("tree/fir", conifer, 3), AssetChoice("tree/douglas-fir", conifer, 1.5), AssetChoice("tree/spruce", conifer, 1)]
        case "spruce": return [AssetChoice("tree/spruce", conifer, 3), AssetChoice("tree/fir", conifer, 1.5), AssetChoice("tree/douglas-fir", conifer, 1)]
        case "pine": return [AssetChoice("tree/pine", "pine", 3)]
        case "cedar": return [AssetChoice("tree/cedar", "cedar", 3), AssetChoice("tree/cryptomeria", "cedar", 1)]
        case "redpine": return [AssetChoice("tree/red-pine", "pine", 3), AssetChoice("tree/redpine", "pine", 3), AssetChoice("tree/pine", "pine", 1)]
        case "conifer": return [AssetChoice("tree/fir", conifer, 2), AssetChoice("tree/spruce", conifer, 2), AssetChoice("tree/pine", "pine", 1)]
        case "round":
            if tropical {
                return [AssetChoice("tree/mango", "mango", 3), AssetChoice("tree/rainforest", "deep", 3), AssetChoice("tree/broadleaf", "deep", 2),
                        AssetChoice("tree/broadleaf", "green", 1), AssetChoice("tree/banyan", "deep", 0.6)]
            }
            switch season {
            case .spring: return [AssetChoice("tree/broadleaf", "fresh", 4), AssetChoice("tree/maple", "fresh", 1)]
            case .summer: return [AssetChoice("tree/broadleaf", "green", 4), AssetChoice("tree/broadleaf", "deep", 2), AssetChoice("tree/maple", "green", 1)]
            case .autumn: return [AssetChoice("tree/broadleaf", "zelkovaAutumn", 3), AssetChoice("tree/broadleaf", "green", 1.5), AssetChoice("tree/maple", "mapleOrange", 1)]
            case .winter: return [AssetChoice("tree/broadleaf", "winterBare", 3)]
            }
        case "flame": return [AssetChoice("tree/flame", "flame", 1)]
        case "jacaranda": return [AssetChoice("tree/jacaranda", "jacaranda", 1)]
        case "blossom":
            return season == .spring ? [AssetChoice("tree/sakura", "sakura", 1)] : [AssetChoice("tree/sakura", seasonalLeaf(season, tropical: tropical), 1)]
        case "aspen":
            let leaf = season == .autumn ? "aspenGold" : season == .winter ? "winterBare" : "fresh"
            return [AssetChoice("tree/aspen", leaf, 3), AssetChoice("tree/birch", leaf, 1), AssetChoice("tree/poplar", leaf, 1)]
        case "acacia": return [AssetChoice("tree/acacia", "acacia", 1)]
        case "palm": return [AssetChoice("tree/coconut", "palm", 3), AssetChoice("tree/palm", "palm", 3), AssetChoice("tree/areca-palm", "palm", 1),
                             AssetChoice("plant/palm", "palm", 1)]
        case "banana": return [AssetChoice("plant/banana", nil, 1)]
        case "shrub": return [AssetChoice("plant/shrub", "shrub", 3), AssetChoice("plant/bush", "shrub", 2), AssetChoice("plant/scrub", "shrub", 1)]
        case "kochia": return [AssetChoice("plant/kochia", season == .autumn ? "kochiaAutumn" : "kochia", 1)]
        case "restio": return [AssetChoice("plant/restio", "restio", 3), AssetChoice("plant/reeds", "restio", 2), AssetChoice("plant/protea", nil, 1)]
        case "cactus": return [AssetChoice("plant/cactus", nil, 1), AssetChoice("plant/cardon", nil, 1)]
        case "juniper": return [AssetChoice("tree/juniper", "juniper", 1)]
        default: return []
        }
    }

    /// When a kind has no asset, try these kinds in order.
    public static let fallbacks: [String: [String]] = [
        "fir": ["spruce", "conifer", "cedar"], "spruce": ["fir", "conifer", "cedar"], "pine": ["conifer", "fir"],
        "cedar": ["conifer", "fir"], "redpine": ["pine", "conifer"], "conifer": ["fir", "spruce", "pine", "cedar"],
        "aspen": ["round"], "blossom": ["round"], "flame": ["round"], "jacaranda": ["round"],
        "palm": ["banana"], "kochia": ["shrub"], "restio": ["shrub"],
    ]

    /// Tree kinds for each biome (custom mountains and biome defaults).
    public static let biomeKinds: [String: [String]] = [
        "conifer": ["fir", "spruce"], "granite": ["pine", "fir"], "alpine": ["fir"], "glacier": ["fir"],
        "savanna": ["acacia", "round"], "fynbos": ["shrub", "restio"], "desert": ["shrub"], "rainforest": ["round", "palm"],
        "volcanic": ["shrub"], "polar": [], "temperate": ["round", "aspen"], "highland": ["shrub"],
    ]

    /// House families by town style.
    public static let houseTable: [String: [String]] = [
        "japan": ["house/japan", "house/minka", "house/machiya"],
        "tin": ["house/moshi", "house/tin"],
        "cape": ["house/cape", "house/cape-dutch", "house/capetown", "house/mediterranean"],
        "city": ["house/apartment", "house/city", "building/block"],
        "lodge": ["house/lodge", "house/teahouse", "house/sherpa"],
        "alpine": ["house/chalet", "house/alpine"],
    ]

    /// Regional building styles per view (used when biomes.json has no `places` entry).
    public static let localHouses: [String: [String]] = [
        "toubkal": ["house/berber"], "huayna-potosi": ["house/andean"], "cotopaxi": ["house/andean"],
        "ben-nevis": ["house/highland"], "grouse-mountain": ["house/westcoast"], "pico-de-orizaba": ["house/mexico"],
        "nevado-de-toluca": ["house/mexico"], "everest": ["house/tibetan", "house/lodge"], "ama-dablam": ["house/tibetan", "house/lodge"],
        "manaslu": ["house/tibetan", "house/lodge"], "cho-oyu": ["house/tibetan", "house/lodge"], "observation-hill": ["house/station"],
        "kilimanjaro": ["house/moshi", "house/tin"], "fuji": ["house/japan"],
    ]

    public static let landmarkTable: [String: [String]] = [
        "minaret": ["structure/minaret", "landmark/minaret"], "church": ["structure/church-tower", "structure/church", "landmark/church"],
        "monastery": ["structure/monastery"], "torii": ["structure/torii"], "crane": ["structure/crane"],
        "stadium": ["structure/stadium", "landmark/stadium"], "cairn": ["structure/cairn", "rock/cairn"],
        "chorten": ["structure/chorten", "landmark/chorten", "structure/stupa"],
    ]

    public static let boatTable: [String: [String]] = [
        "sail": ["boat/sail", "boat/sailboat", "boat/yacht"], "ship": ["boat/ship", "boat/ferry", "boat/freighter"],
    ]

    /// Wall and roof palette keys a theme uses to recolour houses of a style.
    public static func houseTints(_ style: String) -> (walls: [String?], roofs: [String?]) {
        switch style {
        case "japan": return (["wall.white", "wall.cream", "wall.white", "wall.wood"], ["roof.dark", "roof.dark", "roof.blue", "roof.brown"])
        case "tin": return ([nil, nil, nil, "wall.peach", "wall.mint", "wall.ochre"], ["roof.rust", "roof.rust", nil, nil, "roof.teal", "roof.rust"])
        case "cape": return (["wall.white", "wall.cream", "wall.white", "wall.peach"], ["roof.grey", "roof.red", "roof.grey"])
        case "city": return (["wall.concrete", "wall.white", "wall.cream"], ["roof.grey", "roof.grey"])
        case "lodge": return (["wall.stone", "wall.white", "wall.cream"], ["roof.blue", "roof.green", "roof.red", "roof.blue"])
        case "alpine": return (["wall.wood", "wall.white", "wall.wood"], ["roof.dark", "roof.brown", "roof.dark"])
        default: return ([nil], [nil])
        }
    }

    static func anyFamily(_ lib: AssetLibrary, _ folder: String) -> [AssetChoice] {
        var fams: [String] = []
        for n in lib.names where n.hasPrefix(folder) {
            let fam = n.split(separator: "-").dropLast().joined(separator: "-")
            let f = fam.isEmpty ? n : fam
            if !fams.contains(f) { fams.append(f) }
        }
        return fams.map { AssetChoice($0) }
    }

    /// Picks an asset variant by weight.
    func pick(_ choices: [AssetChoice], _ r: inout SceneRNG) -> (name: String, tint: String?)? {
        let total = choices.reduce(0) { $0 + max(0, $1.weight) }
        guard total > 0 else { return nil }
        var u = r.next() * total
        for c in choices {
            u -= max(0, c.weight)
            if u <= 0 {
                let v = assets.variants(c.prefix)
                guard !v.isEmpty else { continue }
                return (v[r.int(v.count)], c.tint)
            }
        }
        let c = choices[0]
        let v = assets.variants(c.prefix)
        return v.isEmpty ? nil : (v[r.int(v.count)], c.tint)
    }
}
