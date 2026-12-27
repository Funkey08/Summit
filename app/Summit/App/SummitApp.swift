import AppKit
import SummitCore
import SwiftUI

/// Entry point. `--snapshot <dir>` (Debug builds only) renders every screen to
/// PNGs and quits without showing a window; otherwise the SwiftUI app runs.
@main
enum Main {
    static func main() {
        Fonts.registerBundled()
        let args = CommandLine.arguments
        #if DEBUG
        if let i = args.firstIndex(of: "--snapshot"), i + 1 < args.count {
            SnapshotRunner.run(outputDirectory: URL(fileURLWithPath: args[i + 1], isDirectory: true))
            return
        }
        #else
        if args.contains("--snapshot") {
            // Never fall through to the real app (it would resume a climb and block).
            FileHandle.standardError.write(Data("Summit: --snapshot works in Debug builds only.\n".utf8))
            exit(2)
        }
        #endif
        // Demo mode (comparison builds, `tools/overnight/build_app.sh`): a bundle id under com.summit.compare. or
        // `--demo <label>` runs with its own state file and no blocking, so builds of several branches can run side by
        // side without touching the real logbook, the blocklists or the website helper.
        if let id = Bundle.main.bundleIdentifier, id.hasPrefix("com.summit.compare.") {
            Demo.label = (Bundle.main.object(forInfoDictionaryKey: "CFBundleName") as? String) ?? String(id.dropFirst(19))
        } else if let i = args.firstIndex(of: "--demo") {
            Demo.label = i + 1 < args.count ? args[i + 1] : "demo"
        }
        // One Summit at a time: two copies would both enforce (and overwrite) the same climb.
        let me = ProcessInfo.processInfo.processIdentifier
        if let id = Bundle.main.bundleIdentifier,
           let other = NSRunningApplication.runningApplications(withBundleIdentifier: id).first(where: { $0.processIdentifier != me }) {
            other.activate()
            return
        }
        SummitApp.main()
    }
}

/// Demo mode: set before the app starts (see `Main`).
enum Demo {
    nonisolated(unsafe) static var label: String?
    static var isOn: Bool { label != nil }

    /// `~/Library/Application Support/Summit Demo/<label>/state.json`, never the real state.
    static func store() -> StateStore {
        let base = FileManager.default.urls(for: .applicationSupportDirectory, in: .userDomainMask).first
        let safe = (label ?? "demo").map { $0.isLetter || $0.isNumber || $0 == "-" ? $0 : "-" }
        return StateStore(url: base?.appendingPathComponent("Summit Demo", isDirectory: true)
            .appendingPathComponent(String(safe), isDirectory: true).appendingPathComponent("state.json"))
    }
}

/// The app bundle's resources.
enum AppResources {
    /// extension/data, bundled as the `data` folder reference.
    static var dataDirectory: URL? {
        guard let url = Bundle.main.resourceURL?.appendingPathComponent("data", isDirectory: true),
              FileManager.default.fileExists(atPath: url.appendingPathComponent("catalog.json").path) else { return nil }
        return url
    }
}

/// Resumes a stored climb once AppKit is up (NSApp is still nil inside App.init).
final class SummitAppDelegate: NSObject, NSApplicationDelegate {
    /// Set in App.init (before the adaptor's delegate necessarily exists).
    @MainActor static var onLaunch: (() -> Void)?
    func applicationDidFinishLaunching(_ notification: Notification) {
        MainActor.assumeIsolated {
            Self.onLaunch?()
            Self.onLaunch = nil
        }
    }

    /// Describes the running climb ("Mt. Fuji", "18 min to go"), nil when there is none.
    @MainActor static var runningClimb: (() -> (mountain: String, left: String)?)?

