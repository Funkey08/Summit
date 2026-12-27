import SummitCore
import SummitPosterTheme
import SummitScene
import SwiftUI

/// The climb: the live scene, with a paper trail card holding the task, the
/// altitude, the time left and the in-game clock.
struct ClimbView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.sceneLibraries) private var libs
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
            GeometryReader { geo in
            ZStack(alignment: .bottomLeading) {
                SceneHost(mountain: m, progress: p, now: model.now, focusX: 0.64, look: model.climbLook)
                    .ignoresSafeArea()
                // A poster foot under the caption: an edgeless wash in the print ink (no box, no
                // blur), fading out toward the right so the art there stays untouched. Ink and
                // strength come from the real backdrop under the caption (quarter-size render).
                let look = model.climbLook
                let tone = BackdropTone.of(mountain: m, library: libs.library, assets: libs.assets, progress: p,
                                           hourShift: look.hourShift(for: m), season: look.season(for: m), focusX: 0.64,
                                           size: geo.size, captionWidth: 540 + 44, captionTop: 380)
                let light = tone?.light ?? Self.lightSky(hour: model.climbHour(m, at: p))
                PosterWash.foot(light: light, strength: tone?.strength)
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

                let place = ClimbCaption.placement(edges: tone?.edges ?? [], hasTask: s.task != nil)
                ClimbCaption(session: s, mountain: m, progress: p, light: light,
                             topLineLimit: tone?.trailLeft.map { CGFloat($0) - 44 - ClimbCaption.trailGap },
                             place: place)
                    .padding(.leading, 44)
                    .padding(.bottom, 30 + place.lift)
            }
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

/// A crisp 1 pt halo around type printed on the art (map-label style: paper by day, ink at night;
/// three offset shadows with no blur), so a trunk or crown passing behind a letter never touches it.
extension View {
    func printHalo(light: Bool) -> some View {
        let c = light ? Palette.paper.opacity(0.75) : Palette.ink.opacity(0.5)
        return shadow(color: c, radius: 0, x: 1, y: 0)
            .shadow(color: c, radius: 0, x: -1, y: 0)
            .shadow(color: c, radius: 0, x: 0, y: 1)
    }
}

/// Edgeless washes for type printed straight on the art (linear gradients in the print ink,
/// no blur, no box).
enum PosterWash {
    /// Night: the print ink under white type. Day: the paper colour under print-ink type.
    static func foot(light: Bool, strength: Double? = nil) -> LinearGradient {
        let c = light ? Palette.paper : Palette.ink
        let a: [Double] = strength.map { s in BackdropTone.profile.dropFirst().map { $0.1 * s } }
            ?? (light ? [0.40, 0.56, 0.70] : [0.46, 0.62, 0.74])
        return LinearGradient(
            stops: [.init(color: c.opacity(0), location: 0),
                    .init(color: c.opacity(a[0]), location: 0.2),
                    .init(color: c.opacity(a[1]), location: 0.5),
                    .init(color: c.opacity(a[2]), location: 1)],
            startPoint: .top, endPoint: .bottom)
    }
    /// Horizontal reach of the foot: full under the caption, then a long smoothstep fade gone by 92%
    /// of the width (eleven stops, so no column-to-column step reads as a vertical band).
    static let footReach = LinearGradient(
        stops: [.init(color: .black, location: 0), .init(color: .black, location: 0.46)]
            + (1...10).map { i -> Gradient.Stop in
                let u = Double(i) / 10
                let s = 1 - u * u * (3 - 2 * u)
                return .init(color: .black.opacity(s), location: 0.46 + 0.5 * u)
            },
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
    /// Right limit (from the caption's left edge) for the route line and the task when the walked
    /// trail or the hiker comes near them; nil = the usual widths.
    var topLineLimit: CGFloat? = nil
    /// Where the caption sits against the backdrop's strong horizontal edges (lift and line gaps).
    var place: Placement = Placement()

    static let width: CGFloat = 580
    /// Clear space kept between the top lines and the walked trail.
    static let trailGap: CGFloat = 28
    /// Glyph boxes of the caption's lines, in points above the caption's foot, measured on the
    /// snapshots: facts row, next camp (below the profile hairline), then the readout, the task and
    /// the route line (above it).
    static let lowBands: [(Double, Double)] = [(4, 42), (71, 82)]
    static let readoutBand: (Double, Double) = (123, 171)
    static let topBands: [(Double, Double)] = [(189, 202), (217, 228)]

    struct Placement { var lift: CGFloat = 0; var split: CGFloat = 0; var drop: CGFloat = 0; var gap: Double = .infinity; var rise: CGFloat = 0 }

    /// Places the caption so no line's glyph box comes within 6 pt of a strong horizontal edge of the
    /// backdrop (a lake shore runs between lines, never through one): lifts the whole caption (-10 to
    /// 60 pt), opens the gap above the readout (`split`, 0-24) and above the profile (`drop`, 0-16),
    /// choosing the smallest change that clears every edge (else the one with the widest gap). Only
    /// when that leaves an edge within 6 pt, it may also open the gap above the facts row (`rise`,
    /// 2-24 pt; e.g. a shore close under the facts with more shore lines above them).
    static func placement(edges: [Double], hasTask: Bool, foot: Double = 30) -> Placement {
        let tops = hasTask ? topBands : [(189.0, 200.0)]
        let first = placement(edges: edges, low: lowBands, mid: [readoutBand], top: tops, splitMax: 24, dropMax: 16, foot: foot)
        guard first.gap < 6 else { return first }
        var best = first, bestCost = Double.infinity
        for u in stride(from: 2.0, through: 24.0, by: 2.0) {
            let up: ((Double, Double)) -> (Double, Double) = { ($0.0 + u, $0.1 + u) }
            var p = placement(edges: edges, low: [lowBands[0], up(lowBands[1])], mid: [up(readoutBand)],
                              top: tops.map(up), splitMax: 24, dropMax: 16, foot: foot, log: false)
            guard p.gap >= 6 else { continue }
            let cost = abs(Double(p.lift)) + 1.5 * (Double(p.split + p.drop) + u)
            if cost < bestCost { p.rise = CGFloat(u); best = p; bestCost = cost }
        }
        if ProcessInfo.processInfo.environment["SUMMIT_TONE_LOG"] != nil, best.rise > 0 {
            FileHandle.standardError.write(Data("place rise=\(best.rise) lift=\(best.lift) split=\(best.split) drop=\(best.drop) gap=\(String(format: "%.0f", best.gap))\n".utf8))
        }
        return best
    }

    /// The search behind `placement`: `low` bands stay, `mid` bands move up by `drop`, `top` bands by
    /// `drop + split`; all move with `lift`.
    static func placement(edges: [Double], low: [(Double, Double)], mid: [(Double, Double)], top: [(Double, Double)],
                          splitMax: Double, dropMax: Double, foot: Double = 30, log: Bool = true) -> Placement {
        guard !edges.isEmpty else { return Placement() }
        var best = Placement(gap: -1), bestCost = Double.infinity
        for l in stride(from: -10.0, through: 60.0, by: 2.0) {
            for t in stride(from: 0.0, through: dropMax, by: 2.0) {
                for s in stride(from: 0.0, through: splitMax, by: 2.0) {
                    let bands = low + mid.map { ($0.0 + t, $0.1 + t) } + top.map { ($0.0 + t + s, $0.1 + t + s) }
                    var gap = Double.infinity
                    for e in edges {
                        let y = e - foot - l
                        for (a, b) in bands { gap = min(gap, y < a ? a - y : (y > b ? y - b : 0)) }
                    }
                    let cost = abs(l) + 1.5 * (s + t)
                    if gap >= 6 {
                        if best.gap < 6 || cost < bestCost {
                            best = Placement(lift: CGFloat(l), split: CGFloat(s), drop: CGFloat(t), gap: gap); bestCost = cost
                        }
                    } else if best.gap < 6, gap > best.gap || (gap == best.gap && cost < bestCost) {
                        best = Placement(lift: CGFloat(l), split: CGFloat(s), drop: CGFloat(t), gap: gap); bestCost = cost
                    }
                }
            }
        }
        if log, ProcessInfo.processInfo.environment["SUMMIT_TONE_LOG"] != nil {
            FileHandle.standardError.write(Data("place lift=\(best.lift) split=\(best.split) drop=\(best.drop) gap=\(String(format: "%.0f", best.gap)) edges=\(edges.map { String(format: "%.0f", $0) }.joined(separator: ","))\n".utf8))
        }
        return best
    }
    private var taskWidth: CGFloat { max(240, min(460, topLineLimit ?? 460)) }
    private var print: Color { light ? Palette.ink : .white }
    private var quiet: Color { light ? Palette.ink : .white }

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
                    .lineLimit(topLineLimit == nil ? 1 : 2)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .frame(maxWidth: topLineLimit.map { max(240, min(Self.width, $0)) } ?? Self.width, alignment: .leading)
            if let task = session.task {
                Text(task)
                    .font(Typo.body(16, .medium))
                    .foregroundStyle(print)
                    .lineLimit(topLineLimit == nil ? 2 : 3)
                    .fixedSize(horizontal: false, vertical: true)
                    .frame(maxWidth: taskWidth, alignment: .leading)
                    .padding(.top, 7)
            }
            HStack(alignment: .firstTextBaseline, spacing: 5) {
                Text(SummitFormat.elevation(pos?.elevation ?? mountain.elevation))
                    .font(Typo.display(56, .bold))
                    .monospacedDigit()
                    .foregroundStyle(print)
                    .contentTransition(.numericText(value: pos?.elevation ?? 0))
                Text("m").font(Typo.display(22, .semibold)).foregroundStyle(quiet)
            }
            .padding(.top, -2 + place.split)
            .accessibilityElement(children: .combine)
            .accessibilityLabel("Altitude \(SummitFormat.elevation(pos?.elevation ?? mountain.elevation)) metres")
            TrailProfileStrip(mountain: mountain, progress: progress, ink: print)
                .frame(height: 18)
                .padding(.top, 2 + place.drop)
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
            .padding(.top, 5)
            HStack(alignment: .center, spacing: 18) {
                fact(SummitFormat.remaining(left), "Time left")
                fact(SummitFormat.clock(hour), "Local time")
                HStack(alignment: .firstTextBaseline, spacing: 6) {
                    Image(systemName: "lock.fill").font(.system(size: 10.5, weight: .semibold))
                    Text(blockedSummary)
                        .font(Typo.body(12.5, .semibold))
                        .lineLimit(1)
                        .fixedSize()
                }
                .foregroundStyle(quiet)
                .accessibilityElement(children: .combine)
                .accessibilityLabel(blockedSummaryLong)
                Spacer(minLength: 8)
                HoldButton(title: "Hold to turn back", duration: 1.4, printed: true, printInk: print) { model.turnBack() }
            }
            .padding(.top, 10 + place.rise / 2)
            .overlay(alignment: .top) {
                Rectangle().fill(print.opacity(0.4)).frame(height: 1)
            }
            .padding(.top, 9 + place.rise / 2)
        }
        .frame(width: Self.width, alignment: .leading)
        .printHalo(light: light)
    }

    private func fact(_ value: String, _ caption: String) -> some View {
        VStack(alignment: .leading, spacing: 1) {
            Text(value)
                .font(Typo.display(22, .semibold))
                .monospacedDigit()
                .foregroundStyle(print)
                .contentTransition(.numericText())
            Text(caption)
                .font(Typo.display(12, .semibold))
                .textCase(.uppercase)
                .tracking(1.3)
                .foregroundStyle(quiet)
        }
        .fixedSize()
        .accessibilityElement(children: .combine)
    }

    /// One printed line: "14 sites · 4 apps blocked".
    private var blockedSummary: String {
        let sites = model.blocklist.count, apps = model.appBlocklist.count
        let s = sites == 1 ? "1 site" : "\(sites) sites"
        let a = apps == 1 ? "1 app" : "\(apps) apps"
        return "\(s) · \(a) blocked"
    }

    private var blockedSummaryLong: String {
        let sites = model.blocklist.count, apps = model.appBlocklist.count
        let s = sites == 1 ? "1 site" : "\(sites) sites"
        let a = apps == 1 ? "1 app" : "\(apps) apps"
        return "\(s) and \(a) stay blocked until the summit."
    }
}

