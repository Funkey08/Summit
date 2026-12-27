// The drawer layout (c-poster-drawer, night 2026-12-27), kept as a Settings alternative
// beside the ticket ExpeditionView. Its printed plan rail controls are file-private
// copies of that branch's IconSegments/LookControls (RailIconSegments/RailLookControls),
// so the ticket's shared controls stay untouched.
import SummitCore
import SummitScene
import SwiftUI

/// Expedition as a travel poster: the scene edge to edge, the peak's name set
/// as a poster title in the lower left, and one small pair of controls (Plan,
/// Begin) in the lower right. Every climb setting lives in a narrow paper rail
/// that Plan (or ⌘P) slides in from the right; the scene stays in view and the
/// summit stays uncovered, and the scene previews every choice at once.
struct DrawerExpeditionView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    /// The scene's sun and moon discs (view coordinates, before the open shift).
    @State private var discs: [CGRect] = []
    /// The scene's summit (view coordinates, before the open shift).
    @State private var summit: CGPoint?
    /// The land's top edge across the scene (view coordinates, before the open shift).
    @State private var skyline: [CGFloat] = []
    /// The sky's clouds at the drawn time (view coordinates, before the open shift).
    @State private var clouds: [CGRect] = []
    /// The title block's bounds (window coordinates), kept clear of stars.
    @State private var titleBounds: CGRect?

    /// The plan rail's width (including its inset from the window edge).
    static let railWidth: CGFloat = 260
    static let railInset: CGFloat = 14
    /// The poster's outer margin: the wordmark's left edge, so the logo, the title and
    /// the hint line start on one vertical.
    static let margin: CGFloat = TopBar.leading
    /// The bottom margin (the hint line and the controls).
    static let footMargin: CGFloat = 30
    /// Room kept clear for Plan + Begin (about 260 px) and a gap, right of the title.
    static let controlsReserve: CGFloat = 330
    /// How far the scene slides left while the rail is open (at most the frame's spare width).
    static let openShift: CGFloat = 200
    /// The title block's top edge, below the tab bar.
    static let titleTop: CGFloat = TopBar.height + 30

    var body: some View {
        let open = model.planRailOpen
        ZStack(alignment: .bottomLeading) {
            if let m = model.planMountain {
                // The scene is drawn at the full width of its 16:9 frame (the same scale as a
                // window-sized crop, so the same pixels) and the window shows its left part.
                // While the rail is open the frame slides left by its spare width, so the
                // mountain moves out from under the rail; nothing in the scene changes.
                GeometryReader { geo in
                    let full = max(geo.size.width, geo.size.height * 16 / 9)
                    let shift = open ? min(full - geo.size.width, Self.openShift) : 0
                    // No stars under the title block: a star between two letters reads as
                    // punctuation (a dot turned into a colon). Only those few stars go.
                    let clear = titleBounds.map { [$0.offsetBy(dx: shift, dy: 0).insetBy(dx: -10, dy: -8)] } ?? []
                    SceneHost(mountain: m, progress: 0, focusX: 0.66, look: model.look, starClearings: clear)
                        .frame(width: full, height: geo.size.height)
                        .offset(x: -shift)
                }
                .onPreferenceChange(SceneDiscsKey.self) { value in
                    MainActor.assumeIsolated { discs = value }
                }
                .onPreferenceChange(SceneSummitKey.self) { value in
                    MainActor.assumeIsolated { summit = value }
                }
                .onPreferenceChange(SceneSkylineKey.self) { value in
                    MainActor.assumeIsolated { skyline = value }
                }
                .onPreferenceChange(SceneCloudsKey.self) { value in
                    MainActor.assumeIsolated {
                        // Whole points, so cloud drift under a point never relays the title out.
                        let r = value.map { CGRect(x: $0.minX.rounded(.down), y: $0.minY.rounded(.down),
                                                   width: $0.width.rounded(.up), height: $0.height.rounded(.up)) }
                        if r != clouds { clouds = r }
                    }
                }
                .clipped()
                .id(m.id)
                .transition(.opacity)
                .ignoresSafeArea()
            }
            // A flat band of shade along the foot of the poster keeps the hint line and the
            // controls readable on bright snow and sand (a gradient, never a blur).
            LinearGradient(stops: [.init(color: .clear, location: 0),
                                   .init(color: .black.opacity(0.2), location: 0.5),
                                   .init(color: .black.opacity(0.44), location: 1)],
                           startPoint: .top, endPoint: .bottom)
                .frame(height: 200)
                .frame(maxHeight: .infinity, alignment: .bottom)
                .allowsHitTesting(false)

            GeometryReader { geo in
                // The title sits in the calm sky at the top left. It gets at most half the
                // window (less while the rail is open and the summit has slid left), so it
                // keeps clear of the summit, and scales down to fit that room: it ends at
                // least 56 pt left of the summit's flag.
                let full = max(geo.size.width, geo.size.height * 16 / 9)
                let shiftNow = open ? min(full - geo.size.width, Self.openShift) : 0
                let half = open ? geo.size.width * 0.36 : geo.size.width * 0.5
                let ws = min(1, geo.size.width / 1280)
                let name = model.planMountain?.name ?? ""
                // A low sun or moon in the title's corner: the block sits beside it (left of it when
                // that sky is wide enough, else just right of it) instead of dropping below it.
                // When the usual place is crossed by a cloud with no clear stretch left, the block
                // also moves beside the sun or moon, where it is clear. Right of a disc the block
                // may run on toward the summit (56 pt short of the flag, at most 62% across), since
                // it starts further in.
                let wide = min(geo.size.width * 0.62, summit.map { s in
                    s.x - shiftNow - 56 - max(0, Self.titleTop + 170 - s.y) * 1.5
                } ?? half)
                let usual = place(name: name, beside: besideDisc(name: name, scale: ws, shift: shiftNow, limit: half, wide: wide),
                                  ws: ws, shift: shiftNow, half: half, full: full, width: geo.size.width, open: open)
                // Beside a disc wins too when the usual place leaves the name much smaller (a cloud
                // under the moon squeezing it into a short stretch).
                let other = besideDisc(name: name, scale: ws, shift: shiftNow, limit: half, wide: wide, anyDisc: true).map {
                    place(name: name, beside: $0, ws: ws, shift: shiftNow, half: half, full: full,
                          width: geo.size.width, open: open)
                }.flatMap { $0.clear ? $0 : nil }
                let p = other.map { o in !usual.clear || o.size > usual.size * 1.2 ? o : usual } ?? usual
                let left = p.left, room = p.room, top = p.top
                // The block ends above the sky's lowest bands (about 38% down), so a title
                // dropped below the moon gets smaller instead of running into the horizon.
                DrawerPosterTitle(maxWidth: max(240, room - left),
                            maxHeight: min(geo.size.height * 0.38 - top, 48 + 1.25 * p.cap + 1),
                            windowScale: min(1, max(0.8, geo.size.width / 1280)))
                    .background {
                        GeometryReader { g in
                            Color.clear.preference(key: DrawerTitleBoundsKey.self, value: g.frame(in: .named("poster")))
                        }
                    }
                    .padding(.leading, left)
                    .padding(.top, top)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
            }
            .ignoresSafeArea()
            .onPreferenceChange(DrawerTitleBoundsKey.self) { value in
                MainActor.assumeIsolated {
                    // Whole points, so a sub-point relayout never rebuilds the scene.
                    let r = value.map { CGRect(x: $0.minX.rounded(), y: $0.minY.rounded(),
                                               width: $0.width.rounded(), height: $0.height.rounded()) }
                    if r != titleBounds { titleBounds = r }
                    if let r, ProcessInfo.processInfo.environment["SUMMIT_LAYOUT_LOG"] != nil {
                        // Debug proof for snapshots: the title block and the cloud boxes (scene coordinates).
                        let c = clouds.map { "\(Int($0.minX)),\(Int($0.minY)),\(Int($0.maxX)),\(Int($0.maxY))" }.joined(separator: " ")
                        print("layout \(model.plan.peakID) open=\(model.planRailOpen) title=\(Int(r.minX)),\(Int(r.minY)),\(Int(r.maxX)),\(Int(r.maxY)) clouds=\(c)")
                    }
                }
            }

            if !open {
                // One printed foot line: pager, length, task, then Plan and Begin as words.
                // No buttons stand on the foreground art.
                DrawerPosterHint()
                    .padding(.leading, Self.margin)
                    .padding(.bottom, Self.footMargin)
                    .padding(.trailing, Self.footMargin)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .bottomLeading)
                    .transition(.opacity)
            } else {
                // The set-off/top/climb readouts are left to the poster's caption, so the
                // sheet is only as tall as the settings.
                // No paper box: an edgeless shade fades in from the window's right edge
                // (a gradient, no blur) and the plan is printed on it in the title's ink:
                // white on a dark shade on night skies, ink on a pale wash on day skies.
                let light = model.planMountain.map { DrawerPosterTitle.lightSky($0, look: model.look) } ?? false
                let wash = light ? Palette.paper : Color.black
                LinearGradient(stops: [.init(color: wash.opacity(0), location: 0),
                                       .init(color: wash.opacity(light ? 0.34 : 0.22), location: 0.45),
                                       .init(color: wash.opacity(light ? 0.72 : 0.5), location: 1)],
                               startPoint: .leading, endPoint: .trailing)
                    .frame(width: Self.railWidth + 150)
                    // Fades out below the plan too, so the foreground stays clear.
                    .mask(LinearGradient(stops: [.init(color: .black, location: 0),
                                                 .init(color: .black, location: 0.6),
                                                 .init(color: .clear, location: 0.9)],
                                         startPoint: .top, endPoint: .bottom))
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .trailing)
                    .ignoresSafeArea()
                    .allowsHitTesting(false)
                    .transition(.opacity)
                DrawerPlanRail(showsReadouts: false, light: light)
                    .frame(width: Self.railWidth)
                    .padding(.top, TopBar.height + 4)
                    .padding([.trailing, .bottom], Self.railInset)
                    .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topTrailing)
                    .transition(reduceMotion ? .opacity : .move(edge: .trailing).combined(with: .opacity))
                    .zIndex(2)
            }
        }
        .coordinateSpace(name: "poster")
        .animation(Motion.respecting(reduceMotion, Motion.page), value: model.plan.peakID)
        .animation(Motion.respecting(reduceMotion, Motion.spring), value: open)
    }

    /// The stretch of open sky for the title block between `top` and `bottom` (plus a
    /// 16 pt gap): from the left margin, or 16 pt right of a slope that rises into the
    /// block, to 16 pt short of the next land (at most `limit` from the window's left).
    /// nil when the land is unknown or the sky stretch would push the title past 40% of
    /// the window (then the summit rule decides).
    private func skySpan(top: CGFloat, bottom: CGFloat, shift: CGFloat, start: CGFloat = DrawerExpeditionView.margin,
                         limit: CGFloat) -> (left: CGFloat, right: CGFloat)? {
        guard !skyline.isEmpty else { return nil }
        let step = SceneSkylineKey.step
        let floor = bottom + 16
        // Clouds the block would touch (12 pt clear all round) count as land at their top.
        let near = clouds.map { $0.offsetBy(dx: -shift, dy: 0).insetBy(dx: -12, dy: -12) }
            .filter { $0.minY < bottom && $0.maxY > top }
        func land(_ x: CGFloat) -> CGFloat {
            let j = Int(((x + shift) / step).rounded())
            var y = j >= 0 && j < skyline.count ? skyline[j] : .infinity
            for c in near where x >= c.minX && x <= c.maxX { y = min(y, c.minY + 16) }
            return y
        }
        var x = start
        // Step right past any slope (or cloud) that rises into the block, and past any
        // stretch too short for a title (under 200 pt) to the next one.
        while x < limit * 0.8 {
            while x < limit * 0.8, land(x) < floor { x += step }
            guard x < limit * 0.8 else { return nil }
            let left = x == start ? x : x + 16
            var r = left
            while r < limit, land(r) >= floor { r += step }
            let right = min(limit, r - 16)
            if right - left >= 200 || r >= limit { return (left, right) }
            x = r
        }
        return nil
    }

    /// When a low sun or moon sits in the title's corner (where the block would have to
    /// drop below it), the stretch of sky beside it at the usual title height: left of the
    /// disc when that sky is at least a title wide, else right of it (to the next land,
    /// cloud or the room's end) when that is. nil keeps the usual placement (below it).
    private func besideDisc(name: String, scale: CGFloat, shift: CGFloat, limit: CGFloat, wide: CGFloat = 0,
                            anyDisc: Bool = false) -> (left: CGFloat, right: CGFloat)? {
        guard !skyline.isEmpty, !name.isEmpty else { return nil }
        let cap = 58 * scale
        let top = Self.titleTop, bottom = Self.titleTop + 48 + 1.25 * cap
        let zone = CGRect(x: Self.margin, y: top, width: limit - Self.margin, height: bottom - top)
        let hits = discs.map { $0.offsetBy(dx: -shift, dy: 0).insetBy(dx: -28, dy: -24) }.filter { $0.intersects(zone) }
        // Only a disc low in the zone (centre below its middle): under a high one the block
        // drops a little; under a low one it would drop far down the sky. (`anyDisc`: any
        // disc, and a block as narrow as 240 pt, when the usual place is taken by a cloud.)
        guard let disc = hits.first, hits.count == 1, anyDisc || disc.midY > zone.midY else { return nil }
        // The block is about as wide as the name at a modest size (never under 240 pt).
        let need = anyDisc ? 240 : max(240, DrawerPosterTitle.nameWidth(name, size: cap))
        if disc.minX - Self.margin >= need,
           let s = skySpan(top: top, bottom: bottom, shift: shift, limit: disc.minX), s.left == Self.margin,
           s.right - s.left >= need {
            return (Self.margin, disc.minX)
        }
        if let s = skySpan(top: top, bottom: bottom, shift: shift, start: disc.maxX, limit: max(limit, wide)),
           s.right - s.left >= need {
            return (s.left, max(limit, wide))
        }
        return nil
    }

    /// The title block's place: its left edge, the x it may run to, its top and the cap
    /// height it was fitted for, and whether it is clear of every cloud (12 pt).
    private func place(name: String, beside: (left: CGFloat, right: CGFloat)?, ws: CGFloat, shift: CGFloat,
                       half: CGFloat, full: CGFloat, width: CGFloat, open: Bool)
        -> (left: CGFloat, room: CGFloat, top: CGFloat, cap: CGFloat, size: CGFloat, clear: Bool) {
        let top0 = beside != nil ? Self.titleTop : titleTop(room: half, full: full, width: width, open: open)
        // The mountain falls away from its summit, so the lower the block's foot sits
        // (about 170 pt under its top), the further left it must end.
        let summitRoom = min(half, summit.map { s in
            s.x - shift - 56 - max(0, top0 + 170 - s.y) * 1.5
        } ?? half)
        // Where the land is known, the block takes the stretch of open sky from the
        // left margin (or just right of a slope that rises into it) to the next land
        // or cloud. A smaller name needs less height, and lower land may then leave it
        // a longer stretch: try a few name sizes and keep the one that ends up largest.
        let candidates: [(span: (left: CGFloat, right: CGFloat)?, cap: CGFloat, size: CGFloat)] =
            [104, 88, 76, 66, 58, 50, 44].map { h in
                let cap = h * ws
                let s = skySpan(top: top0, bottom: top0 + 48 + 1.25 * cap, shift: shift,
                                start: beside?.left ?? Self.margin, limit: beside?.right ?? half)
                let w = s.map { $0.right - $0.left } ?? (summitRoom - Self.margin)
                // A stretch narrower than the smallest block is no place for it; beside a disc the
                // block needs a stretch, and the summit rule's place must be clear of clouds.
                guard w >= 200, s != nil || beside == nil else { return (s, cap, 0) }
                if s == nil {
                    let box = CGRect(x: Self.margin, y: top0, width: w, height: 48 + 1.25 * cap)
                    if clouds.contains(where: { $0.offsetBy(dx: -shift, dy: 0).insetBy(dx: -12, dy: -12).intersects(box) }) {
                        return (s, cap, 0)
                    }
                }
                return (s, cap, min(cap, DrawerPosterTitle.fitSize(for: name, width: w)))
            }
        let best = candidates.max { $0.size < $1.size }
        let span = (best?.size ?? 0) > 0 ? best?.span : nil
        let left = span?.left ?? Self.margin
        let room = span.map { $0.right } ?? summitRoom
        let top = beside != nil ? Self.titleTop : titleTop(room: room, full: full, width: width, open: open)
        let cap = best?.cap ?? 104 * ws
        // A block placed from the land (span) already keeps off the clouds; the fallback is checked.
        let box = CGRect(x: left, y: top, width: max(240, room - left), height: 48 + 1.25 * cap)
        let clear = span != nil || !clouds.contains { $0.offsetBy(dx: -shift, dy: 0).insetBy(dx: -12, dy: -12).intersects(box) }
        return (left, room, top, cap, best?.size ?? 0, clear)
    }

    /// The title's top edge: under the tab bar, or just below the sun or the moon when
    /// either would sit behind the title block (the type never covers them).
    private func titleTop(room: CGFloat, full: CGFloat, width: CGFloat, open: Bool) -> CGFloat {
        let shift = open ? min(full - width, Self.openShift) : 0
        let zone = CGRect(x: Self.margin, y: Self.titleTop, width: room - Self.margin, height: 190)
        // The kicker line (about 9.6 pt per tracked capital) may sit beside a disc that
        // the name would run into; then only the name drops below the disc.
        let kickerWidth = CGFloat((model.planMountain.map { PeakFacts(mountain: $0, look: model.look).countryTrail.count }) ?? 20) * 9.6
        var top = Self.titleTop
        for d in discs {
            let disc = d.offsetBy(dx: -shift, dy: 0).insetBy(dx: -28, dy: -24)
            guard disc.intersects(zone) else { continue }
            let nameFirst = disc.maxY - 20
            let kicker = CGRect(x: Self.margin, y: nameFirst, width: kickerWidth, height: 20)
            top = max(top, disc.intersects(kicker) ? disc.maxY : nameFirst)
        }
        return top
    }
}

