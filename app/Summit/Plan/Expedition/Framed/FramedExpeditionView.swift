// The luggage-tag layout (c-poster-tag, night 2026-12-27) as the "Framed print" Settings
// alternative beside the ticket ExpeditionView. It opens framed; its small toggle still
// switches to full bleed. Types renamed (Tag*) so they never clash with the ticket's.
import AppKit
import SummitCore
import SummitScene
import SwiftUI

/// Expedition as a framed travel print. The scene is laid out inside the
/// picture area of a paper print (thin border, deeper bottom margin), so its
/// foreground runs off the picture's edge naturally instead of being cut by the
/// margin. The margin carries the peak name in poster capitals and the climb
/// settings as quiet printed lines, where each value is its own control (click
/// opens a printed slip above the margin; arrow keys and VoiceOver step it). The
/// task is written by hand on a kraft luggage tag that sits in the margin, and
/// the Begin climb stamp opens the permit. Nothing sits over the summit.
///
/// Type: three styles only: the poster face (title, stamp), one tracked caps
/// style (every small line), and the hand (the task).
///
/// Two states, one control (the frame button beside the peak arrows, ⌘⇧F): the
/// framed print, and full bleed, where the art fills the window like a wallpaper
/// and the same title, settings and tag sit over its foreground as cream print
/// with a flat ink offset (no card, no scrim).
struct FramedExpeditionView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @AppStorage("framedExpeditionFullBleed") private var storedBleed = false
    /// The scene's sun and moon discs in window points (full bleed keeps the title off them).
    @State private var discs: [CGRect] = []
    /// The summit in window points (full bleed keeps the title left of it).
    @State private var summit: CGPoint?
    /// The land's top edge, one y every `SceneSkylineKey.step` pt (full bleed keeps the title above it).
    @State private var skyline: [CGFloat] = []
    /// Snapshot-only: SUMMIT_SNAPSHOT_FRAME=bleed|framed (the live app never sets it).
    private static let forcedFrame = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_FRAME"]

    private var bleed: Bool { Self.forcedFrame.map { $0 == "bleed" } ?? storedBleed }

    var body: some View {
        ZStack(alignment: .bottom) {
            TagPrint.paper.ignoresSafeArea()
            GeometryReader { geo in
                let pic = bleed ? CGRect(origin: .zero, size: geo.size) : TagPrint.picture(in: geo.size)
                ZStack {
                    if let m = model.planMountain {
                        SceneHost(mountain: m, progress: 0, focusX: 0.66, look: model.look)
                            .onPreferenceChange(SceneDiscsKey.self) { value in
                                MainActor.assumeIsolated { if value != discs { discs = value } }
                            }
                            .onPreferenceChange(SceneSummitKey.self) { value in
                                MainActor.assumeIsolated { if value != summit { summit = value } }
                            }
                            .onPreferenceChange(SceneSkylineKey.self) { value in
                                MainActor.assumeIsolated { if value != skyline { skyline = value } }
                            }
                            .id(m.id)
                            .transition(.opacity)
                    }
                }
                .frame(width: pic.width, height: pic.height)
                .clipped()
                .position(x: pic.midX, y: pic.midY)
            }
            .ignoresSafeArea()
            if !bleed {
                PrintBorder()
                    .allowsHitTesting(false)
                    .transition(.opacity)
            }
            PosterMargin(discs: bleed ? discs : [], summit: bleed ? summit : nil,
                         skyline: bleed ? skyline : [], toggleFrame: {
                if Self.forcedFrame == nil {
                    withAnimation(Motion.respecting(reduceMotion, Motion.page)) { storedBleed.toggle() }
                }
            })
            .environment(\.tagPosterBleed, bleed)
        }
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
    }
}

private struct PosterBleedKey: EnvironmentKey { static let defaultValue = false }
private struct PosterLightSkyKey: EnvironmentKey { static let defaultValue = false }

extension EnvironmentValues {
    /// True while the Expedition is full bleed: printed words sit over the art, not on paper.
    var tagPosterBleed: Bool {
        get { self[PosterBleedKey.self] }
        set { self[PosterBleedKey.self] = newValue }
    }
    /// Full bleed only: the words stand on a pale (day or dawn) sky, so they print in ink.
    var tagPosterLightSky: Bool {
        get { self[PosterLightSkyKey.self] }
        set { self[PosterLightSkyKey.self] = newValue }
    }
}

/// Whether the scene's sky at set-off is pale (day, golden hour) rather than dark (blue hour, night).
@MainActor
func tagPosterLightSky(_ m: Mountain, look: SceneLook) -> Bool {
    let hour = m.trail.hour(at: 0) + look.hourShift(for: m)
    let sky = SkyState(mountain: m, hour: hour)
    func dark(_ p: SkyPhase) -> Double { p == .night || p == .blue ? 1 : 0 }
    let d = sky.from == sky.to ? dark(sky.from) : dark(sky.from) * (1 - sky.blend) + dark(sky.to) * sky.blend
    return d < 0.5
}

/// Ink for printed words. On paper: the print ink. Full bleed: cream print with a
/// flat 1 pt ink offset (no blur), legible over light and dark foregrounds.
private struct PrintInk: ViewModifier {
    var color: Color
    @Environment(\.tagPosterBleed) private var bleed
    @Environment(\.tagPosterLightSky) private var lightSky

    func body(content: Content) -> some View {
        if bleed && !lightSky {
            let c = color == TagPrint.muted ? TagPrint.paper.opacity(0.9) : (color == Palette.ink ? TagPrint.paper : color)
            content.foregroundStyle(c)
                // Full bleed sets its words in the open sky (title) or on the quiet foot band
                // (settings), so one light flat offset is enough: no outline halo, no blur.
                .shadow(color: Palette.ink.opacity(0.45), radius: 0, x: 1.5, y: 1.5)
        } else {
            content.foregroundStyle(color)
        }
    }
}

/// Print geometry, paper and the margin's three type styles.
enum TagPrint {
    static let border: CGFloat = 12
    static let margin: CGFloat = 148
    /// Full bleed: height of the flat ink foot band that carries the settings line.
    static let footBand: CGFloat = 52
    /// Full bleed: the title block's top, clear of the tab bar, in the open sky.
    static let skyTop: CGFloat = 70
    /// The print's paper, a touch warmer than the card paper so it reads as stock.
    static let paper = Color(hex: 0xF6F0E2)
    /// Secondary print ink: 6.7:1 on the paper (WCAG AA for small text needs 4.5).
    static let muted = Color(hex: 0x57534B)
    /// The stamp's deep vermilion: 4.6:1 on the tag (the accent itself is 2.5:1 there).
    static let stampInk = Color(hex: 0xA63412)
    /// The tag's kraft card.
    static let kraft = Color(hex: 0xD8C29B)
    static let kraftEdge = Color(hex: 0xB79F78)
    /// The one small style: tracked capitals.
    static let capsSize: CGFloat = 11.5
    static let capsTracking: CGFloat = 1.8

    /// The picture's rectangle inside the paper for a window of `size`.
    static func picture(in size: CGSize) -> CGRect {
        CGRect(x: border, y: border,
               width: max(0, size.width - 2 * border),
               height: max(0, size.height - border - margin))
    }
}

extension View {
    /// The margin's tracked-caps style (every small printed line).
    func tagPrintCaps(_ color: Color = Palette.ink) -> some View {
        font(Typo.body(TagPrint.capsSize, .semibold))
            .textCase(.uppercase)
            .tracking(TagPrint.capsTracking)
            .modifier(PrintInk(color: color))
    }
}

/// The paper border (sides and top) and the keyline around the picture.
private struct PrintBorder: View {
    var body: some View {
        GeometryReader { geo in
            let pic = TagPrint.picture(in: geo.size)
            Path { p in
                p.addRect(CGRect(origin: .zero, size: geo.size))
                p.addRect(pic)
            }
            .fill(TagPrint.paper, style: FillStyle(eoFill: true))
            Rectangle()
                .strokeBorder(Palette.ink.opacity(0.55), lineWidth: 0.75)
                .frame(width: pic.width, height: pic.height)
                .offset(x: pic.minX, y: pic.minY)
        }
        .ignoresSafeArea()
    }
}

// MARK: - Plan edits shared by the printed words, their slips and the arrow keys

