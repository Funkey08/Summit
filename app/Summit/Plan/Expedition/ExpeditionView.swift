import SummitCore
import SummitScene
import SwiftUI

/// Expedition as a framed travel print. The scene runs full-bleed inside a thin
/// paper border; the bottom margin of the print carries the peak name in poster
/// capitals and the climb settings as one quiet printed line, where each value is
/// its own control (click opens a small printed slip; arrow keys and VoiceOver
/// adjust it). The task is written by hand on a kraft luggage tag hanging from the
/// margin, and Board stamps the permit. Nothing sits over the summit.
struct ExpeditionView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        ZStack(alignment: .bottom) {
            if let m = model.planMountain {
                SceneHost(mountain: m, progress: 0, focusX: 0.66, look: model.look)
                    .id(m.id)
                    .transition(.opacity)
                    .ignoresSafeArea()
            }
            PrintBorder()
                .allowsHitTesting(false)
            PosterMargin()
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
    }
}

/// Print geometry: the paper border around the picture and the bottom margin.
enum Print {
    static let border: CGFloat = 12
    static let margin: CGFloat = 132
    /// The print's paper, a touch warmer than the card paper so it reads as stock.
    static let paper = Color(hex: 0xF6F0E2)
    /// The tag's kraft card.
    static let kraft = Color(hex: 0xD8C29B)
    static let kraftEdge = Color(hex: 0xB79F78)
}

/// The paper border (sides and top) and the keyline around the picture.
private struct PrintBorder: View {
    var body: some View {
        GeometryReader { geo in
            let pic = CGRect(x: Print.border, y: Print.border,
                             width: geo.size.width - 2 * Print.border,
                             height: geo.size.height - Print.border - Print.margin)
            Path { p in
                p.addRect(CGRect(origin: .zero, size: geo.size))
                p.addRect(pic)
            }
            .fill(Print.paper, style: FillStyle(eoFill: true))
            Rectangle()
                .strokeBorder(Palette.ink.opacity(0.55), lineWidth: 0.75)
                .frame(width: pic.width, height: pic.height)
                .offset(x: pic.minX, y: pic.minY)
        }
        .ignoresSafeArea()
    }
}

// MARK: - The margin

/// The printed controls a slip can open from.
enum MarginField: String { case peak, length, time, season }

/// The bottom margin of the print: title on the left, the settings line beside
/// it, the luggage tag on the right.
private struct PosterMargin: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var open: MarginField?

    var body: some View {
        @Bindable var model = model
        let m = model.planMountain
        HStack(alignment: .bottom, spacing: 0) {
            if let m {
                TitleBlock(mountain: m, open: $open)
                    .frame(minWidth: 270, maxWidth: 400, alignment: .leading)
                    .layoutPriority(1)
                    .zIndex(open == .peak ? 2 : 0)
                // The settings line keeps one place, so it never jumps when a value changes length.
                SettingsBlock(mountain: m, open: $open)
                    .padding(.leading, 22)
                    .zIndex(open != nil && open != .peak ? 2 : 0)
                Spacer(minLength: 10)
            } else {
                Spacer()
            }
            LuggageTag(enabled: m != nil)
        }
        .padding(.leading, Print.border + 28)
        .padding(.trailing, Print.border + 22)
        .padding(.bottom, 24)
        .frame(maxWidth: .infinity, alignment: .bottomLeading)
        .background(alignment: .bottom) {
            // While a slip is open, a click anywhere else on the poster closes it.
            if open != nil {
                Color.white.opacity(0.001)
                    .frame(width: 6000, height: 6000)
                    .contentShape(Rectangle())
                    .onTapGesture { open = nil }
                    .accessibilityHidden(true)
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.quick), value: open)
        .onExitCommand { open = nil }
        .onAppear {
            if let s = model.snapshotExpeditionMenu { open = MarginField(rawValue: s) }
        }
        .onChange(of: model.plan.peakID) { _, _ in if open != .peak { open = nil } }
    }
}

