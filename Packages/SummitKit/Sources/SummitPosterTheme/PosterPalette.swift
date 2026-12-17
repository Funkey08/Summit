import CoreGraphics
import Foundation
import SummitCore
import SummitScene

/// An sRGB colour, 0...255 per channel, with alpha 0...1.
public struct RGB: Sendable, Hashable {
    public var r: Double, g: Double, b: Double, a: Double

    public init(_ r: Double, _ g: Double, _ b: Double, _ a: Double = 1) { self.r = r; self.g = g; self.b = b; self.a = a }

    /// `#rrggbb` or `#rrggbbaa`.
    public init(hex: String) {
        var s = hex.hasPrefix("#") ? String(hex.dropFirst()) : hex
        if s.count == 3 { s = s.map { "\($0)\($0)" }.joined() }
        let v = UInt64(s, radix: 16) ?? 0xff00ff
        if s.count == 8 {
            self.init(Double((v >> 24) & 255), Double((v >> 16) & 255), Double((v >> 8) & 255), Double(v & 255) / 255)
        } else {
            self.init(Double((v >> 16) & 255), Double((v >> 8) & 255), Double(v & 255))
        }
    }

    public func mix(_ o: RGB, _ t: Double) -> RGB {
        RGB(r + (o.r - r) * t, g + (o.g - g) * t, b + (o.b - b) * t, a + (o.a - a) * t)
    }

    /// Mix in OKLab (clean warm-cool blends).
    public func mixLab(_ o: RGB, _ t: Double) -> RGB {
        if t <= 0 { return self }
        if t >= 1 { return o }
        let A = OKLab.from(self), B = OKLab.from(o)
        var c = OKLab.to((A.0 + (B.0 - A.0) * t, A.1 + (B.1 - A.1) * t, A.2 + (B.2 - A.2) * t))
        c.a = a + (o.a - a) * t
        return c
    }

    public func darken(_ f: Double) -> RGB { mix(RGB(0, 0, 0, a), f) }
    public func lighten(_ f: Double) -> RGB { mix(RGB(255, 255, 255, a), f) }
    public func alpha(_ v: Double) -> RGB { RGB(r, g, b, v) }

    /// `#rrggbb` (alpha dropped).
    var hex: String {
        func h(_ v: Double) -> String { String(format: "%02x", Int(max(0, min(255, v)).rounded())) }
        return "#" + h(r) + h(g) + h(b)
    }

    public var cgColor: CGColor {
        CGColor(srgbRed: CGFloat(max(0, min(255, r)) / 255), green: CGFloat(max(0, min(255, g)) / 255),
                blue: CGFloat(max(0, min(255, b)) / 255), alpha: CGFloat(max(0, min(1, a))))
    }
}

enum OKLab {
    static func lin(_ v: Double) -> Double { let x = v / 255; return x <= 0.04045 ? x / 12.92 : pow((x + 0.055) / 1.055, 2.4) }
    static func srgb(_ v: Double) -> Double { 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * pow(max(0, v), 1 / 2.4) - 0.055) }
    static func from(_ c: RGB) -> (Double, Double, Double) {
        let r = lin(c.r), g = lin(c.g), b = lin(c.b)
        let l = cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
        let m = cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
        let s = cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
        return (0.2104542553 * l + 0.793617785 * m - 0.0040720468 * s, 1.9779984951 * l - 2.428592205 * m + 0.4505937099 * s,
                0.0259040371 * l + 0.7827717662 * m - 0.808675766 * s)
    }
    static func to(_ L: (Double, Double, Double)) -> RGB {
        let l = pow(L.0 + 0.3963377774 * L.1 + 0.2158037573 * L.2, 3)
        let m = pow(L.0 - 0.1055613458 * L.1 - 0.0638541728 * L.2, 3)
        let s = pow(L.0 - 0.0894841775 * L.1 - 1.291485548 * L.2, 3)
        func c(_ v: Double) -> Double { max(0, min(255, srgb(v))) }
        return RGB(c(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s), c(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
                   c(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s))
    }
}

/// The Poster theme's inks for one sky phase.
struct PhaseInks {
    var c: [String: RGB]
    var tintAmt: Double
    /// Warm low light 0...1 (golden, dawn, dusk).
    var light: Double
    /// Night 0...1.
    var night: Double
    /// Warm light tint for `leaf` tones.
    var warm: (RGB, RGB, RGB)
    /// Night and blue hour: how day colours turn under the moon (nil = by the phase tint).
    var moon: MoonLight? = nil
}

