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

    var body: some View {
        let ink = summited ? Palette.accentDeep : Palette.muted
        ZStack {
            Circle().strokeBorder(ink, lineWidth: size * 0.035)
            Circle().strokeBorder(ink, lineWidth: size * 0.012).padding(size * 0.07)
            VStack(spacing: size * 0.012) {
                Text(summited ? "Summit" : "Turned back")
                    .font(Typo.body(size * 0.085, .bold))
                    .tracking(size * 0.018)
                    .textCase(.uppercase)
                MountainGlyph()
                    .fill(ink)
                    .frame(width: size * 0.2, height: size * 0.12)
                    .padding(.vertical, size * 0.01)
                Text(PeakFacts.shortName(name).uppercased())
                    .font(Typo.display(size * (name.count > 12 ? 0.11 : 0.14)))
                    .lineLimit(1)
                    .minimumScaleFactor(0.5)
                    .frame(maxWidth: size * 0.7)
                Text(SummitFormat.elevation(elevation) + " m")
                    .font(Typo.body(size * 0.08, .semibold))
                    .monospacedDigit()
                Text(date.formatted(.dateTime.day().month(.abbreviated).year()))
                    .font(Typo.body(size * 0.07, .medium))
                    .textCase(.uppercase)
            }
            .foregroundStyle(ink)
        }
        .frame(width: size, height: size)
        .opacity(0.9)
        .rotationEffect(.degrees(angle))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(summited ? "Summit" : "Turned back") stamp, \(name)")
    }
}

/// The end of a climb: the summit scene, the stamp landing, and what's next.
struct SummitView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var stamped = false
    var stampedInitially = false

    var body: some View {
        if let e = model.celebrated {
            let m = model.mountain(e.mountainId) ?? model.lastClimbed
            ZStack(alignment: .leading) {
                if let m {
                    SceneHost(mountain: m, progress: 1, now: model.now, focusX: 0.7, look: model.look(of: e))
                        .ignoresSafeArea()
                } else {
                    Palette.ink2.ignoresSafeArea()
                }
                Palette.ink.opacity(0.10).ignoresSafeArea()
                PaperCard(padding: 34) {
                    VStack(spacing: 0) {
                        SummitStamp(name: e.name, elevation: e.elevation, date: Date(timeIntervalSince1970: e.endedAt / 1000), size: 132)
                            .scaleEffect(stamped ? 1 : 1.7)
                            .opacity(stamped ? 1 : 0)
                            .animation(Motion.respecting(reduceMotion, .spring(response: 0.3, dampingFraction: 0.55)), value: stamped)
                        Text("Summit reached").kickerStyle(Palette.accentDeep, size: 11.5).padding(.top, 18)
                        Text(e.name)
                            .font(Typo.display(46))
                            .foregroundStyle(Palette.ink)
                            .lineLimit(1)
                            .minimumScaleFactor(0.6)
                            .padding(.top, 4)
                        if let task = e.task {
                            HStack(spacing: 8) {
                                Image(systemName: "checkmark.circle.fill").foregroundStyle(Palette.good)
                                Text(task).font(Typo.body(15, .medium)).foregroundStyle(Palette.ink).lineLimit(2)
                            }
                            .padding(.top, 8)
                        }
                        HStack(spacing: 34) {
                            StatCell(value: SummitFormat.minutes(e.minutes), caption: "Focused")
                            StatCell(value: "+" + SummitFormat.elevation(max(0, (e.reachedElevation ?? e.elevation) - (e.startElevation ?? 0))) + " m", caption: "Climbed")
                            StatCell(value: e.gameTime ?? "--:--", caption: "At the top")
                        }
                        .padding(.top, 20)
                        Text("Stamped into your logbook.")
                            .font(Typo.body(13))
                            .foregroundStyle(Palette.muted)
                            .padding(.top, 20)
                        HStack(spacing: 12) {
                            Button("Open the logbook") { model.dismissSummit(goTo: .logbook) }
                                .buttonStyle(OutlineButtonStyle(height: 44, stretch: true))
                            Button("Plan the next climb") { model.dismissSummit(goTo: model.menu == .atlas ? .atlas : .expedition) }
                                .buttonStyle(FilledButtonStyle(height: 44))
                                .keyboardShortcut(.defaultAction)
                        }
                        .padding(.top, 14)
                    }
                    .frame(width: 420)
                }
                .padding(.leading, 56)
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
}
