import SummitCore
import SummitScene
import SwiftUI

/// Expedition as a framed travel print. The scene is laid out inside the
/// picture area of a paper print (thin border, deeper bottom margin), so its
/// foreground runs off the picture's edge naturally instead of being cut by the
/// margin. The margin carries the peak name in poster capitals and the climb
/// settings as quiet printed lines, where each value is its own control (click
/// opens a printed slip above the margin; arrow keys and VoiceOver step it). The
/// task is written by hand on a kraft luggage tag that sits in the margin, and
/// the Begin climb stamp opens the permit. Nothing sits over the summit.
///
/// Type: three styles only: the poster face (title, stamp), one tracked caps
/// style (every small line), and the hand (the task).
///
/// Two states, one control (the frame button beside the peak arrows, ⌘⇧F): the
/// framed print, and full bleed, where the art fills the window like a wallpaper
/// and the same title, settings and tag sit over its foreground as cream print
/// with a flat ink offset (no card, no scrim).
struct ExpeditionView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @AppStorage("expeditionFullBleed") private var storedBleed = true
    /// The scene's sun and moon discs in window points (full bleed keeps the title off them).
    @State private var discs: [CGRect] = []
    /// The summit in window points (full bleed keeps the title left of it).
    @State private var summit: CGPoint?
    /// Snapshot-only: SUMMIT_SNAPSHOT_FRAME=bleed|framed (the live app never sets it).
    private static let forcedFrame = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_FRAME"]

    private var bleed: Bool { Self.forcedFrame.map { $0 == "bleed" } ?? storedBleed }

    var body: some View {
        ZStack(alignment: .bottom) {
            Print.paper.ignoresSafeArea()
            GeometryReader { geo in
                let pic = bleed ? CGRect(origin: .zero, size: geo.size) : Print.picture(in: geo.size)
                ZStack {
                    if let m = model.planMountain {
                        SceneHost(mountain: m, progress: 0, focusX: 0.66, look: model.look)
                            .onPreferenceChange(SceneDiscsKey.self) { value in
                                MainActor.assumeIsolated { if value != discs { discs = value } }
                            }
                            .onPreferenceChange(SceneSummitKey.self) { value in
                                MainActor.assumeIsolated { if value != summit { summit = value } }
                            }
                            .id(m.id)
                            .transition(.opacity)
                    }
                }
                .frame(width: pic.width, height: pic.height)
                .clipped()
                .position(x: pic.midX, y: pic.midY)
            }
            .ignoresSafeArea()
            if !bleed {
                PrintBorder()
                    .allowsHitTesting(false)
                    .transition(.opacity)
            } else {
                // Full bleed: one quiet flat ink band at the foot carries the settings line,
                // so the small print never sits on trees, roads or lake strokes.
                Rectangle()
                    .fill(Palette.ink.opacity(0.86))
                    .frame(height: Print.footBand)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom)
                    .ignoresSafeArea()
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                    .transition(.opacity)
            }
            PosterMargin(discs: bleed ? discs : [], summit: bleed ? summit : nil, toggleFrame: {
                if Self.forcedFrame == nil {
                    withAnimation(Motion.respecting(reduceMotion, Motion.page)) { storedBleed.toggle() }
                }
            })
            .environment(\.posterBleed, bleed)
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
    }
}

private struct PosterBleedKey: EnvironmentKey { static let defaultValue = false }
private struct PosterLightSkyKey: EnvironmentKey { static let defaultValue = false }

extension EnvironmentValues {
    /// True while the Expedition is full bleed: printed words sit over the art, not on paper.
    var posterBleed: Bool {
        get { self[PosterBleedKey.self] }
        set { self[PosterBleedKey.self] = newValue }
    }
    /// Full bleed only: the words stand on a pale (day or dawn) sky, so they print in ink.
    var posterLightSky: Bool {
        get { self[PosterLightSkyKey.self] }
        set { self[PosterLightSkyKey.self] = newValue }
    }
}

/// Whether the scene's sky at set-off is pale (day, golden hour) rather than dark (blue hour, night).
@MainActor
func posterLightSky(_ m: Mountain, look: SceneLook) -> Bool {
    let hour = m.trail.hour(at: 0) + look.hourShift(for: m)
    let sky = SkyState(mountain: m, hour: hour)
    func dark(_ p: SkyPhase) -> Double { p == .night || p == .blue ? 1 : 0 }
    let d = sky.from == sky.to ? dark(sky.from) : dark(sky.from) * (1 - sky.blend) + dark(sky.to) * sky.blend
    return d < 0.5
}

/// Ink for printed words. On paper: the print ink. Full bleed: cream print with a
/// flat 1 pt ink offset (no blur), legible over light and dark foregrounds.
private struct PrintInk: ViewModifier {
    var color: Color
    @Environment(\.posterBleed) private var bleed
    @Environment(\.posterLightSky) private var lightSky