@MainActor
private enum PlanEdit {
    static func cycle<T: Equatable>(_ all: [T], _ current: T, _ by: Int, reduce: Bool, _ set: (T) -> Void) {
        guard let i = all.firstIndex(of: current) else { return }
        withAnimation(Motion.respecting(reduce, Motion.standard)) { set(all[(i + by + all.count) % all.count]) }
    }

    static func setLook(_ model: AppModel, reduce: Bool, _ edit: (inout SceneLook) -> Void) {
        var l = model.look
        edit(&l)
        withAnimation(Motion.respecting(reduce, Motion.spring)) { model.look = l }
    }

    static func chooseSeason(_ s: Season, _ model: AppModel, _ mountain: Mountain, reduce: Bool) {
        setLook(model, reduce: reduce) { $0.season = s == SeasonRule.typical(for: mountain) ? nil : s }
    }

    static func stepPeak(_ by: Int, _ model: AppModel, reduce: Bool) {
        let peaks = model.peaks(for: model.plan.minutes)
        guard !peaks.isEmpty else { return }
        let index = peaks.firstIndex { $0.id == model.plan.peakID } ?? 0
        let next = peaks[(index + by + peaks.count) % peaks.count]
        withAnimation(Motion.respecting(reduce, Motion.standard)) { model.selectPeak(next.id) }
    }

    static func hourLabel(_ t: TimeOfDay, _ mountain: Mountain) -> String {
        if let h = t.setOffHour(for: mountain) { return SummitFormat.clock(h) }
        return SummitFormat.clock(mountain.trail.hour(at: 0))
    }
}

// MARK: - The margin

/// Full bleed, crowded skies: the compact title block's name size and arrangement.
struct TagCompactTitle: Equatable {
    var size: CGFloat
    var twoLine: Bool
    /// The pager and frame button beneath the caption (narrow sky) instead of beside it.
    var stacked: Bool
}

/// The printed controls a slip can open from.
enum TagMarginField: String { case peak, length, time, season }

/// Where each printed word sits, so its slip can open lined up with it.
private struct MarginAnchors: PreferenceKey {
    static let defaultValue: [TagMarginField: Anchor<CGRect>] = [:]
    static func reduce(value: inout [TagMarginField: Anchor<CGRect>], nextValue: () -> [TagMarginField: Anchor<CGRect>]) {
        value.merge(nextValue()) { $1 }
    }
}

/// Places one slip with its bottom `bottom` pt above the window's bottom and its
/// leading edge at `anchorX`, clamped so the whole slip stays `inset` inside the window.
private struct SlipPlacement: Layout {
    var anchorX: CGFloat
    var bottom: CGFloat
    var inset: CGFloat
    /// Full bleed: the slip's right edge stays left of this x (22 pt clear of the tag).
    var maxRight: CGFloat? = nil

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        proposal.replacingUnspecifiedDimensions()
    }

    func placeSubviews(in b: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        for s in subviews {
            let size = s.sizeThatFits(.unspecified)
            let right = min(b.maxX - inset, maxRight.map { b.minX + $0 } ?? .infinity)
            let x = max(b.minX + inset, min(b.minX + anchorX, right - size.width))
            s.place(at: CGPoint(x: x, y: b.maxY - bottom), anchor: .bottomLeading, proposal: ProposedViewSize(size))
        }
    }
}

