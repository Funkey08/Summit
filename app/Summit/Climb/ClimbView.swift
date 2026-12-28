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
    /// The climb and summit pages' one left edge: the logo's (it sits right of the window's
    /// traffic lights), shared by the kicker, the title and the printed block.
    static let printMargin: CGFloat = TopBar.leading

    var body: some View {
        if let s = model.session, let m = model.climbMountain {
            let p = model.progress()
            ZStack(alignment: .bottomLeading) {
                SceneHost(mountain: m, progress: p, now: model.now, focusX: Self.focusX, look: model.climbLook)
                    .ignoresSafeArea()
                GeometryReader { geo in
                    let w = geo.size
                    let topInk = dark(m, p, w, CGRect(x: 0, y: 0, width: w.width, height: TopBar.height))
                    let block = CGRect(x: Self.printMargin, y: w.height - 250,
                                       width: min(560, w.width - 2 * Self.printMargin), height: 230)
                    // By day there is no wash at all (the user: no "white fog" in the bottom left): the
                    // block prints in the ink the ground under each line needs (`DayPrint.placed`, flat
                    // inks, no edge; keyline/shadow by snapshot env). At night cream over the dusk wash.
                    let day = topInk
                    let bottomInk = dark(m, p, w, block)
                    let spans = PrintClearance.climbSpans(task: s.task)
                    let fit0 = PrintClearance.fit(
                        edges: BackdropTone.horizontalEdges(mountain: m, library: libs.library, look: model.climbLook, size: w,
                                                            focusX: Self.focusX, rect: PrintClearance.scanRect(w), progress: p),
                        window: w, spans: spans, tucks: [0, 8, 12], label: "climb \(m.id)")
                    let placed = day && DayPrint.current == .placed
                        ? PrintPlacement.place(spans: spans, fit: fit0, window: w, widths: [400, 400, 370, 450, PrintClearance.taskWidth(s.task)], extremes: { r in
                            BackdropTone.extremes(mountain: m, library: libs.library, look: model.climbLook, size: w,
                                                  focusX: Self.focusX, rect: r, progress: p)
                        }, ceiling: ClimbTitle.placement(mountain: m, progress: p, window: w, look: model.climbLook,
                                                         focusX: Self.focusX, library: libs.library).bottom + PrintPlacement.titleGap,
                           summit: BackdropTone.summit(mountain: m, library: libs.library, look: model.climbLook, size: w,
                                                       focusX: Self.focusX, progress: p),
                           crowns: { r in
                            BackdropTone.crownShare(mountain: m, library: libs.library, look: model.climbLook, size: w,
                                                    focusX: Self.focusX, rect: r, progress: p)
                        }, label: "climb \(m.id)") : nil
                    let fit = placed.map { PrintClearance.Fit(dy: $0.dy, gap: $0.gap, tuck: $0.tuck) } ?? fit0
                    // Image looks: on busy ground (palms, rock teeth, roofs under the block; the look's busy map)
                    // every line keeps its own placed ink and gets a crisp 1 pt keyline in the opposite ink
                    // (PrintKeyline per line), by day and at night (cream over the dusk wash). Colour Block:
                    // busyShare is nil.
                    let busy = BackdropTone.busyShare(mountain: m, library: libs.library, look: model.climbLook, size: w,
                                                      focusX: Self.focusX, rect: block.offsetBy(dx: 0, dy: -fit.dy),
                                                      progress: p)
                    // Anchored moving sprites (prayer flags, banners, surf) under the block switch the keyline on
                    // too: their motion is not in the still the busy map reads.
                    let blockNow = block.offsetBy(dx: 0, dy: -fit.dy)
                    let spriteUnder = BackdropTone.anchoredSprites(mountain: m, size: w, focusX: Self.focusX)?
                        .contains { $0.intersects(blockNow) } ?? false
                    let _ = (spriteUnder && ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil)
                        ? FileHandle.standardError.write("sprites under climb block \(m.id)\n".data(using: .utf8)!) : ()
                    let keyline = (busy ?? 0) >= BackdropTone.busyKeyline || spriteUnder
                    // Span order: readout, trail, facts, footer, task.
                    let inks = placed.map { r in
                        ClimbPrint.Inks(task: r.inks.count > 4 ? r.inks[4] : bottomInk, readout: r.inks[0], trail: r.inks[1],
                                        facts: r.inks[2], footer: r.inks[3])
                    }
                    ZStack(alignment: .bottomLeading) {
                        // The wash rises with the block when it moves up off a shoreline.
                        if !day {
                            PosterWash(darkInk: bottomInk, width: w.width, alpha: nil, height: 360 + max(0, fit.dy))
                        }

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

                        ClimbPrint(session: s, mountain: m, progress: p, darkInk: bottomInk, taskGap: fit.gap, tuck: fit.tuck,
                                   offsetShadow: day, inks: inks, edge: keyline ? .keyline : nil)
                            .padding(.leading, Self.printMargin)
                            .padding(.bottom, ExpeditionView.Layout.ticketInset + 4 + fit.dy)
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

/// Keeps every printed line of the lower block off the scene's strong horizontal edges
/// (a lake's shoreline running the width of the window): the block moves up or down a
/// little and/or the task line rises from the readout, the least that leaves every line's
/// glyph box `clear` pt from every edge. Spans are each line's glyph box in pt above the
/// window's bottom with the block at its usual place (measured from the snapshots);
/// `true` marks the task line(s), which move with the gap.
enum PrintClearance {
    /// group 0: lines under the readout (move with dy); 1: the readout row (dy - tuck);
    /// 2: the task line(s) (dy - tuck + gap).
    typealias Span = (lo: CGFloat, hi: CGFloat, group: Int)
    struct Fit { var dy: CGFloat = 0; var gap: CGFloat = 0; var tuck: CGFloat = 0 }

    /// The far shore's zone: where the task line and the big readout print (the lower lines
    /// sit on the near ground and its own edges are part of the foreground they print on).
    static func scanRect(_ w: CGSize) -> CGRect {
        CGRect(x: ExpeditionView.Layout.margin, y: max(0, w.height - 280),
               width: min(520, w.width - 2 * ExpeditionView.Layout.margin), height: 170)
    }

    /// The task line's printed width (one line; two lines fill the 520 pt column).
    static func taskWidth(_ task: String?) -> CGFloat {
        guard let task, let f = NSFont(name: "AvenirNext-Medium", size: 17) else { return 300 }
        return min(520, (task as NSString).size(withAttributes: [.font: f]).width + 8)
    }

    static func twoLines(_ task: String?) -> Bool {
        guard let task, let f = NSFont(name: "AvenirNext-Medium", size: 17) else { return false }
        return (task as NSString).size(withAttributes: [.font: f]).width > 516
    }

    /// Climb: task, readout (+ next camp), trail line, facts, blocked + Hold (with its rule).
    static func climbSpans(task: String?) -> [Span] {
        var s: [Span] = [(131, 195, 1), (100, 116, 0), (66, 82, 0), (26, 48, 0)]
        if task != nil { s.append((216, twoLines(task) ? 259 : 236, 2)) }
        return s
    }

    /// Summit: task, readout with the stamp beside it, facts, links (with their rules).
    static func summitSpans(task: String?) -> [Span] {
        var s: [Span] = [(94, 172, 1), (70, 89, 0), (26, 50, 0)]
        if task != nil { s.append((189, twoLines(task) ? 231 : 209, 2)) }
        return s
    }

    /// `tucks`: how far the readout may sink toward the trail line (the digits have no
    /// descenders; the climb has ~15 pt of empty descent there, the summit's stamp none).
    /// `fewerMisses` (summit): among fits with the same worst line, prefer the one that keeps
    /// more lines clear of every edge (the climb keeps its cheapest fit).
    static func fit(edges: [CGFloat], window: CGSize, spans: [Span], tucks: [CGFloat] = [0], clear: CGFloat = 8,
                    fewerMisses: Bool = false, label: String = "") -> Fit {
        let e = edges.map { window.height - $0 }
        func worst(_ f: Fit) -> CGFloat {
            var m = CGFloat.infinity
            for s in spans {
                let off = f.dy - (s.group >= 1 ? f.tuck : 0) + (s.group == 2 ? f.gap : 0)
                let lo = s.lo + off, hi = s.hi + off
                for y in e { m = min(m, y < lo ? lo - y : (y > hi ? y - hi : -min(y - lo, hi - y))) }
            }
            return m
        }
        func misses(_ f: Fit) -> Int {
            var n = 0
            for s in spans {
                let off = f.dy - (s.group >= 1 ? f.tuck : 0) + (s.group == 2 ? f.gap : 0)
                let lo = s.lo + off, hi = s.hi + off
                for y in e where y > lo - clear && y < hi + clear { n += 1 }
            }
            return n
        }
        var best = Fit()
        if worst(best) < clear {
            var bestCost = CGFloat.infinity, bestWorst = -CGFloat.infinity, bestMisses = Int.max
            for tuck in tucks {
                for dy in stride(from: CGFloat(-10), through: 76, by: 2) {
                    for gap in stride(from: CGFloat(0), through: 24, by: 2) {
                        let f = Fit(dy: dy, gap: gap, tuck: tuck)
                        let w = worst(f), cost = abs(dy) + gap * 1.5 + tuck * 0.5
                        if w >= clear, cost < bestCost || bestWorst < clear { best = f; bestCost = cost; bestWorst = w }
                        else if bestWorst < clear, w > bestWorst { best = f; bestWorst = w; bestMisses = misses(f) }
                        // Same worst line: prefer the fit that keeps more lines clear of every edge.
                        else if fewerMisses, bestWorst < clear, w == bestWorst, misses(f) < bestMisses { best = f; bestMisses = misses(f) }
                    }
                }
            }
            // Still through a line at its best: leave the block where it was (a big move
            // that does not clear the edge only costs the layout).
            if bestWorst < -6 { best = Fit() }
        }
        if ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil {
            let line = String(format: "printfit %@ %dx%d dy=%.0f gap=%.0f tuck=%.0f clear %.0f -> %.0f", label,
                              Int(window.width), Int(window.height), best.dy, best.gap, best.tuck,
                              min(999, worst(Fit())), min(999, worst(best)))
            if logged.insert(line).inserted { FileHandle.standardError.write((line + "\n").data(using: .utf8)!) }
        }
        return best
    }
    private static var logged: Set<String> = []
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
    /// The wash's height above the window's bottom.
    var height: CGFloat = 360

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

    /// 0 -> 1 at a constant rate with eased ends (15% each side).
    static func ramp(_ t: Double) -> Double {
        let e = 0.15
        if t < e { return (t * t / (2 * e)) / (1 - e) }
        if t > 1 - e { return 1 - ((1 - t) * (1 - t) / (2 * e)) / (1 - e) }
        return (t - e / 2) / (1 - e)
    }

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
        // Held under the printed block (to x 460), then fades out over the rest of the window
        // (to 16 pt from its right edge) at a near-constant rate with eased ends (11 stops): the
        // slowest fade the window allows, so no column-to-column step reads as a band.
        let hold: CGFloat = 460, end = max(hold + 200, w - 16)
        let fade: [Gradient.Stop] = [.init(color: .black, location: 0)] + (0...10).map { i in
            let t = Double(i) / 10
            let x = hold + (end - hold) * CGFloat(t)
            return Gradient.Stop(color: .black.opacity(1 - Self.ramp(t)), location: min(1, x / w))
        }
        LinearGradient(stops: rise, startPoint: .top, endPoint: .bottom)
            .frame(height: height)
            .frame(maxWidth: .infinity)
            .mask(LinearGradient(stops: fade, startPoint: .leading, endPoint: .trailing))
            .opacity(a > 0.005 && ProcessInfo.processInfo.environment["SUMMIT_NO_WASH"] == nil ? 1 : 0)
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

    struct Placement { var x: CGFloat; var top: CGFloat; var size: CGFloat; var width: CGFloat; var day: Bool
        var height: CGFloat = 0
        /// The title block's foot (kicker + name) in window points.
        var bottom: CGFloat { top + height }
    }

    /// A lighter, slightly smaller cap than the Expedition's title, so the name on the climb and
    /// summit pages weighs less than the peak (the Expedition keeps Demi Bold at up to 96 pt).
    static let face = "AvenirNextCondensed-Medium"
    static let sizes: [CGFloat] = Array(stride(from: CGFloat(88), through: 40, by: -4))

    private var kicker: String {
        if let caption { return caption }
        let place = mountain.custom ? "Sketched" : mountain.country
        return "\(place)  ·  \(mountain.trail.name)"
    }

    private func placement() -> Placement {
        Self.placement(mountain: mountain, progress: progress, window: window, look: look ?? model.climbLook,
                       focusX: focusX, library: libs.library)
    }

    /// The title's place (also read by the printed block, which stays under it).
    static func placement(mountain m: Mountain, progress: Double, window: CGSize, look: SceneLook, focusX f: CGFloat,
                          library: MountainLibrary?) -> Placement {
        let margin = ClimbView.printMargin
        let maxWidth = max(260, window.width * 0.42 - ExpeditionView.Layout.margin)
        let keepOut = BackdropTone.sky(mountain: m, library: library, look: look, size: window, focusX: f, progress: progress)
        let summit = BackdropTone.summit(mountain: m, library: library, look: look, size: window, focusX: f, progress: progress)
        func ink(_ r: CGRect) -> Bool {
            guard let lum = BackdropTone.luminance(mountain: m, library: library, look: look, size: window,
                                                   focusX: f, rect: r, progress: progress) else { return true }
            return BackdropTone.contrast(PosterTitle.printInkLuminance, lum) >= BackdropTone.contrast(PosterTitle.creamLuminance, lum)
        }
        var last: Placement?
        // Two passes: first every size on the logo's left edge (under the sun or moon when it
        // sits at the margin), and only then sizes slid right past it (c-ui-picked cycle 4: at
        // 1100x720 the 88 pt title slid right of a low sun instead of a smaller one on the edge).
        for slide in [false, true] {
        for step in Self.sizes {
            if !slide, step < 56 { break }
            guard let font = NSFont(name: Self.face, size: step) else { break }
            var w = (m.name.uppercased() as NSString).size(withAttributes: [.font: font, .kern: PosterTitle.tracking(step)]).width
            var size = step
            if w > maxWidth { size = max(step * 0.4, (step * maxWidth / w).rounded(.down) - 1); w = maxWidth }
            let fnt = NSFont(name: Self.face, size: size) ?? font
            let height = 24 + fnt.ascender - fnt.descender
            let base = TopBar.height + 22
            var top = base
            // Step under any sun, moon or cloud the block would print over.
            for _ in 0..<3 {
                let block = CGRect(x: margin, y: top, width: w, height: height)
                guard let k = keepOut.filter({ $0.insetBy(dx: -16, dy: -16).intersects(block) }).map(\.maxY).max() else { break }
                top = k + 16
            }
            // Candidates: on the margin under the sun or moon; else at the usual height,
            // slid right past it (up to 160 pt), like the Expedition's title.
            var spots: [(x: CGFloat, top: CGFloat)] = [(margin, top)]
            if slide, top > base { spots += stride(from: margin + 8, through: margin + 160, by: 8).map { ($0, base) } }
            for (x, top) in spots {
                let block = CGRect(x: x, y: top, width: w, height: height)
                let caps = CGRect(x: x, y: top + 24 + fnt.ascender - fnt.capHeight, width: w, height: fnt.capHeight)
                let place = Placement(x: x, top: top, size: size, width: w, day: ink(caps), height: height)
                if last == nil || x == margin { last = place }
                // (A block stepped to exactly 16 pt under the sun only touches its keep-out:
                // CGRect.intersects counts a shared edge, which slid the 1100x720 title off the edge.)
                if keepOut.contains(where: { $0.insetBy(dx: -16, dy: -16).intersects(block.insetBy(dx: 0.5, dy: 0.5)) }) {
                    if !slide, ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil {
                        FileHandle.standardError.write("climbtitle-reject \(m.id) \(Int(window.width)) size=\(Int(size)) top=\(Int(top)) keepout=\(keepOut.map { "\(Int($0.minX)),\(Int($0.minY)),\(Int($0.width))x\(Int($0.height))" })\n".data(using: .utf8)!)
                    }
                    continue
                }
                if let s = summit, x + w + 48 > s.x, block.maxY + 48 > s.y { continue }
                if let land = BackdropTone.landTop(mountain: m, library: library, look: look, size: window, focusX: f,
                                                   from: x - 16, to: x + w + 8, progress: progress),
                   land < caps.maxY + 16 {
                    if !slide, ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil {
                        FileHandle.standardError.write("climbtitle-reject \(m.id) \(Int(window.width)) size=\(Int(size)) top=\(Int(top)) land=\(Int(land)) capsfoot=\(Int(caps.maxY))\n".data(using: .utf8)!)
                    }
                    continue
                }
                Self.log(m, place, window)
                return place
            }
        }
        }
        return last ?? Placement(x: margin, top: TopBar.height + 22, size: 40, width: 200, day: true, height: 80)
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
            HStack(alignment: .firstTextBaseline, spacing: KickerFlag.gap) {
                if caption == nil, !mountain.custom, let code = mountain.countryCode, !code.isEmpty {
                    KickerFlag(code: code)
                }
                Text(kicker)
                    .font(Typo.body(12, .semibold))
                    .textCase(.uppercase)
                    .tracking(2.4)
                    .foregroundStyle(fill)
                    .lineLimit(1)
            }
            Text(mountain.name)
                .font(.custom(Self.face, size: place.size))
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
    /// Extra room under the task line (keeps it off a shoreline; `PrintClearance`).
    var taskGap: CGFloat = 0
    /// How far the readout row sinks toward the trail line (into its empty descent).
    var tuck: CGFloat = 0
    /// By day (no wash): the day print's edge treatment (`DayPrint`; none for `placed`).
    var offsetShadow = false
    /// `DayPrint.placed`: each line's own ink (true = print ink, false = cream).
    struct Inks { var task, readout, trail, facts, footer: Bool }
    var inks: Inks? = nil
    /// Overrides the day print's edge style (image looks on busy ground: `.keyline`); nil = `DayPrint.current`.
    var edge: DayPrint? = nil

    private var fg: Color { darkInk ? PosterTitle.printInk : PosterTitle.cream }
    private func ink(_ k: KeyPath<Inks, Bool>) -> Color {
        guard let inks else { return fg }
        return inks[keyPath: k] ? PosterTitle.printInk : PosterTitle.cream
    }

    /// Busy ground with per-line inks: each row keeps its own ink and is keyed in that ink's opposite
    /// (a cream line gets a dark keyline, a dark line a cream one) instead of one ink for the block.
    private var lineKeyline: Bool { edge == .keyline && inks != nil }

    /// The row's keyline in the opposite of its own ink (only with `lineKeyline`).
    @ViewBuilder private func keyed<V: View>(_ v: V, _ k: KeyPath<Inks, Bool>) -> some View {
        if lineKeyline, let inks {
            v.modifier(PrintKeyline(on: true, darkInk: inks[keyPath: k], style: .keyline))
        } else {
            v
        }
    }

    var body: some View {
        // A busy-ground keyline (`edge`) prints by day and at night alike; the plain day edge only by day.
        content.modifier(PrintKeyline(on: !lineKeyline && (offsetShadow || edge == .keyline), darkInk: darkInk,
                                      style: edge ?? .current))
            // Snapshot-only: the bare art under the block, for the contrast measures.
            .opacity(ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_NO_PRINT"] == nil ? 1 : 0)
    }

    @ViewBuilder private var content: some View {
        let pos = mountain.trail.position(at: progress)
        // Snapshots with SUMMIT_SNAPSHOT_HOUR show that in-game hour (the scene is shifted to it as well).
        let hour = SceneHost.snapshotHour ?? model.climbHour(mountain, at: progress)
        let next = mountain.trail.nextCamp(after: progress)
        let left = session.remainingMs(at: model.now.timeIntervalSince1970 * 1000)
        VStack(alignment: .leading, spacing: 0) {
            if let task = session.task {
                keyed(Text(task)
                    .font(Typo.body(17, .medium))
                    .foregroundStyle(ink(\.task)), \.task)
                    .lineLimit(2)
                    .frame(maxWidth: 520, alignment: .leading)
                    .fixedSize(horizontal: false, vertical: true)
                    .padding(.bottom, taskGap)
            }
            keyed(HStack(alignment: .firstTextBaseline, spacing: 0) {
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
            .foregroundStyle(ink(\.readout)), \.readout)
            .accessibilityElement(children: .combine)
            .padding(.bottom, -tuck)
            keyed(TrailProgress(mountain: mountain, progress: progress, rail: ink(\.trail).opacity(0.35), campAhead: ink(\.trail).opacity(0.7))
                .frame(width: 400, height: 14), \.trail)
                .padding(.top, 2)
            keyed(HStack(alignment: .firstTextBaseline, spacing: 22) {
                fact(SummitFormat.remaining(left), "left")
                fact(SummitFormat.clock(hour), "local time")
                fact(SummitFormat.elevation(mountain.elevation) + " m", "summit")
            }, \.facts)
            .padding(.top, 12)
            keyed(HStack(alignment: .center, spacing: 22) {
                HStack(spacing: 6) {
                    Image(systemName: "lock.fill").font(.system(size: 11, weight: .bold))
                    Text(blockedSummary).font(Typo.body(13, .semibold)).lineLimit(1)
                }
                .foregroundStyle(ink(\.footer))
                HoldButton(title: "Hold to turn back", duration: 1.4, action: { model.turnBack() }, ink: ink(\.footer))
            }, \.footer)
            .padding(.top, 8)
        }
    }

    private func fact(_ value: String, _ caption: String) -> some View {
        HStack(alignment: .firstTextBaseline, spacing: 5) {
            Text(value).font(Typo.body(15, .semibold)).monospacedDigit()
            Text(caption.uppercased()).font(Typo.body(11.5, .bold)).tracking(1.2)
        }
        .foregroundStyle(ink(\.facts))
        .accessibilityElement(children: .combine)
    }

    private var blockedSummary: String {
        let sites = model.blocklist.count, apps = model.appBlocklist.count
        let s = sites == 1 ? "1 site" : "\(sites) sites"
        let a = apps == 1 ? "1 app" : "\(apps) apps"
        return "\(s) and \(a) blocked until the summit"
    }
}

/// How the climb and summit pages print by day, with no wash (the user: no "white fog").
/// Production uses `standard`; the snapshot-only env `SUMMIT_SNAPSHOT_PRINT=keyline|placed|shadow`
/// renders the others so a blind review can compare them.
enum DayPrint: String {
    /// A 1 pt keyline round every glyph (four offset copies in the opposite ink).
    case keyline
    /// Plain ink, no keyline: each line takes the ink its own ground needs (worst 1%), and the
    /// block rises a little when that puts the weakest line on calmer ground.
    case placed
    /// Plain ink plus ONE flat copy 1 pt down-right in the opposite ink (a misregistered plate).
    case shadow

    /// Placed: the best worst-1% ground contrast of the three on every measured day page, and
    /// flat inks with no edge at all, as a printed poster would (c-ui-picked cycle 3).
    static let standard: DayPrint = .placed
    static let current: DayPrint = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_PRINT"]
        .flatMap(DayPrint.init(rawValue:)) ?? standard
}

/// The day print's edge treatment (no blur): `keyline` = four 1 pt copies round the glyph,
/// `shadow` = one 1 pt copy down-right at 45%, `placed` = none.
struct PrintKeyline: ViewModifier {
    var on: Bool
    var darkInk: Bool
    var style: DayPrint = .current

    func body(content: Content) -> some View {
        if on, style == .keyline {
            let shade = darkInk ? PosterTitle.cream.opacity(0.88) : PosterTitle.printInk.opacity(0.85)
            content
                .shadow(color: shade, radius: 0, x: 1, y: 0)
                .shadow(color: shade, radius: 0, x: -1, y: 0)
                .shadow(color: shade, radius: 0, x: 0, y: 1)
                .shadow(color: shade, radius: 0, x: 0, y: -1)
        } else if on, style == .shadow {
            let shade = darkInk ? PosterTitle.cream.opacity(0.45) : PosterTitle.printInk.opacity(0.45)
            content.shadow(color: shade, radius: 0, x: 1, y: 1)
        } else {
            content
        }
    }
}

/// `DayPrint.placed`: per printed line, the ink (print or cream) with the better worst-1%
/// contrast over the ground under that line, and a small move of the whole block (-8...12 pt
/// from the shoreline fit) when it raises the weakest line's worst contrast (relative to its
/// target: 4.5:1 small print, 3:1 the big readout) by at least 0.1.
enum PrintPlacement {
    struct Result { var dy: CGFloat; var inks: [Bool]; var score: Double; var gap: CGFloat = 0; var tuck: CGFloat = 0
                    var crown: Double = 0 }
    /// Room kept between the title's foot and the printed block's top when the block rises.
    static let titleGap: CGFloat = 36

    static func place(spans: [PrintClearance.Span], fit: PrintClearance.Fit, window w: CGSize,
                      bigGroup: Int = 1, widths: [CGFloat] = [], extremes: (CGRect) -> (lo: Double, hi: Double)?,
                      ceiling: CGFloat? = nil, summit: CGPoint? = nil, crowns: ((CGRect) -> Double?)? = nil,
                      label: String) -> Result {
        let x = ClimbView.printMargin, width = min(500, w.width - 2 * x)
        var crownMax = 0.0
        func eval(_ lift: CGFloat, _ f: PrintClearance.Fit = fit) -> Result {
            var inks: [Bool] = [], score = Double.infinity
            crownMax = 0
            for (i, s) in spans.enumerated() {
                let off = f.dy + lift - (s.group >= 1 ? f.tuck : 0) + (s.group == 2 ? f.gap : 0)
                // Each line's own printed width: a wide box judged the ink by ground the line never covers.
                let lw = i < widths.count ? min(width, widths[i]) : width
                let r = CGRect(x: x, y: w.height - (s.hi + off), width: lw, height: s.hi - s.lo)
                crownMax = max(crownMax, crowns?(r) ?? 0)
                guard let e = extremes(r) else { inks.append(true); continue }
                let dark = BackdropTone.contrast(PosterTitle.printInkLuminance, e.lo)
                let cream = BackdropTone.contrast(PosterTitle.creamLuminance, e.hi)
                inks.append(dark >= cream)
                score = min(score, max(dark, cream) / (s.group == bigGroup ? 3 : 4.5))
            }
            return Result(dy: f.dy + lift, inks: inks, score: score, gap: f.gap, tuck: f.tuck, crown: crownMax)
        }
        var best = eval(0)
        // Small moves only: a big lift (88 pt at 1100x720) put the task and readout on the
        // mountain's flank, which the mountain-first rule forbids.
        for lift in stride(from: CGFloat(-8), through: 12, by: 4) where lift != 0 {
            let r = eval(lift)
            if r.score > best.score + 0.1 { best = r }
        }
        if let ceiling {
            let near = best
            // Calm ground (c-ui-picked cycle 4): a poster never prints over busy foliage, so the
            // block may move anywhere between the window's foot and the title (`ceiling`), off
            // the summit, to the band where its weakest line reads best. Crown-coloured ground
            // under any line and the size of the move cost a little, so a tie stays low. Away
            // from the shoreline fit's own range the block drops its gap/tuck (plain spacing).
            // A move must lift the weakest line by 0.1 (of its target) or the block stays put.
            func cost(_ r: Result) -> Double {
                r.score - 3 * crownMax - 0.0004 * Double(abs(r.dy - fit.dy))
            }
            _ = eval(near.dy - fit.dy)
            var bestCost = cost(near)
            for f in [fit, PrintClearance.Fit()] {
                let top = spans.map { $0.hi + ($0.group == 2 ? f.gap : 0) - ($0.group >= 1 ? f.tuck : 0) }.max() ?? 240
                let maxDy = w.height - ceiling - top
                for dy in stride(from: CGFloat(-10), through: maxDy, by: 4) {
                    // The shoreline fit's spacing only near its own place.
                    if f.gap != 0 || f.tuck != 0, abs(dy - fit.dy) > 16 { continue }
                    let blockTop = w.height - (top + dy), blockFoot = w.height - (dy + 20)
                    if let s = summit, s.x < x + width + 48, s.y > blockTop - 48, s.y < blockFoot + 48 { continue }
                    let r = eval(dy - f.dy, f), c = cost(r)
                    if c > bestCost + 0.02 { best = r; bestCost = c }
                }
            }
            if best.score < near.score + 0.1 { best = near }
        }
        if ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil {
            let line = String(format: "printplaced %@ %dx%d dy=%.0f gap=%.0f tuck=%.0f score=%.2f crown=%.2f ceiling=%.0f inks=%@", label, Int(w.width), Int(w.height),
                              best.dy, best.gap, best.tuck, best.score, best.crown, ceiling ?? -1, best.inks.map { $0 ? "ink" : "cream" }.joined(separator: ","))
            FileHandle.standardError.write((line + "\n").data(using: .utf8)!)
        }
        return best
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
            // The control reads as the poster's one action: an accent turn-back arrow and an
            // accent rule (as Begin on the drawer poster), the words in the backdrop's ink.
            Image(systemName: "arrow.uturn.backward").font(.system(size: 12, weight: .heavy))
                .foregroundStyle(Palette.accent)
            Text(title).font(Typo.body(14, .bold)).foregroundStyle(ink)
        }
        .lineLimit(1)
        .fixedSize()
        .padding(.vertical, 6)
        .overlay(alignment: .bottomLeading) {
            GeometryReader { g in
                ZStack(alignment: .bottomLeading) {
                    Rectangle().fill(Palette.accent).frame(height: 2)
                    Rectangle().fill(Palette.accentDeep).frame(width: g.size.width * p, height: 4)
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
