import SummitCore
import SummitScene
import SwiftUI

/// Expedition as a travel poster: the scene fills the window, the peak's name is
/// the poster title (upper left, clear of the summit, which sits right of centre),
/// and the plan prints straight on the art along the bottom edge (no card): one line
/// (duration, peak pager, task, Plan, Begin) that opens on click or keyboard focus
/// into three printed rows with every setting.
struct ExpeditionView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.sceneLibraries) private var libs
    @State private var ticketOpen = false

    /// Dark print ink when the scene behind the plan line is bright, cream when it is dark:
    /// whichever has the higher contrast against the drawn pixels under the line's band.
    private func ticketInk(_ size: CGSize) -> Bool {
        guard let m = model.planMountain else { return true }
        let band = CGRect(x: Layout.margin, y: size.height - 150, width: min(720, size.width - Layout.margin * 2), height: 130)
        if let lum = BackdropTone.luminance(mountain: m, library: libs.library, look: model.look, size: size,
                                            focusX: 0.66, rect: band) {
            return BackdropTone.contrast(PosterTitle.printInkLuminance, lum) >= BackdropTone.contrast(PosterTitle.creamLuminance, lum)
        }
        return SkyState(mountain: m, hour: model.look.hour(m, at: 0)).level >= 0.5
    }

    var body: some View {
        ZStack(alignment: .bottomLeading) {
            if let m = model.planMountain {
                SceneHost(mountain: m, progress: 0, focusX: 0.66, look: model.look)
                    .id(m.id)
                    .transition(.opacity)
                    .ignoresSafeArea()
            }
            GeometryReader { geo in
                PosterTitle(maxWidth: max(280, geo.size.width * 0.44 - Layout.margin), window: geo.size)
                    .padding(.leading, Layout.margin)
                    .padding(.top, TopBar.height + 22)
            }

            GeometryReader { geo in
                // The plan prints straight on the art, on the title's left margin at every size.
                let darkInk = ticketInk(geo.size)
                ZStack(alignment: .bottomLeading) {
                    // A soft wash rising from the bottom edge (no edge, no box) so the small type
                    // holds on busy foregrounds: cream under dark ink, dusk under cream ink. The open
                    // plan is a sheet of paper with its own ground, so the scene stays clean then.
                    if !ticketOpen {
                        LinearGradient(colors: [(darkInk ? PosterTitle.cream : PosterTitle.printInk).opacity(0),
                                                (darkInk ? PosterTitle.cream : PosterTitle.printInk).opacity(darkInk ? 0.2 : 0.34)],
                                       startPoint: .top, endPoint: .bottom)
                            .frame(height: 110)
                            .frame(maxWidth: .infinity)
                            .allowsHitTesting(false)
                            .accessibilityHidden(true)
                            .transition(.opacity)
                    }
                    PlanTicket(darkInk: darkInk, open: $ticketOpen, compact: geo.size.height < 780)
                        .padding(.leading, Layout.margin)
                        .padding(.bottom, Layout.ticketInset)
                }
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
    }

    enum Layout {
        /// The poster's outer margin (title, kicker, plan line): a poster's generous left
        /// margin (44 pt read as tight against the window edge).
        static let margin: CGFloat = 72
        /// The plan line's distance from the window's bottom edge.
        static let ticketInset: CGFloat = 22
    }
}

// MARK: - Poster title

/// The peak's name as a travel-poster title: a demi-bold condensed face in one flat ink
/// (print ink or paper cream, by the scene behind it) with a small tracked kicker above
/// (country, altitude, set-off time).
struct PosterTitle: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.sceneLibraries) private var libs
    var maxWidth: CGFloat
    /// The window (the scene's frame), to sample the scene behind the title.
    var window: CGSize = .zero

    static let cream = Color(hex: 0xF8F1E4)
    /// The title face: condensed Demi Bold (Heavy printed as the darkest mass on the screen
    /// and outweighed the peak). The fit measures and the printed Text use the same face.
    static let titleFace = "AvenirNextCondensed-DemiBold"
    static let printInk = Color(hex: 0x2B2F3A)

    static let printInkLuminance = BackdropTone.relativeLuminance(0x2B / 255.0, 0x2F / 255.0, 0x3A / 255.0)
    static let creamLuminance = BackdropTone.relativeLuminance(0xF8 / 255.0, 0xF1 / 255.0, 0xE4 / 255.0)

    /// The title prints in one flat ink, no offset (a pale offset read as a misregistered
    /// double print). Ink or cream is picked from the actual brightness behind the title:
    /// the scene is drawn small and the pixels under the title's box averaged
    /// (`BackdropTone`); whichever ink has the higher contrast ratio wins. Without the
    /// scenery (placeholder), the sky model's light level decides.
    private func inkOnBackdrop(_ m: Mountain, rect: CGRect) -> Bool {
        if let lum = BackdropTone.luminance(mountain: m, library: libs.library, look: model.look, size: window,
                                            focusX: 0.66, rect: rect) {
            return BackdropTone.contrast(Self.printInkLuminance, lum) >= BackdropTone.contrast(Self.creamLuminance, lum)
        }
        return SkyState(mountain: m, hour: model.look.hour(m, at: 0)).level >= 0.5
    }

    /// Letter spacing of the title: enough that touching letters (the TT of MATTERHORN)
    /// print with a clear gap instead of a hairline seam where their bars meet.
    static func tracking(_ size: CGFloat) -> CGFloat { (size * 0.035).rounded() }

    /// The title's size steps (4 pt apart): the largest that fits in open sky wins.
    static let sizes: [CGFloat] = Array(stride(from: CGFloat(112), through: 60, by: -4))

    /// The printed width of the title (capped at its frame) and the size it really prints at
    /// (the frame shrinks a title wider than it).
    private func titleMetrics(_ m: Mountain, size: CGFloat) -> (width: CGFloat, size: CGFloat) {
        guard let f = NSFont(name: Self.titleFace, size: size) else { return (min(maxWidth, size * 5), size) }
        let w = (m.name.uppercased() as NSString).size(withAttributes: [.font: f, .kern: Self.tracking(size)]).width
        return w > maxWidth ? (maxWidth, max(size * 0.4, (size * maxWidth / w).rounded(.down) - 1)) : (w, size)
    }

    private func kickerWidth(_ s: String) -> CGFloat {
        guard let f = NSFont(name: "AvenirNext-DemiBold", size: 12) else { return CGFloat(s.count) * 9.5 }
        return (s.uppercased() as NSString).size(withAttributes: [.font: f, .kern: 2.4]).width
    }

    private static var logged: Set<String> = []
    /// SUMMIT_TITLE_LOG=1: print each title placement once (for the snapshot measures).
    static func log(_ m: Mountain, _ p: Placement, _ window: CGSize) {
        guard ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil else { return }
        let line = "title \(m.id) \(Int(window.width))x\(Int(window.height)) x=\(Int(p.x)) size=\(Int(p.size)) drop=\(Int(p.drop)) ink=\(p.day ? "ink" : "cream") pill=\(p.pillTrailing ? "right" : "left") block=\(Int(p.block.minX)),\(Int(p.block.minY)),\(Int(p.block.maxX)),\(Int(p.block.maxY)) cloudgap=\(p.cloudGap.isFinite ? "\(Int(p.cloudGap))" : "none")"
        if logged.insert(line).inserted { FileHandle.standardError.write((line + "\n").data(using: .utf8)!) }
    }

    /// Where the title block prints: its left edge, title size, drop below the moon and ink.
    struct Placement: Equatable {
        var x: CGFloat
        var size: CGFloat
        var drop: CGFloat
        var day: Bool
        /// The title's printed width, and whether the previous/next pill aligns to its right end.
        var width: CGFloat = 0
        var pillTrailing = false
        /// The kicker + title box in window points (for the snapshot measures).
        var block: CGRect = .zero
        /// The nearest cloud's distance from that box (infinity without clouds).
        var cloudGap: CGFloat = .infinity
    }

    /// The title must never print over land. From the poster margin, the block (kicker and
    /// title) takes the largest size step whose letters sit wholly in open sky: above every
    /// ridge line under it by 16 pt (the scene's own ridges), every 4 pt strip of letters at
    /// 3:1 contrast or better against the drawn scene, and clear of the summit. A block that
    /// does not fit at the margin may slide right (up to 160 pt) before it shrinks.
    private func placement(_ m: Mountain, kicker: String) -> Placement {
        let margin = ExpeditionView.Layout.margin
        let drop = moonDrop(m)
        let top = TopBar.height + 22 + drop
        let kw = kickerWidth(kicker) + (m.custom ? 0 : KickerFlag.room(m.countryCode))
        let summit = BackdropTone.summit(mountain: m, library: libs.library, look: model.look, size: window, focusX: 0.66)
        let moon = BackdropTone.moon(mountain: m, library: libs.library, look: model.look, size: window, focusX: 0.66)
        let sun = BackdropTone.sun(mountain: m, library: libs.library, look: model.look, size: window, focusX: 0.66)
        let clouds = BackdropTone.clouds(mountain: m, library: libs.library, look: model.look, size: window, focusX: 0.66)
        func inkBox(_ x: CGFloat, _ size: CGFloat, _ w: CGFloat) -> CGRect {
            let f = NSFont(name: Self.titleFace, size: size)
            let asc = f?.ascender ?? size * 0.98, cap = f?.capHeight ?? size * 0.7
            let baseline = top + 24 + asc
            return CGRect(x: x, y: baseline - cap, width: w, height: cap)
        }
        /// The previous/next pill under the title (about 110 x 32 pt).
        func stepperBox(_ x: CGFloat, _ size: CGFloat) -> CGRect {
            let f = NSFont(name: Self.titleFace, size: size)
            let lineH = (f.map { $0.ascender - $0.descender + $0.leading } ?? size * 1.37)
            return CGRect(x: x, y: top + 24 + lineH + 10, width: 112, height: 32)
        }
        var fallback: Placement?
        // First the usual reach (up to 160 pt right of the margin); only when nothing fits
        // there (a cloud under the title's foot) a longer slide (to 240 pt) with smaller steps
        // down to 40 pt.
        let passes: [(sizes: [CGFloat], through: CGFloat)] = [(Self.sizes, margin + 160),
                                                              (Self.sizes + [56, 52, 48, 44, 40], margin + 240)]
        for pass in passes {
        for step in pass.sizes {
            let (tw, size) = titleMetrics(m, size: step)
            let w = max(tw, kw)
            for x in stride(from: margin, through: pass.through, by: 8) {
                let box = inkBox(x, size, tw)
                if let s = summit, x + w + 48 > s.x, box.maxY + 48 > s.y { break }
                if let moon, moon.insetBy(dx: -6, dy: -6).intersects(CGRect(x: x, y: top, width: w, height: box.maxY - top)) {
                    continue
                }
                if let sun, sun.insetBy(dx: -6, dy: -6).intersects(CGRect(x: x, y: top, width: w, height: box.maxY - top)) {
                    continue
                }
                // Clouds too: the kicker and title keep 12 pt clear of every cloud drawn.
                let block = CGRect(x: x, y: top, width: w, height: box.maxY - top)
                if clouds.contains(where: { $0.insetBy(dx: -12, dy: -12).intersects(block) }) { continue }
                guard let land = BackdropTone.landTop(mountain: m, library: libs.library, look: model.look, size: window,
                                                      focusX: 0.66, from: x - 16, to: x + w + 8) else {
                    // No scenery drawn (placeholder): the plain grid position.
                    return Placement(x: margin, size: Self.sizes[0], drop: drop, day: inkOnBackdrop(m, rect: box))
                }
                let day = inkOnBackdrop(m, rect: box)
                if fallback == nil {
                    let small = inkBox(margin, titleMetrics(m, size: Self.sizes.last!).size, titleMetrics(m, size: Self.sizes.last!).width)
                    fallback = Placement(x: margin, size: Self.sizes.last!, drop: drop, day: inkOnBackdrop(m, rect: small))
                }
                guard land >= box.maxY + 16 else { continue }
                let pill = stepperBox(x, size)
                func onLand(_ r: CGRect) -> Bool {
                    if let sun, sun.insetBy(dx: -4, dy: -4).intersects(r) { return true }
                    guard let under = BackdropTone.landTop(mountain: m, library: libs.library, look: model.look, size: window,
                                                           focusX: 0.66, from: r.minX - 12, to: r.maxX + 8) else { return false }
                    return under < r.maxY + 8
                }
                // The previous/next pill sits under the title's first letter, or under its last
                // one when land rises under the first.
                let trailing = onLand(pill) && !onLand(pill.offsetBy(dx: tw - pill.width, dy: 0))
                let worst = BackdropTone.worstStripContrast(mountain: m, library: libs.library, look: model.look,
                                                            size: window, focusX: 0.66, rect: box,
                                                            inkLuminance: day ? Self.printInkLuminance : Self.creamLuminance)
                if let worst, worst < 3 { continue }
                let gap = clouds.map { c -> CGFloat in
                    let dx = max(0, max(c.minX - block.maxX, block.minX - c.maxX))
                    let dy = max(0, max(c.minY - block.maxY, block.minY - c.maxY))
                    return (dx * dx + dy * dy).squareRoot()
                }.min() ?? .infinity
                return Placement(x: x, size: size, drop: drop, day: day, width: tw, pillTrailing: trailing, block: block,
                                 cloudGap: gap)
            }
        }
        }
        return fallback ?? Placement(x: margin, size: Self.sizes.last!, drop: drop, day: true)
    }

    /// How far the title block moves down so it never prints over the moon: when the
    /// scene's moon falls inside the kicker + title box, the block starts 12 pt below it.
    private func moonDrop(_ m: Mountain) -> CGFloat {
        let top = TopBar.height + 22
        let block = CGRect(x: ExpeditionView.Layout.margin, y: top, width: titleMetrics(m, size: Self.sizes[0]).width,
                           height: 24 + 132)
        guard let moon = BackdropTone.moon(mountain: m, library: libs.library, look: model.look, size: window,
                                           focusX: 0.66),
              moon.insetBy(dx: -6, dy: -6).intersects(block) else { return 0 }
        return max(0, moon.maxY + 12 - top)
    }

    var body: some View {
        if let m = model.planMountain {
            let facts = PeakFacts(mountain: m, look: model.look)
            let place = placement(m, kicker: kicker(m, facts))
            let _ = Self.log(m, place, window)
            let drop = place.drop
            let day = place.day
            let fill = day ? Self.printInk : Self.cream
            VStack(alignment: .leading, spacing: 6) {
                HStack(alignment: .firstTextBaseline, spacing: KickerFlag.gap) {
                    if !m.custom, let code = m.countryCode, !code.isEmpty {
                        KickerFlag(code: code)
                    }
                    Text(kicker(m, facts))
                        .font(Typo.body(12, .semibold))
                        .textCase(.uppercase)
                        .tracking(2.4)
                        .foregroundStyle(fill)
                        .lineLimit(1)
                        .contentTransition(.opacity)
                }
                Text(m.name)
                    .font(.custom(Self.titleFace, size: place.size))
                    .textCase(.uppercase)
                    .tracking(Self.tracking(place.size))
                    .foregroundStyle(fill)
                    .lineLimit(1)
                    .minimumScaleFactor(0.4)
                    .frame(maxWidth: maxWidth, alignment: .leading)
                    .id(m.id)
                    .transition(reduceMotion ? .opacity
                                : .asymmetric(insertion: .offset(y: 14).combined(with: .opacity), removal: .opacity))
                    .accessibilityAddTraits(.isHeader)
                // The previous/next pager lives on the ticket's line at the bottom edge,
                // never in the sky beside the summit.
            }
            .padding(.top, drop)
            .padding(.leading, place.x - ExpeditionView.Layout.margin)
        }
    }

    private func kicker(_ m: Mountain, _ f: PeakFacts) -> String {
        // The set-off time prints on the poster's caption line (it left the folded ticket).
        let place = m.custom ? "Sketched" : m.country
        return "\(place)  ·  \(f.summit)  ·  Set off \(f.setOff)"
    }
}

