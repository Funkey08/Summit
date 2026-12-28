import SummitCore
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
    /// The poster title's left edge in window points (published by PosterTitle).
    @State private var titleX: CGFloat?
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
            .onPreferenceChange(PosterTitleXKey.self) { value in
                MainActor.assumeIsolated { if titleX != value { titleX = value } }
            }

            GeometryReader { geo in
                // The plan prints straight on the art, on the title's left margin at every size.
                let darkInk = ticketInk(geo.size)
                ZStack(alignment: .bottomLeading) {
                    // A soft wash rising from the bottom edge (no edge, no box) so the small type
                    // holds on busy foregrounds: cream under dark ink, dusk under cream ink.
                    LinearGradient(colors: [(darkInk ? PosterTitle.cream : PosterTitle.printInk).opacity(0),
                                            (darkInk ? PosterTitle.cream : PosterTitle.printInk).opacity(darkInk ? 0.2 : 0.34)],
                                   startPoint: .top, endPoint: .bottom)
                        .frame(height: ticketOpen ? 190 : 110)
                        .frame(maxWidth: .infinity)
                        // The open plan is a sheet of paper: no wash under it.
                        .opacity(ticketOpen ? 0 : 1)
                        .allowsHitTesting(false)
                        .accessibilityHidden(true)
                    // The open sheet lines up with the poster title's left edge (the title may
                    // slide right of the margin to clear land; the sheet follows up to 120 pt,
                    // past that it keeps the poster margin).
                    let slide = max(0, (titleX ?? Layout.margin) - Layout.margin)
                    PlanTicket(darkInk: darkInk, open: $ticketOpen,
                               indent: slide <= 120 ? slide : 0,
                               compact: geo.size.height < 780)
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
            .preference(key: PosterTitleXKey.self, value: place.x)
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
    /// The open sheet's extra left inset (to the poster title's x).
    var indent: CGFloat = 0
    /// The window's minimum size: a smaller sentence and margins.
    var compact: Bool = false
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @FocusState private var focus: Field?
    @FocusState private var beginFocused: Bool
    /// The word of the open sentence whose slip of choices is showing.
    @State private var word: PlanWord?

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
                settings
                    .transition(reduceMotion ? .opacity : .opacity.combined(with: .offset(y: 8)))
            } else {
                foldedLine
                    .transition(.opacity)
            }
        }
        .fixedSize(horizontal: true, vertical: true)
        .onChange(of: focus) { _, f in
            if f != nil, !open { setOpen(true) }
        }
        .onExitCommand {
            // Esc closes the open slip first, then folds the page.
            if word != nil {
                withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { word = nil }
            } else if open { setOpen(false); focus = nil }
        }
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

    /// Begin on the open page: a small printed button (print ink block, paper type, the
    /// accent arrow), the page's one firm action and the keyboard default.
    private func beginButton(onPaper: Bool) -> some View {
        Button {
            model.openPermitForPlan()
        } label: {
            HStack(spacing: 8) {
                Text("Begin")
                    .font(Typo.body(compact ? 14 : 15, .bold))
                    .foregroundStyle(PlanSentenceSheet.paper)
                Image(systemName: "arrow.right").font(.system(size: compact ? 11 : 12, weight: .heavy))
                    .foregroundStyle(Palette.accent)
            }
            .padding(.horizontal, 16)
            .frame(height: compact ? 32 : 34)
            .background(RoundedRectangle(cornerRadius: 3, style: .circular).fill(PlanSentenceSheet.ink))
            .overlay {
                // Keyboard focus: an accent keyline round the block.
                RoundedRectangle(cornerRadius: 5, style: .circular)
                    .strokeBorder(Palette.accent, lineWidth: 2)
                    .padding(-4)
                    .opacity(beginFocused || model.snapshotFocus == "begin" ? 1 : 0)
            }
            .contentShape(Rectangle())
            .fixedSize()
        }
        .buttonStyle(PressableStyle())
        .focusEffectDisabled()
        .focused($beginFocused)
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

    private func label(_ s: String) -> some View {
        Text(s).kickerStyle(dim, size: 9.5)
            .frame(width: Self.labelWidth, alignment: .leading)
    }

    // Open: one sheet of paper laid on the poster's foot, holding the plan as ONE written
    // sentence. No fields, no labels: the sentence's words are the controls (the task, the
    // minutes, the peak, the set-off time, the season); clicking one opens a small slip of
    // choices under the sentence. Begin and Fold close the page.
    private var settings: some View {
        PlanSentenceSheet(word: $word, focus: $focus, fold: { setOpen(false) }, begin: AnyView(beginButton(onPaper: true)),
                          compact: compact, night: !darkInk)
            .padding(.leading, indent)
            // Lifted off the window's foot so the bottom margin answers the left one.
            .padding(.bottom, compact ? 12 : 22)
            .onAppear {
                if model.snapshotTicketOpen, let w = model.snapshotExpeditionMenu { word = PlanWord(rawValue: w) }
            }
    }
}

