import SummitCore
import SummitScene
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
    /// Opt-in: the stamp's lettering in the caption's print ink (legible on any backdrop); the rings
    /// and glyph keep the accent. nil = the logbook stamp, unchanged.
    var printInk: Color? = nil
    /// Opt-in: a faint disc of the wash colour inside the rings, so the lettering holds over busy art.
    var disc: Color? = nil

    var body: some View {
        let ink = summited ? Palette.accentDeep : Palette.muted
        ZStack {
            if let disc { Circle().fill(disc).padding(size * 0.07) }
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
            .foregroundStyle(printInk ?? ink)
        }
        .frame(width: size, height: size)
        .opacity(printInk == nil ? 0.9 : 1)
        .rotationEffect(.degrees(angle))
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(summited ? "Summit" : "Turned back") stamp, \(name)")
    }
}

/// The end of a climb: the summit scene, the stamp landing, and what's next.
struct SummitView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.sceneLibraries) private var libs
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var stamped = false
    var stampedInitially = false

    var body: some View {
        if let e = model.celebrated {
            GeometryReader { geo in
            let winSize = geo.size
            let m = model.mountain(e.mountainId) ?? model.lastClimbed
            let look = model.look(of: e)
            let tone = m.flatMap { mm in
                BackdropTone.of(mountain: mm, library: libs.library, assets: libs.assets, progress: 1,
                                hourShift: look.hourShift(for: mm), season: look.season(for: mm), focusX: 0.7,
                                size: winSize, captionWidth: 640, captionTop: 330)
            }
            let light = tone?.light ?? (m.map { ClimbView.lightSky(hour: look.hour($0, at: 1)) } ?? false)
            // Keep the title, stamp and every line clear of the backdrop's strong horizontal edges (the
            // lake shore): lift the caption and/or open the gap under the title. Bands = glyph boxes in
            // points above the caption's foot, measured on the snapshots.
            let place = ClimbCaption.placement(edges: tone?.edges ?? [],
                                               low: [(10, 24), (64, 100), (129, 140)], mid: [],
                                               top: [(143, 255), (263, 272)], splitMax: 60, dropMax: 0)
            let print: Color = light ? Palette.ink : .white
            let quiet: Color = light ? Palette.ink : .white.opacity(0.92)
            ZStack(alignment: .bottomLeading) {
                if let m {
                    SceneHost(mountain: m, progress: 1, now: model.now, focusX: 0.7, look: model.look(of: e))
                        .ignoresSafeArea()
                } else {
                    Palette.ink2.ignoresSafeArea()
                }
                // The same printed poster foot as the climb (edgeless, no box, no blur).
                PosterWash.foot(light: light, strength: tone?.strength)
                    .frame(height: 420)
                    .mask(PosterWash.footReach)
                    .frame(maxHeight: .infinity, alignment: .bottom)
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                HStack(alignment: .bottom, spacing: 28) {
                    VStack(alignment: .leading, spacing: 0) {
                        Text("Summit reached")
                            .font(Typo.display(14, .semibold))
                            .textCase(.uppercase)
                            .tracking(2.2)
                            .foregroundStyle(quiet)
                        HStack(alignment: .center, spacing: 22) {
                            Text(e.name)
                                .font(Typo.display(84, .bold))
                                .foregroundStyle(print)
                                .lineLimit(1)
                                .minimumScaleFactor(0.5)
                            // The summit stamp lands beside the title, like a stamp on a poster.
                            SummitStamp(name: e.name, elevation: e.elevation, date: Date(timeIntervalSince1970: e.endedAt / 1000), size: 112,
                                        printInk: print, disc: (light ? Palette.paper : Palette.ink).opacity(0.55))
                                .scaleEffect(stamped ? 1 : 1.7)
                                .opacity(stamped ? 1 : 0)
                                .animation(Motion.respecting(reduceMotion, .spring(response: 0.3, dampingFraction: 0.55)), value: stamped)
                        }
                        .padding(.top, -4)
                        .padding(.bottom, place.split)
                        if let task = e.task {
                            HStack(alignment: .firstTextBaseline, spacing: 8) {
                                Image(systemName: "checkmark").font(.system(size: 12, weight: .bold)).foregroundStyle(Palette.accent)
                                Text(task).font(Typo.body(16, .medium)).foregroundStyle(print).lineLimit(2)
                                    .fixedSize(horizontal: false, vertical: true)
                            }
                            .frame(maxWidth: 460, alignment: .leading)
                            .padding(.top, 2)
                        }
                        HStack(spacing: 26) {
                            fact(SummitFormat.minutes(e.minutes), "Focused", print, quiet)
                            fact("+" + SummitFormat.elevation(max(0, (e.reachedElevation ?? e.elevation) - (e.startElevation ?? 0))) + " m", "Climbed", print, quiet)
                            fact(e.gameTime ?? "--:--", "At the top", print, quiet)
                        }
                        .padding(.top, 16)
                        HStack(alignment: .firstTextBaseline, spacing: 26) {
                            // Printed like Hold to turn back: words, an accent arrow and a 2 pt accent rule.
                            Button {
                                model.dismissSummit(goTo: model.menu == .atlas ? .atlas : .expedition)
                            } label: {
                                HStack(spacing: 7) {
                                    Text("Plan the next climb")
                                        .font(Typo.display(14, .semibold))
                                        .textCase(.uppercase)
                                        .tracking(1.6)
                                        .foregroundStyle(print)
                                    Image(systemName: "arrow.right")
                                        .font(.system(size: 12, weight: .bold))
                                        .foregroundStyle(Palette.accent)
                                }
                                .padding(.vertical, 6)
                                .overlay(alignment: .bottom) { Rectangle().fill(Palette.accent).frame(height: 2) }
                                .contentShape(Rectangle())
                            }
                            .buttonStyle(PressableStyle())
                            .keyboardShortcut(.defaultAction)
                            Button {
                                model.dismissSummit(goTo: .logbook)
                            } label: {
                                Text("Open the logbook")
                                    .font(Typo.display(14, .semibold))
                                    .textCase(.uppercase)
                                    .tracking(1.6)
                                    .foregroundStyle(print)
                                    .padding(.vertical, 6)
                                    .overlay(alignment: .bottom) { Rectangle().fill(print.opacity(0.55)).frame(height: 1) }
                                    .contentShape(Rectangle())
                            }
                            .buttonStyle(PressableStyle())
                            Text("Stamped into your logbook.")
                                .font(Typo.body(12.5, .semibold))
                                .foregroundStyle(quiet)
                        }
                        .padding(.top, 14)
                        .overlay(alignment: .top) { Rectangle().fill(print.opacity(0.4)).frame(height: 1) }
                        .padding(.top, 14)
                    }
                    .shadow(color: light ? .white.opacity(0.3) : .black.opacity(0.28), radius: 0, x: 0, y: 1)
                }
                .padding(.leading, 44)
                .padding(.bottom, 30 + place.lift)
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

    private func fact(_ value: String, _ caption: String, _ print: Color, _ quiet: Color) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(value).font(Typo.display(22, .semibold)).monospacedDigit().foregroundStyle(print)
            Text(caption).font(Typo.display(12, .semibold)).textCase(.uppercase).tracking(1.3).foregroundStyle(quiet)
        }
        .accessibilityElement(children: .combine)
    }
}
