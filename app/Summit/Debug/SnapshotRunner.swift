#if DEBUG
import AppKit
import SummitCore
import SummitScene
import SwiftUI

/// `Summit --snapshot <dir>`: renders every screen at 1280x820 into PNGs and
/// quits. Uses an in-memory model with sample data and no climb effects, so it
/// never blocks apps, writes state or shows a window on screen.
@MainActor
enum SnapshotRunner {
    /// 1280x820, or SUMMIT_SNAPSHOT_SIZE=WxH (e.g. 1100x720, the window's minimum).
    static let size: CGSize = {
        if let s = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_SIZE"]?.split(separator: "x"),
           s.count == 2, let w = Double(s[0]), let h = Double(s[1]) { return CGSize(width: w, height: h) }
        return CGSize(width: 1280, height: 820)
    }()

    static func run(outputDirectory: URL) {
        let app = NSApplication.shared
        app.setActivationPolicy(.prohibited)
        try? FileManager.default.createDirectory(at: outputDirectory, withIntermediateDirectories: true)
        Task { @MainActor in
            await renderAll(to: outputDirectory)
            exit(0)
        }
        app.run()
    }

    private static func freshModel() -> AppModel {
        let m = AppModel(store: .memory, dataDirectory: AppResources.dataDirectory)
        m.overwriteForSnapshot { s in
            // SUMMIT_SNAPSHOT_PEAK=<id> plans (and climbs) another catalog peak instead of Fuji.
            let peak = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_PEAK"] ?? "fuji"
            s.plan = StoredPlan(minutes: 45, peakID: peak, task: "Finish the STAT139 problem set")
        }
        let (log, looks) = sampleLog(m)
        m.overwriteForSnapshot { s in
            s.logbook = log
            s.logLooks = looks
        }
        m.helperBundled = true
        // SUMMIT_SNAPSHOT_LOOK=pixel renders every shot with Settings > Look = Pixel (the plan peak is Fuji).
        // Any other look id (terrain, golden-age or goldenage, silhouette, a manifest id) works the same way.
        if var look = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_LOOK"], !look.isEmpty {
            if look == "colourblock" { look = SceneStyle.colourBlock.rawValue }
            if look == "goldenage" { look = "golden-age" }
            if look != SceneStyle.colourBlock.rawValue {
                m.overwriteForSnapshot { s in s.settings.sceneStyle = SceneStyle(rawValue: look) }
            }
        }
        return m
    }

    private static func sampleLog(_ m: AppModel) -> ([LogEntry], [String: SceneLook]) {
        let day = 86_400_000.0
        let now = Date().timeIntervalSince1970 * 1000
        let rows: [(String, Int, String?, Bool)] = [
            ("matterhorn", 1, "Chapter 3 reading notes", true),
            ("table-mountain", 2, "Inbox to zero", true),
            ("kilimanjaro", 3, "Draft the grant proposal", true),
            ("half-dome", 4, "Slides for Thursday", false),
            ("fuji", 6, "Problem set 4", true),
            ("ben-nevis", 8, nil, true),
            ("everest", 11, "Thesis chapter 2", true),
        ]
        var out: [LogEntry] = []
        var looks: [String: SceneLook] = [:]
        for (id, ago, task, ok) in rows {
            guard let mt = m.mountain(id) else { continue }
            let start = now - Double(ago) * day
            guard let s = Session.start(mountain: MountainSnapshot(mt), minutes: Double(mt.minutes), task: task, now: start) else { continue }
            if ok, id == "fuji" {
                // One climb made at dawn in autumn: the logbook notes the look and the shifted summit time.
                let look = SceneLook(timeOfDay: .dawn, season: .autumn)
                let e = Logbook.makeEntry(session: s, now: s.endsAt, status: .summited,
                                          gameTime: SummitFormat.clock(look.hour(mt, at: 1)))
                out.append(e)
                looks[e.id] = look
            } else if ok {
                out.append(Logbook.makeEntry(session: s, now: s.endsAt, status: .summited))
            } else {
                let p = 0.55
                out.append(Logbook.makeEntry(session: s, now: start + (s.endsAt - start) * p, status: .turnedBack,
                                             reachedElevation: mt.trail.position(at: p)?.elevation,
                                             gameTime: SummitFormat.clock(mt.trail.hour(at: p))))
            }
        }
        return (out, looks)
    }

    private static func renderAll(to dir: URL) async {
        var shots: [(String, (AppModel) -> Void)] = [
            ("01-expedition", { m in m.tab = .expedition }),
            ("02-expedition-90min", { m in m.selectDuration(90) }),
            // The poster with its plan ticket open (every setting shown), at night and on a day look.
            ("01c-expedition-ticket-open", { m in m.snapshotTicketOpen = true }),
            ("01d-expedition-ticket-open-day", { m in
                m.snapshotTicketOpen = true
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
            }),
            ("01g-plan-sheet-blank", { m in
                // The form with no task written yet (its prompt on the line), at evening.
                m.snapshotTicketOpen = true
                m.task = ""
                m.look = SceneLook(timeOfDay: .evening, season: nil)
            }),
            ("01gd-plan-sheet-blank-day", { m in
                // The blank form by day (the morning page compares the day scenes).
                m.snapshotTicketOpen = true
                m.task = ""
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
            }),
            ("01h-plan-sheet-long", { m in
                // The form with a long peak name and task on a peak without seasons (no season
                // row): the first such peak of any duration, by day.
                m.snapshotTicketOpen = true
                m.task = "Draft the full methods section of the CARE paper and send it to both reviewers"
                outer: for d in Durations.all {
                    for e in m.peaks(for: d) {
                        if let mt = m.mountain(e.id), !SeasonRule.applies(to: mt), mt.name.count >= 12 {
                            m.selectDuration(d)
                            m.selectPeak(e.id)
                            break outer
                        }
                    }
                }
                m.look = SceneLook(timeOfDay: .morning, season: nil)
            }),
            ("01e-expedition-day", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
            }),
            ("01f-expedition-long-name", { m in m.selectPeak("villarrica") }),
            ("03-atlas", { m in m.tab = .atlas }),
            // The closed card shows the same morning plan as its hovered/open captures (the base left the
            // look on the real clock, which the frozen snapshot clock puts at night in Zermatt).
            ("04-atlas-peak-selected", { m in
                m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning)
            }),
            // The Atlas card hovered and opened as the climb sheet, day (morning) and night scene.
            ("04h-atlas-card-hover", { m in
                m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning); m.snapshotCardHover = true
            }),
            ("04hn-atlas-card-hover-night", { m in
                m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .night); m.snapshotCardHover = true
            }),
            ("04o-atlas-card-open", { m in
                m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning); m.poster = "matterhorn"
            }),
            ("04on-atlas-card-open-night", { m in
                m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .night); m.poster = "matterhorn"
            }),
            // The climb sheet with keyboard focus on Begin (its printed focus ring), day and night.
            ("04of-atlas-card-open-focus", { m in
                m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning); m.snapshotSheetFocus = "begin"; m.poster = "matterhorn"
            }),
            ("04ofn-atlas-card-open-focus-night", { m in
                m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .night); m.snapshotSheetFocus = "begin"; m.poster = "matterhorn"
            }),
            ("05-atlas-other-time", { m in m.tab = .atlas; m.atlasFocus = "kilimanjaro" }),
            // The torn-tag start (Settings > Start a climb by: Tearing the tag), unchanged.
            ("06-permit-before-tear", { m in m.snapshotStartGesture = .tear; m.openPermitForPlan() }),
            ("07-permit-after-tear", { m in m.snapshotStartGesture = .tear; m.snapshotPermitTorn = true; m.openPermitForPlan() }),
            ("07b-permit-mid-tear", { m in m.snapshotStartGesture = .tear; m.snapshotPermitTear = 0.55; m.openPermitForPlan() }),
            // The carabiner start (the default): unclipped, gate open near the sling, clipped.
            ("07c-permit-carabiner", { m in m.openPermitForPlan() }),
            ("07d-permit-carabiner-gate-open", { m in m.snapshotClip = 0.86; m.openPermitForPlan() }),
            ("07e-permit-carabiner-clipped", { m in m.snapshotClipped = true; m.openPermitForPlan() }),
            ("07dd-permit-carabiner-gate-open-day", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
                m.snapshotClip = 0.86
                m.openPermitForPlan()
            }),
            ("07f-permit-carabiner-day", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
                m.openPermitForPlan()
            }),
            // Clipped and issued over a day scene (the stamp and sling on the paper form by day).
            ("07g-permit-carabiner-clipped-day", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
                m.snapshotClipped = true
                m.openPermitForPlan()
            }),
            ("13b-settings-start-tear", { m in m.tab = .settings; m.overwriteForSnapshot { s in s.settings.startGesture = .tear } }),
            ("08-climb-p040", { m in
                m.openPermitForPlan()
                if let mt = m.planMountain {
                    m.startClimb(at: Date().addingTimeInterval(-0.4 * Double(mt.minutes) * 60))
                    m.now = Date()
                }
            }),
            // The climb with a long peak name and a long (two-line) task.
            ("08l-climb-long-name", { m in
                m.selectPeak("villarrica")
                m.task = "Draft the full methods section of the CARE paper and send it to both reviewers before the Monday deadline"
                m.openPermitForPlan()
                if let mt = m.planMountain {
                    m.startClimb(at: Date().addingTimeInterval(-0.55 * Double(mt.minutes) * 60))
                    m.now = Date()
                }
            }),
            ("09-summit", { m in
                m.openPermitForPlan()
                if let mt = m.planMountain {
                    m.startClimb(at: Date().addingTimeInterval(-Double(mt.minutes) * 60 - 2))
                    m.now = Date()
                    m.finishIfDue()
                }
            }),
            ("10-sketch", { m in m.tab = .sketch }),
            ("11-logbook", { m in m.tab = .logbook }),
            ("11b-logbook-editing", { m in m.tab = .logbook; m.snapshotLogbookEditing = true }),
            ("12-rules", { m in m.tab = .rules }),
            ("13-settings", { m in m.tab = .settings }),
            ("14-settings-legal", { m in m.tab = .settings; m.snapshotCreditsShown = true }),
            // Set-off time and season on the Expedition (two settings, and a tropical peak without seasons).
            ("16-expedition-look-dawn-autumn", { m in m.look = SceneLook(timeOfDay: .dawn, season: .autumn) }),
            ("17-expedition-look-night-winter", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .night, season: .winter)
            }),
            ("18-expedition-look-evening-tropical", { m in
                m.selectDuration(90)
                m.selectPeak("kilimanjaro")
                m.look = SceneLook(timeOfDay: .evening, season: .winter)
            }),
            // The Atlas with a chosen peak at two different times: the labels must not move.
            ("19-atlas-selected-45", { m in m.tab = .atlas; m.selectPeak("matterhorn") }),
            ("20-atlas-selected-90", { m in m.tab = .atlas; m.selectDuration(90); m.selectPeak("kilimanjaro") }),
            ("21-atlas-poster", { m in
                m.tab = .atlas
                m.look = SceneLook(timeOfDay: .evening, season: .autumn)
                m.poster = "fuji"
            }),
            ("22-sketch-village-winter", { m in
                m.tab = .sketch
                m.saveSketch()
                m.sketch = CustomMountainParams(name: "Hollow Crown", minutes: 45, height: 2650, shape: "ridge", biome: "temperate",
                                                water: true, village: true, summitAt: "sunset", seed: 4242)
                m.chooseSketchSeason(.winter)
            }),
            ("23-sketch-village-autumn", { m in
                m.tab = .sketch
                m.sketch = CustomMountainParams(name: "Larch Horn", minutes: 25, height: 3300, shape: "horn", biome: "alpine",
                                                water: false, village: true, summitAt: "midday", seed: 917)
                m.chooseSketchSeason(.autumn)
            }),
            // A climb set off at dawn in autumn: the in-game clock is shifted, the scene is autumnal.
            ("24-climb-look-dawn-autumn", { m in
                m.look = SceneLook(timeOfDay: .dawn, season: .autumn)
                m.openPermitForPlan()
                if let mt = m.planMountain {
                    m.startClimb(at: Date().addingTimeInterval(-0.3 * Double(mt.minutes) * 60))
                    m.now = Date()
                }
            }),
            ("25-summit-look-dawn-autumn", { m in
                m.look = SceneLook(timeOfDay: .dawn, season: .autumn)
                m.openPermitForPlan()
                if let mt = m.planMountain {
                    m.startClimb(at: Date().addingTimeInterval(-Double(mt.minutes) * 60 - 2))
                    m.now = Date()
                    m.finishIfDue()
                }
            }),
            ("26-permit-look", { m in
                m.look = SceneLook(timeOfDay: .evening, season: .winter)
                m.openPermitForPlan()
            }),
        ]
        // The alternative layouts' own Expedition states (pm names), only when that layout is on.
        switch ExpeditionLayout.envOverride {
        case .drawer: shots += drawerShots
        case .framed: shots += framedShots
        default: break
        }
        // SUMMIT_SNAPSHOT_CLIPGIF=1: only the carabiner clip as motion frames (rest -> sling -> gate settles -> issued).
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_CLIPGIF"] != nil {
            var frames: [(String, (AppModel) -> Void)] = []
            for i in 0...9 {
                let q = 1 - pow(1 - Double(i) / 9, 2)
                frames.append((String(format: "clip-%02d", i), { m in m.snapshotClip = q; m.openPermitForPlan() }))
            }
            for i in 1...6 {
                let s = Double(i) / 6
                frames.append((String(format: "clip-%02d", 9 + i), { m in m.snapshotClipSettle = s; m.openPermitForPlan() }))
            }
            frames.append(("clip-16", { m in m.snapshotClipped = true; m.openPermitForPlan() }))
            shots = frames
        }
        // SUMMIT_SNAPSHOT_SHEETGIF=1: only the Atlas climb sheet sliding up, as motion frames (ease out).
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_SHEETGIF"] != nil {
            var frames: [(String, (AppModel) -> Void)] = []
            for i in 0...9 {
                let r = 1 - pow(1 - Double(i) / 9, 3)
                frames.append((String(format: "sheet-%02d", i), { m in
                    m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn")
                    m.look = SceneLook(timeOfDay: .morning); m.snapshotSheetRise = r; m.poster = "matterhorn"
                }))
            }
            shots = frames
        }
        // SUMMIT_SNAPSHOT_CARDS=1: only the Atlas with each peak's card (the card slip vs hiker check).
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_CARDS"] != nil {
            shots = freshModel().entries.map { e in
                ("card-" + e.id, { m in m.tab = .atlas; m.atlasFocus = e.id; m.selectPeak(e.id) })
            }
        }
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"] != nil {
            let only = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"]!.split(separator: ",").map(String.init)
            shots = shots.filter { s in only.contains { s.0.hasPrefix($0) } }
        }
        persistenceCheck(dir: dir)
        sceneTiming()
        var atlasFrames: [String: [String: CGRect]] = [:]
        for (name, setup) in shots {
            let model = freshModel()
            setup(model)
            AtlasDebug.frames = [:]
            await render(RootView().environment(model), name: name, dir: dir)
            if name.hasPrefix("19-") || name.hasPrefix("20-") { atlasFrames[name] = AtlasDebug.frames }
        }
        // The Expedition in a smaller window (title scale, ticket fit), closed and open.
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"].map({ $0.contains("01s") }) ?? true {
            for open in [false, true] {
                let model = freshModel()
                model.snapshotTicketOpen = open
                await render(RootView().environment(model), name: open ? "01s-expedition-small-open" : "01s-expedition-small",
                             dir: dir, canvas: CGSize(width: 1024, height: 680))
            }
            // ...and the open form in the small window by day.
            let day = freshModel()
            day.snapshotTicketOpen = true
            day.selectPeak("matterhorn")
            day.look = SceneLook(timeOfDay: .morning, season: .summer)
            await render(RootView().environment(day), name: "01s-expedition-small-open-day",
                         dir: dir, canvas: CGSize(width: 1024, height: 680))
        }
        if let a = atlasFrames.first(where: { $0.key.hasPrefix("19-") })?.value,
           let b = atlasFrames.first(where: { $0.key.hasPrefix("20-") })?.value {
            compareLabels(a, b, dir: dir)
        }
        await renderLive(dir: dir)
        // The trail-closed overlay, as it covers a blocked app.
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"].map({ $0.contains("15") }) ?? true {
            let model = freshModel()
            model.openPermitForPlan()
            if let mt = model.planMountain { model.startClimb(at: Date().addingTimeInterval(-0.6 * Double(mt.minutes) * 60)) }
            model.now = Date()
            await render(TrailClosedView(model: model, subject: .app(name: "Discord", bundleID: "com.hnc.Discord"), backToWork: {}),
                         name: "15-trail-closed", dir: dir)
            // The same panel over a browser whose front tab is a blocked site.
            await render(TrailClosedView(model: model, subject: .site(domain: "reddit.com"), backToWork: {}),
                         name: "15b-trail-closed-site", dir: dir)
            // The hold-to-turn-back fill at rest, a third, two thirds and full.
            await render(HStack(spacing: 24) {
                ForEach([0, 0.33, 0.66, 1.0], id: \.self) { p in
                    HoldButton(title: "Hold to turn back", duration: 1.4, action: {}, previewProgress: p)
                }
            }
            .padding(40)
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(Palette.paper), name: "30-hold-button", dir: dir)
        }
    }

    /// A change made while a screen is up (one live view, captured before, during and after).
    private struct Step {
        var action: (AppModel) -> Void
        var captures: [(ms: Int, suffix: String)]
    }

    /// Live interactions: a sketch toggle updates the preview at once (the village bug), a new
    /// set-off time crossfades the scene, and a new time on the Atlas moves no label.
    private static func renderLive(dir: URL) async {
        let only = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"]?.split(separator: ",").map(String.init)
        var live: [(String, (AppModel) -> Void, Step)] = [
            ("27-sketch-live-village", { m in
                m.tab = .sketch
                m.sketch = CustomMountainParams(name: "Hollow Crown", minutes: 45, height: 2650, shape: "ridge", biome: "temperate",
                                                water: true, village: false, summitAt: "midday", seed: 4242)
            }, Step(action: { $0.sketch.village = true }, captures: [(900, "b-village-on")])),
            ("28-expedition-live-crossfade", { _ in }, Step(action: { $0.look = SceneLook(timeOfDay: .evening) },
                                                            captures: [(170, "b-midfade"), (700, "c-done")])),
            ("29-atlas-live-time", { m in m.tab = .atlas; m.selectPeak("matterhorn") },
             Step(action: { m in m.selectDuration(90) }, captures: [(140, "b-mid"), (700, "c-done")])),
        ]
        // Switching the Settings Layout choice mid-run re-renders the open Expedition (no restart):
        // the ticket is on screen, the choice is set the way LayoutSettingsSection sets it, and the
        // same window is captured again. Only without SUMMIT_SNAPSHOT_LAYOUT (it pins the layout).
        if ExpeditionLayout.envOverride == nil {
            for target in [ExpeditionLayout.drawer, .framed] {
                live.append(("30-expedition-live-layout-\(target.rawValue)", { _ in }, Step(action: { m in
                    m.expeditionLayout = target
                    layoutSwitchLog.append("\(target.rawValue): model \(m.expeditionLayout.rawValue), stored \(m.state.settings.expeditionLayout.rawValue)")
                }, captures: [(700, "b-switched")])))
            }
        }
        for (name, setup, step) in live where only.map({ o in o.contains { name.hasPrefix($0) } }) ?? true {
            let model = freshModel()
            setup(model)
            AtlasDebug.frames = [:]
            await render(RootView().environment(model), name: name + "-a", dir: dir, then: { host, window in
                let before = AtlasDebug.frames
                step.action(model)
                var elapsed = 0
                for c in step.captures {
                    while elapsed < c.ms {
                        host.layoutSubtreeIfNeeded()
                        try? await Task.sleep(for: .milliseconds(20))
                        elapsed += 20
                    }
                    capture(host, name: name + "-" + c.suffix, dir: dir)
                }
                if name.hasPrefix("29-") { compareLabels(before, AtlasDebug.frames, dir: dir, file: "atlas-label-check-live.txt") }
            })
        }
        if !layoutSwitchLog.isEmpty {
            try? layoutSwitchLog.joined(separator: "\n").write(to: dir.appendingPathComponent("layout-switch-check.txt"), atomically: true, encoding: .utf8)
        }
    }

    /// What the live layout switch stored (written to layout-switch-check.txt).
    private static var layoutSwitchLog: [String] = []

    /// Labels must sit at the same frames whatever time is chosen.
    private static func compareLabels(_ a: [String: CGRect], _ b: [String: CGRect], dir: URL, file: String = "atlas-label-check.txt") {
        var maxMove: CGFloat = 0
        var worst = "-"
        var missing: [String] = []
        for (id, ra) in a {
            guard let rb = b[id] else { missing.append(id); continue }
            let d = max(abs(ra.minX - rb.minX), abs(ra.minY - rb.minY), abs(ra.width - rb.width), abs(ra.height - rb.height))
            if d > maxMove { maxMove = d; worst = id }
        }
        missing += b.keys.filter { a[$0] == nil }
        let report = "atlas labels: \(a.count) at 45 min, \(b.count) at 90 min, max movement = \(maxMove) pt (worst: \(worst)), missing: \(missing.sorted())\n"
            + a.keys.sorted().map { id in "\(id)\t\(a[id].map { "\($0)" } ?? "-")\t\(b[id].map { "\($0)" } ?? "-")" }.joined(separator: "\n")
        try? report.write(to: dir.appendingPathComponent(file), atomically: true, encoding: .utf8)
        print(report.split(separator: "\n").first.map(String.init) ?? "")
    }

    /// The look rides inside the shared JSON objects and survives a round trip.
    private static func persistenceCheck(dir: URL) {
        let m = freshModel()
        let look = SceneLook(timeOfDay: .night, season: .winter)
        m.look = look
        m.openPermitForPlan()
        m.startClimb()
        guard let s = m.session else { print("persistence: no session"); return }
        m.overwriteForSnapshot { st in
            st.customMountains = [Procedural.generateMountain(Procedural.defaultParams())]
            if let id = st.customMountains.first?.id { st.sketchSeasons[id] = .spring }
        }
        do {
            let enc = JSONEncoder()
            enc.outputFormatting = [.sortedKeys]
            var state = StoredState()
            m.overwriteForSnapshot { state = $0 }
            let data = try enc.encode(state)
            let back = try JSONDecoder().decode(StoredState.self, from: data)
            let sessionJSON = try JSONSerialization.jsonObject(with: data) as? [String: Any]
            let sess = sessionJSON?["session"] as? [String: Any]
            let ok = back.sessionLook == look && back.session?.id == s.id && back.plan?.look == look
                && back.sketchSeasons == state.sketchSeasons && back.logLooks == state.logLooks && back == state
            // Layout setting: a settings object without the key (an old state file) decodes to
            // ticket, and a stored choice survives a round trip.
            let oldSettings = try JSONDecoder().decode(StoredSettings.self, from: Data(#"{"openTabOnSummit":true}"#.utf8))
            var drawer = StoredSettings(); drawer.expeditionLayout = .drawer
            let drawerBack = try JSONDecoder().decode(StoredSettings.self, from: enc.encode(drawer))
            let layoutOK = oldSettings.expeditionLayout == .ticket && drawerBack.expeditionLayout == .drawer
            // Start gesture: no key -> the carabiner; a stored tear survives a round trip.
            var tearSettings = StoredSettings(); tearSettings.startGesture = .tear
            let tearBack = try JSONDecoder().decode(StoredSettings.self, from: enc.encode(tearSettings))
            let startOK = oldSettings.startGesture == .carabiner && tearBack.startGesture == .tear
            let startLine = "start: " + (startOK ? "ok" : "MISMATCH") + " (no key -> " + oldSettings.startGesture.rawValue + "; tear -> " + tearBack.startGesture.rawValue + ")"
            try? startLine.write(to: dir.appendingPathComponent("start-gesture-check.txt"), atomically: true, encoding: .utf8)
            // Settings > Look: an old file (no sceneStyle key) decodes as Colour Block; the chosen look round-trips.
            let old = try JSONDecoder().decode(StoredState.self, from: Data(#"{"settings":{"openTabOnSummit":true}}"#.utf8))
            let styleOK = old.settings.sceneStyle == .colourBlock && back.settings.sceneStyle == state.settings.sceneStyle
            let line = "persistence: \(ok && styleOK ? "ok" : "MISMATCH") (session keys timeOfDay=\(sess?["timeOfDay"] ?? "-"), season=\(sess?["season"] ?? "-"); "
                + "\(state.logLooks.count) log looks; sketch seasons \(back.sketchSeasons.count); "
                + "look \(back.settings.sceneStyle.rawValue), old file -> \(old.settings.sceneStyle.rawValue))"
                + "\nlayout: \(layoutOK ? "ok" : "MISMATCH") (no key -> \(oldSettings.expeditionLayout.rawValue); drawer -> \(drawerBack.expeditionLayout.rawValue))"
            print(line)
            try? line.write(to: dir.appendingPathComponent("persistence-check.txt"), atomically: true, encoding: .utf8)
        } catch {
            print("persistence: error \(error)")
        }
    }

    /// How long one scene build takes (the poster and sketch previews build on demand).
    private static func sceneTiming() {
        guard let assets = SceneLibraries.bundledAssets, let dir = AppResources.dataDirectory,
              let lib = try? MountainLibrary(directory: dir), let fuji = try? lib.mountainWithLandscape(id: "fuji") else { return }
        let custom = Procedural.generateMountain(Procedural.defaultParams())
        for (label, mt, size) in [("fuji 1280x820", fuji, CGSize(width: 1280, height: 820)),
                                  ("fuji 1068x601", fuji, CGSize(width: 1068, height: 601)),
                                  ("sketch 740x430", custom, CGSize(width: 740, height: 430))] {
            let t0 = Date()
            for _ in 0..<5 { _ = SceneBuilder(assets: assets).build(mountain: mt, progress: 0.3, size: size) }
            print("scene build \(label): \(Int(Date().timeIntervalSince(t0) / 5 * 1000)) ms")
        }
        // The season reaches the scene: tree leaf palettes of a sketched woodland per season.
        let wood = Procedural.generateMountain(CustomMountainParams(name: "Hollow Crown", minutes: 45, height: 2650, shape: "ridge",
                                                                    biome: "temperate", water: true, village: true,
                                                                    summitAt: "sunset", seed: 4242))
        for season in Season.allCases {
            let sc = SceneBuilder(assets: assets).build(mountain: wood, progress: 0.9, season: season, size: CGSize(width: 740, height: 430))
            var leaves: [String: Int] = [:]
            var houses = 0
            for item in sc.mid + sc.fore {
                if case .instance(let i) = item.kind {
                    if i.asset.hasPrefix("tree/") { for v in i.tints.values { leaves[v, default: 0] += 1 } }
                    if !i.asset.hasPrefix("tree/"), !i.asset.hasPrefix("plant/") { houses += 1 }
                }
            }
            print("season \(season.rawValue): scene.season=\(sc.season.rawValue) buildings=\(houses) leaves=\(leaves.sorted { $0.value > $1.value }.prefix(4))")
        }
        var noVillage = wood.params!
        noVillage.village = false
        let bare = SceneBuilder(assets: assets).build(mountain: Procedural.generateMountain(noVillage), progress: 0.9, size: CGSize(width: 740, height: 430))
        let count = (bare.mid + bare.fore).filter { if case .instance(let i) = $0.kind { return !i.asset.hasPrefix("tree/") && !i.asset.hasPrefix("plant/") } else { return false } }.count
        var h1 = Hasher(); h1.combine(wood); var h2 = Hasher(); h2.combine(Procedural.generateMountain(noVillage))
        print("village off: buildings=\(count); content hash differs: \(h1.finalize() != h2.finalize())")
        // SceneHost's memo: a new look starts a crossfade; the hiker moving never does.
        let memo = SceneHostMemo()
        let small = CGSize(width: 400, height: 225)
        _ = memo.scene(mountain: fuji, library: lib, assets: assets, progress: 0, size: small, focusX: nil, hourShift: 0, season: nil, fades: true)
        _ = memo.scene(mountain: fuji, library: lib, assets: assets, progress: 0.4, size: small, focusX: nil, hourShift: 0, season: nil, fades: true)
        let movedFades = memo.fadeStart != nil
        let shift = SceneLook(timeOfDay: .evening).hourShift(for: fuji)
        let evening = memo.scene(mountain: fuji, library: lib, assets: assets, progress: 0.4, size: small, focusX: nil, hourShift: shift,
                                 season: .autumn, fades: true)
        let t0 = memo.fadeStart ?? .distantPast
        print("crossfade: hiker move fades=\(movedFades); new look fades=\(memo.under != nil) "
              + "alpha 0/0.17/0.5 s = \(memo.fadeAlpha(at: t0))/\(String(format: "%.2f", memo.fadeAlpha(at: t0 + 0.17)))/\(memo.fadeAlpha(at: t0 + 0.5)); "
              + "scene hour \(String(format: "%.2f", evening?.hour ?? -1)) season \(evening?.season.rawValue ?? "-")")
    }

    private static func render<V: View>(_ view: V, name: String, dir: URL, canvas: CGSize? = nil,
                                        then: ((NSView, NSWindow) async -> Void)? = nil) async {
        let size = canvas ?? Self.size
        let root = view
            .frame(width: size.width, height: size.height)
            .environment(\.colorScheme, .light)
        let host = NSHostingView(rootView: root)
        host.frame = CGRect(origin: .zero, size: size)
        let window = NSWindow(contentRect: host.frame, styleMask: [.borderless], backing: .buffered, defer: false)
        window.isReleasedWhenClosed = false
        window.contentView = host
        window.setFrameOrigin(NSPoint(x: -20000, y: -20000))
        window.alphaValue = 0
        window.orderFrontRegardless()
        // Let onAppear, layout and short entrance animations settle.
        for _ in 0..<12 {
            host.layoutSubtreeIfNeeded()
            try? await Task.sleep(for: .milliseconds(120))
        }
        capture(host, name: name, dir: dir)
        if let then { await then(host, window) }
        window.orderOut(nil)
        window.contentView = nil
    }

    private static func capture(_ host: NSView, name: String, dir: URL) {
        guard let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) else { return }
        host.cacheDisplay(in: host.bounds, to: rep)
        let url = dir.appendingPathComponent(name + ".png")
        if let data = rep.representation(using: .png, properties: [:]) {
            try? data.write(to: url)
            print("snapshot: \(url.path)")
        }
    }
}

#endif
