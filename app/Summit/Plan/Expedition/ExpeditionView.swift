import SummitCore
import SwiftUI

/// Expedition as a travel poster: the scene edge to edge, the peak's name set
/// as a poster title in the lower left, and one small pair of controls (Plan,
/// Begin) in the lower right. Every climb setting lives in a narrow paper rail
/// that Plan (or ⌘P) slides in from the right; the scene stays in view and the
/// summit stays uncovered, and the scene previews every choice at once.
struct ExpeditionView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    /// The plan rail's width (including its inset from the window edge).
    static let railWidth: CGFloat = 336
    static let railInset: CGFloat = 14
    /// The poster's outer margin.
    static let margin: CGFloat = 44

    var body: some View {
        let open = model.planRailOpen
        ZStack(alignment: .bottomLeading) {
            if let m = model.planMountain {
                SceneHost(mountain: m, progress: 0, focusX: 0.66, look: model.look)
                    .id(m.id)
                    .transition(.opacity)
                    .ignoresSafeArea()
            }
            // A flat band of shade along the foot of the poster keeps the white title
            // readable on bright snow and sand (a gradient, never a blur).
            LinearGradient(stops: [.init(color: .clear, location: 0),
                                   .init(color: .black.opacity(0.2), location: 0.5),
                                   .init(color: .black.opacity(0.42), location: 1)],
                           startPoint: .top, endPoint: .bottom)
                .frame(height: 300)
                .frame(maxHeight: .infinity, alignment: .bottom)
                .allowsHitTesting(false)

            PosterTitle()
                .padding(.leading, Self.margin)
                .padding(.bottom, Self.margin - 4)
                .padding(.trailing, open ? Self.railWidth + Self.railInset + 32 : 330)

            if !open {
                PosterControls()
                    .padding(.trailing, Self.margin - 8)
                    .padding(.bottom, Self.margin)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomTrailing)
                    .transition(.opacity.combined(with: .offset(x: reduceMotion ? 0 : 12)))
            } else {
                PlanRail()
                    .frame(width: Self.railWidth)
                    .padding(.top, TopBar.height + 4)
                    .padding([.trailing, .bottom], Self.railInset)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .trailing)
                    .transition(reduceMotion ? .opacity : .move(edge: .trailing).combined(with: .opacity))
                    .zIndex(2)
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
        .animation(Motion.respecting(reduceMotion, Motion.spring), value: open)
    }
}

// MARK: - Poster title

/// The peak's name set like a travel poster's: a tracked kicker (country and
/// route), the name in heavy condensed capitals, a thin rule and a caption line
/// (summit height, climb, length of the ascent, set-off time).
struct PosterTitle: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        if let m = model.planMountain {
            let facts = PeakFacts(mountain: m, look: model.look)
            let size = Self.titleSize(for: m.name)
            // A flat offset print of the block in ink sits under the white type (no blur),
            // so the title reads on pale snow and sand as well as on night skies.
            ZStack(alignment: .topLeading) {
                block(m, facts: facts, size: size, tint: Palette.ink.opacity(0.42))
                    .offset(x: 0, y: 3)
                    .accessibilityHidden(true)
                block(m, facts: facts, size: size, tint: nil)
            }
            .fixedSize()
            .id(m.id)
            .transition(.asymmetric(insertion: .offset(y: 10).combined(with: .opacity), removal: .opacity))
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("\(m.name), \(facts.countryTrail). \(Self.caption(facts: facts, minutes: m.minutes))")
            .accessibilityAddTraits(.isHeader)
        }
    }

    /// The title block, in its own colours or wholly in `tint` (its shadow print).
    private func block(_ m: Mountain, facts: PeakFacts, size: CGFloat, tint: Color?) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            Text(facts.countryTrail)
                .font(Typo.body(12.5, .semibold))
                .textCase(.uppercase)
                .tracking(3.2)
                .foregroundStyle(tint ?? .white.opacity(0.95))
                .lineLimit(1)
                .padding(.bottom, 2)
            Text(m.name.uppercased())
                .font(Typo.display(size, .heavy))
                .tracking(size * 0.035)
                .foregroundStyle(tint ?? .white)
                .lineLimit(1)
                .padding(.bottom, size * 0.04)
            HStack(spacing: 0) {
                Rectangle().fill(tint ?? Palette.accent).frame(width: 34, height: 3)
                Rectangle().fill(tint ?? .white.opacity(0.85)).frame(height: 1)
            }
            .frame(height: 3)
            .padding(.bottom, 11)
            Text(Self.caption(facts: facts, minutes: m.minutes))
                .font(Typo.body(12, .semibold))
                .textCase(.uppercase)
                .tracking(2.2)
                .foregroundStyle(tint ?? .white.opacity(0.95))
                .lineLimit(1)
        }
    }

    /// Big for short names, smaller for long ones, so every name sits on one line
    /// at about the same width.
    static func titleSize(for name: String) -> CGFloat {
        let n = CGFloat(max(4, name.count))
        return min(104, max(52, 640 / (n * 0.5)))
    }

    static func caption(facts: PeakFacts, minutes: Int) -> String {
        "\(facts.summit)   ·   \(facts.gain) climb   ·   \(minutes) min   ·   Set off \(facts.setOff)"
    }
}

