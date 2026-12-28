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

/// How scenes are drawn (Settings > Look). Stored as `sceneStyle` in `settings` (a string).
/// Colour Block and Pixel are built in; every other look is a folder of pre-rendered images
/// (`assets/looks/<id>/look.json`, docs/looks-format.md), so a new look needs no code.
/// A peak without art in the chosen look (or an unknown stored look) draws in Colour Block.
nonisolated struct SceneStyle: RawRepresentable, Codable, Hashable, Identifiable, Sendable {
    var rawValue: String
    init(rawValue: String) { self.rawValue = rawValue }

    /// The flat colour-block poster look (SummitPosterTheme), the default.
    static let colourBlock = SceneStyle(rawValue: "colour-block")
    /// Pixel art from pre-rendered layers (assets/pixel/<peak>/) where a peak has them.
    static let pixel = SceneStyle(rawValue: "pixel")

    var id: String { rawValue }
    @MainActor var label: String {
        switch self {
        case .colourBlock: "Colour Block"
        case .pixel: "Pixel"
        default: ImageLooks.manifest(rawValue)?.name ?? rawValue.capitalized
        }
    }

    /// Colour Block, Pixel, then the bundled image looks in manifest order (hidden ones left out).
    @MainActor static var allCases: [SceneStyle] {
        [.colourBlock, .pixel] + ImageLooks.manifests.filter { $0.hidden != true }.map { SceneStyle(rawValue: $0.id) }
    }
}

/// Settings, stored under `settings` with the extension's own key
/// (`openTabOnSummit`) plus the app's additions.
struct StoredSettings: Codable, Equatable, Sendable {
    /// Show the summit screen (and bring Summit forward) when a climb ends.
    var openTabOnSummit: Bool = true
    var menu: MenuStyle = .expedition
    /// Play the short end-of-climb sound.
    var summitSound: Bool = true
    /// Title + handwriting faces (`FontPairing` raw value; classic by default).
    var fontPairing: FontPairing = .classic
    /// The Expedition's layout (ticket by default; old state files without the key give ticket).
    var expeditionLayout: ExpeditionLayout = .ticket
    /// Scene look; an optional key, so files written before it decode as Colour Block.
    var sceneStyle: SceneStyle = .colourBlock
    /// How a climb begins on the permit; an optional key, so older files decode as the carabiner.
    var startGesture: StartGesture = .carabiner

    init() {}

    init(from decoder: any Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        openTabOnSummit = try c.decodeIfPresent(Bool.self, forKey: .openTabOnSummit) ?? true
        menu = try c.decodeIfPresent(MenuStyle.self, forKey: .menu) ?? .expedition
        summitSound = try c.decodeIfPresent(Bool.self, forKey: .summitSound) ?? true
        fontPairing = (try? c.decodeIfPresent(FontPairing.self, forKey: .fontPairing)) ?? .classic
        expeditionLayout = (try? c.decodeIfPresent(ExpeditionLayout.self, forKey: .expeditionLayout)) ?? .ticket
        sceneStyle = (try? c.decodeIfPresent(SceneStyle.self, forKey: .sceneStyle)) ?? .colourBlock
        startGesture = (try? c.decodeIfPresent(StartGesture.self, forKey: .startGesture)) ?? .carabiner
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
        // Lenient: a field that fails to decode is dropped on its own, so one bad
        // value never resets the whole file (and a later save never wipes the logbook).
        session = (try? c.decodeIfPresent(Session.self, forKey: .session)) ?? nil
        logbook = (try? c.decodeIfPresent([Lenient<LogEntry>].self, forKey: .logbook))?.compactMap(\.value) ?? []
        blocklist = (try? c.decodeIfPresent([String].self, forKey: .blocklist)) ?? nil
        blocklistVersion = (try? c.decodeIfPresent(Int.self, forKey: .blocklistVersion)) ?? nil
        settings = ((try? c.decodeIfPresent(StoredSettings.self, forKey: .settings)) ?? nil) ?? StoredSettings()
        customMountains = (try? c.decodeIfPresent([Mountain].self, forKey: .customMountains)) ?? []
        celebrate = (try? c.decodeIfPresent(String.self, forKey: .celebrate)) ?? nil
        appBlocklist = (try? c.decodeIfPresent([String].self, forKey: .appBlocklist)) ?? nil
        plan = (try? c.decodeIfPresent(StoredPlan.self, forKey: .plan)) ?? nil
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
        do {
            return try JSONDecoder().decode(StoredState.self, from: data)
        } catch {
            // Unreadable as a whole (not JSON at all): keep a copy before the
            // next save replaces it, so nothing is lost for good.
            let stamp = ISO8601DateFormatter().string(from: Date()).replacingOccurrences(of: ":", with: "-")
            let copy = url.deletingLastPathComponent().appendingPathComponent("state.corrupt-\(stamp).json")
            try? FileManager.default.copyItem(at: url, to: copy)
            NSLog("Summit: state.json could not be read (\(error.localizedDescription)); kept a copy at \(copy.path)")
            return StoredState()
        }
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

/// Decodes one element of an array, or nil when that element is malformed.
private struct Lenient<T: Decodable>: Decodable {
    let value: T?
    init(from decoder: any Decoder) throws { value = try? T(from: decoder) }
}