// MARK: - Poster title

/// The poster title block's frame in the poster's coordinates.
struct DrawerTitleBoundsKey: PreferenceKey {
    static let defaultValue: CGRect? = nil
    static func reduce(value: inout CGRect?, nextValue: () -> CGRect?) { value = nextValue() ?? value }
}

/// The peak's name set like a travel poster's: a tracked kicker (country and
/// route), the name in heavy condensed capitals, a thin rule and a caption line
/// (summit height, climb, length of the ascent, set-off time).
struct DrawerPosterTitle: View {
    @Environment(AppModel.self) private var model
    /// The width the block may take (left of the controls or the open rail).
    var maxWidth: CGFloat = .infinity
    /// The height the block may take (kicker, name, rule and caption).
    var maxHeight: CGFloat = .infinity
    /// 1 at 1280 px wide and above, down to 0.8 at narrower windows.
    var windowScale: CGFloat = 1

    var body: some View {
        if let m = model.planMountain {
            let facts = PeakFacts(mountain: m, look: model.look)
            // In a tight room (a small window with the rail open, where the rail shows the
            // set-off time anyway) the caption keeps only the height and the climb.
            let full = Self.caption(facts: facts, minutes: m.minutes)
            let caption = Self.captionFits(full, width: maxWidth) ? full : "\(facts.summit)   ·   \(facts.gain) climb"
            // About 48 pt of small lines and rule, plus 1.25 x the size for the name's line.
            let heightCap = maxHeight.isFinite ? max(56, (maxHeight - 48) / 1.25) : .infinity
            let size = min(Self.titleSize(for: m.name) * windowScale, Self.fitSize(for: m.name, width: maxWidth), heightCap)
            let captionTracking = Self.captionTracking(caption, width: maxWidth)
            let light = Self.lightSky(m, look: model.look)
            // On a dark sky the type is white over a flat offset print in ink (no blur); on a
            // pale day or dawn sky it is printed in ink, which reads better there than white.
            ZStack(alignment: .topLeading) {
                if !light {
                    block(m, facts: facts, size: size, caption: caption, captionTracking: captionTracking,
                          tint: Palette.ink.opacity(0.42), light: false)
                        .offset(x: 0, y: 3)
                        .accessibilityHidden(true)
                }
                block(m, facts: facts, size: size, caption: caption, captionTracking: captionTracking,
                      tint: nil, light: light)
            }
            .animation(.easeInOut(duration: 0.3), value: light)
            .fixedSize()
            .id(m.id)
            .transition(.asymmetric(insertion: .offset(y: 10).combined(with: .opacity), removal: .opacity))
            .accessibilityElement(children: .ignore)
            .accessibilityLabel("\(m.name), \(facts.countryTrail). \(m.minutes)-minute climb. \(Self.caption(facts: facts, minutes: m.minutes))")
            .accessibilityAddTraits(.isHeader)
        }
    }

