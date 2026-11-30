import Foundation

/// A weighted choice of asset family plus the leaf (or tint) palette key to colour it with.
public struct AssetChoice: Sendable, Hashable, Codable {
    /// Asset name prefix, e.g. `tree/maple` (matches `tree/maple-a`, `tree/maple-b`...).
    public var prefix: String
    /// Palette key for the asset's main colour role (`mapleRed`, `green`...), or nil for the asset's own colours.
    public var tint: String?
    public var weight: Double

    public init(_ prefix: String, _ tint: String? = nil, _ weight: Double = 1) {
        self.prefix = prefix
        self.tint = tint
        self.weight = weight
    }
}

/// The optional mapping file `assets/scenery/biomes.json`:
/// `{"biomes": {biome: {role: [[prefix, tint, weight], ...]}}, "features": {"town.japan": [prefixes], ...}}`.
public struct BiomeMapping: Sendable {
    /// biome -> role (`trees`, `shrubs`, ...) -> choices.
    public var biomes: [String: [String: [AssetChoice]]]
    /// feature key (`town.japan`, `tree.fir`, `landmark.chorten`...) -> choices.
    public var features: [String: [AssetChoice]]
    /// mountain id -> feature key or role -> choices (real local species and buildings per view).
    public var places: [String: [String: [AssetChoice]]]
    /// Leaf palettes by key: [base, lit, shade] day colours.
    public var leaf: [String: [String]]
    /// Flower palettes by key.
    public var flower: [String: [String]]
    /// Day colours per asset material ([base, lit, shade, line]) from `materials.json`.
    public var materials: [String: [String]]

    public init(biomes: [String: [String: [AssetChoice]]] = [:], features: [String: [AssetChoice]] = [:],
                places: [String: [String: [AssetChoice]]] = [:], leaf: [String: [String]] = [:], flower: [String: [String]] = [:],
                materials: [String: [String]] = [:]) {
        self.biomes = biomes
        self.features = features
        self.places = places
        self.leaf = leaf
        self.flower = flower
        self.materials = materials
    }

    /// Parses the JSON; unknown shapes are skipped, never fatal.
    public init(json data: Data) throws {
        let raw = try JSONSerialization.jsonObject(with: data)
        guard let root = raw as? [String: Any] else { self.init(); return }
        var biomes: [String: [String: [AssetChoice]]] = [:]
        for (b, v) in (root["biomes"] as? [String: Any]) ?? [:] {
            guard let roles = v as? [String: Any] else { continue }
            var out: [String: [AssetChoice]] = [:]
            for (role, list) in roles { out[role] = Self.choices(list) }
            biomes[b] = out
        }
        var features: [String: [AssetChoice]] = [:]
        for (k, v) in (root["features"] as? [String: Any]) ?? [:] { features[k] = Self.choices(v) }
        var places: [String: [String: [AssetChoice]]] = [:]
        for (p, v) in (root["places"] as? [String: Any]) ?? [:] {
            guard let roles = v as? [String: Any] else { continue }
            var out: [String: [AssetChoice]] = [:]
            for (role, list) in roles { out[role] = Self.choices(list) }
            places[p] = out
        }
        self.init(biomes: biomes, features: features, places: places, leaf: Self.palettes(root["leaf"]),
                  flower: Self.palettes(root["flower"] ?? root["flowers"]))
    }

    static func palettes(_ any: Any?) -> [String: [String]] {
        var out: [String: [String]] = [:]
        for (k, v) in (any as? [String: Any]) ?? [:] {
            if let a = v as? [String], a.count >= 3 { out[k] = a }
        }
        return out
    }

    /// Reads `materials.json` (`{"materials": {name: {"day": [base, lit, shade, line]}}}`) into ``materials``.
    mutating func addMaterials(json data: Data) {
        guard let root = (try? JSONSerialization.jsonObject(with: data)) as? [String: Any],
              let mats = root["materials"] as? [String: Any] else { return }
        for (k, v) in mats {
            if let o = v as? [String: Any], let day = o["day"] as? [String], day.count >= 3 { materials[k] = day }
        }
    }

    static func choices(_ any: Any) -> [AssetChoice] {
        if let s = any as? String { return [AssetChoice(s)] }
        guard let list = any as? [Any] else {
            if let o = any as? [String: Any], let p = o["prefix"] as? String ?? o["asset"] as? String {
                return [AssetChoice(p, o["tint"] as? String ?? o["leaf"] as? String, (o["weight"] as? NSNumber)?.doubleValue ?? 1)]
            }
            return []
        }
        var out: [AssetChoice] = []
        for e in list {
            if let s = e as? String { out.append(AssetChoice(s)); continue }
            if let o = e as? [String: Any] { out += choices(o); continue }
            guard let arr = e as? [Any], let p = arr.first as? String else { continue }
            var tint: String?
            var w = 1.0
            for x in arr.dropFirst() {
                if let s = x as? String { tint = s } else if let n = x as? NSNumber { w = n.doubleValue }
            }
            out.append(AssetChoice(p, tint, w))
        }
        return out
    }
}