/// The bottom margin of the print: title on the left, the settings beside it,
/// the luggage tag on the right. An open slip rises from the margin's top edge
/// over the foreground, at the left, away from the summit.
private struct PosterMargin: View {
    var discs: [CGRect] = []
    var summit: CGPoint? = nil
    var skyline: [CGFloat] = []
    var toggleFrame: () -> Void
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.tagPosterBleed) private var bleed
    @State private var open: TagMarginField?
    /// The open slip's frame (full bleed draws its ink panel behind it).
    @State private var slipFrame: CGRect?
    private static let space = "posterMargin"
    /// Full bleed: the ink panel's margin around an open slip.
    private static let panelPad: CGFloat = 12
    /// Full bleed: the tag's scale and how far it reaches in from the window's right edge.
    static let bleedTagScale: CGFloat = 0.64
    /// Full bleed: a soft ink gradient (no edge, no blur) under the foot lines, for legibility
    /// over bright foregrounds; it rises higher only while the printed peak list is open.
    private static let scrimClosed: CGFloat = 120
    private static let scrimPeak: CGFloat = 300
    private static let tagReach: CGFloat = TagPrint.border + 20 + 292 * bleedTagScale + 4

    /// Snapshot-only proof (SUMMIT_SNAPSHOT_TITLELOG=<file>, never set by the live app): the laid-out
    /// title block (padding excluded) and its least clearance above the land under it.
    private static func logTitle(_ m: Mountain, _ padded: CGRect, skyline: [CGFloat], size: CGFloat, extra: String = "") {
        guard let path = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_TITLELOG"], !skyline.isEmpty else { return }
        let step = SceneSkylineKey.step
        let lo = max(0, Int((padded.minX / step).rounded(.down)))
        let hi = min(skyline.count - 1, Int((padded.maxX / step).rounded(.up)))
        var clear = CGFloat.infinity
        if lo <= hi { for j in lo...hi { clear = min(clear, skyline[j] - padded.maxY) } }
        let line = "\(m.id)\t" + String(format: "size %.0f\tbox x %.0f-%.0f y %.0f-%.0f\tland clear %.1f",
                          size, padded.minX, padded.maxX, padded.minY, padded.maxY, clear) + "\t\(extra)\n"
        if let h = FileHandle(forWritingAtPath: path) {
            h.seekToEndOfFile(); h.write(Data(line.utf8)); try? h.close()
        } else {
            try? line.write(toFile: path, atomically: true, encoding: .utf8)
        }
    }

    /// Full bleed: where the title block stands in the sky (leading x, top y, width).
    /// Under the tab bar at the left margin; when the sun or the moon would sit behind
    /// the block, it starts just right of the disc if the sky there is wide enough before
    /// the summit (the name then fits that width), else it drops just below the disc.
    private func naturalSpot() -> (x: CGFloat, y: CGFloat, width: CGFloat) {
        let left = TagPrint.border + 28
        let summitRoom = summit.map { $0.x - 56 } ?? (left + 560)
        let zone = CGRect(x: left, y: TagPrint.skyTop, width: 560, height: 150)
        guard let disc = discs.map({ $0.insetBy(dx: -24, dy: -20) }).first(where: { $0.intersects(zone) }) else {
            return (left, TagPrint.skyTop, min(560, summitRoom - left))
        }
        let beside = disc.maxX + 4
        if summitRoom - beside >= 380 {
            return (beside, TagPrint.skyTop, min(560, summitRoom - beside))
        }
        return (left, disc.maxY, min(560, summitRoom - left))
    }

    /// Full bleed: where the title block stands and the largest title size that keeps the
    /// whole block (title, pager, frame button, caption) >= 12 pt above the land at every x it
    /// spans, off the sun/moon and left of the summit. Sizes are tried at the usual spot first
    /// (88, 76, 66, 58, two lines of 48); if none fits there, the block steps right of the cliff.
    private func skySpot(_ m: Mountain) -> (x: CGFloat, y: CGFloat, width: CGFloat, size: CGFloat, compact: TagCompactTitle?) {
        let base = naturalSpot()
        guard !skyline.isEmpty else { return (base.x, base.y, base.width, 88, nil) }
        let left = TagPrint.border + 28
        let summitRoom = summit.map { $0.x - 56 } ?? (left + 560)
        let rings = discs.map { $0.insetBy(dx: -24, dy: -20) }
        let windowW = CGFloat(skyline.count - 1) * SceneSkylineKey.step
        let name = posterName(m.name)
        let caption = TitleBlock.subtitle(m)
        let captionW = TitleMeasure.capsWidth(caption) + 3
        // Single lines 88-44; 48 and 40 stand for two balanced lines at that size.
        let sizes: [CGFloat] = [88, 76, 66, 58, 48, 50, 44, 40]
        let pair = TagPosterTitle.balanced(name)
        func twoLine(_ s: CGFloat) -> Bool { s == 48 || s == 40 }
        func block(_ s: CGFloat) -> CGSize {
            // Title row = the name + 28 + pager (about 115) + 28 + frame button (about 30).
            if twoLine(s) {
                guard let pair else { return CGSize(width: 10_000, height: 10_000) }
                let nameW = max(TitleMeasure.posterWidth(pair.0, s), TitleMeasure.posterWidth(pair.1, s))
                return CGSize(width: max(nameW + 202, captionW), height: 6 + 2.4 * s - 15 * s / 48 + 18)
            }
            let nameW = TitleMeasure.posterWidth(name, s)
            return CGSize(width: max(nameW + 202, captionW), height: 1.2 * s + 21)
        }
        func clearance(_ r: CGRect) -> CGFloat {
            let step = SceneSkylineKey.step
            let lo = max(0, Int((r.minX / step).rounded(.down)))
            let hi = min(skyline.count - 1, Int((r.maxX / step).rounded(.up)))
            guard lo <= hi else { return .infinity }
            var c = CGFloat.infinity
            for j in lo...hi { c = min(c, skyline[j] - r.maxY) }
            return c
        }
        // If no spot clears the land by 12 pt, keep the one that overlaps it least.
        var best: (x: CGFloat, y: CGFloat, width: CGFloat, size: CGFloat, clear: CGFloat)?
        func fits(_ x: CGFloat, _ y: CGFloat, _ s: CGFloat, right: Bool = false) -> Bool {
            let b = block(s)
            let r = CGRect(x: x, y: y, width: b.width, height: b.height)
            if right {
                guard r.maxX <= windowW - left, r.minX >= (summit?.x ?? 0) + 56 else { return false }
            } else {
                guard r.maxX <= summitRoom else { return false }
            }
            guard !rings.contains(where: { $0.intersects(r) }) else { return false }
            let c = clearance(r)
            if c > (best?.clear ?? -.infinity) {
                best = (x, y, right ? b.width : max(b.width, min(560, summitRoom - x)), s, c)
            }
            return c >= 12
        }
        var spots: [(CGFloat, CGFloat)] = [(base.x, base.y)]
        var x = left
        while x < summitRoom - 250 { spots.append((x, TagPrint.skyTop)); x += 8 }
        for (sx, sy) in spots {
            for s in sizes where fits(sx, sy, s) {
                return (sx, sy, max(block(s).width, min(560, summitRoom - sx)), s, nil)
            }
        }
        // No room left of the summit (a cliff fills the left sky): the block stands right of
        // the summit instead, as far left as the sky there allows.
        if let summit {
            var rx = summit.x + 56
            while rx < windowW - left - 250 {
                for s in sizes where fits(rx, TagPrint.skyTop, s, right: true) {
                    return (rx, TagPrint.skyTop, block(s).width, s, nil)
                }
                rx += 16
            }
        }
        // Crowded skies (no normal block clears the land by 12 pt, e.g. the moon at the left
        // and ridges on both sides): a compact block - the name alone on one or two smaller
        // lines, the caption with the pager and frame button on its line (or beneath it when
        // the sky is narrow). Tried only here, so every sky that fits a normal block is unchanged.
        let peaks = model.peaks(for: model.plan.minutes)
        let index = peaks.firstIndex { $0.id == m.id } ?? 0
        let pagerW = 26 + 6 + TitleMeasure.capsWidth("\(index + 1) of \(peaks.count)") + 6 + 26 + 14 + 26
        // Largest name first; at each size the caption row before the stacked (narrower, taller) block.
        let compactSizes: [(CGFloat, Bool)] = [(50, false), (44, false), (44, true), (40, false), (40, true),
                                               (36, false), (36, true), (32, false)]
        let compacts: [TagCompactTitle] = compactSizes.flatMap { p in
            [TagCompactTitle(size: p.0, twoLine: p.1, stacked: false), TagCompactTitle(size: p.0, twoLine: p.1, stacked: true)]
        }
        func compactBlock(_ c: TagCompactTitle) -> CGSize? {
            let nameW: CGFloat, nameH: CGFloat
            if c.twoLine {
                guard let pair else { return nil }
                nameW = max(TitleMeasure.posterWidth(pair.0, c.size), TitleMeasure.posterWidth(pair.1, c.size))
                nameH = 6 + 2.4 * c.size - 15 * c.size / 48
            } else {
                nameW = TitleMeasure.posterWidth(name, c.size)
                nameH = 1.2 * c.size
            }
            // +4 pt: the laid-out compact block stands ~2 pt taller than these sums (log, cycle 9).
            if c.stacked { return CGSize(width: max(nameW, captionW, pagerW), height: nameH + 2 + 18 + 4 + 26 + 4) }
            return CGSize(width: max(nameW, captionW + 16 + pagerW), height: nameH + 2 + 26 + 4)
        }
        var cx = left
        var cspots: [(CGFloat, CGFloat)] = [(base.x, base.y)]
        while cx < summitRoom - 200 { cspots.append((cx, TagPrint.skyTop)); cx += 8 }
        for (sx, sy) in cspots {
            for c in compacts {
                guard let b = compactBlock(c) else { continue }
                let r = CGRect(x: sx, y: sy, width: b.width, height: b.height)
                guard r.maxX <= summitRoom, !rings.contains(where: { $0.intersects(r) }) else { continue }
                if clearance(r) >= 12 { return (sx, sy, b.width, c.size, c) }
            }
        }
        if let best { return (best.x, best.y, best.width, best.size, nil) }
        return (base.x, base.y, base.width, 48, nil)
    }
    var body: some View {
        let m = model.planMountain
        HStack(alignment: .bottom, spacing: 0) {
            if let m {
                if !bleed {
                    TitleBlock(mountain: m, open: $open, toggleFrame: toggleFrame)
                        .frame(minWidth: 250, maxWidth: 540, alignment: .leading)
                        .layoutPriority(1)
                    // A thin printed rule between the title and the settings.
                    Rectangle().fill(Palette.ink.opacity(0.3)).frame(width: 0.75, height: 64)
                        .padding(.horizontal, 26)
                        .padding(.bottom, 4)
                        .accessibilityHidden(true)
                }
                SettingsBlock(mountain: m, open: $open)
                    // Full bleed: the two lines centred in the foot band.
                    .padding(.bottom, bleed ? -10 : 0)
                // >= 26 px clear of the tag's string and eyelet (they hang 34 px left of the tag).
                Spacer(minLength: 60)
            } else {
                Spacer()
            }
            // Full bleed has no paper to set a grommet into: the tag lies on the poster
            // by its own punched hole, with no string tied to the art.
            LuggageTag(enabled: m != nil, strung: !bleed)
                .environment(\.tagPosterBleed, false)
                // Full bleed: a smaller tag seated low on the foot band, so it covers less of
                // the foreground; the framed print keeps the full-size tag in its margin.
                .scaleEffect(bleed ? Self.bleedTagScale : 1, anchor: .bottomTrailing)
                .offset(y: bleed ? 14 : 0)
        }
        .padding(.leading, TagPrint.border + 28)
        .padding(.trailing, TagPrint.border + 20)
        .padding(.bottom, 20)
        .frame(height: TagPrint.margin + TagPrint.border, alignment: .bottom)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
        .overlay(alignment: .topLeading) {
            // Full bleed: the title stands in the open sky at the top left, like a
            // travel poster's headline, away from the summit and the foreground.
            if bleed, let m {
                let spot = skySpot(m)
                TitleBlock(mountain: m, open: $open, toggleFrame: toggleFrame, maxTitle: spot.size, compact: spot.compact)
                    .onGeometryChange(for: CGRect.self) { $0.frame(in: .named(Self.space)) } action: { r in
                        Self.logTitle(m, r, skyline: skyline, size: spot.size,
                                      extra: (spot.compact.map { "compact \($0.twoLine ? "two-line" : "one-line") \($0.stacked ? "stacked" : "row") " } ?? "") + "discs \(discs.map { "\(Int($0.minX))-\(Int($0.maxX))x\(Int($0.minY))-\(Int($0.maxY))" }) summit \(Int(summit?.x ?? -1)) sky \(stride(from: 0, to: skyline.count, by: 4).map { skyline[$0].isFinite ? Int(skyline[$0]) : -1 })")
                    }
                    .frame(maxWidth: max(330, spot.width), alignment: .leading)
                    .padding(.leading, spot.x)
                    .padding(.top, spot.y)
                    // Ink on a pale sky, cream on a dark one (no halo either way).
                    .environment(\.tagPosterLightSky, tagPosterLightSky(m, look: model.look))
                    .transition(.opacity)
            }
        }
        .background(alignment: .bottom) {
            // While a slip is open, a click anywhere else on the poster closes it.
            if open != nil {
                Color.white.opacity(0.001)
                    .contentShape(Rectangle())
                    .onTapGesture { open = nil }
                    .accessibilityHidden(true)
            }
        }
        .overlayPreferenceValue(MarginAnchors.self) { anchors in
            // The slip opens above the margin, lined up with the printed word that was
            // clicked, and slides left only as far as it must to stay inside the print.
            GeometryReader { proxy in
                // Full bleed: length, set-off and season open in place on their own line
                // (SettingsBlock); only the peak list rises, printed straight on the art.
                if let m, let field = open, !bleed || field == .peak {
                    let word = anchors[field].map { proxy[$0] }
                    SlipPlacement(anchorX: (word?.minX ?? TagPrint.border + 22) - 10,
                                  // Framed: every slip opens above the tag's top edge (the tag stands
                                  // in the bottom 148 pt), so no slip ever covers the tag.
                                  // Full bleed: the slip stands on the foot band, on a flat ink panel
                                  // rising from it (never across the art), 22 pt left of the tag.
                                  bottom: bleed ? TagPrint.footBand + Self.panelPad : TagPrint.margin + 10,
                                  inset: bleed ? 10 : TagPrint.border + 10,
                                  maxRight: bleed ? proxy.size.width - Self.tagReach - 22 : nil) {
                        MarginSlip(field: field, mountain: m, open: $open, bare: bleed)
                            .environment(\.tagPosterBleed, bleed)
                            .onGeometryChange(for: CGRect.self) { $0.frame(in: .named(Self.space)) } action: { r in
                                slipFrame = r
                            }
                            .transition(.opacity.combined(with: .offset(y: 8)))
                    }
                }
            }
        }
        .background {
            // Full bleed: no band. A soft ink gradient with no edge lifts the foot lines off
            // bright foregrounds; it reaches higher only while the peak list is open.
            if bleed {
                LinearGradient(stops: [.init(color: Palette.ink.opacity(0), location: 0),
                                       .init(color: Palette.ink.opacity(0.22), location: 0.55),
                                       .init(color: Palette.ink.opacity(0.42), location: 1)],
                               startPoint: .top, endPoint: .bottom)
                    .frame(height: open == .peak ? Self.scrimPeak : Self.scrimClosed)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottom)
                    .ignoresSafeArea()
                    .allowsHitTesting(false)
                    .accessibilityHidden(true)
                    .transition(.opacity)
            }
        }
        .coordinateSpace(.named(Self.space))
        .animation(Motion.respecting(reduceMotion, Motion.quick), value: open)
        .onExitCommand { open = nil }
        .onAppear {
            if let s = model.snapshotExpeditionMenu { open = TagMarginField(rawValue: s) }
        }
        .onChange(of: model.plan.peakID) { _, _ in if open != .peak { open = nil } }
    }
}