/// The peak name in poster capitals, with printed arrows to step through the
/// peaks of the chosen length; the name itself opens the list.
private struct TitleBlock: View {
    var mountain: Mountain
    @Binding var open: MarginField?
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let index = peaks.firstIndex { $0.id == mountain.id } ?? 0
        VStack(alignment: .leading, spacing: 4) {
            HStack(alignment: .center, spacing: 14) {
                Button { toggle() } label: {
                    Text(posterName(mountain.name))
                        .font(Typo.poster(66))
                        .tracking(2.5)
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .minimumScaleFactor(0.55)
                        .padding(.top, 6)
                        .contentTransition(.opacity)
                }
                .buttonStyle(PrintedWordStyle(underline: false))
                .accessibilityLabel("Peak, \(mountain.name)")
                .accessibilityValue("\(index + 1) of \(peaks.count) \(model.plan.minutes)-minute climbs")
                .accessibilityHint("Opens the list of peaks")
                .accessibilityAdjustableAction { dir in step(dir == .increment ? 1 : -1, peaks, index) }
                .overlay(alignment: .bottomLeading) {
                    if open == .peak {
                        PrintedSlip(title: "\(model.plan.minutes)-minute climbs",
                                    items: peaks.map { .init(id: $0.id, label: $0.name, detail: $0.country) },
                                    selection: mountain.id) { id in
                            withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(id) }
                            open = nil
                        }
                        .padding(.bottom, 86)
                        .transition(.opacity.combined(with: .offset(y: 6)))
                    }
                }
                .zIndex(1)
                .layoutPriority(1)

                HStack(spacing: 6) {
                    ArrowStamp(symbol: "chevron.left", label: "Previous peak") { step(-1, peaks, index) }
                    Text("\(index + 1)/\(peaks.count)")
                        .font(Typo.body(11, .semibold))
                        .monospacedDigit()
                        .foregroundStyle(Palette.muted)
                        .frame(minWidth: 26)
                        .contentTransition(.numericText())
                        .accessibilityHidden(true)
                    ArrowStamp(symbol: "chevron.right", label: "Next peak") { step(1, peaks, index) }
                }
                .disabled(peaks.count < 2)
            }
            Text(subtitle)
                .font(Typo.body(11.5, .semibold))
                .tracking(2.2)
                .foregroundStyle(Palette.ink.opacity(0.62))
                .lineLimit(1)
                .minimumScaleFactor(0.8)
                .contentTransition(.opacity)
        }
        .frame(maxWidth: 520, alignment: .leading)
    }

    private var subtitle: String {
        let place = mountain.custom ? "Sketched" : mountain.country
        return "\(place) · \(SummitFormat.elevation(mountain.elevation)) m · \(mountain.trail.name)".uppercased()
    }

    private func toggle() { open = open == .peak ? nil : .peak }

    private func step(_ by: Int, _ peaks: [CatalogEntry], _ index: Int) {
        guard !peaks.isEmpty else { return }
        let next = peaks[(index + by + peaks.count) % peaks.count]
        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(next.id) }
    }
}

/// "Mount Kilimanjaro" -> "MT. KILIMANJARO": poster style keeps the abbreviation.
private func posterName(_ name: String) -> String {
    var n = name
    if n.hasPrefix("Mount ") { n = "Mt. " + n.dropFirst(6) }
    return n.uppercased()
}