/// Previous / next peak of the chosen time, under the title: the quickest way to
/// leaf through the posters without opening the ticket.
struct PeakStepper: View {
    /// Paper pill with ink on day skies; dark glass at night.
    var day = false
    /// Printed on the ticket's paper: ink, no pill of its own.
    var onPaper = false
    /// Printed straight on a dark scene: cream instead of ink.
    var cream = false
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let i = peaks.firstIndex { $0.id == model.plan.peakID } ?? 0
        let ink = onPaper ? !cream : day
        HStack(spacing: 0) {
            arrow("chevron.left", label: "Previous peak", ink: ink) { step(-1, peaks, i) }
            // The count opens every peak of the chosen time (a printed menu, no chip row).
            Menu {
                ForEach(peaks) { e in
                    // A toggle item: the menu shows (and VoiceOver reads) the chosen peak as checked.
                    Toggle(isOn: Binding(get: { e.id == model.plan.peakID }, set: { _ in
                        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(e.id) }
                    })) {
                        Text(e.name)
                    }
                    .accessibilityLabel(e.name)
                }
            } label: {
                Text("\(i + 1) / \(max(peaks.count, 1))")
                    .font(Typo.body(12, .semibold))
                    .monospacedDigit()
                    .foregroundStyle(ink ? PosterTitle.printInk : onPaper ? PosterTitle.cream : .white.opacity(0.92))
                    .frame(minWidth: 40, minHeight: 26)
                    .contentShape(Rectangle())
                    .contentTransition(.numericText())
            }
            .menuStyle(.button)
            .buttonStyle(.plain)
            .menuIndicator(.hidden)
            .fixedSize()
            .help("Choose a peak")
            .accessibilityLabel("Peak \(i + 1) of \(peaks.count)")
            .accessibilityHint("Lists every peak of this time")
            arrow("chevron.right", label: "Next peak", ink: ink) { step(1, peaks, i) }
        }
        .padding(onPaper ? 0 : 3)
        .background {
            if !onPaper { Capsule().fill(day ? PosterTitle.cream.opacity(0.92) : Palette.glass) }
        }
        .disabled(peaks.count < 2)
    }

    private func step(_ d: Int, _ peaks: [CatalogEntry], _ i: Int) {
        guard !peaks.isEmpty else { return }
        let next = peaks[(i + d + peaks.count) % peaks.count]
        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(next.id) }
    }

    private func arrow(_ symbol: String, label: String, ink: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(ink ? PosterTitle.printInk : onPaper ? PosterTitle.cream : .white)
                .frame(width: 26, height: 26)
                .contentShape(Capsule())
        }
        .buttonStyle(PressableStyle())
        .help(label)
        .accessibilityLabel(label)
    }
}

