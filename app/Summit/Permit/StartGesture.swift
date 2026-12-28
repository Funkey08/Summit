import Foundation

/// How a climb begins on the permit (Settings > Start a climb by): clip the carabiner onto the
/// permit's sling (the default), or tear the pack tag off (the original gesture, unchanged).
enum StartGesture: String, Codable, CaseIterable, Identifiable, Sendable {
    case carabiner, tear

    var id: String { rawValue }

    var label: String {
        switch self {
        case .carabiner: "Clipping the carabiner"
        case .tear: "Tearing the tag"
        }
    }

    /// One short line under each choice in Settings.
    var blurb: String {
        switch self {
        case .carabiner: "Drag the carabiner onto the permit's sling, or press Space."
        case .tear: "Pull the orange pack tag off the permit, or press Space."
        }
    }

    /// Snapshot runs: `SUMMIT_SNAPSHOT_START=tear|carabiner` sets the gesture for a whole run.
    static var envOverride: StartGesture? {
        ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_START"].flatMap(StartGesture.init(rawValue:))
    }
}