/// The settings as a printed line: "45 MIN · SET OFF AT DAWN · IN AUTUMN", with the
/// times it implies beneath it in small print.
private struct SettingsBlock: View {
    var mountain: Mountain
    @Binding var open: MarginField?
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let look = model.look
        let facts = PeakFacts(mountain: mountain, look: look)
        let seasons = SeasonRule.applies(to: mountain)
        VStack(alignment: .leading, spacing: 7) {
            Text("The climb").kickerStyle(Palette.muted, size: 9.5)
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                word(.length, "\(model.plan.minutes) min", a11y: "Length, \(model.plan.minutes) minutes") {
                    PrintedSlip(title: "Focus length",
                                items: Durations.all.map { .init(id: "\($0)", label: "\($0) minutes", detail: nil) },
                                selection: "\(model.plan.minutes)") { id in
                        if let v = Int(id) { withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectDuration(v) } }
                        open = nil
                    }
                } adjust: { by in cycle(Durations.all, model.plan.minutes, by) { model.selectDuration($0) } }
                dot
                fixed("Set off ")
                word(.time, setOffPhrase(look.timeOfDay),
                     a11y: "Set off, \(look.timeOfDay.label)") {
                    PrintedSlip(title: "Set off",
                                items: TimeOfDay.allCases.map { .init(id: $0.rawValue, label: $0.label, detail: hourLabel($0)) },
                                selection: look.timeOfDay.rawValue) { id in
                        if let t = TimeOfDay(rawValue: id) { setLook { $0.timeOfDay = t } }
                        open = nil
                    }
                } adjust: { by in cycle(TimeOfDay.allCases, look.timeOfDay, by) { t in setLook { $0.timeOfDay = t } } }
                if seasons {
                    dot
                    fixed("in ")
                    let shown = look.shownSeason(for: mountain)
                    word(.season, shown.lookLabel, a11y: "Season, \(shown.lookLabel)") {
                        PrintedSlip(title: "Season",
                                    items: Season.allCases.map {
                                        .init(id: $0.rawValue, label: $0.lookLabel,
                                              detail: $0 == SeasonRule.typical(for: mountain) ? "real climb" : nil)
                                    },
                                    selection: shown.rawValue) { id in
                            if let s = Season(rawValue: id) { chooseSeason(s) }
                            open = nil
                        }
                    } adjust: { by in cycle(Season.allCases, shown, by) { chooseSeason($0) } }
                    .transition(.opacity)
                }
            }
            .fixedSize()
            Text("Climb \(facts.gain)  ·  Set off \(facts.setOff)  ·  Top \(facts.top)".uppercased())
                .font(Typo.body(10.5, .medium))
                .tracking(1.4)
                .monospacedDigit()
                .foregroundStyle(Palette.ink.opacity(0.55))
                .contentTransition(.numericText())
                .fixedSize()
                .accessibilityLabel("Climb \(facts.gain), set off \(facts.setOff), top at \(facts.top)")
        }
    }

    private var lineFont: Font { Typo.body(13.5, .semibold) }

    private var dot: some View {
        Text("  ·  ").font(lineFont).foregroundStyle(Palette.ink.opacity(0.4)).accessibilityHidden(true)
    }

    private func fixed(_ s: String) -> some View {
        Text(s.uppercased()).font(lineFont).tracking(1.6).foregroundStyle(Palette.ink.opacity(0.6))
            .accessibilityHidden(true)
    }

    /// One printed value: a button that opens its slip above it.
    private func word<Slip: View>(_ field: MarginField, _ text: String, a11y: String,
                      @ViewBuilder slip: @escaping () -> Slip,
                      adjust: @escaping (Int) -> Void) -> some View {
        Button { open = open == field ? nil : field } label: {
            Text(text.uppercased())
                .font(lineFont)
                .tracking(1.6)
                .foregroundStyle(open == field ? Palette.accentDeep : Palette.ink)
                .contentTransition(.opacity)
        }
        .buttonStyle(PrintedWordStyle(underline: true, active: open == field))
        .accessibilityLabel(a11y)
        .accessibilityHint("Opens the choices; adjust to step through them")
        .accessibilityAdjustableAction { dir in adjust(dir == .increment ? 1 : -1) }
        .overlay(alignment: .bottomLeading) {
            if open == field {
                slip()
                    .padding(.bottom, 32)
                    .offset(x: -9)
                    .transition(.opacity.combined(with: .offset(y: 6)))
            }
        }
        .zIndex(open == field ? 1 : 0)
    }

    private func setOffPhrase(_ t: TimeOfDay) -> String {
        switch t {
        case .real: "at the real hour"
        case .dawn: "at dawn"
        case .morning: "in the morning"
        case .afternoon: "in the afternoon"
        case .evening: "in the evening"
        case .night: "at night"
        }
    }

    private func hourLabel(_ t: TimeOfDay) -> String {
        if let h = t.setOffHour(for: mountain) { return SummitFormat.clock(h) }
        return SummitFormat.clock(mountain.trail.hour(at: 0))
    }

    private func cycle<T: Equatable>(_ all: [T], _ current: T, _ by: Int, _ set: (T) -> Void) {
        guard let i = all.firstIndex(of: current) else { return }
        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { set(all[(i + by + all.count) % all.count]) }
    }

    private func chooseSeason(_ s: Season) {
        setLook { $0.season = s == SeasonRule.typical(for: mountain) ? nil : s }
    }

    private func setLook(_ edit: (inout SceneLook) -> Void) {
        var l = model.look
        edit(&l)
        withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { model.look = l }
    }
}

