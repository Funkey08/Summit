import SummitCore
import SummitScene
import SwiftUI

/// "Planning the climb" as a form sheet: one sheet of paper at the poster's foot, like a
/// climbing permit or a park pass. Small printed labels in tracked condensed capitals on one
/// label column, values written on ruled lines, the choices circled, and Begin as the one
/// accent. Paper #f8f1e4 with an offset print shadow (no blur).
enum PlanForm {
    /// The sheet's width and inner margin.
    static let width: CGFloat = 552
    static let margin: CGFloat = 28
    /// The label column (TASK, PEAK, MINUTES, SET OFF, SEASON) and the ruled rows' height.
    static let labelWidth: CGFloat = 78
    static let rowHeight: CGFloat = 35
    static let compactRowHeight: CGFloat = 31

    static let paper = Color(hex: 0xF8F1E4)
    static let ink = Color(hex: 0x2B2F3A)
    /// Printed labels and unchosen options: pencil grey (5.2:1 on the paper).
    static let pencil = Color(hex: 0x6A645C)
    /// The ruled lines: pencil, quiet.
    static let rule = Color(hex: 0x6A645C).opacity(0.34)
    static let labelFace = "AvenirNextCondensed-DemiBold"

    /// The peak's position in tiny print for the sheet's corner ("35.3606° N  138.7274° E").
    static func coordinates(_ m: Mountain) -> String {
        func f(_ v: Double, _ pos: String, _ neg: String) -> String {
            String(format: "%.4f° %@", abs(v), v >= 0 ? pos : neg)
        }
        return "\(f(m.lat, "N", "S"))   \(f(m.lon, "E", "W"))"
    }
}

extension View {
    /// A form label: small condensed capitals, tracked, in pencil.
    func formLabel(_ color: Color = PlanForm.pencil, size: CGFloat = 10) -> some View {
        font(.custom(PlanForm.labelFace, size: size))
            .textCase(.uppercase)
            .tracking(size * 0.16)
            .foregroundStyle(color)
    }
}

/// One ruled row of the form: the printed label on the left column, the value on the line,
/// the rule under the whole row.
struct FormRow<Content: View>: View {
    var label: String
    /// A firmer rule (keyboard focus in the row's field).
    var firm = false
    /// Closer rows for short windows.
    var compact = false
    @ViewBuilder var content: Content

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 0) {
            Text(label)
                .formLabel()
                .frame(width: PlanForm.labelWidth, alignment: .leading)
                .accessibilityHidden(true)
            content
                .frame(maxWidth: .infinity, alignment: .leading)
        }
        .frame(height: compact ? PlanForm.compactRowHeight : PlanForm.rowHeight)
        .overlay(alignment: .bottom) {
            Rectangle()
                .fill(firm ? PlanForm.ink : PlanForm.rule)
                .frame(height: firm ? 1.5 : 1)
                .accessibilityHidden(true)
        }
    }
}

/// Options printed in a row, the chosen one circled in ink (a round ring for numbers, a
/// rounded ring for words), the others in pencil, like a choice circled on a paper form.
struct CircledChoices<ID: Hashable>: View {
    struct Item {
        var id: ID
        var label: String
        var help: String
        var spoken: String
    }

