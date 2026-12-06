import SummitCore
import SwiftUI

/// The climb: the live scene, with a paper trail card holding the task, the
/// altitude, the time left and the in-game clock.
struct ClimbView: View {
    @Environment(AppModel.self) private var model
    @State private var rulesOpen = false

    var body: some View {
        if let s = model.session, let m = model.climbMountain {
            let p = model.progress()
            ZStack(alignment: .bottomLeading) {
                SceneHost(mountain: m, progress: p, now: model.now, focusX: 0.64, look: model.climbLook)
                    .ignoresSafeArea()
                HStack {
                    Wordmark(color: .white)
                        .shadow(color: .black.opacity(0.25), radius: 0, x: 0, y: 1)
                    Spacer()
                    Button {
                        rulesOpen = true
                    } label: {
                        Label("Block more", systemImage: "plus.circle")
                            .font(Typo.body(13, .semibold))
                            .foregroundStyle(.white)
                            .padding(.horizontal, 14)
                            .frame(height: 32)
                            .background(Capsule().fill(Palette.glass))
                    }
                    .buttonStyle(PressableStyle())
                    .help("Add sites or apps to the blocklist. Nothing can be removed until the summit.")
                }
                .padding(.leading, TopBar.leading)
                .padding(.trailing, 24)
                .frame(height: TopBar.height)
                .frame(maxHeight: .infinity, alignment: .top)

                TrailCard(session: s, mountain: m, progress: p)
                    .padding(.leading, 36)
                    .padding(.bottom, 32)
            }
            .sheet(isPresented: $rulesOpen) {
                VStack(spacing: 0) {
                    RulesView(compact: true)
                    HStack {
                        Spacer()
                        Button("Done") { rulesOpen = false }
                            .buttonStyle(FilledButtonStyle(fill: Palette.ink, height: 34, font: Typo.body(13, .semibold)))
                            .frame(width: 110)
                            .keyboardShortcut(.defaultAction)
                    }
                    .padding(16)
                    .background(Palette.sand)
                }
                .frame(width: 900, height: 640)
            }
        }
    }
}

/// The paper card on the climb.
struct TrailCard: View {
    @Environment(AppModel.self) private var model
    var session: Session
    var mountain: Mountain
    var progress: Double

    var body: some View {
        let pos = mountain.trail.position(at: progress)
        let hour = model.climbHour(mountain, at: progress)
        let next = mountain.trail.nextCamp(after: progress)
        let left = session.remainingMs(at: model.now.timeIntervalSince1970 * 1000)
        PaperCard(padding: 24) {
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 7) {
                    FlagView(code: mountain.countryCode, height: 11)
                    Text("\(mountain.name) · \(mountain.trail.name)").kickerStyle(size: 10.5).lineLimit(1)
                }
                if let task = session.task {
                    Text(task)
                        .font(Typo.body(17, .medium))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(2)
                        .padding(.top, 10)
                }
                HStack(alignment: .firstTextBaseline, spacing: 4) {
                    Text(SummitFormat.elevation(pos?.elevation ?? mountain.elevation))
                        .font(Typo.display(64))
                        .monospacedDigit()
                        .foregroundStyle(Palette.ink)
                        .contentTransition(.numericText(value: pos?.elevation ?? 0))
                    Text("m").font(Typo.display(24, .semibold)).foregroundStyle(Palette.muted)
                }
                .padding(.top, 8)
                Text(next.map { "Next: \($0.name), \(SummitFormat.elevation($0.elevation)) m" } ?? "The final push to the summit")
                    .font(Typo.body(13))
                    .foregroundStyle(Palette.muted)
                    .lineLimit(1)
                TrailProgress(mountain: mountain, progress: progress)
                    .frame(height: 16)
                    .padding(.top, 16)
                HStack(spacing: 0) {
                    StatCell(value: SummitFormat.remaining(left), caption: "Time left", valueFont: Typo.body(22, .semibold))
                    Spacer()
                    StatCell(value: SummitFormat.clock(hour), caption: "Local time", valueFont: Typo.body(22, .semibold))
                    Spacer()
                    StatCell(value: SummitFormat.elevation(mountain.elevation) + " m", caption: "Summit", valueFont: Typo.body(22, .semibold))
                }
                .padding(.top, 14)
                Divider().overlay(Palette.rule).padding(.vertical, 14)
                HStack(spacing: 8) {
                    Image(systemName: "lock.fill").font(.system(size: 11, weight: .semibold)).foregroundStyle(Palette.accentDeep)
                    Text(blockedSummary)
                        .font(Typo.body(12.5))
                        .foregroundStyle(Palette.muted)
                        .lineLimit(2)
                    Spacer(minLength: 8)
                    HoldButton(title: "Hold to turn back", duration: 1.4) { model.turnBack() }
                }
            }
        }
        .frame(width: 420)
    }

    private var blockedSummary: String {
        let sites = model.blocklist.count, apps = model.appBlocklist.count
        let s = sites == 1 ? "1 site" : "\(sites) sites"
        let a = apps == 1 ? "1 app" : "\(apps) apps"
        return "\(s) and \(a) stay blocked until the summit."
    }
}

