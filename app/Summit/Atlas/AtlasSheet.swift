import AppKit
import SummitCore
import SummitScene
import SwiftUI

/// The Atlas card opened: one sheet of paper slides up over the Atlas, in the plan sheet's
/// paper-form style (PlanForm: paper #f8f1e4, ruled rows on one label column, choices circled,
/// Begin the one accent). The large poster of the peak in the current Look is taped at the
/// sheet's top like a print on a form; the form below holds the task, the climb length, the
/// set-off time and the season, with the summit height, the trail and the country's flag.
/// A strip of the Atlas stays visible above the sheet: a click there, the close mark, "Put
/// away" or Esc slides the sheet back down. Driven by `model.poster` (the base's poster state).
struct AtlasSheet: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var id: String
    @State private var shown = false
    @FocusState private var focus: Field?

    enum Field: Hashable { case task, close, closeMark, begin }

    /// The control showing keyboard focus: the real focus, or the snapshot hook's.
    private func focused(_ f: Field) -> Bool {
        if focus == f { return true }
        switch model.snapshotSheetFocus {
        case "begin": return f == .begin
        case "putaway": return f == .close
        case "close": return f == .closeMark
        default: return false
        }
    }

    /// The poster's largest size (16:9).
    static let maxArt = CGSize(width: 782, height: 440)
    /// The paper's band above the poster (the printed heading line and the close mark).
    static func topBand(compact: Bool) -> CGFloat { compact ? 54 : 60 }
    /// Window space kept around the whole sheet, so its four edges show.
    static func edge(compact: Bool) -> CGFloat { compact ? 18 : 22 }

    var body: some View {
        GeometryReader { geo in
            let compact = geo.size.height < 780
            let form = Self.formHeight(compact: compact, season: model.mountain(id).map { SeasonRule.applies(to: $0) } ?? true)
            let byHeight = geo.size.height - 2 * Self.edge(compact: compact) - Self.topBand(compact: compact) - form
            let byWidth = (geo.size.width - 2 * Self.edge(compact: compact) - PlanForm.margin * 2) * 9 / 16
            let artH = max(200, min(Self.maxArt.height, byHeight, byWidth)).rounded(.down)
            let art = CGSize(width: (artH * 16 / 9).rounded(), height: artH)
            ZStack(alignment: .center) {
                // The Atlas strip above the sheet: dimmed a little in flat ink, a click puts the sheet away.
                let rise = model.snapshotSheetRise
                Palette.ink.opacity(rise.map { 0.34 * $0 } ?? (shown ? 0.34 : 0))
                    .ignoresSafeArea()
                    .contentShape(Rectangle())
                    .onTapGesture { close() }
                    .accessibilityHidden(true)
                if let m = model.mountain(id), shown {
                    sheet(m, art: art, compact: compact)
                        .offset(y: rise.map { (1 - $0) * geo.size.height } ?? 0)
                        .transition(reduceMotion ? .opacity : .move(edge: .bottom))
                }
            }
            .frame(width: geo.size.width, height: geo.size.height)
        }
        .onAppear {
            if reduceMotion { shown = true } else { withAnimation(.smooth(duration: 0.42)) { shown = true } }
            // Keyboard: an empty task takes focus once the sheet has risen, so typing fills it and Tab
            // then walks the form (task, choices, Put away, Begin, close). Not in snapshots.
            if model.task.isEmpty, !CommandLine.arguments.contains("--snapshot") {
                Task { @MainActor in
                    try? await Task.sleep(for: .milliseconds(reduceMotion ? 50 : 450))
                    if focus == nil { focus = .task }
                }
            }
        }
    }

    /// The form's height under the poster (heading, ruled rows, Begin row and margins), used to size
    /// the poster so the sheet leaves the Atlas strip visible.
    static func formHeight(compact: Bool, season: Bool) -> CGFloat {
        let row = compact ? PlanForm.compactRowHeight : PlanForm.rowHeight
        let rows = CGFloat(season ? 5 : 4) * row
        let head: CGFloat = compact ? 44 : 50
        let begin: CGFloat = 34
        // Gap under the poster, the Begin row's top gap, the paper's bottom margin.
        let pads: CGFloat = compact ? 16 + 13 + 16 : 20 + 18 + 20
        return rows + head + begin + pads
    }

    private func sheet(_ m: Mountain, art: CGSize, compact: Bool) -> some View {
        @Bindable var model = model
        let f = PeakFacts(mountain: m, look: model.look)
        return VStack(alignment: .leading, spacing: 0) {
            TapedPoster(mountain: m, look: model.look, size: art)
                .padding(.bottom, compact ? 16 : 20)
            // Heading: the peak's name in the poster face, the flag and country, the coordinates.
            HStack(alignment: .firstTextBaseline, spacing: 12) {
                Text(m.name)
                    .font(.custom(PosterTitle.titleFace, size: compact ? 21 : 23))
                    .textCase(.uppercase)
                    .tracking(1.6)
                    .foregroundStyle(PlanForm.ink)
                    .lineLimit(1)
                    .minimumScaleFactor(0.7)
                    .accessibilityAddTraits(.isHeader)
                if !m.custom, let code = m.countryCode, !code.isEmpty {
                    HStack(alignment: .firstTextBaseline, spacing: KickerFlag.gap - 1) {
                        KickerFlag(code: code)
                            // A hairline edge, so white-field flags (Japan) keep their shape on the paper.
                            .overlay { Rectangle().strokeBorder(PlanForm.ink.opacity(0.3), lineWidth: 0.5) }
                        Text(m.country).formLabel(size: 10.5)
                    }
                    .fixedSize()
                }
                Spacer(minLength: 12)
                if !m.custom {
                    Text(PlanForm.coordinates(m))
                        .formLabel(size: 10.5)
                        .monospacedDigit()
                        .fixedSize()
                        .accessibilityLabel("Summit position \(PlanForm.coordinates(m))")
                }
            }
            .padding(.bottom, compact ? 7 : 9)
            Rectangle().fill(PlanForm.ink).frame(height: 1.5).accessibilityHidden(true)
            FormRow(label: "Task", firm: focus == .task, compact: compact) {
                let printed = focus != .task && !model.task.isEmpty
                ZStack(alignment: .leading) {
                    TextField("", text: $model.task,
                              prompt: Text("Write the task you want to finish").foregroundStyle(PlanForm.pencil))
                        .textFieldStyle(.plain)
                        .font(Typo.body(14, .semibold))
                        .foregroundStyle(PlanForm.ink)
                        .focused($focus, equals: .task)
                        .opacity(printed ? 0 : 1)
                        .accessibilityLabel("Today I'm working on")
                    if printed {
                        Text(model.task)
                            .font(Typo.body(14, .semibold))
                            .foregroundStyle(PlanForm.ink)
                            .lineLimit(1)
                            .truncationMode(.tail)
                            .allowsHitTesting(false)
                            .accessibilityHidden(true)
                    }
                }
            }
            FormRow(label: "Route", compact: compact) {
                HStack(alignment: .firstTextBaseline, spacing: 10) {
                    Text(m.trail.name)
                        .font(Typo.body(14, .semibold))
                        .foregroundStyle(PlanForm.ink)
                        .lineLimit(1)
                    Spacer(minLength: 8)
                    HStack(alignment: .firstTextBaseline, spacing: 5) {
                        Text("Summit").formLabel(size: 10.5)
                        Text(f.summit).font(Typo.body(12.5, .semibold)).monospacedDigit().foregroundStyle(PlanForm.ink)
                        Text("Climb").formLabel(size: 10.5).padding(.leading, 8)
                        Text(f.gain).font(Typo.body(12.5, .semibold)).monospacedDigit().foregroundStyle(PlanForm.ink)
                    }
                    .fixedSize()
                    .accessibilityElement(children: .combine)
                }
                .accessibilityElement(children: .combine)
            }
            FormRow(label: "Minutes", compact: compact) {
                // Each peak has its own length: another length chooses a peak of that length (as on
                // the Atlas's time scale) and the sheet follows it.
                CircledChoices(items: Durations.all.map { d in
                                   .init(id: d, label: "\(d)",
                                         help: d == m.minutes ? "\(m.name) is a \(d)-minute climb" : "Plan a \(d)-minute climb instead",
                                         spoken: "\(d) minutes") },
                               selection: m.minutes, spacing: 9, title: "Minutes") { d in
                    guard d != m.minutes else { return }
                    model.selectDuration(d)
                    model.atlasFocus = nil
                    model.poster = model.plan.peakID
                }
                .padding(.leading, -7)
            }
            FormRow(label: "Set off", compact: compact) {
                CircledChoices(items: LookControls.timeChoices(m), selection: model.look.timeOfDay, spacing: 9, title: "Set off") { t in
                    model.look.timeOfDay = t
                }
                .padding(.leading, -7)
            }
            if SeasonRule.applies(to: m) {
                FormRow(label: "Season", compact: compact) {
                    CircledChoices(items: LookControls.seasonChoices(m), selection: model.look.shownSeason(for: m), spacing: 9, title: "Season") { s in
                        model.look.season = s == SeasonRule.typical(for: m) ? nil : s
                    }
                    .padding(.leading, -7)
                }
            }
            HStack(alignment: .center, spacing: 12) {
                Button { close() } label: {
                    // "Cancel" (no chevron): closes the sheet without starting; Esc does the same.
                    Text("Cancel").font(Typo.body(12.5, .semibold))
                    .foregroundStyle(PlanForm.ink)
                    .padding(.vertical, 3)
                    .overlay(alignment: .bottom) {
                        Rectangle().fill(PlanForm.ink.opacity(focused(.close) ? 0.9 : 0.3)).frame(height: 1)
                    }
                    .fixedSize()
                    .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .focused($focus, equals: .close)
                .keyboardShortcut(.cancelAction)
                .accessibilityLabel("Cancel and close the climb sheet")
                .help("Cancel: close the sheet without starting (Esc)")
                Spacer(minLength: 12)
                Text("Set off \(f.setOff) · top \(f.topMarked)")
                    .formLabel(size: 10.5)
                    .monospacedDigit()
                    .lineLimit(1)
                begin(m)
            }
            .padding(.top, compact ? 13 : 18)
        }
        .padding(.horizontal, PlanForm.margin)
        .padding(.top, Self.topBand(compact: compact))
        .padding(.bottom, compact ? 16 : 20)
        .frame(width: art.width + PlanForm.margin * 2)
        // The whole sheet sits inside the window with its four edges showing.
        .background { FormPaper() }
        .overlay(alignment: .top) { headBand(compact: compact) }
        .contentShape(Rectangle())
        .onTapGesture { focus = nil }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("\(m.name) climb sheet")
    }

    /// The paper's band above the poster: a printed form heading on the left and, on the paper's
    /// top-right corner, the close mark with its printed Esc hint (clear of the poster's tape).
    private func headBand(compact: Bool) -> some View {
        HStack(alignment: .center, spacing: 8) {
            Text("Climb sheet").formLabel(size: 10.5)
                .accessibilityHidden(true)
            Spacer(minLength: 12)
            Text("Esc")
                .formLabel(size: 10.5)
                .padding(.horizontal, 5)
                .frame(height: 18)
                .overlay {
                    RoundedRectangle(cornerRadius: 3, style: .circular)
                        .strokeBorder(PlanForm.pencil.opacity(0.7), lineWidth: 1)
                }
                .accessibilityHidden(true)
            closeMark
        }
        .padding(.horizontal, PlanForm.margin)
        .frame(height: compact ? 32 : 36)
        // The band's top air: the close ring sits ~14 pt under the paper's edge (was ~8.5 pt, against a 28 pt side margin).
        .padding(.top, compact ? 8 : 10)
    }

    /// The close mark: a small ink cross in a ruled circle, printed on the paper.
    private var closeMark: some View {
        Button { close() } label: {
            Image(systemName: "xmark")
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(PlanForm.ink)
                .frame(width: 26, height: 26)
                .overlay {
                    Circle().strokeBorder(PlanForm.ink.opacity(focused(.closeMark) ? 0.9 : 0.35), lineWidth: focused(.closeMark) ? 1.5 : 1)
                }
                .contentShape(Circle())
        }
        .buttonStyle(PressableStyle())
        .focused($focus, equals: .closeMark)
        .accessibilityLabel("Close the climb sheet")
        .help("Close (Esc)")
    }

    /// Begin: the plan sheet's Begin (flat accent block, ink type), on the same permit path.
    private func begin(_ m: Mountain) -> some View {
        Button {
            if model.plan.minutes != m.minutes { model.selectDuration(m.minutes) }
            model.selectPeak(m.id)
            model.atlasFocus = nil
            model.poster = nil
            model.openPermitForPlan()
        } label: {
            HStack(spacing: 7) {
                Text("Begin").font(Typo.body(14, .bold))
                Image(systemName: "arrow.right").font(.system(size: 11, weight: .heavy))
            }
            .foregroundStyle(PlanForm.ink)
            .padding(.horizontal, 18)
            .frame(height: 34)
            .background(Rectangle().fill(Palette.accent))
            .fixedSize()
            .contentShape(Rectangle())
            // Keyboard focus: an accent ring 3 pt outside the block (selection elsewhere is a flush ink
            // ring, so focus and selection never look alike).
            .overlay {
                if focused(.begin) {
                    Rectangle().strokeBorder(Palette.accent, lineWidth: 1.5).padding(-4.5)
                }
            }
        }
        .buttonStyle(PressableStyle())
        .focused($focus, equals: .begin)
        .keyboardShortcut(.defaultAction)
        .help("Begin the climb (Return)")
        .accessibilityLabel("Begin the climb of \(m.name)")
    }

    private func close() {
        focus = nil
        withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.36))) {
            shown = false
        }
        // The sheet slides down first, then the poster state clears (and the Atlas comes back).
        Task { @MainActor in
            try? await Task.sleep(for: .milliseconds(reduceMotion ? 0 : 300))
            withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { model.poster = nil }
        }
    }
}