/// The trail's height profile as one quiet printed hairline in the caption ink, the walked part
/// in accent and the hiker on the line (no ticks, no dashes: it must not read as a second route).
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
                ProfileLine(samples: samples, from: progress, to: 1)
                    .stroke(ink.opacity(0.7), style: StrokeStyle(lineWidth: 1, lineCap: .round, lineJoin: .round))
                ProfileLine(samples: samples, from: 0, to: progress)
                    .stroke(Palette.accent, style: StrokeStyle(lineWidth: 1.75, lineCap: .round, lineJoin: .round))
                HikerDot(size: 8).position(pt(progress))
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
        let rest = Palette.ink.opacity(0.25)
        if printed {
            printedBody(p)
        } else {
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
    }

    /// Printed on the art: the words with an accent arrow and a 2 pt accent rule under them (no box,
    /// no fill). While held, a print-ink rule sweeps along the accent rule; release before the end
    /// and it runs back.
    private func printedBody(_ p: CGFloat) -> some View {
        HStack(spacing: 7) {
            Image(systemName: "arrow.uturn.backward")
                .font(.system(size: 12, weight: .bold))
                .foregroundStyle(Palette.accent)
            label(printInk)
        }
        .padding(.vertical, 6)
        .overlay(alignment: .bottomLeading) {
            GeometryReader { g in
                ZStack(alignment: .leading) {
                    Rectangle().fill(Palette.accent).frame(height: 2)
                    Rectangle().fill(printInk).frame(width: g.size.width * p, height: 2)
                }
                .frame(maxHeight: .infinity, alignment: .bottom)
            }
            .allowsHitTesting(false)
        }
        .contentShape(Rectangle())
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

/// The print ink and the strength of the foot wash, chosen from the real backdrop: the scene is
/// rendered off-screen at quarter size and sampled under the caption, so the wash is only as
/// strong as the small print needs (a bright day scene gets dark ink with a light fade; a dark
/// forest or a night sky gets white ink over an ink fade).
struct BackdropTone: Equatable {
    /// Dark print ink (over a paper fade) instead of white (over an ink fade).
    var light: Bool
    /// Wash opacity at the foot (the gradient's last stop); the stops above scale with it.
    var strength: Double
    /// Left edge (window points) of the walked trail / hiker where they come near the caption's top
    /// lines (route line and task), found as accent pixels in the same off-screen render; nil = clear.
    var trailLeft: Double? = nil
    /// Strong horizontal edges of the backdrop under the caption (lake shores), in points above the
    /// window foot; the caption's lines are placed so none crosses one.
    var edges: [Double] = []
    static let fallbackNight = BackdropTone(light: false, strength: 0.74)
    static let fallbackDay = BackdropTone(light: true, strength: 0.70)
    /// Wash profile from the wash's top edge (0) to the window foot (1), relative to `strength`.
    static let profile: [(Double, Double)] = [(0, 0), (0.2, 0.57), (0.5, 0.8), (1, 1)]
    static let washHeight: CGFloat = 420

    static func profile(at loc: Double) -> Double {
        guard loc > 0 else { return 0 }
        for i in 1..<profile.count where loc <= profile[i].0 {
            let (a, va) = profile[i - 1], (b, vb) = profile[i]
            return va + (vb - va) * (loc - a) / (b - a)
        }
        return 1
    }

    private nonisolated(unsafe) static var memo: [String: BackdropTone] = [:]

    /// Tone for a scene drawn at `size` (window points). `captionWidth` bounds the sampled area.
    @MainActor
    static func of(mountain: Mountain, library: MountainLibrary?, assets: AssetLibrary?, progress: Double,
                   hourShift: Double, season: Season?, focusX: CGFloat, size: CGSize, captionWidth: CGFloat,
                   captionTop: CGFloat) -> BackdropTone? {
        guard let assets, size.width > 1, size.height > 1 else { return nil }
        var m = mountain
        if m.landscape == nil, !m.custom, let library, let full = try? library.mountainWithLandscape(id: m.id) {
            m.landscape = full.landscape
        }
        let p = max(0, min(1, progress))
        let bucket = Int((p * 20).rounded())  // a live climb resamples at most 20 times
        let hour = m.trail.hour(at: p) + hourShift
        var hasher = Hasher()
        hasher.combine(m)
        let key = "\(hasher.finalize())|\(season?.rawValue ?? "-")|\(Int((hourShift * 100).rounded()))|\(bucket)|\(Int(size.width))x\(Int(size.height))|\(Int(captionWidth))|\(Int(captionTop))"
        if let t = memo[key] { return t }
        let px = CGSize(width: (size.width / 4).rounded(), height: (size.height / 4).rounded())
        let scene = SceneBuilder(assets: assets).build(mountain: m, progress: p, hour: hour, season: season, size: px, focusX: focusX)
        guard let img = PosterRenderer(scene: scene, assets: assets, showsTrail: true).image(pixelSize: px),
              let t = sample(img, size: size, captionWidth: captionWidth, captionTop: captionTop) else { return nil }
        memo[key] = t
        if ProcessInfo.processInfo.environment["SUMMIT_TONE_LOG"] != nil {
            FileHandle.standardError.write(Data("tone \(m.id) p=\(bucket) \(Int(size.width))x\(Int(size.height)) light=\(t.light) strength=\(String(format: "%.2f", t.strength)) trailLeft=\(t.trailLeft.map { String(format: "%.0f", $0) } ?? "-") edges=\(t.edges.map { String(format: "%.0f", $0) }.joined(separator: ","))\n".utf8))
        }
        return t
    }

    private static func lin(_ c: Double) -> Double { c <= 0.03928 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4) }
    private static func lum(_ r: Double, _ g: Double, _ b: Double) -> Double {
        0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    }

    /// Reads the bitmap top row first (no flip) and finds, for each ink, the weakest wash that keeps
    /// the darkest (or brightest) 1% of the backdrop at >= 5.5:1 against the type.
    static func sample(_ img: CGImage, size: CGSize, captionWidth: CGFloat, captionTop: CGFloat) -> BackdropTone? {
        let w = img.width, h = img.height
        var buf = [UInt8](repeating: 0, count: w * h * 4)
        guard let ctx = CGContext(data: &buf, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4,
                                  space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
        let sx = Double(w) / Double(size.width), sy = Double(h) / Double(size.height)
        let x1 = min(w, Int(Double(captionWidth) * sx)), y0 = max(0, Int(Double(size.height - captionTop) * sy))
        let washTop = Double(size.height - washHeight)
        var px: [(Double, Double, Double, Double)] = []  // r, g, b, wash profile
        for y in stride(from: y0, to: h, by: 1) {
            let loc = (Double(y) / sy - washTop) / Double(washHeight)
            let g = profile(at: loc)
            for x in stride(from: 0, to: x1, by: 1) {
                let i = (y * w + x) * 4
                px.append((Double(buf[i]) / 255, Double(buf[i + 1]) / 255, Double(buf[i + 2]) / 255, g))
            }
        }
        guard !px.isEmpty else { return nil }
        // Print ink #22252B over paper #F7F3EA; white over ink.
        let ink = (0x22 / 255.0, 0x25 / 255.0, 0x2B / 255.0), paper = (0xF7 / 255.0, 0xF3 / 255.0, 0xEA / 255.0)
        let inkL = lum(ink.0, ink.1, ink.2)
        let needDark = 5.5 * (inkL + 0.05) - 0.05   // backdrop must be at least this bright
        let needLight = 1.05 / 5.5 - 0.05           // or at most this bright under white type
        func worst(_ a: Double, dark: Bool, in set: [(Double, Double, Double, Double)]) -> Double {
            let c = dark ? paper : ink
            var ls = set.map { p -> Double in
                let k = a * p.3
                return lum(p.0 + (c.0 - p.0) * k, p.1 + (c.1 - p.1) * k, p.2 + (c.2 - p.2) * k)
            }
            ls.sort()
            let n = ls.count
            return dark ? ls[n / 100] : ls[n - 1 - n / 100]
        }
        func weakest(dark: Bool, in set: [(Double, Double, Double, Double)]) -> Double {
            var a = 0.0
            while a < 0.9 {
                let v = worst(a, dark: dark, in: set)
                if dark ? v >= needDark : v <= needLight { return a }
                a += 0.04
            }
            return 0.9
        }
        let aDarkAll = weakest(dark: true, in: px), aLightAll = weakest(dark: false, in: px)
        // The foot rows (the controls and the facts, bottom 120 pt, where a lifted caption's controls
        // still sit) must hold on their own: a trunk or crown behind one short line is under 1% of the
        // whole caption area. This only strengthens the wash for the ink already chosen; it never flips
        // day/night ink.
        let footY0 = max(y0, Int(Double(size.height - 120) * sy)), rowLen = max(1, x1)
        let foot = Array(px[min(px.count, (footY0 - y0) * rowLen)...])
        let aDark = foot.count > 100 ? max(aDarkAll, weakest(dark: true, in: foot)) : aDarkAll
        let aLight = foot.count > 100 ? max(aLightAll, weakest(dark: false, in: foot)) : aLightAll
        let pickLight = aDarkAll <= aLightAll
        // Walked trail and hiker (accent #FF6B3D) beside the route line and task: rows from the caption's
        // top to the readout, columns right of the caption's left margin.
        var trailLeft: Double?
        let ty0 = max(0, Int(Double(size.height - 375) * sy)), ty1 = min(h, Int(Double(size.height - 250) * sy))
        let tx0 = Int(44 * sx), tx1 = min(w, Int(Double(captionWidth + 120) * sx))
        if ty0 < ty1, tx0 < tx1 {
            for y in ty0..<ty1 {
                for x in tx0..<tx1 {
                    let i = (y * w + x) * 4
                    let r = Int(buf[i]), g = Int(buf[i + 1]), b = Int(buf[i + 2])
                    if r > 200, g > 70, g < 150, b < 110, r - g > 90 {
                        let xp = Double(x) / sx
                        trailLeft = min(trailLeft ?? xp, xp)
                        break
                    }
                }
            }
        }
        // A small floor keeps the foot reading as one printed band, not bare type.
        let floor = 0.12
        // Strong horizontal edges of the backdrop under the caption (a lake shore, a bank top): rows
        // where the colour jumps across most of the caption's width, as distances from the window foot.
        var edges: [Double] = []
        let ex0 = Int(44 * sx), ex1 = min(w, Int(Double(captionWidth - 20) * sx))
        if ex1 > ex0 + 4 {
            for y in max(1, y0)..<h {
                var hit = 0
                for x in ex0..<ex1 {
                    let i = (y * w + x) * 4, j = ((y - 1) * w + x) * 4
                    let d = abs(Int(buf[i]) - Int(buf[j])) + abs(Int(buf[i + 1]) - Int(buf[j + 1])) + abs(Int(buf[i + 2]) - Int(buf[j + 2]))
                    if d > 30 { hit += 1 }
                }
                if Double(hit) >= 0.55 * Double(ex1 - ex0) { edges.append(Double(size.height) - Double(y) / sy) }
            }
        }
        return pickLight ? BackdropTone(light: true, strength: max(floor, aDark), trailLeft: trailLeft, edges: edges)
                         : BackdropTone(light: false, strength: max(floor, aLight), trailLeft: trailLeft, edges: edges)
    }
}