/// The peak name in poster capitals, with printed arrows to step through the
/// peaks of the chosen length; the name itself opens the list.
private struct TitleBlock: View {
    var mountain: Mountain
    @Binding var open: TagMarginField?
    var toggleFrame: () -> Void
    /// The largest poster size the title may take (full bleed: what the open sky allows).
    var maxTitle: CGFloat = 88
    /// Full bleed, crowded skies only: a compact block (smaller name, pager on the caption line).
    var compact: TagCompactTitle? = nil
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.tagPosterBleed) private var bleed

    var body: some View {
        if let compact { compactBody(compact) } else { normalBody }
    }

    /// Crowded skies (full bleed): the name alone on its line(s), then the caption with the
    /// pager and frame button beside it (or beneath it when the sky is narrow).
    @ViewBuilder private func compactBody(_ c: TagCompactTitle) -> some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let index = peaks.firstIndex { $0.id == mountain.id } ?? 0
        let controls = HStack(spacing: 14) {
            HStack(spacing: 6) {
                ArrowStamp(symbol: "chevron.left", label: "Previous peak") { PlanEdit.stepPeak(-1, model, reduce: reduceMotion) }
                Text("\(index + 1) of \(peaks.count)")
                    .tagPrintCaps(TagPrint.muted)
                    .monospacedDigit()
                    .fixedSize()
                    .contentTransition(.numericText())
                    .accessibilityHidden(true)
                ArrowStamp(symbol: "chevron.right", label: "Next peak") { PlanEdit.stepPeak(1, model, reduce: reduceMotion) }
            }
            .disabled(peaks.count < 2)
            ArrowStamp(symbol: bleed ? "rectangle.inset.filled" : "arrow.up.left.and.arrow.down.right",
                       label: bleed ? "Show as a framed print" : "Show full bleed",
                       action: toggleFrame)
                .keyboardShortcut("f", modifiers: [.command, .shift])
                .accessibilityValue(bleed ? "Full bleed" : "Framed print")
        }
        let caption = Text(subtitle)
            .tagPrintCaps(TagPrint.muted)
            .lineLimit(1)
            .fixedSize()
            .contentTransition(.opacity)
            .padding(.leading, 3)
        VStack(alignment: .leading, spacing: 2) {
            Button { open = open == .peak ? nil : .peak } label: {
                TagPosterTitle(name: posterName(mountain.name), forced: c)
                    .modifier(PrintInk(color: open == .peak ? (bleed ? Palette.accent : TagPrint.stampInk) : Palette.ink))
                    .padding(.top, 8)
                    .padding(.bottom, -8)
                    .contentTransition(.opacity)
            }
            .buttonStyle(TagPrintedWordStyle(underline: false, active: open == .peak))
            .anchorPreference(key: MarginAnchors.self, value: .bounds) { [.peak: $0] }
            .accessibilityLabel("Peak, \(mountain.name)")
            .accessibilityValue("\(index + 1) of \(peaks.count) \(model.plan.minutes)-minute climbs")
            .accessibilityHint("Opens the list of peaks; arrow keys step through them")
            .accessibilityAdjustableAction { dir in PlanEdit.stepPeak(dir == .increment ? 1 : -1, model, reduce: reduceMotion) }
            .tagArrowKeys { PlanEdit.stepPeak($0, model, reduce: reduceMotion) }
            if c.stacked {
                caption
                controls.padding(.top, 2)
            } else {
                HStack(alignment: .center, spacing: 16) { caption; controls }
            }
        }
    }

    @ViewBuilder private var normalBody: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let index = peaks.firstIndex { $0.id == mountain.id } ?? 0
        VStack(alignment: .leading, spacing: 2) {
            HStack(alignment: .center, spacing: 28) {
                Button { open = open == .peak ? nil : .peak } label: {
                    TagPosterTitle(name: posterName(mountain.name), maxSize: maxTitle)
                        .modifier(PrintInk(color: open == .peak ? (bleed ? Palette.accent : TagPrint.stampInk) : Palette.ink))
                        .padding(.top, 8)
                        .padding(.bottom, -8)
                        .contentTransition(.opacity)
                }
                .buttonStyle(TagPrintedWordStyle(underline: false, active: open == .peak))
                .anchorPreference(key: MarginAnchors.self, value: .bounds) { [.peak: $0] }
                .accessibilityLabel("Peak, \(mountain.name)")
                .accessibilityValue("\(index + 1) of \(peaks.count) \(model.plan.minutes)-minute climbs")
                .accessibilityHint("Opens the list of peaks; arrow keys step through them")
                .accessibilityAdjustableAction { dir in PlanEdit.stepPeak(dir == .increment ? 1 : -1, model, reduce: reduceMotion) }
                .tagArrowKeys { PlanEdit.stepPeak($0, model, reduce: reduceMotion) }
                .layoutPriority(1)

                HStack(spacing: 6) {
                    ArrowStamp(symbol: "chevron.left", label: "Previous peak") { PlanEdit.stepPeak(-1, model, reduce: reduceMotion) }
                    Text("\(index + 1) of \(peaks.count)")
                        .tagPrintCaps(TagPrint.muted)
                        .monospacedDigit()
                        .fixedSize()
                        .contentTransition(.numericText())
                        .accessibilityHidden(true)
                    ArrowStamp(symbol: "chevron.right", label: "Next peak") { PlanEdit.stepPeak(1, model, reduce: reduceMotion) }
                }
                .disabled(peaks.count < 2)
                // The one frame control: framed print <-> full bleed (⌘⇧F).
                ArrowStamp(symbol: bleed ? "rectangle.inset.filled" : "arrow.up.left.and.arrow.down.right",
                           label: bleed ? "Show as a framed print" : "Show full bleed",
                           action: toggleFrame)
                    .keyboardShortcut("f", modifiers: [.command, .shift])
                    .accessibilityValue(bleed ? "Full bleed" : "Framed print")
            }
            Text(subtitle)
                .tagPrintCaps(TagPrint.muted)
                .lineLimit(1)
                .minimumScaleFactor(0.8)
                .contentTransition(.opacity)
                .padding(.leading, 3)
        }
    }

    private var subtitle: String { Self.subtitle(mountain) }

    static func subtitle(_ mountain: Mountain) -> String {
        let place = mountain.custom ? "Sketched" : mountain.country
        return "\(place) · \(SummitFormat.elevation(mountain.elevation)) m · \(mountain.trail.name)"
    }
}

