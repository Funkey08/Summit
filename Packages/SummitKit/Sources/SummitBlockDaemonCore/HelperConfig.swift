import Foundation

/// Fixed facts about the website-blocking helper, shared by the daemon, the
/// app-side client and the installer.
public enum HelperConstants {
    /// The helper's version, written into its status file.
    public static let version = "1.1.0"
    /// launchd label, helper binary name and plist name.
    public static let label = "com.summit.blockd"
    /// The pf anchor that holds Summit's rules.
    public static let anchorName = "com.summit.block"
    /// The pf table of blocked addresses inside the anchor.
    public static let tableName = "summit_block"

    /// Largest request file the daemon reads, bytes.
    public static let maxRequestBytes = 64 * 1024
    /// Most domains a plan may hold (before www variants).
    public static let maxDomains = 1000
    /// Most addresses the pf table may hold.
    public static let maxAddresses = 8192
    /// Longest a plan may last from the moment a request arrives (12 h): a typo
    /// cannot lock the Mac for days. Sessions are capped at 10 h by SummitCore.
    public static let maxPlanDurationMs: Double = 12 * 3600 * 1000
    /// Most request files handled in one pass over the inbox.
    public static let maxRequestsPerPass = 16
    /// How often the daemon re-checks expiry, re-resolves addresses and repairs files.
    public static let refreshIntervalSeconds = 60
    /// How far the wall clock may sit before a plan's `acceptedAt` before the
    /// helper decides the clock was moved back and drops the plan.
    public static let clockSkewMs: Double = 5 * 60 * 1000
    /// Most `pfctl -k` calls in one pass (each can take a moment; the queue must stay responsive).
    public static let maxStateKillsPerPass = 64
    /// Version of the rules that decide which addresses go into pf. State saved
    /// under an older policy has its addresses dropped and re-resolved.
    public static let pfPolicyVersion = 2

    /// Sites with their own address space, the only ones whose addresses go into
    /// the pf table (pf also cuts connections that were open before the climb).
    /// Everything else is blocked by /etc/hosts only: Google (YouTube) and
    /// Akamai-hosted sites (TikTok, LinkedIn, ...) share front-end addresses with
    /// unrelated services, so tabling them cut off Docs, Drive and Calendar.
    /// Matching covers subdomains (`www.facebook.com`, `static.xx.fbcdn.net`).
    public static let pfSafeDomains: [String] = [
        "facebook.com", "fbcdn.net", "fb.com", "messenger.com",
        "instagram.com", "cdninstagram.com", "threads.net", "threads.com",
    ]

    /// True when `host` is a pf-safe domain or one of its subdomains.
    public static func isPFSafe(_ host: String) -> Bool {
        pfSafeDomains.contains { host == $0 || host.hasSuffix("." + $0) }
    }

    /// Domains whose current addresses are never put in the pf table, so shared
    /// front ends (one IP serving YouTube and Google Search, for example) are not
    /// cut off together with a blocked site. A best-effort guard, not a guarantee.
    public static let pfCollateralGuard: [String] = [
        "google.com", "www.google.com", "accounts.google.com", "mail.google.com", "docs.google.com",
        "apple.com", "www.apple.com", "icloud.com", "www.icloud.com",
        "microsoft.com", "login.microsoftonline.com", "github.com", "zoom.us",
    ]
}

/// Every filesystem location the helper reads or writes. Injected everywhere so
/// tests (and `summit-blockd --sandbox`) never touch the real system files.
public struct HelperPaths: Sendable, Equatable, Codable {
    public var hosts: URL
    public var pfConf: URL
    public var pfAnchorFile: URL
    /// Root-owned directory holding the state and status files.
    public var supportDir: URL
    /// User-owned directory the app drops request files into.
    public var inbox: URL
    /// Root-only daemon state (the active plan, the pf token).
    public var stateFile: URL
    /// World-readable status for the app.
    public var statusFile: URL
    public var helperBinary: URL
    public var launchDaemonPlist: URL
    public var logFile: URL

    public init(hosts: URL, pfConf: URL, pfAnchorFile: URL, supportDir: URL, inbox: URL, stateFile: URL,
                statusFile: URL, helperBinary: URL, launchDaemonPlist: URL, logFile: URL) {
        self.hosts = hosts; self.pfConf = pfConf; self.pfAnchorFile = pfAnchorFile; self.supportDir = supportDir
        self.inbox = inbox; self.stateFile = stateFile; self.statusFile = statusFile; self.helperBinary = helperBinary
        self.launchDaemonPlist = launchDaemonPlist; self.logFile = logFile
    }

    /// The real locations on a Mac.
    public static let system = HelperPaths(root: URL(fileURLWithPath: "/"))

    /// The same layout under another root (a temp directory in tests, a sandbox for dry runs).
    public init(root: URL) {
        func p(_ path: String) -> URL { root.appendingPathComponent(path) }
        let support = p("Library/Application Support/SummitBlock")
        self.init(
            hosts: p("etc/hosts"),
            pfConf: p("etc/pf.conf"),
            pfAnchorFile: p("etc/pf.anchors/\(HelperConstants.anchorName)"),
            supportDir: support,
            inbox: support.appendingPathComponent("inbox"),
            stateFile: support.appendingPathComponent("state.json"),
            statusFile: support.appendingPathComponent("status.json"),
            helperBinary: p("Library/PrivilegedHelperTools/\(HelperConstants.label)"),
            launchDaemonPlist: p("Library/LaunchDaemons/\(HelperConstants.label).plist"),
            logFile: p("var/log/summit-blockd.log")
        )
    }
}

extension HelperPaths {
    /// A copy of the state file, read when state.json is unreadable.
    public var stateBackupFile: URL { stateFile.deletingLastPathComponent().appendingPathComponent(stateFile.lastPathComponent + ".bak") }
}

/// Milliseconds since 1970, like `Session.startedAt`.
public func currentTimeMs() -> Double { Date().timeIntervalSince1970 * 1000 }
