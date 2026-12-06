import AppKit
import Foundation
import SummitBlockDaemonCore

/// A running app as the blocker sees it.
public struct RunningApp: Hashable, Sendable {
    public var bundleIdentifier: String?
    public var processIdentifier: pid_t
    public var localizedName: String?

    public init(bundleIdentifier: String?, processIdentifier: pid_t, localizedName: String? = nil) {
        self.bundleIdentifier = bundleIdentifier; self.processIdentifier = processIdentifier; self.localizedName = localizedName
    }

    public init(_ app: NSRunningApplication) {
        self.init(bundleIdentifier: app.bundleIdentifier, processIdentifier: app.processIdentifier, localizedName: app.localizedName)
    }
}

/// The slice of NSWorkspace the blocker needs, so tests can drive it with a fake.
@MainActor
public protocol WorkspaceProviding: AnyObject {
    var runningApps: [RunningApp] { get }
    var frontmostApp: RunningApp? { get }
    /// Starts delivering launch and activation events (on the main actor).
    func startObserving(onLaunch: @escaping @MainActor (RunningApp) -> Void,
                        onActivate: @escaping @MainActor (RunningApp) -> Void)
    func stopObserving()
    /// Hides the app (never terminates it). Returns false if it could not.
    @discardableResult func hide(_ app: RunningApp) -> Bool
    /// The frame (screen coordinates, AppKit's bottom-left origin) of the app's
    /// frontmost on-screen window, if it has one.
    func frontWindowFrame(of app: RunningApp) -> CGRect?
}

/// Why an app was blocked.
public enum BlockTrigger: Sendable, Hashable {
    case launched, activated, alreadyRunning
}

/// One blocked app, handed to the delegate so the app can show the trail-closed overlay.
public struct BlockedAppEvent: Sendable, Hashable {
    public var app: RunningApp
    public var trigger: BlockTrigger
    /// Where the app's front window was before it was hidden (pick the overlay's screen from it).
    public var windowFrame: CGRect?
    /// Whether the overlay should be shown: the user tried to use the app
    /// (launch, activation, or it was frontmost when the climb began).
    public var wantsOverlay: Bool
}

@MainActor
public protocol AppBlockerDelegate: AnyObject {
    /// A blocked app was hidden; show the trail-closed overlay when `event.wantsOverlay`.
    func appBlocker(_ blocker: AppBlocker, didBlock event: BlockedAppEvent)
    /// The user switched to an allowed app: dismiss the overlay.
    func appBlocker(_ blocker: AppBlocker, didActivateAllowedApp app: RunningApp)
    /// The climb ended: dismiss the overlay; nothing is blocked any more.
    func appBlockerPlanDidEnd(_ blocker: AppBlocker)
}

/// Keeps blocked apps out of the way during a climb. A blocked app is hidden
/// (`NSRunningApplication.hide`), never quit, so no work is lost; the delegate
/// shows the trail-closed overlay over where it was.
@MainActor
public final class AppBlocker {
    public weak var delegate: AppBlockerDelegate?
    public private(set) var plan: BlockPlan?

    private let workspace: WorkspaceProviding
    private let now: () -> Double
    /// Bundle id of the app hosting the blocker (Summit); never blocked, and its
    /// activation (clicking the overlay) does not count as switching away.
    private let ownBundleID: String?
    /// After a block, macOS activates the next app by itself; activations within
    /// this many ms are not taken as the user switching to an allowed app.
    public var activationGraceMs: Double = 750
    private var lastBlockAt: Double = -.infinity
    private var observing = false
    private var endTimer: Timer?

    public init(workspace: WorkspaceProviding, ownBundleID: String? = Bundle.main.bundleIdentifier,
                now: @escaping () -> Double = currentTimeMs) {
        self.workspace = workspace
        self.ownBundleID = ownBundleID
        self.now = now
    }

    public var isActive: Bool { plan?.isActive(at: now()) ?? false }

    /// Starts (or grows) the block. While a plan for the same climb is active, a
    /// new one can only add apps and extend the end (``BlockPlan/merged(with:)``).
    /// A different climb replaces the plan: climbs never merge.
    public func start(_ newPlan: BlockPlan) {
        if let current = plan, current.isActive(at: now()), current.climbId == newPlan.climbId {
            plan = current.merged(with: newPlan)
        } else {
            if plan != nil { end() }
            plan = newPlan
        }
        guard isActive else { end(); return }
        if !observing {
            observing = true
            workspace.startObserving(
                onLaunch: { [weak self] app in self?.handle(app, trigger: .launched) },
                onActivate: { [weak self] app in self?.handle(app, trigger: .activated) }
            )
        }
        scheduleEndTimer()
        sweepRunningApps()
    }

    /// Hides every blocked app that is already running; the frontmost one gets the overlay.
    public func sweepRunningApps() {
        guard checkExpiry() else { return }
        let front = workspace.frontmostApp
        for app in workspace.runningApps where shouldBlock(app) {
            block(app, trigger: .alreadyRunning, wantsOverlay: app.processIdentifier == front?.processIdentifier)
        }
    }

