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
            // A flat band of shade under the ticket keeps its edge crisp on bright foregrounds.
            LinearGradient(colors: [.clear, .black.opacity(0.18)], startPoint: .top, endPoint: .bottom)
                .frame(height: 120)
                .frame(maxHeight: .infinity, alignment: .bottom)
                .allowsHitTesting(false)

            GeometryReader { geo in
                PosterTitle(maxWidth: max(280, geo.size.width * 0.44 - Layout.margin))
                    .padding(.leading, Layout.margin)
                    .padding(.top, TopBar.height + 22)
            }

            PlanTicket()
                .padding(.horizontal, Layout.ticketInset)
                .padding(.bottom, Layout.ticketInset)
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
    var maxWidth: CGFloat

    static let cream = Color(hex: 0xF8F1E4)
    static let offsetInk = Color(hex: 0x1A1D24).opacity(0.42)
    static let printInk = Color(hex: 0x2B2F3A)

    /// Day skies are pale (dawn through late afternoon, even an evening start before
    /// sunset): the title prints in ink with a paper offset; night skies are dark: it
    /// prints in paper cream with an ink offset. Decided by the set-off hour shown.
    private func daylight(_ m: Mountain) -> Bool {
        let h = (model.look.hour(m, at: 0).truncatingRemainder(dividingBy: 24) + 24).truncatingRemainder(dividingBy: 24)
        return h >= 5 && h < 18.5
    }

    var body: some View {
        if let m = model.planMountain {
            let facts = PeakFacts(mountain: m, look: model.look)
            let day = daylight(m)
            let fill = day ? Self.printInk : Self.cream
            let offset = day ? Self.cream.opacity(0.55) : Self.offsetInk
            VStack(alignment: .leading, spacing: 6) {
                Text(kicker(m, facts))
                    .font(Typo.body(12, .semibold))
                    .textCase(.uppercase)
                    .tracking(2.4)
                    .foregroundStyle(fill)
                    .shadow(color: offset, radius: 0, x: 0, y: 1.5)
                    .lineLimit(1)
                    .contentTransition(.opacity)

                Text(m.name)
                    .font(.custom("Avenir Next Condensed", size: 112).weight(.heavy))
                    .textCase(.uppercase)
                    .tracking(0.5)
                    .foregroundStyle(fill)
                    .shadow(color: offset, radius: 0, x: 3, y: 4)
                    .lineLimit(1)
                    .minimumScaleFactor(0.4)
                    .frame(maxWidth: maxWidth, alignment: .leading)
                    .id(m.id)
                    .transition(reduceMotion ? .opacity
                                : .asymmetric(insertion: .offset(y: 14).combined(with: .opacity), removal: .opacity))
                    .accessibilityAddTraits(.isHeader)

                PeakStepper(day: day)
                    .padding(.top, 4)
            }
        }
    }

    private func kicker(_ m: Mountain, _ f: PeakFacts) -> String {
        m.custom ? "Sketched  ·  \(f.summit)" : "\(m.country)  ·  \(f.summit)"
    }
}

