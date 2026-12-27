import SummitCore
import SwiftUI

/// Expedition: the scene first. One paper card holds the plan (task, time,
/// peak, and when to set off and in which season); the peaks of the chosen time
/// sit along the bottom as flag chips. The scene previews the set-off time and
/// season at once (SceneHost crossfades).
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
            // A flat band of shade under the chips keeps them readable on bright skies.
            LinearGradient(colors: [.clear, .black.opacity(0.22)], startPoint: .top, endPoint: .bottom)
                .frame(height: 150)
                .frame(maxHeight: .infinity, alignment: .bottom)
                .allowsHitTesting(false)

            VStack(alignment: .leading, spacing: 18) {
                Spacer(minLength: TopBar.height + 12)
                PlanCard()
                PeakChipsRow()
            }
            .padding(.horizontal, 36)
            .padding(.bottom, 26)
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
    }
}

/// The paper card with the whole plan.
struct PlanCard: View {
    @Environment(AppModel.self) private var model
    @FocusState private var taskFocused: Bool

    var body: some View {
        @Bindable var model = model
        let m = model.planMountain
        let facts = m.map { PeakFacts(mountain: $0, look: model.look) }
        PaperCard(padding: 24) {
            VStack(alignment: .leading, spacing: 0) {
                // Task first: what the climb is for.
                Text("Today I'm working on").kickerStyle()
                TextField("", text: $model.task, prompt: Text("Write the task you want to finish").foregroundStyle(Palette.muted.opacity(0.7)))
                    .textFieldStyle(.plain)
                    .font(Typo.body(17, .medium))
                    .foregroundStyle(Palette.ink)
                    .focused($taskFocused)
                    .padding(.vertical, 8)
                    .overlay(alignment: .bottom) {
                        Rectangle()
                            .fill(taskFocused ? Palette.accent : Palette.rule)
                            .frame(height: taskFocused ? 2 : 1.2)
                            .animation(Motion.quick, value: taskFocused)
                    }
                    .padding(.bottom, 18)

                HStack(alignment: .center, spacing: 12) {
                    Text("For").kickerStyle()
                    DurationPicker(options: Durations.all, selection: Binding(
                        get: { model.plan.minutes },
                        set: { model.selectDuration($0) }
                    ), showUnit: true)
                }
                .padding(.bottom, 20)

                if let m, let facts {
                    HStack(spacing: 7) {
                        FlagView(code: m.countryCode, height: 11)
                        Text(facts.countryTrail).kickerStyle(size: 10.5).lineLimit(1)
                    }
                    Text(m.name)
                        .font(Typo.poster(44))
                        .tracking(Typo.posterTracking(44))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .minimumScaleFactor(0.6)
                        .padding(.top, 2)
                        .contentTransition(.opacity)
                        .id(m.id)
                        .transition(.asymmetric(insertion: .offset(y: 8).combined(with: .opacity), removal: .opacity))
                    HStack(spacing: 0) {
                        StatCell(value: facts.summit, caption: "Summit")
                        Spacer(minLength: 8)
                        StatCell(value: facts.gain, caption: "Climb")
                        Spacer(minLength: 8)
                        StatCell(value: facts.setOff, caption: "Set off")
                        Spacer(minLength: 8)
                        StatCell(value: facts.top, caption: "Top")
                    }
                    .padding(.top, 12)
                    .padding(.bottom, 16)
                    LookControls(mountain: m, look: $model.look)
                        .padding(.bottom, 20)
                }

                Button {
                    model.openPermitForPlan()
                } label: {
                    HStack(spacing: 8) {
                        Text("Begin the climb")
                        Image(systemName: "arrow.right").font(.system(size: 12, weight: .bold))
                    }
                }
                .buttonStyle(FilledButtonStyle())
                .keyboardShortcut(.defaultAction)
                .disabled(m == nil)
            }
        }
        .frame(width: 440)
    }
}

/// The peaks of the chosen time as flag chips. Clicking one changes the peak, never the time.
struct PeakChipsRow: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        VStack(alignment: .leading, spacing: 8) {
            Text("\(model.plan.minutes)-minute climbs")
                .kickerStyle(.white.opacity(0.92), size: 10.5)
                .shadow(color: .black.opacity(0.3), radius: 0, x: 0, y: 1)
                .contentTransition(.numericText())
            ScrollView(.horizontal) {
                HStack(spacing: 7) {
                    ForEach(peaks) { e in
                        PeakChip(name: e.name, countryCode: e.countryCode, selected: e.id == model.plan.peakID) {
                            withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(e.id) }
                        }
                        .transition(.opacity.combined(with: .scale(scale: 0.92)))
                    }
                }
                .padding(.vertical, 2)
            }
            .scrollIndicators(.never)
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: model.plan.minutes)
    }
}
