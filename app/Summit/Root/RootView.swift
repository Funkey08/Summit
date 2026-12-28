import SummitCore
import SwiftUI

/// Root: the planning sections with their top bar, or the climb, or the
/// summit; the permit sits on top when it is open.
struct RootView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    private enum Route: Hashable { case sections, climb, summit }

    private var route: Route {
        if model.session != nil { return .climb }
        if model.celebrated != nil { return .summit }
        return .sections
    }

    var body: some View {
        let _ = BackdropTone.useImageLook(model.settings.sceneStyle)
        ZStack {
            switch route {
            case .climb:
                ClimbView()
                    .transition(.opacity)
            case .summit:
                SummitView()
                    .transition(.opacity.combined(with: .scale(scale: 1.02)))
            case .sections:
                if let err = model.loadError {
                    LoadErrorView(message: err)
                } else {
                    SectionsView()
                        .transition(.opacity)
                }
            }
            if let pending = model.pending {
                if model.startGesture == .tear {
                    PermitView(pending: pending, initiallyTorn: model.snapshotPermitTorn, initialTear: model.snapshotPermitTear)
                        .transition(.opacity)
                        .zIndex(10)
                } else {
                    CarabinerPermitView(pending: pending, initiallyClipped: model.snapshotClipped, initialClip: model.snapshotClip)
                        .transition(.opacity)
                        .zIndex(10)
                }
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: route)
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: model.pending != nil)
        .environment(\.sceneLibraries, SceneLibraries(library: model.library))
        .environment(\.sceneStyle, model.settings.sceneStyle)
        .background(Palette.sand)
    }
}

/// The tabbed sections: Expedition, Atlas, Sketch, Logbook, Rules, Settings.
struct SectionsView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Namespace private var posterNS

    var body: some View {
        ZStack(alignment: .top) {
            page(model.tab)
                .id(model.fontPairing)
                .id(model.tab)
                .transition(pageTransition)
            TopBar()
                // The Atlas climb sheet rises over the top bar's height: the bar steps out (no
                // half-covered tabs); Esc, the close mark or a click outside bring it back.
                .opacity(model.tab == .atlas ? 1 - model.atlasSheetStepOut : 1)
                .allowsHitTesting(!(model.poster != nil && model.tab == .atlas))
            // The poster sits over everything, the top bar included.
            if let id = model.poster {
                if model.tab == .atlas {
                    // The Atlas card opens the climb sheet (paper form + taped poster).
                    AtlasSheet(id: id)
                        .transition(.opacity)
                        .zIndex(5)
                } else {
                    PosterView(id: id)
                        .transition(.opacity)
                        .zIndex(5)
                }
            }
        }
        .environment(\.posterNamespace, posterNS)
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.tab)
        .clipped()
    }

    @ViewBuilder private func page(_ t: AppTab) -> some View {
        switch t {
        case .expedition:
            // The Settings > Layout choice (SUMMIT_SNAPSHOT_LAYOUT overrides it for snapshots).
            switch model.expeditionLayout {
            case .ticket: ExpeditionView()
            case .drawer: DrawerExpeditionView()
            case .framed: FramedExpeditionView()
            }
        case .atlas: AtlasView()
        case .sketch: SketchView()
        case .logbook: LogbookView()
        case .rules: RulesView()
        case .settings: SettingsView(creditsInitiallyShown: model.snapshotCreditsShown)
        }
    }

    /// A short slide in the direction of travel plus a fade.
    private var pageTransition: AnyTransition {
        if reduceMotion { return .opacity }
        let dx: CGFloat = model.tabForward ? 36 : -36
        return .asymmetric(
            insertion: .offset(x: dx).combined(with: .opacity),
            removal: .offset(x: -dx * 0.5).combined(with: .opacity)
        )
    }
}

/// The wordmark and the section tabs. Light on scenes, ink on paper.
struct TopBar: View {
    @Environment(AppModel.self) private var model
    @Namespace private var ns

    static let height: CGFloat = 60
    /// Room for the window's traffic lights.
    static let leading: CGFloat = 86

    var body: some View {
        let onScene = model.tab.onScene
        HStack(spacing: 0) {
            Wordmark(color: onScene ? .white : Palette.ink)
                .shadow(color: onScene ? .black.opacity(0.25) : .clear, radius: 0, x: 0, y: 1)
            Spacer(minLength: 20)
            HStack(spacing: 2) {
                ForEach(AppTab.allCases) { t in
                    tabButton(t, onScene: onScene)
                }
            }
            .padding(3)
            .background(Capsule().fill(onScene ? Palette.glass : Palette.ink.opacity(0.05)))
        }
        .padding(.leading, Self.leading)
        .padding(.trailing, 24)
        .frame(height: Self.height)
        .background(onScene ? Color.clear : (model.tab.onDesk ? Palette.kraft : Palette.sand))
    }

    private func tabButton(_ t: AppTab, onScene: Bool) -> some View {
        let on = model.tab == t
        return Button {
            model.show(t)
        } label: {
            HStack(spacing: 5) {
                if t == .settings {
                    Image(systemName: "gearshape").font(.system(size: 12, weight: .semibold))
                } else {
                    Text(t.title)
                }
            }
            .font(Typo.body(13, on ? .semibold : .medium))
            .foregroundStyle(on ? (onScene ? Palette.ink : .white) : (onScene ? .white : Palette.ink))
            .padding(.horizontal, t == .settings ? 10 : 13)
            .frame(height: 28)
            .background {
                if on {
                    Capsule()
                        .fill(onScene ? .white : Palette.ink)
                        .matchedGeometryEffect(id: "tab", in: ns)
                }
            }
            .contentShape(Capsule())
        }
        .buttonStyle(PressableStyle())
        .accessibilityLabel(t == .settings ? "Settings" : t.title)
        .accessibilityAddTraits(on ? .isSelected : [])
    }
}

struct LoadErrorView: View {
    var message: String

    var body: some View {
        VStack(spacing: 12) {
            MountainGlyph().fill(Palette.muted).frame(width: 60, height: 38)
            Text("Summit can't open its maps").font(Typo.body(20, .semibold))
            Text(message).font(Typo.body(13)).foregroundStyle(Palette.muted)
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}
