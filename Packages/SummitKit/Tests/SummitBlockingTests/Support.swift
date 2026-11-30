import Foundation
import Testing
@testable import SummitBlockDaemonCore

/// Records commands instead of running them; `pfctl -E` answers with a token.
final class FakeRunner: CommandRunner, @unchecked Sendable {
    private let lock = NSLock()
    private var _commands: [Command] = []
    var pfDisabled = false

    var commands: [Command] { lock.lock(); defer { lock.unlock() }; return _commands }

    func run(_ command: Command) -> CommandResult {
        lock.lock(); _commands.append(command); let disabled = pfDisabled; lock.unlock()
        if command == SystemCommands.enablePF { return CommandResult(status: 0, stderr: "No ALTQ support in kernel\npf enabled\nToken : 424242\n") }
        if command == SystemCommands.pfInfo { return CommandResult(status: 0, stdout: disabled ? "Status: Disabled\n" : "Status: Enabled for 0 days\n") }
        return CommandResult(status: 0)
    }

    func reset() { lock.lock(); _commands = []; lock.unlock() }
}

/// Returns fixed addresses per host name.
struct FakeResolver: AddressResolver {
    var table: [String: [String]]
    func addresses(for hostnames: [String]) -> [String] { hostnames.flatMap { table[$0] ?? [] } }
}

/// A settable clock (ms).
final class Clock: @unchecked Sendable {
    private let lock = NSLock()
    private var t: Double
    init(_ t: Double) { self.t = t }
    var now: Double { lock.lock(); defer { lock.unlock() }; return t }
    func set(_ v: Double) { lock.lock(); t = v; lock.unlock() }
    func advance(minutes: Double) { set(now + minutes * 60_000) }
}

/// A temp directory laid out like the system, deleted by `cleanup()`.
struct Sandbox {
    let root: URL
    let paths: HelperPaths
    static let hostsOriginal = Data("##\n# Host Database\n##\n127.0.0.1\tlocalhost\n255.255.255.255\tbroadcasthost\n::1             localhost\n10.0.0.5 nas.home # mine\n".utf8)
    static let pfConfOriginal = Data("scrub-anchor \"com.apple/*\"\nnat-anchor \"com.apple/*\"\nrdr-anchor \"com.apple/*\"\ndummynet-anchor \"com.apple/*\"\nanchor \"com.apple/*\"\nload anchor \"com.apple\" from \"/etc/pf.anchors/com.apple\"\n".utf8)

    init() throws {
        root = FileManager.default.temporaryDirectory.appendingPathComponent("summit-block-tests-\(UUID().uuidString)")
        paths = HelperPaths(root: root)
        let fm = FileManager.default
        try fm.createDirectory(at: paths.hosts.deletingLastPathComponent(), withIntermediateDirectories: true)
        try fm.createDirectory(at: paths.pfAnchorFile.deletingLastPathComponent(), withIntermediateDirectories: true)
        try fm.createDirectory(at: paths.inbox, withIntermediateDirectories: true)
        try Self.hostsOriginal.write(to: paths.hosts)
        try Self.pfConfOriginal.write(to: paths.pfConf)
    }

    func cleanup() { try? FileManager.default.removeItem(at: root) }

    var hosts: Data { (try? Data(contentsOf: paths.hosts)) ?? Data() }
    var pfConf: Data { (try? Data(contentsOf: paths.pfConf)) ?? Data() }
    var anchor: String { (try? String(contentsOf: paths.pfAnchorFile, encoding: .utf8)) ?? "" }

    func status() throws -> HelperStatus {
        try JSONDecoder().decode(HelperStatus.self, from: Data(contentsOf: paths.statusFile))
    }

    @discardableResult
    func drop(_ request: BlockRequest, name: String = "r.json") throws -> URL {
        try drop(JSONEncoder().encode(request), name: name)
    }

    @discardableResult
    func drop(_ data: Data, name: String = "r.json") throws -> URL {
        let url = paths.inbox.appendingPathComponent(name)
        try data.write(to: url)
        return url
    }
}

let t0: Double = 1_800_000_000_000
let minute: Double = 60_000

func request(_ domains: [String], ends: Double, id: String = "req-1", climb: String = "climb-1", starts: Double = t0) -> BlockRequest {
    BlockRequest(requestId: id, climbId: climb, startsAt: starts, endsAt: ends, domains: domains)
}

func validated(_ domains: [String], ends: Double, now: Double = t0) throws -> ValidatedRequest {
    try RequestValidator.validate(request(domains, ends: ends), now: now).get()
}