// MARK: - Closed-state controls

/// The poster's only controls: Plan (opens the rail) and Begin.
struct PosterControls: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        HStack(spacing: 10) {
            PlanToggle()
            Button {
                model.openPermitForPlan()
            } label: {
                HStack(spacing: 8) {
                    Text("Begin")
                    Text("\(model.plan.minutes) min").fontWeight(.medium).opacity(0.85)
                    Image(systemName: "arrow.right").font(.system(size: 12, weight: .bold))
                }
                .padding(.horizontal, 20)
            }
            .buttonStyle(FilledButtonStyle(height: 42))
            .fixedSize()
            .keyboardShortcut(.defaultAction)
            .disabled(model.planMountain == nil)
            .accessibilityLabel("Begin the \(model.plan.minutes)-minute climb")
        }
    }
}

/// The one control that slides the plan rail in and out (⌘P).
struct PlanToggle: View {
    @Environment(AppModel.self) private var model
    var onPaper = false

    var body: some View {
        let open = model.planRailOpen
        Button {
            model.planRailOpen.toggle()
        } label: {
            HStack(spacing: 8) {
                Image(systemName: open ? "xmark" : "slider.horizontal.3")
                    .font(.system(size: 12, weight: .bold))
                    .frame(width: 14)
                if !onPaper {
                    Text("Plan")
                        .font(Typo.body(14, .semibold))
                    Text("⌘P")
                        .font(Typo.body(11, .medium))
                        .opacity(0.6)
                }
            }
            .foregroundStyle(onPaper ? Palette.ink : .white)
            .padding(.horizontal, onPaper ? 0 : 16)
            .frame(width: onPaper ? 30 : nil, height: onPaper ? 30 : 42)
            .background {
                if onPaper {
                    Circle().fill(Palette.ink.opacity(0.06))
                } else {
                    RoundedRectangle(cornerRadius: 11, style: .continuous).fill(Palette.glass)
                }
            }
            .contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
        .keyboardShortcut("p", modifiers: .command)
        .help(open ? "Hide the plan (⌘P)" : "Show the plan: task, time, peak, set-off time and season (⌘P)")
        .accessibilityLabel(open ? "Hide the climb plan" : "Show the climb plan")
    }
}

// MARK: - The plan rail

/// The narrow paper rail with the whole plan: task, time, peak, set-off time
/// and season, and Begin.
struct PlanRail: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @FocusState private var taskFocused: Bool

