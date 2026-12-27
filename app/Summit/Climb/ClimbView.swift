import AppKit
import SummitCore
import SwiftUI

/// The climb as a travel poster, in the same family as the Expedition: the scene fills
/// the window, the peak's name is the poster title in open sky (upper left, under the
/// sun or moon, clear of the land and the summit), and the climb prints straight on the
/// art at the poster's margin with no card: the task, the altitude as the one big
/// readout with the next camp beside it, a thin trail line, one line of small print
/// (time left, local time, summit height), the blocked count and "Hold to turn back".
/// Every ink is picked from the scene behind it (`BackdropTone`, sampled at the climb's
/// progress, since the in-game hour moves with it).
struct ClimbView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.sceneLibraries) private var libs
    @State private var rulesOpen = false

    static let focusX: CGFloat = 0.64

    var body: some View {
        if let s = model.session, let m = model.climbMountain {
            let p = model.progress()
            ZStack(alignment: .bottomLeading) {
                SceneHost(mountain: m, progress: p, now: model.now, focusX: Self.focusX, look: model.climbLook)
                    .ignoresSafeArea()
                GeometryReader { geo in
                    let w = geo.size
                    let topInk = dark(m, p, w, CGRect(x: 0, y: 0, width: w.width, height: TopBar.height))
                    let block = CGRect(x: ExpeditionView.Layout.margin, y: w.height - 250,
                                       width: min(560, w.width - 2 * ExpeditionView.Layout.margin), height: 230)
                    // By day (bright sky over the window) the block prints in dark ink over a cream
                    // wash only as strong as the ground needs; at night cream over the dusk wash.
                    let day = topInk
                    let bottomInk = day || dark(m, p, w, block)
                    let washAlpha: Double? = day ? PosterWash.dayAlpha(lum(m, p, w, block)) : nil
                    ZStack(alignment: .bottomLeading) {
                        PosterWash(darkInk: bottomInk, width: w.width, alpha: washAlpha)

                        ClimbTitle(mountain: m, progress: p, window: w)
                            .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)

                        HStack {
                            Wordmark(color: topInk ? PosterTitle.printInk : PosterTitle.cream)
                            Spacer()
                            Button {
                                rulesOpen = true
                            } label: {
                                // Printed like the poster's small type (no glass pill).
                                Label("Block more", systemImage: "plus.circle")
                                    .font(Typo.body(13, .semibold))
                                    .foregroundStyle(topInk ? PosterTitle.printInk : PosterTitle.cream)
                                    .padding(.horizontal, 6)
                                    .frame(height: 32)
                                    .contentShape(Rectangle())
                            }
                            .buttonStyle(PressableStyle())
                            .help("Add sites or apps to the blocklist. Nothing can be removed until the summit.")
                        }
                        .padding(.leading, TopBar.leading)
                        .padding(.trailing, 24)
                        .frame(height: TopBar.height)
                        .frame(maxHeight: .infinity, alignment: .top)

                        ClimbPrint(session: s, mountain: m, progress: p, darkInk: bottomInk)
                            .padding(.leading, ExpeditionView.Layout.margin)
                            .padding(.bottom, ExpeditionView.Layout.ticketInset + 4)
                    }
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

    /// Dark print ink when the drawn scene under `rect` is bright, cream when it is dark.
    private func dark(_ m: Mountain, _ p: Double, _ size: CGSize, _ rect: CGRect) -> Bool {
        if let lum = BackdropTone.luminance(mountain: m, library: libs.library, look: model.climbLook, size: size,
                                            focusX: Self.focusX, rect: rect, progress: p) {
            return BackdropTone.contrast(PosterTitle.printInkLuminance, lum) >= BackdropTone.contrast(PosterTitle.creamLuminance, lum)
        }
        return SkyState(mountain: m, hour: model.climbHour(m, at: p)).level >= 0.5
    }

    private func lum(_ m: Mountain, _ p: Double, _ size: CGSize, _ rect: CGRect) -> Double? {
        BackdropTone.luminance(mountain: m, library: libs.library, look: model.climbLook, size: size,
                               focusX: Self.focusX, rect: rect, progress: p)
    }
}

/// The same edgeless wash as the Expedition's plan line, taller and held under a printed
/// block at the lower left: it rises from nothing, holds over the small print and fades out
/// to the right (no edge, no box, no blur): cream under dark ink by day, dusk under cream
/// ink at night.
struct PosterWash: View {
    var darkInk: Bool
    var width: CGFloat
    /// Day: the cream wash's strength, only as strong as the dark ink needs over the drawn
    /// ground (`PosterWash.dayAlpha`); nil keeps the fixed 50% / 66%.
    var alpha: Double? = nil

    /// The least cream wash (0...0.55) that lifts a backdrop of mean luminance `lum` far enough
    /// for the dark print ink to read at `target`:1 (sRGB blend, as the compositor draws it).
    /// The target leaves room for the darker strips of a busy foreground (mean 7.5 -> worst ~5).
    static func dayAlpha(_ lum: Double?, target: Double = 7.5) -> Double {
        guard let lum else { return 0.5 }
        let need = target * (PosterTitle.printInkLuminance + 0.05) - 0.05
        guard lum < need else { return 0 }
        func v(_ l: Double) -> Double { pow(max(0, l), 1 / 2.2) }
        let a = (v(need) - v(lum)) / max(0.01, v(PosterTitle.creamLuminance) - v(lum))
        let out = min(0.55, max(0, a))
        if ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil {
            let line = String(format: "posterwash lum=%.3f alpha=%.2f", lum, out)
            if loggedWash.insert(line).inserted { FileHandle.standardError.write((line + "\n").data(using: .utf8)!) }
        }
        return out
    }
    private static var loggedWash: Set<String> = []

    var body: some View {
        let wash = darkInk ? PosterTitle.cream : PosterTitle.printInk
        let a = alpha ?? (darkInk ? 0.5 : 0.66)
        let soft = alpha != nil
        // Day (adaptive): eased stops so neither the top nor the right edge reads as a band.
        let rise: [Gradient.Stop] = soft
            ? [.init(color: wash.opacity(0), location: 0), .init(color: wash.opacity(a * 0.3), location: 0.1),
               .init(color: wash.opacity(a * 0.8), location: 0.24), .init(color: wash.opacity(a), location: 0.36),
               .init(color: wash.opacity(a), location: 1)]
            : [.init(color: wash.opacity(0), location: 0), .init(color: wash.opacity(a * 0.8), location: 0.3),
               .init(color: wash.opacity(a), location: 1)]
        let w = max(1, width)
        let fade: [Gradient.Stop] = soft
            ? [.init(color: .black, location: 0), .init(color: .black, location: min(0.6, 560 / w)),
               .init(color: .black.opacity(0.78), location: min(0.66, 640 / w)),
               .init(color: .black.opacity(0.48), location: min(0.72, 710 / w)),
               .init(color: .black.opacity(0.2), location: min(0.78, 780 / w)),
               .init(color: .black.opacity(0.05), location: min(0.83, 840 / w)),
               .init(color: .clear, location: min(0.88, 890 / w))]
            : [.init(color: .black, location: 0), .init(color: .black, location: min(0.8, 540 / w)),
               .init(color: .clear, location: min(0.98, 780 / w))]
        LinearGradient(stops: rise, startPoint: .top, endPoint: .bottom)
            .frame(height: 360)
            .frame(maxWidth: .infinity)
            .mask(LinearGradient(stops: fade, startPoint: .leading, endPoint: .trailing))
            .opacity(a > 0.005 ? 1 : 0)
            .allowsHitTesting(false)
            .accessibilityHidden(true)
    }
}

/// The peak's name as the climb's poster title: the Expedition's face, tracking and inks,
/// with a small tracked kicker (country, route). It takes the largest size whose block
/// sits in open sky: under the sun, moon and clouds (12 pt clear), 16 pt above every ridge
/// line under it, and clear of the summit (48 pt).
struct ClimbTitle: View {
    @Environment(AppModel.self) private var model
    @Environment(\.sceneLibraries) private var libs
    var mountain: Mountain
    var progress: Double
    var window: CGSize
    /// The scene's look and summit placement (the climb's by default; the summit screen
    /// passes its own), and an optional kicker in place of country and route.
    var look: SceneLook? = nil
    var focusX: CGFloat = ClimbView.focusX
    var caption: String? = nil

    struct Placement { var x: CGFloat; var top: CGFloat; var size: CGFloat; var width: CGFloat; var day: Bool }

    static let sizes: [CGFloat] = Array(stride(from: CGFloat(96), through: 40, by: -4))

    private var kicker: String {
        if let caption { return caption }
        let place = mountain.custom ? "Sketched" : mountain.country
        return "\(place)  ·  \(mountain.trail.name)"
    }

    private func placement() -> Placement {
        let m = mountain, look = self.look ?? model.climbLook, f = focusX
        let margin = ExpeditionView.Layout.margin
        let maxWidth = max(260, window.width * 0.42 - margin)
        let keepOut = BackdropTone.sky(mountain: m, library: libs.library, look: look, size: window, focusX: f, progress: progress)
        let summit = BackdropTone.summit(mountain: m, library: libs.library, look: look, size: window, focusX: f, progress: progress)
        func ink(_ r: CGRect) -> Bool {
            guard let lum = BackdropTone.luminance(mountain: m, library: libs.library, look: look, size: window,
                                                   focusX: f, rect: r, progress: progress) else { return true }
            return BackdropTone.contrast(PosterTitle.printInkLuminance, lum) >= BackdropTone.contrast(PosterTitle.creamLuminance, lum)
        }
        var last: Placement?
        for step in Self.sizes {
            guard let font = NSFont(name: PosterTitle.titleFace, size: step) else { break }
            var w = (m.name.uppercased() as NSString).size(withAttributes: [.font: font, .kern: PosterTitle.tracking(step)]).width
            var size = step
            if w > maxWidth { size = max(step * 0.4, (step * maxWidth / w).rounded(.down) - 1); w = maxWidth }
            let fnt = NSFont(name: PosterTitle.titleFace, size: size) ?? font
            let height = 24 + fnt.ascender - fnt.descender
            let base = TopBar.height + 22
            var top = base
            // Step under any sun, moon or cloud the block would print over.
            for _ in 0..<3 {
                let block = CGRect(x: margin, y: top, width: w, height: height)
                guard let k = keepOut.filter({ $0.insetBy(dx: -12, dy: -12).intersects(block) }).map(\.maxY).max() else { break }
                top = k + 12
            }
            // Candidates: on the margin under the sun or moon; else at the usual height,
            // slid right past it (up to 160 pt), like the Expedition's title.
            var spots: [(x: CGFloat, top: CGFloat)] = [(margin, top)]
            if top > base { spots += stride(from: margin + 8, through: margin + 160, by: 8).map { ($0, base) } }
            for (x, top) in spots {
                let block = CGRect(x: x, y: top, width: w, height: height)
                let caps = CGRect(x: x, y: top + 24 + fnt.ascender - fnt.capHeight, width: w, height: fnt.capHeight)
                let place = Placement(x: x, top: top, size: size, width: w, day: ink(caps))
                if last == nil || x == margin { last = place }
                if keepOut.contains(where: { $0.insetBy(dx: -12, dy: -12).intersects(block) }) { continue }
                if let s = summit, x + w + 48 > s.x, block.maxY + 48 > s.y { continue }
                if let land = BackdropTone.landTop(mountain: m, library: libs.library, look: look, size: window, focusX: f,
                                                   from: x - 16, to: x + w + 8, progress: progress),
                   land < caps.maxY + 16 { continue }
                Self.log(m, place, window)
                return place
            }
        }
        return last ?? Placement(x: margin, top: TopBar.height + 22, size: 40, width: 200, day: true)
    }

    private static var logged: Set<String> = []
    /// SUMMIT_TITLE_LOG=1: print each placement once (for the snapshot measures).
    static func log(_ m: Mountain, _ p: Placement, _ window: CGSize) {
        guard ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil else { return }
        let line = "climbtitle \(m.id) \(Int(window.width))x\(Int(window.height)) x=\(Int(p.x)) top=\(Int(p.top)) size=\(Int(p.size)) w=\(Int(p.width)) ink=\(p.day ? "ink" : "cream")"
        if logged.insert(line).inserted { FileHandle.standardError.write((line + "\n").data(using: .utf8)!) }
    }

    var body: some View {
        let place = placement()
        let fill = place.day ? PosterTitle.printInk : PosterTitle.cream
        VStack(alignment: .leading, spacing: 6) {
            Text(kicker)
                .font(Typo.body(12, .semibold))
                .textCase(.uppercase)
                .tracking(2.4)
                .foregroundStyle(fill)
                .lineLimit(1)
            Text(mountain.name)
                .font(.custom(PosterTitle.titleFace, size: place.size))
                .textCase(.uppercase)
                .tracking(PosterTitle.tracking(place.size))
                .foregroundStyle(fill)
                .lineLimit(1)
                .fixedSize()
                .accessibilityAddTraits(.isHeader)
        }
        .padding(.top, place.top)
        .padding(.leading, place.x)
    }
}

/// The climb printed on the art (no card): task, the altitude as the poster's big
/// readout with the next camp beside it, a thin trail line, the small print and the
/// hold-to-turn-back control, all in one ink picked from the scene behind them.
struct ClimbPrint: View {
    @Environment(AppModel.self) private var model
    var session: Session
    var mountain: Mountain
    var progress: Double
    var darkInk: Bool

    private var fg: Color { darkInk ? PosterTitle.printInk : PosterTitle.cream }

    var body: some View {
        let pos = mountain.trail.position(at: progress)
        let hour = model.climbHour(mountain, at: progress)
        let next = mountain.trail.nextCamp(after: progress)
        let left = session.remainingMs(at: model.now.timeIntervalSince1970 * 1000)
        VStack(alignment: .leading, spacing: 0) {
            if let task = session.task {
                Text(task)
                    .font(Typo.body(17, .medium))
                    .foregroundStyle(fg)
                    .lineLimit(2)
                    .frame(maxWidth: 520, alignment: .leading)
                    .fixedSize(horizontal: false, vertical: true)
            }
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                Text(SummitFormat.elevation(pos?.elevation ?? mountain.elevation))
                    .font(.custom(PosterTitle.titleFace, size: 76))
                    .monospacedDigit()
                    .contentTransition(.numericText(value: pos?.elevation ?? 0))
                Text(" M")
                    .font(.custom(PosterTitle.titleFace, size: 26))
                    .padding(.trailing, 18)
                Text(next.map { "Next: \($0.name), \(SummitFormat.elevation($0.elevation)) m" } ?? "The final push to the summit")
                    .font(Typo.body(13.5, .semibold))
                    .lineLimit(1)
            }
            .foregroundStyle(fg)
            .accessibilityElement(children: .combine)
            TrailProgress(mountain: mountain, progress: progress, rail: fg.opacity(0.35), campAhead: fg.opacity(0.7))
                .frame(width: 400, height: 14)
                .padding(.top, 2)
            HStack(alignment: .firstTextBaseline, spacing: 22) {
                fact(SummitFormat.remaining(left), "left")
                fact(SummitFormat.clock(hour), "local time")
                fact(SummitFormat.elevation(mountain.elevation) + " m", "summit")
            }
            .padding(.top, 12)
            HStack(alignment: .center, spacing: 22) {
                HStack(spacing: 6) {
                    Image(systemName: "lock.fill").font(.system(size: 11, weight: .bold))
                    Text(blockedSummary).font(Typo.body(13, .semibold)).lineLimit(1)
                }
                .foregroundStyle(fg)
                HoldButton(title: "Hold to turn back", duration: 1.4, action: { model.turnBack() }, ink: fg)
            }
            .padding(.top, 8)
        }
    }

    private func fact(_ value: String, _ caption: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 5) {
            Text(value).font(Typo.body(15, .semibold)).monospacedDigit()
            Text(caption.uppercased()).font(Typo.body(11.5, .bold)).tracking(1.2)
        }
        .foregroundStyle(fg)
        .accessibilityElement(children: .combine)
    }

    private var blockedSummary: String {
        let sites = model.blocklist.count, apps = model.appBlocklist.count
        let s = sites == 1 ? "1 site" : "\(sites) sites"
        let a = apps == 1 ? "1 app" : "\(apps) apps"
        return "\(s) and \(a) blocked until the summit"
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
/// turns white where the fill has reached. With `ink`, the button prints on the art
/// instead (the climb poster): a turn-back arrow and the words in that ink over a
/// ruled line, and the accent sweeps along the rule as a thick bar while held.
struct HoldButton: View {
    var title: String
    var duration: Double
    var action: () -> Void
    /// Snapshot hook: draws the fill at this fraction instead of the live press.
    var previewProgress: CGFloat? = nil
    /// Printed style (no box) in this ink.
    var ink: Color? = nil
    @State private var progress: CGFloat = 0

    private let border: CGFloat = 1.2
    private var shape: RoundedRectangle { RoundedRectangle(cornerRadius: 9, style: .continuous) }

    var body: some View {
        let p = previewProgress ?? progress
        if let ink {
            hold(printed(ink, p).contentShape(Rectangle()))
        } else {
            hold(boxed(p).contentShape(shape))
        }
    }

    private func hold<V: View>(_ v: V) -> some View {
        v.onLongPressGesture(minimumDuration: duration) {
            action()
        } onPressingChanged: { pressing in
            withAnimation(pressing ? .linear(duration: duration) : Motion.quick) { progress = pressing ? 1 : 0 }
        }
        .accessibilityAddTraits(.isButton)
        .accessibilityAction { action() }
    }

    private func printed(_ ink: Color, _ p: CGFloat) -> some View {
        HStack(spacing: 6) {
            Image(systemName: "arrow.uturn.backward").font(.system(size: 11, weight: .bold))
            Text(title).font(Typo.body(13, .semibold))
        }
        .foregroundStyle(ink)
        .lineLimit(1)
        .fixedSize()
        .padding(.vertical, 6)
        .overlay(alignment: .bottomLeading) {
            GeometryReader { g in
                ZStack(alignment: .bottomLeading) {
                    Rectangle().fill(ink.opacity(0.6)).frame(height: 1.5)
                    Rectangle().fill(Palette.accent).frame(width: g.size.width * p, height: 3)
                }
                .frame(width: g.size.width, height: g.size.height, alignment: .bottomLeading)
            }
            .allowsHitTesting(false)
        }
        .accessibilityElement(children: .ignore)
        .accessibilityLabel(title)
        .accessibilityHint("Press and hold to end the climb early.")
    }

    private func boxed(_ p: CGFloat) -> some View {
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
    }

    private func label(_ color: Color) -> some View {
        Text(title)
            .font(Typo.body(12.5, .semibold))
            .foregroundStyle(color)
            .lineLimit(1)
            .fixedSize()
    }
}
