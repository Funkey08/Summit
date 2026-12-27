import Foundation
import SummitCore

/// Display facts for a mountain, shared by the plan card, the route panel, the
/// poster and the permit. `shift` moves the in-game clock (a chosen set-off time).
struct PeakFacts {
    let mountain: Mountain
    var shift: Double = 0

    /// Facts in a chosen look.
    init(mountain: Mountain, look: SceneLook) {
        self.mountain = mountain
        shift = look.hourShift(for: mountain)
    }

    init(mountain: Mountain, shift: Double = 0) {
        self.mountain = mountain
        self.shift = shift
    }

    var start: Double { mountain.startElevation ?? mountain.trail.points.first?.elevation ?? 0 }
    var summit: String { SummitFormat.elevation(mountain.elevation) + " m" }
    var gain: String { "+" + SummitFormat.elevation(max(0, mountain.elevation - start)) + " m" }
    var setOff: String { SummitFormat.clock(mountain.trail.hour(at: 0) + shift) }
    var top: String { SummitFormat.clock(mountain.trail.hour(at: 1) + shift) }
    /// Whole days between setting off and the top (0 = same day), by the clock's midnights.
    var topDays: Int {
        let a = mountain.trail.hour(at: 0) + shift, b = mountain.trail.hour(at: 1) + shift
        return max(0, Int((b / 24).rounded(.down)) - Int((a / 24).rounded(.down)))
    }
    /// The top time with a next-day marker when the climb crosses midnight ("13:06 +1").
    var topMarked: String { topDays > 0 ? "\(top) +\(topDays)" : top }
    var minutes: String { SummitFormat.minutes(mountain.minutes) }

    /// "Japan · Yoshida Trail".
    var countryTrail: String {
        mountain.custom ? "Sketched · \(mountain.trail.name)" : "\(mountain.country) · \(mountain.trail.name)"
    }

    /// The name without "Mount"/"Mt." for tight map labels.
    static func shortName(_ name: String) -> String {
        var n = name
        if let slash = n.range(of: " / ") { n = String(n[..<slash.lowerBound]) }
        for suffix in [" Maunga"] where n.hasSuffix(suffix) { n = String(n.dropLast(suffix.count)) }
        for p in ["Mount ", "Mt. ", "Volcán ", "Nevado ", "Jbel ", "Pico "] where n.hasPrefix(p) {
            n = String(n.dropFirst(p.count))
            break
        }
        for p in ["de ", "del "] where n.hasPrefix(p) { n = String(n.dropFirst(p.count)) }
        return n
    }
}

/// A permit number from the session or plan, stable per mountain and day.
enum PermitNumber {
    static func make(_ seed: String) -> String {
        var h: UInt32 = 2166136261
        for b in seed.utf8 { h = (h ^ UInt32(b)) &* 16777619 }
        return String(format: "%04d", Int(h % 9000) + 1000)
    }
}