    func body(content: Content) -> some View {
        if bleed && !lightSky {
            let c = color == Print.muted ? Print.paper.opacity(0.9) : (color == Palette.ink ? Print.paper : color)
            content.foregroundStyle(c)
                // Full bleed sets its words in the open sky (title) or on the quiet foot band
                // (settings), so one light flat offset is enough: no outline halo, no blur.
                .shadow(color: Palette.ink.opacity(0.45), radius: 0, x: 1.5, y: 1.5)
        } else {
            content.foregroundStyle(color)
        }
    }
}

/// Print geometry, paper and the margin's three type styles.
enum Print {
    static let border: CGFloat = 12
    static let margin: CGFloat = 148
    /// Full bleed: height of the flat ink foot band that carries the settings line.
    static let footBand: CGFloat = 52
    /// Full bleed: the title block's top, clear of the tab bar, in the open sky.
    static let skyTop: CGFloat = 70
    /// The print's paper, a touch warmer than the card paper so it reads as stock.
    static let paper = Color(hex: 0xF6F0E2)
    /// Secondary print ink: 6.7:1 on the paper (WCAG AA for small text needs 4.5).
    static let muted = Color(hex: 0x57534B)
    /// The stamp's deep vermilion: 4.6:1 on the tag (the accent itself is 2.5:1 there).
    static let stampInk = Color(hex: 0xA63412)
    /// The tag's kraft card.
    static let kraft = Color(hex: 0xD8C29B)
    static let kraftEdge = Color(hex: 0xB79F78)
    /// The one small style: tracked capitals.
    static let capsSize: CGFloat = 11.5
    static let capsTracking: CGFloat = 1.8

    /// The picture's rectangle inside the paper for a window of `size`.
    static func picture(in size: CGSize) -> CGRect {
        CGRect(x: border, y: border,
               width: max(0, size.width - 2 * border),
               height: max(0, size.height - border - margin))
    }
}

extension View {
    /// The margin's tracked-caps style (every small printed line).
    func printCaps(_ color: Color = Palette.ink) -> some View {
        font(Typo.body(Print.capsSize, .semibold))
            .textCase(.uppercase)
            .tracking(Print.capsTracking)
            .modifier(PrintInk(color: color))
    }
}