/// How day colours turn at night and in the blue hour: lightness is compressed into a moonlit range
/// (keeping its order, so pale things stay paler than dark ones), and a share of the chroma is kept and
/// nudged toward the moonlight's blue. Hue families survive: greens stay a dark green-blue, rock a
/// grey-violet, sand and plaster a muted ochre, instead of everything collapsing into one navy.
struct MoonLight {
    /// Lightness: L' = l0 + l1 * L (OKLab).
    var l0: Double
    var l1: Double
    /// Share of the day chroma kept.
    var chroma: Double
    /// Shift toward the moonlight (OKLab a, b), weighted toward the darker colours.
    var da: Double
    var db: Double
    /// The cool light on moonlit rims and the lit side of crowns.
    var lit: RGB
}

/// Poster palettes per sky phase (mid-century inks from the assets-v1 board), blended
/// like extension/lib/palette.js: smooth pairs in OKLab, warm-cool changes ink by ink,
/// sky first and ground last.
public final class PosterPalette {
    public let sky: SkyState
    private let from: PhaseInks
    private let to: PhaseInks
    private var cache: [String: RGB] = [:]
    private var tripleCache: [String: [RGB]] = [:]
    /// Extra palettes and material colours from the asset library (`biomes.json`, `materials.json`).
    public let extra: BiomeMapping?

    public init(sky: SkyState, extra: BiomeMapping? = nil) {
        self.sky = sky
        self.extra = extra
        from = PosterPalette.table[sky.from] ?? PosterPalette.table[.day]!
        to = PosterPalette.table[sky.to] ?? PosterPalette.table[.day]!
    }

    /// Night weight 0...1.
    public var night: Double { mixScalar(from.night, to.night) }
    /// Warm low light 0...1.
    public var light: Double { mixScalar(from.light, to.light) }

    func mixScalar(_ a: Double, _ b: Double) -> Double { a + (b - a) * sky.blend }

    /// Sweep rank of an ink: sky first, ground last.
    static func rank(_ key: String) -> Int {
        if key.hasPrefix("sky") { return 0 }
        if ["sun", "moon", "star", "glow", "halo"].contains(key) { return 1 }
        if key.hasPrefix("cloud") || key.hasPrefix("M.cloud") { return 2 }
        if key == "haze" || key.hasPrefix("far") { return 3 }
        if key.hasPrefix("rock") || key.hasPrefix("snow") { return 4 }
        if key.hasPrefix("water") || key == "ripple" || key == "glitter" { return 5 }
        if key.hasPrefix("M.") || key.hasPrefix("leaf") || key.hasPrefix("wall") || key.hasPrefix("roof") || key.hasPrefix("cloth") || key == "bird" || key == "label" || key == "string" { return 6 }
        return 7
    }

    /// Blend a role's colour from both phases.
    func blend(_ key: String, _ a: RGB, _ b: RGB) -> RGB {
        switch sky.transition {
        case .hold: return a
        case .blend: return a.mixLab(b, sky.blend)
        case .sweep:
            let at = (Double(Self.rank(key)) + 0.5) / 8
            return sky.blend >= at ? b : a
        }
    }

    /// A named ink (`sky0`, `rock1`, `water`, `M.wall.0`...).
    public func ink(_ key: String) -> RGB {
        if let c = cache[key] { return c }
        let a = from.c[key] ?? Self.derived(key, from) ?? RGB(255, 0, 255)
        let b = to.c[key] ?? Self.derived(key, to) ?? a
        let c = blend(key, a, b)
        cache[key] = c
        return c
    }

    /// Three tones (base, lit, shade) for an asset material or a tint key.
    public func tones(material: String, tint: String?) -> [RGB] {
        let key = (tint ?? "M." + Self.materialAlias(material)) + "|" + material
        if let c = tripleCache[key] { return c }
        let out: [RGB]
        if let tint {
            out = (0..<3).map { k in blend(Self.rankKey(tint), tintTone(tint, k, from), tintTone(tint, k, to)) }
        } else if !Self.known.contains(material), let day = extra?.materials[material] {
            out = (0..<3).map { k in blend("M." + material, Self.toneDesigned(RGB(hex: day[k]), from), Self.toneDesigned(RGB(hex: day[k]), to)) }
        } else {
            let m = Self.materialAlias(material)
            out = (0..<3).map { k in ink("M.\(m).\(k)") }
        }
        tripleCache[key] = out
        return out
    }

    static func rankKey(_ tint: String) -> String {
        if tint.hasPrefix("leaf") || tint.hasPrefix("wall") || tint.hasPrefix("roof") || tint.hasPrefix("cloth") { return "M." + tint }
        if tint == "snow" { return "snow" }
        return tint
    }