extension AppModel {
    /// Snapshot runs only: the plan sheet's control drawn in its keyboard-focus state
    /// ("focus-peak", "focus-begin" in snapshotExpeditionMenu; nil otherwise).
    var snapshotFocus: String? {
        guard snapshotTicketOpen, let w = snapshotExpeditionMenu, w.hasPrefix("focus-") else { return nil }
        return String(w.dropFirst(6))
    }
}

/// The words of the plan sentence that open a slip of choices.
enum PlanWord: String { case length, peak, time, season }

/// The plan as a sheet of paper with one written sentence on it ("Finish the problem set -
/// 45 minutes on Mt. Fuji, setting off on the real schedule, in summer."). Clean paper, print
/// ink, one accent; an offset shadow with no blur.
struct PlanSentenceSheet: View {
    @Binding var word: PlanWord?
    var focus: FocusState<PlanTicket.Field?>.Binding
    var fold: () -> Void
    var begin: AnyView
    var compact: Bool = false
    /// A night poster behind: the paper is a step dimmer.
    var night: Bool = false
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @FocusState private var focusedWord: PlanWord?

    static var paper: Color { PosterTitle.cream }
    /// The night sheet (#ECE3D2): pencil 4.6:1, deep pencil 6.9:1, ink 10.5:1 on it.
    static let nightPaper = Color(hex: 0xECE3D2)
    static var ink: Color { PosterTitle.printInk }
    /// Pencil grey for the quiet words (5.3:1 on the paper).
    static let pencil = Color(hex: 0x6A645C)
    /// A deeper pencil for the small header and Fold (7.8:1 on the paper).
    static let deepPencil = Color(hex: 0x4F4A44)
    static let minWidth: CGFloat = 400
    static let maxWidth: CGFloat = 540
    /// The room after a word for its caret.
    static let caretRoom: CGFloat = 15

    private var inset: CGFloat { compact ? 28 : 34 }
    private var sentenceSize: CGFloat { compact ? 18.5 : 21 }
    private var lineGap: CGFloat { compact ? 7 : 9 }

    /// The sheet hugs its sentence: the widest measured line plus the margins, held
    /// between a minimum (the slips and the Fold/Begin row) and a maximum.
    private func sheetWidth(_ lines: [[(String, Bool)]], extra: [CGFloat]) -> CGFloat {
        let widths = zip(lines, extra).map { line, e in line.reduce(CGFloat(0)) { $0 + measure($1.0, bold: $1.1) } + e }
        let text = widths.max() ?? 0
        return min(Self.maxWidth, max(Self.minWidth, (text + inset * 2 + 12).rounded(.up)))
    }

    private func measure(_ s: String, bold: Bool) -> CGFloat {
        guard let f = NSFont(name: bold ? "AvenirNext-DemiBold" : "AvenirNext-Regular", size: sentenceSize) else {
            return CGFloat(s.count) * sentenceSize * 0.52
        }
        return (s as NSString).size(withAttributes: [.font: f]).width
    }

