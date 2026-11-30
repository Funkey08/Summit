import Foundation
import SummitBlocking
import SummitCore

/// Which planning menu opens first.
enum MenuStyle: String, Codable, CaseIterable, Identifiable, Sendable {
    case expedition, atlas
    var id: String { rawValue }
    var label: String { self == .expedition ? "Expedition" : "Atlas" }
}

/// Settings, stored under `settings` with the extension's own key
/// (`openTabOnSummit`) plus the app's additions.
struct StoredSettings: Codable, Equatable, Sendable {
    /// Show the summit screen (and bring Summit forward) when a climb ends.
    var openTabOnSummit: Bool = true
    var menu: MenuStyle = .expedition
    /// Play the short end-of-climb sound.
    var summitSound: Bool = true

    init() {}

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        openTabOnSummit = try c.decodeIfPresent(Bool.self, forKey: .openTabOnSummit) ?? true
        menu = try c.decodeIfPresent(MenuStyle.self, forKey: .menu) ?? .expedition
        summitSound = try c.decodeIfPresent(Bool.self, forKey: .summitSound) ?? true
    }
}

/// The plan being written (task, time, peak); kept between launches.
struct StoredPlan: Codable, Equatable, Sendable {
    var minutes: Int
    var peakID: String
    var task: String
}

/// Everything Summit keeps, in the JSON shapes the extension uses in
/// `browser.storage.local` (`session`, `logbook`, `blocklist`,
/// `blocklistVersion`, `settings`, `customMountains`, `celebrate`), so the
/// extension can share it later. `appBlocklist` and `plan` are app-only.
struct StoredState: Codable, Equatable, Sendable {
    var session: Session?
    var logbook: [LogEntry] = []
    var blocklist: [String]?
    var blocklistVersion: Int?
    var settings = StoredSettings()
    var customMountains: [Mountain] = []
    var celebrate: String?
    var appBlocklist: [String]?
    var plan: StoredPlan?

    init() {}

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        session = try c.decodeIfPresent(Session.self, forKey: .session)
        logbook = try c.decodeIfPresent([LogEntry].self, forKey: .logbook) ?? []
        blocklist = try c.decodeIfPresent([String].self, forKey: .blocklist)
        blocklistVersion = try c.decodeIfPresent(Int.self, forKey: .blocklistVersion)
        settings = try c.decodeIfPresent(StoredSettings.self, forKey: .settings) ?? StoredSettings()
        customMountains = (try? c.decodeIfPresent([Mountain].self, forKey: .customMountains)) ?? []
        celebrate = try c.decodeIfPresent(String.self, forKey: .celebrate)
        appBlocklist = try c.decodeIfPresent([String].self, forKey: .appBlocklist)
        plan = try c.decodeIfPresent(StoredPlan.self, forKey: .plan)
    }
}

/// Reads and writes `~/Library/Application Support/Summit/state.json`.
struct StateStore {
    let url: URL?

    static func standard() -> StateStore {
        let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
        return StateStore(url: base?.appendingPathComponent("Summit", isDirectory: true).appendingPathComponent("state.json"))
    }

    /// A store that never touches disk (snapshots, previews).
    static let memory = StateStore(url: nil)

    func load() -> StoredState {
        guard let url, let data = try? Data(contentsOf: url) else { return StoredState() }
        return (try? JSONDecoder().decode(StoredState.self, from: data)) ?? StoredState()
    }

    func save(_ state: StoredState) {
        guard let url else { return }
        do {
            try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            let enc = JSONEncoder()
            enc.outputFormatting = [.prettyPrinted, .sortedKeys]
            try enc.encode(state).write(to: url, options: .atomic)
        } catch {
            NSLog("Summit: could not save state: \(error.localizedDescription)")
        }
    }
}