/// The paper border (sides and top) and the keyline around the picture.
private struct PrintBorder: View {
    var body: some View {
        GeometryReader { geo in
            let pic = Print.picture(in: geo.size)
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

// MARK: - Plan edits shared by the printed words, their slips and the arrow keys

@MainActor
private enum PlanEdit {
    static func cycle<T: Equatable>(_ all: [T], _ current: T, _ by: Int, reduce: Bool, _ set: (T) -> Void) {
        guard let i = all.firstIndex(of: current) else { return }
        withAnimation(Motion.respecting(reduce, Motion.standard)) { set(all[(i + by + all.count) % all.count]) }
    }

    static func setLook(_ model: AppModel, reduce: Bool, _ edit: (inout SceneLook) -> Void) {
        var l = model.look
        edit(&l)
        withAnimation(Motion.respecting(reduce, Motion.spring)) { model.look = l }
    }

    static func chooseSeason(_ s: Season, _ model: AppModel, _ mountain: Mountain, reduce: Bool) {
        setLook(model, reduce: reduce) { $0.season = s == SeasonRule.typical(for: mountain) ? nil : s }
    }

    static func stepPeak(_ by: Int, _ model: AppModel, reduce: Bool) {
        let peaks = model.peaks(for: model.plan.minutes)
        guard !peaks.isEmpty else { return }
        let index = peaks.firstIndex { $0.id == model.plan.peakID } ?? 0
        let next = peaks[(index + by + peaks.count) % peaks.count]
        withAnimation(Motion.respecting(reduce, Motion.standard)) { model.selectPeak(next.id) }
    }

    static func hourLabel(_ t: TimeOfDay, _ mountain: Mountain) -> String {
        if let h = t.setOffHour(for: mountain) { return SummitFormat.clock(h) }
        return SummitFormat.clock(mountain.trail.hour(at: 0))
    }
}

// MARK: - The margin

/// The printed controls a slip can open from.
enum MarginField: String { case peak, length, time, season }

/// Where each printed word sits, so its slip can open lined up with it.
private struct MarginAnchors: PreferenceKey {
    static let defaultValue: [MarginField: Anchor<CGRect>] = [:]
    static func reduce(value: inout [MarginField: Anchor<CGRect>], nextValue: () -> [MarginField: Anchor<CGRect>]) {
        value.merge(nextValue()) { $1 }
    }
}

/// Places one slip with its bottom `bottom` pt above the window's bottom and its
/// leading edge at `anchorX`, clamped so the whole slip stays `inset` inside the window.
private struct SlipPlacement: Layout {
    var anchorX: CGFloat
    var bottom: CGFloat
    var inset: CGFloat

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        proposal.replacingUnspecifiedDimensions()
    }

    func placeSubviews(in b: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        for s in subviews {
            let size = s.sizeThatFits(.unspecified)
            let x = max(b.minX + inset, min(b.minX + anchorX, b.maxX - inset - size.width))
            s.place(at: CGPoint(x: x, y: b.maxY - bottom), anchor: .bottomLeading, proposal: ProposedViewSize(size))
        }
    }
}

/// The bottom margin of the print: title on the left, the settings beside it,
/// the luggage tag on the right. An open slip rises from the margin's top edge
/// over the foreground, at the left, away from the summit.
private struct PosterMargin: View {
    var discs: [CGRect] = []
    var summit: CGPoint? = nil
    var toggleFrame: () -> Void
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.posterBleed) private var bleed
    @State private var open: MarginField?

    /// Full bleed: where the title block stands in the sky (leading x, top y, width).
    /// Under the tab bar at the left margin; when the sun or the moon would sit behind
    /// the block, it starts just right of the disc if the sky there is wide enough before
    /// the summit (the name then fits that width), else it drops just below the disc.
    private var skySpot: (x: CGFloat, y: CGFloat, width: CGFloat) {
        let left = Print.border + 28
        let summitRoom = summit.map { $0.x - 56 } ?? (left + 560)
        let zone = CGRect(x: left, y: Print.skyTop, width: 560, height: 150)
        guard let disc = discs.map({ $0.insetBy(dx: -24, dy: -20) }).first(where: { $0.intersects(zone) }) else {
            return (left, Print.skyTop, min(560, summitRoom - left))
        }
        let beside = disc.maxX + 4
        if summitRoom - beside >= 380 {
            return (beside, Print.skyTop, min(560, summitRoom - beside))
        }
        return (left, disc.maxY, min(560, summitRoom - left))
    }
    var body: some View {
        let m = model.planMountain
        HStack(alignment: .bottom, spacing: 0) {
            if let m {
                if !bleed {
                    TitleBlock(mountain: m, open: $open, toggleFrame: toggleFrame)
                        .frame(minWidth: 250, maxWidth: 540, alignment: .leading)
                        .layoutPriority(1)
                    // A thin printed rule between the title and the settings.
                    Rectangle().fill(Palette.ink.opacity(0.3)).frame(width: 0.75, height: 64)
                        .padding(.horizontal, 26)
                        .padding(.bottom, 4)
                        .accessibilityHidden(true)
                }
                SettingsBlock(mountain: m, open: $open)
                    // Full bleed: the two lines centred in the foot band.
                    .padding(.bottom, bleed ? -10 : 0)
                // >= 26 px clear of the tag's string and eyelet (they hang 34 px left of the tag).
                Spacer(minLength: 60)
            } else {
                Spacer()
            }
            // Full bleed has no paper to set a grommet into: the tag lies on the poster
            // by its own punched hole, with no string tied to the art.
            LuggageTag(enabled: m != nil, strung: !bleed)
                .environment(\.posterBleed, false)
        }
        .padding(.leading, Print.border + 28)
        .padding(.trailing, Print.border + 20)
        .padding(.bottom, 20)
        .frame(height: Print.margin + Print.border, alignment: .bottom)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
        .overlay(alignment: .topLeading) {
            // Full bleed: the title stands in the open sky at the top left, like a
            // travel poster's headline, away from the summit and the foreground.
            if bleed, let m {
                let spot = skySpot
                TitleBlock(mountain: m, open: $open, toggleFrame: toggleFrame)
                    .frame(maxWidth: max(330, spot.width), alignment: .leading)
                    .padding(.leading, spot.x)
                    .padding(.top, spot.y)
                    // Ink on a pale sky, cream on a dark one (no halo either way).
                    .environment(\.posterLightSky, posterLightSky(m, look: model.look))
                    .transition(.opacity)
            }
        }
        .background(alignment: .bottom) {
            // While a slip is open, a click anywhere else on the poster closes it.
            if open != nil {
                Color.white.opacity(0.001)
                    .contentShape(Rectangle())
                    .onTapGesture { open = nil }
                    .accessibilityHidden(true)
            }
        }
        .overlayPreferenceValue(MarginAnchors.self) { anchors in
            // The slip opens above the margin, lined up with the printed word that was
            // clicked, and slides left only as far as it must to stay inside the print.
            GeometryReader { proxy in
                if let m, let field = open {
                    let word = anchors[field].map { proxy[$0] }
                    SlipPlacement(anchorX: (word?.minX ?? Print.border + 22) - 10,
                                  // Every slip opens above the tag's top edge (the tag stands in the
                                  // bottom 148 pt in both states), so no slip ever covers the tag;
                                  // full bleed's title is in the sky, far above.
                                  bottom: Print.margin + 10,
                                  inset: Print.border + 10) {
                        MarginSlip(field: field, mountain: m, open: $open)
                            .environment(\.posterBleed, false)
                            .transition(.opacity.combined(with: .offset(y: 8)))
                    }
                }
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
    var toggleFrame: () -> Void
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.posterBleed) private var bleed

    var body: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let index = peaks.firstIndex { $0.id == mountain.id } ?? 0
        VStack(alignment: .leading, spacing: 2) {
            HStack(alignment: .center, spacing: 28) {
                Button { open = open == .peak ? nil : .peak } label: {
                    PosterTitle(name: posterName(mountain.name))
                        .modifier(PrintInk(color: open == .peak ? (bleed ? Palette.accent : Print.stampInk) : Palette.ink))
                        .padding(.top, 8)
                        .padding(.bottom, -8)
                        .contentTransition(.opacity)
                }
                .buttonStyle(PrintedWordStyle(underline: false, active: open == .peak))
                .anchorPreference(key: MarginAnchors.self, value: .bounds) { [.peak: $0] }
                .accessibilityLabel("Peak, \(mountain.name)")
                .accessibilityValue("\(index + 1) of \(peaks.count) \(model.plan.minutes)-minute climbs")
                .accessibilityHint("Opens the list of peaks; arrow keys step through them")
                .accessibilityAdjustableAction { dir in PlanEdit.stepPeak(dir == .increment ? 1 : -1, model, reduce: reduceMotion) }
                .arrowKeys { PlanEdit.stepPeak($0, model, reduce: reduceMotion) }
                .layoutPriority(1)

                HStack(spacing: 6) {
                    ArrowStamp(symbol: "chevron.left", label: "Previous peak") { PlanEdit.stepPeak(-1, model, reduce: reduceMotion) }
                    Text("\(index + 1) of \(peaks.count)")
                        .printCaps(Print.muted)
                        .monospacedDigit()
                        .fixedSize()
                        .contentTransition(.numericText())
                        .accessibilityHidden(true)
                    ArrowStamp(symbol: "chevron.right", label: "Next peak") { PlanEdit.stepPeak(1, model, reduce: reduceMotion) }
                }
                .disabled(peaks.count < 2)
                // The one frame control: framed print <-> full bleed (⌘⇧F).
                ArrowStamp(symbol: bleed ? "rectangle.inset.filled" : "arrow.up.left.and.arrow.down.right",
                           label: bleed ? "Show as a framed print" : "Show full bleed",
                           action: toggleFrame)
                    .keyboardShortcut("f", modifiers: [.command, .shift])
                    .accessibilityValue(bleed ? "Full bleed" : "Framed print")
            }
            Text(subtitle)
                .printCaps(Print.muted)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
                .contentTransition(.opacity)
                .padding(.leading, 3)
        }
    }

    private var subtitle: String {
        let place = mountain.custom ? "Sketched" : mountain.country
        return "\(place) · \(SummitFormat.elevation(mountain.elevation)) m · \(mountain.trail.name)"
    }
}

/// The peak name set like a poster's title: the largest single line that fits,
/// then two balanced lines for long names, never an ellipsis.
private struct PosterTitle: View {
    var name: String

    var body: some View {
        ViewThatFits(in: .horizontal) {
            line(88)
            line(76)
            line(66)
            line(58)
            if let pair = Self.balanced(name) {
                // Two lines set solid (tight leading), so they stand no taller than one 88 pt line.
                VStack(alignment: .leading, spacing: -15) {
                    Text(pair.0)
                    Text(pair.1)
                }
                .font(Typo.poster(48)).tracking(1.5)
                .fixedSize()
                .padding(.top, 6)
            }
            Text(name).font(Typo.poster(58)).tracking(1.5).lineLimit(1).minimumScaleFactor(0.4)
        }
        .accessibilityLabel(name)
    }

    private func line(_ size: CGFloat) -> some View {
        Text(name).font(Typo.poster(size)).tracking(size > 70 ? 2 : 1.5).lineLimit(1).fixedSize()
    }

    /// "NEVADO OJOS DEL SALADO" -> ("NEVADO OJOS", "DEL SALADO"): break at the space nearest
    /// the middle; never leave a stub like "MT." alone on a line.
    static func balanced(_ s: String) -> (String, String)? {
        let n = s.count
        let cuts = s.indices.filter { s[$0] == " " }.map { s.distance(from: s.startIndex, to: $0) }
            .filter { $0 >= 5 && n - $0 - 1 >= 5 }
        guard n > 12, let mid = cuts.min(by: { abs($0 - n / 2) < abs($1 - n / 2) }) else { return nil }
        let i = s.index(s.startIndex, offsetBy: mid)
        return (String(s[..<i]), String(s[s.index(after: i)...]))
    }
}

/// "Mount Kilimanjaro" -> "MT. KILIMANJARO": poster style keeps the abbreviation.
private func posterName(_ name: String) -> String {
    var n = name
    if n.hasPrefix("Mount ") { n = "Mt. " + n.dropFirst(6) }
    return n.uppercased()
}

/// The settings as printed lines: "45 MIN · IN AUTUMN" / "SET OFF AT DAWN", with
/// the times they imply beneath in the same caps, in the muted ink.
private struct SettingsBlock: View {
    var mountain: Mountain
    @Binding var open: MarginField?
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.posterBleed) private var bleed

    var body: some View {
        let look = model.look
        let facts = PeakFacts(mountain: mountain, look: look)
        let seasons = SeasonRule.applies(to: mountain)
        // Framed: three printed lines in the margin. Full bleed: two lines in the foot band
        // (the two choices on one line, the times they imply beneath).
        let rows = bleed ? AnyLayout(HStackLayout(alignment: .firstTextBaseline, spacing: 0))
                         : AnyLayout(VStackLayout(alignment: .leading, spacing: 9))
        VStack(alignment: .leading, spacing: bleed ? 5 : 9) {
          rows {
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                word(.length, "\(model.plan.minutes) min", a11y: "Length, \(model.plan.minutes) minutes") { by in
                    PlanEdit.cycle(Durations.all, model.plan.minutes, by, reduce: reduceMotion) { model.selectDuration($0) }
                }
                if seasons {
                    let shown = look.shownSeason(for: mountain)
                    fixed("  ·  in ")
                    word(.season, shown.lookLabel, a11y: "Season, \(shown.lookLabel)") { by in
                        PlanEdit.cycle(Season.allCases, shown, by, reduce: reduceMotion) {
                            PlanEdit.chooseSeason($0, model, mountain, reduce: reduceMotion)
                        }
                    }
                    .transition(.opacity)
                }
            }
            .padding(.leading, bleed ? 0 : -3)
            if bleed { fixed("  ·  ") }
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                fixed("Set off ")
                word(.time, setOffPhrase(look.timeOfDay), a11y: "Set off, \(look.timeOfDay.label)") { by in
                    PlanEdit.cycle(TimeOfDay.allCases, look.timeOfDay, by, reduce: reduceMotion) { t in
                        PlanEdit.setLook(model, reduce: reduceMotion) { $0.timeOfDay = t }
                    }
                }
            }
          }
            Text("\(facts.gain) climb  ·  \(facts.setOff) to \(facts.top)")
                .printCaps(Print.muted)
                .monospacedDigit()
                .contentTransition(.numericText())
                .accessibilityLabel("Climb \(facts.gain), set off \(facts.setOff), top at \(facts.top)")
        }
        .fixedSize()
    }

    private func fixed(_ s: String) -> some View {
        Text(s).printCaps(Print.muted).accessibilityHidden(true)
    }

    /// One printed value: a button that opens its slip above the margin.
    private func word(_ field: MarginField, _ text: String, a11y: String,
                      adjust: @escaping (Int) -> Void) -> some View {
        Button { open = open == field ? nil : field } label: {
            Text(text)
                .printCaps(Palette.ink)
                .contentTransition(.opacity)
        }
        .buttonStyle(PrintedWordStyle(underline: true, active: open == field))
        .anchorPreference(key: MarginAnchors.self, value: .bounds) { [field: $0] }
        .accessibilityLabel(a11y)
        .accessibilityHint("Opens the choices; arrow keys step through them")
        .accessibilityAdjustableAction { dir in adjust(dir == .increment ? 1 : -1) }
        .arrowKeys(adjust)
    }

    private func setOffPhrase(_ t: TimeOfDay) -> String {
        switch t {
        case .real: "on the real schedule"
        case .dawn: "at dawn"
        case .morning: "in the morning"
        case .afternoon: "in the afternoon"
        case .evening: "in the evening"
        case .night: "at night"
        }
    }
}