/// Text widths for placing the full-bleed title block before it is laid out.
@MainActor
private enum TitleMeasure {
    static func width(_ s: String, font: NSFont?, tracking: CGFloat) -> CGFloat {
        guard let font else { return CGFloat(s.count) * 40 }
        let w = (s as NSString).size(withAttributes: [.font: font]).width
        return ceil(w + tracking * CGFloat(s.count))
    }
    static func posterWidth(_ name: String, _ size: CGFloat) -> CGFloat {
        width(name, font: NSFont(name: "BebasNeue-Regular", size: size), tracking: size > 70 ? 2 : 1.5)
    }
    static func twoLineWidth(_ name: String) -> CGFloat {
        guard let pair = TagPosterTitle.balanced(name) else { return posterWidth(name, 58) }
        return max(posterWidth(pair.0, 48), posterWidth(pair.1, 48))
    }
    static func capsWidth(_ s: String) -> CGFloat {
        let f = NSFont(name: "AvenirNext-DemiBold", size: TagPrint.capsSize)
        return width(s.uppercased(), font: f, tracking: TagPrint.capsTracking)
    }
}

/// The peak name set like a poster's title: the largest single line that fits,
/// then two balanced lines for long names, never an ellipsis.
private struct TagPosterTitle: View {
    var name: String
    var maxSize: CGFloat = 88
    /// Compact block (crowded skies): exactly this size, one line or two balanced lines.
    var forced: TagCompactTitle? = nil

    var body: some View {
        if let forced { forcedBody(forced) } else { fitting }
    }

    @ViewBuilder private func forcedBody(_ c: TagCompactTitle) -> some View {
        if c.twoLine, let pair = Self.balanced(name) {
            VStack(alignment: .leading, spacing: -15 * c.size / 48) {
                Text(pair.0)
                Text(pair.1)
            }
            .font(Typo.tagPoster(c.size)).tracking(1.5)
            .fixedSize()
            .padding(.top, 6)
            .accessibilityElement(children: .ignore)
            .accessibilityLabel(name)
        } else {
            line(c.size).accessibilityLabel(name)
        }
    }

    @ViewBuilder private var fitting: some View {
        ViewThatFits(in: .horizontal) {
            if maxSize >= 88 { line(88) }
            if maxSize >= 76 { line(76) }
            if maxSize >= 66 { line(66) }
            if maxSize >= 58 { line(58) }
            // Full bleed under a low skyline only: smaller single lines.
            if maxSize == 50 { line(50) }
            if maxSize == 50 || maxSize == 44 { line(44) }
            if let pair = Self.balanced(name) {
                // Two lines set solid (tight leading), so they stand no taller than one 88 pt line.
                let s: CGFloat = maxSize == 40 ? 40 : 48
                VStack(alignment: .leading, spacing: -15 * s / 48) {
                    Text(pair.0)
                    Text(pair.1)
                }
                .font(Typo.tagPoster(s)).tracking(1.5)
                .fixedSize()
                .padding(.top, 6)
                // A crowded foot (the framed print at the minimum window): smaller balanced
                // lines before the last resort, which truncated "NEVADO OJOS D..." (c-ui-layouts).
                if s > 40 { pairBlock(pair, 40) }
                pairBlock(pair, 34)
                pairBlock(pair, 28)
            }
            Text(name).font(Typo.tagPoster(58)).tracking(1.5).lineLimit(1).minimumScaleFactor(0.4)
        }
        .accessibilityLabel(name)
    }

    private func pairBlock(_ pair: (String, String), _ t: CGFloat) -> some View {
        VStack(alignment: .leading, spacing: -15 * t / 48) {
            Text(pair.0)
            Text(pair.1)
        }
        .font(Typo.tagPoster(t)).tracking(1.5)
        .fixedSize()
        .padding(.top, 6)
    }

    private func line(_ size: CGFloat) -> some View {
        Text(name).font(Typo.tagPoster(size)).tracking(size > 70 ? 2 : 1.5).lineLimit(1).fixedSize()
    }

    /// "NEVADO OJOS DEL SALADO" -> ("NEVADO OJOS", "DEL SALADO"): break at the space nearest
    /// the middle; never leave a stub like "MT." alone on a line.
    static func balanced(_ s: String) -> (String, String)? {
        let n = s.count
        let cuts = s.indices.filter { s[$0] == " " }.map { s.distance(from: s.startIndex, to: $0) }
            .filter { $0 >= 5 && n - $0 - 1 >= 5 }
        guard n > 12, let mid = cuts.min(by: { abs($0 - n / 2) < abs($1 - n / 2) }) else { return nil }
        let i = s.index(s.startIndex, offsetBy: mid)
        return (String(s[..<i]), String(s[s.index(after: i)...]))
    }
}

/// "Mount Kilimanjaro" -> "MT. KILIMANJARO": poster style keeps the abbreviation.
private func posterName(_ name: String) -> String {
    var n = name
    if n.hasPrefix("Mount ") { n = "Mt. " + n.dropFirst(6) }
    return n.uppercased()
}

