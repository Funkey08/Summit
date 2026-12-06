import AppKit
import Foundation
import Testing
@testable import SummitBlocking
@testable import SummitBlockDaemonCore

/// A fake NSWorkspace: no real app is ever hidden.
@MainActor
final class FakeWorkspace: WorkspaceProviding {
    var runningApps: [RunningApp] = []
    var frontmostApp: RunningApp?
    var hidden: [RunningApp] = []
    var observing = false
    private var onLaunch: (@MainActor (RunningApp) -> Void)?
    private var onActivate: (@MainActor (RunningApp) -> Void)?

    func startObserving(onLaunch: @escaping @MainActor (RunningApp) -> Void, onActivate: @escaping @MainActor (RunningApp) -> Void) {
        observing = true
        self.onLaunch = onLaunch
        self.onActivate = onActivate
    }

    func stopObserving() { observing = false; onLaunch = nil; onActivate = nil }

    func hide(_ app: RunningApp) -> Bool { hidden.append(app); return true }

    func frontWindowFrame(of app: RunningApp) -> CGRect? { CGRect(x: 100, y: 100, width: 800, height: 600) }

    func launch(_ app: RunningApp) { runningApps.append(app); onLaunch?(app) }
    func activate(_ app: RunningApp) { frontmostApp = app; onActivate?(app) }
}

@MainActor
final class RecordingDelegate: AppBlockerDelegate {
    var blocked: [BlockedAppEvent] = []
    var allowed: [RunningApp] = []
    var ended = 0
    func appBlocker(_ blocker: AppBlocker, didBlock event: BlockedAppEvent) { blocked.append(event) }
    func appBlocker(_ blocker: AppBlocker, didActivateAllowedApp app: RunningApp) { allowed.append(app) }
    func appBlockerPlanDidEnd(_ blocker: AppBlocker) { ended += 1 }
}

final class MutableClock: @unchecked Sendable {
    var now: Double
    init(_ now: Double) { self.now = now }
}

let discord = RunningApp(bundleIdentifier: "com.hnc.Discord", processIdentifier: 90001, localizedName: "Discord")
let steam = RunningApp(bundleIdentifier: "com.valvesoftware.steam", processIdentifier: 90002, localizedName: "Steam")
let xcode = RunningApp(bundleIdentifier: "com.apple.dt.Xcode", processIdentifier: 90003, localizedName: "Xcode")
let summit = RunningApp(bundleIdentifier: "com.summit.app", processIdentifier: 90004, localizedName: "Summit")

@MainActor
@Suite("AppBlocker (fake workspace)")
struct AppBlockerTests {
    func setup(running: [RunningApp] = [], front: RunningApp? = nil) -> (AppBlocker, FakeWorkspace, RecordingDelegate, MutableClock) {
        let ws = FakeWorkspace()
        ws.runningApps = running
        ws.frontmostApp = front
        let clock = MutableClock(t0)
        let blocker = AppBlocker(workspace: ws, ownBundleID: "com.summit.app", now: { clock.now })
        let delegate = RecordingDelegate()
        blocker.delegate = delegate
        return (blocker, ws, delegate, clock)
    }

    func plan(apps: [String], minutes: Double = 30) -> BlockPlan {
        BlockPlan(climbId: "c", startsAt: t0, endsAt: t0 + minutes * minute, sites: [], apps: apps)
    }

    @Test func blockedLaunchIsHiddenAndDelegateCalled() {
        let (blocker, ws, delegate, _) = setup()
        blocker.start(plan(apps: ["com.hnc.Discord"]))
        #expect(ws.observing)
        ws.launch(discord)
        #expect(ws.hidden == [discord])
        #expect(delegate.blocked.count == 1)
        // Launched in the background: hidden quietly, no panel over the user's work.
        #expect(delegate.blocked[0].app == discord && delegate.blocked[0].trigger == .launched && !delegate.blocked[0].wantsOverlay)
        #expect(delegate.blocked[0].windowFrame == CGRect(x: 100, y: 100, width: 800, height: 600))
        ws.activate(discord)
        #expect(ws.hidden == [discord, discord])
        #expect(delegate.blocked.last?.trigger == .activated)
        #expect(delegate.blocked.last?.wantsOverlay == true)
    }

    @Test func stopEndsTheBlockAtOnce() {
        let (blocker, ws, delegate, _) = setup()
        blocker.start(plan(apps: ["com.hnc.Discord"], minutes: 60))
        blocker.stop() // turned back after a few minutes
        #expect(blocker.plan == nil && !ws.observing && delegate.ended == 1)
        ws.launch(discord)
        ws.activate(discord)
        #expect(ws.hidden.isEmpty)
    }

