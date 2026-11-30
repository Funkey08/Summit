import Foundation
import SummitCore

/// A hand-composed scene for one peak (`extension/data/scenes/<id>.json`, schema in
/// docs/scene-composition.md): a few deliberate elements (a near bank, clumps of trees,
/// a far-shore band, villages along a road, a skyline across the water, a cairn with
/// flag strings, clouds at their altitude, birds) instead of the old landscape rows.
/// When a peak has a composition the builder draws it and ignores the landscape's
/// features (the landscape's `snowline`, `near` and `reflect` stay as defaults).
public struct SceneComposition: Sendable, Hashable {
    /// The peak id (file name).
    public var id: String
    /// Every top-level member as decoded (`mountain`, `water`, `species`, `clouds`, `birds`...).
    public var fields: [String: JSONValue]
    /// The elements, in drawing order (each also depth-sorted with its neighbours).
    public var elements: [Element]

    /// One composition element: a `type` plus its members.
    public struct Element: Sendable, Hashable {
        public var type: String
        public var fields: [String: JSONValue]

        public init?(json: JSONValue) {
            guard let o = json.object, let t = o["type"]?.string else { return nil }
            type = t
            fields = o
        }

        public subscript(key: String) -> JSONValue? { fields[key] }
        func num(_ k: String) -> Double? { fields[k]?.number }
        func str(_ k: String) -> String? { fields[k]?.string }
        func bool(_ k: String) -> Bool? { fields[k]?.bool }
        func pair(_ k: String) -> (Double, Double)? {
            guard let a = fields[k]?.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
            return (x, y)
        }
        func points(_ k: String) -> [[Double]] {
            (fields[k]?.array ?? []).compactMap { $0.array?.compactMap(\.number) }
        }
    }

    public init(id: String, fields: [String: JSONValue]) {
        self.id = id
        self.fields = fields
        elements = (fields["elements"]?.array ?? []).compactMap(Element.init(json:))
    }

    /// Parses a composition file.
    public init(id: String, json data: Data) throws {
        let fields = try JSONDecoder().decode([String: JSONValue].self, from: data)
        self.init(id: id, fields: fields)
    }

    /// Member lookup.
    public subscript(key: String) -> JSONValue? { fields[key] }

    /// Every `<id>.json` in a directory (files starting with `_` are drafts and skipped).
    public static func loadAll(from directory: URL) -> (compositions: [String: SceneComposition], failures: [(String, String)]) {
        var out: [String: SceneComposition] = [:]
        var failures: [(String, String)] = []
        let fm = FileManager.default
        guard let files = try? fm.contentsOfDirectory(at: directory, includingPropertiesForKeys: nil) else { return ([:], []) }
        for url in files where url.pathExtension == "json" {
            let id = url.deletingPathExtension().lastPathComponent
            if id.hasPrefix("_") || id.contains(" ") { continue }
            do {
                out[id] = try SceneComposition(id: id, json: Data(contentsOf: url))
            } catch {
                failures.append(("scenes/\(id).json", "\(error)"))
            }
        }
        return (out, failures)
    }

    /// Where the compositions live next to an asset folder: `../data/scenes` in the app bundle
    /// (the scenery and data folders are siblings), `../../extension/data/scenes` in the repo.
    public static func directory(nextTo assets: URL) -> URL? {
        let fm = FileManager.default
        let candidates = [
            assets.deletingLastPathComponent().appendingPathComponent("data/scenes"),
            assets.deletingLastPathComponent().deletingLastPathComponent().appendingPathComponent("extension/data/scenes"),
        ]
        var isDir: ObjCBool = false
        return candidates.first { fm.fileExists(atPath: $0.path, isDirectory: &isDir) && isDir.boolValue }
    }
}