// MARK: - Ticket

/// The plan printed straight on the poster's foot, no card: one quiet line of small type
/// (duration, peak pager, task, Plan, Begin) on the title's margin. Plan opens the same
/// settings as three printed rows above it (task, durations and season, set-off time,
/// peak and Begin). Ink or cream is chosen from the scene behind the line.
struct PlanTicket: View {
    /// Dark print ink (bright scene behind) or cream (dark scene).
    var darkInk: Bool = true
    @Binding var open: Bool
    /// A short window: the open sheet takes its compact size.
    var compact = false
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @FocusState private var focus: Field?

    enum Field: Hashable { case toggle, task }

    static let lineHeight: CGFloat = 30
    /// The open rows' label column (TASK, FOR, SET OFF) and the task's ruled line.
    static let labelWidth: CGFloat = 58
    static let taskWidth: CGFloat = 330

    private var fg: Color { darkInk ? PosterTitle.printInk : PosterTitle.cream }
    private var dim: Color { fg.opacity(darkInk ? 0.68 : 0.74) }

    var body: some View {
        Group {
            if open {
                PlanSheet(compact: compact) { setOpen(false); focus = nil }
                    .transition(reduceMotion ? .opacity : .opacity.combined(with: .offset(y: 28)))
            } else {
                foldedLine
                    .transition(.opacity)
            }
        }
        .fixedSize(horizontal: true, vertical: true)
        .onChange(of: focus) { _, f in
            if f != nil, !open { setOpen(true) }
        }
        .onExitCommand { if open { setOpen(false); focus = nil } }
        .onAppear { if model.snapshotTicketOpen { open = true } }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Climb ticket")
    }

