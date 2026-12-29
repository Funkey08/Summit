import Foundation
import Observation
import SummitBlocking
import SummitCore
import SummitScene

/// The app's sections. Expedition and Atlas are the two planning menus.
enum AppTab: String, CaseIterable, Identifiable, Hashable {
    case expedition, atlas, sketch, logbook, rules, settings
    var id: String { rawValue }

    var title: String {
        switch self {
        case .expedition: "Climb"
        case .atlas: "Map"
        case .sketch: "Sketch"
        case .logbook: "Logbook"
        case .rules: "Rules"
        case .settings: "Settings"
        }
    }

    /// Whether the section is drawn on a scene (light top bar) or on paper.
    var onScene: Bool { self == .expedition }
    /// Whether the section lies on the kraft desk (logbook, sketchbook) rather than the map sheet.
    var onDesk: Bool { self == .logbook || self == .sketch }
}

/// Side effects of a climb (timers, app and website blocking). The real one is
/// ``ClimbController``; snapshots use none, so they never touch the system.
@MainActor
protocol ClimbEffects: AnyObject {
    func climbDidStart(_ session: Session, sites: [String], apps: [String])
    /// The blocklist grew during the climb.
    func blocklistDidGrow(_ session: Session, sites: [String], apps: [String])
    /// The climb summited or the user turned back: every block must end now.
    func climbDidEnd(_ session: Session)
}

/// What the permit is being issued for: a catalog peak or a sketched mountain,
/// in the chosen look (set-off time and season).
struct PendingClimb: Equatable {
    var mountain: Mountain
    var minutes: Int
    var look: SceneLook = .real
}

/// The app's state: library, plan, session, logbook, rules and settings.
/// Views read it; ``ClimbController`` performs the climb's side effects.
@MainActor
@Observable
final class AppModel {
    let library: MountainLibrary?
    let loadError: String?
    let entries: [CatalogEntry]

    private(set) var state: StoredState
    @ObservationIgnored private let store: StateStore
    @ObservationIgnored weak var effects: ClimbEffects?
    @ObservationIgnored private var mountainCache: [String: Mountain] = [:]

    var tab: AppTab
    /// The direction of the last tab change (for the slide).
    var tabForward = true
    /// The permit being torn, if open.
    var pending: PendingClimb?
    /// The current time, ticked once a second during a climb.
    var now = Date()
    /// The peak inspected on the Atlas (may be outside the chosen time).
    var atlasFocus: String?
    /// The peak shown large in the poster view (opened from the Atlas route panel), if any.
    var poster: String?
    /// Whether the Expedition's plan rail is slid out (UI only; never stored).
    var planRailOpen = false
    /// The mountain being sketched.
    var sketch: CustomMountainParams
    /// The season chosen on the Sketch page (nil = any season). Surprise me keeps to it.
    var sketchSeasonChoice: Season?
    /// The season Surprise me drew while the choice is "any".
    var sketchDrawnSeason: Season?
    /// Website helper status, refreshed when Rules or Settings appear.
    var webStatus: WebBlockerStatus = .notInstalled
    var helperMessage: String?
    /// Installs the website helper (set by ``ClimbController``; nil in snapshots).
    @ObservationIgnored var installHelper: (() -> Void)?
    @ObservationIgnored var refreshHelper: (() -> Void)?
    /// Whether the app can install the helper (its binary is bundled).
    var helperBundled = false

