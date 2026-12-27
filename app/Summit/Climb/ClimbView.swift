import SummitCore
import SwiftUI

/// The climb: the live scene, with a paper trail card holding the task, the
/// altitude, the time left and the in-game clock.
struct ClimbView: View {
    @Environment(AppModel.self) private var model
    @State private var rulesOpen = false

    /// Daylight hours in the scene's local time (the sky is light enough for print ink).
    static func lightSky(hour: Double) -> Bool {
        let h = hour.truncatingRemainder(dividingBy: 24)
        let local = h < 0 ? h + 24 : h
        return local >= 7 && local < 18
    }

    var body: some View {
        if let s = model.session, let m = model.climbMountain {
            let p = model.progress()
            ZStack(alignment: .bottomLeading) {
                SceneHost(mountain: m, progress: p, now: model.now, focusX: 0.64, look: model.climbLook)
                    .ignoresSafeArea()
                // A poster foot under the caption: an edgeless wash in the print ink (no box, no
                // blur), fading out toward the right so the art there stays untouched.
                let light = Self.lightSky(hour: model.climbHour(m, at: p))
                PosterWash.foot(light: light)
                    .frame(height: 420)
                    .mask(PosterWash.footReach)
                    .frame(maxHeight: .infinity, alignment: .bottom)
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                // The top line is printed straight on the sky: print ink on a daylight sky,
                // white at night and twilight.
                let topInk = light ? Palette.ink : Color.white
                let topShade = topInk == Palette.ink ? Color.white.opacity(0.25) : Color.black.opacity(0.3)
                HStack {
                    Wordmark(color: topInk)
                        .shadow(color: topShade, radius: 0, x: 0, y: 1)
                    Spacer()
                    Button {
                        rulesOpen = true
                    } label: {
                        HStack(spacing: 6) {
                            Image(systemName: "plus")
                                .font(.system(size: 10.5, weight: .bold))
                            Text("Block more")
                                .font(Typo.display(14, .semibold))
                                .textCase(.uppercase)
                                .tracking(1.6)
                        }
                        .foregroundStyle(topInk)
                        .padding(.vertical, 6)
                        .overlay(alignment: .bottom) {
                            Rectangle().fill(topInk.opacity(0.55)).frame(height: 1)
                        }
                        .shadow(color: topShade, radius: 0, x: 0, y: 1)
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(PressableStyle())
                    .help("Add sites or apps to the blocklist. Nothing can be removed until the summit.")
                }
                .padding(.leading, TopBar.leading)
                .padding(.trailing, 32)
                .frame(height: TopBar.height)
                .frame(maxHeight: .infinity, alignment: .top)

                ClimbCaption(session: s, mountain: m, progress: p, light: light)
                    .padding(.leading, 44)
                    .padding(.bottom, 30)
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

/// Edgeless washes for type printed straight on the art (linear gradients in the print ink,
/// no blur, no box).
enum PosterWash {
    /// Night: the print ink under white type. Day: the paper colour under print-ink type.
    static func foot(light: Bool) -> LinearGradient {
        let c = light ? Palette.paper : Palette.ink
        let a: [Double] = light ? [0.40, 0.56, 0.70] : [0.46, 0.62, 0.74]
        return LinearGradient(
            stops: [.init(color: c.opacity(0), location: 0),
                    .init(color: c.opacity(a[0]), location: 0.2),
                    .init(color: c.opacity(a[1]), location: 0.5),
                    .init(color: c.opacity(a[2]), location: 1)],
            startPoint: .top, endPoint: .bottom)
    }
    /// Horizontal reach of the foot: full under the caption, gone by four fifths of the width.
    static let footReach = LinearGradient(
        stops: [.init(color: .black, location: 0), .init(color: .black, location: 0.47),
                .init(color: .black.opacity(0), location: 0.8)],
        startPoint: .leading, endPoint: .trailing)
}

/// The climb printed like a travel poster's caption: route line, the task, the altitude as the
/// one big readout, a thin trail profile strip, and the small print (time left, local time,
/// what stays blocked, hold to turn back). No card: white type over an edgeless foot wash.
struct ClimbCaption: View {
    @Environment(AppModel.self) private var model
    var session: Session
    var mountain: Mountain
    var progress: Double
    /// Printed on a light (daylight, paper-washed) backdrop: print ink instead of white.
    var light: Bool = false

    static let width: CGFloat = 540
    private var print: Color { light ? Palette.ink : .white }
    private var quiet: Color { light ? Palette.ink.opacity(0.8) : .white.opacity(0.84) }

    var body: some View {
        let pos = mountain.trail.position(at: progress)
        let hour = model.climbHour(mountain, at: progress)
        let next = mountain.trail.nextCamp(after: progress)
        let left = session.remainingMs(at: model.now.timeIntervalSince1970 * 1000)
        VStack(alignment: .leading, spacing: 0) {
            HStack(spacing: 8) {
                FlagView(code: mountain.countryCode, height: 10)
                Text("\(mountain.name) · \(mountain.trail.name)")
                    .font(Typo.display(14, .semibold))
                    .textCase(.uppercase)
                    .tracking(2.2)
                    .foregroundStyle(print)
                    .lineLimit(1)
            }
            if let task = session.task {
                Text(task)
                    .font(Typo.body(16, .medium))
                    .foregroundStyle(print)
                    .lineLimit(2)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: 460, alignment: .leading)
                    .padding(.top, 7)
            }
            HStack(alignment: .firstTextBaseline, spacing: 6) {
                Text(SummitFormat.elevation(pos?.elevation ?? mountain.elevation))
                    .font(Typo.display(96, .bold))
                    .monospacedDigit()
                    .foregroundStyle(print)
                    .contentTransition(.numericText(value: pos?.elevation ?? 0))
                Text("m").font(Typo.display(32, .semibold)).foregroundStyle(quiet)
            }
            .padding(.top, -6)
            .accessibilityElement(children: .combine)
            .accessibilityLabel("Altitude \(SummitFormat.elevation(pos?.elevation ?? mountain.elevation)) metres")
            TrailProfileStrip(mountain: mountain, progress: progress, ink: print)
                .frame(height: 40)
                .padding(.top, -10)
            HStack(alignment: .firstTextBaseline) {
                Text(next.map { "Next  \($0.name) · \(SummitFormat.elevation($0.elevation)) m" } ?? "The final push to the summit")
                    .lineLimit(1)
                Spacer(minLength: 12)
                Text("Summit \(SummitFormat.elevation(mountain.elevation)) m")
            }
            .font(Typo.display(12.5, .semibold))
            .textCase(.uppercase)
            .tracking(1.3)
            .foregroundStyle(quiet)
            .padding(.top, 6)
            HStack(alignment: .center, spacing: 22) {
                fact(SummitFormat.remaining(left), "Time left")
                fact(SummitFormat.clock(hour), "Local time")
                HStack(alignment: .firstTextBaseline, spacing: 6) {
                    Image(systemName: "lock.fill").font(.system(size: 9.5, weight: .semibold))
                    Text(blockedSummary)
                        .font(Typo.body(11.5, .medium))
                        .lineLimit(2)
                        .fixedSize(horizontal: false, vertical: true)
                }
                .foregroundStyle(quiet)
                .frame(maxWidth: .infinity, alignment: .leading)
                HoldButton(title: "Hold to turn back", duration: 1.4, printed: true, printInk: print) { model.turnBack() }
            }
            .padding(.top, 14)
            .overlay(alignment: .top) {
                Rectangle().fill(print.opacity(0.4)).frame(height: 1)
            }
            .padding(.top, 12)
        }
        .frame(width: Self.width, alignment: .leading)
        .shadow(color: light ? .white.opacity(0.3) : .black.opacity(0.28), radius: 0, x: 0, y: 1)
    }

    private func fact(_ value: String, _ caption: String) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(value)
                .font(Typo.display(22, .semibold))
                .monospacedDigit()
                .foregroundStyle(print)
                .contentTransition(.numericText())
            Text(caption)
                .font(Typo.display(11, .semibold))
                .textCase(.uppercase)
                .tracking(1.3)
                .foregroundStyle(quiet)
        }
        .accessibilityElement(children: .combine)
    }

    private var blockedSummary: String {
        let sites = model.blocklist.count, apps = model.appBlocklist.count
        let s = sites == 1 ? "1 site" : "\(sites) sites"
        let a = apps == 1 ? "1 app" : "\(apps) apps"
        return "\(s) and \(a) stay blocked until the summit."
    }
}

/// The trail's height profile as a thin printed strip, like a guidebook's route profile: the
/// walked part solid accent, the rest dashed white (as the trail is drawn in the scene), camps
/// as small ticks on a base rule, the hiker on the line.
struct TrailProfileStrip: View {
    var mountain: Mountain
    var progress: Double
    var ink: Color = .white

    var body: some View {
        let samples = Self.samples(mountain)
        GeometryReader { g in
            let w = g.size.width, h = g.size.height
            let pt = { (t: Double) -> CGPoint in
                let i = min(samples.count - 1, max(0, Int((t * Double(samples.count - 1)).rounded())))
                return CGPoint(x: w * t, y: h - 2 - (h - 6) * samples[i])
            }
            ZStack(alignment: .topLeading) {
                Rectangle().fill(ink.opacity(0.4)).frame(width: w, height: 1).offset(y: h - 1)
                ProfileLine(samples: samples, from: progress, to: 1)
                    .stroke(ink.opacity(0.8), style: StrokeStyle(lineWidth: 1.5, lineCap: .round, dash: [3, 4]))
                ProfileLine(samples: samples, from: 0, to: progress)
                    .stroke(Palette.accent, style: StrokeStyle(lineWidth: 2.5, lineCap: .round, lineJoin: .round))
                ForEach(Array(mountain.trail.camps.enumerated()), id: \.offset) { _, c in
                    Rectangle()
                        .fill(c.t <= progress ? Palette.accent : ink.opacity(0.7))
                        .frame(width: 1.5, height: 6)
                        .position(x: max(1, min(w - 1, w * c.t)), y: h - 4)
                }
                HikerDot(size: 11).position(pt(progress))
            }
        }
        .animation(.linear(duration: 1), value: progress)
        .accessibilityElement()
        .accessibilityLabel("Trail progress \(Int(progress * 100)) percent")
    }

    /// Elevation along the trail, 0 (lowest) to 1 (summit), 96 samples.
    static func samples(_ m: Mountain) -> [Double] {
        let n = 96
        let es = (0...n).map { m.trail.position(at: Double($0) / Double(n))?.elevation ?? 0 }
        let lo = es.min() ?? 0, hi = es.max() ?? 1
        return es.map { hi > lo ? ($0 - lo) / (hi - lo) : 0.5 }
    }
}

nonisolated struct ProfileLine: Shape {
    var samples: [Double]
    var from: Double
    var to: Double

    func path(in r: CGRect) -> Path {
        var p = Path()
        guard samples.count > 1, to > from else { return p }
        let n = samples.count - 1
        func point(_ t: Double) -> CGPoint {
            let x = t * Double(n), i = min(n - 1, Int(x)), f = x - Double(i)
            let v = samples[i] * (1 - f) + samples[i + 1] * f
            return CGPoint(x: r.minX + r.width * t, y: r.maxY - 2 - (r.height - 6) * v)
        }
        p.move(to: point(from))
        let a = Int((from * Double(n)).rounded(.up)), b = Int((to * Double(n)).rounded(.down))
        if a <= b { for i in a...b { p.addLine(to: point(Double(i) / Double(n))) } }
        p.addLine(to: point(to))
        return p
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
    /// Printed on the art (climb caption): white tracked capitals with a thin white border, no fill
    /// at rest; the accent still sweeps in while held.
    var printed: Bool = false
    /// The printed label and border colour.
    var printInk: Color = .white
    @State private var progress: CGFloat = 0

    init(title: String, duration: Double, printed: Bool = false, printInk: Color = .white,
         action: @escaping () -> Void, previewProgress: CGFloat? = nil) {
        self.title = title
        self.duration = duration
        self.printed = printed
        self.printInk = printInk
        self.action = action
        self.previewProgress = previewProgress
    }

    private let border: CGFloat = 1.2
    private var shape: RoundedRectangle { RoundedRectangle(cornerRadius: printed ? 3 : 9, style: .continuous) }

    var body: some View {
        let p = previewProgress ?? progress
        let rest = printed ? printInk.opacity(0.75) : Palette.ink.opacity(0.25)
        label(printed ? printInk : Palette.ink)
            .padding(.horizontal, printed ? 14 : 12)
            .frame(height: printed ? 34 : 32)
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
            .overlay(shape.strokeBorder(p > 0 ? Palette.accent : rest, lineWidth: border))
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
            .font(printed ? Typo.display(14, .semibold) : Typo.body(12.5, .semibold))
            .textCase(printed ? .uppercase : nil)
            .tracking(printed ? 1.6 : 0)
            .foregroundStyle(color)
            .lineLimit(1)
            .fixedSize()
    }
}
