// summit-blockctl: manual-test CLI for Summit's blocking layer.
//
//   summit-blockctl install [--helper PATH]       install summit-blockd (one password prompt)
//   summit-blockctl uninstall [--force]           remove it, restore /etc/hosts and pf
//   summit-blockctl start --minutes N [--domains a.com,b.com] [--apps id1,id2] [--climb ID]
//   summit-blockctl end [--climb ID]              end the active climb's website block early
//   summit-blockctl status
//
// Global option: --root DIR uses DIR as a fake filesystem root (no privileges;
// pair with `summit-blockd --sandbox DIR` for a dry run). See MANUAL_TEST.md.
import AppKit
import Foundation
import SwiftUI
import SummitBlocking
import SummitBlockDaemonCore

func fail(_ message: String, code: Int32 = 1) -> Never {
    FileHandle.standardError.write(Data("summit-blockctl: \(message)\n".utf8))
    exit(code)
}

let usage = """
usage: summit-blockctl [--root DIR] <command>
  install [--helper PATH]                        install the website helper (asks for your password once)
  uninstall [--force]                            remove the helper and restore /etc/hosts and pf
  start --minutes N [--domains a,b] [--apps id1,id2] [--climb ID] [--no-wait]
                                                 start a test block; with --apps, stays running to hide those apps.
                                                 Same --climb as the active block: merge (grow only);
                                                 another or none (a new id): replace it
  end [--climb ID] [--no-wait]                   end a climb's website block early (default: the active climb)
  status                                         show the helper's status
"""

struct Options {
    var root: URL?
    var command = ""
    var helper: String?
    var force = false
    var minutes: Double?
    var domains: [String] = []
    var apps: [String] = []
    var wait = true
    var climb: String?
}

func parse(_ argv: [String]) -> Options {
    var o = Options()
    var args = argv
    func value(_ flag: String) -> String {
        guard !args.isEmpty else { fail("\(flag) needs a value", code: 64) }
        return args.removeFirst()
    }
    func list(_ s: String) -> [String] { s.split(separator: ",").map { $0.trimmingCharacters(in: .whitespaces) }.filter { !$0.isEmpty } }
    while !args.isEmpty {
        let a = args.removeFirst()
        switch a {
        case "--root": o.root = URL(fileURLWithPath: value(a), isDirectory: true).standardizedFileURL
        case "--helper": o.helper = value(a)
        case "--force": o.force = true
        case "--minutes":
            guard let m = Double(value(a)), m >= 1, m <= 600 else { fail("--minutes must be 1...600", code: 64) }
            o.minutes = m
        case "--domains": o.domains += list(value(a))
        case "--apps": o.apps += list(value(a))
        case "--no-wait": o.wait = false
        case "--climb": o.climb = value(a)
        case "-h", "--help", "help": print(usage); exit(0)
        default:
            if o.command.isEmpty, !a.hasPrefix("-") { o.command = a } else { fail("unknown argument \(a)\n\(usage)", code: 64) }
        }
    }
    return o
}

func iso(_ ms: Double) -> String {
    let f = ISO8601DateFormatter()
    f.timeZone = .current
    return f.string(from: Date(timeIntervalSince1970: ms / 1000))
}

func printStatus(_ blocker: HostsPFWebBlocker) {
    let s = blocker.status()
    print("helper installed: \(s.isInstalled ? "yes" : "no")  (\(blocker.paths.helperBinary.path))")
    print("helper running:   \(s.isRunning ? "yes" : "no")\(s.version.map { ", version \($0)" } ?? "")")
    if let p = s.activePlan {
        let left = Int(((p.endsAt - currentTimeMs()) / 1000).rounded())
        print("active block:     \(p.climbId), until \(iso(p.endsAt)) (\(left / 60)m \(left % 60)s left)")
        print("domains (\(p.domains.count)):      \(p.domains.joined(separator: ", "))")
    } else {
        print("active block:     none")
    }
    if let raw = blocker.readStatus() {
        print("pf enabled by Summit: \(raw.pfEnabled ? "yes" : "no"), blocked addresses: \(raw.blockedAddressCount)")
    }
    if let e = s.lastError { print("last error:       \(e)") }
    for r in s.recentRequests.suffix(5) {
        print("request \(r.requestId ?? "?"): \(r.outcome.rawValue) - \(r.detail) (\(iso(r.at)))")
    }
}

/// Shows a plain placeholder trail-closed screen for blocked apps (the real art lives in the app).
@MainActor
final class CLIOverlayController: AppBlockerDelegate {
    let overlay: TrailClosedOverlay<PlaceholderTrailClosedView>
    let plan: BlockPlan

    init(plan: BlockPlan) {
        self.plan = plan
        overlay = TrailClosedOverlay { ctx in PlaceholderTrailClosedView(context: ctx, endsAt: plan.endsAt) }
        overlay.onBackToWork = { print("back to work") }
    }

    func appBlocker(_ blocker: AppBlocker, didBlock event: BlockedAppEvent) {
        print("hid \(event.app.localizedName ?? event.app.bundleIdentifier ?? "?") (\(event.trigger))")
        if event.wantsOverlay { overlay.show(for: event) }
    }