    init(store: StateStore, dataDirectory: URL?) {
        self.store = store
        var loaded = store.load()
        var lib: MountainLibrary?
        var err: String?
        if let dir = dataDirectory {
            do { lib = try MountainLibrary(directory: dir) } catch { err = "Could not read the mountain data: \(error.localizedDescription)" }
        } else {
            err = "The mountain data is missing from the app bundle."
        }
        library = lib
        loadError = err
        entries = lib?.entries ?? []
        loaded.blocklist = Blocklist.migrate(loaded.blocklist, version: loaded.blocklistVersion)
        loaded.blocklistVersion = Blocklist.version
        if loaded.appBlocklist == nil { loaded.appBlocklist = AppGroups.defaultBundleIDs }
        if loaded.plan == nil || lib?.entry(id: loaded.plan!.peakID) == nil {
            let first = lib.map { Durations.peaks($0.entries, for: 45) }?.first
            let fuji = lib?.entry(id: "fuji")
            loaded.plan = StoredPlan(minutes: 45, peakID: (fuji ?? first)?.id ?? "", task: "")
        }
        state = loaded
        FontPairing.current = FontPairing.envOverride ?? loaded.settings.fontPairing
        tab = loaded.settings.menu == .atlas ? .atlas : .expedition
        sketch = Procedural.defaultParams()
    }

    private func save() { store.save(state) }

    // MARK: Catalog

    func entry(_ id: String) -> CatalogEntry? { entries.first { $0.id == id } }

    /// The full mountain for a catalog id (cached).
    func mountain(_ id: String) -> Mountain? {
        if let m = mountainCache[id] { return m }
        guard let m = try? library?.mountainWithLandscape(id: id) else { return nil }
        mountainCache[id] = m
        return m
    }

    /// Peaks of one session length, shortest climb first.
    func peaks(for minutes: Int) -> [CatalogEntry] { Durations.peaks(entries, for: minutes) }

    // MARK: Plan

    var plan: StoredPlan { state.plan ?? StoredPlan(minutes: 45, peakID: "", task: "") }
    var planEntry: CatalogEntry? { entry(plan.peakID) }
    var planMountain: Mountain? { mountain(plan.peakID) }

    var task: String {
        get { plan.task }
        set {
            state.plan?.task = String(newValue.prefix(140))
            save()
        }
    }

    /// The chosen set-off time and season (the route's real ones by default).
    var look: SceneLook {
        get { plan.look ?? .real }
        set {
            state.plan?.look = newValue.isReal ? nil : newValue
            save()
        }
    }

    /// Chooses a session length; keeps the peak if it fits, else picks the first that does.
    func selectDuration(_ minutes: Int) {
        guard var p = state.plan, p.minutes != minutes else { return }
        p.minutes = minutes
        if entry(p.peakID)?.minutes != minutes, let first = peaks(for: minutes).first { p.peakID = first.id }
        state.plan = p
        if let f = atlasFocus, entry(f)?.minutes != minutes { atlasFocus = nil }
        save()
    }

    /// Chooses a peak of the current length. A peak of another length is only
    /// inspected (on the Atlas): clicking a peak never switches the time.
    func selectPeak(_ id: String) {
        guard let e = entry(id) else { return }
        if e.minutes == plan.minutes {
            state.plan?.peakID = id
            save()
        }
    }

    // MARK: Tabs

    func show(_ t: AppTab) {
        guard t != tab else { return }
        poster = nil
        let all = AppTab.allCases
        tabForward = (all.firstIndex(of: t) ?? 0) > (all.firstIndex(of: tab) ?? 0)
        tab = t
    }

    var menu: MenuStyle {
        get { state.settings.menu }
        set { state.settings.menu = newValue; save() }
    }

    /// Title + handwriting faces. Views that use them redraw via `.id(model.fontPairing)` in
    /// the sections view; the env override (snapshots) wins over the stored choice.
    var fontPairing: FontPairing {
        get { FontPairing.envOverride ?? state.settings.fontPairing }
        set { state.settings.fontPairing = newValue; FontPairing.current = newValue; save() }
    }

    /// The Expedition's layout (Settings > Layout); the snapshot env override wins.
    var expeditionLayout: ExpeditionLayout {
        get { ExpeditionLayout.envOverride ?? state.settings.expeditionLayout }
        set { state.settings.expeditionLayout = newValue; save() }
    }

    /// How a climb begins on the permit (Settings > Start a climb by); a snapshot hook, then the
    /// snapshot env override, win over the stored choice.
    var startGesture: StartGesture {
        get { snapshotStartGesture ?? StartGesture.envOverride ?? state.settings.startGesture }
        set { state.settings.startGesture = newValue; save() }
    }