    /// A landscape material at this time of day (`meadow`, `moraine`...), optionally hazed.
    public func material(_ name: String, haze: Double = 0) -> RGB {
        var c: RGB
        if name.hasPrefix("leaf.") {
            c = tones(material: "foliage", tint: name)[2]
        } else {
            let key = "mat." + name
            if let v = cache[key] { c = v } else {
                let a = Self.timed(name, from), b = Self.timed(name, to)
                c = blend("ground", a, b)
                cache[key] = c
            }
        }
        if haze > 0 { c = c.mix(ink("haze"), haze * (1 - 0.15 * night)) }
        return c
    }

    /// A day colour under the moon (night, blue hour): see ``MoonLight``.
    static func moonlit(_ c: RGB, _ m: MoonLight) -> RGB {
        let (L, a, b) = OKLab.from(c)
        // pale warm colours (sand, plaster, dry grass) keep more of their hue; dark ones turn bluer
        let k = max(0, 1.25 - L)
        var out = OKLab.to((m.l0 + m.l1 * L, a * m.chroma + m.da * k, b * m.chroma + m.db * k))
        out.a = c.a
        return out
    }

    static func timed(_ name: String, _ p: PhaseInks) -> RGB {
        let base = RGB(hex: materials[name] ?? materials["rock"]!)
        if let m = p.moon { return moonlit(base, m) }
        return base.mixLab(p.c["tint"]!, p.tintAmt)
    }

    func tintTone(_ tint: String, _ k: Int, _ p: PhaseInks) -> RGB {
        let parts = tint.split(separator: ".", maxSplits: 1).map(String.init)
        let family = parts[0], name = parts.count > 1 ? parts[1] : ""
        switch family {
        case "leaf":
            let hexes = Self.leaf[name] ?? extra?.leaf[name] ?? Self.leaf["green"]!
            return Self.tone(hexes.prefix(3).map { RGB(hex: $0) }, p)[k]
        case "flower":
            let hexes = extra?.flower[name] ?? Self.flowers[name] ?? Self.flowers["yellow"]!
            return Self.tone(hexes.prefix(3).map { RGB(hex: $0) }, p)[k]
        case "wall", "roof":
            let hexes = (family == "wall" ? Self.walls : Self.roofs)[name] ?? (family == "wall" ? Self.walls["cream"]! : Self.roofs["grey"]!)
            return Self.toneBuilt(RGB(hex: hexes[k]), p)
        case "mat":
            let base = Self.timed(name, p)
            return [base, base.mix(p.c["sun"]!, 0.16 + 0.1 * p.light).mix(base, p.night * 0.8), base.darken(0.22)][k]
        case "snow":
            return [p.c["snow0"]!, p.c["snow0"]!.lighten(0.3), p.c["snow1"]!][k]
        case "cloth":
            let i = Int(name) ?? 0
            let col = Self.cloth(i, p)
            return [col, col.lighten(0.12), col.darken(0.22)][k]
        default:
            return p.c["M.rock.\(k)"]!
        }
    }

    /// Leaf tones toward the light of the phase (board `tone()`); under the moon each crown keeps its hue
    /// family, darker, with a cool moonlit lit side.
    static func tone(_ c: [RGB], _ p: PhaseInks) -> [RGB] {
        if let m = p.moon {
            return [moonlit(c[0], m), moonlit(c[1], m).mixLab(m.lit, 0.2), moonlit(c[2], m).darken(0.06)]
        }
        let fol = [p.c["M.foliage.0"]!, p.c["M.foliage.1"]!, p.c["M.foliage.2"]!]
        if p.night > 0.5 { return (0..<3).map { c[$0].mix(fol[$0], 0.82) } }
        if p.night > 0.05 { return (0..<3).map { c[$0].mix(fol[$0], 0.45 + 0.35 * p.night) } }
        if p.light > 0 {
            let k = p.light / 0.35
            return [c[0].mix(p.warm.0, 0.27 * k), c[1].mix(p.warm.1, 0.3 * k), c[2].mix(p.warm.2, 0.26 * k)]
        }
        return c
    }

    /// A designed material's day colour at this time of day (materials.json), like the board's inks.
    static func toneDesigned(_ c: RGB, _ p: PhaseInks) -> RGB {
        if let m = p.moon { return moonlit(c, m) }
        if p.night > 0.5 { return c.mixLab(p.c["tint"]!, 0.78) }
        var x = c.mixLab(p.c["tint"]!, p.tintAmt * 0.45)
        if p.light > 0 { x = x.mix(p.warm.1, 0.14 * p.light / 0.35) }
        return x
    }

