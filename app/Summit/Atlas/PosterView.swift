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
        // The art takes about 56% of the panel (52% in the minimum window, so the six set-off
        // choices fit on one ruled line), 16:9, and never more than half the window's height.
        var artW = ((width - pad * 2) * (compact ? 0.52 : 0.56)).rounded()
        let maxH = (size.height * 0.5).rounded()
        if artW * 9 / 16 > maxH { artW = (maxH * 16 / 9).rounded() }
        let art = CGSize(width: artW, height: (artW * 9 / 16).rounded())
        let h = art.height + pad * 2
        return (CGRect(x: lead, y: size.height - bottom - h, width: width, height: h), art, compact)
    }

    var body: some View {
        GeometryReader { geo in
            let l = Self.layout(in: geo.size)
            ZStack(alignment: .topLeading) {
                // The map above stays readable under a light ink veil; a click there closes.
                Palette.ink.opacity(shown ? 0.24 : 0)
                    .contentShape(Rectangle())
                    .onTapGesture { close() }
                    .accessibilityHidden(true)
                if let m = model.mountain(id) {
                    panel(m, l)
                        .frame(width: l.panel.width, height: l.panel.height)
                        .offset(x: l.panel.minX, y: l.panel.minY)
                }
            }
            .frame(width: geo.size.width, height: geo.size.height, alignment: .topLeading)
        }
        .onAppear {
            if reduceMotion { shown = true } else { withAnimation(.smooth(duration: 0.38)) { shown = true } }
        }
    }

    // MARK: Panel

    private func panel(_ m: Mountain, _ l: (panel: CGRect, art: CGSize, compact: Bool)) -> some View {
        let pad: CGFloat = 16
        return ZStack(alignment: .topLeading) {
            // The paper: flat, crisp edge, a print shadow offset down-right (no blur).
            FormPaper()
                .opacity(shown ? 1 : 0)
            HStack(alignment: .top, spacing: l.compact ? 24 : 28) {
                ScaledScene(renderSize: l.art, scene: SceneHost(mountain: m, progress: 0, look: model.look))
                    .frame(width: l.art.width, height: l.art.height)
                    .clipShape(RoundedRectangle(cornerRadius: 3, style: .continuous))
                    .posterMatch(m.id, in: reduceMotion ? nil : posterNS)
                    .accessibilityLabel("Poster of \(m.name)")
                form(m, compact: l.compact)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
                    .opacity(shown ? 1 : 0)
                    .offset(x: shown || reduceMotion ? 0 : -10)
            }
            .padding(pad)
            closeMark
                .frame(maxWidth: .infinity, alignment: .topTrailing)
                .padding(.top, 10)
                .padding(.trailing, 10)
                .opacity(shown ? 1 : 0)
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("\(m.name), climb settings")
    }

    private var closeMark: some View {
        Button { close() } label: {
            Image(systemName: "xmark")
                .font(.system(size: 11.5, weight: .bold))
                .foregroundStyle(PlanForm.pencil)
                .frame(width: 28, height: 28)
                .overlay(RoundedRectangle(cornerRadius: 14, style: .circular).stroke(PlanForm.rule, lineWidth: 1))
                .contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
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
            .padding(.trailing, 36)
            Text(m.name)
                .font(Typo.poster(titleSize))
                .tracking(Typo.posterTracking(titleSize))
                .foregroundStyle(PlanForm.ink)
                .lineLimit(1)
                .minimumScaleFactor(0.6)
                .padding(.top, compact ? 2 : 4)
                .padding(.trailing, 30)
            Text("\(f.summit) summit · \(f.gain) climb · set off \(f.setOff) · top \(f.top)")
                .font(Typo.body(compact ? 11.5 : 12.5, .medium))
                .monospacedDigit()
                .foregroundStyle(PlanForm.pencil)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
                .padding(.top, 2)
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
                    HStack(alignment: .firstTextBaseline, spacing: 8) {
                        Text("\(m.minutes)")
                            .font(Typo.body(13.5, .semibold))
                            .monospacedDigit()
                            .foregroundStyle(PlanForm.ink)
                        Text(fits ? "fits your \(model.plan.minutes)-minute plan" : "your plan is \(model.plan.minutes) min")
                            .font(Typo.body(12))
                            .foregroundStyle(PlanForm.pencil)
                            .lineLimit(1)
                    }
                    .accessibilityElement(children: .combine)
                    .accessibilityLabel("Minutes: \(m.minutes)")
                }
                FormRow(label: "Set off", compact: compact) {
                    // If the six words do not fit the line, the first one shortens to "Real".
                    ViewThatFits(in: .horizontal) {
                        setOffChoices(m, LookControls.timeChoices(m))
                        setOffChoices(m, LookControls.timeChoices(m).map { i in
                            var i = i
                            if i.id == .real { i.label = "Real" }
                            return i
                        })
                    }
                }
                if SeasonRule.applies(to: m) {
                    FormRow(label: "Season", compact: compact) {
                        CircledChoices(items: LookControls.seasonChoices(m), selection: model.look.shownSeason(for: m),
                                       spacing: 0, title: "Season") { s in
                            var look = model.look
                            look.season = s == SeasonRule.typical(for: m) ? nil : s
                            model.look = look
                        }
                    }
                }
            }
            .padding(.top, compact ? 8 : 14)
            Spacer(minLength: 10)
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
                .buttonStyle(PressableStyle())
                .keyboardShortcut(.defaultAction)
                .help("Begin the climb (Return)")
                .accessibilityLabel("Begin the climb of \(m.name)")
            }
        }
    }

    private func setOffChoices(_ m: Mountain, _ items: [CircledChoices<TimeOfDay>.Item]) -> some View {
        CircledChoices(items: items, selection: model.look.timeOfDay, spacing: 0, title: "Set off") { t in
            var look = model.look
            look.timeOfDay = t
            model.look = look
        }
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