    /// The title block, in its own colours or wholly in `tint` (its shadow print).
    private func block(_ m: Mountain, facts: PeakFacts, size: CGFloat, caption: String,
                       captionTracking: CGFloat, tint: Color?, light: Bool) -> some View {
        // In the ink print, the small lines sit 1.5 pt down (not 3) in a denser ink, so
        // they read as crisp type on pale ground instead of a doubled ghost.
        let smallPrint: Color? = tint == nil ? nil : Palette.ink.opacity(0.75)
        let smallLift: CGFloat = tint == nil ? 0 : -1.5
        let main: Color = light ? Palette.ink : .white
        let small: Color = light ? Palette.ink : .white.opacity(0.95)
        return VStack(alignment: .leading, spacing: 0) {
            // A small title (a tight sky, e.g. under the moon) keeps only the country in its
            // kicker when the whole line would run wider than the name.
            Text(Self.kicker(facts.countryTrail, name: m.name, size: size))
                .font(Typo.body(12.5, .semibold))
                .textCase(.uppercase)
                .tracking(3.2)
                .foregroundStyle(smallPrint ?? small)
                .offset(y: smallLift)
                .lineLimit(1)
                .padding(.bottom, 2)
            Text(m.name.uppercased())
                .font(Typo.display(size, .heavy))
                .tracking(size * 0.035)
                .foregroundStyle(tint ?? main)
                .lineLimit(1)
                // Pull the rule up into the name's descender room (capitals only).
                .padding(.bottom, -size * 0.12)
            HStack(spacing: 0) {
                Rectangle().fill(tint ?? Palette.accent).frame(width: 34, height: 3)
                Rectangle().fill(tint ?? main.opacity(light ? 0.7 : 0.85)).frame(height: 1)
            }
            .frame(height: 3)
            .padding(.bottom, 11)
            Text(caption)
                .font(Typo.body(12, .semibold))
                .textCase(.uppercase)
                .tracking(captionTracking)
                .foregroundStyle(smallPrint ?? small)
                .offset(y: smallLift)
                .lineLimit(1)
        }
    }