    var settings: StoredSettings {
        get { state.settings }
        set { state.settings = newValue; save() }
    }

    // MARK: Permit and climb

    /// Opens the permit for the planned peak.
    func openPermitForPlan() {
        guard session == nil, let m = planMountain else { return }
        pending = PendingClimb(mountain: m, minutes: m.minutes, look: look)
    }

    /// Opens the permit for the mountain being sketched (lasts exactly its minutes).
    func openPermitForSketch() {
        guard session == nil else { return }
        let m = Procedural.generateMountain(sketch)
        pending = PendingClimb(mountain: m, minutes: Int(sketch.minutes.rounded()), look: SceneLook(season: sketchSeason))
    }

    func cancelPermit() { pending = nil }

    var session: Session? { state.session }

    /// The full mountain of the running climb.
    var climbMountain: Mountain? {
        guard let s = state.session else { return nil }
        return resolve(s.mountain)
    }

    /// The look of the running climb (its in-game clock is shifted by the chosen set-off time).
    var climbLook: SceneLook { state.sessionLook ?? .real }

    /// The look a finished climb was made in.
    func look(of entry: LogEntry) -> SceneLook { state.logLooks[entry.id] ?? .real }

    /// The in-game hour of the running climb at a progress, in its look.
    func climbHour(_ m: Mountain, at p: Double) -> Double { climbLook.hour(m, at: p) }

    func resolve(_ snap: MountainSnapshot) -> Mountain? {
        if snap.custom, let p = snap.params { return Procedural.generateMountain(p) }
        return mountain(snap.id)
    }

    /// "Ready to go": starts the climb on the pending permit.
    @discardableResult
    func startClimb(at date: Date = Date()) -> Bool {
        guard state.session == nil, let p = pending else { return false }
        let ms = date.timeIntervalSince1970 * 1000
        guard let s = Session.start(mountain: MountainSnapshot(p.mountain), minutes: Double(p.minutes),
                                    task: plan.task, now: ms) else { return false }
        state.session = s
        state.sessionLook = p.look.isReal ? nil : p.look
        state.celebrate = nil
        pending = nil
        now = date
        save()
        effects?.climbDidStart(s, sites: blocklist, apps: appBlocklist)
        return true
    }

    func progress(at date: Date? = nil) -> Double {
        guard let s = state.session else { return 0 }
        return s.progress(at: (date ?? now).timeIntervalSince1970 * 1000)
    }

    /// Ends the climb at the summit if its time is up.
    func finishIfDue() {
        guard let s = state.session, s.isDue(at: now.timeIntervalSince1970 * 1000) else { return }
        end(status: .summited, at: s.endsAt)
    }

    /// Turns back early: the log records the height reached and the in-game time.
    func turnBack() {
        guard let s = state.session else { return }
        let t = min(now.timeIntervalSince1970 * 1000, s.endsAt)
        let p = s.progress(at: t)
        let m = resolve(s.mountain)
        let reached = m?.trail.position(at: p)?.elevation
        let clock = m.map { SummitFormat.clock(climbHour($0, at: p)) }
        end(status: .turnedBack, at: t, reached: reached, gameTime: clock)
    }

    private func end(status: ClimbStatus, at t: Double, reached: Double? = nil, gameTime: String? = nil) {
        guard let s = state.session else { return }
        let m = resolve(s.mountain)
        lastClimbed = m
        // A shifted clock reaches the top at its own time.
        var time = gameTime
        if time == nil, status == .summited, let m, climbLook.timeOfDay != .real { time = SummitFormat.clock(climbHour(m, at: 1)) }
        let e = Logbook.makeEntry(session: s, now: t, status: status, reachedElevation: reached, gameTime: time)
        state.logbook.insert(e, at: 0)
        if let look = state.sessionLook { state.logLooks[e.id] = look }
        state.sessionLook = nil
        state.session = nil
        state.celebrate = status == .summited ? e.id : nil
        save()
        effects?.climbDidEnd(s)
    }