    /// Quitting mid-climb asks first: while Summit is closed, apps are not
    /// hidden and blocked sites get no trail-closed screen. Logging out,
    /// restarting and shutting down are never held up.
    func applicationShouldTerminate(_ sender: NSApplication) -> NSApplication.TerminateReply {
        MainActor.assumeIsolated {
            guard let climb = Self.runningClimb?(), !Self.isSystemQuit() else { return .terminateNow }
            let alert = NSAlert()
            alert.alertStyle = .warning
            alert.messageText = "Quit Summit during your climb?"
            alert.informativeText = "You're on \(climb.mountain) with \(climb.left). While Summit is closed, blocked apps can open and blocked sites won't show the trail-closed screen; the website helper keeps blocking sites. The climb keeps counting, and Summit picks it up when you open it again."
            alert.addButton(withTitle: "Keep Climbing")
            alert.addButton(withTitle: "Quit Anyway")
            NSApp.activate()
            return alert.runModal() == .alertSecondButtonReturn ? .terminateNow : .terminateCancel
        }
    }

    /// A quit sent by logout, restart or shutdown (the quit Apple Event carries a reason).
    private static func isSystemQuit() -> Bool {
        guard let event = NSAppleEventManager.shared().currentAppleEvent,
              event.eventID == kAEQuitApplication,
              let reason = event.attributeDescriptor(forKeyword: AEKeyword(kAEQuitReason))?.enumCodeValue else { return false }
        return [kAELogOut, kAEReallyLogOut, kAEShowRestartDialog, kAERestart, kAEShowShutdownDialog, kAEShutDown]
            .map { OSType($0) }.contains(reason)
    }
}

struct SummitApp: App {
    @NSApplicationDelegateAdaptor(SummitAppDelegate.self) private var appDelegate
    @State private var model: AppModel
    private let controller: ClimbController

    init() {
        let m = AppModel(store: Demo.isOn ? Demo.store() : .standard(), dataDirectory: AppResources.dataDirectory)
        _model = State(initialValue: m)
        let c = ClimbController(model: m, blocking: !Demo.isOn)
        controller = c
        SummitAppDelegate.onLaunch = { [c] in c.resume() }
        SummitAppDelegate.runningClimb = { [m] in
            guard let s = m.session, !s.isDue(at: Date().timeIntervalSince1970 * 1000) else { return nil }
            let mins = max(1, Int((s.remainingMs(at: Date().timeIntervalSince1970 * 1000) / 60_000).rounded(.up)))
            let left = mins >= 60 ? "\(mins / 60) h \(mins % 60) min to go" : mins == 1 ? "1 minute to go" : "\(mins) minutes to go"
            return (m.climbMountain?.name ?? "your mountain", left)
        }
    }

    var body: some Scene {
        Window("Summit", id: "main") {
            RootView()
                .environment(model)
                .frame(minWidth: 1100, minHeight: 720)
                .overlay(alignment: .bottomTrailing) {
                    if let label = Demo.label {
                        // which build this is, when several run side by side
                        Text("DEMO · \(label)")
                            .font(.system(size: 11, weight: .semibold, design: .monospaced))
                            .padding(.horizontal, 8).padding(.vertical, 4)
                            .background(.black.opacity(0.55), in: Capsule())
                            .foregroundStyle(.white)
                            .padding(10)
                            .allowsHitTesting(false)
                    }
                }
        }
        .windowStyle(.hiddenTitleBar)
        .defaultSize(width: 1280, height: 820)
        .windowResizability(.contentMinSize)
        .commands {
            CommandGroup(replacing: .newItem) {}
            // ⌘P toggles the Expedition's plan rail, so no Print item.
            CommandGroup(replacing: .printItem) {}
            CommandMenu("Go") {
                ForEach(Array(AppTab.allCases.enumerated()), id: \.element) { i, t in
                    Button(t.title) { withAnimation(Motion.page) { model.show(t) } }
                        .keyboardShortcut(KeyEquivalent(Character("\(i + 1)")), modifiers: .command)
                        .disabled(model.session != nil)
                }
            }
        }
    }
}