    @Test func aNewClimbReplacesTheOldPlan() {
        let (blocker, ws, _, _) = setup()
        blocker.start(BlockPlan(climbId: "a", startsAt: t0, endsAt: t0 + 60 * minute, sites: [], apps: ["com.hnc.Discord", "com.valvesoftware.steam"]))
        blocker.start(BlockPlan(climbId: "b", startsAt: t0, endsAt: t0 + 10 * minute, sites: [], apps: ["com.hnc.Discord"]))
        #expect(blocker.plan?.climbId == "b")
        #expect(blocker.plan?.endsAt == t0 + 10 * minute)
        #expect(blocker.plan?.appBundleIDs == ["com.hnc.Discord"])
        ws.launch(steam)
        #expect(ws.hidden.isEmpty)
    }

    @Test func allowedAppIsIgnoredButDismissesAfterGrace() {
        let (blocker, ws, delegate, clock) = setup()
        blocker.start(plan(apps: ["com.hnc.Discord"]))
        ws.launch(xcode)
        #expect(ws.hidden.isEmpty && delegate.blocked.isEmpty)
        ws.activate(discord)
        // macOS activates the next app right after the hide: not a user switch.
        clock.now += 100
        ws.activate(xcode)
        #expect(delegate.allowed.isEmpty)
        // A real switch later dismisses the overlay.
        clock.now += 2000
        ws.activate(xcode)
        #expect(delegate.allowed == [xcode])
        // Summit itself (clicking the overlay) never counts and is never blocked.
        ws.activate(summit)
        #expect(delegate.allowed == [xcode])
        #expect(!ws.hidden.contains(summit))
    }

    @Test func alreadyRunningAppsAreHiddenWhenTheClimbStarts() {
        let (blocker, ws, delegate, _) = setup(running: [discord, steam, xcode], front: steam)
        blocker.start(plan(apps: ["com.hnc.Discord", "com.valvesoftware.steam"]))
        #expect(Set(ws.hidden) == [discord, steam])
        #expect(delegate.blocked.allSatisfy { $0.trigger == .alreadyRunning })
        // Only the frontmost one asks for the overlay.
        #expect(delegate.blocked.first { $0.app == steam }?.wantsOverlay == true)
        #expect(delegate.blocked.first { $0.app == discord }?.wantsOverlay == false)
    }

    @Test func noActionAfterThePlanEnds() {
        let (blocker, ws, delegate, clock) = setup()
        blocker.start(plan(apps: ["com.hnc.Discord"], minutes: 2))
        clock.now = t0 + 2 * minute
        ws.launch(discord)
        #expect(ws.hidden.isEmpty)
        #expect(delegate.blocked.isEmpty)
        #expect(delegate.ended == 1)
        #expect(!ws.observing)
        #expect(!blocker.isActive)
        // Later events do nothing either.
        blocker.handle(discord, trigger: .activated)
        #expect(ws.hidden.isEmpty && delegate.ended == 1)
    }

    @Test func aRunningPlanOnlyGrows() {
        let (blocker, ws, _, _) = setup()
        blocker.start(plan(apps: ["com.hnc.Discord"], minutes: 30))
        blocker.start(plan(apps: ["com.valvesoftware.steam"], minutes: 5))
        #expect(blocker.plan?.appBundleIDs == ["com.hnc.Discord", "com.valvesoftware.steam"])
        #expect(blocker.plan?.endsAt == t0 + 30 * minute)
        ws.launch(discord)
        ws.launch(steam)
        #expect(ws.hidden == [discord, steam])
    }

    @Test func startingAnExpiredPlanDoesNothing() {
        let (blocker, ws, delegate, clock) = setup(running: [discord], front: discord)
        clock.now = t0 + 60 * minute
        blocker.start(plan(apps: ["com.hnc.Discord"]))
        #expect(ws.hidden.isEmpty && !ws.observing && delegate.blocked.isEmpty)
    }
}

