#if DEBUG
import AppKit
import SummitCore
import SwiftUI

/// `Summit --snapshot <dir>`: renders every screen at 1280x820 into PNGs and
/// quits. Uses an in-memory model with sample data and no climb effects, so it
/// never blocks apps, writes state or shows a window on screen.
@MainActor
enum SnapshotRunner {
    static let size = CGSize(width: 1280, height: 820)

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
            s.plan = StoredPlan(minutes: 45, peakID: "fuji", task: "Finish the STAT139 problem set")
            s.logbook = sampleLog(m)
        }
        m.helperBundled = true
        return m
    }

    private static func sampleLog(_ m: AppModel) -> [LogEntry] {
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
        for (id, ago, task, ok) in rows {
            guard let mt = m.mountain(id) else { continue }
            let start = now - Double(ago) * day
            guard let s = Session.start(mountain: MountainSnapshot(mt), minutes: Double(mt.minutes), task: task, now: start) else { continue }
            if ok {
                out.append(Logbook.makeEntry(session: s, now: s.endsAt, status: .summited))
            } else {
                let p = 0.55
                out.append(Logbook.makeEntry(session: s, now: start + (s.endsAt - start) * p, status: .turnedBack,
                                             reachedElevation: mt.trail.position(at: p)?.elevation,
                                             gameTime: SummitFormat.clock(mt.trail.hour(at: p))))
            }
        }
        return out
    }

    private static func renderAll(to dir: URL) async {
        var shots: [(String, (AppModel) -> Void)] = [
            ("01-expedition", { m in m.tab = .expedition }),
            ("02-expedition-90min", { m in m.selectDuration(90) }),
            ("03-atlas", { m in m.tab = .atlas }),
            ("04-atlas-peak-selected", { m in m.tab = .atlas; m.atlasFocus = "matterhorn"; m.selectPeak("matterhorn") }),
            ("05-atlas-other-time", { m in m.tab = .atlas; m.atlasFocus = "kilimanjaro" }),
            ("06-permit-before-tear", { m in m.openPermitForPlan() }),
            ("07-permit-after-tear", { m in m.snapshotPermitTorn = true; m.openPermitForPlan() }),
            ("08-climb-p040", { m in
                m.openPermitForPlan()
                if let mt = m.planMountain {
                    m.startClimb(at: Date().addingTimeInterval(-0.4 * Double(mt.minutes) * 60))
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
            ("12-rules", { m in m.tab = .rules }),
            ("13-settings", { m in m.tab = .settings }),
            ("14-settings-legal", { m in m.tab = .settings; m.snapshotCreditsShown = true }),
        ]
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"] != nil {
            let only = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"]!.split(separator: ",").map(String.init)
            shots = shots.filter { s in only.contains { s.0.hasPrefix($0) } }
        }
        for (name, setup) in shots {
            let model = freshModel()
            setup(model)
            await render(RootView().environment(model), name: name, dir: dir)
        }
        // The trail-closed overlay, as it covers a blocked app.
        if ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_ONLY"].map({ $0.contains("15") }) ?? true {
            let model = freshModel()
            model.openPermitForPlan()
            if let mt = model.planMountain { model.startClimb(at: Date().addingTimeInterval(-0.6 * Double(mt.minutes) * 60)) }
            model.now = Date()
            await render(TrailClosedView(model: model, appName: "Discord", backToWork: {}), name: "15-trail-closed", dir: dir)
        }
    }

    private static func render<V: View>(_ view: V, name: String, dir: URL) async {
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
        guard let rep = host.bitmapImageRepForCachingDisplay(in: host.bounds) else { return }
        host.cacheDisplay(in: host.bounds, to: rep)
        let url = dir.appendingPathComponent(name + ".png")
        if let data = rep.representation(using: .png, properties: [:]) {
            try? data.write(to: url)
            print("snapshot: \(url.path)")
        }
        window.orderOut(nil)
        window.contentView = nil
    }
}

#endif