    /// Ends the block now (the climb summited or the user turned back).
    public func stop() {
        if plan != nil || observing { end() }
    }

    /// Ends the block if the plan's time is up. Returns true while still active.
    @discardableResult
    public func checkExpiry() -> Bool {
        if isActive { return true }
        if plan != nil || observing { end() }
        return false
    }

    /// Feeds one workspace event (public so the app can forward events it already observes).
    public func handle(_ app: RunningApp, trigger: BlockTrigger) {
        guard checkExpiry() else { return }
        if shouldBlock(app) {
            // A blocked app started in the background (a login item, an updater
            // relaunch) is hidden quietly; the panel is for apps the user reaches for.
            let wantsOverlay = trigger != .launched || workspace.frontmostApp?.processIdentifier == app.processIdentifier
            block(app, trigger: trigger, wantsOverlay: wantsOverlay)
        } else if trigger == .activated, !isOwnApp(app), now() - lastBlockAt >= activationGraceMs {
            delegate?.appBlocker(self, didActivateAllowedApp: app)
        }
    }

    private func block(_ app: RunningApp, trigger: BlockTrigger, wantsOverlay: Bool) {
        let frame = workspace.frontWindowFrame(of: app)
        workspace.hide(app)
        lastBlockAt = now()
        delegate?.appBlocker(self, didBlock: BlockedAppEvent(app: app, trigger: trigger, windowFrame: frame, wantsOverlay: wantsOverlay))
    }

    private func shouldBlock(_ app: RunningApp) -> Bool {
        guard let plan, !isOwnApp(app) else { return false }
        return plan.blocks(bundleID: app.bundleIdentifier)
    }

    private func isOwnApp(_ app: RunningApp) -> Bool {
        if app.processIdentifier == getpid() { return true }
        guard let ownBundleID, let id = app.bundleIdentifier else { return false }
        return id == ownBundleID
    }

    private func end() {
        let hadPlan = plan != nil
        plan = nil
        endTimer?.invalidate()
        endTimer = nil
        if observing {
            observing = false
            workspace.stopObserving()
        }
        if hadPlan { delegate?.appBlockerPlanDidEnd(self) }
    }

    private func scheduleEndTimer() {
        endTimer?.invalidate()
        guard let plan else { return }
        let seconds = Swift.max(0, plan.remainingMs(at: now()) / 1000) + 0.1
        endTimer = Timer.scheduledTimer(withTimeInterval: seconds, repeats: false) { [weak self] _ in
            MainActor.assumeIsolated { _ = self?.checkExpiry() }
        }
    }
}

/// The real workspace: NSWorkspace notifications and NSRunningApplication.
@MainActor
public final class NSWorkspaceProvider: WorkspaceProviding {
    private var tokens: [NSObjectProtocol] = []
    private let center = NSWorkspace.shared.notificationCenter

    public init() {}

    public var runningApps: [RunningApp] {
        NSWorkspace.shared.runningApplications.filter { $0.activationPolicy == .regular }.map(RunningApp.init)
    }

    public var frontmostApp: RunningApp? { NSWorkspace.shared.frontmostApplication.map(RunningApp.init) }

    public func startObserving(onLaunch: @escaping @MainActor (RunningApp) -> Void,
                               onActivate: @escaping @MainActor (RunningApp) -> Void) {
        stopObserving()
        func observe(_ name: Notification.Name, _ handler: @escaping @MainActor (RunningApp) -> Void) -> NSObjectProtocol {
            center.addObserver(forName: name, object: nil, queue: .main) { note in
                guard let app = note.userInfo?[NSWorkspace.applicationUserInfoKey] as? NSRunningApplication else { return }
                let running = RunningApp(app)
                MainActor.assumeIsolated { handler(running) }
            }
        }
        tokens = [
            observe(NSWorkspace.didLaunchApplicationNotification, onLaunch),
            observe(NSWorkspace.didActivateApplicationNotification, onActivate),
        ]
    }

    public func stopObserving() {
        for t in tokens { center.removeObserver(t) }
        tokens = []
    }

    @discardableResult
    public func hide(_ app: RunningApp) -> Bool {
        guard let running = NSRunningApplication(processIdentifier: app.processIdentifier) else { return false }
        return running.hide()
    }

    public func frontWindowFrame(of app: RunningApp) -> CGRect? {
        // Window bounds (not titles) are readable without Screen Recording permission.
        guard let list = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements], kCGNullWindowID)
                as? [[String: Any]] else { return nil }
        for w in list {
            guard (w[kCGWindowOwnerPID as String] as? Int32) == app.processIdentifier,
                  (w[kCGWindowLayer as String] as? Int) == 0,
                  let b = w[kCGWindowBounds as String] as? NSDictionary,
                  let rect = CGRect(dictionaryRepresentation: b) else { continue }
            // CG uses a top-left origin on the primary display; AppKit bottom-left.
            let primaryHeight = NSScreen.screens.first?.frame.height ?? 0
            return CGRect(x: rect.minX, y: primaryHeight - rect.maxY, width: rect.width, height: rect.height)
        }
        return nil
    }
}