@Suite("Block plan, app groups, client and installer")
struct AppSideTests {
    @Test func planExpandsSitesWithAliasesAndWWW() {
        let p = BlockPlan(climbId: "c", startsAt: t0, endsAt: t0 + minute, sites: ["https://www.YouTube.com/watch", "bad site", "x.com"],
                          apps: ["com.hnc.Discord", "com.hnc.Discord", "bad id;rm", ""])
        #expect(p.domains == ["youtube.com", "www.youtube.com", "youtu.be", "www.youtu.be", "youtube-nocookie.com", "www.youtube-nocookie.com",
                              "googlevideo.com", "www.googlevideo.com", "x.com", "www.x.com", "twitter.com", "www.twitter.com", "t.co", "www.t.co"])
        #expect(p.appBundleIDs == ["com.hnc.Discord"])
        // The helper accepts exactly what the app sends.
        #expect((try? RequestValidator.validate(p.webRequest(requestId: "r"), now: t0).get()) != nil)
    }

    @Test func appGroupsAreConsistent() {
        let ids = AppGroups.allApps.map(\.bundleID)
        #expect(Set(ids).count == ids.count)
        #expect(BlockPlan.cleanBundleIDs(ids) == ids)
        #expect(AppGroups.app(bundleID: "com.apple.MobileSMS")?.defaultOn == false)
        #expect(AppGroups.app(bundleID: "org.whispersystems.signal-desktop")?.defaultOn == false)
        #expect(AppGroups.groups.first { $0.id == "browsers" }?.defaultOn == false)
        #expect(AppGroups.defaultBundleIDs.contains("com.hnc.Discord"))
        #expect(!AppGroups.defaultBundleIDs.contains("com.apple.MobileSMS"))
        #expect(!AppGroups.defaultBundleIDs.contains("com.google.Chrome"))
    }

    @Test func clientWritesARequestTheDaemonAccepts() throws {
        let box = try Sandbox(); defer { box.cleanup() }
        let clock = Clock(t0)
        let client = HostsPFWebBlocker(paths: box.paths, now: { clock.now })
        #expect(client.status() == .notInstalled)

        let daemon = BlockDaemon(paths: box.paths, runner: FakeRunner(), resolver: FakeResolver(table: [:]), now: { clock.now }, bootTime: { 1 })
        daemon.start()
        let plan = BlockPlan(climbId: "c1", startsAt: t0, endsAt: t0 + 2 * minute, sites: ["reddit.com"], apps: [])
        let id = try client.block(plan)
        let names = try FileManager.default.contentsOfDirectory(atPath: box.paths.inbox.path)
        #expect(names.count == 1 && names[0].hasSuffix("\(id).json"))
        daemon.processInbox()

        let s = client.status()
        #expect(s.isRunning && s.version == HelperConstants.version)
        #expect(s.activePlan?.climbId == "c1")
        #expect(s.recentRequests.last { $0.requestId == id }?.outcome == .started)
        #expect(!s.isInstalled, "no binary/plist in the sandbox")

        clock.advance(minutes: 3)
        #expect(throws: WebBlockerError.planAlreadyEnded) { try client.block(plan) }
        #expect(client.status().activePlan == nil)
    }

    @Test func installerScriptsQuoteEverything() throws {
        let root = URL(fileURLWithPath: "/tmp/it's a \"root\"")
        let installer = HelperInstaller(paths: HelperPaths(root: root), helperSource: URL(fileURLWithPath: "/x/summit-blockd"), userName: "franco")
        let script = try installer.installScript(helperCopy: URL(fileURLWithPath: "/tmp/h $(id)"), plistCopy: URL(fileURLWithPath: "/tmp/p`x`"))
        #expect(script.contains("'/tmp/h $(id)'"))
        #expect(script.contains("'/tmp/p`x`'"))
        #expect(script.contains(#"'/tmp/it'\''s a "root"/Library/PrivilegedHelperTools/com.summit.blockd'"#))
        #expect(script.contains("/usr/sbin/chown -h 'franco':staff"))
        #expect(script.contains("/bin/chmod 0700 '/tmp/it'\\''s a \"root\"/Library/Application Support/SummitBlock/inbox'"))
        #expect(script.contains("/bin/launchctl bootstrap system"))
        #expect(throws: HelperInstaller.InstallError.badUserName("x; rm -rf /")) {
            try HelperInstaller(helperSource: URL(fileURLWithPath: "/x"), userName: "x; rm -rf /")
                .installScript(helperCopy: URL(fileURLWithPath: "/a"), plistCopy: URL(fileURLWithPath: "/b"))
        }

        let un = HelperInstaller(helperSource: URL(fileURLWithPath: "/x/summit-blockd")).uninstallScript()
        #expect(un.contains("'/Library/PrivilegedHelperTools/com.summit.blockd' --cleanup"))
        #expect(un.contains("/bin/launchctl bootout system/com.summit.blockd"))
        #expect(un.contains("/bin/rm -rf '/Library/Application Support/SummitBlock'"))
        // The daemon is stopped before cleanup so it cannot re-apply the block.
        #expect(un.range(of: "bootout")!.lowerBound < un.range(of: "--cleanup")!.lowerBound)
    }

    @Test func launchDaemonPlistAndAppleScript() throws {
        let installer = HelperInstaller(helperSource: URL(fileURLWithPath: "/x"), userName: "franco")
        let plist = try PropertyListSerialization.propertyList(from: installer.launchDaemonPlist(), format: nil) as? [String: Any]
        #expect(plist?["Label"] as? String == "com.summit.blockd")
        #expect(plist?["ProgramArguments"] as? [String] == ["/Library/PrivilegedHelperTools/com.summit.blockd"])
        #expect(plist?["KeepAlive"] as? Bool == true && plist?["RunAtLoad"] as? Bool == true)
        let src = HelperInstaller.appleScriptSource(script: URL(fileURLWithPath: "/tmp/a\"b\\c.sh"), prompt: "Say \"hi\"")
        #expect(src == #"do shell script "/bin/bash " & quoted form of "/tmp/a\"b\\c.sh" with prompt "Say \"hi\"" with administrator privileges"#)
    }
}