    static let flowers: [String: [String]] = [
        "yellow": ["#e8c03a", "#f4d868", "#c49a2a"], "white": ["#f4efe4", "#ffffff", "#d0c8b8"], "red": ["#d4553e", "#e8735a", "#a23e2c"],
        "purple": ["#8e7cc3", "#a898d8", "#6a5aa0"], "pink": ["#e9a6a6", "#f4c4c4", "#c48080"],
    ]

    /// Built things (walls, roofs) at this time of day.
    static func toneBuilt(_ c: RGB, _ p: PhaseInks) -> RGB {
        if let m = p.moon { return moonlit(c, m) }
        var x = c.mixLab(p.c["tint"]!, p.tintAmt * 0.85)
        if p.light > 0 { x = x.mix(p.warm.1, 0.12 * p.light / 0.35) }
        return x
    }

    static func cloth(_ i: Int, _ p: PhaseInks) -> RGB {
        let day = ["#2f6fb3", "#f1eee4", "#c8443a", "#3d8b5c", "#e7b73b"]
        let golden = ["#4a6aa6", "#f6dcbc", "#d0583a", "#5a8a5a", "#f0b84a"]
        let k = ((i % 5) + 5) % 5
        if let m = p.moon { return moonlit(RGB(hex: day[k]), m) }
        if p.light > 0 { return RGB(hex: golden[k]) }
        if p.night > 0.05 { return RGB(hex: golden[k]).mix(moonlit(RGB(hex: day[k]), Self.nightMoon), 0.4) }
        return RGB(hex: day[k])
    }

    /// Asset material names the inks know, plus aliases for new materials.
    static func materialAlias(_ m: String) -> String {
        if known.contains(m) { return m }
        return aliases[m] ?? "rock"
    }

    static let known: Set<String> = ["branch", "cloud", "pole", "foliage", "trunk", "leaf", "stem", "wall", "paint", "roof", "rust", "opening", "rock", "cloth"]
    static let aliases: [String: String] = [
        "needles": "foliage", "crown": "foliage", "moss": "foliage", "blossom": "foliage", "bloom": "foliage", "grass": "stem",
        "bark": "trunk", "wood": "trunk", "timber": "trunk", "stone": "rock", "metal": "roof", "tin": "roof", "tile": "roof",
        "thatch": "stem", "hull": "paint", "sail": "wall", "glass": "opening", "window": "opening", "door": "opening",
        "plaster": "wall", "flower": "leaf", "fruit": "paint", "frond": "leaf", "spine": "stem", "stalk": "stem", "prayer": "cloth",
        "fabric": "cloth", "flag": "cloth", "snow": "cloud", "ice": "cloud", "gold": "paint", "trim": "paint",
    ]

    static func derived(_ key: String, _ p: PhaseInks) -> RGB? {
        if key.hasPrefix("M.") {
            let parts = key.split(separator: ".")
            if parts.count == 3 { return p.c["M.\(materialAlias(String(parts[1]))).\(parts[2])"] }
        }
        return nil
    }

    // MARK: tables

