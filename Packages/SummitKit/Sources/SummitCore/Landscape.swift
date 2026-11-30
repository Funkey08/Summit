import Foundation

/// A hand-placed landscape (`extension/data/landscapes/<id>.json`): what really
/// stands in front of a view. Known top-level fields are typed; everything else
/// stays available in ``fields``, so new fields never break decoding.
public struct Landscape: Codable, Sendable, Hashable {
    /// Every top-level member as decoded, including the typed ones below.
    public var fields: [String: JSONValue]
    /// The features, drawn in order.
    public var features: [LandscapeFeature]

    /// Material of the nearest layer (a palette material name).
    public var near: String? { fields["near"]?.string }
    /// Snow cap depth as a fraction of summit-to-horizon; 0 = none.
    public var snowline: Double? { fields["snowline"]?.number }
    /// Optional snow on a mountainous near layer.
    public var nearSnow: Double? { fields["nearSnow"]?.number }
    /// false = no mirrored peak in the water.
    public var reflect: Bool? { fields["reflect"]?.bool }
    /// false = no summit snow plume.
    public var plume: Bool? { fields["plume"]?.bool }
    /// Author's note about the view.
    public var note: String? { fields["note"]?.string }

    public init(fields: [String: JSONValue]) {
        self.fields = fields
        self.features = (fields["features"]?.array ?? []).compactMap(LandscapeFeature.init(json:))
    }

    public init(from decoder: any Decoder) throws {
        let fields = try [String: JSONValue](from: decoder)
        if let raw = fields["features"], raw.array == nil, !raw.isNull {
            throw DecodingError.dataCorrupted(.init(codingPath: decoder.codingPath, debugDescription: "landscape features must be an array"))
        }
        self.init(fields: fields)
    }

    public func encode(to encoder: any Encoder) throws {
        var out = fields
        out["features"] = .array(features.map { .object($0.fields) })
        try out.encode(to: encoder)
    }
}

/// One landscape feature: a semantic `type` ("town", "canopy", "rail"...) plus
/// all its other members, typed as JSON.
public struct LandscapeFeature: Sendable, Hashable {
    /// The semantic kind of feature.
    public var type: String
    /// Every member, including `type`.
    public var fields: [String: JSONValue]

    /// A feature from a JSON object (`type` is "" when missing); nil for non-objects.
    public init?(json: JSONValue) {
        guard let o = json.object else { return nil }
        type = o["type"]?.string ?? ""
        fields = o
    }

    /// Member lookup.
    public subscript(key: String) -> JSONValue? { fields[key] }
    /// True when drawn in front of the lake (`"front": true`).
    public var front: Bool { fields["front"]?.bool ?? false }
}