    private func setOpen(_ v: Bool) {
        withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { open = v }
    }

    /// The duration as printed type: the number in bold, "MIN" small.
    private var duration: some View {
        HStack(alignment: .firstTextBaseline, spacing: 4) {
            Text("\(model.plan.minutes)")
                .font(Typo.body(15, .bold))
                .monospacedDigit()
                .foregroundStyle(fg)
                .contentTransition(.numericText())
            Text("min").kickerStyle(dim, size: 9.5)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(model.plan.minutes) minutes")
    }

    /// A thin printed separator between the line's parts.
    private var dot: some View {
        Text("·").font(Typo.body(13, .bold)).foregroundStyle(dim).accessibilityHidden(true)
    }

    // Folded: duration, the peak pager, the task, Plan and Begin as one printed line.
    private var foldedLine: some View {
        let m = model.planMountain
        let facts = m.map { PeakFacts(mountain: $0, look: model.look) }
        return HStack(alignment: .center, spacing: 12) {
            duration
            dot
            PeakStepper(onPaper: true, cream: !darkInk)
                .padding(.horizontal, -6)
            dot
            Button {
                setOpen(true)
            } label: {
                HStack(alignment: .firstTextBaseline, spacing: 16) {
                    HStack(alignment: .firstTextBaseline, spacing: 7) {
                        Text("Task").kickerStyle(dim, size: 9.5)
                        Text(model.task.isEmpty ? "Not written yet" : model.task)
                            .font(Typo.body(13.5, .semibold))
                            .foregroundStyle(model.task.isEmpty ? dim : fg)
                            .lineLimit(1)
                            .truncationMode(.tail)
                            .contentTransition(.opacity)
                    }
                    .frame(maxWidth: 260, alignment: .leading)
                    toggleLabel
                }
                .frame(height: Self.lineHeight)
                .contentShape(Rectangle())
            }
            .buttonStyle(PressableStyle())
            .focused($focus, equals: .toggle)
            .accessibilityLabel("Climb settings")
            .accessibilityValue(summaryForVoiceOver(m, facts))
            .accessibilityHint("Shows the task, time, peak, set-off time and season")
            .help("Show every setting")
            beginButton
                .padding(.leading, 6)
        }
    }

    private var toggleLabel: some View {
        HStack(spacing: 5) {
            Text(open ? "Fold" : "Plan")
                .font(Typo.body(12.5, .semibold))
            Image(systemName: "chevron.up")
                .font(.system(size: 9, weight: .bold))
                .rotationEffect(.degrees(open ? 180 : 0))
        }
        .foregroundStyle(fg)
        .padding(.vertical, 3)
        .overlay(alignment: .bottom) {
            // A printed rule under the word: faint, firm when keyboard focus is on it.
            Rectangle().fill(fg.opacity(focus == .toggle ? 0.9 : 0.35)).frame(height: 1)
        }
        .fixedSize()
    }

    /// Begin as accent type with an arrow and a short accent rule (no filled pill).
    private var beginButton: some View {
        Button {
            model.openPermitForPlan()
        } label: {
            // The word in the line's ink (orange type faded on pale ground); the accent is the
            // arrow and the rule under it.
            HStack(spacing: 6) {
                Text("Begin")
                    .font(Typo.body(14, .bold))
                    .foregroundStyle(fg)
                Image(systemName: "arrow.right").font(.system(size: 11, weight: .heavy))
                    .foregroundStyle(Palette.accent)
            }
            .padding(.vertical, 3)
            .overlay(alignment: .bottom) {
                Rectangle().fill(Palette.accent).frame(height: 2)
            }
            .frame(height: Self.lineHeight)
            .contentShape(Rectangle())
            .fixedSize()
        }
        .buttonStyle(PressableStyle())
        .keyboardShortcut(.defaultAction)
        .disabled(model.planMountain == nil)
        .help("Begin the climb (Return)")
        .accessibilityLabel("Begin the climb")
    }

    private func setOffText(_ m: Mountain?, _ f: PeakFacts?) -> String {
        guard let m, let f else { return "" }
        var parts = [f.setOff]
        if model.look.timeOfDay == .real { parts.append("Real schedule") }
        if SeasonRule.applies(to: m) { parts.append(model.look.shownSeason(for: m).lookLabel) }
        return parts.joined(separator: " · ")
    }

    private func summaryForVoiceOver(_ m: Mountain?, _ f: PeakFacts?) -> String {
        let task = model.task.isEmpty ? "no task written" : "task: \(model.task)"
        let time = model.look.timeOfDay == .real ? "" : " (\(model.look.timeOfDay.label.lowercased()))"
        return "\(model.plan.minutes) minutes, \(m?.name ?? "no peak"), set off \(setOffText(m, f))\(time), \(task), \(open ? "shown" : "hidden")"
    }
}

/// The six durations printed as numbers (no box): the chosen one in ink with an accent
/// rule under it, the others muted.
struct PrintedDurations: View {
    var options: [Int]
    @Binding var selection: Int
    var ink: Color = Palette.ink
    var muted: Color = Palette.muted
    @Namespace private var ns
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        HStack(spacing: 4) {
            ForEach(options, id: \.self) { m in
                let on = m == selection
                Button {
                    withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { selection = m }
                } label: {
                    Text("\(m)")
                        .font(Typo.body(14, on ? .bold : .medium))
                        .monospacedDigit()
                        .foregroundStyle(on ? ink : muted)
                        .padding(.horizontal, 6)
                        .frame(height: 26)
                        .overlay(alignment: .bottom) {
                            if on {
                                Rectangle().fill(Palette.accent).frame(height: 2)
                                    .padding(.horizontal, 4)
                                    .matchedGeometryEffect(id: "rule", in: ns)
                            }
                        }
                        .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .accessibilityLabel("\(m) minutes")
                .accessibilityAddTraits(on ? .isSelected : [])
            }
        }
    }
}

// MARK: - Plan sheet

/// "Planning the Climb" as one typed sheet of paper, like a printed itinerary or a letter:
/// a small tracked kicker and Fold, the heading "Itinerary", the plan read back as one
/// typed sentence, then the plan as typed lines on one label column (Task, Duration, Peak,
/// Set off, Season) and Begin at the foot. One family (Avenir Next, the app's text face),
/// paper #f8f1e4 with an offset shadow (no blur). Every choice is a typed word: the chosen
/// one in print ink on a 1 pt rule, the others in pencil grey. The accent is used twice:
/// the chosen duration's rule and Begin.
struct PlanSheet: View {
    /// The window is short (1100 x 720): a narrower sheet with tighter lines.
    var compact = false
    var fold: () -> Void
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @FocusState private var focus: Field?

