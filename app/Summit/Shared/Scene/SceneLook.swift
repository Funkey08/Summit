import Foundation
import SummitCore
import SummitScene

/// When the climb sets off: the route's real timing, or a chosen time of day.
/// A chosen time shifts the whole in-game clock (every keyframe of the trail
/// clock moves by the same number of hours), so the climb keeps its real length.
enum TimeOfDay: String, Codable, CaseIterable, Identifiable, Sendable {
    case real, dawn, morning, afternoon, evening, night

    var id: String { rawValue }

    var label: String {
        switch self {
        case .real: "Real schedule"
        case .dawn: "Dawn"
        case .morning: "Morning"
        case .afternoon: "Afternoon"
        case .evening: "Evening"
        case .night: "Night"
        }
    }

    var symbol: String {
        switch self {
        case .real: "clock"
        case .dawn: "sunrise"
        case .morning: "sun.min"
        case .afternoon: "sun.max"
        case .evening: "sunset"
        case .night: "moon.stars"
        }
    }

    /// The set-off hour (local solar time) at the mountain's latitude and
    /// climbing date; nil for the real schedule. Dawn is just before sunrise,
    /// morning in the low golden light, evening an hour before sunset and night
    /// well after it. Polar day or night falls back to fixed hours.
    func setOffHour(for m: Mountain) -> Double? {
        let doy = Sky.dayOfYear(m.trail.date)
        let rise = Sky.sunriseHour(latitude: m.lat, dayOfYear: doy)
        let set = Sky.sunsetHour(latitude: m.lat, dayOfYear: doy)
        switch self {
        case .real: return nil
        case .dawn: return (rise ?? 5.4) - 0.12
        case .morning: return rise.map { $0 + 1.0 } ?? 8.5
        case .afternoon: return 14.5
        case .evening: return (set ?? 19.5) - 0.75
        case .night: return set.map { min(23.5, $0 + 2.5) } ?? 23
        }
    }
}

/// How a scene is lit and dressed: the set-off time and the season. Stored with
/// the plan, the running climb and each log entry. In the shared JSON shapes it
/// only ever adds two optional keys, `timeOfDay` and `season`, and writes nothing
/// for the real schedule in the real season.
struct SceneLook: Codable, Hashable, Sendable {
    var timeOfDay: TimeOfDay = .real
    /// nil = the season of the route's real climbing date.
    var season: Season?

    static let real = SceneLook()

    init(timeOfDay: TimeOfDay = .real, season: Season? = nil) {
        self.timeOfDay = timeOfDay
        self.season = season
    }

    var isReal: Bool { timeOfDay == .real && season == nil }

    enum CodingKeys: String, CodingKey { case timeOfDay, season }

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        timeOfDay = (try? c.decodeIfPresent(TimeOfDay.self, forKey: .timeOfDay)) ?? .real
        season = (try? c.decodeIfPresent(Season.self, forKey: .season)) ?? nil
    }

    func encode(to encoder: any Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        if timeOfDay != .real { try c.encode(timeOfDay, forKey: .timeOfDay) }
        try c.encodeIfPresent(season, forKey: .season)
    }

    /// Hours added to the mountain's trail clock (0 for the real schedule).
    func hourShift(for m: Mountain) -> Double {
        guard let target = timeOfDay.setOffHour(for: m) else { return 0 }
        let start = m.trail.clock.first?.hour ?? m.trail.hour(at: 0)
        // Keep the route's day count: only the hour within the day moves.
        let wrapped = (start.truncatingRemainder(dividingBy: 24) + 24).truncatingRemainder(dividingBy: 24)
        return target - wrapped
    }

    /// The in-game hour at trail fraction `p`, shifted.
    func hour(_ m: Mountain, at p: Double) -> Double { m.trail.hour(at: p) + hourShift(for: m) }

    /// The season to draw: the chosen one where seasons show, else nil (the renderer's typical season).
    func season(for m: Mountain) -> Season? {
        guard let season, SeasonRule.applies(to: m) else { return nil }
        return season
    }

    /// The season the scene shows (chosen, or the typical one).
    func shownSeason(for m: Mountain) -> Season { season(for: m) ?? SeasonRule.typical(for: m) }

    /// A short note for the logbook ("dawn start, autumn"); nil for the real look.
    var note: String? {
        var parts: [String] = []
        if timeOfDay != .real { parts.append("\(timeOfDay.label.lowercased()) start") }
        if let season { parts.append(season.lookLabel.lowercased()) }
        return parts.isEmpty ? nil : parts.joined(separator: ", ")
    }
}

/// Where a season visibly changes a view: temperate latitudes (between the
/// tropics and the polar circles) with seasonal vegetation. Tropical, polar,
/// desert and high glacier-only views look the same all year, so the season
/// control is hidden for them. Sketched mountains always allow it.
enum SeasonRule {
    static let staticBiomes: Set<String> = ["glacier", "polar", "desert"]

    static func applies(to m: Mountain) -> Bool {
        if m.custom { return true }
        let lat = abs(m.lat)
        guard lat >= 23.5, lat <= 66 else { return false }
        return !staticBiomes.contains(m.biome)
    }

    static func typical(for m: Mountain) -> Season { Season.typical(date: m.trail.date, latitude: m.lat) }

    /// Seasons that suit a sketched landscape (for Surprise me): the tropics,
    /// savanna and desert only make sense in summer; ice is fine in winter too.
    static func suits(biome: String, _ s: Season) -> Bool {
        switch biome {
        case "rainforest", "savanna", "desert", "fynbos": return s == .summer
        case "glacier", "polar": return s == .summer || s == .winter
        case "volcanic": return s != .autumn
        default: return true
        }
    }
}

extension Season {
    /// App-side display name (prefixed so it never collides with SummitScene's own API).
    var lookLabel: String {
        switch self {
        case .spring: "Spring"
        case .summer: "Summer"
        case .autumn: "Autumn"
        case .winter: "Winter"
        }
    }

    var lookSymbol: String {
        switch self {
        case .spring: "camera.macro"
        case .summer: "sun.max"
        case .autumn: "leaf"
        case .winter: "snowflake"
        }
    }
}

/// Encodes a value and a look into ONE JSON object: the look adds only its
/// optional `timeOfDay` / `season` keys, so the shared shapes stay compatible.
struct WithLook<Base: Encodable>: Encodable {
    var base: Base
    var look: SceneLook?

    func encode(to encoder: any Encoder) throws {
        try base.encode(to: encoder)
        if let look, !look.isReal { try look.encode(to: encoder) }
    }
}

/// Reads the look keys (and the object's `id`) back out of such an object.
struct LookFields: Decodable {
    var id: String?
    var look: SceneLook

    private enum K: String, CodingKey { case id }

    init(from decoder: any Decoder) throws {
        id = try? decoder.container(keyedBy: K.self).decodeIfPresent(String.self, forKey: .id)
        look = (try? SceneLook(from: decoder)) ?? .real
    }
}