    static let leaf: [String: [String]] = [
        "green": ["#6f8f4e", "#93ad62", "#4f6d3e"], "fresh": ["#8fae55", "#b0ca6e", "#6a8a42"], "deep": ["#55763f", "#6f9150", "#3e5a30"],
        "mapleRed": ["#c4452f", "#df6a42", "#8e2f22"], "mapleOrange": ["#d9782f", "#efa04a", "#a2541f"], "mapleNomura": ["#8a3a3c", "#a8504c", "#62282c"],
        "sakura": ["#f1c3cf", "#fde0e6", "#cf97aa"], "sakuraAutumn": ["#c2683a", "#dc8a4e", "#8e4a2c"],
        "ginkgo": ["#e0b13a", "#f3cd58", "#b28427"], "zelkovaAutumn": ["#b8763c", "#d09552", "#86552e"],
        "jacaranda": ["#8e7ec6", "#ab9ddf", "#6a5ca4"], "flame": ["#d2512c", "#ea743e", "#9e3a22"], "mango": ["#3f6a3a", "#567f46", "#2c4c2c"],
        "acacia": ["#7a8c4a", "#98a85e", "#5a6a38"], "conifer": ["#3e6450", "#55806a", "#2a4a3c"], "coniferWinter": ["#3a5a4c", "#4f7262", "#283f36"],
        "cedar": ["#40624a", "#58805c", "#2c4836"], "pine": ["#4a6a48", "#64885a", "#344e36"], "aspenGold": ["#e0b43e", "#f2cc5a", "#b08a2c"],
        "winterBare": ["#8d7c6c", "#a6927e", "#6c5e52"], "palm": ["#5a7f44", "#7aa058", "#3f5e32"], "shrub": ["#7a8a5a", "#97a56c", "#5c6a44"],
        "restio": ["#a8985e", "#c2b070", "#80743e"], "kochia": ["#6f9a4a", "#8cb45c", "#527a38"], "kochiaAutumn": ["#c4453a", "#de6a4e", "#8e2e2a"],
        "olive": ["#7c8a5c", "#98a674", "#5c6a44"], "dry": ["#a89a5c", "#c2b470", "#80743e"], "scrub": ["#6f7d55", "#8a9868", "#525e3e"],
    ]
    static let walls: [String: [String]] = [
        "white": ["#efe9dc", "#faf6ec", "#c9c0ae"], "cream": ["#ece2cf", "#f6eee0", "#c9bca3"], "peach": ["#e9c9a6", "#f4d7b6", "#c4a688"],
        "mint": ["#cfdcd2", "#dfe9e0", "#a9b9ae"], "ochre": ["#e8d6a8", "#f3e3b8", "#c4b086"], "wood": ["#8a6248", "#a2765a", "#664632"],
        "stone": ["#b3ab9d", "#c9c2b4", "#8c8478"], "concrete": ["#cfccc3", "#dedbd2", "#a8a59c"],
        // painted metal cladding (polar stations, sheds)
        "blue": ["#5f7f9e", "#7393b0", "#48637e"], "green": ["#6f8a6a", "#839e7c", "#566e52"], "red": ["#a65a48", "#ba6e5a", "#824436"],
        "brown": ["#8a6a52", "#9e7e64", "#6c5240"],
    ]
    static let roofs: [String: [String]] = [
        "rust": ["#a4674a", "#bb7c58", "#7e4e3a"], "tin": ["#a9a39a", "#c4beb3", "#8a847b"], "teal": ["#4d8580", "#5f9a94", "#3a6a66"],
        "red": ["#b5473a", "#c95a4a", "#8a352c"], "blue": ["#3d6d9b", "#4f80ae", "#2e5478"], "green": ["#5e7d5a", "#70906a", "#465e44"],
        "dark": ["#3f4654", "#525a68", "#2c323e"], "brown": ["#6e4f3c", "#83614c", "#523a2c"], "grey": ["#8a8a88", "#a2a2a0", "#6c6c6a"],
    ]
    /// Landscape materials (palette.js MATERIALS, day colours).
    static let materials: [String: String] = [
        "forest": "#2f5b4d", "fir": "#2a4e44", "spruce": "#2d5147", "pine": "#3b5d45", "cedar": "#33553f",
        "leaf": "#4f7a46", "leafDark": "#3f6a3d", "rainforest": "#355f3e", "aspen": "#9cb862", "palm": "#4f7140", "banana": "#7aa14a",
        "flame": "#d9573b", "jacaranda": "#9d7fcb", "blossom": "#e9a6a6", "acacia": "#6c7f45", "shrub": "#6f7d55", "restio": "#a2955c",
        "trunk": "#5a4636", "trunkPale": "#d9d2c2",
        "meadow": "#8a9c5c", "grass": "#93a666", "alpine": "#8a9070", "dry": "#b9a064", "savanna": "#a99a5c", "farm": "#a3a462",
        "scrub": "#6f7d55", "rock": "#8f887e", "granite": "#b3ab9d", "moraine": "#8a8279", "sand": "#e6d3a8", "wetsand": "#cdb88f",
        "soil": "#9b7b5a", "desert": "#c9a27a", "snowfield": "#f3f6f7", "field": "#b9b071",
        "ash": "#6f6862", "cinder": "#5a4a44", "moor": "#8b8a5c", "heather": "#8d6f8a", "tussock": "#b4a46a", "ice": "#dfe9ee",
        "wall": "#efe6d6", "wall2": "#dccbb0", "wall3": "#c9b79a", "concrete": "#cfccc3", "glass": "#8fb0c0", "tower": "#b9c0c4",
        "roofDark": "#3f4654", "roofRust": "#a65a3e", "roofTeal": "#4d8580", "roofTin": "#aeb3b5", "roofRed": "#b5473a", "roofBlue": "#3d6d9b",
        "roofBrown": "#6e4f3c", "roofGreen": "#5e7d5a",
        "lavender": "#8e7cc3", "lupine": "#7b6fc6", "paintbrush": "#d4553e", "cotton": "#f6f3ea", "bloomWhite": "#f4efe4", "bloomYellow": "#e8c04a",
        "kochia": "#6f9a4a", "rail": "#4b4440", "trainRed": "#c0392b", "trainCream": "#efe3c8", "trainBlue": "#2f4f7a", "freight": "#7a4b3a",
        "hull": "#2d3b4f", "hullRed": "#b0413e", "sail": "#f7f3ea", "stadium": "#f1efe9", "crane": "#d0533c", "cairn": "#8a8279",
        "fence": "#7a5c44", "window": "#ffd98a", "lamp": "#ffe6a8",
    ]