    var body: some View {
        @Bindable var model = model
        let m = model.planMountain
        let facts = m.map { PeakFacts(mountain: $0, look: model.look) }
        let (prep, when) = setOffWords(facts)
        let season = m.flatMap { SeasonRule.applies(to: $0) ? model.look.shownSeason(for: $0).lookLabel.lowercased() : nil }
        let minutes = "\(model.plan.minutes) minutes"
        let name = m?.name ?? "a peak"
        let line2: [(String, Bool)] = [("for ", false), (minutes, true), (" on ", false), (name, true), (",", false)]
        let line3: [(String, Bool)] = [("setting off " + prep, false), (when, true)]
            + (season.map { [(", in ", false), ($0, true)] } ?? []) + [(".", false)]
        let width = sheetWidth([[(model.task.isEmpty ? Self.prompt : model.task, true)], line2, line3],
                               extra: [4, Self.caretRoom * 2, Self.caretRoom * (season == nil ? 1 : 2)])
        let textWidth = width - inset * 2
        VStack(alignment: .leading, spacing: 0) {
            Text(kicker(m))
                .font(Typo.body(10.5, .semibold))
                .textCase(.uppercase)
                .tracking(1.3)
                .foregroundStyle(Self.deepPencil)
                .padding(.bottom, compact ? 11 : 14)
                .accessibilityHidden(true)
            // Line 1: the task, written on the page (a plain line, no box). The sentence runs
            // on to line 2 ("for 45 minutes on ..."), so no line ends in a lone dash.
            TextField("", text: $model.task,
                      prompt: Text(Self.prompt).foregroundStyle(Self.pencil))
                .textFieldStyle(.plain)
                .font(Typo.body(sentenceSize, .semibold))
                .foregroundStyle(Self.ink)
                .focused(focus, equals: .task)
                .frame(width: min(taskWidth(model.task), textWidth), alignment: .leading)
                .overlay(alignment: .bottom) {
                    // Writing: a quiet accent line under the words being typed. Blank: a fine
                    // pencil rule, so the empty task reads as a place to write.
                    let writing = focus.wrappedValue == .task
                    Rectangle().fill(writing ? Palette.accent : Self.pencil)
                        .frame(height: writing ? 2 : 1.5)
                        .offset(y: 3)
                        .opacity(writing || model.task.isEmpty ? 1 : 0)
                }
                .accessibilityLabel("Today I'm working on")
                .padding(.bottom, lineGap)
            // Line 2: "for 45 minutes on Mt. Fuji,"
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                plain("for ")
                wordButton(.length, minutes, label: "Length", value: minutes)
                plain(" on ")
                wordButton(.peak, name, label: "Peak", value: m?.name ?? "none")
                plain(",")
            }
            .padding(.bottom, lineGap)
            // Line 3: "setting off on the real schedule, in summer." (only the value words ruled)
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                plain("setting off " + prep)
                wordButton(.time, when, label: "Set off", value: prep + when)
                if let season {
                    plain(", in ")
                    wordButton(.season, season, label: "Season", value: season)
                }
                plain(".")
            }
            if let word, let m {
                slip(word, m, textWidth: textWidth)
                    .padding(.top, compact ? 14 : 18)
                    .transition(reduceMotion ? .opacity : .opacity.combined(with: .offset(y: -6)))
            }
            HStack(alignment: .center) {
                Button(action: fold) {
                    HStack(spacing: 5) {
                        Text("Fold").font(Typo.body(12.5, .semibold))
                        Image(systemName: "chevron.down").font(.system(size: 9, weight: .bold))
                    }
                    .foregroundStyle(Self.deepPencil)
                    .padding(.vertical, 4)
                    .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .focused(focus, equals: .toggle)
                .accessibilityLabel("Climb settings")
                .accessibilityHint("Hides the settings")
                .help("Fold the page (Esc)")
                Spacer(minLength: 12)
                begin
            }
            .padding(.top, compact ? 16 : 20)
        }
        .padding(.horizontal, inset)
        .padding(.top, compact ? 22 : 26)
        .padding(.bottom, compact ? 18 : 22)
        .frame(width: width, alignment: .leading)
        .background {
            // The sheet: flat paper with an offset print shadow (no blur).
            ZStack {
                Rectangle().fill(Color.black.opacity(night ? 0.42 : 0.24)).offset(x: 6, y: 6)
                // By night the sheet is a step dimmer (paper in lamplight), so it doesn't glare
                // as the brightest thing on a dark poster; every ink keeps >= 4.5:1 on it.
                Rectangle().fill(night ? Self.nightPaper : Self.paper)
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.quick), value: word)
        // A choice made on the minutes, set-off or season slip is written into the sentence and
        // the slip folds away (after a beat, so the choice is seen); the peak slip stays for
        // leafing through peaks.
        .onChange(of: model.plan.minutes) { _, _ in closeSlip(after: .length) }
        .onChange(of: model.look) { _, _ in
            if word == .time { closeSlip(after: .time) } else { closeSlip(after: .season) }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Plan of the climb")
    }

