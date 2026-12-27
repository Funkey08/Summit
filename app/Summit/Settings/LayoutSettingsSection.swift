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

/// The Expedition's small picture under "Plan your climbs on": the poster with the chosen layout's
/// plan (a ticket stub, a side drawer, or a paper frame with a luggage tag), mountain first.
struct ExpeditionThumb: View {
    var layout: ExpeditionLayout

    var body: some View {
        ZStack {
            if layout == .framed { Palette.paper }
            ZStack(alignment: .bottomLeading) {
                LinearGradient(colors: [Color(hex: 0x34437A), Color(hex: 0x6F5C80)], startPoint: .top, endPoint: .bottom)
                MountainGlyph().fill(Color(hex: 0x202B4E)).frame(width: 150, height: 52).offset(x: 90)
                // The poster title, top left.
                VStack(alignment: .leading, spacing: 4) {
                    Rectangle().fill(Color.white.opacity(0.92)).frame(width: 58, height: 7)
                    Rectangle().fill(Color.white.opacity(0.6)).frame(width: 36, height: 3)
                }
                .padding(.leading, 10).padding(.top, 10)
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                switch layout {
                case .ticket:
                    Rectangle().fill(Palette.paper).frame(width: 34, height: 13).padding(10)
                case .drawer:
                    Rectangle().fill(Palette.paper.opacity(0.9)).frame(width: 36)
                        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .trailing)
                case .framed:
                    EmptyView()
                }
            }
            .clipped()
            .padding(layout == .framed ? 6 : 0)
            if layout == .framed {
                RoundedRectangle(cornerRadius: 2).fill(Color(hex: 0xD8C29B)).frame(width: 30, height: 15)
                    .overlay(alignment: .leading) { Circle().fill(Palette.paper).frame(width: 4, height: 4).padding(.leading, 4) }
                    .padding(.leading, 14).padding(.bottom, 12)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
            }
        }
        .accessibilityHidden(true)
    }
}