    static func inks(_ d: [String: String], M: [String: [String]], ground: [String], field: [String]) -> [String: RGB] {
        var c: [String: RGB] = [:]
        for (k, v) in d { c[k] = RGB(hex: v) }
        for (mat, three) in M { for (i, h) in three.enumerated() { c["M.\(mat).\(i)"] = RGB(hex: h) } }
        for (i, h) in ground.enumerated() { c["ground\(i)"] = RGB(hex: h) }
        for (i, h) in field.enumerated() { c["field\(i)"] = RGB(hex: h) }
        return c
    }

    static let dayM: [String: [String]] = [
        "branch": ["#4e3d31", "#5e4a3b", "#3e3027"], "cloud": ["#f4f6f7", "#ffffff", "#cbd6df"], "pole": ["#c8b48a", "#d9c69e", "#a08c66"],
        "foliage": ["#6f8f4e", "#93ad62", "#4f6d3e"], "trunk": ["#6b5443", "#7d6552", "#54412f"], "leaf": ["#7aa04c", "#9cbd62", "#5a7d3a"],
        "stem": ["#8aa35a", "#9cb468", "#6d8746"], "wall": ["#ece2cf", "#f6eee0", "#c9bca3"], "paint": ["#3f7f8a", "#4f939e", "#326870"],
        "roof": ["#a9a39a", "#c4beb3", "#8a847b"], "rust": ["#a4674a", "#bb7c58", "#7e4e3a"], "opening": ["#4a4038", "#4a4038", "#3a322b"],
        "rock": ["#a59a8c", "#c2b8a9", "#82786c"], "cloth": ["#3b72b0", "#4a82c0", "#2f5f95"],
    ]
    static let goldenM: [String: [String]] = [
        "branch": ["#553c2e", "#6e4c38", "#3e2c24"], "cloud": ["#f3cdb0", "#ffe5c6", "#c39aa2"], "pole": ["#d4b086", "#ecc896", "#9a7c62"],
        "foliage": ["#7a8a46", "#b3a75a", "#4e5e3c"], "trunk": ["#6e4f3a", "#9a6a46", "#4e3a2c"], "leaf": ["#8a9a44", "#c0b058", "#5c6c3c"],
        "stem": ["#94984f", "#b9ac5f", "#6c7444"], "wall": ["#f0d6b2", "#ffe3bd", "#b9a08a"], "paint": ["#4c7a78", "#6a8f80", "#35575e"],
        "roof": ["#b49a84", "#e0b58c", "#7e7280"], "rust": ["#b86a44", "#d88a5a", "#7e4c40"], "opening": ["#4a3a34", "#4a3a34", "#3a2e2a"],
        "rock": ["#b39a84", "#e0b897", "#7c6e74"], "cloth": ["#4a72a8", "#6a8cb8", "#38578a"],
    ]
    /// The moon's light: night, and the brighter blue hour before sunrise and after sunset.
    static let nightMoon = MoonLight(l0: 0.12, l1: 0.35, chroma: 0.52, da: 0.012, db: -0.066, lit: RGB(hex: "#a3b1de"))
    static let blueMoon = MoonLight(l0: 0.2, l1: 0.42, chroma: 0.6, da: 0.014, db: -0.058, lit: RGB(hex: "#c3c7ea"))

    /// Asset material tones under a moon: the day tones moonlit (hue families kept); clouds stay soft and
    /// close to the night sky (`cloud`).
    static func moonM(_ m: MoonLight, cloud: [String]) -> [String: [String]] {
        var out: [String: [String]] = [:]
        for (k, three) in dayM { out[k] = three.map { moonlit(RGB(hex: $0), m).hex } }
        out["cloud"] = cloud
        return out
    }

    static let nightM: [String: [String]] = moonM(nightMoon, cloud: ["#36426a", "#465482", "#283152"])

    static func mixM(_ a: [String: [String]], _ b: [String: [String]], _ t: Double, toward: RGB? = nil, by: Double = 0) -> [String: RGB] {
        var out: [String: RGB] = [:]
        for (k, three) in a {
            for i in 0..<3 {
                var c = RGB(hex: three[i]).mixLab(RGB(hex: b[k]![i]), t)
                if let toward { c = c.mixLab(toward, by) }
                out["M.\(k).\(i)"] = c
            }
        }
        return out
    }