    /// Whether the sky behind the title is pale (day, golden hours, dawn, dusk), so the
    /// title is printed in ink there and in white on blue-hour and night skies.
    static func lightSky(_ m: Mountain, look: SceneLook) -> Bool {
        let hour = m.trail.hour(at: 0) + look.hourShift(for: m)
        let sky = SkyState(mountain: m, hour: hour)
        func dark(_ p: SkyPhase) -> Double { p == .night || p == .blue ? 1 : 0 }
        let d = sky.from == sky.to ? dark(sky.from) : dark(sky.from) * (1 - sky.blend) + dark(sky.to) * sky.blend
        return d < 0.5
    }

    /// Big for short names, smaller for long ones, so every name sits on one line
    /// at about the same width.
    static func titleSize(for name: String) -> CGFloat {
        let n = CGFloat(max(4, name.count))
        return min(104, max(52, 640 / (n * 0.5)))
    }

    /// The largest title size at which the name (heavy condensed capitals, tracked
    /// 3.5%) fits `width`, measured with the real font.
    static func fitSize(for name: String, width: CGFloat) -> CGFloat {
        guard width.isFinite else { return .infinity }
        let n = CGFloat(name.count)
        let perPoint = textWidth(name.uppercased(), font: displayFont(100)) / 100 + 0.035 * n
        return perPoint > 0 ? floor(width / perPoint) - 1 : .infinity
    }

