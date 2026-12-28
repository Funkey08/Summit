import SummitCore
import SwiftUI

/// The summit stamp: a round ink stamp with the peak, its height and the date,
/// set slightly askew. Used on the summit screen and in the logbook.
struct SummitStamp: View {
    var name: String
    var elevation: Double
    var date: Date
    var summited: Bool = true
    var size: CGFloat = 120
    var angle: Double = -8
    /// On a poster: the small print, glyph and inner ring in this ink (picked from the
    /// backdrop), the outer ring stays accent; nil keeps the all-accent logbook stamp.
    var print: Color? = nil

    var body: some View {
        let ink = summited ? Palette.accentDeep : Palette.muted
        let small = print ?? ink
        ZStack {
            Circle().strokeBorder(print == nil ? ink : Palette.accent, lineWidth: size * (print == nil ? 0.035 : 0.04))
            Circle().strokeBorder(small, lineWidth: size * 0.012).padding(size * 0.07)
            VStack(spacing: size * 0.012) {
                Text(summited ? "Summit" : "Turned back")
                    .font(Typo.body(size * 0.085, .bold))
                    .tracking(size * 0.018)
                    .textCase(.uppercase)
                MountainGlyph()
                    .fill(print == nil ? ink : Palette.accent)
                    .frame(width: size * 0.2, height: size * 0.12)
                    .padding(.vertical, size * 0.01)
                Text(PeakFacts.shortName(name).uppercased())
                    .font(Typo.poster(size * (name.count > 12 ? 0.11 : 0.14)))
                    .lineLimit(1)
                    .minimumScaleFactor(0.5)
                    .frame(maxWidth: size * 0.7)
                Text(SummitFormat.elevation(elevation) + " m")
                    .font(Typo.body(size * 0.08, .semibold))
                    .monospacedDigit()
                Text(date.formatted(.dateTime.day().month(.abbreviated).year()))
                    .font(Typo.body(size * 0.07, print == nil ? .medium : .semibold))
                    .textCase(.uppercase)
            }
            .foregroundStyle(small)
        }
        .frame(width: size, height: size)
        .opacity(print == nil ? 0.9 : 1)
        .rotationEffect(.degrees(angle))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(summited ? "Summit" : "Turned back") stamp, \(name)")
    }
}