    static let table: [SkyPhase: PhaseInks] = {
        var t: [SkyPhase: PhaseInks] = [:]
        let warmGolden = (RGB(hex: "#e8a060"), RGB(hex: "#ffcf8a"), RGB(hex: "#5a4a5c"))
        let warmDawn = (RGB(hex: "#e0a0a0"), RGB(hex: "#ffd2c0"), RGB(hex: "#5a4c6a"))
        let warmDusk = (RGB(hex: "#e08060"), RGB(hex: "#ffb88a"), RGB(hex: "#4e3a58"))
        let none = (RGB(hex: "#ffffff"), RGB(hex: "#ffffff"), RGB(hex: "#000000"))

        let day = inks([
            "sky0": "#9fc8d8", "sky1": "#b3d4df", "sky2": "#c6dfe3", "sky3": "#d7e7e3", "haze": "#cfe1e2", "sun": "#fffaf0", "moon": "#efe8cf",
            "star": "#e8ecff", "rock0": "#8d929c", "rock1": "#626774", "rock2": "#777c88", "snow0": "#fbfaf5", "snow1": "#c3d4e3",
            "water": "#79a9ba", "ripple": "#b7d6dd", "glitter": "#fffaf4", "road": "#c9b38c", "bird": "#2e2a2b", "line": "#00000026",
            "glow": "#ffd98a", "label": "#ffffff", "string": "#6b5a4a", "tint": "#8c905a", "lamp": "#ffd98a", "rim": "#ffffff",
        ], M: dayM, ground: ["#a9a86c", "#9a9a62", "#8c905a", "#b3ac76"], field: ["#b9b071", "#8fa05a", "#c4b27a", "#a0a866"])
        t[.day] = PhaseInks(c: day, tintAmt: 0.3, light: 0, night: 0, warm: none)

        let golden = inks([
            "sky0": "#e9b07e", "sky1": "#f1c08e", "sky2": "#f6d0a0", "sky3": "#f8dcb2", "haze": "#f1d0ac", "sun": "#fff0c8", "moon": "#efe8cf",
            "star": "#e8ecff", "rock0": "#c09a84", "rock1": "#6e6680", "rock2": "#957f84", "snow0": "#ffe2c6", "snow1": "#b4a3c0",
            "water": "#9a9aa6", "ripple": "#f0c79a", "glitter": "#fff6dc", "road": "#d6b88c", "bird": "#3d2a2a", "line": "#00000026",
            "glow": "#ffd98a", "label": "#fff8ea", "string": "#6b5a4a", "tint": "#b8a066", "lamp": "#ffd98a", "rim": "#fff0d0",
        ], M: goldenM, ground: ["#b8a066", "#a8925c", "#9a8656", "#c4ac72"], field: ["#c9ad6c", "#a29a58", "#d4b678", "#b2a262"])
        t[.goldenPM] = PhaseInks(c: golden, tintAmt: 0.4, light: 0.35, night: 0, warm: warmGolden)

        var gam = golden
        for (k, v) in ["sky0": "#a9c6d8", "sky1": "#c6d2d2", "sky2": "#e8d6bc", "sky3": "#f4dfbe", "haze": "#e8dccb", "rock0": "#b0a094",
                       "rock1": "#68687e", "rock2": "#8c8088", "snow0": "#fff0e0", "snow1": "#bdb2cc", "water": "#8fa4b2", "ripple": "#f2d6b2"] {
            gam[k] = RGB(hex: v)
        }
        for (k, v) in mixM(goldenM, dayM, 0.3) { gam[k] = v }
        t[.goldenAM] = PhaseInks(c: gam, tintAmt: 0.36, light: 0.28, night: 0, warm: warmGolden)

        // night: a deep navy zenith over a lighter, misty horizon; the land is the day's colours moonlit
        // (hue families kept, values compressed), so layers separate by value and hue, not one navy mush
        let dayGround = ["#a9a86c", "#9a9a62", "#8c905a", "#b3ac76"], dayField = ["#b9b071", "#8fa05a", "#c4b27a", "#a0a866"]
        var night = inks([
            "sky0": "#0e1633", "sky1": "#18244a", "sky2": "#26365f", "sky3": "#3a4a78", "haze": "#34446f", "sun": "#efe8cf", "moon": "#f3ecd2",
            "star": "#e8ecff", "snow0": "#bccbec", "snow1": "#8a9bcb",
            "water": "#1e2c56", "ripple": "#46609a", "glitter": "#d2dbf6", "bird": "#0c1226", "line": "#00000040",
            "glow": "#ffd98a", "label": "#cad3ea", "string": "#56607e", "tint": "#1c263c", "lamp": "#ffd98a", "rim": "#a3b1de",
        ], M: nightM, ground: dayGround.map { moonlit(RGB(hex: $0), nightMoon).hex }, field: dayField.map { moonlit(RGB(hex: $0), nightMoon).hex })
        night["road"] = moonlit(day["road"]!, nightMoon)
        // the mountains: a moonlit slate grey-violet, lighter than the land in front (distance), a gentle
        // step darker on the shaded side
        for (k, v) in ["rock0": "#40466a", "rock2": "#3a3f62", "rock1": "#2b2f4e"] { night[k] = RGB(hex: v) }
        t[.night] = PhaseInks(c: night, tintAmt: 0.82, light: 0, night: 1, warm: none, moon: nightMoon)

        // blue hour: a luminous blue sky with a lavender horizon, the land moonlit but brighter than at night
        var blue = inks([
            "sky0": "#293a6b", "sky1": "#3d5189", "sky2": "#6273a8", "sky3": "#a29cc6", "haze": "#8286b4", "sun": "#efe8cf", "moon": "#f3ecd2",
            "star": "#e8ecff", "snow0": "#ccd2ee", "snow1": "#929cc8",
            "water": "#3a4a7a", "ripple": "#7280b2", "glitter": "#d6dcf4", "bird": "#1a2038", "line": "#00000033",
            "glow": "#ffd98a", "label": "#e6e7f5", "string": "#5e6684", "tint": "#2a365c", "lamp": "#ffd98a", "rim": "#c3c7ea",
        ], M: moonM(blueMoon, cloud: ["#6a6f9e", "#8a8cb8", "#555a88"]), ground: dayGround.map { moonlit(RGB(hex: $0), blueMoon).hex },
           field: dayField.map { moonlit(RGB(hex: $0), blueMoon).hex })
        blue["road"] = moonlit(day["road"]!, blueMoon)
        for (k, v) in ["rock0": "#5b6088", "rock2": "#53587e", "rock1": "#41456a"] { blue[k] = RGB(hex: v) }
        t[.blue] = PhaseInks(c: blue, tintAmt: 0.7, light: 0, night: 0.7, warm: none, moon: blueMoon)

        var dawn = golden
        for (k, v) in ["sky0": "#8e8cb4", "sky1": "#c99aac", "sky2": "#efb8a4", "sky3": "#f8d4b4", "haze": "#e6c0b8", "sun": "#fff0dc",
                       "rock0": "#9a8494", "rock1": "#5c5676", "rock2": "#7a7088", "snow0": "#ffe6dc", "snow1": "#b2a6c8", "water": "#9a98b8",
                       "ripple": "#f6c8b0", "glitter": "#fff0e4", "tint": "#6e6a8c", "bird": "#3e3550", "label": "#fff3dc"] {
            dawn[k] = RGB(hex: v)
        }
        for (k, v) in mixM(goldenM, nightM, 0.3, toward: RGB(hex: "#c89aa8"), by: 0.08) { dawn[k] = v }
        for i in 0..<4 { dawn["ground\(i)"] = golden["ground\(i)"]!.mixLab(night["ground\(i)"]!, 0.3); dawn["field\(i)"] = golden["field\(i)"]!.mixLab(night["field\(i)"]!, 0.3) }
        t[.dawn] = PhaseInks(c: dawn, tintAmt: 0.4, light: 0.25, night: 0.1, warm: warmDawn)

        var dusk = golden
        for (k, v) in ["sky0": "#7d6a8e", "sky1": "#c47e7c", "sky2": "#e99a74", "sky3": "#f3b27c", "haze": "#d9a48a", "sun": "#ffe0a8",
                       "rock0": "#8c6a78", "rock1": "#4f4060", "rock2": "#6c5670", "snow0": "#ffd2b6", "snow1": "#a88aa8", "water": "#8a7088",
                       "ripple": "#f0a882", "glitter": "#ffe8c8", "tint": "#6a4e6a", "bird": "#3b2a42", "label": "#ffe3ab"] {
            dusk[k] = RGB(hex: v)
        }
        for (k, v) in mixM(goldenM, nightM, 0.38, toward: RGB(hex: "#b46a6a"), by: 0.08) { dusk[k] = v }
        for i in 0..<4 { dusk["ground\(i)"] = golden["ground\(i)"]!.mixLab(night["ground\(i)"]!, 0.38); dusk["field\(i)"] = golden["field\(i)"]!.mixLab(night["field\(i)"]!, 0.38) }
        t[.dusk] = PhaseInks(c: dusk, tintAmt: 0.45, light: 0.4, night: 0.15, warm: warmDusk)
        return t
    }()
}
