import Foundation

/// The sun for a peak's latitude and climbing date (port of `extension/lib/sky.js`).
public enum Sky {
    private static let rad = Double.pi / 180

    /// "08-10" -> day of year (non-leap), as `dayOfYear` in sky.js: nil or ""
    /// means "06-21", a zero or unparseable month means June, a zero or
    /// unparseable day means the 21st, months clamp to 1...12. A fractional month
    /// gives NaN, as in JS.
    public static func dayOfYear(_ mmdd: String?) -> Double {
        let text = (mmdd?.isEmpty ?? true) ? "06-21" : mmdd!
        let parts = text.split(separator: "-", omittingEmptySubsequences: false).map { jsNumber(String($0)) }
        let m = parts.count > 0 ? parts[0] : .nan
        let d = parts.count > 1 ? parts[1] : .nan
        let cum: [Double] = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
        let mm = (m == 0 || m.isNaN) ? 6 : m
        let index = Swift.max(0, Swift.min(11, mm - 1))
        guard index == index.rounded() else { return .nan }
        return cum[Int(index)] + ((d == 0 || d.isNaN) ? 21 : d)
    }

    /// Sun elevation and azimuth (degrees; azimuth clockwise from north) for
    /// local apparent solar time `hour` (0-24).
    public static func solarPosition(latitude lat: Double, dayOfYear doy: Double, hour: Double) -> SunPosition {
        let decl = 23.44 * sin((2 * Double.pi * (284 + doy)) / 365) * rad
        let phi = lat * rad
        let h = (15 * (hour - 12)) * rad
        let sinEl = sin(phi) * sin(decl) + cos(phi) * cos(decl) * cos(h)
        let el = asin(Swift.max(-1, Swift.min(1, sinEl)))
        let az = atan2(-sin(h), tan(decl) * cos(phi) - sin(phi) * cos(h))
        return SunPosition(elevation: el / rad, azimuth: ((az / rad) + 360).truncatingRemainder(dividingBy: 360))
    }

    /// Solar hour of sunrise (elevation crosses -0.83 degrees, searched by the
    /// minute), or nil during polar day or night.
    public static func sunriseHour(latitude lat: Double, dayOfYear doy: Double) -> Double? {
        var prev = solarPosition(latitude: lat, dayOfYear: doy, hour: 0).elevation
        for m in 1...720 {
            let h = Double(m) / 60
            let e = solarPosition(latitude: lat, dayOfYear: doy, hour: h).elevation
            if prev < -0.83 && e >= -0.83 { return h }
            prev = e
        }
        return nil
    }

    /// Solar hour of sunset (24 - sunrise), or nil.
    public static func sunsetHour(latitude lat: Double, dayOfYear doy: Double) -> Double? {
        sunriseHour(latitude: lat, dayOfYear: doy).map { 24 - $0 }
    }

    /// JavaScript's `Number(string)` for the inputs dayOfYear sees.
    static func jsNumber(_ raw: String) -> Double {
        let s = JS.trim(raw)
        if s.isEmpty { return 0 }
        switch s {
        case "Infinity", "+Infinity": return .infinity
        case "-Infinity": return -.infinity
        default: break
        }
        let lower = s.lowercased()
        for (prefix, radix) in [("0x", 16), ("0o", 8), ("0b", 2)] where lower.hasPrefix(prefix) {
            let digits = lower.dropFirst(2)
            guard !digits.isEmpty, let v = UInt64(digits, radix: radix) else { return .nan }
            return Double(v)
        }
        let allowed = Set("0123456789+-.eE")
        guard s.allSatisfy({ allowed.contains($0) }), s.contains(where: \.isNumber) else { return .nan }
        if let e = s.firstIndex(where: { $0 == "e" || $0 == "E" }) {
            let mantissa = s[..<e]
            if !mantissa.contains(where: \.isNumber) { return .nan }
        }
        if s.hasPrefix("+") || s.hasPrefix("-") {
            let rest = s.dropFirst()
            if rest.hasPrefix("+") || rest.hasPrefix("-") { return .nan }
        }
        return Double(s) ?? .nan
    }
}

/// The sun in the sky, in degrees.
public struct SunPosition: Sendable, Hashable, Codable {
    /// Elevation above the horizon.
    public var elevation: Double
    /// Azimuth, clockwise from north, 0..<360.
    public var azimuth: Double
}

/// A sky phase: the poster keyframes of `extension/lib/palette.js`, without colours.
public enum SkyPhase: String, Sendable, Hashable, Codable, CaseIterable {
    case night, blue, dawn, dusk, goldenAM, goldenPM, day
}