/// A thin trail bar: walked part in accent, camps as ticks, the hiker on it.
struct TrailProgress: View {
    var mountain: Mountain
    var progress: Double
    /// The unwalked rail (lighter on dark backgrounds such as the trail-closed panel).
    var rail: Color = Palette.rule
    /// Camps not yet reached.
    var campAhead: Color = Palette.muted.opacity(0.6)

    var body: some View {
        GeometryReader { g in
            let w = g.size.width, mid = g.size.height / 2
            ZStack(alignment: .leading) {
                Capsule().fill(rail).frame(height: 4)
                Capsule().fill(Palette.accent).frame(width: max(4, w * progress), height: 4)
                ForEach(Array(mountain.trail.camps.enumerated()), id: \.offset) { _, c in
                    Rectangle()
                        .fill(c.t <= progress ? Palette.accentDeep : campAhead)
                        .frame(width: 2, height: 10)
                        .position(x: max(1, min(w - 1, w * c.t)), y: mid)
                }
                HikerDot(size: 13).position(x: max(6, min(w - 6, w * progress)), y: mid)
            }
        }
        .animation(.linear(duration: 1), value: progress)
        .accessibilityElement()
        .accessibilityLabel("Trail progress \(Int(progress * 100)) percent")
    }
}

/// Press and hold to confirm: an accent fill sweeps across the inside of the
/// button (within its border, square-edged so it never bulges) and the label
/// turns white where the fill has reached.
struct HoldButton: View {
    var title: String
    var duration: Double
    var action: () -> Void
    /// Snapshot hook: draws the fill at this fraction instead of the live press.
    var previewProgress: CGFloat? = nil
    @State private var progress: CGFloat = 0

    private let border: CGFloat = 1.2
    private var shape: RoundedRectangle { RoundedRectangle(cornerRadius: 9, style: .continuous) }

    var body: some View {
        let p = previewProgress ?? progress
        label(Palette.ink)
            .padding(.horizontal, 12)
            .frame(height: 32)
            .overlay {
                GeometryReader { g in
                    ZStack(alignment: .leading) {
                        Rectangle().fill(Palette.accent)
                        // The same label in white, the full button wide, revealed by the fill.
                        label(.white).frame(width: g.size.width, height: g.size.height)
                    }
                    .frame(width: g.size.width * p, height: g.size.height, alignment: .leading)
                    .clipped()
                }
                .clipShape(shape.inset(by: border))
                .allowsHitTesting(false)
            }
            .overlay(shape.strokeBorder(p > 0 ? Palette.accent : Palette.ink.opacity(0.25), lineWidth: border))
            .contentShape(shape)
            .onLongPressGesture(minimumDuration: duration) {
                action()
            } onPressingChanged: { pressing in
                withAnimation(pressing ? .linear(duration: duration) : Motion.quick) { progress = pressing ? 1 : 0 }
            }
            .accessibilityAddTraits(.isButton)
            .accessibilityAction { action() }
    }

    private func label(_ color: Color) -> some View {
        Text(title)
            .font(Typo.body(12.5, .semibold))
            .foregroundStyle(color)
            .lineLimit(1)
            .fixedSize()
    }
}