// MARK: - Printed controls

/// A printed value: dotted accent underline, a soft ink wash on hover, and an
/// accent focus ring for the keyboard.
struct PrintedWordStyle: ButtonStyle {
    var underline: Bool
    var active: Bool = false

    func makeBody(configuration: Configuration) -> some View {
        WordBody(configuration: configuration, underline: underline, active: active)
    }

    struct WordBody: View {
        let configuration: Configuration
        let underline: Bool
        let active: Bool
        @State private var hover = false
        @Environment(\.isFocused) private var focused

        var body: some View {
            configuration.label
                .padding(.horizontal, 3)
                .padding(.vertical, 1)
                .overlay(alignment: .bottom) {
                    if underline {
                        Line()
                            .stroke(Palette.accent.opacity(active || hover ? 1 : 0.75),
                                    style: StrokeStyle(lineWidth: 1.4, lineCap: .round, dash: [1.4, 3.2]))
                            .frame(height: 1.4)
                            .padding(.horizontal, 3)
                            .offset(y: 1)
                    }
                }
                .background(
                    RoundedRectangle(cornerRadius: 4, style: .continuous)
                        .fill(Palette.ink.opacity(hover || active ? 0.06 : 0))
                )
                .overlay(
                    RoundedRectangle(cornerRadius: 5, style: .continuous)
                        .strokeBorder(Palette.accent, lineWidth: focused ? 2 : 0)
                        .padding(-2)
                )
                .opacity(configuration.isPressed ? 0.7 : 1)
                .contentShape(Rectangle())
                .onHover { hover = $0 }
                .animation(Motion.quick, value: hover)
                .focusEffectDisabled()
        }
    }

    nonisolated struct Line: Shape {
        func path(in rect: CGRect) -> Path {
            Path { p in p.move(to: CGPoint(x: rect.minX, y: rect.midY)); p.addLine(to: CGPoint(x: rect.maxX, y: rect.midY)) }
        }
    }
}

/// A small printed arrow in a hairline circle (peak stepping).
private struct ArrowStamp: View {
    var symbol: String
    var label: String
    var action: () -> Void
    @State private var hover = false
    @FocusState private var focused: Bool

    var body: some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 10, weight: .bold))
                .foregroundStyle(hover ? .white : Palette.ink)
                .frame(width: 26, height: 26)
                .background(Circle().fill(hover ? Palette.ink : Color.clear))
                .overlay(Circle().strokeBorder(Palette.ink.opacity(0.55), lineWidth: 1))
                .overlay(Circle().strokeBorder(Palette.accent, lineWidth: focused ? 2 : 0).padding(-3))
                .contentShape(Circle())
        }
        .buttonStyle(PressableStyle())
        .focused($focused)
        .focusEffectDisabled()
        .onHover { hover = $0 }
        .animation(Motion.quick, value: hover)
        .help(label)
        .accessibilityLabel(label)
    }
}

/// A small printed slip of choices that opens above its word: paper, hairline
/// border, flat offset shadow. The chosen row carries the accent mark.
struct PrintedSlip: View {
    struct Item: Identifiable {
        var id: String
        var label: String
        var detail: String?
    }

