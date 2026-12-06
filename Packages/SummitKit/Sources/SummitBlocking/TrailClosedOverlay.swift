import AppKit
import SwiftUI

/// What the overlay's content view gets: the blocked app or website and the actions.
public struct TrailClosedContext {
    /// The blocked app's name, e.g. "Discord" (for a website, its domain).
    public var appName: String
    public var bundleIdentifier: String?
    /// The blocked website on the user's list, e.g. "reddit.com"; nil for an app.
    public var site: String?
    /// Call to leave the overlay and go back to work (runs the overlay's
    /// ``TrailClosedOverlay/onBackToWork`` hook, then dismisses).
    public var backToWork: () -> Void
}

/// The window mechanics of the trail-closed screen (the art is supplied by the
/// app as a SwiftUI view): a borderless panel covering the screen where the
/// blocked app's window was, above normal windows, on every Space and beside
/// full-screen apps.
@MainActor
public final class TrailClosedOverlay<Content: View> {
    /// Called when the user chooses "Back to work" (before the overlay is dismissed).
    public var onBackToWork: (() -> Void)?
    public private(set) var currentApp: RunningApp?
    /// The blocked website the overlay is covering, if it is showing one.
    public private(set) var currentSite: String?

    private let makeContent: (TrailClosedContext) -> Content
    private var panel: TrailClosedPanel?

    public init(@ViewBuilder content: @escaping (TrailClosedContext) -> Content) {
        self.makeContent = content
    }

    public var isVisible: Bool { panel?.isVisible ?? false }

    /// Shows (or moves) the overlay for a blocked app.
    public func show(for event: BlockedAppEvent) {
        show(appName: event.app.localizedName ?? event.app.bundleIdentifier ?? "This app",
             bundleIdentifier: event.app.bundleIdentifier, near: event.windowFrame)
        currentApp = event.app
        currentSite = nil
    }

    /// Shows (or moves) the overlay over a browser whose front tab is a blocked site.
    public func show(for event: BlockedTabEvent) {
        show(appName: event.site, bundleIdentifier: event.app.bundleIdentifier, site: event.site, near: event.windowFrame)
        currentApp = event.app
        currentSite = event.site
    }

    /// Shows the overlay on the screen holding most of `windowFrame` (else the main screen).
    public func show(appName: String, bundleIdentifier: String?, site: String? = nil, near windowFrame: CGRect?) {
        let screen = Self.screen(for: windowFrame)
        let frame = screen?.frame ?? NSRect(x: 0, y: 0, width: 1280, height: 800)
        let context = TrailClosedContext(appName: appName, bundleIdentifier: bundleIdentifier, site: site) { [weak self] in
            self?.backToWork()
        }
        let p = panel ?? Self.makePanel()
        p.contentView = NSHostingView(rootView: makeContent(context))
        p.setFrame(frame, display: true)
        p.orderFrontRegardless()
        p.makeKey()
        panel = p
    }

    /// Hides the overlay (an allowed app was chosen, or the climb ended).
    public func dismiss() {
        panel?.orderOut(nil)
        panel?.contentView = nil
        currentApp = nil
        currentSite = nil
    }

    private func backToWork() {
        onBackToWork?()
        dismiss()
    }

    private static func makePanel() -> TrailClosedPanel {
        let p = TrailClosedPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel],
                                 backing: .buffered, defer: false)
        // Above normal and floating windows, below the screen saver and alerts.
        p.level = NSWindow.Level(rawValue: NSWindow.Level.floating.rawValue + 1)
        p.collectionBehavior = [.canJoinAllSpaces, .fullScreenAuxiliary, .stationary, .ignoresCycle]
        p.isOpaque = false
        p.backgroundColor = .clear
        p.hasShadow = false
        p.hidesOnDeactivate = false
        p.isReleasedWhenClosed = false
        p.isMovable = false
        p.animationBehavior = .none
        return p
    }

    /// The screen that holds most of `frame`, else the main screen.
    static func screen(for frame: CGRect?) -> NSScreen? {
        guard let frame, !frame.isEmpty else { return NSScreen.main ?? NSScreen.screens.first }
        let best = NSScreen.screens.max { a, b in
            area(a.frame.intersection(frame)) < area(b.frame.intersection(frame))
        }
        if let best, area(best.frame.intersection(frame)) > 0 { return best }
        return NSScreen.main ?? NSScreen.screens.first
    }

    private static func area(_ r: CGRect) -> CGFloat { r.isNull ? 0 : r.width * r.height }
}

/// A borderless panel that can take key focus (so the content's buttons and
/// keyboard shortcuts work) without activating Summit.
final class TrailClosedPanel: NSPanel {
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { false }
}
