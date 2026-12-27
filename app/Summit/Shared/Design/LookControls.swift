import SummitCore
import SummitScene
import SwiftUI

/// A row of icon pills; the chosen one slides under (matched geometry) and opens
/// to show its label. Used for the set-off time, the season and Sketch's season.
struct IconSegments<ID: Hashable>: View {
    struct Item {
        var id: ID
        var label: String
        var symbol: String?
        var help: String
    }

    var items: [Item]
    var selection: ID
    /// The version that sits on a scene or a dark backdrop.
    var dark: Bool = false
    /// Show every label, not only the chosen one's.
    var labelsAlways: Bool = false
    /// Printed on paper (the poster ticket): no track or pill, the chosen item in ink with an
    /// accent rule under it, like the ticket's printed durations.
    var printed: Bool = false
    /// The printed inks (chosen, other): paper ink by default; cream when printed on a dark scene.
    var printedInk: Color = Palette.ink
    var printedMuted: Color = Palette.muted
    var choose: (ID) -> Void
    @Namespace private var ns

    var body: some View {
        HStack(spacing: 2) {
            ForEach(items, id: \.id) { item in
                let on = item.id == selection
                Button { choose(item.id) } label: {
                    HStack(spacing: 5) {
                        if let symbol = item.symbol {
                            Image(systemName: symbol).font(.system(size: 11.5, weight: .semibold))
                        }
                        if on || labelsAlways || item.symbol == nil {
                            Text(item.label)
                                .font(Typo.body(12.5, on ? .semibold : .medium))
                                .lineLimit(1)
                                .fixedSize()
                                .transition(.opacity.combined(with: .scale(scale: 0.9, anchor: .leading)))
                        }
                    }
                    .foregroundStyle(printed ? (on ? printedInk : printedMuted)
                                     : on ? (dark ? Palette.ink : .white) : (dark ? Color.white.opacity(0.88) : Palette.ink.opacity(0.78)))
                    .padding(.horizontal, printed ? 6 : on || labelsAlways ? 11 : 8)
                    .frame(minWidth: printed ? 24 : 30, minHeight: printed ? 26 : 28)
                    .background {
                        if on && !printed {
                            Capsule()
                                .fill(dark ? Color.white : Palette.ink)
                                .matchedGeometryEffect(id: "pill", in: ns)
                        }
                    }
                    .overlay(alignment: .bottom) {
                        if on && printed {
                            Rectangle().fill(Palette.accent).frame(height: 2)
                                .padding(.horizontal, 4)
                                .matchedGeometryEffect(id: "rule", in: ns)
                        }
                    }
                    .contentShape(Capsule())
                }
                .buttonStyle(PressableStyle())
                .help(item.help)
                .accessibilityLabel(item.label)
                .accessibilityAddTraits(on ? .isSelected : [])
            }
        }
        .padding(printed ? 0 : 3)
        .background(Capsule().fill(printed ? Color.clear : dark ? Palette.glass : Palette.ink.opacity(0.06)))
    }
}

/// The set-off time and season controls for a catalog peak (Expedition and the
/// poster). The season row only shows where seasons visibly change the view
/// (``SeasonRule``). The scene previews every choice at once (SceneHost crossfades).
struct LookControls: View {
    var mountain: Mountain
    @Binding var look: SceneLook
    var dark: Bool = false
    /// Rows stacked (plan card) or side by side (poster).
    var stacked: Bool = true
    /// Show only one of the two controls, without its caption (a host lays out its own labels).
    var only: Part? = nil
    /// With `only`: printed on paper (no track or pill), for the poster ticket.
    var printed: Bool = false
    /// The printed inks (chosen, other) when printed straight on a scene.
    var printedInk: Color = Palette.ink
    var printedMuted: Color = Palette.muted
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    enum Part { case setOff, season }

    var body: some View {
        let seasons = SeasonRule.applies(to: mountain)
        let layout = stacked ? AnyLayout(VStackLayout(alignment: .leading, spacing: 9))
                             : AnyLayout(HStackLayout(alignment: .center, spacing: 22))
        if let only {
            switch only {
            case .setOff:
                IconSegments(items: timeItems, selection: look.timeOfDay, dark: dark, printed: printed, printedInk: printedInk, printedMuted: printedMuted) { t in
                    update { $0.timeOfDay = t }
                }
                .accessibilityLabel("Set off")
            case .season:
                if seasons {
                    IconSegments(items: seasonItems, selection: look.shownSeason(for: mountain), dark: dark, printed: printed, printedInk: printedInk, printedMuted: printedMuted) { s in
                        update { $0.season = s == SeasonRule.typical(for: mountain) ? nil : s }
                    }
                    .accessibilityLabel("Season")
                }
            }
        } else {
        layout {
            row("Set off") {
                IconSegments(items: timeItems, selection: look.timeOfDay, dark: dark) { t in
                    update { $0.timeOfDay = t }
                }
            }
            if seasons {
                row("Season") {
                    IconSegments(items: seasonItems, selection: look.shownSeason(for: mountain), dark: dark) { s in
                        update { $0.season = s == SeasonRule.typical(for: mountain) ? nil : s }
                    }
                }
                .transition(.opacity.combined(with: .offset(y: 4)))
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: seasons)
        }
    }

    private func update(_ edit: (inout SceneLook) -> Void) {
        var l = look
        edit(&l)
        withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { look = l }
    }

    private func row(_ title: String, @ViewBuilder _ content: () -> some View) -> some View {
        HStack(spacing: 10) {
            Text(title)
                .kickerStyle(dark ? .white.opacity(0.82) : Palette.muted, size: 10)
                .frame(width: stacked ? 54 : nil, alignment: .leading)
                .fixedSize()
            content()
        }
    }

    private var timeItems: [IconSegments<TimeOfDay>.Item] {
        let real = SummitFormat.clock(mountain.trail.hour(at: 0))
        return TimeOfDay.allCases.map { t in
            let help: String
            if let h = t.setOffHour(for: mountain) {
                help = "Set off at \(SummitFormat.clock(h)) (\(t.label.lowercased()))"
            } else {
                help = "The route's real timing: set off at \(real)"
            }
            return .init(id: t, label: t.label, symbol: t.symbol, help: help)
        }
    }

    private var seasonItems: [IconSegments<Season>.Item] {
        let usual = SeasonRule.typical(for: mountain)
        return Season.allCases.map { s in
            .init(id: s, label: s.lookLabel, symbol: s.lookSymbol,
                  help: s == usual ? "\(s.lookLabel), the season of the real climb" : s.lookLabel)
        }
    }
}
