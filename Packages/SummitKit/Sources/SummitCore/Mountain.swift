import Foundation

/// A peak as described by `docs/mountain-schema.md` (schema 1): one JSON file in
/// `extension/data/mountains/<id>.json`, or the output of ``Procedural/generateMountain(_:)``.
/// All drawing coordinates are in the 1600 x 900 design frame, y downward.
public struct Mountain: Codable, Sendable, Hashable, Identifiable {
    public var schema: Int
    /// kebab-case id, also the file name.
    public var id: String
    public var name: String
    public var localName: String?
    public var country: String
    /// ISO 3166-1 alpha-2 code ("AQ" for Antarctica). Present in the catalog; optional here.
    public var countryCode: String?
    /// Continent of the summit (or "Custom").
    public var region: String
    public var lat: Double
    public var lon: Double
    /// Surveyed summit height, metres.
    public var elevation: Double
    /// Trailhead height (custom mountains only; real peaks carry it in the catalog and camps).
    public var startElevation: Double?
    /// Focus-session category in minutes (any length for custom mountains).
    public var minutes: Int
    public var biome: String
    public var custom: Bool
    /// The builder parameters of a custom mountain.
    public var params: CustomMountainParams?
    public var view: View
    public var projection: Projection
    /// Silhouettes, far to near, 401 samples each.
    public var layers: [Layer]
    /// Index into ``layers`` of the layer holding the summit.
    public var peakLayer: Int
    public var snow: Snow?
    public var water: Water?
    public var summit: Point
    public var trail: Trail
    public var attribution: [String]
    /// The hand-placed landscape, when the app merged one in (not part of the mountain files).
    public var landscape: Landscape?

    /// Where the scene is "photographed" from.
    public struct View: Codable, Sendable, Hashable {
        public var name: String
        public var lat: Double
        public var lon: Double
        /// Observer ground height, metres.
        public var elevation: Double
        public var distanceKm: Double
    }

    /// How the view maps to the frame.
    public struct Projection: Codable, Sendable, Hashable {
        /// Compass bearing of the frame centre, degrees.
        public var azimuth: Double
        /// Horizontal field of view across 1600 units, degrees.
        public var fov: Double
        public var pxPerDegX: Double
        public var pxPerDegY: Double
        /// y of elevation angle 0.
        public var horizonY: Double
    }

    /// One silhouette: `ridge[i]` is the y at x = 4 i (401 values).
    public struct Layer: Codable, Sendable, Hashable {
        /// Distance band `[near, far]` in kilometres.
        public var km: [Double]
        public var ridge: [Double]
    }

    /// Snow fills from the peak layer's ridge down to `lower[i]`; nil = no snow in that column.
    public struct Snow: Codable, Sendable, Hashable {
        public var lower: [Double?]
    }

    /// A lake or sea filling the foreground from `y` down.
    public struct Water: Codable, Sendable, Hashable {
        public var y: Double
    }

    /// A point in the design frame.
    public struct Point: Codable, Sendable, Hashable {
        public var x: Double
        public var y: Double
        public init(x: Double, y: Double) { self.x = x; self.y = y }
    }

    /// The route, trailhead to summit.
    public struct Trail: Codable, Sendable, Hashable {
        public var name: String
        /// "OpenStreetMap", "waypoints" or "procedural".
        public var source: String
        public var points: [TrailPoint]
        public var camps: [Camp]
        public var clock: [ClockKey]
        /// MM-DD of a typical climbing day, for the sun's path.
        public var date: String
    }

    private enum CodingKeys: String, CodingKey {
        case schema, id, name, localName, country, countryCode, region, lat, lon, elevation, startElevation, minutes,
             biome, custom, params, view, projection, layers, peakLayer, snow, water, summit, trail, attribution, landscape
    }

