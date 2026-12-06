import Foundation
import Testing
@testable import SummitBlockDaemonCore

/// End early, replace on a new climb, the length cap, and the audit fixes
/// (idle reconcile, clock moved back, SIGTERM, state backup, anchor re-assert).
@Suite("Block daemon lifecycle (temp dir, fake commands)")
struct HelperLifecycleTests {
    func makeDaemon(_ box: Sandbox, _ runner: FakeRunner, _ clock: Clock, boot: Double = 1000) -> BlockDaemon {
        BlockDaemon(paths: box.paths, runner: runner, resolver: FakeResolver(table: fakeDNS), now: { clock.now }, bootTime: { boot })
    }

    func hosts(_ box: Sandbox) -> String { String(decoding: box.hosts, as: UTF8.self) }

    // MARK: - End early

    @Test func endForTheActiveClimbLiftsEverythingAtOnce() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["reddit.com", "facebook.com"], ends: t0 + 60 * minute))
        d.processInbox()
        #expect(box.anchor.contains("157.240.1.35"))

        clock.advance(minutes: 5)
        runner.reset()
        try box.drop(endRequest(climb: "climb-1"))
        let r = d.processInbox()
        #expect(r.map(\.outcome) == [.ended])
        #expect(r.first?.requestId == "end-1")
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(box.anchor == PFRules.anchorRules(addresses: []))
        #expect(runner.commands.contains(SystemCommands.flushAnchor))
        #expect(runner.commands.contains(SystemCommands.releasePF(token: "424242")))
        #expect(runner.commands.contains(SystemCommands.flushDNS[0]) && runner.commands.contains(SystemCommands.flushDNS[1]))
        let status = try box.status()
        #expect(status.active == nil && !status.pfEnabled && status.blockedAddressCount == 0)
        #expect(status.receipt(for: "end-1")?.outcome == .ended)
        #expect(d.nextDeadline == nil)
    }

    @Test func endForAnotherClimbOrWhenIdleChangesNothing() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(endRequest(climb: "climb-1", id: "e0"))
        #expect(d.processInbox().map(\.outcome) == [.unchanged], "no plan: no-op")

        try box.drop(request(["reddit.com"], ends: t0 + 30 * minute))
        d.processInbox()
        try box.drop(endRequest(climb: "some-other-climb", id: "e1"))
        let r = d.processInbox()
        #expect(r.map(\.outcome) == [.unchanged])
        #expect(r.first?.detail.contains("not the active climb") == true)
        #expect(d.activePlan?.climbId == "climb-1")
        #expect(hosts(box).contains("0.0.0.0 reddit.com"))
    }

    @Test func endRequestsTakeAnyFiniteTimesAndNoDomains() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let d = makeDaemon(box, FakeRunner(), Clock(t0))
        d.start()
        try box.drop(request(["reddit.com"], ends: t0 + 30 * minute))
        d.processInbox()
        // The session's own times instead of 0/0, as the app may send them.
        let end = BlockRequest(action: .end, requestId: "e2", climbId: "climb-1", startsAt: t0, endsAt: t0 + 30 * minute, domains: [])
        try box.drop(end)
        #expect(d.processInbox().map(\.outcome) == [.ended])
    }

    // MARK: - Replace on a new climb

    @Test func aRequestFromAnotherClimbReplacesThePlan() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["reddit.com", "facebook.com"], ends: t0 + 60 * minute))
        d.processInbox()
        #expect(try box.status().pfEnabled)

        // A new climb with a shorter end and other sites: replaced, never merged.
        clock.advance(minutes: 2)
        runner.reset()
        try box.drop(request(["x.com"], ends: t0 + 20 * minute, id: "req-2", climb: "climb-2", starts: t0 + 2 * minute))
        let r = d.processInbox()
        #expect(r.map(\.outcome) == [.replaced])
        let plan = try #require(d.activePlan)
        #expect(plan.climbId == "climb-2" && plan.endsAt == t0 + 20 * minute)
        #expect(plan.domains == ["x.com", "twitter.com", "t.co"])
        #expect(!hosts(box).contains("reddit.com") && !hosts(box).contains("facebook.com"))
        #expect(hosts(box).contains("0.0.0.0 www.x.com"))
        // x.com is hosts-only: the old addresses leave pf and the reference is released.
        #expect(box.anchor == PFRules.anchorRules(addresses: []))
        #expect(runner.commands.contains(SystemCommands.releasePF(token: "424242")))
        #expect(try !box.status().pfEnabled)

        // Replacing again with a pf-safe site tables only its addresses.
        try box.drop(request(["instagram.com"], ends: t0 + 25 * minute, id: "req-3", climb: "climb-3", starts: t0 + 2 * minute))
        #expect(d.processInbox().map(\.outcome) == [.replaced])
        #expect(box.anchor.contains("157.240.2.174") && !box.anchor.contains("157.240.1.35"))
        #expect(try box.status().pfEnabled)
    }

    @Test func theSameClimbStillOnlyGrows() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0)
        let d = makeDaemon(box, FakeRunner(), clock)
        d.start()
        try box.drop(request(["reddit.com", "x.com"], ends: t0 + 30 * minute))
        d.processInbox()
        try box.drop(request(["x.com"], ends: t0 + 5 * minute, id: "req-2"))
        #expect(d.processInbox().map(\.outcome) == [.unchanged])
        #expect(d.activePlan?.domains.contains("reddit.com") == true)
        #expect(d.activePlan?.endsAt == t0 + 30 * minute)
    }

    // MARK: - Length cap

    @Test func mergesNeverExtendPastTwelveHoursFromAcceptance() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0)
        let d = makeDaemon(box, FakeRunner(), clock)
        d.start()
        try box.drop(request(["reddit.com"], ends: t0 + 11 * 60 * minute))
        d.processInbox()
        #expect(d.activePlan?.acceptedAt == t0)
        // Ten hours in, the same climb asks for 10 more hours: each request is
        // under 12 h by itself, but the plan stops at acceptedAt + 12 h.
        clock.advance(minutes: 10 * 60)
        try box.drop(request(["reddit.com"], ends: t0 + 20 * 60 * minute, id: "req-2"))
        #expect(d.processInbox().map(\.outcome) == [.merged])
        #expect(d.activePlan?.endsAt == t0 + HelperConstants.maxPlanDurationMs)
        clock.advance(minutes: 60)
        try box.drop(request(["reddit.com"], ends: t0 + 22 * 60 * minute, id: "req-3"))
        #expect(d.processInbox().map(\.outcome) == [.unchanged])
        #expect(d.activePlan?.endsAt == t0 + HelperConstants.maxPlanDurationMs)
    }

    // MARK: - Clock moved back

    @Test func aClockMovedBackDropsThePlan() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 60 * minute))
        d.processInbox()
        // A minute or two of skew is fine.
        clock.set(t0 - 2 * minute)
        d.tick()
        #expect(d.activePlan != nil)
        // An hour back: dropped, everything lifted, the reason reported.
        clock.set(t0 - 60 * minute)
        d.tick()
        #expect(d.activePlan == nil)
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(runner.commands.contains(SystemCommands.releasePF(token: "424242")))
        #expect(try box.status().lastError?.contains("clock moved back") == true)
    }

    @Test func aSavedPlanEndingTooFarAheadIsDroppedAtStart() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0)
        // State written by a helper whose clock was 2 days ahead.
        let plan = ActivePlan(climbId: "future", startsAt: t0 + 2 * 24 * 60 * minute, endsAt: t0 + 2 * 24 * 60 * minute + 30 * minute,
                              domains: ["reddit.com"], acceptedAt: t0 + 2 * 24 * 60 * minute)
        try FileManager.default.createDirectory(at: box.paths.supportDir, withIntermediateDirectories: true)
        try JSONEncoder().encode(DaemonState(plan: plan)).write(to: box.paths.stateFile)
        try Data(HostsFile.render(Sandbox.hostsOriginal, hostnames: ["reddit.com"])).write(to: box.paths.hosts)
        let d = makeDaemon(box, FakeRunner(), clock)
        d.start()
        #expect(d.activePlan == nil)
        #expect(box.hosts == Sandbox.hostsOriginal)
    }

    // MARK: - Idle reconcile (a failed lift is retried)

    @Test func aFailedLiftIsRetriedOnTheNextIdleTick() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 2 * minute))
        d.processInbox()

        // At the end, pfctl fails to flush the anchor and to release pf.
        runner.failing = [SystemCommands.flushAnchor, SystemCommands.releasePF(token: "424242")]
        clock.advance(minutes: 3)
        d.tick()
        #expect(d.activePlan == nil)
        #expect(d.state.anchorLoaded && d.state.pfToken == "424242")
        #expect(try box.status().lastError != nil)

        // pfctl works again: the next idle tick finishes the job.
        runner.failing = []
        runner.reset()
        clock.advance(minutes: 1)
        d.tick()
        #expect(runner.commands.contains(SystemCommands.flushAnchor))
        #expect(runner.commands.contains(SystemCommands.releasePF(token: "424242")))
        #expect(!d.state.anchorLoaded && d.state.pfToken == nil)
        #expect(try box.status().lastError == nil)

        // And when all is clean, idle ticks run no pf commands at all.
        runner.reset()
        clock.advance(minutes: 1)
        d.tick()
        #expect(runner.commands.isEmpty)
    }

    @Test func anIdleTickStripsALeftoverHostsSection() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner()
        let d = makeDaemon(box, runner, Clock(t0))
        d.start()
        try Data(HostsFile.render(Sandbox.hostsOriginal, hostnames: ["reddit.com"])).write(to: box.paths.hosts)
        d.tick()
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(runner.commands.contains(SystemCommands.flushDNS[0]))
    }

    @Test func aTokenThatNeverReleasesIsDroppedAfterAFewTries() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + minute))
        d.processInbox()
        runner.failing = [SystemCommands.releasePF(token: "424242")]
        for _ in 0..<6 { clock.advance(minutes: 1); d.tick() }
        #expect(d.state.pfToken == nil)
        #expect(runner.count(SystemCommands.releasePF(token: "424242")) == 5)
    }

    // MARK: - SIGTERM

    @Test func stoppingWhileIdleLiftsLeftovers() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + minute))
        d.processInbox()
        // The end passed but no tick ran yet; then launchd stops the helper for good.
        clock.advance(minutes: 2)
        d.prepareForExit()
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(box.anchor == PFRules.anchorRules(addresses: []))
        #expect(runner.commands.contains(SystemCommands.releasePF(token: "424242")))
    }

    @Test func stoppingMidClimbKeepsTheBlock() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 30 * minute))
        d.processInbox()
        runner.reset()
        d.prepareForExit()
        #expect(hosts(box).contains("0.0.0.0 facebook.com"))
        #expect(!runner.commands.contains(SystemCommands.releasePF(token: "424242")))
        #expect(try box.status().active?.climbId == "climb-1")
    }

    // MARK: - State file

    @Test func aCorruptStateFileFallsBackToTheBackup() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0)
        let d = makeDaemon(box, FakeRunner(), clock)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 30 * minute))
        d.processInbox()
        #expect(FileManager.default.fileExists(atPath: box.paths.stateBackupFile.path))
        #expect((try FileManager.default.attributesOfItem(atPath: box.paths.stateBackupFile.path)[.posixPermissions] as? Int) == 0o600)

        try Data("{\"plan\": tru".utf8).write(to: box.paths.stateFile)
        let runner = FakeRunner()
        let after = makeDaemon(box, runner, clock)
        after.start()
        #expect(after.activePlan?.climbId == "climb-1")
        #expect(after.state.pfToken == "424242", "the pf reference is not leaked")
        #expect(try box.status().lastError?.contains("restored from state.json.bak") == true)
        #expect(!runner.commands.contains(SystemCommands.enablePF), "the saved token is reused")

        // Both unreadable: a fresh state, and the loss is reported.
        try Data("garbage".utf8).write(to: box.paths.stateFile)
        try Data("garbage".utf8).write(to: box.paths.stateBackupFile)
        let lost = makeDaemon(box, FakeRunner(), clock)
        lost.start()
        #expect(lost.activePlan == nil)
        #expect(try box.status().lastError?.contains("started with an empty state") == true)
    }

    @Test func stateFromHelper1_0IsReadAndItsAddressesReResolved() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0 + minute)
        // Helper 1.0's state: no pfPolicy/acceptedAt, Google addresses in the table.
        let legacy = #"{"plan":{"climbId":"climb-1","startsAt":1800000000000,"endsAt":1800001800000,"domains":["youtube.com","facebook.com"]},"pfToken":"424242","addresses":["142.250.80.99","157.240.1.35"],"recentRequests":[],"bootTime":1000}"#
        try FileManager.default.createDirectory(at: box.paths.supportDir, withIntermediateDirectories: true)
        try Data(legacy.utf8).write(to: box.paths.stateFile)
        try Data(PFRules.anchorRules(addresses: ["142.250.80.99", "157.240.1.35"]).utf8).write(to: box.paths.pfAnchorFile)
        let runner = FakeRunner()
        let d = makeDaemon(box, runner, clock, boot: 1000)
        d.start()
        #expect(d.activePlan?.climbId == "climb-1")
        #expect(d.activePlan?.capStart == t0)
        #expect(!box.anchor.contains("142.250.80.99"), "the Google address left pf")
        #expect(box.anchor.contains("157.240.1.35"))
        #expect(d.state.pfPolicy == HelperConstants.pfPolicyVersion)
        #expect(d.state.pfToken == "424242")
        #expect(runner.commands.contains(SystemCommands.loadAnchor(file: box.paths.pfAnchorFile)))
    }

    // MARK: - pf details

    @Test func stateIsSavedBeforeConnectionsAreKilled() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner()
        runner.states = "ALL tcp 10.0.0.2:5000 -> 157.240.1.35:443 ESTABLISHED:ESTABLISHED\nALL udp 2001:db8::2[5353] -> 2a03:2880:f12f:83:face:b00c:0:25de[443] MULTIPLE:MULTIPLE\n"
        let paths = box.paths
        let seen = Box<[String]>([])
        runner.onRun = { c in
            guard c.arguments.first == "-k" else { return }
            let saved = (try? JSONDecoder().decode(DaemonState.self, from: Data(contentsOf: paths.stateFile)))?.addresses ?? []
            seen.value = saved
        }
        let d = makeDaemon(box, runner, Clock(t0))
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 30 * minute))
        d.processInbox()
        #expect(seen.value.contains("157.240.1.35"))
        let kills = runner.commands.filter { $0.arguments.first == "-k" }
        #expect(kills.count == 2, "only addresses with states")
    }

    @Test func aMissingAnchorIsReloadedOnTheTick() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let runner = FakeRunner(), clock = Clock(t0)
        let d = makeDaemon(box, runner, clock)
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 30 * minute))
        d.processInbox()
        runner.reset()
        clock.advance(minutes: 1)
        d.tick()
        #expect(!runner.commands.contains(SystemCommands.reloadMainRuleset(conf: box.paths.pfConf)), "present: nothing to do")
        #expect(!runner.commands.contains(SystemCommands.loadAnchor(file: box.paths.pfAnchorFile)))

        // Someone ran `pfctl -f /etc/pf.conf` from a pf.conf without our hook.
        runner.anchorListed = false
        runner.reset()
        clock.advance(minutes: 1)
        d.tick()
        #expect(runner.commands.contains(SystemCommands.reloadMainRuleset(conf: box.paths.pfConf)))
        #expect(runner.commands.contains(SystemCommands.loadAnchor(file: box.paths.pfAnchorFile)))
    }

    @Test func uninstallKeepsTheAnchorFileWhilePFConfStillNamesIt() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let d = makeDaemon(box, FakeRunner(), Clock(t0))
        d.start()
        try box.drop(request(["facebook.com"], ends: t0 + 30 * minute))
        d.processInbox()
        // A hand-edited line outside the markers still loads the anchor.
        var conf = box.pfConf
        conf.append(Data("anchor \"com.summit.block\"\n".utf8))
        try conf.write(to: box.paths.pfConf)
        let cleaner = makeDaemon(box, FakeRunner(), Clock(t0))
        #expect(!cleaner.cleanupForUninstall())
        #expect(FileManager.default.fileExists(atPath: box.paths.pfAnchorFile.path))
        #expect(box.hosts == Sandbox.hostsOriginal)
        #expect(cleaner.lastErrorMessage?.contains("still references") == true)
    }
}

final class Box<T>: @unchecked Sendable {
    private let lock = NSLock()
    private var _value: T
    init(_ v: T) { _value = v }
    var value: T {
        get { lock.lock(); defer { lock.unlock() }; return _value }
        set { lock.lock(); _value = newValue; lock.unlock() }
    }
}
