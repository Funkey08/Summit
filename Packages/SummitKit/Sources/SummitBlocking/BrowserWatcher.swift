import AppKit
import Foundation
import SummitCore

/// A browser Summit can read the front tab of (through Apple Events).
public struct BrowserKind: Sendable, Hashable {
    public enum Dialect: Sendable, Hashable {
        /// Safari: `current tab of front window`.
        case safari
        /// Chrome and its relatives (Arc, Brave, Edge, Vivaldi, Opera): `active tab of front window`.
        case chromium
    }

    public var bundleID: String
    public var name: String
    public var dialect: Dialect

    /// Browsers with a scriptable front tab. Firefox has no AppleScript tab
    /// dictionary, so it is covered by the website helper only.
    public static let all: [BrowserKind] = [
        BrowserKind(bundleID: "com.apple.Safari", name: "Safari", dialect: .safari),
        BrowserKind(bundleID: "com.apple.SafariTechnologyPreview", name: "Safari Technology Preview", dialect: .safari),
        BrowserKind(bundleID: "com.google.Chrome", name: "Google Chrome", dialect: .chromium),
        BrowserKind(bundleID: "com.google.Chrome.canary", name: "Chrome Canary", dialect: .chromium),
        BrowserKind(bundleID: "org.chromium.Chromium", name: "Chromium", dialect: .chromium),
        BrowserKind(bundleID: "company.thebrowser.Browser", name: "Arc", dialect: .chromium),
        BrowserKind(bundleID: "com.brave.Browser", name: "Brave", dialect: .chromium),
        BrowserKind(bundleID: "com.microsoft.edgemac", name: "Microsoft Edge", dialect: .chromium),
        BrowserKind(bundleID: "com.vivaldi.Vivaldi", name: "Vivaldi", dialect: .chromium),
        BrowserKind(bundleID: "com.operasoftware.Opera", name: "Opera", dialect: .chromium),
    ]

    public static func forBundleID(_ id: String?) -> BrowserKind? {
        guard let id else { return nil }
        return all.first { $0.bundleID == id }
    }

    private var tab: String { dialect == .safari ? "current tab" : "active tab" }

    /// Reads the front tab's address ("" when the browser has no window).
    public var frontURLScript: String {
        """
        tell application id "\(bundleID)"
            if (count of windows) is 0 then return ""
            return URL of \(tab) of front window
        end tell
        """
    }

    /// Closes the front tab (the blocked page), leaving the rest of the window.
    public var closeFrontTabScript: String {
        """
        tell application id "\(bundleID)"
            if (count of windows) is 0 then return
            close \(tab) of front window
        end tell
        """
    }
}

/// Which blocked site, if any, a web address belongs to.
public struct SiteMatcher: Sendable, Hashable {
    /// Every host name to match (aliases included), mapped to the site on the
    /// user's list it stands for (`old.reddit.com` and `redd.it` both mean `reddit.com`).
    private var owner: [String: String]

    public init(sites: [String]) {
        var owner: [String: String] = [:]
        for raw in sites {
            guard let site = Blocklist.normalizeDomain(raw) else { continue }
            for alias in Blocklist.aliases[site] ?? [site] where owner[alias] == nil {
                owner[alias] = site
            }
        }
        self.owner = owner
    }

    public var isEmpty: Bool { owner.isEmpty }

    /// The host of a web address, lowercased, without `www.` handling (matching
    /// covers subdomains anyway). Nil for non-web addresses (about:, file:, the
    /// browser's own pages).
    public static func host(of address: String) -> String? {
        guard let url = URL(string: address.trimmingCharacters(in: .whitespacesAndNewlines)),
              let scheme = url.scheme?.lowercased(), scheme == "http" || scheme == "https",
              let host = url.host?.lowercased(), !host.isEmpty else { return nil }
        return host.hasSuffix(".") ? String(host.dropLast()) : host
    }

    /// The blocked site a host belongs to: the host itself or any parent domain
    /// is on the list. Unlike /etc/hosts this catches every subdomain.
    public func site(forHost host: String) -> String? {
        var h = Substring(host.lowercased())
        while true {
            if let s = owner[String(h)] { return s }
            guard let dot = h.firstIndex(of: ".") else { return nil }
            h = h[h.index(after: dot)...]
        }
    }

    public func site(forAddress address: String) -> String? {
        SiteMatcher.host(of: address).flatMap(site(forHost:))
    }
}

/// Reads and closes browsers' front tabs. The real one uses Apple Events; tests use a fake.
public protocol BrowserTabScripting: AnyObject, Sendable {
    /// The front tab's address, or a failure. Called off the main thread.
    func frontURL(of browser: BrowserKind) -> Result<String, BrowserScriptError>
    func closeFrontTab(of browser: BrowserKind)
}

public enum BrowserScriptError: Error, Sendable, Hashable {
    /// The user said no to "Summit wants to control <browser>" (errAEEventNotPermitted, -1743).
    case notPermitted
    case failed(Int)
}

/// Runs the scripts with NSAppleScript on one serial queue (NSAppleScript is
/// not safe to use from several threads at once).
public final class AppleScriptTabScripting: BrowserTabScripting, @unchecked Sendable {
    private let queue = DispatchQueue(label: "com.funkey08.Summit.browser-scripts")

