import Foundation
import Testing
@testable import SummitBlockDaemonCore

/// Records commands instead of running them; `pfctl -E` answers with a token.
final class FakeRunner: CommandRunner, @unchecked Sendable {
    private let lock = NSLock()
    private var _commands: [Command] = []
    var pfDisabled = false
    /// Whether `pfctl -s Anchors` lists Summit's anchor.
    var anchorListed = true
    /// `pfctl -s states` output.
    var states = ""
    /// Commands that fail (status 1).
    var failing: [Command] = []
    /// Called before each command is answered.
    var onRun: (@Sendable (Command) -> Void)?

    var commands: [Command] { lock.lock(); defer { lock.unlock() }; return _commands }

    func run(_ command: Command) -> CommandResult {
        lock.lock()
        _commands.append(command)
        let disabled = pfDisabled, listed = anchorListed, st = states, fails = failing.contains(command), hook = onRun
        lock.unlock()
        hook?(command)
        if fails { return CommandResult(status: 1, stderr: "fake failure") }
        if command == SystemCommands.enablePF { return CommandResult(status: 0, stderr: "No ALTQ support in kernel\npf enabled\nToken : 424242\n") }
        if command == SystemCommands.pfInfo { return CommandResult(status: 0, stdout: disabled ? "Status: Disabled\n" : "Status: Enabled for 0 days\n") }
        if command == SystemCommands.showAnchors { return CommandResult(status: 0, stdout: listed ? "  com.apple\n  com.summit.block\n" : "  com.apple\n") }
        if command == SystemCommands.showStates { return CommandResult(status: 0, stdout: st) }
        return CommandResult(status: 0)
    }

    func count(_ c: Command) -> Int { commands.filter { $0 == c }.count }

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

func endRequest(climb: String = "climb-1", id: String = "end-1") -> BlockRequest {
    BlockRequest.end(requestId: id, climbId: climb)
}

/// Addresses for the fake resolver. Meta's are pf-safe; everything else is hosts-only.
let fakeDNS: [String: [String]] = [
    "reddit.com": ["198.51.100.7", "2001:db8:5::7"],
    "www.reddit.com": ["198.51.100.7"],
    "redditmedia.com": ["151.101.1.140", "2a04:4e42::396", "162.159.140.229", "2606:4700::6810:1"],
    "x.com": ["104.244.42.1"],
    "google.com": ["142.250.80.46"],
    "redd.it": ["0.0.0.0", "127.0.0.1"],
    "youtube.com": ["142.250.80.46", "142.250.80.99"],
    "googlevideo.com": ["142.250.80.100"],
    "tiktok.com": ["23.45.67.89"],
    "facebook.com": ["157.240.1.35", "2a03:2880:f12f:83:face:b00c:0:25de"],
    "www.facebook.com": ["157.240.1.35"],
    // A Fastly address and a Google-guard address under Meta names: both stay out of pf.
    "fbcdn.net": ["157.240.1.36", "151.101.1.141"],
    "messenger.com": ["142.250.80.46", "157.240.1.37"],
    // A loopback answer must never reach pf.
    "fb.com": ["127.0.0.1"],
    "instagram.com": ["157.240.2.174"],
]

func validated(_ domains: [String], ends: Double, now: Double = t0) throws -> ValidatedRequest {
    try RequestValidator.validate(request(domains, ends: ends), now: now).get()
}