extension View {
    /// Arrow keys on a focused printed word step its value (left/down back, right/up on).
    func arrowKeys(_ step: @escaping (Int) -> Void) -> some View {
        onKeyPress(keys: [.leftArrow, .rightArrow, .upArrow, .downArrow]) { press in
            step(press.key == .leftArrow || press.key == .downArrow ? -1 : 1)
            return .handled
        }
    }
}

/// The slip for the open field: peaks as a two-column printed list, the other
/// settings as one printed strip of choices.
private struct MarginSlip: View {
    var field: MarginField
    var mountain: Mountain
    @Binding var open: MarginField?
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let look = model.look
        switch field {
        case .peak:
            PrintedSlip(title: "\(model.plan.minutes)-minute climbs",
                        items: model.peaks(for: model.plan.minutes).map { .init(id: $0.id, label: $0.name, detail: $0.country) },
                        selection: mountain.id, columns: 2) { id in
                withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(id) }
                open = nil
            }
        case .length:
            PrintedSlip(title: "Focus length",
                        items: Durations.all.map { .init(id: "\($0)", label: "\($0) min", detail: nil) },
                        selection: "\(model.plan.minutes)") { id in
                if let v = Int(id) { withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectDuration(v) } }
                open = nil
            }
        case .time:
            PrintedSlip(title: "Set off",
                        items: TimeOfDay.allCases.map { .init(id: $0.rawValue, label: $0 == .real ? "Real schedule" : $0.label,
                                                              detail: PlanEdit.hourLabel($0, mountain)) },
                        selection: look.timeOfDay.rawValue) { id in
                if let t = TimeOfDay(rawValue: id) { PlanEdit.setLook(model, reduce: reduceMotion) { $0.timeOfDay = t } }
                open = nil
            }
        case .season:
            let shown = look.shownSeason(for: mountain)
            PrintedSlip(title: "Season",
                        items: Season.allCases.map {
                            .init(id: $0.rawValue, label: $0.lookLabel,
                                  detail: $0 == SeasonRule.typical(for: mountain) ? "real climb" : nil)
                        },
                        selection: shown.rawValue) { id in
                if let s = Season(rawValue: id) { PlanEdit.chooseSeason(s, model, mountain, reduce: reduceMotion) }
                open = nil
            }
        }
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
        @Environment(\.posterBleed) private var bleed

        var body: some View {
            // Printed small print, not a web link: a tiny caret marks a value you can
            // change; the solid underline appears only on hover, focus or while open.
            let mark = bleed ? Palette.accent : Palette.accentDeep
            // The caret rides in an overlay so the word keeps its own text baseline.
            configuration.label
                .padding(.trailing, underline ? 11 : 0)
                .overlay(alignment: .trailing) {
                    if underline {
                        Image(systemName: "chevron.down")
                            .font(.system(size: 6.5, weight: .heavy))
                            .foregroundStyle(mark)
                            .shadow(color: bleed ? Palette.ink.opacity(0.85) : .clear, radius: 0, x: 1, y: 1)
                            .rotationEffect(.degrees(active ? 180 : 0))
                            .offset(y: -0.5)
                            .accessibilityHidden(true)
                    }
                }
                .padding(.horizontal, 3)
                .padding(.vertical, 1)
                .overlay(alignment: .bottom) {
                    if underline {
                        Line()
                            .stroke(mark, style: StrokeStyle(lineWidth: active ? 2 : 1.5, lineCap: .round))
                            .frame(height: 2)
                            .padding(.horizontal, 3)
                            .offset(y: 2)
                            .opacity(active || hover || focused ? 1 : 0)
                    }
                }
                .background(
                    // The small printed words get a soft wash; the big title changes ink instead.
                    RoundedRectangle(cornerRadius: 4, style: .continuous)
                        .fill(Palette.ink.opacity(underline && (hover || active) ? (bleed ? 0.3 : 0.06) : 0))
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
    @Environment(\.posterBleed) private var bleed
    @Environment(\.posterLightSky) private var lightSky

    var body: some View {
        // Cream on the art (dark skies, the foot band); ink on a pale sky.
        let onArt = bleed && !lightSky
        let ink = onArt ? Print.paper : Palette.ink
        let ground = onArt ? Palette.ink : Print.paper
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 10, weight: .bold))
                .foregroundStyle(hover ? ground : ink)
                .frame(width: 26, height: 26)
                .background(Circle().fill(hover ? ink : (onArt ? Palette.ink.opacity(0.35) : Color.clear)))
                .overlay(Circle().strokeBorder(ink.opacity(onArt ? 0.85 : 0.6), lineWidth: 1))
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

/// A printed slip of choices, in the margin's own language: the print's paper,
/// a double keyline like the picture's, a flat offset shadow, every line in the
/// tracked caps. The chosen choice is underlined in solid accent and marked with
/// a filled dot. Choices run across (one row) or in columns.
struct PrintedSlip: View {
    struct Item: Identifiable {
        var id: String
        var label: String
        var detail: String?
    }

    var title: String
    var items: [Item]
    var selection: String
    /// 0 = one row across; n = n columns, rows top to bottom.
    var columns: Int = 0
    var choose: (String) -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 0) {
            Text(title)
                .printCaps(Print.muted)
                .fixedSize()
                .padding(.leading, 16)
                .padding(.trailing, 14)
                .padding(.top, 13)
            Rectangle().fill(Palette.ink.opacity(0.25)).frame(width: 0.75)
                .padding(.vertical, 10)
            if columns > 0 {
                Grid(alignment: .leading, horizontalSpacing: 4, verticalSpacing: 0) {
                    ForEach(Array(stride(from: 0, to: items.count, by: columns)), id: \.self) { start in
                        GridRow {
                            ForEach(items[start..<min(start + columns, items.count)]) { item in
                                SlipChoice(item: item, on: item.id == selection, inline: true) { choose(item.id) }
                            }
                        }
                    }
                }
                .padding(.horizontal, 6)
                .padding(.vertical, 6)
            } else {
                HStack(alignment: .top, spacing: 2) {
                    ForEach(items) { item in
                        SlipChoice(item: item, on: item.id == selection, inline: false) { choose(item.id) }
                    }
                }
                .padding(.horizontal, 6)
                .padding(.vertical, 6)
            }
        }
        .fixedSize()
        .background {
            Rectangle().fill(Palette.ink.opacity(0.22)).offset(x: 4, y: 4)
            Rectangle().fill(Print.paper)
            Rectangle().strokeBorder(Palette.ink.opacity(0.6), lineWidth: 0.75)
            Rectangle().strokeBorder(Palette.ink.opacity(0.25), lineWidth: 0.75).padding(3)
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel(title)
    }

    private struct SlipChoice: View {
        var item: Item
        var on: Bool
        /// Detail on the same line (lists) or beneath (the strip).
        var inline: Bool
        var action: () -> Void
        @State private var hover = false
        @FocusState private var focused: Bool

        var body: some View {
            Button(action: action) {
                let label = HStack(spacing: 6) {
                    Circle().fill(Palette.accentDeep).frame(width: 5, height: 5).opacity(on ? 1 : 0)
                    Text(item.label)
                        .printCaps(Palette.ink)
                        .lineLimit(1)
                        .fixedSize()
                        .overlay(alignment: .bottom) {
                            Rectangle().fill(Palette.accentDeep).frame(height: 2).offset(y: 3).opacity(on ? 1 : 0)
                        }
                }
                Group {
                    if inline {
                        HStack(spacing: 10) {
                            label
                            Spacer(minLength: 8)
                            if let d = item.detail { Text(d).printCaps(Print.muted).fixedSize() }
                        }
                        .frame(minWidth: 220, alignment: .leading)
                        .frame(height: 30)
                    } else {
                        VStack(alignment: .leading, spacing: 5) {
                            label
                            Text(item.detail ?? " ").printCaps(Print.muted).monospacedDigit().fixedSize()
                                .padding(.leading, 11)
                        }
                        .padding(.vertical, 7)
                    }
                }
                .padding(.horizontal, 10)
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

/// A kraft luggage tag tied with string to a brass eyelet in the margin, kept
/// wholly inside the margin: the task written by hand, and the Begin climb stamp.
private struct LuggageTag: View {
    var enabled: Bool
    /// Framed print: the string runs to a brass grommet set into the paper margin.
    /// Full bleed: no string or grommet (nothing glued onto the art).
    var strung: Bool = true
    @Environment(AppModel.self) private var model
    @FocusState private var taskFocused: Bool

    var body: some View {
        @Bindable var model = model
        HStack(spacing: 0) {
            // The tag's hole end.
            ZStack {
                Circle().fill(Print.paper).frame(width: 15, height: 15)
                Circle().strokeBorder(Print.kraftEdge, lineWidth: 3).frame(width: 15, height: 15)
                Circle().fill(Palette.ink.opacity(0.75)).frame(width: 6.5, height: 6.5)
            }
            .frame(width: 32)
            Rectangle().fill(Palette.ink.opacity(0.16)).frame(width: 1)
                .padding(.vertical, 12)
            VStack(alignment: .leading, spacing: 0) {
                Text("Today I'm working on").printCaps(Palette.ink)
                // Written by hand: the task wraps onto two lines like ink on a card; clicking
                // (or tabbing in) swaps in the editable field.
                let written = !model.task.isEmpty && !taskFocused
                ZStack(alignment: .topLeading) {
                    TextField("", text: $model.task,
                              prompt: Text("write the task here").foregroundStyle(Palette.pen.opacity(0.5)))
                        .textFieldStyle(.plain)
                        .font(Typo.tagHand(18))
                        .foregroundStyle(Palette.pen)
                        .focused($taskFocused)
                        .opacity(written ? 0 : 1)
                        .accessibilityLabel("Today I'm working on")
                    if written {
                        Typo.tagHandText(model.task, 18)
                            .foregroundStyle(Palette.pen)
                            .lineSpacing(-7)
                            .lineLimit(2)
                            .truncationMode(.tail)
                            .fixedSize(horizontal: false, vertical: true)
                            .contentShape(Rectangle())
                            .onTapGesture { taskFocused = true }
                            .accessibilityHidden(true)
                    }
                }
                .padding(.top, 2)
                .frame(maxWidth: .infinity, minHeight: 46, maxHeight: 46, alignment: .topLeading)
                .overlay(alignment: .bottom) {
                    // A writing line only while empty or being written; written ink stands alone.
                    Rectangle()
                        .fill(taskFocused ? Palette.accent : Palette.ink.opacity(0.3))
                        .frame(height: taskFocused ? 1.6 : 0.8)
                        .opacity(written ? 0 : 1)
                        .animation(Motion.quick, value: taskFocused)
                }
                HStack {
                    Spacer()
                    BeginStamp(enabled: enabled)
                }
                .padding(.top, 9)
            }
            .padding(.leading, 13)
            .padding(.trailing, 14)
            .padding(.vertical, 8)
        }
        .frame(width: 292, height: 114)
        .background {
            LuggageTagShape().fill(Palette.ink.opacity(0.22)).offset(x: 3, y: 3)
            LuggageTagShape().fill(Print.kraft)
            LuggageTagShape().stroke(Print.kraftEdge, lineWidth: 1)
        }
        .overlay(alignment: .leading) {
            // The string: threaded through the hole and tied to a brass eyelet in the margin.
            ZStack(alignment: .topLeading) {
                TagString()
                    .stroke(Color(hex: 0x8A7457), style: StrokeStyle(lineWidth: 1.5, lineCap: .round))
                // A brass grommet set into the print: flat offset shadow, washer ring,
                // and a dark hole the string passes through, so the string is tied to something.
                ZStack {
                    Circle().fill(Palette.ink.opacity(0.35)).frame(width: 15, height: 15).offset(x: 1.5, y: 1.5)
                    Circle().fill(Color(hex: 0xB08D57)).frame(width: 15, height: 15)
                    Circle().strokeBorder(Color(hex: 0x7A5F36), lineWidth: 1).frame(width: 15, height: 15)
                    Circle().strokeBorder(Color(hex: 0xE2C690), lineWidth: 1).frame(width: 11, height: 11)
                    Circle().fill(Color(hex: 0x2A2620)).frame(width: 6, height: 6)
                }
                .offset(x: 12 - 7.5, y: 14 - 7.5)
            }
            .frame(width: 60, height: 80)
            .offset(x: -42, y: -16)
            .opacity(strung ? 1 : 0)
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
        .rotationEffect(.degrees(-1.2), anchor: .leading)
    }
}

/// A luggage tag: a card with its left corners clipped.
nonisolated private struct LuggageTagShape: Shape {
    func path(in r: CGRect) -> Path {
        let c: CGFloat = 20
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
        let hole = CGPoint(x: r.minX + 58, y: r.minY + 56)
        let eyelet = CGPoint(x: r.minX + 12, y: r.minY + 14)
        p.move(to: hole)
        p.addCurve(to: eyelet,
                   control1: CGPoint(x: r.minX + 30, y: r.minY + 70),
                   control2: CGPoint(x: r.minX + 4, y: r.minY + 42))
        p.move(to: hole)
        p.addCurve(to: eyelet,
                   control1: CGPoint(x: r.minX + 40, y: r.minY + 46),
                   control2: CGPoint(x: r.minX + 22, y: r.minY + 30))
        return p
    }
}

/// Begin climb: a rubber stamp in the accent ink that opens the permit. Pressing
/// it stamps: the ink fills and the stamp drops a little (a plain fill change when
/// the user asks for reduced motion).
private struct BeginStamp: View {
    var enabled: Bool
    @Environment(AppModel.self) private var model
    @State private var hover = false
    @FocusState private var focused: Bool

    var body: some View {
        Button { model.openPermitForPlan() } label: {
            HStack(spacing: 6) {
                Text("Begin climb")
                    .font(Typo.poster(21))
                    .tracking(1.6)
                    .textCase(.uppercase)
                Image(systemName: "arrow.right").font(.system(size: 11, weight: .heavy))
            }
        }
        .buttonStyle(StampStyle(hover: hover, focused: focused))
        .focused($focused)
        .focusEffectDisabled()
        .onHover { hover = $0 }
        .animation(Motion.quick, value: hover)
        .keyboardShortcut(.defaultAction)
        .disabled(!enabled)
        .help("Begin climb: open the climbing permit (Return)")
        .accessibilityLabel("Begin the climb")
        .accessibilityHint("Opens the climbing permit")
    }

    private struct StampStyle: ButtonStyle {
        var hover: Bool
        var focused: Bool

        func makeBody(configuration: Configuration) -> some View {
            StampBody(configuration: configuration, hover: hover, focused: focused)
        }

        struct StampBody: View {
            let configuration: Configuration
            let hover: Bool
            let focused: Bool
            @Environment(\.accessibilityReduceMotion) private var reduceMotion
            /// Snapshot-only: SUMMIT_SNAPSHOT_STAMP=hover|press shows that state in a still
            /// (used for the morning page's stamp frames; the live app never sets it).
            private static let forced = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_STAMP"]

            var body: some View {
                let pressed = configuration.isPressed || Self.forced == "press"
                let hovered = hover || Self.forced == "hover"
                let inked = pressed || hovered
                configuration.label
                    .foregroundStyle(inked ? Print.paper : Print.stampInk)
                    .padding(.horizontal, 11)
                    .padding(.top, 3)
                    .frame(height: 30)
                    .background(RoundedRectangle(cornerRadius: 4)
                        .fill(pressed ? Color(hex: 0x8C2C0E) : (hovered ? Print.stampInk : Print.paper.opacity(0.4))))
                    .overlay(RoundedRectangle(cornerRadius: 4).strokeBorder(Print.stampInk, lineWidth: 2))
                    .overlay(RoundedRectangle(cornerRadius: 6).strokeBorder(Palette.ink, lineWidth: focused ? 2 : 0).padding(-3))
                    // Square to the tag: the tag's own -1.2° hang is the one deliberate tilt.
                    .scaleEffect(pressed && !reduceMotion ? 0.95 : 1)
                    .offset(y: pressed && !reduceMotion ? 1.5 : 0)
                    .animation(reduceMotion ? nil : .snappy(duration: 0.12), value: pressed)
                    .contentShape(Rectangle())
            }
        }
    }
}
