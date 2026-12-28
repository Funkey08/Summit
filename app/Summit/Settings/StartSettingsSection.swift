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
            CarabinerMark(gate: 0, onPaper: true)
                .frame(width: 26, height: 44)
        case .tear:
            // the pack tag just torn along its perforation: a stub left on the pack, a jagged gap,
            // and the tag itself dropping away a little
            ZStack(alignment: .topLeading) {
                TornTagPiece(tornEdge: .trailing)
                    .fill(Palette.accentDeep)
                    .frame(width: 8, height: 38)
                    .offset(x: 2, y: 4)
                TornTagPiece(tornEdge: .leading)
                    .fill(Palette.accent)
                    .frame(width: 19, height: 38)
                    .rotationEffect(.degrees(5), anchor: .topLeading)
                    .offset(x: 14, y: 4)
                Circle().fill(Palette.paper)
                    .frame(width: 4.5, height: 4.5)
                    .offset(x: 25, y: 10)
            }
            .frame(width: 34, height: 46, alignment: .topLeading)
        }
    }
}

/// One half of a torn pack tag: a rounded tile with one side ragged where the perforation tore.
nonisolated struct TornTagPiece: Shape {
    enum Side: Sendable { case leading, trailing }
    var tornEdge: Side

    func path(in r: CGRect) -> Path {
        let teeth = 7
        let step = r.height / CGFloat(teeth)
        let depth: CGFloat = 2.2
        let rad: CGFloat = 4
        var p = Path()
        switch tornEdge {
        case .leading:
            p.move(to: CGPoint(x: r.minX, y: r.minY))
            p.addLine(to: CGPoint(x: r.maxX - rad, y: r.minY))
            p.addQuadCurve(to: CGPoint(x: r.maxX, y: r.minY + rad), control: CGPoint(x: r.maxX, y: r.minY))
            p.addLine(to: CGPoint(x: r.maxX, y: r.maxY - rad))
            p.addQuadCurve(to: CGPoint(x: r.maxX - rad, y: r.maxY), control: CGPoint(x: r.maxX, y: r.maxY))
            p.addLine(to: CGPoint(x: r.minX, y: r.maxY))
            for i in stride(from: teeth - 1, through: 0, by: -1) {
                let y0 = r.minY + CGFloat(i) * step
                p.addLine(to: CGPoint(x: r.minX + (i % 2 == 0 ? depth : depth * 0.4), y: y0 + step / 2))
                p.addLine(to: CGPoint(x: r.minX, y: y0))
            }
        case .trailing:
            p.move(to: CGPoint(x: r.minX + rad, y: r.minY))
            p.addLine(to: CGPoint(x: r.maxX, y: r.minY))
            for i in 0..<teeth {
                let y0 = r.minY + CGFloat(i) * step
                p.addLine(to: CGPoint(x: r.maxX - (i % 2 == 0 ? depth * 0.4 : depth), y: y0 + step / 2))
                p.addLine(to: CGPoint(x: r.maxX, y: y0 + step))
            }
            p.addLine(to: CGPoint(x: r.minX + rad, y: r.maxY))
            p.addQuadCurve(to: CGPoint(x: r.minX, y: r.maxY - rad), control: CGPoint(x: r.minX, y: r.maxY))
            p.addLine(to: CGPoint(x: r.minX, y: r.minY + rad))
            p.addQuadCurve(to: CGPoint(x: r.minX + rad, y: r.minY), control: CGPoint(x: r.minX, y: r.minY))
        }
        p.closeSubpath()
        return p
    }
}