    func appBlocker(_ blocker: AppBlocker, didActivateAllowedApp app: RunningApp) {
        if overlay.isVisible { overlay.dismiss() }
    }

    func appBlockerPlanDidEnd(_ blocker: AppBlocker) {
        overlay.dismiss()
        print("climb over: apps unblocked")
        exit(0)
    }
}

struct PlaceholderTrailClosedView: View {
    let context: TrailClosedContext
    let endsAt: Double

    var body: some View {
        ZStack {
            Color(red: 0.97, green: 0.945, blue: 0.894).opacity(0.97)
            VStack(spacing: 18) {
                Text("Trail closed").font(.system(size: 44, weight: .bold))
                Text("\(context.appName) is closed until the climb ends.").font(.title2)
                TimelineView(.periodic(from: .now, by: 1)) { tl in
                    let left = Swift.max(0, Int((endsAt / 1000 - tl.date.timeIntervalSince1970).rounded()))
                    Text(String(format: "%d:%02d left", left / 60, left % 60)).font(.title3.monospacedDigit())
                }
                Button("Back to work", action: context.backToWork)
                    .keyboardShortcut(.defaultAction)
                    .controlSize(.large)
            }
            .foregroundStyle(Color(red: 0.17, green: 0.18, blue: 0.23))
        }
        .ignoresSafeArea()
    }
}

@MainActor
func runCLI() {
    let o = parse(Array(CommandLine.arguments.dropFirst()))
    let paths = o.root.map { HelperPaths(root: $0) } ?? .system
    let blocker = HostsPFWebBlocker(paths: paths)
    let helperDefault = Bundle.main.executableURL?.deletingLastPathComponent().appendingPathComponent("summit-blockd")

    switch o.command {
    case "status":
        printStatus(blocker)

    case "install":
        guard o.root == nil else { fail("install always targets the real system; drop --root (use summit-blockd --sandbox for dry runs)") }
        guard let src = o.helper.map({ URL(fileURLWithPath: $0) }) ?? helperDefault else { fail("pass --helper PATH") }
        print("Installing \(src.path) as \(HelperConstants.label). macOS will ask for your password once.")
        do { try HelperInstaller(helperSource: src).install() } catch { fail("\(error)") }
        Thread.sleep(forTimeInterval: 1.5)
        printStatus(blocker)

    case "uninstall":
        guard o.root == nil else { fail("uninstall always targets the real system; drop --root") }
        do {
            try HelperInstaller(helperSource: helperDefault ?? URL(fileURLWithPath: "/nonexistent")).uninstall(force: o.force)
            print("Uninstalled. /etc/hosts and pf restored.")
        } catch HelperInstaller.InstallError.climbActive {
            fail("a block is active; wait for it to end or pass --force")
        } catch { fail("\(error)") }

    case "start":
        guard let minutes = o.minutes else { fail("start needs --minutes N", code: 64) }
        guard !o.domains.isEmpty || !o.apps.isEmpty else { fail("start needs --domains and/or --apps", code: 64) }
        let now = currentTimeMs()
        let plan = BlockPlan(climbId: o.climb ?? "blockctl-\(Int64(now))", startsAt: now, endsAt: now + minutes * 60_000,
                             sites: o.domains, apps: o.apps)
        if !o.domains.isEmpty {
            guard !plan.domains.isEmpty else { fail("none of the domains are valid") }
            do {
                let id = try blocker.block(plan)
                print("sent \(plan.webRequest(requestId: id).domains.count) domains for climb \(plan.climbId) to the helper (request \(id))")
                if o.wait {
                    let r = try blocker.waitForReceipt(id)
                    print("helper: \(r.outcome.rawValue) - \(r.detail)")
                }
            } catch { fail("\(error)") }
        }
        if !plan.appBundleIDs.isEmpty {
            print("hiding \(plan.appBundleIDs.joined(separator: ", ")) until \(iso(plan.endsAt)); keep this running (Ctrl-C stops app blocking only)")
            let app = NSApplication.shared
            app.setActivationPolicy(.accessory)
            let controller = CLIOverlayController(plan: plan)
            let appBlocker = AppBlocker(workspace: NSWorkspaceProvider())
            appBlocker.delegate = controller
            appBlocker.start(plan)
            withExtendedLifetime((controller, appBlocker)) { app.run() }
        }

    case "end":
        guard let climb = o.climb ?? blocker.status().activePlan?.climbId else { fail("no active block to end (pass --climb ID to send anyway)") }
        do {
            let id = try blocker.end(climbId: climb)
            print("asked the helper to end climb \(climb) (request \(id))")
            if o.wait {
                let r = try blocker.waitForReceipt(id)
                print("helper: \(r.outcome.rawValue) - \(r.detail)")
            }
        } catch { fail("\(error)") }

    case "":
        print(usage)
    default:
        fail("unknown command \(o.command)\n\(usage)", code: 64)
    }
}

MainActor.assumeIsolated { runCLI() }