/// The settings as printed lines: "45 MIN · IN AUTUMN" / "SET OFF AT DAWN", with
/// the times they imply beneath in the same caps, in the muted ink.
private struct SettingsBlock: View {
    var mountain: Mountain
    @Binding var open: TagMarginField?
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.tagPosterBleed) private var bleed

    var body: some View {
        let look = model.look
        let facts = PeakFacts(mountain: mountain, look: look)
        let seasons = SeasonRule.applies(to: mountain)
        // Framed: three printed lines in the margin. Full bleed: two lines in the foot band
        // (the two choices on one line, the times they imply beneath).
        let rows = bleed ? AnyLayout(HStackLayout(alignment: .firstTextBaseline, spacing: 0))
                         : AnyLayout(VStackLayout(alignment: .leading, spacing: 9))
        VStack(alignment: .leading, spacing: bleed ? 5 : 9) {
          if bleed, let f = open, f != .peak {
            // Full bleed: the opened setting's choices replace its line, in place (one layer).
            inlineChoices(f)
                .transition(.opacity)
          } else {
          rows {
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                word(.length, "\(model.plan.minutes) min", a11y: "Length, \(model.plan.minutes) minutes") { by in
                    PlanEdit.cycle(Durations.all, model.plan.minutes, by, reduce: reduceMotion) { model.selectDuration($0) }
                }
                if seasons {
                    let shown = look.shownSeason(for: mountain)
                    fixed("  ·  in ")
                    word(.season, shown.lookLabel, a11y: "Season, \(shown.lookLabel)") { by in
                        PlanEdit.cycle(Season.allCases, shown, by, reduce: reduceMotion) {
                            PlanEdit.chooseSeason($0, model, mountain, reduce: reduceMotion)
                        }
                    }
                    .transition(.opacity)
                }
            }
            .padding(.leading, bleed ? 0 : -3)
            if bleed { fixed("  ·  ") }
            HStack(alignment: .firstTextBaseline, spacing: 0) {
                fixed("Set off ")
                word(.time, setOffPhrase(look.timeOfDay), a11y: "Set off, \(look.timeOfDay.label)") { by in
                    PlanEdit.cycle(TimeOfDay.allCases, look.timeOfDay, by, reduce: reduceMotion) { t in
                        PlanEdit.setLook(model, reduce: reduceMotion) { $0.timeOfDay = t }
                    }
                }
            }
          }
          }
            Text("\(facts.gain) climb  ·  \(facts.setOff) to \(facts.topMarked)")
                .tagPrintCaps(TagPrint.muted)
                .monospacedDigit()
                .contentTransition(.numericText())
                .accessibilityLabel("Climb \(facts.gain), set off \(facts.setOff), top at \(facts.top)"
                                    + (facts.topDays == 1 ? " the next day" : facts.topDays > 1 ? ", \(facts.topDays) days later" : ""))
        }
        .fixedSize()
    }

    private func fixed(_ s: String) -> some View {
        Text(s).tagPrintCaps(TagPrint.muted).accessibilityHidden(true)
    }

    /// Full bleed: an opened setting printed as one line of choices on the art, the
    /// chosen one underlined in accent; picking one (or Escape, or a click elsewhere) closes it.
    private func inlineChoices(_ f: TagMarginField) -> some View {
        let (title, items, selection, choose) = MarginSlip.inline(f, model, mountain, reduce: reduceMotion) { open = nil }
        return HStack(alignment: .firstTextBaseline, spacing: 0) {
            Text(title + "  ").tagPrintCaps(TagPrint.muted).accessibilityHidden(true)
            ForEach(Array(items.enumerated()), id: \.element.id) { i, item in
                if i > 0 { fixed(" · ") }
                let on = item.id == selection
                Button { choose(item.id) } label: {
                    Text(item.label)
                        .tagPrintCaps(Palette.ink)
                        .overlay(alignment: .bottom) {
                            Rectangle().fill(Palette.accent).frame(height: 2).offset(y: 3).opacity(on ? 1 : 0)
                        }
                }
                .buttonStyle(TagPrintedWordStyle(underline: false))
                .accessibilityLabel("\(title), \(item.label)" + (item.detail.map { ", \($0)" } ?? ""))
                .accessibilityAddTraits(on ? .isSelected : [])
            }
            Button { open = nil } label: {
                Image(systemName: "xmark").font(.system(size: 8, weight: .heavy)).modifier(PrintInk(color: TagPrint.muted))
            }
            .buttonStyle(TagPrintedWordStyle(underline: false))
            .padding(.leading, 10)
            .accessibilityLabel("Close \(title.lowercased()) choices")
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel("\(title) choices")
    }

    /// One printed value: a button that opens its slip above the margin.
    private func word(_ field: TagMarginField, _ text: String, a11y: String,
                      adjust: @escaping (Int) -> Void) -> some View {
        Button { open = open == field ? nil : field } label: {
            Text(text)
                .tagPrintCaps(Palette.ink)
                .contentTransition(.opacity)
        }
        .buttonStyle(TagPrintedWordStyle(underline: true, active: open == field))
        .anchorPreference(key: MarginAnchors.self, value: .bounds) { [field: $0] }
        .accessibilityLabel(a11y)
        .accessibilityHint("Opens the choices; arrow keys step through them")
        .accessibilityAdjustableAction { dir in adjust(dir == .increment ? 1 : -1) }
        .tagArrowKeys(adjust)
    }

    private func setOffPhrase(_ t: TimeOfDay) -> String {
        switch t {
        case .real: "on the real schedule"
        case .dawn: "at dawn"
        case .morning: "in the morning"
        case .afternoon: "in the afternoon"
        case .evening: "in the evening"
        case .night: "at night"
        }
    }
}

extension View {
    /// Arrow keys on a focused printed word step its value (left/down back, right/up on).
    func tagArrowKeys(_ step: @escaping (Int) -> Void) -> some View {
        onKeyPress(keys: [.leftArrow, .rightArrow, .upArrow, .downArrow]) { press in
            step(press.key == .leftArrow || press.key == .downArrow ? -1 : 1)
            return .handled
        }
    }
}

/// The slip for the open field: peaks as a two-column printed list, the other
/// settings as one printed strip of choices.
private struct MarginSlip: View {
    var field: TagMarginField
    var mountain: Mountain
    @Binding var open: TagMarginField?
    /// Full bleed: printed straight on the art (no paper slip).
    var bare: Bool = false
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    /// The inline choices for a field opened in place (full bleed): title, items, selection, choose.
    @MainActor
    static func inline(_ field: TagMarginField, _ model: AppModel, _ mountain: Mountain, reduce: Bool,
                       close: @escaping () -> Void) -> (String, [TagPrintedSlip.Item], String, (String) -> Void) {
        let look = model.look
        switch field {
        case .peak, .length:
            return ("Length", Durations.all.map { TagPrintedSlip.Item(id: "\($0)", label: "\($0) min", detail: nil) },
                    "\(model.plan.minutes)", { id in
                        if let v = Int(id) { withAnimation(Motion.respecting(reduce, Motion.standard)) { model.selectDuration(v) } }
                        close()
                    })
        case .time:
            return ("Set off", TimeOfDay.allCases.map { TagPrintedSlip.Item(id: $0.rawValue, label: $0 == .real ? "Real schedule" : $0.label,
                                                               detail: PlanEdit.hourLabel($0, mountain)) },
                    look.timeOfDay.rawValue, { id in
                        if let t = TimeOfDay(rawValue: id) { PlanEdit.setLook(model, reduce: reduce) { $0.timeOfDay = t } }
                        close()
                    })
        case .season:
            return ("Season", Season.allCases.map {
                        TagPrintedSlip.Item(id: $0.rawValue, label: $0.lookLabel,
                              detail: $0 == SeasonRule.typical(for: mountain) ? "real climb" : nil)
                    },
                    look.shownSeason(for: mountain).rawValue, { id in
                        if let s = Season(rawValue: id) { PlanEdit.chooseSeason(s, model, mountain, reduce: reduce) }
                        close()
                    })
        }
    }

    var body: some View {
        let look = model.look
        switch field {
        case .peak:
            TagPrintedSlip(title: "\(model.plan.minutes)-minute climbs",
                        items: model.peaks(for: model.plan.minutes).map { .init(id: $0.id, label: $0.name, detail: $0.country) },
                        selection: mountain.id, columns: 2, bare: bare) { id in
                withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(id) }
                open = nil
            }
        case .length:
            TagPrintedSlip(title: "Focus length",
                        items: Durations.all.map { .init(id: "\($0)", label: "\($0) min", detail: nil) },
                        selection: "\(model.plan.minutes)") { id in
                if let v = Int(id) { withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectDuration(v) } }
                open = nil
            }
        case .time:
            TagPrintedSlip(title: "Set off",
                        items: TimeOfDay.allCases.map { .init(id: $0.rawValue, label: $0 == .real ? "Real schedule" : $0.label,
                                                              detail: PlanEdit.hourLabel($0, mountain)) },
                        selection: look.timeOfDay.rawValue) { id in
                if let t = TimeOfDay(rawValue: id) { PlanEdit.setLook(model, reduce: reduceMotion) { $0.timeOfDay = t } }
                open = nil
            }
        case .season:
            let shown = look.shownSeason(for: mountain)
            TagPrintedSlip(title: "Season",
                        items: Season.allCases.map {
                            .init(id: $0.rawValue, label: $0.lookLabel,
                                  detail: $0 == SeasonRule.typical(for: mountain) ? "real climb" : nil)
                        },
                        selection: shown.rawValue) { id in
                if let s = Season(rawValue: id) { PlanEdit.chooseSeason(s, model, mountain, reduce: reduceMotion) }
                open = nil
            }
        }
    }
}

// MARK: - Printed controls

/// A printed value: dotted accent underline, a soft ink wash on hover, and an
/// accent focus ring for the keyboard.
struct TagPrintedWordStyle: ButtonStyle {
    var underline: Bool
    var active: Bool = false

    func makeBody(configuration: Configuration) -> some View {
        WordBody(configuration: configuration, underline: underline, active: active)
    }

    struct WordBody: View {
        let configuration: Configuration
        let underline: Bool
        let active: Bool
        @State private var hover = false
        @Environment(\.isFocused) private var focused
        @Environment(\.tagPosterBleed) private var bleed