    /// The name's width at `size` (heavy condensed capitals, tracked 3.5%).
    static func nameWidth(_ name: String, size: CGFloat) -> CGFloat {
        textWidth(name.uppercased(), font: displayFont(size)) + 0.035 * size * CGFloat(name.count)
    }

    /// The caption's letter spacing: 2.2 pt, tightened (down to 0.6) when the line
    /// would run past `width` in a narrow window.
    static func captionTracking(_ caption: String, width: CGFloat) -> CGFloat {
        guard width.isFinite else { return 2.2 }
        let font = NSFont(name: "AvenirNext-DemiBold", size: 12) ?? .systemFont(ofSize: 12, weight: .semibold)
        let plain = textWidth(caption.uppercased(), font: font)
        let n = CGFloat(caption.count)
        return min(2.2, max(0.6, (width - plain) / max(1, n)))
    }

    /// The kicker: country and route, or only the country when the full line (12.5 pt,
    /// tracked 3.2) would run past the name's width at `size`.
    static func kicker(_ full: String, name: String, size: CGFloat) -> String {
        let font = NSFont(name: "AvenirNext-DemiBold", size: 12.5) ?? .systemFont(ofSize: 12.5, weight: .semibold)
        let kickerWidth = textWidth(full.uppercased(), font: font) + 3.2 * CGFloat(full.count)
        let nameWidth = textWidth(name.uppercased(), font: displayFont(size)) + 0.035 * size * CGFloat(name.count)
        guard kickerWidth > nameWidth + 24 else { return full }
        return full.components(separatedBy: " · ").first ?? full
    }

    /// Whether the caption fits `width` at 1.2 pt tracking or more.
    static func captionFits(_ caption: String, width: CGFloat) -> Bool {
        captionTracking(caption, width: width) >= 1.2
    }

    private static func displayFont(_ size: CGFloat) -> NSFont {
        NSFont(name: "AvenirNextCondensed-Heavy", size: size) ?? .systemFont(ofSize: size, weight: .heavy)
    }

    private static func textWidth(_ s: String, font: NSFont) -> CGFloat {
        ceil((s as NSString).size(withAttributes: [.font: font]).width)
    }

    static func caption(facts: PeakFacts, minutes: Int) -> String {
        "\(facts.summit)   ·   \(facts.gain) climb   ·   Set off \(facts.setOff)"
    }
}

// MARK: - Closed-state hint line

/// A quiet line at the foot of the closed poster that says what you'll climb: the
/// peak's place among this length's peaks (with arrows to step through them, also
/// the ← and → keys), the length, and the task.
struct DrawerPosterHint: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let peaks = model.peaks(for: model.plan.minutes)
        let index = peaks.firstIndex { $0.id == model.plan.peakID } ?? 0
        let task = model.task.trimmingCharacters(in: .whitespacesAndNewlines)
        HStack(spacing: 14) {
            HStack(spacing: 2) {
                stepButton("chevron.left", label: "Previous peak", key: .leftArrow) { step(-1, peaks: peaks, index: index) }
                Text("\(index + 1) / \(peaks.count)")
                    .font(Typo.body(13, .semibold))
                    .monospacedDigit()
                    .contentTransition(.numericText())
                    .frame(minWidth: 40)
                    .accessibilityLabel("Peak \(index + 1) of \(peaks.count)")
                stepButton("chevron.right", label: "Next peak", key: .rightArrow) { step(1, peaks: peaks, index: index) }
            }
            .disabled(peaks.count < 2)
            Text("\(model.plan.minutes)-minute peaks")
                .font(Typo.body(11.5, .semibold))
                .textCase(.uppercase)
                .tracking(1.6)
                .opacity(0.85)
            rule
            Text(task.isEmpty ? "No task yet: add one in Plan" : task)
                .font(Typo.body(13.5, .medium))
                .opacity(task.isEmpty ? 0.7 : 0.95)
                .lineLimit(1)
                .truncationMode(.tail)
                .accessibilityLabel(task.isEmpty ? "No task yet" : "Task: \(task)")
                .layoutPriority(-1)
            rule
            // Plan and Begin are printed words on the same line, not buttons on the art:
            // Plan in the line's small caps, Begin in the accent with a short underline.
            Button {
                model.planRailOpen.toggle()
            } label: {
                Text("Plan")
                    .font(Typo.body(11.5, .bold))
                    .textCase(.uppercase)
                    .tracking(1.6)
                    .frame(height: 26)
                    .contentShape(Rectangle())
            }
            .buttonStyle(PressableStyle())
            .keyboardShortcut("p", modifiers: .command)
            .help("Show the plan: task, time, peak, set-off time and season (⌘P)")
            .accessibilityLabel("Show the climb plan")
            Button {
                model.openPermitForPlan()
            } label: {
                // The word in the line's own ink (orange type faded on autumn trees and
                // savanna); the accent only for the arrow and a 2 pt rule.
                HStack(spacing: 5) {
                    Text("Begin")
                        .font(Typo.body(14.5, .bold))
                    Image(systemName: "arrow.right").font(.system(size: 11, weight: .heavy))
                        .foregroundStyle(Palette.accent)
                }
                .frame(height: 26)
                .overlay(alignment: .bottom) {
                    Rectangle().fill(Palette.accent).frame(height: 2).offset(y: 2)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(PressableStyle())
            .keyboardShortcut(.defaultAction)
            .disabled(model.planMountain == nil)
            .help("Begin the climb (Return)")
            .accessibilityLabel("Begin the \(model.plan.minutes)-minute climb")
        }
        .foregroundStyle(.white)
        .shadow(color: Palette.ink.opacity(0.55), radius: 0, x: 0, y: 1)
        .frame(height: 38)
    }

    private var rule: some View {
        Rectangle().fill(.white.opacity(0.45)).frame(width: 1, height: 14)
    }

    private func step(_ d: Int, peaks: [CatalogEntry], index: Int) {
        guard !peaks.isEmpty else { return }
        let next = peaks[(index + d + peaks.count) % peaks.count]
        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(next.id) }
    }

    private func stepButton(_ symbol: String, label: String, key: KeyEquivalent,
                            action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: symbol)
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(Palette.ink)
                .frame(width: 26, height: 26)
                .background(Circle().fill(Palette.paper.opacity(0.92)))
                .contentShape(Circle())
        }
        .buttonStyle(PressableStyle())
        .keyboardShortcut(key, modifiers: [])
        .help("\(label) (\(key == .leftArrow ? "←" : "→"))")
        .accessibilityLabel(label)
    }
}