/// Previous / next peak of the chosen time, under the title: the quickest way to
/// leaf through the posters without opening the ticket.
struct PeakStepper: View {
    /// Paper pill with ink on day skies; dark glass at night.
    var day = false
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let i = peaks.firstIndex { $0.id == model.plan.peakID } ?? 0
        HStack(spacing: 2) {
            arrow("chevron.left", label: "Previous peak") { step(-1, peaks, i) }
            Text("\(i + 1) / \(max(peaks.count, 1))")
                .font(Typo.body(12, .semibold))
                .monospacedDigit()
                .foregroundStyle(day ? PosterTitle.printInk : .white.opacity(0.92))
                .frame(minWidth: 44)
                .contentTransition(.numericText())
                .accessibilityLabel("Peak \(i + 1) of \(peaks.count)")
            arrow("chevron.right", label: "Next peak") { step(1, peaks, i) }
        }
        .padding(3)
        .background(Capsule().fill(day ? PosterTitle.cream.opacity(0.92) : Palette.glass))
        .disabled(peaks.count < 2)
    }

    private func step(_ d: Int, _ peaks: [CatalogEntry], _ i: Int) {
        guard !peaks.isEmpty else { return }
        let next = peaks[(i + d + peaks.count) % peaks.count]
        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(next.id) }
    }

    private func arrow(_ symbol: String, label: String, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(day ? PosterTitle.printInk : .white)
                .frame(width: 28, height: 26)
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
    /// The ticket's width: the route field drops out of the folded line when narrow.
    @State private var width: CGFloat = 0
    @FocusState private var focus: Field?

    enum Field: Hashable { case toggle, task }

    static let stubWidth: CGFloat = 104
    static let lineHeight: CGFloat = 62
    static let radius: CGFloat = 10

    var body: some View {
        @Bindable var model = model
        HStack(alignment: .bottom, spacing: 0) {
            Color.clear.frame(width: Self.stubWidth, height: 1)
            VStack(alignment: .leading, spacing: 0) {
                if open {
                    settings
                        .padding(.horizontal, 22)
                        .padding(.top, 18)
                        .padding(.bottom, 14)
                        .transition(reduceMotion ? .opacity : .opacity.combined(with: .offset(y: 10)))
                    Rectangle()
                        .fill(Palette.rule)
                        .frame(height: 1)
                        .padding(.horizontal, 22)
                        .transition(.opacity)
                }
                summaryLine
            }
        }
        .overlay(alignment: .leading) {
            HStack(spacing: 0) {
                stub
                TicketPerforation()
                    .stroke(Palette.ink.opacity(0.3), style: StrokeStyle(lineWidth: 1.2, dash: [3, 4]))
                    .frame(width: 1.2)
                    .padding(.vertical, 12)
                    .offset(x: -0.6)
                    .accessibilityHidden(true)
                Spacer(minLength: 0)
            }
        }
        .background {
            TicketShape(radius: Self.radius, notchX: Self.stubWidth, notch: 7)
                .fill(Palette.shadow)
                .offset(y: 5)
            TicketShape(radius: Self.radius, notchX: Self.stubWidth, notch: 7)
                .fill(Palette.paper)
        }
        .onChange(of: focus) { _, f in
            if f != nil, !open { setOpen(true) }
        }
        .onExitCommand { if open { setOpen(false); focus = nil } }
        .onAppear { if model.snapshotTicketOpen { open = true } }
        .onGeometryChange(for: CGFloat.self) { $0.size.width } action: { width = $0 }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Climb ticket")
    }

    private func setOpen(_ v: Bool) {
        withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { open = v }
    }

    // The stub: the duration, large, like a fare.
    private var stub: some View {
        VStack(spacing: -4) {
            Text("\(model.plan.minutes)")
                .font(.custom("Avenir Next Condensed", size: open ? 54 : 34).weight(.heavy))
                .monospacedDigit()
                .foregroundStyle(Palette.accent)
                .contentTransition(.numericText())
            Text("minutes")
                .kickerStyle(Palette.muted, size: 9)
        }
        .frame(width: Self.stubWidth)
        .frame(maxHeight: .infinity)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(model.plan.minutes) minutes")
    }

    // The one line that always shows.
    private var summaryLine: some View {
        let m = model.planMountain
        let facts = m.map { PeakFacts(mountain: $0, look: model.look) }
        return HStack(spacing: 0) {
            Button {
                setOpen(!open)
            } label: {
                HStack(spacing: 26) {
                    TicketField(caption: "Peak", value: m?.name ?? "None")
                        .frame(minWidth: 120, alignment: .leading)
                    if width == 0 || width > 1120 {
                        TicketField(caption: "Route", value: m?.trail.name ?? "")
                            .frame(maxWidth: 190, alignment: .leading)
                    }
                    TicketField(caption: "Set off", value: setOffText(m, facts))
                    TicketField(caption: "Task", value: model.task.isEmpty ? "Not written yet" : model.task,
                                muted: model.task.isEmpty)
                        .frame(maxWidth: .infinity, alignment: .leading)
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
                }
                .padding(.leading, 22)
                .padding(.trailing, 16)
                .frame(height: Self.lineHeight)
                .contentShape(Rectangle())
            }
            .buttonStyle(PressableStyle())
            .focused($focus, equals: .toggle)
            .accessibilityLabel("Climb settings")
            .accessibilityValue(summaryForVoiceOver(m, facts))
            .accessibilityHint(open ? "Hides the settings" : "Shows the task, time, peak, set-off time and season")
            .help(open ? "Fold the ticket" : "Show every setting")

            Button {
                model.openPermitForPlan()
            } label: {
                HStack(spacing: 8) {
                    Text("Begin")
                    Image(systemName: "arrow.right").font(.system(size: 12, weight: .bold))
                }
                .padding(.horizontal, 6)
            }
            .buttonStyle(FilledButtonStyle(height: 40))
            .frame(width: 132)
            .keyboardShortcut(.defaultAction)
            .disabled(m == nil)
            .accessibilityLabel("Begin the climb")
            .padding(.trailing, 11)
        }
    }

    private func setOffText(_ m: Mountain?, _ f: PeakFacts?) -> String {
        guard let m, let f else { return "" }
        var parts = [f.setOff, model.look.timeOfDay == .real ? "Real schedule" : model.look.timeOfDay.label]
        if SeasonRule.applies(to: m) { parts.append(model.look.shownSeason(for: m).lookLabel) }
        return parts.joined(separator: " · ")
    }

    private func summaryForVoiceOver(_ m: Mountain?, _ f: PeakFacts?) -> String {
        let task = model.task.isEmpty ? "no task written" : "task: \(model.task)"
        return "\(model.plan.minutes) minutes, \(m?.name ?? "no peak"), set off \(setOffText(m, f)), \(task), \(open ? "shown" : "hidden")"
    }

    // Everything the plan holds.
    private var settings: some View {
        @Bindable var model = model
        let m = model.planMountain
        return VStack(alignment: .leading, spacing: 14) {
            HStack(alignment: .firstTextBaseline, spacing: 14) {
                Text("Today I'm working on").kickerStyle(size: 10)
                    .frame(width: 150, alignment: .leading)
                TextField("", text: $model.task,
                          prompt: Text("Write the task you want to finish").foregroundStyle(Palette.muted.opacity(0.7)))
                    .textFieldStyle(.plain)
                    .font(Typo.body(16, .medium))
                    .foregroundStyle(Palette.ink)
                    .focused($focus, equals: .task)
                    .padding(.vertical, 5)
                    .overlay(alignment: .bottom) {
                        Rectangle()
                            .fill(focus == .task ? Palette.accent : Palette.rule)
                            .frame(height: focus == .task ? 2 : 1.2)
                            .animation(Motion.quick, value: focus == .task)
                    }
                    .accessibilityLabel("Today I'm working on")
            }
            ViewThatFits(in: .horizontal) {
                HStack(spacing: 26) { durationRow; if let m { look(m) } }
                VStack(alignment: .leading, spacing: 10) {
                    durationRow
                    if let m { look(m).padding(.leading, 164) }
                }
            }
            HStack(alignment: .firstTextBaseline, spacing: 14) {
                Text("\(model.plan.minutes)-minute climbs").kickerStyle(size: 10)
                    .frame(width: 150, alignment: .leading)
                    .contentTransition(.numericText())
                FlowLayout(spacing: 6, rowSpacing: 6) {
                    ForEach(model.peaks(for: model.plan.minutes)) { e in
                        TicketPeakChip(name: e.name, countryCode: e.countryCode, selected: e.id == model.plan.peakID) {
                            withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(e.id) }
                        }
                        .transition(.opacity.combined(with: .scale(scale: 0.92)))
                    }
                }
                .animation(Motion.respecting(reduceMotion, Motion.standard), value: model.plan.minutes)
            }
        }
    }

    private var durationRow: some View {
        HStack(spacing: 14) {
            Text("For").kickerStyle(size: 10)
                .frame(width: 150, alignment: .leading)
            DurationPicker(options: Durations.all, selection: Binding(
                get: { model.plan.minutes },
                set: { model.selectDuration($0) }
            ), showUnit: true)
        }
    }

    private func look(_ m: Mountain) -> some View {
        @Bindable var model = model
        return LookControls(mountain: m, look: $model.look, stacked: false)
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
            HStack(spacing: 7) {
                FlagView(code: countryCode, height: 10)
                Text(name)
                    .font(Typo.body(12.5, selected ? .semibold : .medium))
                    .lineLimit(1)
                    .fixedSize()
            }
            .foregroundStyle(selected ? .white : Palette.ink)
            .padding(.horizontal, 11)
            .frame(height: 28)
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
