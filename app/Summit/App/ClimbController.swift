import AppKit
import Foundation
import SummitBlocking
import SummitCore
import SwiftUI

/// Runs a climb: ticks the clock, ends it at the summit (writing the log entry
/// through the model), and blocks apps (``AppBlocker`` with the trail-closed
/// overlay) and websites (the root helper, only when the user installed it).
@MainActor
final class ClimbController: ClimbEffects, AppBlockerDelegate {
    private let model: AppModel
    private let appBlocker: AppBlocker
    private let webBlocker = HostsPFWebBlocker()
    private var overlay: TrailClosedOverlay<TrailClosedView>?
    private var timer: Timer?

    init(model: AppModel) {
        self.model = model
        appBlocker = AppBlocker(workspace: NSWorkspaceProvider())
        appBlocker.delegate = self
        model.effects = self
        model.webStatus = webBlocker.status()
        model.helperBundled = Self.bundledHelper != nil
        model.installHelper = { [weak self] in self?.installWebHelper() }
        model.refreshHelper = { [weak self] in self?.refreshWebStatus() }
    }

    /// Picks up a climb that was running when Summit quit, or ends it if its time passed.
    func resume() {
        model.now = Date()
        model.finishIfDue()
        if let s = model.session { climbDidStart(s, sites: model.blocklist, apps: model.appBlocklist) }
    }

    // MARK: ClimbEffects

    func climbDidStart(_ session: Session, sites: [String], apps: [String]) {
        startTimer()
        let plan = BlockPlan(session: session, sites: sites, apps: apps)
        appBlocker.start(plan)
        sendToWebHelper(plan)
    }

    func blocklistDidGrow(_ session: Session, sites: [String], apps: [String]) {
        let plan = BlockPlan(session: session, sites: sites, apps: apps)
        appBlocker.start(plan) // merges: only adds
        sendToWebHelper(plan)
    }

    func climbDidEnd() {
        timer?.invalidate()
        timer = nil
        overlay?.dismiss()
        if model.settings.openTabOnSummit, model.celebrated != nil {
            NSApp.activate()
            if model.settings.summitSound { NSSound(named: "Glass")?.play() }
        }
    }

    private func startTimer() {
        timer?.invalidate()
        let t = Timer(timeInterval: 1, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated { self?.tick() }
        }
        t.tolerance = 0.1
        RunLoop.main.add(t, forMode: .common)
        timer = t
    }

    private func tick() {
        model.now = Date()
        model.finishIfDue()
    }

    private func sendToWebHelper(_ plan: BlockPlan) {
        guard webBlocker.isInstalled, !plan.domains.isEmpty else { return }
        do { try webBlocker.block(plan) } catch {
            model.helperMessage = "The website helper did not take the plan: \(error)"
        }
        model.webStatus = webBlocker.status()
    }

    // MARK: Website helper

    func refreshWebStatus() { model.webStatus = webBlocker.status() }

    /// The helper binary bundled in Summit.app/Contents/Helpers (built by the
    /// "Bundle website helper" script phase).
    static var bundledHelper: URL? {
        let url = Bundle.main.bundleURL.appendingPathComponent("Contents/Helpers/summit-blockd")
        return FileManager.default.isExecutableFile(atPath: url.path) ? url : nil
    }

    /// Installs the helper with one administrator prompt (only when the user asks).
    func installWebHelper() {
        guard let src = Self.bundledHelper else {
            model.helperMessage = "This build of Summit doesn't include the helper. Build the app with Xcode to bundle it."
            return
        }
        do {
            try HelperInstaller(helperSource: src).install()
            model.helperMessage = "Installed. Websites on your list are now blocked in every browser during a climb."
        } catch let e as HelperInstaller.InstallError {
            model.helperMessage = e == .cancelled ? nil : "Couldn't install the helper: \(e.description)."
        } catch {
            model.helperMessage = "Couldn't install the helper: \(error.localizedDescription)"
        }
        refreshWebStatus()
        if let s = model.session { sendToWebHelper(BlockPlan(session: s, sites: model.blocklist, apps: model.appBlocklist)) }
    }

    // MARK: AppBlockerDelegate

    func appBlocker(_ blocker: AppBlocker, didBlock event: BlockedAppEvent) {
        guard event.wantsOverlay else { return }
        let o = overlay ?? TrailClosedOverlay { [model] ctx in TrailClosedView(model: model, appName: ctx.appName, backToWork: ctx.backToWork) }
        overlay = o
        o.show(for: event)
    }

    func appBlocker(_ blocker: AppBlocker, didActivateAllowedApp app: RunningApp) {
        overlay?.dismiss()
    }

    func appBlockerPlanDidEnd(_ blocker: AppBlocker) {
        overlay?.dismiss()
    }
}