// MARK: - Closed-state controls

/// The one control that slides the plan rail in and out (⌘P).
struct DrawerPlanToggle: View {
    @Environment(AppModel.self) private var model
    var onPaper = false
    /// On the open plan's pale day wash: ink, else white.
    var light = false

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
                    // The shortcut lives in the tooltip and the menu, not on the poster.
                    Text("Plan")
                        .font(Typo.body(14, .semibold))
                }
            }
            .foregroundStyle(onPaper && !light ? Color.white : Palette.ink)
            .padding(.horizontal, onPaper ? 0 : 16)
            .frame(width: onPaper ? 30 : nil, height: onPaper ? 30 : 38)
            .background {
                if onPaper {
                    Circle().fill(light ? Palette.ink.opacity(0.07) : Color.white.opacity(0.12))
                } else {
                    // A paper button (ink on paper, about 12:1) reads on dark trees and bright
                    // snow alike; a flat offset print in ink, no blur.
                    RoundedRectangle(cornerRadius: 11, style: .continuous).fill(Palette.ink.opacity(0.35))
                        .offset(y: 2)
                    RoundedRectangle(cornerRadius: 11, style: .continuous).fill(Palette.paper)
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
struct DrawerPlanRail: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @FocusState private var taskFocused: Bool
    @State private var contentHeight: CGFloat = 0
    @State private var viewportHeight: CGFloat = 0
    var showsReadouts = true
    /// Printed over a pale day sky: ink type on a pale wash (else white on a dark shade).
    var light = false
    private var fg: Color { light ? Palette.ink : .white }

    var body: some View {
        @Bindable var model = model
        let m = model.planMountain
        VStack(alignment: .leading, spacing: 0) {
            HStack(alignment: .center) {
                // The peak's name is the poster's title; the rail does not repeat it.
                Text("Plan the climb")
                    .font(Typo.display(18, .bold))
                    .foregroundStyle(fg)
                    .lineLimit(1)
                Spacer(minLength: 8)
                DrawerPlanToggle(onPaper: true, light: light)
            }
            .padding(.bottom, 4)

            ScrollView(.vertical) {
                VStack(alignment: .leading, spacing: 20) {
                    section("Today I'm working on") {
                        TextField("", text: $model.task,
                                  prompt: Text("The task you want to finish").foregroundStyle(fg.opacity(0.62)),
                                  axis: .vertical)
                            .textFieldStyle(.plain)
                            .font(Typo.body(15, .medium))
                            .foregroundStyle(fg)
                            .lineLimit(1...3)
                            .focused($taskFocused)
                            .padding(.vertical, 6)
                            .overlay(alignment: .bottom) {
                                Rectangle()
                                    .fill(taskFocused ? Palette.accent : fg.opacity(0.4))
                                    .frame(height: taskFocused ? 2 : 1.2)
                                    .animation(Motion.quick, value: taskFocused)
                            }
                            .accessibilityLabel("Today I'm working on")
                    }
                    section("Climb for") {
                        DrawerPrintedDurations(light: light, selection: Binding(
                            get: { model.plan.minutes },
                            set: { model.selectDuration($0) }
                        ))
                    }
                    section("\(model.plan.minutes)-minute peaks") {
                        // One printed line instead of the whole list (the foot pager also
                        // steps through them): the chosen peak with arrows either side.
                        let peaks = model.peaks(for: model.plan.minutes)
                        let index = peaks.firstIndex { $0.id == model.plan.peakID } ?? 0
                        HStack(spacing: 8) {
                            railStep("chevron.left", label: "Previous peak", peaks: peaks, to: index - 1)
                            Text(m?.name ?? "")
                                .font(Typo.body(14, .semibold))
                                .foregroundStyle(fg)
                                .lineLimit(1)
                                .minimumScaleFactor(0.75)
                                .contentTransition(.opacity)
                            Spacer(minLength: 4)
                            Text("\(index + 1) / \(peaks.count)")
                                .font(Typo.body(12.5, .medium))
                                .monospacedDigit()
                                .foregroundStyle(fg.opacity(0.72))
                                .accessibilityLabel("Peak \(index + 1) of \(peaks.count)")
                            railStep("chevron.right", label: "Next peak", peaks: peaks, to: index + 1)
                        }
                        .frame(height: 26)
                        .disabled(peaks.count < 2)
                    }
                    if let m {
                        RailLookControls(mountain: m, look: $model.look, dark: !light, labelsAbove: true, printed: true)
                    }
                }
                .padding(.vertical, 14)
                .frame(maxWidth: .infinity, alignment: .leading)
                // Inset inside the scroll view, so the accent marks that hang in the gutter
                // are not cut by its edge.
                .padding(.horizontal, 16)
                .onGeometryChange(for: CGFloat.self) { $0.size.height } action: { contentHeight = $0 }
            }
            .padding(.horizontal, -16)
            .scrollIndicators(.never)
            // The rail is only as tall as its settings (it no longer runs the window's full
            // height); in a short window the settings scroll.
            .frame(maxHeight: contentHeight > 0 ? contentHeight : nil)
            .onGeometryChange(for: CGFloat.self) { $0.size.height } action: { viewportHeight = $0 }
            // A flat paper fade at the foot of the scroll area says "more below" when the
            // window is short, instead of a hard cut through a row of pills.
            .overlay(alignment: .bottom) {
                if viewportHeight > 0 && viewportHeight < contentHeight - 1 {
                    let w = light ? Palette.paper : Color.black
                    LinearGradient(colors: [w.opacity(0), w.opacity(0.3)], startPoint: .top, endPoint: .bottom)
                        .frame(height: 22)
                        .allowsHitTesting(false)
                }
            }

            if let m, showsReadouts {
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
                // Printed like the foot line's Begin: white word, accent arrow and rule.
                HStack(spacing: 6) {
                    Text("Begin the climb")
                        .font(Typo.body(15, .bold))
                    Image(systemName: "arrow.right").font(.system(size: 12, weight: .heavy))
                        .foregroundStyle(Palette.accent)
                }
                .foregroundStyle(fg)
                .frame(height: 28)
                .overlay(alignment: .bottom) {
                    Rectangle().fill(Palette.accent).frame(height: 2).offset(y: 1)
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(PressableStyle())
            .padding(.top, showsReadouts ? 0 : 16)
            .keyboardShortcut(.defaultAction)
            .disabled(m == nil)
        }
        .padding(.horizontal, 16)
        .padding(.top, 18)
        .padding(.bottom, 20)
        // Printed on the wash, not on paper: a flat 1 pt print (ink under white, paper
        // under ink) keeps the small type crisp over snow, cloud and trees (no blur, no box).
        .shadow(color: (light ? Palette.paper : Palette.ink).opacity(0.6), radius: 0, x: 0, y: 1)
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

    private func railStep(_ symbol: String, label: String, peaks: [CatalogEntry], to i: Int) -> some View {
        Button {
            guard !peaks.isEmpty else { return }
            let next = peaks[(i + peaks.count) % peaks.count]
            withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectPeak(next.id) }
        } label: {
            Image(systemName: symbol)
                .font(.system(size: 11, weight: .bold))
                .foregroundStyle(fg.opacity(0.8))
                .frame(width: 18, height: 26)
                .contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
        .help(label)
        .accessibilityLabel(label)
    }

    private func section(_ title: String, @ViewBuilder _ content: () -> some View) -> some View {
        VStack(alignment: .leading, spacing: 9) {
            Text(title).kickerStyle(fg.opacity(light ? 0.7 : 0.82), size: 10.5)
                .contentTransition(.numericText())
            content()
        }
    }
}

// MARK: - Printed rail controls

/// The climb lengths printed as a line of figures: the chosen one in ink with
/// "min" and an accent underline, the others in a lighter ink. No pill track.
struct DrawerPrintedDurations: View {
    var light = false
    @Binding var selection: Int
    @Namespace private var ns
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        HStack(spacing: 6) {
            ForEach(Durations.all, id: \.self) { m in
                let on = m == selection
                Button {
                    withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { selection = m }
                } label: {
                    Text(on ? "\(m) min" : "\(m)")
                        .font(Typo.body(14, on ? .semibold : .medium))
                        .monospacedDigit()
                        .foregroundStyle(light ? (on ? Palette.ink : Palette.ink.opacity(0.66)) : (on ? Color.white : Color.white.opacity(0.7)))
                        .padding(.horizontal, 4)
                        .frame(height: 26)
                        .overlay(alignment: .bottom) {
                            if on {
                                Rectangle().fill(Palette.accent).frame(height: 2)
                                    .matchedGeometryEffect(id: "mark", in: ns)
                            }
                        }
                        .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .accessibilityLabel("\(m) minutes")
                .accessibilityAddTraits(on ? .isSelected : [])
            }
        }
        .padding(.leading, -4)
    }
}

/// One peak in the rail's printed list: its name, ink and an accent bar when
/// chosen, a lighter ink otherwise. No chip, no flag.
struct DrawerPrintedPeak: View {
    var name: String
    var selected: Bool
    var action: () -> Void

    var body: some View {
        Button(action: action) {
            Text(name)
                .font(Typo.body(13.5, selected ? .semibold : .medium))
                .foregroundStyle(selected ? Palette.ink : Palette.ink.opacity(0.66))
                .lineLimit(1)
                .minimumScaleFactor(0.8)
                .frame(height: 26)
                .frame(maxWidth: .infinity, alignment: .leading)
                // The accent mark hangs in the gutter, so the names line up with the labels.
                .overlay(alignment: .leading) {
                    if selected {
                        Rectangle().fill(Palette.accent).frame(width: 3, height: 13).offset(x: -9)
                    }
                }
                .contentShape(Rectangle())
        }
        .buttonStyle(PressableStyle())
        .accessibilityLabel(name)
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}


// MARK: - Plan rail controls (from c-poster-drawer's LookControls.swift)

/// A row of icon pills; the chosen one slides under (matched geometry) and opens
/// to show its label. Used for the set-off time, the season and Sketch's season.
private struct RailIconSegments<ID: Hashable>: View {
    struct Item {
        var id: ID
        var label: String
        var symbol: String?
        var help: String
    }

    var items: [Item]
    var selection: ID
    /// The version that sits on a scene or a dark backdrop.
    var dark: Bool = false
    /// Show every label, not only the chosen one's.
    var labelsAlways: Bool = false
    /// Printed on paper: no track behind the row, the chosen item in ink with an accent
    /// underline instead of a filled pill (the poster's plan rail).
    var printed: Bool = false
    var choose: (ID) -> Void
    @Namespace private var ns

    var body: some View {
        if printed { printedRow } else { pillRow }
    }

    private var printedRow: some View {
        // Tight enough that six set-off times (the chosen one with its label) fit the
        // 260 pt rail.
        HStack(spacing: 1) {
            ForEach(items, id: \.id) { item in
                let on = item.id == selection
                Button { choose(item.id) } label: {
                    HStack(spacing: 4) {
                        if let symbol = item.symbol {
                            Image(systemName: symbol).font(.system(size: 11.5, weight: on ? .bold : .medium))
                        }
                        if on || item.symbol == nil {
                            Text(item.label)
                                .font(Typo.body(12.5, .semibold))
                                .lineLimit(1)
                                .fixedSize()
                                .transition(.opacity.combined(with: .scale(scale: 0.9, anchor: .leading)))
                        }
                    }
                    .foregroundStyle(on ? (dark ? Color.white : Palette.ink) : (dark ? Color.white.opacity(0.7) : Palette.ink.opacity(0.62)))
                    .padding(.horizontal, 3)
                    .frame(minWidth: 24, minHeight: 26)
                    .overlay(alignment: .bottom) {
                        if on {
                            Rectangle().fill(Palette.accent).frame(height: 2)
                                .matchedGeometryEffect(id: "mark", in: ns)
                        }
                    }
                    .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .help(item.help)
                .accessibilityLabel(item.label)
                .accessibilityAddTraits(on ? .isSelected : [])
            }
        }
        .padding(.leading, -3)
    }

    private var pillRow: some View {
        HStack(spacing: 2) {
            ForEach(items, id: \.id) { item in
                let on = item.id == selection
                Button { choose(item.id) } label: {
                    HStack(spacing: 5) {
                        if let symbol = item.symbol {
                            Image(systemName: symbol).font(.system(size: 11.5, weight: .semibold))
                        }
                        if on || labelsAlways || item.symbol == nil {
                            Text(item.label)
                                .font(Typo.body(12.5, on ? .semibold : .medium))
                                .lineLimit(1)
                                .fixedSize()
                                .transition(.opacity.combined(with: .scale(scale: 0.9, anchor: .leading)))
                        }
                    }
                    .foregroundStyle(on ? (dark ? Palette.ink : .white) : (dark ? Color.white.opacity(0.88) : Palette.ink.opacity(0.78)))
                    .padding(.horizontal, on || labelsAlways ? 11 : 8)
                    .frame(minWidth: 30, minHeight: 28)
                    .background {
                        if on {
                            Capsule()
                                .fill(dark ? Color.white : Palette.ink)
                                .matchedGeometryEffect(id: "pill", in: ns)
                        }
                    }
                    .contentShape(Capsule())
                }
                .buttonStyle(PressableStyle())
                .help(item.help)
                .accessibilityLabel(item.label)
                .accessibilityAddTraits(on ? .isSelected : [])
            }
        }
        .padding(3)
        .background(Capsule().fill(dark ? Palette.glass : Palette.ink.opacity(0.06)))
    }
}

/// The set-off time and season controls for a catalog peak (Expedition and the
/// poster). The season row only shows where seasons visibly change the view
/// (``SeasonRule``). The scene previews every choice at once (SceneHost crossfades).
private struct RailLookControls: View {
    var mountain: Mountain
    @Binding var look: SceneLook
    var dark: Bool = false
    /// Rows stacked (plan card) or side by side (poster).
    var stacked: Bool = true
    /// Each row's label above its pills (the narrow plan rail).
    var labelsAbove: Bool = false
    /// Printed rows (no pill tracks), for the poster's plan rail.
    var printed: Bool = false
    @Environment(\.accessibilityReduceMotion) private var reduceMotion

    var body: some View {
        let seasons = SeasonRule.applies(to: mountain)
        // labelsAbove matches the plan rail's sections (20 pt apart, 10.5 pt kicker 9 pt above).
        let layout = stacked ? AnyLayout(VStackLayout(alignment: .leading, spacing: labelsAbove ? 20 : 9))
                             : AnyLayout(HStackLayout(alignment: .center, spacing: 22))
        layout {
            row("Set off") {
                RailIconSegments(items: timeItems, selection: look.timeOfDay, dark: dark, printed: printed) { t in
                    update { $0.timeOfDay = t }
                }
            }
            if seasons {
                row("Season") {
                    RailIconSegments(items: seasonItems, selection: look.shownSeason(for: mountain), dark: dark, printed: printed) { s in
                        update { $0.season = s == SeasonRule.typical(for: mountain) ? nil : s }
                    }
                }
                .transition(.opacity.combined(with: .offset(y: 4)))
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: seasons)
    }

    private func update(_ edit: (inout SceneLook) -> Void) {
        var l = look
        edit(&l)
        withAnimation(Motion.respecting(reduceMotion, Motion.spring)) { look = l }
    }

    @ViewBuilder private func row(_ title: String, @ViewBuilder _ content: () -> some View) -> some View {
        if labelsAbove {
            VStack(alignment: .leading, spacing: 9) {
                Text(title).kickerStyle(dark ? .white.opacity(0.82) : Palette.muted, size: 10.5)
                content()
            }
        } else {
            HStack(spacing: 10) {
                Text(title)
                    .kickerStyle(dark ? .white.opacity(0.82) : Palette.muted, size: 10)
                    .frame(width: stacked ? 54 : nil, alignment: .leading)
                    .fixedSize()
                content()
            }
        }
    }

    private var timeItems: [RailIconSegments<TimeOfDay>.Item] {
        let real = SummitFormat.clock(mountain.trail.hour(at: 0))
        return TimeOfDay.allCases.map { t in
            let help: String
            if let h = t.setOffHour(for: mountain) {
                help = "Set off at \(SummitFormat.clock(h)) (\(t.label.lowercased()))"
            } else {
                help = "The route's real timing: set off at \(real)"
            }
            return .init(id: t, label: t.label, symbol: t.symbol, help: help)
        }
    }

    private var seasonItems: [RailIconSegments<Season>.Item] {
        let usual = SeasonRule.typical(for: mountain)
        return Season.allCases.map { s in
            .init(id: s, label: s.lookLabel, symbol: s.lookSymbol,
                  help: s == usual ? "\(s.lookLabel), the season of the real climb" : s.lookLabel)
        }
    }
}