    enum Field: Hashable { case task, fold }

    static let paper = Color(hex: 0xF8F1E4)
    static let print = Color(hex: 0x2B2F3A)
    static let pencil = Color(hex: 0x6A645C)
    /// The sheet's outer width, its side margin, the label column, one typed line's height
    /// and the gap between typed choices.
    private var width: CGFloat { compact ? 548 : 588 }
    private var margin: CGFloat { compact ? 32 : 40 }
    private var labelWidth: CGFloat { compact ? 82 : 90 }
    private var lineHeight: CGFloat { compact ? 27 : 30 }
    private var gap: CGFloat { compact ? 12 : 14 }

    var body: some View {
        let m = model.planMountain
        VStack(alignment: .leading, spacing: 0) {
            header
            Text(sentence(m))
                .font(Typo.body(14))
                .foregroundStyle(Self.pencil)
                .lineLimit(2)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.top, compact ? 2 : 4)
            rule.padding(.top, compact ? 12 : 16).padding(.bottom, compact ? 4 : 6)

            line("Task") { taskField }
            line("Duration") { durationWords }
            line("Peak") { peakLine(m) }
            if let m {
                line("Set off") { setOffWords(m) }
                if SeasonRule.applies(to: m) {
                    line("Season") { seasonWords(m) }
                }
            }

            rule.padding(.top, compact ? 6 : 8)
            footer.padding(.top, compact ? 10 : 12)
        }
        .padding(.horizontal, margin)
        .padding(.top, compact ? 22 : 28)
        .padding(.bottom, compact ? 18 : 22)
        .frame(width: width, alignment: .leading)
        .background(Rectangle().fill(Self.paper))
        // An offset paper shadow, no blur.
        .background(Rectangle().fill(Color.black.opacity(0.22)).offset(x: 7, y: 7))
        .environment(\.colorScheme, .light)
        // Opening the sheet puts the cursor on the task line (keyboard focus was on the folded
        // line's Plan, which is gone now), so Tab, Esc and Return keep working from the keyboard.
        .onAppear {
            guard !model.snapshotTicketOpen else { return }
            DispatchQueue.main.async { focus = .task }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Itinerary")
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: compact ? 0 : 2) {
            HStack(alignment: .firstTextBaseline) {
                Text("Planning the climb").kickerStyle(Self.pencil, size: 10)
                Spacer(minLength: 12)
                Button(action: fold) {
                    HStack(spacing: 5) {
                        Text("Fold").font(Typo.body(13, .medium))
                        Image(systemName: "chevron.down").font(.system(size: 9, weight: .bold))
                    }
                    .foregroundStyle(Self.pencil)
                    .padding(.vertical, 3)
                    .overlay(alignment: .bottom) {
                        Rectangle().fill(Self.print.opacity(focus == .fold ? 0.9 : 0)).frame(height: 1)
                    }
                    .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .focused($focus, equals: .fold)
                .help("Fold the plan (Esc)")
                .accessibilityLabel("Climb settings")
                .accessibilityHint("Hides the settings")
            }
            Text("Itinerary")
                .font(Typo.body(compact ? 25 : 28, .semibold))
                .foregroundStyle(Self.print)
                .accessibilityAddTraits(.isHeader)
        }
    }

