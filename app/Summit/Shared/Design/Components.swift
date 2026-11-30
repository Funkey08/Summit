import SwiftUI

/// Motion tokens: brief and practical. Every interaction animates, nothing lingers.
enum Motion {
    static let quick = Animation.snappy(duration: 0.22)
    static let standard = Animation.snappy(duration: 0.32)
    static let page = Animation.smooth(duration: 0.34)
    static let spring = Animation.spring(response: 0.38, dampingFraction: 0.72)

    /// `animation` unless the user asked for reduced motion.
    static func respecting(_ reduce: Bool, _ animation: Animation = standard) -> Animation? {
        reduce ? nil : animation
    }
}

// MARK: - Paper card

/// The paper card: warm paper, rounded, with a flat offset shadow (no blur).
struct PaperCard<Content: View>: View {
    var padding: CGFloat = 22
    var radius: CGFloat = 16
    var fill: Color = Palette.paper
    @ViewBuilder var content: Content

    var body: some View {
        content
            .padding(padding)
            .background {
                RoundedRectangle(cornerRadius: radius, style: .continuous)
                    .fill(Palette.shadow)
                    .offset(y: 6)
                RoundedRectangle(cornerRadius: radius, style: .continuous)
                    .fill(fill)
            }
    }
}

// MARK: - Buttons

/// Filled button: accent (primary action) or ink (secondary solid).
struct FilledButtonStyle: ButtonStyle {
    var fill: Color = Palette.accent
    var foreground: Color = .white
    var height: CGFloat = 46
    var font: Font = Typo.button
    @Environment(\.isEnabled) private var isEnabled

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(font)
            .foregroundStyle(foreground)
            .frame(maxWidth: .infinity, minHeight: height)
            .background(
                RoundedRectangle(cornerRadius: 11, style: .continuous)
                    .fill(fill.opacity(isEnabled ? 1 : 0.45))
                    .brightness(configuration.isPressed ? -0.06 : 0)
            )
            .scaleEffect(configuration.isPressed ? 0.975 : 1)
            .animation(Motion.quick, value: configuration.isPressed)
            .contentShape(Rectangle())
    }
}

/// Outline button on paper.
struct OutlineButtonStyle: ButtonStyle {
    var tint: Color = Palette.ink
    var height: CGFloat = 36
    var stretch = false

    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(Typo.body(13, .semibold))
            .foregroundStyle(tint)
            .padding(.horizontal, 14)
            .frame(maxWidth: stretch ? .infinity : nil, minHeight: height)
            .background(
                RoundedRectangle(cornerRadius: 10, style: .continuous)
                    .strokeBorder(tint.opacity(configuration.isPressed ? 0.6 : 0.28), lineWidth: 1.2)
                    .background(RoundedRectangle(cornerRadius: 10, style: .continuous)
                        .fill(tint.opacity(configuration.isPressed ? 0.06 : 0)))
            )
            .scaleEffect(configuration.isPressed ? 0.97 : 1)
            .animation(Motion.quick, value: configuration.isPressed)
            .contentShape(Rectangle())
    }
}

/// Any tappable thing that should give a small press response.
struct PressableStyle: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .scaleEffect(configuration.isPressed ? 0.96 : 1)
            .opacity(configuration.isPressed ? 0.85 : 1)
            .animation(Motion.quick, value: configuration.isPressed)
            .contentShape(Rectangle())
    }
}

// MARK: - Stat cell

/// A small value with an uppercase caption under it ("4,478 M / SUMMIT").
struct StatCell: View {
    var value: String
    var caption: String
    var valueFont: Font = Typo.body(17, .semibold)
    var color: Color = Palette.ink

    var body: some View {
        VStack(alignment: .leading, spacing: 2) {
            Text(value)
                .font(valueFont)
                .monospacedDigit()
                .foregroundStyle(color)
                .contentTransition(.numericText())
            Text(caption).kickerStyle(Palette.muted, size: 9.5)
        }
    }
}

// MARK: - Switch

/// A compact animated switch for rule rows (accent when on; dimmed with a lock when it cannot be turned off).
struct TrailSwitchStyle: ToggleStyle {
    var locked: Bool = false

    func makeBody(configuration: Configuration) -> some View {
        Button {
            configuration.isOn.toggle()
        } label: {
            ZStack(alignment: configuration.isOn ? .trailing : .leading) {
                Capsule()
                    .fill(configuration.isOn ? Palette.accent : Palette.rule)
                    .frame(width: 34, height: 20)
                Circle()
                    .fill(.white)
                    .frame(width: 16, height: 16)
                    .padding(2)
                    .overlay {
                        if locked && configuration.isOn {
                            Image(systemName: "lock.fill")
                                .font(.system(size: 7.5, weight: .bold))
                                .foregroundStyle(Palette.accentDeep)
                        }
                    }
            }
            .animation(Motion.spring, value: configuration.isOn)
        }
        .buttonStyle(PressableStyle())
        .accessibilityValue(configuration.isOn ? "On" : "Off")
    }
}

// MARK: - Section header

struct SectionHeader: View {
    var title: String
    var detail: String?

    var body: some View {
        HStack(alignment: .firstTextBaseline) {
            Text(title).kickerStyle(Palette.ink, size: 11.5)
            Spacer()
            if let detail { Text(detail).font(Typo.body(12)).foregroundStyle(Palette.muted) }
        }
    }
}

// MARK: - Wordmark

/// The SUMMIT wordmark with its small mountain glyph.
struct Wordmark: View {
    var color: Color = .white

    var body: some View {
        HStack(spacing: 8) {
            MountainGlyph()
                .fill(color)
                .frame(width: 22, height: 14)
            Text("SUMMIT")
                .font(Typo.body(15, .bold))
                .tracking(3.6)
                .foregroundStyle(color)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("Summit")
    }
}

/// Two peaks, the app's mark.
nonisolated struct MountainGlyph: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        let w = r.width, h = r.height
        p.move(to: CGPoint(x: r.minX, y: r.maxY))
        p.addLine(to: CGPoint(x: r.minX + w * 0.33, y: r.minY + h * 0.22))
        p.addLine(to: CGPoint(x: r.minX + w * 0.48, y: r.minY + h * 0.5))
        p.addLine(to: CGPoint(x: r.minX + w * 0.64, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX, y: r.maxY))
        p.closeSubpath()
        return p
    }
}

/// The hiker: an accent dot with a white ring (outlined when behind a ridge).
struct HikerDot: View {
    var visible: Bool = true
    var size: CGFloat = 12

    var body: some View {
        Circle()
            .fill(visible ? Palette.accent : Color.clear)
            .overlay(Circle().strokeBorder(visible ? .white : Palette.accent, lineWidth: size * 0.18))
            .frame(width: size, height: size)
    }
}
