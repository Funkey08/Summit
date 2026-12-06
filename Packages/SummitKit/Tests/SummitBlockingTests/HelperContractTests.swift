import Foundation
import Testing
@testable import SummitBlockDaemonCore
@testable import SummitBlocking

/// The app/helper contract for helper 1.1: the `action` key, end requests,
/// replace-on-new-climb, bare domains from the client, the version.
@Suite("Helper 1.1 contract")
struct HelperContractTests {
    let base = #"{"version":1,"requestId":"r1","climbId":"c1","startsAt":1800000000000,"endsAt":1800000600000,"domains":["reddit.com"]"#

    @Test func versionIsBumped() {
        #expect(HelperConstants.version == "1.1.0")
        #expect(HelperStatus(updatedAt: 0, active: nil).helperVersion == "1.1.0")
    }

    @Test func actionDecodesAndDefaultsToBlock() throws {
        let old = try JSONDecoder().decode(BlockRequest.self, from: Data((base + "}").utf8))
        #expect(old.action == .block, "1.0 clients send no action")
        let block = try JSONDecoder().decode(BlockRequest.self, from: Data((base + #","action":"block"}"#).utf8))
        #expect(block.action == .block)
        let end = try JSONDecoder().decode(BlockRequest.self, from: Data((base + #","action":"end"}"#).utf8))
        #expect(end.action == .end)
        // Unknown action values and unknown keys are still refused.
        guard case .failure(.malformed) = RequestValidator.validate(Data((base + #","action":"shrink"}"#).utf8), now: t0) else {
            Issue.record("unknown action accepted"); return
        }
        guard case .failure(.malformed) = RequestValidator.validate(Data((base + #","actions":"end"}"#).utf8), now: t0) else {
            Issue.record("unknown key accepted"); return
        }
    }

    @Test func blockRequestsOmitActionSoA1_0HelperStillAcceptsThem() throws {
        let block = String(decoding: try JSONEncoder().encode(request(["reddit.com"], ends: t0 + minute)), as: UTF8.self)
        #expect(!block.contains("action"))
        let end = try JSONEncoder().encode(BlockRequest.end(requestId: "e", climbId: "c1"))
        #expect(String(decoding: end, as: UTF8.self).contains(#""action":"end""#))
        let round = try JSONDecoder().decode(BlockRequest.self, from: end)
        #expect(round == BlockRequest.end(requestId: "e", climbId: "c1"))
    }

    @Test func endRequestValidation() throws {
        let v = try RequestValidator.validate(BlockRequest.end(requestId: "e", climbId: "c1"), now: t0).get()
        #expect(v.action == .end && v.domains.isEmpty && v.climbId == "c1")
        // Old times are fine for an end request (it is never "expired").
        let late = BlockRequest(action: .end, requestId: "e", climbId: "c1", startsAt: t0 - 60 * minute, endsAt: t0 - minute, domains: [])
        #expect((try? RequestValidator.validate(late, now: t0).get()) != nil)
        // Ids are still checked.
        #expect(RequestValidator.validate(BlockRequest.end(requestId: "../x", climbId: "c1"), now: t0) == .failure(.badRequestId))
        #expect(RequestValidator.validate(BlockRequest.end(requestId: "e", climbId: ""), now: t0) == .failure(.badClimbId))
        let json = #"{"version":1,"action":"end","requestId":"e","climbId":"c1","startsAt":0,"endsAt":0,"domains":[]}"#
        #expect((try? RequestValidator.validate(Data(json.utf8), now: t0).get())?.action == .end)
    }

    @Test func blockRequestsStartingInTheFutureAreRejected() {
        #expect(RequestValidator.validate(request(["x.com"], ends: t0 + 30 * minute, starts: t0 + 5 * minute), now: t0) == .failure(.startsInFuture))
        // Up to a minute of skew is accepted.
        #expect((try? RequestValidator.validate(request(["x.com"], ends: t0 + 30 * minute, starts: t0 + 50_000), now: t0).get()) != nil)
    }

    @Test func domainLimitCountsSitesAfterNormalisation() throws {
        // 900 sites sent by a 1.0 client with their www. twins (1800 entries): accepted.
        let sites = (0..<900).map { "site\($0).com" }
        let twins = sites.flatMap { [$0, "www." + $0] }
        let v = try RequestValidator.validate(request(twins, ends: t0 + minute), now: t0).get()
        #expect(v.domains.count == 900 && v.droppedDomains == 0)
        // More than 1000 distinct sites is still refused.
        let many = (0...HelperConstants.maxDomains).map { "d\($0).com" }
        #expect(RequestValidator.validate(request(many, ends: t0 + minute), now: t0) == .failure(.tooManyDomains(HelperConstants.maxDomains + 1)))
        // A list that only passes the limit through aliases is trimmed, not refused.
        let near = (0..<998).map { "n\($0).com" } + ["youtube.com"]
        let trimmed = try RequestValidator.validate(request(near, ends: t0 + minute), now: t0).get()
        #expect(trimmed.domains.count == HelperConstants.maxDomains && trimmed.droppedDomains == 2)
    }

    @Test func mergeResultsForEndAndReplace() throws {
        let current = ActivePlan(climbId: "c", startsAt: t0, endsAt: t0 + 30 * minute, domains: ["reddit.com"], acceptedAt: t0)
        let end = try RequestValidator.validate(BlockRequest.end(requestId: "e", climbId: "c"), now: t0).get()
        #expect(PlanMerger.merge(current: current, request: end, now: t0 + minute) == .ended(current))
        #expect(PlanMerger.merge(current: nil, request: end, now: t0) == .unchanged(nil))
        let otherEnd = try RequestValidator.validate(BlockRequest.end(requestId: "e", climbId: "zzz"), now: t0).get()
        #expect(PlanMerger.merge(current: current, request: otherEnd, now: t0 + minute) == .unchanged(current))
        // An end for an expired plan is a no-op too (the tick lifts it).
        #expect(PlanMerger.merge(current: current, request: end, now: t0 + 31 * minute) == .unchanged(nil))

        let other = ValidatedRequest(requestId: "r", climbId: "c2", startsAt: t0, endsAt: t0 + 10 * minute, domains: ["x.com"])
        guard case .replaced(let p, let previous) = PlanMerger.merge(current: current, request: other, now: t0 + minute) else {
            Issue.record("expected replaced"); return
        }
        #expect(p.climbId == "c2" && p.domains == ["x.com"] && p.endsAt == t0 + 10 * minute && p.acceptedAt == t0 + minute)
        #expect(previous == current)
    }

    @Test func mergeClampsTheEndToTheCap() throws {
        let current = ActivePlan(climbId: "c", startsAt: t0, endsAt: t0 + 6 * 60 * minute, domains: ["reddit.com"], acceptedAt: t0)
        let later = ValidatedRequest(requestId: "r", climbId: "c", startsAt: t0, endsAt: t0 + 15 * 60 * minute, domains: ["reddit.com"])
        guard case .merged(let p, _, let extended) = PlanMerger.merge(current: current, request: later, now: t0 + 5 * 60 * minute) else {
            Issue.record("expected merged"); return
        }
        #expect(extended && p.endsAt == t0 + HelperConstants.maxPlanDurationMs)
        // Already at the cap: nothing more.
        #expect(PlanMerger.merge(current: p, request: later, now: t0 + 7 * 60 * minute) == .unchanged(p))
    }

    @Test func pfSafeList() {
        for h in ["facebook.com", "www.facebook.com", "static.xx.fbcdn.net", "instagram.com", "scontent.cdninstagram.com",
                  "threads.net", "www.threads.com", "messenger.com", "fb.com"] {
            #expect(HelperConstants.isPFSafe(h), "\(h)")
        }
        for h in ["youtube.com", "googlevideo.com", "youtu.be", "tiktok.com", "linkedin.com", "reddit.com", "notfacebook.com", "facebook.com.evil.net"] {
            #expect(!HelperConstants.isPFSafe(h), "\(h)")
        }
    }

    @Test func stateAddressParsing() {
        let out = """
        ALL tcp 192.168.1.20:50123 -> 157.240.1.35:443       ESTABLISHED:ESTABLISHED
        ALL udp 2001:db8::20[5353] -> 2a03:2880:f12f:83:face:b00c:0:25de[443]       MULTIPLE:MULTIPLE
        ALL icmp 192.168.1.20:7 -> 1.1.1.1:7       0:0
        """
        let a = SystemCommands.parseStateAddresses(out)
        #expect(a.isSuperset(of: ["157.240.1.35", "2a03:2880:f12f:83:face:b00c:0:25de", "192.168.1.20", "1.1.1.1", "2001:db8::20"]))
        #expect(!a.contains("57.240.1.35") && !a.contains("ESTABLISHED:ESTABLISHED"))
        #expect(SystemCommands.parseStateAddresses("").isEmpty)
    }
}

@Suite("Helper client and installer (1.1)")
struct HelperClientTests {
    @Test func webRequestSendsBareDomainsSo600SitesFit() throws {
        let sites = (0..<600).map { "site\($0).com" }
        let plan = BlockPlan(climbId: "c", startsAt: t0, endsAt: t0 + minute, sites: sites, apps: [])
        #expect(plan.domains.count == 1200, "the plan itself keeps www. variants")
        let req = plan.webRequest(requestId: "r")
        #expect(req.domains.count == 600)
        #expect(!req.domains.contains { $0.hasPrefix("www.") })
        let v = try RequestValidator.validate(req, now: t0).get()
        #expect(v.domains.count == 600)
        #expect(Hostnames.withWWW(v.domains) == plan.domains)
    }

    @Test func endWritesARequestTheDaemonHonours() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0)
        let client = HostsPFWebBlocker(paths: box.paths, now: { clock.now })
        let daemon = BlockDaemon(paths: box.paths, runner: FakeRunner(), resolver: FakeResolver(table: fakeDNS), now: { clock.now }, bootTime: { 1 })
        daemon.start()
        let blocker: any WebBlocker = client
        let plan = BlockPlan(climbId: "2026-12-06T10:00:00.000Z-fuji", startsAt: t0, endsAt: t0 + 30 * minute, sites: ["reddit.com"], apps: [])
        let id = try blocker.block(plan)
        daemon.processInbox()
        #expect(client.status().recentRequests.last { $0.requestId == id }?.outcome == .started)

        let endId = try blocker.end(climbId: plan.climbId)
        let names = try FileManager.default.contentsOfDirectory(atPath: box.paths.inbox.path)
        #expect(names.count == 1 && names[0].hasSuffix("\(endId).json"))
        daemon.processInbox()
        #expect(client.status().recentRequests.last { $0.requestId == endId }?.outcome == .ended)
        #expect(client.status().activePlan == nil)
        #expect(box.hosts == Sandbox.hostsOriginal)

        #expect(throws: WebBlockerError.badClimbId) { try client.end(climbId: "a\nb") }
        let missing = HostsPFWebBlocker(paths: HelperPaths(root: box.root.appendingPathComponent("nowhere")))
        #expect(throws: WebBlockerError.notInstalled) { try missing.end(climbId: "c") }
    }

    @Test func aNewClimbFromTheClientReplacesTheOld() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0)
        let client = HostsPFWebBlocker(paths: box.paths, now: { clock.now })
        let daemon = BlockDaemon(paths: box.paths, runner: FakeRunner(), resolver: FakeResolver(table: fakeDNS), now: { clock.now }, bootTime: { 1 })
        daemon.start()
        try client.block(BlockPlan(climbId: "a", startsAt: t0, endsAt: t0 + 30 * minute, sites: ["reddit.com"], apps: []))
        daemon.processInbox()
        let id = try client.block(BlockPlan(climbId: "b", startsAt: t0, endsAt: t0 + 10 * minute, sites: ["x.com"], apps: []))
        daemon.processInbox()
        #expect(client.status().recentRequests.last { $0.requestId == id }?.outcome == .replaced)
        #expect(client.status().activePlan?.climbId == "b")
        #expect(client.status().activePlan?.endsAt == t0 + 10 * minute)
    }

    @Test func installScriptRecoversAndVerifies() throws {
        let installer = HelperInstaller(helperSource: URL(fileURLWithPath: "/x/summit-blockd"), userName: "franco")
        let s = try installer.installScript(helperCopy: URL(fileURLWithPath: "/tmp/h"), plistCopy: URL(fileURLWithPath: "/tmp/p"))
        #expect(s.contains("trap on_exit EXIT"))
        #expect(s.contains("rebootstrap"))
        #expect(s.contains("for _ in 1 2 3 4 5; do\n  if /bin/launchctl bootstrap system \"$PLIST\"; then booted=1; break; fi"))
        #expect(s.contains("/bin/launchctl print system/com.summit.blockd"))
        #expect(s.contains("state = running"))
        #expect(s.contains("STATUS='/Library/Application Support/SummitBlock/status.json'"))
        #expect(s.contains("/usr/bin/stat -f %m \"$STATUS\""))
        // The trap is armed before the old helper is booted out.
        #expect(s.range(of: "trap on_exit EXIT")!.lowerBound < s.range(of: "launchctl bootout")!.lowerBound)
        #expect(try bashSyntaxOK(s))
    }

    @Test func uninstallScriptFallsBackAndFailsLoudly() throws {
        let un = HelperInstaller(helperSource: URL(fileURLWithPath: "/x/summit-blockd")).uninstallScript(fallbackHelper: URL(fileURLWithPath: "/x/summit-blockd"))
        #expect(un.contains("strip_summit_section '/etc/hosts'"))
        #expect(un.contains("strip_summit_section '/etc/pf.conf'"))
        #expect(un.contains("still references com.summit.block; keeping"))
        #expect(un.contains("exit 1"))
        // The anchor file is removed only in the branch where pf.conf no longer names it.
        let keep = un.range(of: "keeping /etc/pf.anchors/com.summit.block")!
        let rm = un.range(of: "/bin/rm -f '/etc/pf.anchors/com.summit.block'")!
        #expect(keep.lowerBound < rm.lowerBound)
        #expect(un.range(of: "bootout")!.lowerBound < un.range(of: "--cleanup")!.lowerBound)
        #expect(try bashSyntaxOK(un))
    }

    /// Runs ONLY the section-stripping shell function on temp copies (no root, no system files).
    @Test func stripSectionFunctionRestoresFilesByteForByte() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let hostsFile = box.root.appendingPathComponent("hosts-copy")
        let confFile = box.root.appendingPathComponent("pf-copy")
        let orphan = box.root.appendingPathComponent("orphan-copy")
        try HostsFile.render(Sandbox.hostsOriginal, hostnames: ["reddit.com", "www.reddit.com"]).write(to: hostsFile)
        try PFRules.installInclude(into: Sandbox.pfConfOriginal, anchorFile: box.paths.pfAnchorFile).write(to: confFile)
        let orphanData = Data("a\n# >>> summit-blockd begin: x\n0.0.0.0 x.com\nkeep me\n".utf8)
        try orphanData.write(to: orphan)
        try FileManager.default.setAttributes([.posixPermissions: 0o644], ofItemAtPath: hostsFile.path)

        let q = HelperInstaller.shellQuote
        let script = HelperInstaller.stripSectionFunction + """

        strip_summit_section \(q(hostsFile.path)) || exit 2
        strip_summit_section \(q(confFile.path)) || exit 3
        strip_summit_section \(q(orphan.path)) && exit 4
        strip_summit_section \(q(box.root.appendingPathComponent("missing").path)) || exit 5
        exit 0
        """
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/bash")
        p.arguments = ["-c", script]
        p.standardError = FileHandle.nullDevice
        try p.run()
        p.waitUntilExit()
        #expect(p.terminationStatus == 0)
        #expect(try Data(contentsOf: hostsFile) == Sandbox.hostsOriginal)
        #expect(try Data(contentsOf: confFile) == Sandbox.pfConfOriginal)
        #expect(try Data(contentsOf: orphan) == orphanData, "an unclosed section is left for a human")
        #expect((try FileManager.default.attributesOfItem(atPath: hostsFile.path)[.posixPermissions] as? Int) == 0o644)
    }

    @Test func verifyInstalledNeedsAFreshHeartbeatFromThisVersion() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let installer = HelperInstaller(paths: box.paths, helperSource: URL(fileURLWithPath: "/x"), userName: "franco")
        let now = currentTimeMs()
        #expect(throws: HelperInstaller.InstallError.self) { try installer.verifyInstalled(since: now, timeout: 0) }

        func writeStatus(version: String, at: Double) throws {
            let s = HelperStatus(helperVersion: version, updatedAt: at, active: nil)
            try FileManager.default.createDirectory(at: box.paths.supportDir, withIntermediateDirectories: true)
            try JSONEncoder().encode(s).write(to: box.paths.statusFile)
        }
        try writeStatus(version: "1.0.0", at: now)
        #expect(throws: HelperInstaller.InstallError.notVerified("helper reports version 1.0.0, expected \(HelperConstants.version)")) {
            try installer.verifyInstalled(since: now, timeout: 0)
        }
        try writeStatus(version: HelperConstants.version, at: now - 60_000)
        #expect(throws: HelperInstaller.InstallError.self) { try installer.verifyInstalled(since: now, timeout: 0) }
        try writeStatus(version: HelperConstants.version, at: now + 10)
        try installer.verifyInstalled(since: now, timeout: 0)
    }

    /// `bash -n`: parses the script without running any of it.
    func bashSyntaxOK(_ script: String) throws -> Bool {
        let p = Process()
        p.executableURL = URL(fileURLWithPath: "/bin/bash")
        p.arguments = ["-n"]
        let input = Pipe()
        p.standardInput = input
        p.standardError = FileHandle.nullDevice
        try p.run()
        input.fileHandleForWriting.write(Data(script.utf8))
        try input.fileHandleForWriting.close()
        p.waitUntilExit()
        return p.terminationStatus == 0
    }
}
