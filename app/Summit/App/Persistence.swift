import Foundation
import SummitBlocking
import SummitCore
import SummitScene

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

/// The plan being written (task, time, peak, and the chosen set-off time and
/// season); kept between launches.
struct StoredPlan: Codable, Equatable, Sendable {
    var minutes: Int
    var peakID: String
    var task: String
    /// Set-off time and season for the climb (nil = the route's real timing and season).
    var look: SceneLook? = nil
}

/// Everything Summit keeps, in the JSON shapes the extension uses in
/// `browser.storage.local` (`session`, `logbook`, `blocklist`,
/// `blocklistVersion`, `settings`, `customMountains`, `celebrate`), so the
/// extension can share it later. `appBlocklist` and `plan` are app-only.
///
/// A chosen look (set-off time, season) rides inside the objects it belongs to
/// as two extra optional keys, `timeOfDay` and `season`: on the running
/// `session`, on each `logbook` entry and on each saved sketch in
/// `customMountains`. Readers that don't know them ignore them.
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
    /// The look of the running climb (stored on `session`).
    var sessionLook: SceneLook?
    /// Looks of finished climbs by log entry id (stored on each entry).
    var logLooks: [String: SceneLook] = [:]
    /// Seasons of saved sketches by mountain id (stored on each sketch).
    var sketchSeasons: [String: Season] = [:]

    init() {}

    private enum CodingKeys: String, CodingKey {
        case session, logbook, blocklist, blocklistVersion, settings, customMountains, celebrate, appBlocklist, plan
    }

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
        // The extra look keys, read back from the same objects.
        if session != nil, let f = try? c.decodeIfPresent(LookFields.self, forKey: .session), !f.look.isReal {
            sessionLook = f.look
        }
        for f in (try? c.decodeIfPresent([LookFields].self, forKey: .logbook)) ?? [] {
            if let id = f.id, !f.look.isReal { logLooks[id] = f.look }
        }
        if !customMountains.isEmpty {
            for f in (try? c.decodeIfPresent([LookFields].self, forKey: .customMountains)) ?? [] {
                if let id = f.id, let season = f.look.season { sketchSeasons[id] = season }
            }
        }
    }

    func encode(to encoder: any Encoder) throws {
        var c = encoder.container(keyedBy: CodingKeys.self)
        try c.encodeIfPresent(session.map { WithLook(base: $0, look: sessionLook) }, forKey: .session)
        try c.encode(logbook.map { WithLook(base: $0, look: logLooks[$0.id]) }, forKey: .logbook)
        try c.encodeIfPresent(blocklist, forKey: .blocklist)
        try c.encodeIfPresent(blocklistVersion, forKey: .blocklistVersion)
        try c.encode(settings, forKey: .settings)
        try c.encode(customMountains.map { m in WithLook(base: m, look: sketchSeasons[m.id].map { SceneLook(season: $0) }) },
                     forKey: .customMountains)
        try c.encodeIfPresent(celebrate, forKey: .celebrate)
        try c.encodeIfPresent(appBlocklist, forKey: .appBlocklist)
        try c.encodeIfPresent(plan, forKey: .plan)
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
