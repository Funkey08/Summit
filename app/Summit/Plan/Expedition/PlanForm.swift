import AppKit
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
    /// Row labels and the corner coordinates: large enough to read at 1x (the 10 pt labels and
    /// 9 pt coordinates read as ~8 px and ~7 px print in review).
    static let labelSize: CGFloat = 11.5
    static let coordinateSize: CGFloat = 11
    /// The flag on the peak row: a real rectangle at 1x (the 8.5 pt kicker flag shrank to a dot).
    static let flagHeight: CGFloat = 11
    /// A circled choice's ring reaches this far past its word on each side.
    static let ringPad: CGFloat = 6

    /// Column starts (ring edges, from the row's pulled-in left edge) for options spread over the
    /// value line: the set-off words fill it, and the minutes and seasons take the same columns.
    /// Each column is as wide as its widest option over all the rows, so a long season word never
    /// runs into the next column.
    static func grid(_ rows: [[String]]) -> [CGFloat] {
        let font = NSFont(name: "AvenirNext-DemiBold", size: 12.5) ?? .systemFont(ofSize: 12.5, weight: .semibold)
        let n = rows.map(\.count).max() ?? 0
        let labels = (0..<n).map { i in rows.compactMap { i < $0.count ? $0[i] : nil } }
        let widths = labels.map { col in
            (col.map { ceil(($0 as NSString).size(withAttributes: [.font: font]).width) }.max() ?? 0) + 2 * ringPad
        }
        let line = width - 2 * margin - labelWidth + 2 * ringPad
        let gap = labels.count > 1 ? max(2, (line - widths.reduce(0, +)) / CGFloat(labels.count - 1)) : 0
        var x: CGFloat = 0
        return widths.map { w in defer { x += w + gap }; return x }
    }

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
    /// The label column's width (the permit's single For line uses a narrower one).
    var labelWidth: CGFloat = PlanForm.labelWidth
    /// The row may grow past the rhythm to fit its content (a two-line task).
    var grows = false
    @ViewBuilder var content: Content

    var body: some View {
        HStack(alignment: .firstTextBaseline, spacing: 0) {
            Text(label)
                .formLabel(size: PlanForm.labelSize)
                .frame(width: labelWidth, alignment: .leading)
                .accessibilityHidden(true)
            content
                .frame(maxWidth: .infinity, alignment: .leading)
        }
        // a fixed rhythm; a row that `grows` (the task, when it wraps to two lines) takes the
        // height its content needs
        .frame(minHeight: grows ? (compact ? PlanForm.compactRowHeight : PlanForm.rowHeight) : nil)
        .frame(height: grows ? nil : (compact ? PlanForm.compactRowHeight : PlanForm.rowHeight))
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
    /// Spread the options over the whole ruled line (first at the column, last at the rule's end),
    /// so no row stops halfway with an empty right half.
    var spread = false
    /// Or set each option at a shared column (``PlanForm/grid(_:)``), so the rows' choices stand
    /// in one grid instead of ragged runs.
    var columns: [CGFloat]? = nil
    var choose: (ID) -> Void
    @Namespace private var ns
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    static var ringHeight: CGFloat { 24 }

    var body: some View {
        HStack(spacing: spread || columns != nil ? 0 : spacing) {
            ForEach(Array(items.enumerated()), id: \.element.id) { i, item in
                if let c = columns, i + 1 < items.count, i + 1 < c.count {
                    choice(item).frame(width: c[i + 1] - c[i], alignment: .leading)
                } else {
                    if spread && i > 0 { Spacer(minLength: spacing) }
                    choice(item)
                }
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel(title)
    }

    private func choice(_ item: Item) -> some View {
                let on = item.id == selection
                return Button {
                    withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { choose(item.id) }
                } label: {
                    Text(item.label)
                        .font(Typo.body(12.5, on ? .semibold : .medium))
                        .monospacedDigit()
                        .foregroundStyle(on ? PlanForm.ink : PlanForm.pencil)
                        .lineLimit(1)
                        .fixedSize()
                        .padding(.horizontal, PlanForm.ringPad)
                        .frame(minHeight: Self.ringHeight)
                        .overlay {
                            if on {
                                // One ring shape for numbers and words alike (a round ring for
                                // numbers beside rounded ones for words read as mixed form chips).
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
                .buttonStyle(PressableStyle())
                .help(item.help)
                .accessibilityLabel(item.spoken)
                .accessibilityAddTraits(on ? .isSelected : [])
    }

    /// The ring's side room: the rows pull the options left by this much, so the words (not the
    /// rings) sit on the value column.
    static var ringPad: CGFloat { PlanForm.ringPad }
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
