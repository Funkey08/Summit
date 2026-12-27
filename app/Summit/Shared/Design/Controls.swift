import SwiftUI

/// The six focus lengths as a segmented pill; the chosen one slides between
/// positions (matched geometry). `dark` is the version that sits on a scene.
struct DurationPicker: View {
    var options: [Int]
    @Binding var selection: Int
    var dark: Bool = false
    var showUnit: Bool = false
    @Namespace private var ns
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        HStack(spacing: 2) {
            ForEach(options, id: \.self) { m in
                let on = m == selection
                Button {
                    withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { selection = m }
                } label: {
                    Text(showUnit && on ? "\(m) min" : "\(m)")
                        .font(Typo.body(13, on ? .semibold : .medium))
                        .monospacedDigit()
                        .foregroundStyle(on ? (dark ? Palette.ink : .white) : (dark ? Color.white.opacity(0.9) : Palette.ink))
                        .padding(.horizontal, on && showUnit ? 13 : 11)
                        .frame(height: 28)
                        .background {
                            if on {
                                Capsule()
                                    .fill(dark ? Color.white : Palette.ink)
                                    .matchedGeometryEffect(id: "pill", in: ns)
                            }
                        }
                        .contentShape(Capsule())
                }
                .buttonStyle(PressableStyle())
                .accessibilityLabel("\(m) minutes")
                .accessibilityAddTraits(on ? .isSelected : [])
            }
        }
        .padding(3)
        .background(Capsule().fill(dark ? Palette.glass : Palette.ink.opacity(0.06)))
    }
}

/// A peak chip: flag + name. Light when chosen, glass on scenes otherwise.
struct PeakChip: View {
    var name: String
    var countryCode: String?
    var selected: Bool
    var dark: Bool = true
    /// Take the whole width offered (a justified FlowLayout row), content centred.
    var fills = false
    var action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 7) {
                FlagView(code: countryCode, height: 11)
                if fills {
                    // In an equal-width grid cell a long name shrinks a little instead of spilling out.
                    Text(name)
                        .font(Typo.body(12.5, selected ? .semibold : .medium))
                        .lineLimit(1)
                        .minimumScaleFactor(0.78)
                } else {
                    Text(name)
                        .font(Typo.body(12.5, selected ? .semibold : .medium))
                        .lineLimit(1)
                        .fixedSize()
                }
            }
            .frame(maxWidth: fills ? .infinity : nil)
            .foregroundStyle(selected ? Palette.ink : (dark ? .white : Palette.ink))
            .padding(.horizontal, fills ? 8 : 12)
            .frame(height: 30)
            .background(
                Capsule().fill(selected ? Color.white : (dark ? Palette.glass : Palette.ink.opacity(0.06)))
            )
            .contentShape(Capsule())
        }
        .buttonStyle(PressableStyle())
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}

/// A choice pill for the Sketch page: outline, filled ink when chosen.
struct ChoicePill: View {
    var label: String
    var selected: Bool
    /// Fill when not chosen (paper on the ruled notebook page, so rules never run through a label).
    var fill: Color = .clear
    var height: CGFloat = 28
    var action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(label)
                .font(Typo.body(12.5, selected ? .semibold : .medium))
                .foregroundStyle(selected ? .white : Palette.ink)
                .padding(.horizontal, height < 26 ? 11 : 12)
                .frame(height: height)
                .background(
                    Capsule().fill(selected ? Palette.ink : fill)
                )
                .overlay(Capsule().inset(by: 0.5).stroke(selected ? Color.clear : Palette.ink.opacity(0.22), lineWidth: 1))
                .contentShape(Capsule())
        }
        .buttonStyle(PressableStyle())
        .animation(Motion.quick, value: selected)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}

/// Lays children out in rows, wrapping when a row is full.
struct FlowLayout: Layout {
    var spacing: CGFloat = 6
    var rowSpacing: CGFloat = 6
    /// Stretch every row's items to the full width (each gets an equal share of
    /// the row's spare room), so wrapped rows end flush with no ragged gaps.
    var justify = false

    private func placeJustified(in bounds: CGRect, subviews: Subviews) {
        var rows: [[(LayoutSubview, CGSize)]] = [[]]
        var x: CGFloat = 0
        for s in subviews {
            let sz = s.sizeThatFits(.unspecified)
            if x > 0, x + sz.width > bounds.width { rows.append([]); x = 0 }
            rows[rows.count - 1].append((s, sz))
            x += sz.width + spacing
        }
        var y = bounds.minY
        for row in rows where !row.isEmpty {
            let used = row.reduce(0) { $0 + $1.1.width } + spacing * CGFloat(row.count - 1)
            let extra = max(0, bounds.width - used) / CGFloat(row.count)
            var px = bounds.minX
            let rowH = row.map(\.1.height).max() ?? 0
            for (s, sz) in row {
                let w = sz.width + extra
                s.place(at: CGPoint(x: px, y: y), proposal: ProposedViewSize(width: w, height: sz.height))
                px += w + spacing
            }
            y += rowH + rowSpacing
        }
    }

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        let width = proposal.width ?? .infinity
        var x: CGFloat = 0, y: CGFloat = 0, rowH: CGFloat = 0, maxX: CGFloat = 0
        for s in subviews {
            let sz = s.sizeThatFits(.unspecified)
            if x > 0, x + sz.width > width { x = 0; y += rowH + rowSpacing; rowH = 0 }
            x += sz.width + spacing
            maxX = max(maxX, x - spacing)
            rowH = max(rowH, sz.height)
        }
        return CGSize(width: justify && width.isFinite ? width : min(maxX, width), height: y + rowH)
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        if justify, bounds.width.isFinite {
            placeJustified(in: bounds, subviews: subviews)
            return
        }
        var x = bounds.minX, y = bounds.minY, rowH: CGFloat = 0
        for s in subviews {
            let sz = s.sizeThatFits(.unspecified)
            if x > bounds.minX, x + sz.width > bounds.maxX { x = bounds.minX; y += rowH + rowSpacing; rowH = 0 }
            s.place(at: CGPoint(x: x, y: y), proposal: ProposedViewSize(sz))
            x += sz.width + spacing
            rowH = max(rowH, sz.height)
        }
    }
}