        var body: some View {
            // Printed small print, not a web link: a tiny caret marks a value you can
            // change; the solid underline appears only on hover, focus or while open.
            let mark = bleed ? Palette.accent : Palette.accentDeep
            // The caret rides in an overlay so the word keeps its own text baseline.
            configuration.label
                .padding(.trailing, underline ? 11 : 0)
                .overlay(alignment: .trailing) {
                    if underline {
                        Image(systemName: "chevron.down")
                            .font(.system(size: 6.5, weight: .heavy))
                            .foregroundStyle(mark)
                            .shadow(color: bleed ? Palette.ink.opacity(0.85) : .clear, radius: 0, x: 1, y: 1)
                            .rotationEffect(.degrees(active ? 180 : 0))
                            .offset(y: -0.5)
                            .accessibilityHidden(true)
                    }
                }
                .padding(.horizontal, 3)
                .padding(.vertical, 1)
                .overlay(alignment: .bottom) {
                    if underline {
                        Line()
                            .stroke(mark, style: StrokeStyle(lineWidth: active ? 2 : 1.5, lineCap: .round))
                            .frame(height: 2)
                            .padding(.horizontal, 3)
                            .offset(y: 2)
                            .opacity(active || hover || focused ? 1 : 0)
                    }
                }
                .background(
                    // The small printed words get a soft wash; the big title changes ink instead.
                    RoundedRectangle(cornerRadius: 4, style: .continuous)
                        .fill(Palette.ink.opacity(underline && (hover || active) ? (bleed ? 0.3 : 0.06) : 0))
                )
                .overlay(
                    RoundedRectangle(cornerRadius: 5, style: .continuous)
                        .strokeBorder(Palette.accent, lineWidth: focused ? 2 : 0)
                        .padding(-2)
                )
                .opacity(configuration.isPressed ? 0.7 : 1)
                .contentShape(Rectangle())
                .onHover { hover = $0 }
                .animation(Motion.quick, value: hover)
                .focusEffectDisabled()
        }
    }

    nonisolated struct Line: Shape {
        func path(in rect: CGRect) -> Path {
            Path { p in p.move(to: CGPoint(x: rect.minX, y: rect.midY)); p.addLine(to: CGPoint(x: rect.maxX, y: rect.midY)) }
        }
    }
}

/// A small printed arrow in a hairline circle (peak stepping).
private struct ArrowStamp: View {
    var symbol: String
    var label: String
    var action: () -> Void
    @State private var hover = false
    @FocusState private var focused: Bool
    @Environment(\.tagPosterBleed) private var bleed
    @Environment(\.tagPosterLightSky) private var lightSky

    var body: some View {
        // Cream on the art (dark skies, the foot band); ink on a pale sky.
        let onArt = bleed && !lightSky
        let ink = onArt ? TagPrint.paper : Palette.ink
        let ground = onArt ? Palette.ink : TagPrint.paper
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 10, weight: .bold))
                .foregroundStyle(hover ? ground : ink)
                .frame(width: 26, height: 26)
                .background(Circle().fill(hover ? ink : (onArt ? Palette.ink.opacity(0.35) : Color.clear)))
                .overlay(Circle().strokeBorder(ink.opacity(onArt ? 0.85 : 0.6), lineWidth: 1))
                .overlay(Circle().strokeBorder(Palette.accent, lineWidth: focused ? 2 : 0).padding(-3))
                .contentShape(Circle())
        }
        .buttonStyle(PressableStyle())
        .focused($focused)
        .focusEffectDisabled()
        .onHover { hover = $0 }
        .animation(Motion.quick, value: hover)
        .help(label)
        .accessibilityLabel(label)
    }
}

/// A printed slip of choices, in the margin's own language: the print's paper,
/// a double keyline like the picture's, a flat offset shadow, every line in the
/// tracked caps. The chosen choice is underlined in solid accent and marked with
/// a filled dot. Choices run across (one row) or in columns.
struct TagPrintedSlip: View {
    struct Item: Identifiable {
        var id: String
        var label: String
        var detail: String?
    }

    var title: String
    var items: [Item]
    var selection: String
    /// 0 = one row across; n = n columns, rows top to bottom.
    var columns: Int = 0
    /// Full bleed: the choices printed straight on the art (no paper, keyline or shadow).
    var bare: Bool = false
    var choose: (String) -> Void

    var body: some View {
        HStack(alignment: .top, spacing: 0) {
            Text(title)
                .tagPrintCaps(TagPrint.muted)
                .fixedSize()
                .padding(.leading, 16)
                .padding(.trailing, 14)
                .padding(.top, 13)
            Rectangle().fill(bare ? TagPrint.paper.opacity(0.45) : Palette.ink.opacity(0.25)).frame(width: 0.75)
                .padding(.vertical, 10)
            if columns > 0 {
                Grid(alignment: .leading, horizontalSpacing: 4, verticalSpacing: 0) {
                    ForEach(Array(stride(from: 0, to: items.count, by: columns)), id: \.self) { start in
                        GridRow {
                            ForEach(items[start..<min(start + columns, items.count)]) { item in
                                SlipChoice(item: item, on: item.id == selection, inline: true, bare: bare) { choose(item.id) }
                            }
                        }
                    }
                }
                .padding(.horizontal, 6)
                .padding(.vertical, 6)
            } else {
                HStack(alignment: .top, spacing: 2) {
                    ForEach(items) { item in
                        SlipChoice(item: item, on: item.id == selection, inline: false, bare: bare) { choose(item.id) }
                    }
                }
                .padding(.horizontal, 6)
                .padding(.vertical, 6)
            }
        }
        .fixedSize()
        .background {
            if !bare {
                Rectangle().fill(Palette.ink.opacity(0.22)).offset(x: 4, y: 4)
                Rectangle().fill(TagPrint.paper)
                Rectangle().strokeBorder(Palette.ink.opacity(0.6), lineWidth: 0.75)
                Rectangle().strokeBorder(Palette.ink.opacity(0.25), lineWidth: 0.75).padding(3)
            }
        }
        .accessibilityElement(children: .contain)
        .accessibilityLabel(title)
    }

    fileprivate struct SlipChoice: View {
        var item: Item
        var on: Bool
        /// Detail on the same line (lists) or beneath (the strip).
        var inline: Bool
        var bare: Bool = false
        var action: () -> Void
        @State private var hover = false
        @FocusState private var focused: Bool

        var body: some View {
            Button(action: action) {
                let mark = bare ? Palette.accent : Palette.accentDeep
                let label = HStack(spacing: 6) {
                    Circle().fill(mark).frame(width: 5, height: 5).opacity(on ? 1 : 0)
                    Text(item.label)
                        .tagPrintCaps(Palette.ink)
                        .lineLimit(1)
                        .fixedSize()
                        .overlay(alignment: .bottom) {
                            Rectangle().fill(mark).frame(height: 2).offset(y: 3).opacity(on ? 1 : 0)
                        }
                }
                Group {
                    if inline {
                        HStack(spacing: 10) {
                            label
                            Spacer(minLength: 8)
                            if let d = item.detail { Text(d).tagPrintCaps(TagPrint.muted).fixedSize() }
                        }
                        .frame(minWidth: 220, alignment: .leading)
                        .frame(height: 30)
                    } else {
                        VStack(alignment: .leading, spacing: 5) {
                            label
                            Text(item.detail ?? " ").tagPrintCaps(TagPrint.muted).monospacedDigit().fixedSize()
                                .padding(.leading, 11)
                        }
                        .padding(.vertical, 7)
                    }
                }
                .padding(.horizontal, 10)
                .background(Rectangle().fill(Palette.ink.opacity(hover || focused ? 0.07 : 0)))
                .contentShape(Rectangle())
            }
            .buttonStyle(PressableStyle())
            .focused($focused)
            .focusEffectDisabled()
            .onHover { hover = $0 }
            .accessibilityLabel(item.label + (item.detail.map { ", \($0)" } ?? ""))
            .accessibilityAddTraits(on ? .isSelected : [])
        }
    }
}

// MARK: - The luggage tag

/// A kraft luggage tag tied with string to a brass eyelet in the margin, kept
/// wholly inside the margin: the task written by hand, and the Begin climb stamp.
private struct LuggageTag: View {
    var enabled: Bool
    /// Framed print: the string runs to a brass grommet set into the paper margin.
    /// Full bleed: no string or grommet (nothing glued onto the art).
    var strung: Bool = true
    @Environment(AppModel.self) private var model
    @FocusState private var taskFocused: Bool