    public init() {}

    public func frontURL(of browser: BrowserKind) -> Result<String, BrowserScriptError> {
        queue.sync { Self.run(browser.frontURLScript) }
    }

    public func closeFrontTab(of browser: BrowserKind) {
        queue.async { _ = Self.run(browser.closeFrontTabScript) }
    }

    private static func run(_ source: String) -> Result<String, BrowserScriptError> {
        guard let script = NSAppleScript(source: source) else { return .failure(.failed(0)) }
        var error: NSDictionary?
        let out = script.executeAndReturnError(&error)
        if let error {
            let code = (error[NSAppleScript.errorNumber] as? Int) ?? 0
            return .failure(code == -1743 ? .notPermitted : .failed(code))
        }
        return .success(out.stringValue ?? "")
    }
}

/// What the watcher found in the front browser tab.
public struct BlockedTabEvent: Sendable, Hashable {
    /// The site on the user's list, e.g. "reddit.com".
    public var site: String
    /// The tab's address, e.g. "https://old.reddit.com/r/...".
    public var address: String
    public var browser: BrowserKind
    public var app: RunningApp
    public var windowFrame: CGRect?
}

@MainActor
public protocol BrowserWatcherDelegate: AnyObject {
    /// The front tab of the frontmost browser is on a blocked site: show the panel.
    func browserWatcher(_ watcher: BrowserWatcher, didFind event: BlockedTabEvent)
    /// The front tab is no longer blocked (another tab, another app): hide the panel.
    func browserWatcherDidLeaveBlockedTab(_ watcher: BrowserWatcher)
    /// Summit may not read this browser (the user declined the Automation prompt).
    func browserWatcher(_ watcher: BrowserWatcher, notPermittedFor browser: BrowserKind)
}

/// During a climb, checks the frontmost browser's front tab once a second and
/// reports blocked sites, so the trail-closed panel can cover the browser's
/// "can't open the page" error (or a page that slipped past /etc/hosts:
/// a subdomain, or a connection opened before the climb).
@MainActor
public final class BrowserWatcher {
    public weak var delegate: BrowserWatcherDelegate?
    public private(set) var matcher = SiteMatcher(sites: [])
    public private(set) var current: BlockedTabEvent?
    /// Browsers that refused Apple Events; not asked again until the next climb.
    public private(set) var refused: Set<String> = []

    private let workspace: WorkspaceProviding
    private let scripting: BrowserTabScripting
    private var timer: Timer?
    private var checking = false

    public init(workspace: WorkspaceProviding, scripting: BrowserTabScripting = AppleScriptTabScripting()) {
        self.workspace = workspace
        self.scripting = scripting
    }

    public var isRunning: Bool { timer != nil }

    /// Starts (or updates) watching for these sites (the user's list, before alias expansion).
    public func start(sites: [String], interval: TimeInterval = 1) {
        matcher = SiteMatcher(sites: sites)
        guard timer == nil else { return }
        refused = []
        let t = Timer(timeInterval: interval, repeats: true) { [weak self] _ in
            MainActor.assumeIsolated { self?.check() }
        }
        t.tolerance = interval * 0.2
        RunLoop.main.add(t, forMode: .common)
        timer = t
        check()
    }

    public func stop() {
        timer?.invalidate()
        timer = nil
        if current != nil { current = nil; delegate?.browserWatcherDidLeaveBlockedTab(self) }
    }

    /// Closes the blocked tab the panel is covering.
    public func closeCurrentTab() {
        guard let c = current else { return }
        scripting.closeFrontTab(of: c.browser)
        current = nil
    }

    /// One check: reads the front tab off the main thread, then reports on it.
    public func check() {
        guard !checking, !matcher.isEmpty else { return }
        guard let app = workspace.frontmostApp, let browser = BrowserKind.forBundleID(app.bundleIdentifier),
              !refused.contains(browser.bundleID) else {
            // Summit's own panel is frontmost-key but never frontmost app, so
            // another app in front means the user left the browser.
            leave()
            return
        }
        checking = true
        let scripting = self.scripting
        Task.detached(priority: .userInitiated) {
            let result = scripting.frontURL(of: browser)
            await MainActor.run { self.finish(result, browser: browser, app: app) }
        }
    }

    /// Applies a script result (also the entry point for tests).
    func finish(_ result: Result<String, BrowserScriptError>, browser: BrowserKind, app: RunningApp) {
        checking = false
        switch result {
        case .failure(.notPermitted):
            refused.insert(browser.bundleID)
            delegate?.browserWatcher(self, notPermittedFor: browser)
            leave()
        case .failure:
            break // a transient failure (the browser is busy or quitting): keep the last state
        case .success(let address):
            guard let site = matcher.site(forAddress: address) else { return leave() }
            let event = BlockedTabEvent(site: site, address: address, browser: browser, app: app,
                                        windowFrame: workspace.frontWindowFrame(of: app))
            if current?.site == site, current?.app.processIdentifier == app.processIdentifier { return }
            current = event
            delegate?.browserWatcher(self, didFind: event)
        }
    }

    private func leave() {
        guard current != nil else { return }
        current = nil
        delegate?.browserWatcherDidLeaveBlockedTab(self)
    }
}
