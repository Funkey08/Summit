import SwiftUI

/// Settings > Start a climb by: clipping the carabiner (default) or tearing the pack tag.
/// Same card and choice style as the Layout section.
struct StartSettingsSection: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        RuleCard {
            Text("Start a climb by").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            HStack(alignment: .top, spacing: 14) {
                ForEach(StartGesture.allCases) { g in
                    StartChoice(gesture: g, selected: model.startGesture == g) {
                        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.startGesture = g }
                    }
                }
            }
            Text("The small ritual on the trail permit before a climb begins.")
                .font(Typo.body(12))
                .foregroundStyle(Palette.muted)
        }
    }
}

/// One start option: a small drawing, its name, a check, and one line of explanation.
struct StartChoice: View {
    var gesture: StartGesture
    var selected: Bool
    var action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(alignment: .top, spacing: 12) {
                glyph
                    .frame(width: 34, height: 46)
                    .accessibilityHidden(true)
                VStack(alignment: .leading, spacing: 6) {
                    HStack {
                        Text(gesture.label).font(Typo.body(14, .semibold)).foregroundStyle(Palette.ink)
                        Spacer()
                        Image(systemName: selected ? "checkmark.circle.fill" : "circle")
                            .foregroundStyle(selected ? Palette.accent : Palette.muted.opacity(0.6))
                            .contentTransition(.symbolEffect(.replace))
                            .accessibilityHidden(true)
                    }
                    Text(gesture.blurb)
                        .font(Typo.body(11.5))
                        .foregroundStyle(Palette.muted)
                        .fixedSize(horizontal: false, vertical: true)
                        .frame(maxWidth: .infinity, alignment: .leading)
                }
            }
            .padding(10)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .background(RoundedRectangle(cornerRadius: 12, style: .continuous).fill(selected ? Color.white : Color.clear))
            .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(selected ? Palette.accent : Palette.land, lineWidth: selected ? 2 : 1))
            .contentShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
        }
        .buttonStyle(PressableStyle())
        .accessibilityLabel(gesture.label)
        .accessibilityHint(gesture.blurb)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }

    @ViewBuilder private var glyph: some View {
        switch gesture {
        case .carabiner:
            CarabinerMark(gate: 0)
                .frame(width: 26, height: 44)
        case .tear:
            // a small orange tag with its dashed perforation
            ZStack(alignment: .leading) {
                RoundedRectangle(cornerRadius: 4, style: .continuous).fill(Palette.accent)
                    .frame(width: 24, height: 38)
                    .offset(x: 6)
                Rectangle().fill(Palette.paper)
                    .frame(width: 2, height: 30)
                    .mask(VStack(spacing: 2) { ForEach(0..<8, id: \.self) { _ in Rectangle().frame(height: 2) } })
                    .offset(x: 8)
            }
            .frame(width: 34, height: 46)
        }
    }
}
