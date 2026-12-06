import Foundation
import Testing
@testable import SummitBlockDaemonCore

@Suite("Block daemon (temp dir, fake commands)")
struct DaemonTests {
    let resolver = FakeResolver(table: fakeDNS)

    func makeDaemon(_ box: Sandbox, _ runner: FakeRunner, _ clock: Clock, boot: Double = 1000) -> BlockDaemon {
        BlockDaemon(paths: box.paths, runner: runner, resolver: resolver, now: { clock.now }, bootTime: { boot })
    }

    @Test func requestBlocksThenExpiresAndRestoresEverything() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        #expect(box.hosts == Sandbox.hostsOriginal)

        runner.states = "ALL tcp 192.168.1.2:50000 -> 157.240.1.35:443       ESTABLISHED:ESTABLISHED\n"
        let file = try box.drop(request(["reddit.com", "facebook.com"], ends: t0 + 2 * minute))
        let receipts = d.processInbox()
        #expect(receipts.map(\.outcome) == [.started])
        #expect(!FileManager.default.fileExists(atPath: file.path), "request file is consumed")

        let hosts = String(decoding: box.hosts, as: UTF8.self)
        for h in ["reddit.com", "www.reddit.com", "redd.it", "www.redd.it", "redditmedia.com", "facebook.com", "www.facebook.com", "fbcdn.net"] {
            #expect(hosts.contains("0.0.0.0 \(h)\n") && hosts.contains(":: \(h)\n"), "\(h)")
        }
        #expect(box.hosts.prefix(Sandbox.hostsOriginal.count) == Sandbox.hostsOriginal)
        // Only Meta's own addresses reach pf; Reddit is blocked by hosts alone.
        #expect(box.anchor.contains("157.240.1.35") && box.anchor.contains("2a03:2880:f12f:83:face:b00c:0:25de"))
        #expect(!box.anchor.contains("198.51.100.7"))
        #expect(!box.anchor.contains("0.0.0.0") && !box.anchor.contains("127.0.0.1"))
        #expect(!box.anchor.contains("151.101.") && !box.anchor.contains("162.159.") && !box.anchor.contains("2a04:") && !box.anchor.contains("2606:"))
        #expect(String(decoding: box.pfConf, as: UTF8.self).contains("anchor \"com.summit.block\""))
        let cmds = runner.commands
        #expect(cmds.contains(SystemCommands.enablePF))
        #expect(cmds.contains(SystemCommands.loadAnchor(file: box.paths.pfAnchorFile)))
        #expect(cmds.contains(SystemCommands.flushDNS[0]))
        // States are killed only for addresses that have some.
        #expect(cmds.contains(SystemCommands.killStates(to: "157.240.1.35")))
        #expect(!cmds.contains(SystemCommands.killStates(to: "157.240.1.36")))
        let status = try box.status()
        #expect(status.active?.climbId == "climb-1")
        #expect(status.pfEnabled)
        #expect(status.recentRequests.last?.requestId == "req-1")

        // Still blocked a minute later; the tick repairs a hosts file someone edited.
        clock.advance(minutes: 1)
        try Sandbox.hostsOriginal.write(to: box.paths.hosts)
        d.tick()
        #expect(String(decoding: box.hosts, as: UTF8.self).contains("0.0.0.0 reddit.com"))

