import AppKit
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
}

struct SummitApp: App {
    @NSApplicationDelegateAdaptor(SummitAppDelegate.self) private var appDelegate
    @State private var model: AppModel
    private let controller: ClimbController

    init() {
        let m = AppModel(store: .standard(), dataDirectory: AppResources.dataDirectory)
        _model = State(initialValue: m)
        let c = ClimbController(model: m)
        controller = c
        SummitAppDelegate.onLaunch = { [c] in c.resume() }
    }

    var body: some Scene {
        Window("Summit", id: "main") {
            RootView()
                .environment(model)
                .frame(minWidth: 1100, minHeight: 720)
        }
        .windowStyle(.hiddenTitleBar)
        .defaultSize(width: 1280, height: 820)
        .windowResizability(.contentMinSize)
        .commands {
            CommandGroup(replacing: .newItem) {}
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
