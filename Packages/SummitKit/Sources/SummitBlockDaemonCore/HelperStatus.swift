import Foundation

/// The outcome of one request file, echoed in the status file.
public struct RequestReceipt: Codable, Sendable, Equatable {
    public enum Outcome: String, Codable, Sendable {
        case started, merged, replaced, ended, unchanged, ignored, rejected
    }
    /// Nil when the file could not be decoded far enough to read its id.
    public var requestId: String?
    public var outcome: Outcome
    public var detail: String
    /// Milliseconds since 1970.
    public var at: Double

    public init(requestId: String?, outcome: Outcome, detail: String, at: Double) {
        self.requestId = requestId; self.outcome = outcome; self.detail = detail; self.at = at
    }
}

/// The helper's world-readable status file, read by the app.
public struct HelperStatus: Codable, Sendable, Equatable {
    public var helperVersion: String
    /// Milliseconds since 1970 of the last write (a heartbeat: refreshed every minute).
    public var updatedAt: Double
    /// The plan being enforced, nil when idle.
    public var active: ActivePlan?
    /// The most recent requests, newest last (at most 10).
    public var recentRequests: [RequestReceipt]
    /// Whether Summit holds a pf enable reference.
    public var pfEnabled: Bool
    public var blockedAddressCount: Int
    public var lastError: String?

    public init(helperVersion: String = HelperConstants.version, updatedAt: Double, active: ActivePlan?,
                recentRequests: [RequestReceipt] = [], pfEnabled: Bool = false, blockedAddressCount: Int = 0,
                lastError: String? = nil) {
        self.helperVersion = helperVersion; self.updatedAt = updatedAt; self.active = active
        self.recentRequests = recentRequests; self.pfEnabled = pfEnabled
        self.blockedAddressCount = blockedAddressCount; self.lastError = lastError
    }

    public func receipt(for requestId: String) -> RequestReceipt? {
        recentRequests.last { $0.requestId == requestId }
    }
}

/// Root-only daemon state, persisted so a reboot mid-climb resumes the block.
/// Decoding is lenient (missing keys take defaults), so state written by an
/// older helper survives an update mid-climb.
public struct DaemonState: Codable, Sendable, Equatable {
    public var plan: ActivePlan?
    /// Token from `pfctl -E`, released when the plan ends.
    public var pfToken: String?
    /// Addresses in the pf table. They only grow during a plan (DNS rotates).
    public var addresses: [String]
    public var recentRequests: [RequestReceipt]
    /// Boot time (s since 1970) when the state was last loaded, to drop a stale pf token.
    public var bootTime: Double?
    /// ``HelperConstants/pfPolicyVersion`` the addresses were chosen under (nil: 1.0).
    public var pfPolicy: Int?
    /// The anchor may still hold rules in pf (a flush has not succeeded since rules were loaded).
    public var anchorLoaded: Bool
    /// Failed `pfctl -X` attempts for the current token; the token is dropped after a few.
    public var releaseFailures: Int

    public init(plan: ActivePlan? = nil, pfToken: String? = nil, addresses: [String] = [], recentRequests: [RequestReceipt] = [],
                bootTime: Double? = nil, pfPolicy: Int? = HelperConstants.pfPolicyVersion, anchorLoaded: Bool = false,
                releaseFailures: Int = 0) {
        self.plan = plan; self.pfToken = pfToken; self.addresses = addresses; self.recentRequests = recentRequests
        self.bootTime = bootTime; self.pfPolicy = pfPolicy; self.anchorLoaded = anchorLoaded
        self.releaseFailures = releaseFailures
    }

    enum CodingKeys: String, CodingKey {
        case plan, pfToken, addresses, recentRequests, bootTime, pfPolicy, anchorLoaded, releaseFailures
    }

    public init(from decoder: Decoder) throws {
        let c = try decoder.container(keyedBy: CodingKeys.self)
        plan = try c.decodeIfPresent(ActivePlan.self, forKey: .plan)
        pfToken = try c.decodeIfPresent(String.self, forKey: .pfToken)
        addresses = try c.decodeIfPresent([String].self, forKey: .addresses) ?? []
        recentRequests = try c.decodeIfPresent([RequestReceipt].self, forKey: .recentRequests) ?? []
        bootTime = try c.decodeIfPresent(Double.self, forKey: .bootTime)
        pfPolicy = try c.decodeIfPresent(Int.self, forKey: .pfPolicy)
        // A 1.0 state with addresses had rules loaded.
        anchorLoaded = try c.decodeIfPresent(Bool.self, forKey: .anchorLoaded) ?? !addresses.isEmpty
        releaseFailures = try c.decodeIfPresent(Int.self, forKey: .releaseFailures) ?? 0
    }
}

/// Small file helpers with the safety checks the daemon needs.
public enum SafeFile {
    public enum ReadError: Error, Equatable { case notFound, notRegularFile, tooLarge(Int), unreadable }

    /// Reads a file that an unprivileged user controls: refuses symlinks
    /// (O_NOFOLLOW), anything but a regular file, and files over `maxBytes`.
    public static func readUntrusted(_ url: URL, maxBytes: Int) -> Result<Data, ReadError> {
        let fd = open(url.path, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        guard fd >= 0 else { return .failure(errno == ENOENT ? .notFound : (errno == ELOOP ? .notRegularFile : .unreadable)) }
        defer { close(fd) }
        var st = stat()
        guard fstat(fd, &st) == 0 else { return .failure(.unreadable) }
        guard (st.st_mode & S_IFMT) == S_IFREG else { return .failure(.notRegularFile) }
        guard st.st_size <= off_t(maxBytes) else { return .failure(.tooLarge(Int(st.st_size))) }
        var data = Data()
        var buf = [UInt8](repeating: 0, count: 16 * 1024)
        while true {
            let n = read(fd, &buf, buf.count)
            if n < 0 { return .failure(.unreadable) }
            if n == 0 { break }
            data.append(contentsOf: buf[0..<n])
            if data.count > maxBytes { return .failure(.tooLarge(data.count)) }
        }
        return .success(data)
    }

    /// Writes atomically and sets the POSIX permissions.
    public static func write(_ data: Data, to url: URL, permissions: Int) throws {
        try FileManager.default.createDirectory(at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
        try data.write(to: url, options: .atomic)
        try FileManager.default.setAttributes([.posixPermissions: permissions], ofItemAtPath: url.path)
    }
}

/// The kernel's boot time, seconds since 1970 (sysctl kern.boottime).
public func systemBootTimeSeconds() -> Double {
    var tv = timeval()
    var size = MemoryLayout<timeval>.stride
    var mib: [Int32] = [CTL_KERN, KERN_BOOTTIME]
    guard sysctl(&mib, 2, &tv, &size, nil, 0) == 0 else { return 0 }
    return Double(tv.tv_sec) + Double(tv.tv_usec) / 1_000_000
}