    /// Encodes like the JS objects: `snow` and `water` are written as `null` when absent.
    public func encode(to encoder: any Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encode(schema, forKey: .schema)
        try c.encode(id, forKey: .id)
        try c.encode(name, forKey: .name)
        try c.encodeIfPresent(localName, forKey: .localName)
        try c.encode(country, forKey: .country)
        try c.encodeIfPresent(countryCode, forKey: .countryCode)
        try c.encode(region, forKey: .region)
        try c.encode(lat, forKey: .lat)
        try c.encode(lon, forKey: .lon)
        try c.encode(elevation, forKey: .elevation)
        try c.encodeIfPresent(startElevation, forKey: .startElevation)
        try c.encode(minutes, forKey: .minutes)
        try c.encode(biome, forKey: .biome)
        try c.encode(custom, forKey: .custom)
        try c.encodeIfPresent(params, forKey: .params)
        try c.encode(view, forKey: .view)
        try c.encode(projection, forKey: .projection)
        try c.encode(layers, forKey: .layers)
        try c.encode(peakLayer, forKey: .peakLayer)
        try c.encode(snow, forKey: .snow)
        try c.encode(water, forKey: .water)
        try c.encode(summit, forKey: .summit)
        try c.encode(trail, forKey: .trail)
        try c.encode(attribution, forKey: .attribution)
        try c.encodeIfPresent(landscape, forKey: .landscape)
    }
}

/// `[x, y, elevationMetres, visible, t]` in the JSON.
public struct TrailPoint: Codable, Sendable, Hashable {
    public var x: Double
    public var y: Double
    /// Metres.
    public var elevation: Double
    /// Whether the point can be seen from the viewpoint (1/0 in the JSON).
    public var visible: Bool
    /// Cumulative 3D distance along the trail as a fraction 0...1.
    public var t: Double

    public init(x: Double, y: Double, elevation: Double, visible: Bool, t: Double) {
        self.x = x; self.y = y; self.elevation = elevation; self.visible = visible; self.t = t
    }

    public init(from decoder: any Decoder) throws {
        var c = try decoder.unkeyedContainer()
        x = try c.decode(Double.self)
        y = try c.decode(Double.self)
        elevation = try c.decode(Double.self)
        visible = try c.decode(Double.self) != 0
        t = try c.decode(Double.self)
    }

    public func encode(to encoder: any Encoder) throws {
        var c = encoder.unkeyedContainer()
        try c.encode(x)
        try c.encode(y)
        try c.encode(elevation)
        try c.encode(visible ? 1 : 0)
        try c.encode(t)
    }
}

/// A named stop along the trail, including the trailhead.
public struct Camp: Codable, Sendable, Hashable {
    public var name: String
    public var elevation: Double
    public var t: Double
    public init(name: String, elevation: Double, t: Double) { self.name = name; self.elevation = elevation; self.t = t }
}

/// An in-game time keyframe `[t, hour]`; hours may exceed 24 (28.5 = 04:30 next day).
public struct ClockKey: Codable, Sendable, Hashable {
    public var t: Double
    public var hour: Double
    public init(t: Double, hour: Double) { self.t = t; self.hour = hour }

    public init(from decoder: any Decoder) throws {
        var c = try decoder.unkeyedContainer()
        t = try c.decode(Double.self)
        hour = try c.decode(Double.self)
    }

    public func encode(to encoder: any Encoder) throws {
        var c = encoder.unkeyedContainer()
        try c.encode(t)
        try c.encode(hour)
    }
}

/// `extension/data/catalog.json`: every shipped peak without the heavy arrays.
public struct Catalog: Codable, Sendable, Hashable {
    public var schema: Int
    public var mountains: [CatalogEntry]
}

/// One catalog row, for pickers and the world map.
public struct CatalogEntry: Codable, Sendable, Hashable, Identifiable {
    public var id: String
    public var name: String
    public var localName: String?
    public var country: String
    /// ISO 3166-1 alpha-2; the app draws its flag asset from this.
    public var countryCode: String
    public var region: String
    public var lat: Double
    public var lon: Double
    public var elevation: Double
    public var minutes: Int
    /// Trail name.
    public var trail: String
    public var startElevation: Double
    public var biome: String
    /// Viewpoint name.
    public var view: String
    public var clockStart: Double
    public var clockEnd: Double
}

/// Anything the duration helpers can sort: catalog entries, mountains, snapshots.
public protocol PeakSummary {
    var minutes: Int { get }
    var elevation: Double { get }
    /// Trailhead height; nil counts as 0, as in JS.
    var startElevationOrNil: Double? { get }
}

extension CatalogEntry: PeakSummary {
    public var startElevationOrNil: Double? { startElevation }
}

extension Mountain: PeakSummary {
    public var startElevationOrNil: Double? { startElevation }
}
