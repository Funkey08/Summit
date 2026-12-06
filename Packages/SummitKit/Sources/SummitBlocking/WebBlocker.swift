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

    /// The installed helper is older than the one this build of Summit bundles
    /// (fixes in the helper only arrive through "Update the helper").
    public var isOutdated: Bool {
        guard isInstalled, let version else { return false }
        return version != HelperConstants.version
    }

    public static let notInstalled = WebBlockerStatus(isInstalled: false, isRunning: false, version: nil,
                                                      activePlan: nil, recentRequests: [], lastError: nil)
}

public enum WebBlockerError: Error, Equatable, CustomStringConvertible {
    case notInstalled
    case planAlreadyEnded
    case noDomains
    case badClimbId
    case writeFailed(String)
    case timedOut

    public var description: String {
        switch self {
        case .notInstalled: return "the website-blocking helper is not installed"
        case .planAlreadyEnded: return "the plan's end time has passed"
        case .noDomains: return "the plan has no domains"
        case .badClimbId: return "invalid climb id"
        case .writeFailed(let why): return "could not hand the plan to the helper: \(why)"
        case .timedOut: return "the helper did not answer in time"
        }
    }
}

/// System-wide website blocking for a climb. Implementations enforce the end
/// time themselves and only ever let a running climb's block grow; a plan with
/// another climb id replaces it, and `end(climbId:)` lifts it early. Today:
/// ``HostsPFWebBlocker`` (root helper); later an `NEFilterDataProvider`
/// system extension behind the same protocol.
public protocol WebBlocker: Sendable {
    /// Human-readable name of the mechanism.
    var name: String { get }
    func status() -> WebBlockerStatus
    /// Hands a plan to the blocker. Returns a request id to match the outcome in `status()`.
    @discardableResult func block(_ plan: BlockPlan) throws -> String
    /// The climb ended early (the user turned back): lift its block now. A no-op
    /// unless `climbId` is the climb being enforced. Returns a request id.
    @discardableResult func end(climbId: String) throws -> String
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
        try send(plan.webRequest(requestId: requestId))
        return requestId
    }

    @discardableResult
    public func end(climbId: String) throws -> String {
        guard FileManager.default.fileExists(atPath: paths.inbox.path) else { throw WebBlockerError.notInstalled }
        guard RequestValidator.isSafeLabel(climbId, maxLength: 200) else { throw WebBlockerError.badClimbId }
        let requestId = UUID().uuidString.lowercased()
        try send(BlockRequest.end(requestId: requestId, climbId: climbId))
        return requestId
    }

    /// Writes a request into the inbox under a hidden name, then renames it,
    /// so the helper never reads half a file.
    private func send(_ request: BlockRequest) throws {
        let data: Data
        do { data = try JSONEncoder().encode(request) } catch {
            throw WebBlockerError.writeFailed(error.localizedDescription)
        }
        let tmp = paths.inbox.appendingPathComponent(".\(request.requestId).tmp")
        let final = paths.inbox.appendingPathComponent("\(Int64(now()))-\(request.requestId).json")
        do {
            try data.write(to: tmp, options: .withoutOverwriting)
            try FileManager.default.moveItem(at: tmp, to: final)
        } catch {
            try? FileManager.default.removeItem(at: tmp)
            throw WebBlockerError.writeFailed(error.localizedDescription)
        }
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