        // After the end time: everything is lifted by the daemon itself.
        runner.reset()
        clock.advance(minutes: 1.01)
        d.tick()
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(box.anchor == PFRules.anchorRules(addresses: []))
        #expect(runner.commands.contains(SystemCommands.releasePF(token: "424242")))
        #expect(runner.commands.contains(SystemCommands.flushAnchor))
        #expect(try box.status().active == nil)
        #expect(try !box.status().pfEnabled)
        // pf.conf keeps the (now empty) anchor hook until uninstall.
        #expect(String(decoding: box.pfConf, as: UTF8.self).contains("anchor \"com.summit.block\""))
    }

    @Test func shrinkingRequestsDoNotUnblock() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["reddit.com", "x.com"], ends: t0 + 30 * minute))
        d.processInbox()
        clock.advance(minutes: 1)
        try box.drop(request(["x.com"], ends: t0 + 2 * minute, id: "req-2"))
        let r = d.processInbox()
        #expect(r.map(\.outcome) == [.unchanged])
        #expect(d.activePlan?.endsAt == t0 + 30 * minute)
        #expect(String(decoding: box.hosts, as: UTF8.self).contains("0.0.0.0 reddit.com"))
        // Adding and extending work.
        try box.drop(request(["tumblr.com"], ends: t0 + 40 * minute, id: "req-3"))
        #expect(d.processInbox().map(\.outcome) == [.merged])
        #expect(d.activePlan?.endsAt == t0 + 40 * minute)
        #expect(String(decoding: box.hosts, as: UTF8.self).contains("0.0.0.0 www.tumblr.com"))
    }

    @Test func rebootMidClimbResumesAndRebootAfterEndClears() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock, boot: 1000)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 30 * minute))
        d.processInbox()

        // Reboot: hosts was restored by hand, pf is off, a new boot time.
        try Sandbox.hostsOriginal.write(to: box.paths.hosts)
        clock.advance(minutes: 5)
        runner.reset()
        runner.pfDisabled = true
        let after = makeDaemon(box, runner, clock, boot: 2000)
        after.start()
        #expect(after.activePlan?.climbId == "climb-1")
        #expect(String(decoding: box.hosts, as: UTF8.self).contains("0.0.0.0 facebook.com"))
        #expect(runner.commands.contains(SystemCommands.enablePF), "stale pf token dropped and pf re-enabled")

        // Reboot after the end: the block is cleared at start.
        clock.advance(minutes: 60)
        let later = makeDaemon(box, FakeRunner(), clock, boot: 3000)
        later.start()
        #expect(later.activePlan == nil)
        #expect(box.hosts == Sandbox.hostsOriginal)
    }

    @Test func onlyPFSafeDomainsReachPFAndTheGuardStillApplies() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let d = makeDaemon(box, FakeRunner(), Clock(t0))
        d.start()
        try box.drop(request(["youtube.com", "tiktok.com", "facebook.com"], ends: t0 + 10 * minute))
        d.processInbox()
        for ip in ["157.240.1.35", "157.240.1.36", "157.240.1.37"] { #expect(box.anchor.contains(ip), "\(ip)") }
        // Google's and Akamai's shared front ends (YouTube, TikTok) stay out of pf;
        // a guard address or a Fastly address under a Meta name too.
        for ip in ["142.250.80.99", "142.250.80.100", "23.45.67.89", "142.250.80.46", "151.101.1.141"] {
            #expect(!box.anchor.contains(ip), "\(ip)")
        }
        let hosts = String(decoding: box.hosts, as: UTF8.self)
        #expect(hosts.contains("0.0.0.0 youtube.com") && hosts.contains("0.0.0.0 tiktok.com"))
    }

    @Test func aHostsOnlyPlanNeverTouchesPF() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner()
        let d = makeDaemon(box, runner, Clock(t0))
        d.start()
        try box.drop(request(["youtube.com", "reddit.com"], ends: t0 + 10 * minute))
        #expect(d.processInbox().map(\.outcome) == [.started])
        #expect(String(decoding: box.hosts, as: UTF8.self).contains("0.0.0.0 www.youtube.com"))
        #expect(!runner.commands.contains(SystemCommands.enablePF))
        #expect(box.pfConf == Sandbox.pfConfOriginal)
        #expect(try !box.status().pfEnabled)
        #expect(try box.status().blockedAddressCount == 0)
    }

    @Test func hostileFilesAreRejectedAndChangeNothing() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        runner.reset()
        // Symlink to a root-only file.
        let secret = box.root.appendingPathComponent("secret.json")
        try JSONEncoder().encode(request(["reddit.com"], ends: t0 + minute)).write(to: secret)
        try FileManager.default.createSymbolicLink(at: box.paths.inbox.appendingPathComponent("a-link.json"), withDestinationURL: secret)
        // Oversize, garbage, injection, unknown key.
        try box.drop(Data(repeating: 0x7B, count: HelperConstants.maxRequestBytes + 10), name: "b-big.json")
        try box.drop(Data("\u{0}\u{1}garbage".utf8), name: "c-garbage.json")
        try box.drop(request(["evil.com\n1.2.3.4 bank.com"], ends: t0 + minute, id: "inj"), name: "d-inject.json")
        try box.drop(Data(#"{"version":1,"requestId":"u","climbId":"c","startsAt":1,"endsAt":1800000060000,"domains":["x.com"],"endsAtOverride":0}"#.utf8), name: "e-unknown.json")
        // A directory pretending to be a request.
        try FileManager.default.createDirectory(at: box.paths.inbox.appendingPathComponent("f-dir.json"), withIntermediateDirectories: false)

        let receipts = d.processInbox()
        #expect(receipts.count == 6)
        #expect(receipts.allSatisfy { $0.outcome == .rejected })
        #expect(receipts.first { $0.requestId == "inj" }?.detail == "invalid domain at index 0")
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(d.activePlan == nil)
        #expect(!runner.commands.contains(SystemCommands.enablePF))
        #expect(FileManager.default.fileExists(atPath: secret.path), "the symlink target is untouched")
    }

    @Test func passEachRequestOnceAndLimitThePass() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let d = makeDaemon(box, FakeRunner(), Clock(t0))
        d.start()
        for i in 0..<(HelperConstants.maxRequestsPerPass + 3) {
            try box.drop(request(["d\(i).com"], ends: t0 + 10 * minute, id: "r\(i)"), name: String(format: "%03d.json", i))
        }
        try box.drop(Data("ignored".utf8), name: ".hidden.json")
        #expect(d.processInbox().count == HelperConstants.maxRequestsPerPass)
        #expect(d.processInbox().count == 3)
        #expect(d.processInbox().isEmpty)
        #expect(d.activePlan?.domains.count == HelperConstants.maxRequestsPerPass + 3)
    }

    @Test func uninstallCleanupRestoresHostsAndPFConfByteForByte() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["reddit.com", "facebook.com"], ends: t0 + 30 * minute))
        d.processInbox()
        #expect(box.pfConf != Sandbox.pfConfOriginal)

        let cleaner = makeDaemon(box, runner, clock)
        #expect(cleaner.cleanupForUninstall())
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(box.pfConf == Sandbox.pfConfOriginal)
        #expect(!FileManager.default.fileExists(atPath: box.paths.pfAnchorFile.path))
        #expect(runner.commands.contains(SystemCommands.reloadMainRuleset(conf: box.paths.pfConf)))
        #expect(runner.commands.contains(SystemCommands.releasePF(token: "424242")))
    }

    @Test func stateFileIsPrivateAndStatusIsReadable() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let d = makeDaemon(box, FakeRunner(), Clock(t0))
        d.start()
        let fm = FileManager.default
        #expect((try fm.attributesOfItem(atPath: box.paths.stateFile.path)[.posixPermissions] as? Int) == 0o600)
        #expect((try fm.attributesOfItem(atPath: box.paths.statusFile.path)[.posixPermissions] as? Int) == 0o644)
        #expect(try box.status().helperVersion == HelperConstants.version)
    }
}