/// The scenery asset library: every SVG under a directory (`assets/scenery`), by name.
public final class AssetLibrary: Sendable {
    /// name (`tree/maple-a`) -> asset.
    public let assets: [String: SceneryAsset]
    /// Sorted names.
    public let names: [String]
    /// `biomes.json`, when present.
    public let mapping: BiomeMapping?
    /// Files that failed to parse (name, reason); they are skipped.
    public let failures: [(String, String)]
    /// Where the assets came from (nil when built in memory).
    public let directory: URL?
    /// Hand-composed scenes by peak id (`data/scenes/<id>.json` beside the asset folder in the app
    /// bundle, `extension/data/scenes` in the repo); see docs/scene-composition.md.
    public let compositions: [String: SceneComposition]

    /// Loads every `*.svg` below `directory` (one level of kind folders or deeper) and `biomes.json`.
    public init(directory: URL) throws {
        self.directory = directory
        let fm = FileManager.default
        var assets: [String: SceneryAsset] = [:]
        var failures: [(String, String)] = []
        let base = directory.standardizedFileURL.path
        if let e = fm.enumerator(at: directory, includingPropertiesForKeys: nil) {
            for case let url as URL in e where url.pathExtension.lowercased() == "svg" {
                var rel = url.standardizedFileURL.path
                if rel.hasPrefix(base) { rel = String(rel.dropFirst(base.count)) }
                while rel.hasPrefix("/") { rel.removeFirst() }
                let name = String(rel.dropLast(4))
                // skip drafts and Finder duplicates ("tree/x-a 2.svg")
                if name.hasPrefix("_") || name.contains("/_") || name.contains(" ") || name.contains(".") { continue }
                do {
                    let text = try String(contentsOf: url, encoding: .utf8)
                    assets[name] = try SceneryAsset(name: name, svg: text)
                } catch {
                    failures.append((name, "\(error)"))
                }
            }
        }
        let mapURL = directory.appendingPathComponent("biomes.json")
        var mapping: BiomeMapping?
        if let data = try? Data(contentsOf: mapURL) {
            do { mapping = try BiomeMapping(json: data) } catch { failures.append(("biomes.json", "\(error)")) }
        }
        if let data = try? Data(contentsOf: directory.appendingPathComponent("materials.json")) {
            var m = mapping ?? BiomeMapping()
            m.addMaterials(json: data)
            mapping = m
        }
        var compositions: [String: SceneComposition] = [:]
        if let dir = SceneComposition.directory(nextTo: directory) {
            let loaded = SceneComposition.loadAll(from: dir)
            compositions = loaded.compositions
            failures += loaded.failures
        }
        self.assets = assets
        self.names = assets.keys.sorted()
        self.mapping = mapping
        self.failures = failures
        self.compositions = compositions
    }

    /// A library from already-parsed assets (tests, previews).
    public init(assets: [SceneryAsset], mapping: BiomeMapping? = nil, compositions: [String: SceneComposition] = [:]) {
        var d: [String: SceneryAsset] = [:]
        for a in assets { d[a.name] = a }
        self.assets = d
        self.names = d.keys.sorted()
        self.mapping = mapping
        self.failures = []
        self.directory = nil
        self.compositions = compositions
    }

    /// The same assets with other compositions (tests, the scene editor).
    public func with(compositions: [String: SceneComposition]) -> AssetLibrary {
        AssetLibrary(assets: Array(assets.values), mapping: mapping, compositions: compositions)
    }

    /// The asset named `name`.
    public subscript(name: String) -> SceneryAsset? { assets[name] }

    /// Variants of a family: `tree/maple` -> `tree/maple-a`, `tree/maple-b`; an exact name matches itself.
    public func variants(_ prefix: String) -> [String] {
        if assets[prefix] != nil && !prefix.hasSuffix("-") {
            let more = names.filter { $0.hasPrefix(prefix + "-") }
            return more.isEmpty ? [prefix] : [prefix] + more
        }
        let p = prefix.hasSuffix("-") ? prefix : prefix + "-"
        return names.filter { $0.hasPrefix(p) }
    }

    /// True when at least one variant of the family exists.
    public func has(_ prefix: String) -> Bool { !variants(prefix).isEmpty }

    /// Keeps the choices whose family exists.
    public func available(_ choices: [AssetChoice]) -> [AssetChoice] { choices.filter { has($0.prefix) } }

    /// The bundled scenery folder of a repo checkout, found by walking up from `start` (dev tools).
    public static func findRepoAssets(from start: URL) -> URL? {
        var dir = start
        for _ in 0..<12 {
            let candidate = dir.appendingPathComponent("assets/scenery")
            if FileManager.default.fileExists(atPath: candidate.appendingPathComponent("README.md").path) { return candidate }
            dir = dir.deletingLastPathComponent()
        }
        return nil
    }
}
