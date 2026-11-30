import Foundation

/// Loads the shipped data: `catalog.json`, `mountains/<id>.json` and
/// `landscapes/<id>.json` from one directory (the app points it at `extension/data`).
public struct MountainLibrary: Sendable {
    /// The data directory.
    public let directory: URL
    /// The decoded catalog, in file order.
    public let catalog: Catalog

    /// Errors raised while loading.
    public enum LoadError: Error, Equatable {
        /// No mountain file for this id.
        case unknownMountain(String)
    }

    /// Reads and decodes `catalog.json` in `directory`.
    public init(directory: URL) throws {
        self.directory = directory
        let data = try Data(contentsOf: directory.appendingPathComponent("catalog.json"))
        catalog = try JSONDecoder().decode(Catalog.self, from: data)
    }

    /// Catalog rows.
    public var entries: [CatalogEntry] { catalog.mountains }

    /// The catalog row for an id.
    public func entry(id: String) -> CatalogEntry? { catalog.mountains.first { $0.id == id } }

    /// Loads `mountains/<id>.json`, filling `countryCode` from the catalog when the file lacks it.
    public func mountain(id: String) throws -> Mountain {
        let url = directory.appendingPathComponent("mountains").appendingPathComponent(id + ".json")
        guard FileManager.default.fileExists(atPath: url.path) else { throw LoadError.unknownMountain(id) }
        var m = try JSONDecoder().decode(Mountain.self, from: Data(contentsOf: url))
        if m.countryCode == nil { m.countryCode = entry(id: id)?.countryCode }
        return m
    }

    /// Loads `landscapes/<id>.json`, or nil when the peak has no hand-placed landscape.
    public func landscape(id: String) throws -> Landscape? {
        let url = directory.appendingPathComponent("landscapes").appendingPathComponent(id + ".json")
        guard FileManager.default.fileExists(atPath: url.path) else { return nil }
        return try JSONDecoder().decode(Landscape.self, from: Data(contentsOf: url))
    }

    /// The mountain with its landscape merged in as ``Mountain/landscape`` (as app-state.js does).
    public func mountainWithLandscape(id: String) throws -> Mountain {
        var m = try mountain(id: id)
        m.landscape = try landscape(id: id)
        return m
    }

    /// Every catalog mountain, in catalog order.
    public func allMountains() throws -> [Mountain] {
        try catalog.mountains.map { try mountain(id: $0.id) }
    }
}