/// How a theme should move between two phases.
public enum SkyTransition: String, Sendable, Hashable, Codable {
    /// One phase, nothing to blend.
    case hold
    /// A smooth pair (night-blue, golden-day): mix every colour by ``SkyState/blend``.
    case blend
    /// A warm-to-cool change: switch ink by ink (sky first, ground last) as
    /// ``SkyState/blend`` passes each ink's threshold, so nothing turns beige.
    case sweep
}

/// The renderer-agnostic state of the sky at an in-game hour on a mountain: the
/// sun, the phase pair and blend weight, and the night and light levels. Themes
/// turn it into colours.
public struct SkyState: Sendable, Hashable, Codable {
    /// The in-game hour asked for (may exceed 24).
    public var hour: Double
    /// `hour` wrapped to 0..<24 (local apparent solar time).
    public var solarHour: Double
    /// True from solar noon on: twilight is dusk rather than dawn, golden hour is PM.
    public var evening: Bool
    /// The sun's position.
    public var sun: SunPosition
    /// The phase being left.
    public var from: SkyPhase
    /// The phase being entered (equal to `from` while holding).
    public var to: SkyPhase
    /// Smoothstepped progress from `from` to `to`, 0...1 (0 while holding).
    public var blend: Double
    /// How to move between the phases.
    public var transition: SkyTransition
    /// Star and night weight, 0...1: `clamp((-elevation - 3) / 9)`.
    public var night: Double
    /// Overall light level, 0...1: `clamp((elevation + 8) / 16)`.
    public var level: Double

    /// Sun elevation in degrees.
    public var sunElevation: Double { sun.elevation }
    /// Sun azimuth in degrees.
    public var sunAzimuth: Double { sun.azimuth }

    /// The weight of each phase present (one or two entries, summing to 1).
    public var weights: [SkyPhase: Double] {
        if from == to { return [from: 1] }
        return [from: 1 - blend, to: blend]
    }

    /// The phase with the larger weight.
    public var dominantPhase: SkyPhase { blend >= 0.5 ? to : from }

    /// Sky state for latitude (nil = 40, as palette.js) and climbing date "MM-DD" (nil = "06-21").
    public init(latitude: Double?, date: String?, hour: Double) {
        let doy = Sky.dayOfYear(date)
        let solar = ((hour.truncatingRemainder(dividingBy: 24)) + 24).truncatingRemainder(dividingBy: 24)
        let sun = Sky.solarPosition(latitude: latitude ?? 40, dayOfYear: doy, hour: solar)
        let e = sun.elevation
        let evening = solar >= 12
        let stops = evening ? Self.eveningStops : Self.morningStops
        var from = SkyPhase.day
        var to = SkyPhase.day
        var t = 0.0
        var transition = SkyTransition.hold
        for i in 1..<stops.count where e <= stops[i].0 {
            let (e0, k0) = stops[i - 1]
            let (e1, k1) = stops[i]
            from = k0
            to = k1
            if k0 == k1 {
                t = 0
                transition = .hold
            } else {
                let x = (e - e0) / (e1 - e0)
                t = x * x * (3 - 2 * x)
                transition = Self.smoothPairs.contains([k0, k1]) ? .blend : .sweep
            }
            break
        }
        self.hour = hour
        self.solarHour = solar
        self.evening = evening
        self.sun = sun
        self.from = from
        self.to = to
        self.blend = t
        self.transition = transition
        self.night = JS.clamp((-e - 3) / 9, 0, 1)
        self.level = JS.clamp((e + 8) / 16, 0, 1)
    }

    /// Sky state for a mountain at in-game `hour`, using its latitude and trail date.
    public init(mountain: Mountain, hour: Double) {
        self.init(latitude: mountain.lat, date: mountain.trail.date, hour: hour)
    }

    // Sun-elevation stops (palette.js). Between stops the phase holds; inside the
    // short windows it changes.
    private static let morningStops: [(Double, SkyPhase)] = [
        (-99, .night), (-11, .night), (-9, .blue), (-5, .blue), (-3, .dawn), (2, .dawn),
        (5, .goldenAM), (12, .goldenAM), (17, .day), (99, .day),
    ]
    private static let eveningStops: [(Double, SkyPhase)] = [
        (-99, .night), (-11, .night), (-9, .blue), (-5, .blue), (-3, .dusk), (2, .dusk),
        (5, .goldenPM), (12, .goldenPM), (17, .day), (99, .day),
    ]
    private static let smoothPairs: Set<[SkyPhase]> = [
        [.night, .blue], [.blue, .night], [.goldenAM, .day], [.day, .goldenAM], [.goldenPM, .day], [.day, .goldenPM],
    ]
}
