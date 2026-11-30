import AppKit
import SwiftUI

/// Entry point. `--snapshot <dir>` (Debug builds only) renders every screen to
/// PNGs and quits without showing a window; otherwise the SwiftUI app runs.
@main
enum Main {
    static func main() {
        Fonts.registerBundled()
        #if DEBUG
        let args = CommandLine.arguments
        if let i = args.firstIndex(of: "--snapshot"), i + 1 < args.count {
            SnapshotRunner.run(outputDirectory: URL(fileURLWithPath: args[i + 1], isDirectory: true))
            return
        }
        #endif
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

struct SummitApp: App {
    @State private var model: AppModel
    private let controller: ClimbController

    init() {
        let m = AppModel(store: .standard(), dataDirectory: AppResources.dataDirectory)
        _model = State(initialValue: m)
        controller = ClimbController(model: m)
        controller.resume()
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
