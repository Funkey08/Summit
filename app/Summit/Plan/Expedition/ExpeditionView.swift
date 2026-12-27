import SummitCore
import SwiftUI

/// Expedition as a travel poster: the scene fills the window, the peak's name is
/// the poster title (upper left, clear of the summit, which sits right of centre),
/// and the whole plan folds into one ticket strip along the bottom edge. The
/// ticket shows one line (duration stub, peak, set-off, task, Begin) and opens
/// on click or keyboard focus to show every setting.
struct ExpeditionView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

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
                // The ticket keeps the poster's left margin; narrow windows tighten it.
                let inset = geo.size.width > 1100 ? Layout.margin : Layout.ticketInset
                PlanTicket()
                    .padding(.horizontal, inset)
                    .padding(.bottom, Layout.ticketInset)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
    }

    enum Layout {
        /// The poster's outer margin (title, kicker).
        static let margin: CGFloat = 44
        /// The ticket's distance from the window edges.
        static let ticketInset: CGFloat = 20
    }
}

// MARK: - Poster title

/// The peak's name as a travel-poster title: a heavy condensed face in paper cream
/// with a flat ink offset (no blur), a small tracked kicker above (country, altitude)
/// and quiet previous/next arrows under it.
struct PosterTitle: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.sceneLibraries) private var libs
    var maxWidth: CGFloat
    /// The window (the scene's frame), to sample the scene behind the title.
    var window: CGSize = .zero

    static let cream = Color(hex: 0xF8F1E4)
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
        guard let f = NSFont(name: "AvenirNextCondensed-Heavy", size: size) else { return (min(maxWidth, size * 5), size) }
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
        let line = "title \(m.id) \(Int(window.width))x\(Int(window.height)) x=\(Int(p.x)) size=\(Int(p.size)) drop=\(Int(p.drop)) ink=\(p.day ? "ink" : "cream") pill=\(p.pillTrailing ? "right" : "left")"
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
        let kw = kickerWidth(kicker)
        let summit = BackdropTone.summit(mountain: m, library: libs.library, look: model.look, size: window, focusX: 0.66)
        let moon = BackdropTone.moon(mountain: m, library: libs.library, look: model.look, size: window, focusX: 0.66)
        let sun = BackdropTone.sun(mountain: m, library: libs.library, look: model.look, size: window, focusX: 0.66)
        func inkBox(_ x: CGFloat, _ size: CGFloat, _ w: CGFloat) -> CGRect {
            let f = NSFont(name: "AvenirNextCondensed-Heavy", size: size)
            let asc = f?.ascender ?? size * 0.98, cap = f?.capHeight ?? size * 0.7
            let baseline = top + 24 + asc
            return CGRect(x: x, y: baseline - cap, width: w, height: cap)
        }
        /// The previous/next pill under the title (about 110 x 32 pt).
        func stepperBox(_ x: CGFloat, _ size: CGFloat) -> CGRect {
            let f = NSFont(name: "AvenirNextCondensed-Heavy", size: size)
            let lineH = (f.map { $0.ascender - $0.descender + $0.leading } ?? size * 1.37)
            return CGRect(x: x, y: top + 24 + lineH + 10, width: 112, height: 32)
        }
        var fallback: Placement?
        for step in Self.sizes {
            let (tw, size) = titleMetrics(m, size: step)
            let w = max(tw, kw)
            for x in stride(from: margin, through: margin + 160, by: 8) {
                let box = inkBox(x, size, tw)
                if let s = summit, x + w + 48 > s.x, box.maxY + 48 > s.y { break }
                if let moon, moon.insetBy(dx: -6, dy: -6).intersects(CGRect(x: x, y: top, width: w, height: box.maxY - top)) {
                    continue
                }
                if let sun, sun.insetBy(dx: -6, dy: -6).intersects(CGRect(x: x, y: top, width: w, height: box.maxY - top)) {
                    continue
                }
                guard let land = BackdropTone.landTop(mountain: m, library: libs.library, look: model.look, size: window,
                                                      focusX: 0.66, from: x - 16, to: x + w + 8) else {
                    // No scenery drawn (placeholder): the plain grid position.
                    return Placement(x: margin, size: Self.sizes[0], drop: drop, day: inkOnBackdrop(m, rect: box))
                }
                let day = inkOnBackdrop(m, rect: box)
                if fallback == nil { fallback = Placement(x: margin, size: Self.sizes.last!, drop: drop, day: day) }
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
                return Placement(x: x, size: size, drop: drop, day: day, width: tw, pillTrailing: trailing)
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
                Text(kicker(m, facts))
                    .font(Typo.body(12, .semibold))
                    .textCase(.uppercase)
                    .tracking(2.4)
                    .foregroundStyle(fill)
                    .lineLimit(1)
                    .contentTransition(.opacity)

                Text(m.name)
                    .font(.custom("Avenir Next Condensed", size: place.size).weight(.heavy))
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
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let i = peaks.firstIndex { $0.id == model.plan.peakID } ?? 0
        let ink = onPaper || day
        HStack(spacing: 0) {
            arrow("chevron.left", label: "Previous peak", ink: ink) { step(-1, peaks, i) }
            // The count opens every peak of the chosen time (a printed menu, no chip row).
            Menu {
                ForEach(peaks) { e in
                    Button {
                        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(e.id) }
                    } label: {
                        if e.id == model.plan.peakID { Label(e.name, systemImage: "checkmark") } else { Text(e.name) }
                    }
                }
            } label: {
                Text("\(i + 1) / \(max(peaks.count, 1))")
                    .font(Typo.body(12, .semibold))
                    .monospacedDigit()
                    .foregroundStyle(ink ? PosterTitle.printInk : .white.opacity(0.92))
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
                .foregroundStyle(ink ? PosterTitle.printInk : .white)
                .frame(width: 26, height: 26)
                .contentShape(Capsule())
        }
        .buttonStyle(PressableStyle())
        .help(label)
        .accessibilityLabel(label)
    }
}

