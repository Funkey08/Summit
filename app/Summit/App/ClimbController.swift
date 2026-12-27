import AppKit
import Foundation
import SummitBlockDaemonCore
import SummitBlocking
import SummitCore
import SwiftUI

/// Runs a climb: ticks the clock, ends it at the summit (writing the log entry
/// through the model), and blocks apps (``AppBlocker`` with the trail-closed
/// overlay) and websites (the root helper, only when the user installed it,
/// plus ``BrowserWatcher``, which lays the same overlay over a browser whose
/// front tab is a blocked site).
@MainActor
final class ClimbController: ClimbEffects, AppBlockerDelegate, BrowserWatcherDelegate {
    private let model: AppModel
    private let appBlocker: AppBlocker
    private let browserWatcher: BrowserWatcher
    private let webBlocker = HostsPFWebBlocker()
    private var overlay: TrailClosedOverlay<TrailClosedView>?
    private var timer: Timer?
    /// False in demo mode (comparison builds): climbs run, nothing is blocked and the helper is never touched.
    private let blocking: Bool

    init(model: AppModel, blocking: Bool = true) {
        self.model = model
        self.blocking = blocking
        appBlocker = AppBlocker(workspace: NSWorkspaceProvider())
        browserWatcher = BrowserWatcher(workspace: NSWorkspaceProvider())
        appBlocker.delegate = self
        browserWatcher.delegate = self
        model.effects = self
        model.webStatus = webBlocker.status()
        model.helperBundled = Self.bundledHelper != nil
        model.installHelper = { [weak self] in if self?.blocking == true { self?.installWebHelper() } }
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
        guard blocking else { return }
        let plan = BlockPlan(session: session, sites: sites, apps: apps)
        appBlocker.start(plan)
        browserWatcher.start(sites: sites)
        sendToWebHelper(plan)
    }

    func blocklistDidGrow(_ session: Session, sites: [String], apps: [String]) {
        guard blocking else { return }
        let plan = BlockPlan(session: session, sites: sites, apps: apps)
        appBlocker.start(plan) // merges: only adds
        browserWatcher.start(sites: sites)
        sendToWebHelper(plan)
    }

    func climbDidEnd(_ session: Session) {
        timer?.invalidate()
        timer = nil
        // End every block now, also on an early turn back: the app blocker and
        // the helper would otherwise hold on until the planned end time.
        appBlocker.stop()
        browserWatcher.stop()
        overlay?.dismiss()
        if blocking { endWebBlock(session) }
        if model.settings.openTabOnSummit, model.celebrated != nil {
            // NSApp is nil when this runs from resume() inside App.init.
            NSApp?.activate()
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
        do {
            let id = try webBlocker.block(plan)
            confirmReceipt(id, climbId: plan.climbId)
        } catch {
            model.helperMessage = "The website helper did not take the plan: \(error)"
        }
        model.webStatus = webBlocker.status()
    }

    /// Asks the helper to lift this climb's website block now.
    private func endWebBlock(_ session: Session) {
        guard webBlocker.isInstalled else { return }
        do {
            let id = try webBlocker.end(climbId: session.id)
            confirmReceipt(id, climbId: session.id)
        } catch {
            model.helperMessage = "Couldn't ask the website helper to lift the block: \(error)"
        }
    }

    /// Waits off the main thread for the helper's receipt and says so when a
    /// request was turned away or never picked up.
    private func confirmReceipt(_ requestId: String, climbId: String) {
        let blocker = webBlocker
        Task.detached(priority: .utility) {
            let result = Result { try blocker.waitForReceipt(requestId, timeout: 20) }
            await MainActor.run { [weak self] in
                guard let self else { return }
                switch result {
                case .success(let r) where r.outcome == .rejected:
                    self.model.helperMessage = "The website helper turned the request away: \(r.detail)."
                case .failure:
                    self.model.helperMessage = "The website helper didn't respond. Websites may not be blocked (or unblocked) until it runs again."
                default:
                    break
                }
                self.model.webStatus = blocker.status()
            }
        }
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

    /// The one trail-closed overlay, shared by blocked apps and blocked sites.
    private func trailClosedOverlay() -> TrailClosedOverlay<TrailClosedView> {
        if let overlay { return overlay }
        let o = TrailClosedOverlay { [model] ctx in
            TrailClosedView(model: model,
                            subject: ctx.site.map { .site(domain: $0) } ?? .app(name: ctx.appName, bundleID: ctx.bundleIdentifier),
                            backToWork: ctx.backToWork)
        }
        overlay = o
        return o
    }

    func appBlocker(_ blocker: AppBlocker, didBlock event: BlockedAppEvent) {
        guard event.wantsOverlay, model.session != nil else { return }
        let o = trailClosedOverlay()
        // AppBlocker already hid the app. If this replaced a site panel, let the
        // watcher report that tab again once this panel is gone.
        o.onBackToWork = { [weak w = browserWatcher] in w?.forgetCurrent() }
        if o.currentSite != nil { browserWatcher.forgetCurrent() }
        o.show(for: event)
    }

    func appBlocker(_ blocker: AppBlocker, didActivateAllowedApp app: RunningApp) {
        // The browser a site panel is covering coming back to the front is not
        // "switching away"; the watcher decides about its tab.
        if let o = overlay, o.currentSite != nil, o.currentApp?.processIdentifier == app.processIdentifier { return }
        if overlay?.currentSite != nil { browserWatcher.forgetCurrent() }
        overlay?.dismiss()
    }

    func appBlockerPlanDidEnd(_ blocker: AppBlocker) {
        overlay?.dismiss()
    }

    // MARK: BrowserWatcherDelegate

    func browserWatcher(_ watcher: BrowserWatcher, didFind event: BlockedTabEvent) {
        guard model.session != nil else { return }
        let o = trailClosedOverlay()
        o.onBackToWork = { [weak watcher] in watcher?.closeCurrentTab() }
        o.show(for: event)
    }

    func browserWatcherDidLeaveBlockedTab(_ watcher: BrowserWatcher) {
        // Only hide a website panel; an app's panel belongs to AppBlocker.
        if overlay?.currentSite != nil { overlay?.dismiss() }
    }

    func browserWatcher(_ watcher: BrowserWatcher, notPermittedFor browser: BrowserKind) {
        model.helperMessage = "Summit can't see \(browser.name)'s tabs, so blocked sites there show the browser's own error instead of the trail-closed screen. To allow it, turn on \(browser.name) under Summit in System Settings > Privacy & Security > Automation."
    }
}