    var title: String
    var items: [Item]
    var selection: String
    var choose: (String) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(title).kickerStyle(Palette.muted, size: 9.5)
                .padding(.horizontal, 12)
                .padding(.top, 10)
                .padding(.bottom, 5)
            ForEach(items) { item in
                SlipRow(item: item, on: item.id == selection) { choose(item.id) }
            }
        }
        .padding(.bottom, 6)
        .frame(minWidth: 200, alignment: .leading)
        .fixedSize()
        .background {
            Rectangle().fill(Palette.ink.opacity(0.18)).offset(x: 3, y: 3)
            Rectangle().fill(Print.paper)
            Rectangle().strokeBorder(Palette.ink.opacity(0.55), lineWidth: 0.75)
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel(title)
    }

    private struct SlipRow: View {
        var item: Item
        var on: Bool
        var action: () -> Void
        @State private var hover = false
        @FocusState private var focused: Bool

        var body: some View {
            Button(action: action) {
                HStack(spacing: 8) {
                    Circle().fill(Palette.accent).frame(width: 6, height: 6).opacity(on ? 1 : 0)
                    Text(item.label)
                        .font(Typo.body(13, on ? .semibold : .medium))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                    Spacer(minLength: 16)
                    if let d = item.detail {
                        Text(d.uppercased())
                            .font(Typo.body(9.5, .medium))
                            .tracking(1)
                            .monospacedDigit()
                            .foregroundStyle(Palette.muted)
                            .lineLimit(1)
                    }
                }
                .padding(.horizontal, 12)
                .frame(height: 26)
                .background(Rectangle().fill(Palette.ink.opacity(hover || focused ? 0.07 : 0)))
                .contentShape(Rectangle())
            }
            .buttonStyle(PressableStyle())
            .focused($focused)
            .focusEffectDisabled()
            .onHover { hover = $0 }
            .accessibilityLabel(item.label + (item.detail.map { ", \($0)" } ?? ""))
            .accessibilityAddTraits(on ? .isSelected : [])
        }
    }
}

// MARK: - The luggage tag

/// A kraft luggage tag hanging on a string from the margin: the task written by
/// hand, and the Board stamp that opens the permit.
private struct LuggageTag: View {
    var enabled: Bool
    @Environment(AppModel.self) private var model
    @FocusState private var taskFocused: Bool

    var body: some View {
        @Bindable var model = model
        HStack(spacing: 0) {
            // The tag's hole end.
            ZStack {
                Circle().fill(Print.paper).frame(width: 16, height: 16)
                Circle().strokeBorder(Print.kraftEdge, lineWidth: 3).frame(width: 16, height: 16)
                Circle().fill(Palette.ink.opacity(0.75)).frame(width: 7, height: 7)
            }
            .frame(width: 34)
            Rectangle().fill(Palette.ink.opacity(0.14)).frame(width: 1)
                .padding(.vertical, 12)
            VStack(alignment: .leading, spacing: 2) {
                HStack {
                    Text("Today I'm working on").kickerStyle(Palette.ink.opacity(0.6), size: 9)
                    Spacer()
                    Text("No. \(model.plan.minutes)").kickerStyle(Palette.ink.opacity(0.45), size: 9)
                }
                // Written by hand: the task wraps onto two lines like ink on a card; clicking
                // (or tabbing in) swaps in the editable field.
                let written = !model.task.isEmpty && !taskFocused
                ZStack(alignment: .topLeading) {
                    TextField("", text: $model.task,
                              prompt: Text("write the task here").foregroundStyle(Palette.pen.opacity(0.45)))
                        .textFieldStyle(.plain)
                        .font(Typo.tagHand(18))
                        .foregroundStyle(Palette.pen)
                        .focused($taskFocused)
                        .opacity(written ? 0 : 1)
                        .accessibilityLabel("Today I'm working on")
                    if written {
                        Text(model.task)
                            .font(Typo.tagHand(18))
                            .foregroundStyle(Palette.pen)
                            .lineSpacing(-6)
                            .lineLimit(2)
                            .truncationMode(.tail)
                            .fixedSize(horizontal: false, vertical: true)
                            .contentShape(Rectangle())
                            .onTapGesture { taskFocused = true }
                            .accessibilityHidden(true)
                    }
                }
                .frame(maxWidth: .infinity, minHeight: 58, maxHeight: 58, alignment: .topLeading)
                .overlay(alignment: .bottom) {
                    Rectangle()
                        .fill(taskFocused ? Palette.accent : Palette.ink.opacity(0.28))
                        .frame(height: taskFocused ? 1.6 : 0.8)
                        .animation(Motion.quick, value: taskFocused)
                }
                HStack(alignment: .center) {
                    Text("Admit one climber").kickerStyle(Palette.ink.opacity(0.45), size: 8.5)
                    Spacer()
                    BoardStamp(enabled: enabled)
                }
                .padding(.top, 2)
            }
            .padding(.leading, 14)
            .padding(.trailing, 14)
            .padding(.vertical, 8)
        }
        .frame(width: 300, height: 128)
        .background {
            LuggageTagShape().fill(Palette.ink.opacity(0.2)).offset(x: 3, y: 4)
            LuggageTagShape().fill(Print.kraft)
            LuggageTagShape().stroke(Print.kraftEdge, lineWidth: 1)
        }
        .overlay(alignment: .leading) {
            // The string: threaded through the hole and tied to a brass eyelet in the margin.
            ZStack(alignment: .topLeading) {
                TagString()
                    .stroke(Color(hex: 0x8A7457), style: StrokeStyle(lineWidth: 1.5, lineCap: .round))
                Circle().fill(Color(hex: 0xB08D57)).frame(width: 9, height: 9)
                    .overlay(Circle().fill(Palette.ink.opacity(0.55)).frame(width: 3.5, height: 3.5))
                    .offset(x: 12 - 4.5, y: 14 - 4.5)
            }
            .frame(width: 60, height: 80)
            .offset(x: -42, y: -20)
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
        .rotationEffect(.degrees(-2.2), anchor: .leading)
    }
}

/// A luggage tag: a card with its left corners clipped.
nonisolated private struct LuggageTagShape: Shape {
    func path(in r: CGRect) -> Path {
        let c: CGFloat = 22
        var p = Path()
        p.move(to: CGPoint(x: r.minX + c, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX - 4, y: r.minY))
        p.addQuadCurve(to: CGPoint(x: r.maxX, y: r.minY + 4), control: CGPoint(x: r.maxX, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX, y: r.maxY - 4))
        p.addQuadCurve(to: CGPoint(x: r.maxX - 4, y: r.maxY), control: CGPoint(x: r.maxX, y: r.maxY))
        p.addLine(to: CGPoint(x: r.minX + c, y: r.maxY))
        p.addLine(to: CGPoint(x: r.minX, y: r.maxY - c))
        p.addLine(to: CGPoint(x: r.minX, y: r.minY + c))
        p.closeSubpath()
        return p
    }
}

/// The string: a loop from the tag's hole (x 59, y 60 in a 60x80 frame) to the eyelet (12, 14).
nonisolated private struct TagString: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        let hole = CGPoint(x: r.minX + 59, y: r.minY + 60)
        let eyelet = CGPoint(x: r.minX + 12, y: r.minY + 14)
        p.move(to: hole)
        p.addCurve(to: eyelet,
                   control1: CGPoint(x: r.minX + 30, y: r.minY + 74),
                   control2: CGPoint(x: r.minX + 4, y: r.minY + 44))
        p.move(to: hole)
        p.addCurve(to: eyelet,
                   control1: CGPoint(x: r.minX + 40, y: r.minY + 48),
                   control2: CGPoint(x: r.minX + 22, y: r.minY + 30))
        return p
    }
}