    private var rule: some View {
        Rectangle().fill(Self.print.opacity(0.16)).frame(height: 1).accessibilityHidden(true)
    }

    private var footer: some View {
        HStack(alignment: .firstTextBaseline) {
            Text("Return to begin  ·  Esc to fold")
                .font(Typo.body(12))
                .foregroundStyle(Self.pencil)
                .accessibilityHidden(true)
            Spacer(minLength: 12)
            Button {
                model.openPermitForPlan()
            } label: {
                HStack(alignment: .firstTextBaseline, spacing: 7) {
                    Text("Begin the climb")
                        .font(Typo.body(16, .semibold))
                        .foregroundStyle(Self.print)
                    Image(systemName: "arrow.right").font(.system(size: 12, weight: .heavy))
                        .foregroundStyle(Palette.accent)
                }
                .padding(.bottom, 5)
                .overlay(alignment: .bottom) {
                    Rectangle().fill(Palette.accent).frame(height: 2)
                }
                .contentShape(Rectangle())
                .fixedSize()
            }
            .buttonStyle(PressableStyle())
            .keyboardShortcut(.defaultAction)
            .disabled(model.planMountain == nil)
            .help("Begin the climb (Return)")
            .accessibilityLabel("Begin the climb")
        }
    }

    /// One typed line: a pencil label on the sheet's label column, the value after it.
    private func line<C: View>(_ label: String, @ViewBuilder _ value: () -> C) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 0) {
            Text(label)
                .font(Typo.body(13))
                .foregroundStyle(Self.pencil)
                .frame(width: labelWidth, alignment: .leading)
                .accessibilityHidden(true)
            value()
            Spacer(minLength: 0)
        }
        // A fixed pitch: every value ends 4 pt under its text, so the rows' baselines fall on one
        // regular grid like typed lines.
        .frame(height: lineHeight, alignment: .bottomLeading)
    }

    /// A typed choice: the chosen word in print ink on a rule (the accent for the duration),
    /// the others in pencil grey. One weight for all, so choosing never shifts the line.
    private func word(_ s: String, on: Bool, accent: Bool = false, help: String, label: String,
                      action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(s)
                .font(Typo.body(14, .medium))
                .monospacedDigit()
                .foregroundStyle(on ? Self.print : Self.pencil)
                .padding(.bottom, 4)
                .overlay(alignment: .bottom) {
                    if on {
                        Rectangle().fill(accent ? Palette.accent : Self.print).frame(height: accent ? 2 : 1)
                    }
                }
                .contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
        .help(help)
        .accessibilityLabel(label)
        .accessibilityAddTraits(on ? .isSelected : [])
    }

    private var taskField: some View {
        @Bindable var model = model
        // While the field is not being edited, a long task reads as a typed line that ends in an
        // ellipsis (a plain field cuts it mid-word); the field itself takes every click and key.
        let showTyped = focus != .task && !model.task.isEmpty
        return TextField("", text: $model.task,
                         prompt: Text("Write the task you want to finish").font(Typo.body(15).italic())
                            .foregroundStyle(Self.pencil))
            .textFieldStyle(.plain)
            .font(Typo.body(15, .medium))
            .foregroundStyle(Self.print)
            .opacity(showTyped ? 0.001 : 1)
            .overlay(alignment: .leading) {
                if showTyped {
                    Text(model.task)
                        .font(Typo.body(15, .medium))
                        .foregroundStyle(Self.print)
                        .lineLimit(1)
                        .truncationMode(.tail)
                        .frame(maxWidth: .infinity, alignment: .leading)
                        .allowsHitTesting(false)
                        .accessibilityHidden(true)
                }
            }
            .focused($focus, equals: .task)
            .padding(.bottom, 4)
            .overlay(alignment: .bottom) {
                Rectangle().fill(Self.print.opacity(focus == .task ? 0.9 : 0.24)).frame(height: 1)
            }
            .accessibilityLabel("Today I'm working on")
    }

    private var durationWords: some View {
        HStack(alignment: .firstTextBaseline, spacing: gap) {
            ForEach(Durations.all, id: \.self) { (d: Int) in
                word("\(d)", on: d == model.plan.minutes, accent: true, help: "\(d) minutes", label: "\(d) minutes") {
                    withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { model.selectDuration(d) }
                }
            }
            Text("minutes").font(Typo.body(14)).foregroundStyle(Self.pencil).accessibilityHidden(true)
        }
    }

    private func peakLine(_ m: Mountain?) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 12) {
            Text(m?.name ?? "No peak for this time")
                .font(Typo.body(15, .medium))
                .foregroundStyle(Self.print)
                .lineLimit(1)
                .padding(.bottom, 4)
            // The pager's 26 pt buttons must not set the line's height.
            PeakStepper(onPaper: true, cream: false)
                .frame(height: 18)
                .alignmentGuide(.firstTextBaseline) { d in d[VerticalAlignment.center] + 4 }
        }
    }

    private func setLook(_ edit: (inout SceneLook) -> Void) {
        var l = model.look
        edit(&l)
        withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { model.look = l }
    }

    private func setOffWords(_ m: Mountain) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: gap) {
            ForEach(TimeOfDay.allCases, id: \.self) { (t: TimeOfDay) in
                word(t.label, on: model.look.timeOfDay == t, help: setOffHelp(m, t), label: t.label) {
                    setLook { $0.timeOfDay = t }
                }
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Set off")
    }

    private func seasonWords(_ m: Mountain) -> some View {
        let usual: Season = SeasonRule.typical(for: m)
        let shown: Season = model.look.shownSeason(for: m)
        return HStack(alignment: .firstTextBaseline, spacing: gap) {
            ForEach(Season.allCases, id: \.self) { (s: Season) in
                let help: String = s == usual ? "\(s.lookLabel), the season of the real climb" : s.lookLabel
                word(s.lookLabel, on: shown == s, help: help, label: s.lookLabel) {
                    setLook { $0.season = s == usual ? nil : s }
                }
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Season")
    }

    private func setOffHelp(_ m: Mountain, _ t: TimeOfDay) -> String {
        if let h = t.setOffHour(for: m) { return "Set off at \(SummitFormat.clock(h)) (\(t.label.lowercased()))" }
        return "The route's real timing: set off at \(SummitFormat.clock(m.trail.hour(at: 0)))"
    }

    /// The plan read back as one typed sentence under the heading.
    private func sentence(_ m: Mountain?) -> String {
        guard let m else { return "Choose a time to see its peaks." }
        let f = PeakFacts(mountain: m, look: model.look)
        let place = m.custom ? m.name : "\(m.name), \(m.country)"
        var s = "\(model.plan.minutes) minutes on \(place), setting off at \(f.setOff)"
        if SeasonRule.applies(to: m) { s += " in \(model.look.shownSeason(for: m).lookLabel.lowercased())" }
        return s + "."
    }
}