    /// The finished climb to celebrate (summit screen), if any.
    var celebrated: LogEntry? {
        guard let id = state.celebrate else { return nil }
        return state.logbook.first { $0.id == id }
    }

    func dismissSummit(goTo t: AppTab? = nil) {
        state.celebrate = nil
        save()
        if let t { show(t) }
    }

    var logbook: [LogEntry] { state.logbook }

    /// Removes one entry (and with it its stamp and its share of the totals).
    func removeLogEntry(id: String) {
        guard state.logbook.contains(where: { $0.id == id }) else { return }
        state.logbook.removeAll { $0.id == id }
        state.logLooks[id] = nil
        if state.celebrate == id { state.celebrate = nil }
        save()
    }

    /// The mountain of the climb that just ended (sketched mountains are not in the catalog).
    var lastClimbed: Mountain?

    // MARK: Rules (grow-only during a climb)

    var blocklist: [String] { state.blocklist ?? Blocklist.defaultList }
    var appBlocklist: [String] { state.appBlocklist ?? AppGroups.defaultBundleIDs }

    /// The lists as they were when the climb started (or last grew): these can't be removed now.
    var isClimbing: Bool { state.session != nil }

    func isSiteBlocked(_ domain: String) -> Bool { blocklist.contains(domain) }
    func isAppBlocked(_ id: String) -> Bool { appBlocklist.contains(id) }

    /// Whether a rule can be switched off now (never during a climb).
    func canRemove(site domain: String) -> Bool { !(isClimbing && isSiteBlocked(domain)) }
    func canRemove(app id: String) -> Bool { !(isClimbing && isAppBlocked(id)) }

    func setSite(_ domain: String, blocked: Bool) { setSites([domain], blocked: blocked) }

    func setSites(_ domains: [String], blocked: Bool) {
        var list = blocklist
        if blocked {
            for d in domains where !list.contains(d) { list.append(d) }
        } else {
            guard !isClimbing else { return }
            list.removeAll { domains.contains($0) }
        }
        applySites(list)
    }

    /// Adds a typed site ("https://www.chess.com/play" -> "chess.com"). Returns an error message when invalid.
    func addSite(_ input: String) -> String? {
        guard let d = Blocklist.normalizeDomain(input) else { return "That doesn't look like a website address." }
        if blocklist.contains(d) { return "\(d) is already on the list." }
        applySites(blocklist + [d])
        return nil
    }

    private func applySites(_ proposed: [String]) {
        let next = isClimbing ? Blocklist.mergeDuringClimb(current: blocklist, proposed: proposed) : proposed
        let grew = next.contains { !blocklist.contains($0) }
        state.blocklist = next
        state.blocklistVersion = Blocklist.version
        save()
        if grew, let s = state.session { effects?.blocklistDidGrow(s, sites: next, apps: appBlocklist) }
    }

    func setApps(_ ids: [String], blocked: Bool) {
        var list = appBlocklist
        if blocked {
            for id in ids where !list.contains(id) { list.append(id) }
        } else {
            guard !isClimbing else { return }
            list.removeAll { ids.contains($0) }
        }
        let grew = list.contains { !appBlocklist.contains($0) }
        state.appBlocklist = list
        save()
        if grew, let s = state.session { effects?.blocklistDidGrow(s, sites: blocklist, apps: list) }
    }

    /// The user's own sites: those not in any curated group.
    var ownSites: [String] {
        let curated = Set(Blocklist.siteGroups.flatMap { $0.sites.map(\.domain) })
        return blocklist.filter { !curated.contains($0) }
    }

    // MARK: Sketch

    /// The season the sketch is drawn in (chosen, or drawn by Surprise me; nil = its usual summer).
    var sketchSeason: Season? { sketchSeasonChoice ?? sketchDrawnSeason }

    /// Chooses the sketch season (nil = any): the preview follows at once and
    /// Surprise me keeps to it.
    func chooseSketchSeason(_ s: Season?) {
        sketchSeasonChoice = s
        sketchDrawnSeason = nil
    }

