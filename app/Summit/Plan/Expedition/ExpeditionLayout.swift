import Foundation

/// How the Expedition (mountain selection) is laid out: the printed ticket (default), the
/// side drawer, or the framed print with its luggage tag. Stored in the app settings and
/// chosen in Settings > Layout; `SUMMIT_SNAPSHOT_LAYOUT=ticket|drawer|framed` sets it for a
/// whole snapshot run.
enum ExpeditionLayout: String, Codable, CaseIterable, Identifiable, Sendable {
    case ticket, drawer, framed

    var id: String { rawValue }

    var label: String {
        switch self {
        case .ticket: "Ticket"
        case .drawer: "Drawer"
        case .framed: "Framed print"
        }
    }

    /// One short line under each choice in Settings.
    var blurb: String {
        switch self {
        case .ticket: "The poster fills the window; the plan folds into a printed ticket."
        case .drawer: "The poster fills the window; the plan opens from a side drawer."
        case .framed: "The poster in a paper frame, the plan on a luggage tag."
        }
    }

    /// The Expedition's line under "Plan your climbs on" in Settings: names where the plan sits in
    /// the chosen layout, so it never describes an older design.
    var menuLine: String {
        switch self {
        case .ticket: "The mountain first, your plan on a printed ticket."
        case .drawer: "The mountain first, your plan in a side drawer."
        case .framed: "The mountain framed, your plan on a luggage tag."
        }
    }

    static var envOverride: ExpeditionLayout? {
        ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_LAYOUT"].flatMap(ExpeditionLayout.init(rawValue:))
    }
}