/// The poster printed and taped on the form: the scene rendered once at its size, a thin ink
/// keyline, and two strips of paper tape over its top corners (flat, no blur).
struct TapedPoster: View {
    var mountain: Mountain
    var look: SceneLook
    var size: CGSize

    var body: some View {
        ScaledScene(renderSize: size, scene: SceneHost(mountain: mountain, progress: 0, look: look))
            .frame(width: size.width, height: size.height)
            .clipped()
            .overlay { Rectangle().strokeBorder(PlanForm.ink.opacity(0.22), lineWidth: 1) }
            .overlay(alignment: .topLeading) { tape(angle: -5).offset(x: -18, y: -9) }
            .overlay(alignment: .topTrailing) { tape(angle: 4).offset(x: 18, y: -9) }
            .accessibilityElement()
            .accessibilityLabel("Poster of \(mountain.name)")
    }

    private func tape(angle: Double) -> some View {
        Rectangle()
            .fill(Color(hex: 0xE9DDC3).opacity(0.92))
            .overlay { Rectangle().strokeBorder(PlanForm.ink.opacity(0.08), lineWidth: 1) }
            .frame(width: 62, height: 20)
            .rotationEffect(.degrees(angle))
            .accessibilityHidden(true)
    }
}

/// The Atlas card's printed affordance (card A's tab, picked 2026-12-28 with sheet B): a paper tab
/// that names what a click gives ("Poster & settings" with an expand mark). Hovered, the tab inverts
/// to ink with paper type (and a paper keyline so it still reads on dark night art) while the card lifts.
struct CardOpenSlip: View {
    var lifted: Bool

    var body: some View {
        HStack(spacing: 6) {
            Text("Poster & settings")
                .font(.custom(PlanForm.labelFace, size: 11.5))
                .textCase(.uppercase)
                .tracking(1.3)
            Image(systemName: "arrow.up.left.and.arrow.down.right")
                .font(.system(size: 9.5, weight: .bold))
        }
        .foregroundStyle(lifted ? PlanForm.paper : PlanForm.ink)
        .padding(.horizontal, 9)
        .frame(height: 24)
        .background {
            RoundedRectangle(cornerRadius: 3, style: .continuous)
                .fill(Color.black.opacity(0.22))
                .offset(x: 1.5, y: lifted ? 2.5 : 1.5)
            RoundedRectangle(cornerRadius: 3, style: .continuous)
                .fill(lifted ? PlanForm.ink : PlanForm.paper)
        }
        .overlay {
            RoundedRectangle(cornerRadius: 3, style: .continuous)
                .strokeBorder(PlanForm.paper, lineWidth: 1.5)
                .opacity(lifted ? 1 : 0)
        }
        .accessibilityHidden(true)
    }
}