/// Board: a rubber stamp in the accent ink that opens the permit.
private struct BoardStamp: View {
    var enabled: Bool
    @Environment(AppModel.self) private var model
    @State private var hover = false
    @FocusState private var focused: Bool

    var body: some View {
        Button { model.openPermitForPlan() } label: {
            HStack(spacing: 6) {
                Text("Board")
                    .font(Typo.poster(22))
                    .tracking(2.2)
                Image(systemName: "arrow.right").font(.system(size: 11, weight: .heavy))
            }
            .foregroundStyle(hover ? Print.paper : Palette.accentDeep)
            .padding(.horizontal, 12)
            .padding(.top, 3)
            .frame(height: 32)
            .background(RoundedRectangle(cornerRadius: 4).fill(hover ? Palette.accentDeep : Print.paper.opacity(0.35)))
            .overlay(RoundedRectangle(cornerRadius: 4).strokeBorder(Palette.accentDeep, lineWidth: 2))
            .overlay(RoundedRectangle(cornerRadius: 6).strokeBorder(Palette.ink, lineWidth: focused ? 2 : 0).padding(-3))
            .rotationEffect(.degrees(-4))
            .contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
        .focused($focused)
        .focusEffectDisabled()
        .onHover { hover = $0 }
        .animation(Motion.quick, value: hover)
        .keyboardShortcut(.defaultAction)
        .disabled(!enabled)
        .help("Board: open the climbing permit (Return)")
        .accessibilityLabel("Begin the climb")
        .accessibilityHint("Opens the climbing permit")
    }
}