// MARK: - Ticket

/// The plan as a rail ticket along the bottom edge. Collapsed: one line (duration
/// stub, peak, set-off, task, Begin). Open: the task field, the six durations, the
/// set-off time and season, and every peak of the chosen time, above that line.
struct PlanTicket: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var open = false
    /// The width the ticket may take (its container's): narrow windows drop the duration units.
    @State private var room: CGFloat = 0
    @FocusState private var focus: Field?

    enum Field: Hashable { case toggle, task }

    static let stubWidth: CGFloat = 84
    static let lineHeight: CGFloat = 54
    static let radius: CGFloat = 9
    /// The open ticket's label column (TASK, FOR, PEAK) and second label column (SEASON, SET OFF).
    static let labelWidth: CGFloat = 58
    /// The open ticket's widest extent: it hugs the settings instead of spanning the window.
    static let openMaxWidth: CGFloat = 1040
    /// The task's ruled line in the open ticket.
    static let taskWidth: CGFloat = 330

    var body: some View {
        HStack(alignment: .center, spacing: 0) {
            stub
                .frame(width: Self.stubWidth)
                .frame(maxHeight: .infinity)
            TicketPerforation()
                .stroke(Palette.ink.opacity(0.3), style: StrokeStyle(lineWidth: 1.2, dash: [3, 4]))
                .frame(width: 1.2)
                .padding(.vertical, 10)
                .accessibilityHidden(true)
            if open {
                settings
                    .padding(.leading, 20)
                    .padding(.trailing, 10)
                    .padding(.vertical, 8)
                    .frame(maxWidth: .infinity, alignment: .leading)
                    .transition(reduceMotion ? .opacity : .opacity.combined(with: .offset(y: 8)))
            } else {
                foldedLine
                    .transition(.opacity)
            }
        }
        // Folded and open, the ticket hugs its content from the stub (open: about 720 pt, not
        // the window's width).
        .fixedSize(horizontal: true, vertical: true)
        .background {
            // Folded: a paper stub with a flat offset shadow. Open: a lighter, slightly
            // see-through paper strip with no shadow, so it reads as print on the poster's
            // margin rather than a card over the foreground.
            if !open {
                TicketShape(radius: Self.radius, notchX: Self.stubWidth, notch: 6)
                    .fill(Palette.shadow)
                    .offset(x: 0, y: 3)
            }
            TicketShape(radius: Self.radius, notchX: Self.stubWidth, notch: 6)
                .fill(Palette.paper.opacity(open ? 0.9 : 1))
        }
        .background {
            // The container's width, for the narrow-window layout.
            Color.clear.frame(maxWidth: .infinity)
                .onGeometryChange(for: CGFloat.self) { $0.size.width } action: { room = $0 }
        }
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

    // The stub: the duration, like a fare.
    private var stub: some View {
        VStack(spacing: -3) {
            Text("\(model.plan.minutes)")
                .font(.custom("Avenir Next Condensed", size: open ? 44 : 30).weight(.heavy))
                .monospacedDigit()
                .foregroundStyle(Palette.accent)
                .contentTransition(.numericText())
            Text("minutes")
                .kickerStyle(Palette.muted, size: 9)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(model.plan.minutes) minutes")
    }

    // Folded: a small stub (the peak pager and the task; the peak is the poster title and the
    // set-off time is on its caption line), Plan, Begin.
    private var foldedLine: some View {
        let m = model.planMountain
        let facts = m.map { PeakFacts(mountain: $0, look: model.look) }
        return HStack(spacing: 0) {
            PeakStepper(onPaper: true)
                .padding(.leading, 12)
            Button {
                setOpen(true)
            } label: {
                HStack(spacing: 22) {
                    TicketField(caption: "Task", value: model.task.isEmpty ? "Not written yet" : model.task,
                                muted: model.task.isEmpty)
                        .frame(maxWidth: 230, alignment: .leading)
                    toggleLabel
                }
                .padding(.leading, 14)
                .padding(.trailing, 12)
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
                .padding(.trailing, 8)
        }
    }

    private var toggleLabel: some View {
        HStack(spacing: 6) {
            Text(open ? "Fold" : "Plan")
                .font(Typo.body(12.5, .semibold))
            Image(systemName: "chevron.up")
                .font(.system(size: 10, weight: .bold))
                .rotationEffect(.degrees(open ? 180 : 0))
        }
        .foregroundStyle(Palette.ink)
        .padding(.horizontal, 12)
        .frame(height: 30)
        .background(Capsule().strokeBorder(Palette.ink.opacity(focus == .toggle ? 0.7 : 0.22), lineWidth: 1.2))
        .fixedSize()
    }

    private var beginButton: some View {
        Button {
            model.openPermitForPlan()
        } label: {
            HStack(spacing: 8) {
                Text("Begin")
                Image(systemName: "arrow.right").font(.system(size: 12, weight: .bold))
            }
            .padding(.horizontal, 6)
        }
        .buttonStyle(FilledButtonStyle(height: 38))
        .frame(width: 118)
        .keyboardShortcut(.defaultAction)
        .disabled(model.planMountain == nil)
        .accessibilityLabel("Begin the climb")
    }

    // Open: Fold above, Begin below, on the ticket's right end.
    private var actions: some View {
        VStack(alignment: .trailing, spacing: 0) {
            Button {
                setOpen(false)
            } label: {
                toggleLabel.contentShape(Capsule())
            }
            .buttonStyle(PressableStyle())
            .focused($focus, equals: .toggle)
            .accessibilityLabel("Climb settings")
            .accessibilityHint("Hides the settings")
            .help("Fold the ticket")
            Spacer(minLength: 8)
            beginButton
        }
        .frame(width: 118, alignment: .trailing)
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

    private var peakChips: some View {
        ForEach(model.peaks(for: model.plan.minutes)) { e in
            TicketPeakChip(name: e.name, countryCode: e.countryCode, selected: e.id == model.plan.peakID) {
                withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(e.id) }
            }
            .transition(.opacity.combined(with: .scale(scale: 0.92)))
        }
    }

    private func label(_ s: String) -> some View {
        Text(s).kickerStyle(Palette.muted, size: 9.5)
            .frame(width: Self.labelWidth, alignment: .leading)
    }

    // Everything the plan holds in three printed rows on one label column: TASK (a ruled line)
    // with Fold; FOR (printed numbers) and SEASON; SET OFF, the peak pager and Begin.
    private var settings: some View {
        @Bindable var model = model
        let m = model.planMountain
        return VStack(alignment: .leading, spacing: 6) {
            HStack(alignment: .center, spacing: 12) {
                label("Task")
                TextField("", text: $model.task,
                          prompt: Text("Write the task you want to finish").foregroundStyle(Palette.muted.opacity(0.7)))
                    .textFieldStyle(.plain)
                    .font(Typo.body(15, .medium))
                    .foregroundStyle(Palette.ink)
                    .focused($focus, equals: .task)
                    .padding(.vertical, 3)
                    .overlay(alignment: .bottom) {
                        Rectangle()
                            .fill(focus == .task ? Palette.accent : Palette.rule)
                            .frame(height: focus == .task ? 2 : 1)
                            .animation(Motion.quick, value: focus == .task)
                    }
                    .frame(width: Self.taskWidth)
                    .accessibilityLabel("Today I'm working on")
                Spacer(minLength: 12)
                Button {
                    setOpen(false)
                } label: {
                    toggleLabel.contentShape(Capsule())
                }
                .buttonStyle(PressableStyle())
                .focused($focus, equals: .toggle)
                .accessibilityLabel("Climb settings")
                .accessibilityHint("Hides the settings")
                .help("Fold the ticket")
            }
            HStack(alignment: .center, spacing: 12) {
                label("For")
                PrintedDurations(options: Durations.all, selection: Binding(
                    get: { model.plan.minutes },
                    set: { model.selectDuration($0) }
                ))
                if let m, SeasonRule.applies(to: m) {
                    label("Season")
                        .padding(.leading, 14)
                    LookControls(mountain: m, look: $model.look, only: .season, printed: true)
                }
            }
            HStack(alignment: .center, spacing: 12) {
                label("Set off")
                if let m {
                    LookControls(mountain: m, look: $model.look, only: .setOff, printed: true)
                }
                Spacer(minLength: 14)
                PeakStepper(onPaper: true)
                beginButton
            }
        }
    }
}

/// The six durations printed as numbers on the ticket (no box): the chosen one in ink
/// with an accent rule under it, the others muted.
struct PrintedDurations: View {
    var options: [Int]
    @Binding var selection: Int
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
                        .foregroundStyle(on ? Palette.ink : Palette.muted)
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

/// A peak on the open ticket: flag and name, ink when chosen.
struct TicketPeakChip: View {
    var name: String
    var countryCode: String?
    var selected: Bool
    var action: () -> Void

    var body: some View {
        Button(action: action) {
            HStack(spacing: 6) {
                // No flag: at chip size a flag's emblem (Morocco's green star) vanishes and the
                // flag reads as a plain colour swatch; the poster's kicker names the country.
                Text(name)
                    .font(Typo.body(12, selected ? .semibold : .medium))
                    .lineLimit(1)
                    .fixedSize()
            }
            .foregroundStyle(selected ? .white : Palette.ink)
            .padding(.horizontal, 10)
            .frame(height: 26)
            .background(Capsule().fill(selected ? Palette.ink : Palette.ink.opacity(0.06)))
            .contentShape(Capsule())
        }
        .buttonStyle(PressableStyle())
        .animation(Motion.quick, value: selected)
        .accessibilityLabel(name)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}

/// One boarding-pass field: a tiny caption over its value.
struct TicketField: View {
    var caption: String
    var value: String
    var muted = false

    var body: some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(caption).kickerStyle(Palette.muted, size: 9)
            Text(value)
                .font(Typo.body(14, .semibold))
                .foregroundStyle(muted ? Palette.muted.opacity(0.8) : Palette.ink)
                .lineLimit(1)
                .truncationMode(.tail)
                .contentTransition(.opacity)
        }
    }
}

/// A vertical line for the stub's tear-off perforation.
nonisolated struct TicketPerforation: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        p.move(to: CGPoint(x: r.midX, y: r.minY))
        p.addLine(to: CGPoint(x: r.midX, y: r.maxY))
        return p
    }
}

/// A rounded ticket with two half-round notches at the perforation (top and bottom edge).
nonisolated struct TicketShape: InsettableShape {
    var radius: CGFloat
    var notchX: CGFloat
    var notch: CGFloat
    var insetAmount: CGFloat = 0

    func path(in rect: CGRect) -> Path {
        let r = rect.insetBy(dx: insetAmount, dy: insetAmount)
        let p = Path(roundedRect: r, cornerRadius: radius, style: .continuous)
        let x = r.minX + notchX
        var holes = Path()
        holes.addEllipse(in: CGRect(x: x - notch, y: r.minY - notch, width: notch * 2, height: notch * 2))
        holes.addEllipse(in: CGRect(x: x - notch, y: r.maxY - notch, width: notch * 2, height: notch * 2))
        return p.subtracting(holes)
    }

    func inset(by amount: CGFloat) -> TicketShape {
        var s = self
        s.insetAmount += amount
        return s
    }
}
