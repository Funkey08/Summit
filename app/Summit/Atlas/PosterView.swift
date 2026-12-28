import SummitCore
import SummitScene
import SwiftUI

/// The Atlas card, grown: a large poster panel over the map's lower part. The route
/// panel's scene card grows in place into the poster (a matched transition that only
/// scales the already-built scene) and the paper form beside it fades in: the peak's
/// flag, country, trail, height and climb, then task, minutes, set-off time and season
/// on ruled lines (the plan sheet's family), and Begin, which opens the same permit as
/// the Expedition's Begin. The map stays visible above it. Put it away with Esc, a
/// click on the map above, or the close mark. Reduced motion: a crossfade.
struct PosterView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.posterNamespace) private var posterNS
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var id: String
    @State private var shown = false
    @FocusState private var taskFocused: Bool

    /// Panel geometry for a window size: the panel's frame and the art's size.
    static func layout(in size: CGSize) -> (panel: CGRect, art: CGSize, compact: Bool) {
        let compact = size.height < 780
        let lead: CGFloat = 24, trail: CGFloat = 24, bottom: CGFloat = 24
        let pad: CGFloat = 16
        let width = size.width - lead - trail
        // The art takes about 56% of the panel (47% in the minimum window, so the six set-off
        // choices fit whole, with air between the rings, on one ruled line), 16:9, and never
        // more than half the window's height.
        var artW = ((width - pad * 2) * (compact ? 0.47 : 0.56)).rounded()
        let maxH = (size.height * 0.5).rounded()
        if artW * 9 / 16 > maxH { artW = (maxH * 16 / 9).rounded() }
        let art = CGSize(width: artW, height: (artW * 9 / 16).rounded())
        let h = art.height + pad * 2
        return (CGRect(x: lead, y: size.height - bottom - h, width: width, height: h), art, compact)
    }

    /// How far the panel has opened (0...1): the `shown` animation, or a snapshot frame of it.
    private var g: Double { model.snapshotPosterGrow ?? (shown ? 1 : 0) }

    /// The form's own fade: it starts once the art is past the form's side (snapshot frames map
    /// the grow's second half to 0...1; live, a delayed ease-out on `shown`).
    private var formG: Double { model.snapshotPosterGrow.map { max(0, ($0 - 0.5) / 0.5) } ?? (shown ? 1 : 0) }

    var body: some View {
        GeometryReader { geo in
            let l = Self.layout(in: geo.size)
            ZStack(alignment: .topLeading) {
                // The map above stays readable under an ink veil, dim enough that markers the
                // panel's edge crosses read as background, not as cut; a click there closes.
                Palette.ink.opacity(0.36 * g)
                    .contentShape(Rectangle())
                    .onTapGesture { close() }
                    .accessibilityHidden(true)
                if let m = model.mountain(id) {
                    panel(m, l)
                        .frame(width: l.panel.width, height: l.panel.height)
                        .offset(x: l.panel.minX, y: l.panel.minY)
                    if let t = model.snapshotPosterGrow {
                        growFrame(m, l, size: geo.size, t: t)
                    }
                }
            }
            .frame(width: geo.size.width, height: geo.size.height, alignment: .topLeading)
        }
        .onAppear {
            if reduceMotion { shown = true } else { withAnimation(.smooth(duration: 0.38)) { shown = true } }
        }
    }

    /// Snapshot only (motion GIF frames): the art drawn at the frame the matched transition passes
    /// through at `t`, from the route panel's card (its fixed layout: 236x176, 14 pt in from the
    /// 682 pt panel's leading edge, 24 pt off the window's trailing and bottom edges) to the panel.
    private func growFrame(_ m: Mountain, _ l: (panel: CGRect, art: CGSize, compact: Bool), size: CGSize, t: Double) -> some View {
        let card = CGRect(x: size.width - 24 - 682 + 14, y: size.height - 24 - 14 - 176, width: 236, height: 176)
        let end = CGRect(x: l.panel.minX + 16, y: l.panel.minY + 16, width: l.art.width, height: l.art.height)
        let k = CGFloat(t)
        let r = CGRect(x: card.minX + (end.minX - card.minX) * k, y: card.minY + (end.minY - card.minY) * k,
                       width: card.width + (end.width - card.width) * k, height: card.height + (end.height - card.height) * k)
        let radius = 10 + (3 - 10) * k
        return ScaledScene(renderSize: l.art, scene: SceneHost(mountain: m, progress: 0, look: model.look))
            .frame(width: r.width, height: r.height)
            .clipShape(RoundedRectangle(cornerRadius: radius, style: .continuous))
            .offset(x: r.minX, y: r.minY)
    }

    // MARK: Panel

    private func panel(_ m: Mountain, _ l: (panel: CGRect, art: CGSize, compact: Bool)) -> some View {
        let pad: CGFloat = 16
        return ZStack(alignment: .topLeading) {
            // The paper: flat, crisp edge, a print shadow offset down-right (no blur). It turns opaque
            // in the first fifth of the grow so the route panel's type never ghosts through it.
            FormPaper()
                .opacity(model.snapshotPosterGrow.map { min(1, $0 * 5) } ?? (shown ? 1 : 0))
                .animation(reduceMotion ? nil : .easeOut(duration: 0.08), value: shown)
            HStack(alignment: .top, spacing: l.compact ? 24 : 28) {
                ScaledScene(renderSize: l.art, scene: SceneHost(mountain: m, progress: 0, look: model.look))
                    .frame(width: l.art.width, height: l.art.height)
                    .clipShape(RoundedRectangle(cornerRadius: 3, style: .continuous))
                    .posterMatch(m.id, in: reduceMotion ? nil : posterNS)
                    .opacity(model.snapshotPosterGrow == nil ? 1 : 0)
                    .accessibilityLabel("Poster of \(m.name)")
                form(m, compact: l.compact)
                    .environment(\.panelFocusCompact, l.compact)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                    // The form waits until the growing art has passed over it (no art over half-faded type).
                    .opacity(formG)
                    .offset(x: reduceMotion ? 0 : -10 * (1 - formG))
                    .animation(reduceMotion ? nil : .easeOut(duration: 0.22).delay(0.16), value: shown)
            }
            .padding(pad)
            closeMark
                .frame(maxWidth: .infinity, alignment: .topTrailing)
                // The close mark keeps the content's own padding from the paper's corner.
                .padding(.top, pad)
                .padding(.trailing, pad)
                .opacity(g)
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("\(m.name), climb settings")
    }

    /// The way back: a printed "Esc" beside the close mark (Esc and a click on the map work too).
    private var closeMark: some View {
        Button { close() } label: {
            HStack(spacing: 7) {
                Text("Esc").formLabel(size: 10.5)
                Image(systemName: "xmark")
                    .font(.system(size: 11.5, weight: .bold))
                    .foregroundStyle(PlanForm.pencil)
                    .frame(width: 28, height: 28)
                    .overlay(RoundedRectangle(cornerRadius: 14, style: .circular).stroke(PlanForm.rule, lineWidth: 1))
            }
            .contentShape(Rectangle())
        }
        .buttonStyle(FocusMarkStyle(outsetX: 4, outsetY: 2))
        .keyboardShortcut(.cancelAction)
        .help("Close (Esc)")
        .accessibilityLabel("Close the poster")
    }

    @ViewBuilder private func form(_ m: Mountain, compact: Bool) -> some View {
        @Bindable var model = model
        let f = PeakFacts(mountain: m, look: model.look)
        let fits = m.minutes == model.plan.minutes
        let titleSize: CGFloat = compact ? 30 : 36
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 7) {
                FlagView(code: m.countryCode, height: 11)
                Text("\(m.country) · \(m.trail.name)")
                    .formLabel(size: 10.5)
                    .lineLimit(1)
            }
            .padding(.trailing, 76)
            Text(m.name)
                .font(Typo.poster(titleSize))
                .tracking(Typo.posterTracking(titleSize))
                .foregroundStyle(PlanForm.ink)
                .lineLimit(1)
                .minimumScaleFactor(0.6)
                .padding(.top, compact ? 2 : 4)
                .padding(.trailing, 64)
            if !compact { Spacer(minLength: 12) } else { Spacer(minLength: 4) }
            VStack(spacing: 0) {
                FormRow(label: "Task", firm: taskFocused, compact: compact) {
                    TextField("", text: $model.task,
                              prompt: Text("Today I'm working on…").foregroundStyle(PlanForm.pencil.opacity(0.8)))
                        .textFieldStyle(.plain)
                        .font(Typo.body(13.5, .medium))
                        .foregroundStyle(PlanForm.ink)
                        .focused($taskFocused)
                        .accessibilityLabel("Task")
                }
                FormRow(label: "Minutes", compact: compact) {
                    // The plan's length, circled as on the Expedition's sheet. Choosing a length
                    // follows the Expedition's rule (the plan may move to a peak of that length);
                    // the panel keeps this peak, and Begin plans its own length.
                    ViewThatFits(in: .horizontal) {
                        HStack(alignment: .firstTextBaseline, spacing: 10) {
                            minuteChoices
                            if !fits { minutesNote(m) }
                        }
                        minuteChoices
                    }
                    // The focus snapshot shows ONE focused control (Begin): the circled length keeps
                    // its plain ink ring, as on the plan sheet, so selection never reads as focus.
                }
                FormRow(label: "Set off", compact: compact) {
                    // The six words stay whole; the rings' air narrows before anything is cut.
                    ViewThatFits(in: .horizontal) {
                        setOffChoices(m, spacing: 5)
                        setOffChoices(m, spacing: 2)
                        setOffChoices(m, spacing: 0)
                    }
                    // At least 12 pt of air between the last ring ("Night") and the rule's right end.
                    .padding(.trailing, 12)
                }
                if SeasonRule.applies(to: m) {
                    FormRow(label: "Season", compact: compact) {
                        CircledChoices(items: LookControls.seasonChoices(m), selection: model.look.shownSeason(for: m),
                                       spacing: 6, title: "Season", focusMarks: true) { s in
                            var look = model.look
                            look.season = s == SeasonRule.typical(for: m) ? nil : s
                            model.look = look
                        }
                        .padding(.leading, -7)
                    }
                } else {
                    // No choice here, but the line stays: every panel keeps the same four ruled rows
                    // (no ~40 pt gaps of free paper), and the note says why there is nothing to circle.
                    FormRow(label: "Season", compact: compact) {
                        Text(Self.seasonNote(m))
                            .font(Typo.body(12))
                            .foregroundStyle(PlanForm.pencil)
                            .lineLimit(1)
                            .minimumScaleFactor(0.85)
                            .accessibilityLabel("Season: \(Self.seasonNote(m))")
                    }
                }
            }
            .padding(.top, 0)
            if compact {
                Spacer(minLength: 4)
                compactReadout(f)
                Spacer(minLength: 4)
            } else {
                Spacer(minLength: 12)
                readout(f)
                Spacer(minLength: 12)
            }
            HStack(alignment: .center, spacing: 14) {
                Text(PlanForm.coordinates(m))
                    .font(Typo.body(10.5, .medium))
                    .monospacedDigit()
                    .foregroundStyle(PlanForm.pencil)
                    .lineLimit(1)
                    .minimumScaleFactor(0.8)
                Spacer(minLength: 8)
                // Begin as on the plan sheet: the form's one accent, a flat accent block with ink
                // type (ink on the accent 4.8:1; cream on it read 2.5:1).
                Button { begin(m) } label: {
                    HStack(spacing: 7) {
                        Text(fits ? "Begin" : "Begin · \(m.minutes) min").font(Typo.body(14, .bold))
                        Image(systemName: "arrow.right").font(.system(size: 11, weight: .heavy))
                    }
                    .foregroundStyle(PlanForm.ink)
                    .padding(.horizontal, 20)
                    .frame(height: compact ? 36 : 38)
                    .background(Rectangle().fill(Palette.accent))
                    .fixedSize()
                    .contentShape(Rectangle())
                }
                .buttonStyle(FocusMarkStyle(outsetX: 5, outsetY: 5, radius: 3, preview: model.snapshotPosterFocus))
                .keyboardShortcut(.defaultAction)
                .help("Begin the climb (Return)")
                .accessibilityLabel("Begin the climb of \(m.name)")
                // Room for the focus keyline: it ends on the rules' right end, not past the column.
                .padding(.trailing, 5)
            }
        }
    }

    private func setOffChoices(_ m: Mountain, spacing: CGFloat) -> some View {
        CircledChoices(items: LookControls.timeChoices(m), selection: model.look.timeOfDay, spacing: spacing,
                       title: "Set off", focusMarks: true) { t in
            var look = model.look
            look.timeOfDay = t
            model.look = look
        }
        .padding(.leading, -7)
    }

    /// The six lengths, the plan's circled; choosing one is the Expedition's `selectDuration`.
    private var minuteChoices: some View {
        CircledChoices(items: Durations.all.map { .init(id: $0, label: "\($0)", help: "\($0) minutes", spoken: "\($0) minutes") },
                       selection: model.plan.minutes, spacing: 6, title: "Minutes", focusMarks: true) { model.selectDuration($0) }
            .padding(.leading, -7)
    }

    /// Why a peak has no season choice (SeasonRule's reasons, in plain words).
    static func seasonNote(_ m: Mountain) -> String {
        let lat = abs(m.lat)
        if lat < 23.5 { return "the same all year in the tropics" }
        if lat > 66 { return "the same all year past the polar circle" }
        if m.biome == "desert" { return "the same all year in the desert" }
        return "the same all year on the ice"
    }

    /// When the plan's length is not this peak's: a pencil note naming the peak's own length.
    private func minutesNote(_ m: Mountain) -> some View {
        Text("this climb takes \(m.minutes) min")
            .font(Typo.body(12))
            .foregroundStyle(PlanForm.pencil)
            .lineLimit(1)
            .fixedSize()
    }

    /// The minimum window's readout: the same four numbers on one ruled line, labels inline.
    private func compactReadout(_ f: PeakFacts) -> some View {
        // Equal gaps between the four pairs (equal-width cells left uneven gaps: 26, 27, 44 px).
        let cells = [("Summit", f.summit), ("Climb", f.gain), ("Set off", f.setOff), ("Top", f.topMarked)]
        return HStack(alignment: .firstTextBaseline, spacing: 0) {
            ForEach(Array(cells.enumerated()), id: \.offset) { i, c in
                if i > 0 { Spacer(minLength: 10) }
                HStack(alignment: .firstTextBaseline, spacing: 6) {
                    Text(c.0).formLabel()
                    Text(c.1)
                        .font(Typo.body(13.5, .semibold))
                        .monospacedDigit()
                        .foregroundStyle(PlanForm.ink)
                        .lineLimit(1)
                }
                .fixedSize()
            }
        }
        .accessibilityElement(children: .combine)
    }

    /// The peak's numbers as a printed readout above Begin: four small labels over figures.
    /// Set off and top follow the circled set-off time.
    private func readout(_ f: PeakFacts) -> some View {
        HStack(alignment: .top, spacing: 0) {
            readoutCell("Summit", f.summit)
            readoutCell("Climb", f.gain)
            readoutCell("Set off", f.setOff)
            // "+1" when the climb tops out after midnight, as on the plan sheet.
            readoutCell("Top", f.topMarked)
        }
        .accessibilityElement(children: .combine)
    }

    private func readoutCell(_ label: String, _ value: String) -> some View {
        VStack(alignment: .leading, spacing: 3) {
            Text(label).formLabel()
            Text(value)
                .font(Typo.body(17, .semibold))
                .monospacedDigit()
                .foregroundStyle(PlanForm.ink)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    /// Begin: plan this peak (its length too) and open the same permit as the Expedition's Begin.
    private func begin(_ m: Mountain) {
        if m.minutes != model.plan.minutes { model.selectDuration(m.minutes) }
        model.selectPeak(m.id)
        model.poster = nil
        model.openPermitForPlan()
    }

    private func close() {
        withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.4))) {
            shown = false
            model.poster = nil
        }
    }
}