    var body: some View {
        @Bindable var model = model
        let m = model.planMountain
        VStack(alignment: .leading, spacing: 0) {
            HStack(alignment: .center) {
                VStack(alignment: .leading, spacing: 1) {
                    Text("Expedition plan").kickerStyle(size: 10.5)
                    Text(m?.name ?? "Choose a peak")
                        .font(Typo.display(24, .bold))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .minimumScaleFactor(0.7)
                        .contentTransition(.opacity)
                }
                Spacer(minLength: 8)
                PlanToggle(onPaper: true)
            }
            .padding(.bottom, 14)
            Rectangle().fill(Palette.rule).frame(height: 1)

            ScrollView(.vertical) {
                VStack(alignment: .leading, spacing: 20) {
                    section("Today I'm working on") {
                        TextField("", text: $model.task,
                                  prompt: Text("The task you want to finish").foregroundStyle(Palette.muted.opacity(0.7)),
                                  axis: .vertical)
                            .textFieldStyle(.plain)
                            .font(Typo.body(15, .medium))
                            .foregroundStyle(Palette.ink)
                            .lineLimit(1...3)
                            .focused($taskFocused)
                            .padding(.vertical, 6)
                            .overlay(alignment: .bottom) {
                                Rectangle()
                                    .fill(taskFocused ? Palette.accent : Palette.rule)
                                    .frame(height: taskFocused ? 2 : 1.2)
                                    .animation(Motion.quick, value: taskFocused)
                            }
                            .accessibilityLabel("Today I'm working on")
                    }
                    section("Climb for") {
                        DurationPicker(options: Durations.all, selection: Binding(
                            get: { model.plan.minutes },
                            set: { model.selectDuration($0) }
                        ), showUnit: true)
                    }
                    section("\(model.plan.minutes)-minute peaks") {
                        FlowLayout(spacing: 6, rowSpacing: 6) {
                            ForEach(model.peaks(for: model.plan.minutes)) { e in
                                PeakChip(name: e.name, countryCode: e.countryCode, selected: e.id == model.plan.peakID, dark: false) {
                                    withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(e.id) }
                                }
                                .transition(.opacity.combined(with: .scale(scale: 0.92)))
                            }
                        }
                        .animation(Motion.respecting(reduceMotion, Motion.standard), value: model.plan.minutes)
                    }
                    if let m {
                        LookControls(mountain: m, look: $model.look, labelsAbove: true)
                    }
                }
                .padding(.vertical, 18)
                .frame(maxWidth: .infinity, alignment: .leading)
            }
            .scrollIndicators(.never)

            Rectangle().fill(Palette.rule).frame(height: 1)
            if let m {
                let facts = PeakFacts(mountain: m, look: model.look)
                HStack(spacing: 0) {
                    StatCell(value: facts.setOff, caption: "Set off")
                    Spacer(minLength: 6)
                    StatCell(value: facts.top, caption: "Top")
                    Spacer(minLength: 6)
                    StatCell(value: facts.gain, caption: "Climb")
                }
                .padding(.vertical, 14)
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
        .padding(.horizontal, 22)
        .padding(.top, 18)
        .padding(.bottom, 20)
        .frame(maxHeight: .infinity, alignment: .top)
        .background {
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(Palette.shadow)
                .offset(x: -5, y: 6)
            RoundedRectangle(cornerRadius: 16, style: .continuous)
                .fill(Palette.paper)
        }
        .background {
            // Escape closes the rail too (⌘P toggles it).
            Button("Hide the plan") { model.planRailOpen = false }
                .keyboardShortcut(.cancelAction)
                .opacity(0)
                .frame(width: 0, height: 0)
                .accessibilityHidden(true)
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Climb plan")
    }

    private func section(_ title: String, @ViewBuilder _ content: () -> some View) -> some View {
        VStack(alignment: .leading, spacing: 9) {
            Text(title).kickerStyle(size: 10.5)
                .contentTransition(.numericText())
            content()
        }
    }
}