    var body: some View {
        @Bindable var model = model
        HStack(spacing: 0) {
            // The tag's hole end.
            ZStack {
                Circle().fill(TagPrint.paper).frame(width: 15, height: 15)
                Circle().strokeBorder(TagPrint.kraftEdge, lineWidth: 3).frame(width: 15, height: 15)
                Circle().fill(Palette.ink.opacity(0.75)).frame(width: 6.5, height: 6.5)
            }
            .frame(width: 32)
            Rectangle().fill(Palette.ink.opacity(0.16)).frame(width: 1)
                .padding(.vertical, 12)
            VStack(alignment: .leading, spacing: 0) {
                Text("Today I'm working on").tagPrintCaps(Palette.ink)
                // Written by hand: the task wraps onto two lines like ink on a card; clicking
                // (or tabbing in) swaps in the editable field.
                let written = !model.task.isEmpty && !taskFocused
                ZStack(alignment: .topLeading) {
                    TextField("", text: $model.task,
                              prompt: Text("write the task here").foregroundStyle(Palette.pen.opacity(0.5)))
                        .textFieldStyle(.plain)
                        .font(Typo.tagHand(18))
                        .foregroundStyle(Palette.pen)
                        .focused($taskFocused)
                        .opacity(written ? 0 : 1)
                        .accessibilityLabel("Today I'm working on")
                    if written {
                        Typo.tagHandText(model.task, 18)
                            .foregroundStyle(Palette.pen)
                            .lineSpacing(-7)
                            .lineLimit(2)
                            .truncationMode(.tail)
                            .fixedSize(horizontal: false, vertical: true)
                            .contentShape(Rectangle())
                            .onTapGesture { taskFocused = true }
                            .accessibilityHidden(true)
                    }
                }
                .padding(.top, 2)
                .frame(maxWidth: .infinity, minHeight: 46, maxHeight: 46, alignment: .topLeading)
                .overlay(alignment: .bottom) {
                    // A writing line only while empty or being written; written ink stands alone.
                    Rectangle()
                        .fill(taskFocused ? Palette.accent : Palette.ink.opacity(0.3))
                        .frame(height: taskFocused ? 1.6 : 0.8)
                        .opacity(written ? 0 : 1)
                        .animation(Motion.quick, value: taskFocused)
                }
                HStack {
                    Spacer()
                    BeginStamp(enabled: enabled)
                }
                .padding(.top, 9)
            }
            .padding(.leading, 13)
            .padding(.trailing, 14)
            .padding(.vertical, 8)
        }
        .frame(width: 292, height: 114)
        .background {
            LuggageTagShape().fill(Palette.ink.opacity(0.22)).offset(x: 3, y: 3)
            LuggageTagShape().fill(TagPrint.kraft)
            LuggageTagShape().stroke(TagPrint.kraftEdge, lineWidth: 1)
        }
        .overlay(alignment: .leading) {
            // The string: threaded through the hole and tied to a brass eyelet in the margin.
            ZStack(alignment: .topLeading) {
                TagString()
                    .stroke(Color(hex: 0x8A7457), style: StrokeStyle(lineWidth: 1.5, lineCap: .round))
                // A brass grommet set into the print: flat offset shadow, washer ring,
                // and a dark hole the string passes through, so the string is tied to something.
                ZStack {
                    Circle().fill(Palette.ink.opacity(0.35)).frame(width: 15, height: 15).offset(x: 1.5, y: 1.5)
                    Circle().fill(Color(hex: 0xB08D57)).frame(width: 15, height: 15)
                    Circle().strokeBorder(Color(hex: 0x7A5F36), lineWidth: 1).frame(width: 15, height: 15)
                    Circle().strokeBorder(Color(hex: 0xE2C690), lineWidth: 1).frame(width: 11, height: 11)
                    Circle().fill(Color(hex: 0x2A2620)).frame(width: 6, height: 6)
                }
                .offset(x: 12 - 7.5, y: 14 - 7.5)
            }
            .frame(width: 60, height: 80)
            .offset(x: -42, y: -16)
            .opacity(strung ? 1 : 0)
            .allowsHitTesting(false)
            .accessibilityHidden(true)
        }
        .rotationEffect(.degrees(-1.2), anchor: .leading)
    }
}

/// A luggage tag: a card with its left corners clipped.
nonisolated private struct LuggageTagShape: Shape {
    func path(in r: CGRect) -> Path {
        let c: CGFloat = 20
        var p = Path()
        p.move(to: CGPoint(x: r.minX + c, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX - 4, y: r.minY))
        p.addQuadCurve(to: CGPoint(x: r.maxX, y: r.minY + 4), control: CGPoint(x: r.maxX, y: r.minY))
        p.addLine(to: CGPoint(x: r.maxX, y: r.maxY - 4))
        p.addQuadCurve(to: CGPoint(x: r.maxX - 4, y: r.maxY), control: CGPoint(x: r.maxX, y: r.maxY))
        p.addLine(to: CGPoint(x: r.minX + c, y: r.maxY))
        p.addLine(to: CGPoint(x: r.minX, y: r.maxY - c))
        p.addLine(to: CGPoint(x: r.minX, y: r.minY + c))
        p.closeSubpath()
        return p
    }
}

/// The string: a loop from the tag's hole (x 59, y 60 in a 60x80 frame) to the eyelet (12, 14).
nonisolated private struct TagString: Shape {
    func path(in r: CGRect) -> Path {
        var p = Path()
        let hole = CGPoint(x: r.minX + 58, y: r.minY + 56)
        let eyelet = CGPoint(x: r.minX + 12, y: r.minY + 14)
        p.move(to: hole)
        p.addCurve(to: eyelet,
                   control1: CGPoint(x: r.minX + 30, y: r.minY + 70),
                   control2: CGPoint(x: r.minX + 4, y: r.minY + 42))
        p.move(to: hole)
        p.addCurve(to: eyelet,
                   control1: CGPoint(x: r.minX + 40, y: r.minY + 46),
                   control2: CGPoint(x: r.minX + 22, y: r.minY + 30))
        return p
    }
}

/// Begin climb: a rubber stamp in the accent ink that opens the permit. Pressing
/// it stamps: the ink fills and the stamp drops a little (a plain fill change when
/// the user asks for reduced motion).
private struct BeginStamp: View {
    var enabled: Bool
    @Environment(AppModel.self) private var model
    @State private var hover = false
    @FocusState private var focused: Bool

    var body: some View {
        Button { model.openPermitForPlan() } label: {
            HStack(spacing: 6) {
                Text("Begin climb")
                    .font(Typo.tagPoster(21))
                    .tracking(1.6)
                    .textCase(.uppercase)
                Image(systemName: "arrow.right").font(.system(size: 11, weight: .heavy))
            }
        }
        .buttonStyle(StampStyle(hover: hover, focused: focused))
        .focused($focused)
        .focusEffectDisabled()
        .onHover { hover = $0 }
        .animation(Motion.quick, value: hover)
        .keyboardShortcut(.defaultAction)
        .disabled(!enabled)
        .help("Begin climb: open the climbing permit (Return)")
        .accessibilityLabel("Begin the climb")
        .accessibilityHint("Opens the climbing permit")
    }

    private struct StampStyle: ButtonStyle {
        var hover: Bool
        var focused: Bool

        func makeBody(configuration: Configuration) -> some View {
            StampBody(configuration: configuration, hover: hover, focused: focused)
        }

        struct StampBody: View {
            let configuration: Configuration
            let hover: Bool
            let focused: Bool
            @Environment(\.accessibilityReduceMotion) private var reduceMotion
            /// Snapshot-only: SUMMIT_SNAPSHOT_STAMP=hover|press shows that state in a still
            /// (used for the morning page's stamp frames; the live app never sets it).
            private static let forced = ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_STAMP"]

            var body: some View {
                let pressed = configuration.isPressed || Self.forced == "press"
                let hovered = hover || Self.forced == "hover"
                let inked = pressed || hovered
                configuration.label
                    .foregroundStyle(inked ? TagPrint.paper : TagPrint.stampInk)
                    .padding(.horizontal, 11)
                    .padding(.top, 3)
                    .frame(height: 30)
                    .background(RoundedRectangle(cornerRadius: 4)
                        .fill(pressed ? Color(hex: 0x8C2C0E) : (hovered ? TagPrint.stampInk : TagPrint.paper.opacity(0.4))))
                    .overlay(RoundedRectangle(cornerRadius: 4).strokeBorder(TagPrint.stampInk, lineWidth: 2))
                    .overlay(RoundedRectangle(cornerRadius: 6).strokeBorder(Palette.ink, lineWidth: focused ? 2 : 0).padding(-3))
                    // Square to the tag: the tag's own -1.2° hang is the one deliberate tilt.
                    .scaleEffect(pressed && !reduceMotion ? 0.95 : 1)
                    .offset(y: pressed && !reduceMotion ? 1.5 : 0)
                    .animation(reduceMotion ? nil : .snappy(duration: 0.12), value: pressed)
                    .contentShape(Rectangle())
            }
        }
    }
}