/// The end of a climb as the last poster of the series: the summit scene fills the window,
/// the peak's name is the poster title in open sky ("Summit reached" and the date above
/// it), and the result prints on the art at the poster's margin (no card): the task ticked,
/// the metres climbed as the big readout, focused time and the hour at the top, then the
/// two ways on (logbook, next climb) as printed links, with the stamp landing beside them.
struct SummitView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.sceneLibraries) private var libs
    @State private var stamped = false
    var stampedInitially = false

    static let focusX: CGFloat = 0.7

    var body: some View {
        if let e = model.celebrated {
            let m = model.mountain(e.mountainId) ?? model.lastClimbed
            let look = model.look(of: e)
            let date = Date(timeIntervalSince1970: e.endedAt / 1000)
            ZStack(alignment: .bottomLeading) {
                if let m {
                    SceneHost(mountain: m, progress: 1, now: model.now, focusX: Self.focusX, look: look)
                        .ignoresSafeArea()
                } else {
                    Palette.ink2.ignoresSafeArea()
                }
                GeometryReader { geo in
                    let w = geo.size
                    let day = m.map { topBright($0, look, w) } ?? false
                    // By day no wash (no "white fog"): ink from the ground under the block plus
                    // the climb's crisp keyline; at night cream over the dusk wash, as before.
                    let darkInk = m.map { dark($0, look, w) } ?? false
                    let fg = darkInk ? PosterTitle.printInk : PosterTitle.cream
                    ZStack(alignment: .bottomLeading) {
                        if !day {
                            PosterWash(darkInk: darkInk, width: w.width, alpha: nil)
                        }
                        if let m {
                            ClimbTitle(mountain: m, progress: 1, window: w, look: look, focusX: Self.focusX,
                                       caption: "Summit reached  ·  " + date.formatted(.dateTime.day().month(.abbreviated).year()))
                                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                        }
                        let spans = PrintClearance.summitSpans(task: e.task)
                        let fit0 = m.map { mm in
                            PrintClearance.fit(
                                edges: BackdropTone.horizontalEdges(mountain: mm, library: libs.library, look: look, size: w,
                                                                    focusX: Self.focusX, rect: PrintClearance.scanRect(w), progress: 1),
                                window: w, spans: spans, fewerMisses: true, label: "summit \(mm.id)")
                        } ?? PrintClearance.Fit()
                        // DayPrint.placed: each line's own ink, block lifted onto calmer ground.
                        // Span order: readout (+ stamp), facts, links, task.
                        let placed: PrintPlacement.Result? = m.flatMap { mm in
                            day && DayPrint.current == .placed
                                ? PrintPlacement.place(spans: spans, fit: fit0, window: w, widths: [420, 270, 300, PrintClearance.taskWidth(e.task) + 25], extremes: { r in
                                    BackdropTone.extremes(mountain: mm, library: libs.library, look: look, size: w,
                                                          focusX: Self.focusX, rect: r, progress: 1)
                                }, ceiling: ClimbTitle.placement(mountain: mm, progress: 1, window: w, look: look,
                                                                 focusX: Self.focusX, library: libs.library).bottom + PrintPlacement.titleGap,
                                   summit: BackdropTone.summit(mountain: mm, library: libs.library, look: look, size: w,
                                                               focusX: Self.focusX, progress: 1),
                                   crowns: { r in
                                    BackdropTone.crownShare(mountain: mm, library: libs.library, look: look, size: w,
                                                            focusX: Self.focusX, rect: r, progress: 1)
                                }, label: "summit \(mm.id)") : nil
                        }
                        let fit = placed.map { PrintClearance.Fit(dy: $0.dy, gap: $0.gap, tuck: $0.tuck) } ?? fit0
                        let lineInk: [Bool] = placed?.inks ?? []
                        printed(e, fg, date, taskGap: fit.gap, tuck: fit.tuck, keyline: day, darkInk: darkInk, lineInk: lineInk)
                            // Snapshot-only: the bare art under the block, for the contrast measures.
                            .opacity(ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_NO_PRINT"] == nil ? 1 : 0)
                            .padding(.leading, ClimbView.printMargin)
                            .padding(.bottom, ExpeditionView.Layout.ticketInset + 4 + fit.dy)
                    }
                }
            }
            .onAppear {
                if stampedInitially || reduceMotion { stamped = true; return }
                Task { @MainActor in
                    try? await Task.sleep(for: .milliseconds(350))
                    stamped = true
                }
            }
        }
    }

    private func printed(_ e: LogEntry, _ fg: Color, _ date: Date, taskGap: CGFloat = 0, tuck: CGFloat = 0,
                         keyline: Bool = false, darkInk: Bool = false, lineInk: [Bool] = []) -> some View {
        // By day every printed row carries the day print's edge (DayPrint); the stamp keeps its own rings.
        let k = PrintKeyline(on: keyline, darkInk: darkInk)
        // DayPrint.placed: per row ink (spans: readout, facts, links, task); else one ink.
        func row(_ i: Int) -> Color {
            guard i < lineInk.count else { return fg }
            return lineInk[i] ? PosterTitle.printInk : PosterTitle.cream
        }
        return VStack(alignment: .leading, spacing: 0) {
            if let task = e.task {
                HStack(alignment: .firstTextBaseline, spacing: 8) {
                    Image(systemName: "checkmark.circle.fill").foregroundStyle(Palette.good)
                    Text(task).font(Typo.body(17, .medium)).lineLimit(2)
                }
                .foregroundStyle(row(3))
                .modifier(k)
                .frame(maxWidth: 520, alignment: .leading)
                .fixedSize(horizontal: false, vertical: true)
                .padding(.bottom, taskGap)
            }
            // The readout, with the stamp landing just right of it (inside the wash), set 4 pt
            // lower than the row's centre so its ring tops out near the digits' cap line.
            HStack(alignment: .center, spacing: 26) {
                HStack(alignment: .firstTextBaseline, spacing: 0) {
                    Text("+" + SummitFormat.elevation(max(0, (e.reachedElevation ?? e.elevation) - (e.startElevation ?? 0))))
                        .font(.custom(PosterTitle.titleFace, size: 68))
                        .monospacedDigit()
                    Text(" M CLIMBED")
                        .font(.custom(PosterTitle.titleFace, size: 24))
                }
                .foregroundStyle(row(0))
                .modifier(k)
                .accessibilityElement(children: .combine)
                SummitStamp(name: e.name, elevation: e.elevation, date: date, size: 88, print: row(0))
                    .scaleEffect(stamped ? 1 : 1.7)
                    .opacity(stamped ? 1 : 0)
                    .animation(Motion.respecting(reduceMotion, .spring(response: 0.3, dampingFraction: 0.55)), value: stamped)
                    .offset(y: 4)
            }
            .padding(.bottom, -tuck)
            HStack(alignment: .firstTextBaseline, spacing: 22) {
                fact(SummitFormat.minutes(e.minutes), "focused")
                fact(e.gameTime ?? "--:--", "at the top")
            }
            .foregroundStyle(row(1))
            .modifier(k)
            .padding(.top, 4)
            HStack(alignment: .firstTextBaseline, spacing: 28) {
                Button { model.dismissSummit(goTo: .logbook) } label: {
                    Text("Open the logbook")
                        .font(Typo.body(14, .semibold))
                        .padding(.vertical, 6)
                        .overlay(alignment: .bottom) { Rectangle().fill(row(2).opacity(0.6)).frame(height: 1.5) }
                        .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                Button { model.dismissSummit(goTo: model.menu == .atlas ? .atlas : .expedition) } label: {
                    HStack(spacing: 6) {
                        Text("Plan the next climb").font(Typo.body(14, .bold))
                        Image(systemName: "arrow.right").font(.system(size: 12, weight: .bold)).foregroundStyle(Palette.accent)
                    }
                    .padding(.vertical, 6)
                    .overlay(alignment: .bottom) { Rectangle().fill(Palette.accent).frame(height: 2) }
                    .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .keyboardShortcut(.defaultAction)
            }
            .foregroundStyle(row(2))
            .modifier(k)
            .padding(.top, 14)
        }
        .foregroundStyle(fg)
    }

    private func fact(_ value: String, _ caption: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 5) {
            Text(value).font(Typo.body(15, .semibold)).monospacedDigit()
            Text(caption.uppercased()).font(Typo.body(11.5, .bold)).tracking(1.2)
        }
        .accessibilityElement(children: .combine)
    }

    /// Dark print ink when the drawn scene under the printed block is bright, cream when dark.
    private func dark(_ m: Mountain, _ look: SceneLook, _ size: CGSize) -> Bool {
        let rect = CGRect(x: ExpeditionView.Layout.margin, y: size.height - 250,
                          width: min(560, size.width - 2 * ExpeditionView.Layout.margin), height: 230)
        if let lum = BackdropTone.luminance(mountain: m, library: libs.library, look: look, size: size,
                                            focusX: Self.focusX, rect: rect, progress: 1) {
            return BackdropTone.contrast(PosterTitle.printInkLuminance, lum) >= BackdropTone.contrast(PosterTitle.creamLuminance, lum)
        }
        return false
    }

    private func blockLum(_ m: Mountain, _ look: SceneLook, _ size: CGSize) -> Double? {
        let rect = CGRect(x: ExpeditionView.Layout.margin, y: size.height - 250,
                          width: min(560, size.width - 2 * ExpeditionView.Layout.margin), height: 230)
        return BackdropTone.luminance(mountain: m, library: libs.library, look: look, size: size,
                                      focusX: Self.focusX, rect: rect, progress: 1)
    }

    /// A bright sky over the window's top band: print the result in dark ink by day.
    private func topBright(_ m: Mountain, _ look: SceneLook, _ size: CGSize) -> Bool {
        guard let lum = BackdropTone.luminance(mountain: m, library: libs.library, look: look, size: size,
                                               focusX: Self.focusX, rect: CGRect(x: 0, y: 0, width: size.width, height: TopBar.height),
                                               progress: 1) else { return false }
        return BackdropTone.contrast(PosterTitle.printInkLuminance, lum) >= BackdropTone.contrast(PosterTitle.creamLuminance, lum)
    }
}