    var items: [Item]
    var selection: ID
    var spacing: CGFloat = 2
    /// The group's name for VoiceOver ("Minutes", "Set off", "Season").
    var title: String = ""
    /// Opt-in (the Atlas poster panel): a crisp accent keyline marks the keyboard-focused choice.
    var focusMarks = false
    var choose: (ID) -> Void
    @Namespace private var ns
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.panelFocusPreview) private var focusPreview
    @Environment(\.panelFocusCompact) private var focusCompact

    static var ringHeight: CGFloat { 24 }

    var body: some View {
        HStack(spacing: spacing) {
            ForEach(items, id: \.id) { item in
                let on = item.id == selection
                Button {
                    withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { choose(item.id) }
                } label: {
                    Text(item.label)
                        .font(Typo.body(12.5, on ? .semibold : .medium))
                        .monospacedDigit()
                        .foregroundStyle(on ? PlanForm.ink : PlanForm.pencil)
                        .lineLimit(1)
                        .fixedSize()
                        .padding(.horizontal, 7)
                        .frame(minWidth: Self.ringHeight, minHeight: Self.ringHeight)
                        .overlay {
                            if on {
                                // A rounded ring, not a Capsule (a Capsule outline draws end ticks
                                // in snapshots).
                                RoundedRectangle(cornerRadius: Self.ringHeight / 2, style: .circular)
                                    .stroke(PlanForm.ink, lineWidth: 1.25)
                                    .matchedGeometryEffect(id: "ring", in: ns)
                            }
                        }
                        .padding(.vertical, 4)
                        .contentShape(Rectangle())
                }
                .modifier(ChoiceButtonStyle(focusMarks: focusMarks, compact: focusCompact, preview: focusMarks && on && focusPreview))
                .help(item.help)
                .accessibilityLabel(item.spoken)
                .accessibilityAddTraits(on ? .isSelected : [])
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel(title)
    }
}

private struct PanelFocusPreviewKey: EnvironmentKey { static let defaultValue = false }
private struct PanelFocusCompactKey: EnvironmentKey { static let defaultValue = false }

extension EnvironmentValues {
    /// Short form rows (minimum window): the choice's focus mark takes the ring's own place.
    var panelFocusCompact: Bool {
        get { self[PanelFocusCompactKey.self] }
        set { self[PanelFocusCompactKey.self] = newValue }
    }
    /// Snapshot only: draw the keyboard focus mark as if focused (snapshots cannot hold focus).
    var panelFocusPreview: Bool {
        get { self[PanelFocusPreviewKey.self] }
        set { self[PanelFocusPreviewKey.self] = newValue }
    }
}

/// A pressable button whose keyboard focus shows as a crisp 2 pt accent keyline a few points
/// outside the control (the system's soft focus ring is turned off: no blur in this app).
struct FocusMarkStyle: ButtonStyle {
    /// How far the keyline sits outside the label (negative padding), horizontally and vertically.
    var outsetX: CGFloat = 4
    var outsetY: CGFloat = 4
    /// Corner radius of the keyline; nil = half its height (a rounded ring).
    var radius: CGFloat?
    var preview = false

    func makeBody(configuration: Configuration) -> some View {
        MarkBody(configuration: configuration, outsetX: outsetX, outsetY: outsetY, radius: radius, preview: preview)
    }

    struct MarkBody: View {
        let configuration: Configuration
        let outsetX: CGFloat
        let outsetY: CGFloat
        let radius: CGFloat?
        let preview: Bool
        @Environment(\.isFocused) private var focused

        var body: some View {
            configuration.label
                .scaleEffect(configuration.isPressed ? 0.96 : 1)
                .opacity(configuration.isPressed ? 0.85 : 1)
                .animation(Motion.quick, value: configuration.isPressed)
                .contentShape(Rectangle())
                .overlay {
                    GeometryReader { g in
                        let h = g.size.height + outsetY * 2
                        RoundedRectangle(cornerRadius: radius ?? h / 2, style: .circular)
                            .strokeBorder(Palette.accent, lineWidth: 2)
                            .padding(.horizontal, -outsetX)
                            .padding(.vertical, -outsetY)
                    }
                    .opacity(focused || preview ? 1 : 0)
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                }
                .focusEffectDisabled()
        }
    }
}

/// CircledChoices' button style: unchanged (PressableStyle) unless focus marks are opted in.
struct ChoiceButtonStyle: ViewModifier {
    var focusMarks: Bool
    var compact = false
    var preview = false

    func body(content: Content) -> some View {
        if focusMarks {
            // The label already carries 4 pt above and below its ring: the keyline sits on that
            // air: 4 pt clear of the ink ring on every side. Short rows (31 pt) have no room for
            // that, so the keyline takes the ring's own place (2 pt accent ring) instead of
            // crossing the row's rules.
            content.buttonStyle(FocusMarkStyle(outsetX: compact ? 0 : 6, outsetY: compact ? -4 : 2, preview: preview))
        } else {
            content.buttonStyle(PressableStyle())
        }
    }
}

/// The sheet's paper: flat paper with a crisp edge and a print shadow offset down-right
/// (no blur).
struct FormPaper: View {
    var body: some View {
        ZStack {
            Rectangle()
                .fill(Color.black.opacity(0.26))
                .offset(x: 6, y: 6)
            Rectangle()
                .fill(PlanForm.paper)
                .overlay { Rectangle().strokeBorder(PlanForm.ink.opacity(0.14), lineWidth: 1) }
        }
        .accessibilityHidden(true)
    }
}

extension LookControls {
    /// The set-off choices as circled words.
    static func timeChoices(_ m: Mountain) -> [CircledChoices<TimeOfDay>.Item] {
        let real = SummitFormat.clock(m.trail.hour(at: 0))
        return TimeOfDay.allCases.map { t in
            let help: String
            if let h = t.setOffHour(for: m) {
                help = "Set off at \(SummitFormat.clock(h)) (\(t.label.lowercased()))"
            } else {
                help = "The route's real timing: set off at \(real)"
            }
            return .init(id: t, label: t.label, help: help, spoken: "Set off: \(t.label)")
        }
    }

    /// The season choices as circled words.
    static func seasonChoices(_ m: Mountain) -> [CircledChoices<Season>.Item] {
        let usual = SeasonRule.typical(for: m)
        return Season.allCases.map { s in
            .init(id: s, label: s.lookLabel,
                  help: s == usual ? "\(s.lookLabel), the season of the real climb" : s.lookLabel,
                  spoken: "Season: \(s.lookLabel)")
        }
    }
}