    /// "Surprise me": a random mountain. With a season chosen, only landscapes
    /// that suit it are drawn; with any season, a fitting season is drawn too.
    func surpriseSketch() {
        var p = Procedural.randomParams(seed: Double(UInt32.random(in: 1...999_999)), minutes: sketch.minutes)
        if let want = sketchSeasonChoice {
            for _ in 0..<60 where !SeasonRule.suits(biome: p.biome, want) {
                p = Procedural.randomParams(seed: Double(UInt32.random(in: 1...999_999)), minutes: sketch.minutes)
            }
        } else {
            sketchDrawnSeason = Season.allCases.filter { SeasonRule.suits(biome: p.biome, $0) }.randomElement()
        }
        sketch = p
    }

    /// Opens a saved sketch, with the season it was saved in.
    func openSketch(_ m: Mountain) {
        guard let p = m.params else { return }
        sketch = p
        sketchSeasonChoice = state.sketchSeasons[m.id]
        sketchDrawnSeason = nil
    }

    func redrawRidges() {
        sketch.seed = Double(UInt32.random(in: 1...999_999))
    }

    func saveSketch() {
        var m = Procedural.generateMountain(sketch)
        m.id = "custom-\(Int(sketch.seed))"
        state.customMountains.removeAll { $0.id == m.id }
        state.customMountains.insert(m, at: 0)
        state.sketchSeasons[m.id] = sketchSeason
        if state.customMountains.count > 50 { state.customMountains.removeLast(state.customMountains.count - 50) }
        save()
    }

    var savedSketches: [Mountain] { state.customMountains }

    // MARK: Snapshot and preview support

    /// Snapshot-only: show the permit already torn, and the credits revealed.
    @ObservationIgnored var snapshotPermitTorn = false
    /// Snapshot only: which printed menu of the Expedition poster starts open ("peak", "length", "time", "season").
    @ObservationIgnored var snapshotExpeditionMenu: String?
    /// Snapshot mode only: show the permit's tag this far torn (0...1).
    @ObservationIgnored var snapshotPermitTear: Double?
    /// Snapshot only: the start gesture for this screen (overrides the setting).
    @ObservationIgnored var snapshotStartGesture: StartGesture?
    /// Snapshot only: the carabiner drawn this far along its way to the sling, gate opening (0...1).
    @ObservationIgnored var snapshotClip: Double?
    /// Snapshot only: the carabiner already clipped (the permit issued).
    @ObservationIgnored var snapshotClipped = false
    /// Snapshot only (motion GIF frames): the carabiner on the sling, its gate this far through the settle (0...1).
    @ObservationIgnored var snapshotClipSettle: Double?
    /// Snapshot hook: the logbook opens in edit mode.
    @ObservationIgnored var snapshotLogbookEditing = false
    @ObservationIgnored var snapshotCreditsShown = false
    /// Snapshot hook: the Expedition's plan ticket starts open.
    @ObservationIgnored var snapshotTicketOpen = false
    /// Snapshot hook: the Atlas route panel's card drawn hovered (lifted, slip in accent).
    @ObservationIgnored var snapshotCardHover = false
    /// Snapshot only (motion GIF frames): the Atlas climb sheet drawn this far up (0...1).
    @ObservationIgnored var snapshotSheetRise: Double?
    /// Snapshot hook: the Atlas climb sheet opens with keyboard focus on this control ("begin",
    /// "putaway", "close"), so the focus states can be captured.
    @ObservationIgnored var snapshotSheetFocus: String?
    /// How far the Atlas climb sheet has replaced the Atlas's own panel, scale, names and top bar
    /// (0 closed, 1 open; the snapshot motion frames follow the sheet's rise).
    var atlasSheetStepOut: Double { poster == nil ? 0 : (snapshotSheetRise ?? 1) }

    /// Replaces the stored state (snapshots and previews only; never saved to disk by the memory store).
    func overwriteForSnapshot(_ edit: (inout StoredState) -> Void) {
        edit(&state)
    }
}
