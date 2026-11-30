import Foundation
import SummitBlockDaemonCore

/// What a website blocker reports.
public struct WebBlockerStatus: Sendable, Equatable {
    /// The blocker's system component is installed (helper binary + launchd plist, or later the filter).
    public var isInstalled: Bool
    /// The helper answered recently (its status heartbeat is fresh).
    public var isRunning: Bool
    public var version: String?
    /// The plan being enforced, as the helper sees it.
    public var activePlan: ActivePlan?
    public var recentRequests: [RequestReceipt]
    public var lastError: String?

    public static let notInstalled = WebBlockerStatus(isInstalled: false, isRunning: false, version: nil,
                                                      activePlan: nil, recentRequests: [], lastError: nil)
}

public enum WebBlockerError: Error, Equatable, CustomStringConvertible {
    case notInstalled
    case planAlreadyEnded
    case noDomains
    case writeFailed(String)
    case timedOut

    public var description: String {
        switch self {
        case .notInstalled: return "the website-blocking helper is not installed"
        case .planAlreadyEnded: return "the plan's end time has passed"
        case .noDomains: return "the plan has no domains"
        case .writeFailed(let why): return "could not hand the plan to the helper: \(why)"
        case .timedOut: return "the helper did not answer in time"
        }
    }
}

/// System-wide website blocking for a climb. Implementations enforce the end
/// time themselves and only ever let a running block grow. Today:
/// ``HostsPFWebBlocker`` (root helper); later an `NEFilterDataProvider`
/// system extension behind the same protocol.
public protocol WebBlocker: Sendable {
    /// Human-readable name of the mechanism.
    var name: String { get }
    func status() -> WebBlockerStatus
    /// Hands a plan to the blocker. Returns a request id to match the outcome in `status()`.
    @discardableResult func block(_ plan: BlockPlan) throws -> String
}

/// Client of `summit-blockd`: writes request files into the helper's inbox and
/// reads its status file. Never needs privileges itself.
public struct HostsPFWebBlocker: WebBlocker {
    public let paths: HelperPaths
    /// A status older than this (ms) means the helper is not running (it writes every 60 s).
    public var staleAfterMs: Double = 3 * 60 * 1000
    private let now: @Sendable () -> Double

    public init(paths: HelperPaths = .system, now: @escaping @Sendable () -> Double = currentTimeMs) {
        self.paths = paths
        self.now = now
    }

    public var name: String { "Summit helper (/etc/hosts + pf)" }

    public var isInstalled: Bool {
        let fm = FileManager.default
        return fm.fileExists(atPath: paths.helperBinary.path) && fm.fileExists(atPath: paths.launchDaemonPlist.path)
    }

    public func readStatus() -> HelperStatus? {
        guard case .success(let data) = SafeFile.readUntrusted(paths.statusFile, maxBytes: 1 << 20) else { return nil }
        return try? JSONDecoder().decode(HelperStatus.self, from: data)
    }

    public func status() -> WebBlockerStatus {
        let s = readStatus()
        guard isInstalled || s != nil else { return .notInstalled }
        let t = now()
        return WebBlockerStatus(
            isInstalled: isInstalled,
            isRunning: s.map { t - $0.updatedAt < staleAfterMs } ?? false,
            version: s?.helperVersion,
            activePlan: s?.active.flatMap { $0.isActive(at: t) ? $0 : nil },
            recentRequests: s?.recentRequests ?? [],
            lastError: s?.lastError
        )
    }

    @discardableResult
    public func block(_ plan: BlockPlan) throws -> String {
        guard FileManager.default.fileExists(atPath: paths.inbox.path) else { throw WebBlockerError.notInstalled }
        guard plan.isActive(at: now()) else { throw WebBlockerError.planAlreadyEnded }
        guard !plan.domains.isEmpty else { throw WebBlockerError.noDomains }
        let requestId = UUID().uuidString.lowercased()
        let data: Data
        do { data = try JSONEncoder().encode(plan.webRequest(requestId: requestId)) } catch {
            throw WebBlockerError.writeFailed(error.localizedDescription)
        }
        // Write under a hidden name, then rename, so the helper never reads half a file.
        let tmp = paths.inbox.appendingPathComponent(".\(requestId).tmp")
        let final = paths.inbox.appendingPathComponent("\(Int64(now()))-\(requestId).json")
        do {
            try data.write(to: tmp, options: .withoutOverwriting)
            try FileManager.default.moveItem(at: tmp, to: final)
        } catch {
            try? FileManager.default.removeItem(at: tmp)
            throw WebBlockerError.writeFailed(error.localizedDescription)
        }
        return requestId
    }

    /// Polls the status file until the helper reports on `requestId`.
    public func waitForReceipt(_ requestId: String, timeout: TimeInterval = 10) throws -> RequestReceipt {
        let deadline = Date().addingTimeInterval(timeout)
        while Date() < deadline {
            if let r = readStatus()?.receipt(for: requestId) { return r }
            Thread.sleep(forTimeInterval: 0.25)
        }
        throw WebBlockerError.timedOut
    }
}
