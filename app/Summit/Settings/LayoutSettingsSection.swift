import SwiftUI

/// Settings > Layout: how the Expedition lays out its poster and plan (ticket, drawer,
/// framed print). Its own section so other Settings additions merge beside it.
struct LayoutSettingsSection: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        RuleCard {
            Text("Layout").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            HStack(alignment: .top, spacing: 14) {
                ForEach(ExpeditionLayout.allCases) { layout in
                    LayoutChoice(layout: layout, selected: model.expeditionLayout == layout) {
                        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.expeditionLayout = layout }
                    }
                }
            }
            Text("How the Expedition shows the mountain and your plan.")
                .font(Typo.body(12))
                .foregroundStyle(Palette.muted)
        }
    }
}

/// One layout option: its name, a check, and one line of explanation (the Menu choice's style).
struct LayoutChoice: View {
    var layout: ExpeditionLayout
    var selected: Bool
    var action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(alignment: .leading, spacing: 6) {
                HStack {
                    Text(layout.label).font(Typo.body(14, .semibold)).foregroundStyle(Palette.ink)
                    Spacer()
                    Image(systemName: selected ? "checkmark.circle.fill" : "circle")
                        .foregroundStyle(selected ? Palette.accent : Palette.muted.opacity(0.6))
                        .contentTransition(.symbolEffect(.replace))
                        .accessibilityHidden(true)
                }
                Text(layout.blurb)
                    .font(Typo.body(11.5))
                    .foregroundStyle(Palette.muted)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: .infinity, alignment: .leading)
            }
            .padding(10)
            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            .background(RoundedRectangle(cornerRadius: 12, style: .continuous).fill(selected ? Color.white : Color.clear))
            .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(selected ? Palette.accent : Palette.land, lineWidth: selected ? 2 : 1))
            .contentShape(RoundedRectangle(cornerRadius: 12, style: .continuous))
        }
        .buttonStyle(PressableStyle())
        .accessibilityLabel("\(layout.label) layout")
        .accessibilityHint(layout.blurb)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}