    private func closeSlip(after w: PlanWord) {
        guard word == w else { return }
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(reduceMotion ? 0 : 320))
            if word == w { withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { word = nil } }
        }
    }

    private func kicker(_ m: Mountain?) -> String {
        // The page's date line, like a note's header.
        let f = DateFormatter()
        f.locale = Locale(identifier: "en_GB")
        f.dateFormat = "EEEE d MMMM"
        return "The plan  ·  \(f.string(from: Date()))"
    }

    static let prompt = "Write the task you want to finish"

    /// The task's printed width (Avenir Next Demi Bold at the sentence size), at least the
    /// prompt's width when empty.
    private func taskWidth(_ task: String) -> CGFloat {
        let s = task.isEmpty ? Self.prompt : task
        return max(measure(s, bold: true) + 4, 60)
    }

    /// The set-off words, split into the plain preposition and the ruled value
    /// ("on the " + "real schedule", "in the " + "morning", "at " + "night"). The clock time
    /// stays on the poster's caption.
    private func setOffWords(_ f: PeakFacts?) -> (String, String) {
        switch model.look.timeOfDay {
        case .real: ("on the ", "real schedule")
        case .dawn: ("at ", "dawn")
        case .morning: ("in the ", "morning")
        case .afternoon: ("in the ", "afternoon")
        case .evening: ("in the ", "evening")
        case .night: ("at ", "night")
        }
    }

    private func plain(_ s: String) -> some View {
        Text(s)
            .font(Typo.body(sentenceSize, .regular))
            .foregroundStyle(Self.ink)
            .fixedSize()
            .accessibilityHidden(true)
    }

    /// A word of the sentence that is also a control: set in print ink with a dashed pencil
    /// rule under the value word only (one weight, offset and colour for every word) and a
    /// small caret after it, so every changeable word looks changeable. The open word's rule
    /// turns solid accent; keyboard focus turns it solid ink.
    private func wordButton(_ w: PlanWord, _ text: String, label: String, value: String) -> some View {
        let on = word == w
        let focused = focusedWord == w || model.snapshotFocus == w.rawValue
        return Button {
            withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { word = on ? nil : w }
        } label: {
            Text(text)
                .font(Typo.body(sentenceSize, .semibold))
                .foregroundStyle(Self.ink)
                .lineLimit(1)
                .fixedSize()
                .padding(.bottom, 3)
                .overlay(alignment: .bottom) {
                    if on || focused {
                        Rectangle().fill(on ? Palette.accent : Self.ink).frame(height: 2)
                    } else {
                        DashedRule().stroke(Self.pencil, style: StrokeStyle(lineWidth: 1.5, dash: [3, 2.5]))
                            .frame(height: 1.5)
                    }
                }
                .padding(.trailing, Self.caretRoom)
                .overlay(alignment: .trailing) {
                    Image(systemName: "chevron.down")
                        .font(.system(size: compact ? 8.5 : 9, weight: .heavy))
                        .foregroundStyle(on ? Palette.accent : Self.pencil)
                        .rotationEffect(.degrees(on ? 180 : 0))
                        .offset(y: 1)
                        .padding(.trailing, 3)
                        .accessibilityHidden(true)
                }
                .contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
        .focusEffectDisabled()
        .focused($focusedWord, equals: w)
        .help("Change the \(label.lowercased())")
        .accessibilityLabel(label)
        .accessibilityValue(value)
        .accessibilityHint(on ? "Hides the choices" : "Shows the choices")
    }

    /// The slip of choices for the open word: a hairline, a pencil caption, then the choices
    /// printed in ink (the chosen one ruled in accent).
    @ViewBuilder
    private func slip(_ w: PlanWord, _ m: Mountain, textWidth: CGFloat) -> some View {
        @Bindable var model = model
        VStack(alignment: .leading, spacing: 10) {
            Rectangle().fill(Self.pencil.opacity(0.28)).frame(width: textWidth, height: 1)
            HStack(alignment: .center, spacing: 14) {
                Text(slipCaption(w)).kickerStyle(Self.pencil, size: 9.5)
                    .frame(width: 66, alignment: .leading)
                switch w {
                case .length:
                    PrintedDurations(options: Durations.all, selection: Binding(
                        get: { model.plan.minutes },
                        set: { model.selectDuration($0) }
                    ), ink: Self.ink, muted: Self.pencil)
                case .peak:
                    PeakStepper(onPaper: true, cream: false)
                    Text("peaks of \(model.plan.minutes) minutes").font(Typo.body(12.5, .medium))
                        .foregroundStyle(Self.pencil)
                case .time:
                    LookControls(mountain: m, look: $model.look, only: .setOff, printed: true,
                                 printedInk: Self.ink, printedMuted: Self.pencil)
                case .season:
                    LookControls(mountain: m, look: $model.look, only: .season, printed: true,
                                 printedInk: Self.ink, printedMuted: Self.pencil)
                }
            }
        }
    }

    private func slipCaption(_ w: PlanWord) -> String {
        switch w {
        case .length: "Minutes"
        case .peak: "Peak"
        case .time: "Set off"
        case .season: "Season"
        }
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

/// A horizontal rule along the middle of its frame (stroked dashed under the plan's words).
nonisolated struct DashedRule: Shape {
    func path(in rect: CGRect) -> Path {
        var p = Path()
        p.move(to: CGPoint(x: rect.minX, y: rect.midY))
        p.addLine(to: CGPoint(x: rect.maxX, y: rect.midY))
        return p
    }
}

/// The poster title's left edge in window points (the open plan sheet lines up with it).
struct PosterTitleXKey: PreferenceKey {
    static let defaultValue: CGFloat? = nil
    static func reduce(value: inout CGFloat?, nextValue: () -> CGFloat?) { value = nextValue() ?? value }
}
