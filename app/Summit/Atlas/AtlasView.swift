import AppKit
import SummitCore
import SwiftUI

/// Atlas: the map first. Every peak sits on a dot-matrix world with its label
/// inside the map. Labels are placed once for all peaks (leader lines keep them
/// apart) and never move: choosing a time only grows, shrinks and recolours the
/// markers. Clicking a peak or its label inspects it in the route panel; the map
/// itself never zooms. Clicking the panel's scene card opens the poster.
///
/// Drawing is split by how often things change: the land dots are one cached
/// path in a layer that redraws only when the map size changes; the markers are
/// a small Canvas animated by one value; the labels are plain text views at fixed
/// positions whose colour alone animates.
struct AtlasView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var world: [(Double, Double)] = []
    @State private var cache = AtlasLayoutCache()
    @State private var hovered: String?
    /// Marker emphasis animates from `from` to the current state: `emphasis` runs
    /// from `emphasisTarget - 1` to `emphasisTarget`.
    @State private var from = MarkerState(minutes: 0, selected: "", focused: nil)
    @State private var emphasis: Double = 1
    @State private var emphasisTarget = 1

    nonisolated static let space = "atlas-map"

    var body: some View {
        let state = MarkerState(minutes: model.plan.minutes, selected: model.plan.peakID, focused: model.atlasFocus)
        VStack(spacing: 0) {
            Color.clear.frame(height: TopBar.height)
            GeometryReader { geo in
                let rect = Self.mapRect(in: geo.size)
                let labels = cache.layout(peaks: model.entries, rect: rect)
                ZStack(alignment: .topLeading) {
                    AtlasLandLayer(path: cache.land(world, rect: rect), rect: rect, dots: world.count)
                        .equatable()
                    AtlasMarkers(labels: labels, from: from, to: state, hovered: hovered,
                                 emphasis: emphasis, target: emphasisTarget, rect: rect)
                    AtlasLabels(labels: labels, state: state, hovered: hovered)
                }
                .frame(width: geo.size.width, height: geo.size.height, alignment: .topLeading)
                .coordinateSpace(.named(Self.space))
                .contentShape(Rectangle())
                .onTapGesture { loc in tap(at: loc) }
                .onContinuousHover { phase in
                    switch phase {
                    case .active(let loc):
                        let h = cache.hit(loc)
                        if h != hovered { hovered = h }
                        (h == nil ? NSCursor.arrow : NSCursor.pointingHand).set()
                    case .ended:
                        if hovered != nil { hovered = nil }
                        NSCursor.arrow.set()
                    }
                }
            }
            // The 1100 pt window has no room for the full 360 pt scale beside the route panel (the row
            // overflowed and pushed the scale onto the window's left edge): narrow the scale there.
            ViewThatFits(in: .horizontal) {
                bottomRow(scaleWidth: 360)
                bottomRow(scaleWidth: 288)
                bottomRow(scaleWidth: 250)
                // With the scale on the logo's 86 pt edge the 1100 pt window needs a tighter row.
                bottomRow(scaleWidth: 250, gap: 18)
                bottomRow(scaleWidth: 230, gap: 18)
            }
            // The time scale starts on the SUMMIT logo's left edge and the route panel ends with the tabs'
            // right edge (the map art itself does not move).
            .padding(.leading, TopBar.leading)
            .padding(.trailing, 24)
            .padding(.bottom, 24)
            .padding(.top, 8)
        }
        .background(Palette.sand)
        .onAppear {
            if world.isEmpty { world = WorldDots.load(from: model.library?.directory)?.cells() ?? [] }
            from = state
        }
        .onChange(of: state) { old, _ in
            from = old
            emphasisTarget += 1
            if reduceMotion {
                emphasis = Double(emphasisTarget)
            } else {
                withAnimation(.smooth(duration: 0.38)) { emphasis = Double(emphasisTarget) }
            }
        }
    }

    /// The time scale and the route panel under the map.
    private func bottomRow(scaleWidth: CGFloat, gap: CGFloat = 28) -> some View {
        HStack(alignment: .top, spacing: gap) {
            TimeScale(minutes: model.plan.minutes) { m in
                withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectDuration(m) }
            }
            .frame(width: scaleWidth)
            .padding(.top, 14)
            Spacer(minLength: 0)
            RoutePanel()
        }
    }

    /// The equirectangular map, fitted to the space and centred.
    static func mapRect(in size: CGSize) -> CGRect {
        let latSpan = WorldDots.latTop - WorldDots.latBottom
        let aspect = 360 / latSpan
        let avail = CGRect(x: 32, y: 4, width: size.width - 64, height: size.height - 8)
        var w = avail.width, h = w / aspect
        if h > avail.height { h = avail.height; w = h * aspect }
        return CGRect(x: avail.midX - w / 2, y: avail.minY + (avail.height - h) / 2, width: w, height: h)
    }

    /// A click on a peak or its label inspects it (and chooses it if it fits the
    /// time); a click on open map goes back to the chosen climb. Never zooms.
    private func tap(at loc: CGPoint) {
        let anim = Motion.respecting(reduceMotion, Motion.standard)
        if let id = cache.hit(loc), let e = model.entry(id) {
            withAnimation(anim) {
                model.selectPeak(id)
                model.atlasFocus = e.minutes == model.plan.minutes ? nil : id
            }
        } else if model.atlasFocus != nil {
            withAnimation(anim) { model.atlasFocus = nil }
        }
    }
}

/// Lon/lat to view points on the map rect (equirectangular, no zoom).
struct AtlasProjection {
    var rect: CGRect

    func point(lon: Double, lat: Double) -> CGPoint {
        let latSpan = WorldDots.latTop - WorldDots.latBottom
        return CGPoint(x: rect.minX + CGFloat(lon + 180) * rect.width / 360,
                       y: rect.minY + CGFloat(WorldDots.latTop - lat) * rect.height / CGFloat(latSpan))
    }
}

/// What the markers show: the chosen time, the chosen peak and the inspected one.
struct MarkerState: Equatable {
    var minutes: Int
    var selected: String
    var focused: String?

    /// Marker half-size, fill and outline for a peak.
    func style(_ l: AtlasLabel) -> (size: CGFloat, fill: RGB, outline: Double, ring: Double) {
        let fits = l.minutes == minutes
        if l.id == selected && fits { return (8.5, Self.accent, 0, 0) }
        if l.id == focused { return (7.5, Self.accent, 0, 1) }
        if fits { return (6, Self.ink, 0, 0) }
        return (3.8, Self.panel, 1, 0)
    }

    static let accent = RGB(0xFF6B3D)
    static let ink = RGB(0x2B2F3A)
    static let panel = RGB(0xF8F4EA)
}

/// Graticule and land dots: one cached path, redrawn only when the map size changes.
nonisolated struct AtlasLandLayer: View, Equatable {
    var path: Path
    var rect: CGRect
    var dots: Int

    static func == (a: Self, b: Self) -> Bool { a.rect == b.rect && a.dots == b.dots }

    var body: some View {
        Canvas(rendersAsynchronously: false) { ctx, _ in
            let proj = AtlasProjection(rect: rect)
            var grat = Path()
            for lon in stride(from: -150.0, through: 150, by: 30) {
                grat.move(to: proj.point(lon: lon, lat: WorldDots.latTop))
                grat.addLine(to: proj.point(lon: lon, lat: WorldDots.latBottom))
            }
            for lat in stride(from: -60.0, through: 60, by: 30) {
                grat.move(to: proj.point(lon: -180, lat: lat))
                grat.addLine(to: proj.point(lon: 180, lat: lat))
            }
            ctx.stroke(grat, with: .color(Color(hex: 0xE2D9C4)), lineWidth: 1)
            ctx.fill(path, with: .color(Color(hex: 0xD6CBB3)))
        }
        .allowsHitTesting(false)
    }
}

/// Leader lines and peak markers. Only `emphasis` animates: each marker eases
/// from its old size and colour to its new ones.
struct AtlasMarkers: View, Animatable {
    var labels: [AtlasLabel]
    var from: MarkerState
    var to: MarkerState
    var hovered: String?
    var emphasis: Double
    var target: Int
    var rect: CGRect

    var animatableData: Double {
        get { emphasis }
        set { emphasis = newValue }
    }

    var body: some View {
        Canvas(rendersAsynchronously: false) { ctx, _ in
            let t = CGFloat(min(1, max(0, 1 - (Double(target) - emphasis))))
            // Leader lines under everything else.
            var leaders = Path()
            for l in labels where l.leader {
                leaders.move(to: CGPoint(x: l.point.x, y: l.point.y - 2))
                leaders.addLine(to: l.anchor)
            }
            ctx.stroke(leaders, with: .color(Palette.ink2.opacity(0.5)), lineWidth: 0.9)

            let styled = labels.map { l -> (AtlasLabel, CGFloat, RGB, Double, Double) in
                let a = from.style(l), b = to.style(l)
                return (l, a.size + (b.size - a.size) * t, a.fill.mixed(b.fill, Double(t)),
                        a.outline + (b.outline - a.outline) * Double(t), a.ring + (b.ring - a.ring) * Double(t))
            }
            // Small markers first, the chosen one on top.
            for (l, s, fill, outline, ring) in styled.sorted(by: { $0.1 < $1.1 }) {
                let c = l.point
                var tri = Path()
                tri.move(to: CGPoint(x: c.x - s, y: c.y + s * 0.7))
                tri.addLine(to: CGPoint(x: c.x, y: c.y - s))
                tri.addLine(to: CGPoint(x: c.x + s, y: c.y + s * 0.7))
                tri.closeSubpath()
                ctx.fill(tri, with: .color(fill.color))
                if outline > 0.01 {
                    ctx.stroke(tri, with: .color(Palette.ink2.opacity(0.75 * outline)), lineWidth: 0.9)
                }
                if ring > 0.01 {
                    let r = s + 6
                    ctx.stroke(Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r * 0.82, width: r * 2, height: r * 2)),
                               with: .color(Palette.accent.opacity(0.85 * ring)), lineWidth: 1.4)
                }
                if l.id == hovered {
                    let r = s + 4
                    ctx.stroke(Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r * 0.82, width: r * 2, height: r * 2)),
                               with: .color(Palette.ink2.opacity(0.35)), lineWidth: 1)
                }
            }
        }
        .allowsHitTesting(false)
    }
}

/// Peak names at their fixed spots. Fitting the chosen time makes a label ink and
/// semibold; the chosen, inspected or hovered peak gets a paper chip. Nothing moves.
struct AtlasLabels: View {
    var labels: [AtlasLabel]
    var state: MarkerState
    var hovered: String?

    var body: some View {
        ZStack(alignment: .topLeading) {
            ForEach(labels) { l in
                let fits = l.minutes == state.minutes
                let chosen = (l.id == state.selected && fits) || l.id == state.focused
                let strong = chosen || l.id == hovered
                Text(l.label)
                    .font(Typo.body(AtlasLayoutCache.fontSize, fits || chosen ? .semibold : .medium))
                    .foregroundStyle(strong ? Palette.ink : (fits ? Palette.ink2 : Palette.mutedOnSand))
                    .lineLimit(1)
                    .fixedSize()
                    .padding(.leading, 2)
                    .frame(width: l.rect.width, height: l.rect.height, alignment: .leading)
                    .background {
                        RoundedRectangle(cornerRadius: 4, style: .continuous)
                            .fill(Palette.panel.opacity(strong ? 0.95 : 0))
                            .overlay(RoundedRectangle(cornerRadius: 4, style: .continuous)
                                .strokeBorder(Palette.accent.opacity(chosen ? 0.7 : 0), lineWidth: 1))
                            .padding(.horizontal, -4)
                            .padding(.vertical, -1)
                    }
                    .atlasDebugFrame(l.id)
                    .position(x: l.rect.midX, y: l.rect.midY)
                    .animation(Motion.quick, value: strong)
                    .animation(Motion.standard, value: fits)
            }
        }
        .allowsHitTesting(false)
    }
}

#if DEBUG
/// Snapshot support: the frames the labels were actually laid out at.
enum AtlasDebug {
    static var frames: [String: CGRect] = [:]
}
#endif

extension View {
    /// Debug builds record each label's laid-out frame (snapshot mode compares
    /// them across chosen times); release builds do nothing.
    @ViewBuilder func atlasDebugFrame(_ id: String) -> some View {
        #if DEBUG
        onGeometryChange(for: CGRect.self) { $0.frame(in: .named(AtlasView.space)) } action: { AtlasDebug.frames[id] = $0 }
        #else
        self
        #endif
    }
}

/// The time scale: six segments like a map's scale bar; the chosen one is accent.
struct TimeScale: View {
    var minutes: Int
    var choose: (Int) -> Void
    @Namespace private var ns

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Time scale · minutes of focus").kickerStyle(Palette.mutedOnSand, size: 10.5)
            HStack(spacing: 0) {
                ForEach(Array(Durations.all.enumerated()), id: \.element) { i, d in
                    Button { choose(d) } label: {
                        ZStack {
                            Rectangle().fill(i % 2 == 0 ? Palette.ink2 : Palette.panel)
                            if d == minutes {
                                Rectangle().fill(Palette.accent).matchedGeometryEffect(id: "seg", in: ns)
                            }
                        }
                        .frame(height: 14)
                        .contentShape(Rectangle())
                    }
                    .buttonStyle(PressableStyle())
                    .accessibilityLabel("\(d) minutes")
                    .accessibilityAddTraits(d == minutes ? .isSelected : [])
                }
            }
            .overlay(Rectangle().strokeBorder(Palette.ink2, lineWidth: 1.5))
            HStack(spacing: 0) {
                ForEach(Durations.all, id: \.self) { d in
                    Button { choose(d) } label: {
                        Text("\(d)")
                            .font(Typo.body(12.5, d == minutes ? .bold : .regular))
                            .monospacedDigit()
                            .foregroundStyle(d == minutes ? Palette.accentDeep : Palette.ink2)
                            .frame(maxWidth: .infinity, alignment: .leading)
                            .contentShape(Rectangle())
                    }
                    .buttonStyle(PressableStyle())
                }
            }
            // Narrow scales (1100 pt window) tighten the legend instead of wrapping "Other peaks".
            ViewThatFits(in: .horizontal) {
                legendRow(spacing: 16)
                legendRow(spacing: 9)
                VStack(alignment: .leading, spacing: 4) {
                    HStack(spacing: 16) {
                        legend(fill: Palette.accent, stroke: nil, size: 6, "Chosen climb")
                        legend(fill: Palette.ink2, stroke: nil, size: 5, "Fits your time")
                    }
                    legend(fill: Palette.panel, stroke: Palette.ink2, size: 4, "Other peaks")
                }
            }
            .padding(.top, 6)
        }
    }

    private func legendRow(spacing: CGFloat) -> some View {
        HStack(spacing: spacing) {
            legend(fill: Palette.accent, stroke: nil, size: 6, "Chosen climb")
            legend(fill: Palette.ink2, stroke: nil, size: 5, "Fits your time")
            legend(fill: Palette.panel, stroke: Palette.ink2, size: 4, "Other peaks")
        }
    }

    private func legend(fill: Color, stroke: Color?, size: CGFloat, _ text: String) -> some View {
        HStack(spacing: 6) {
            Canvas { ctx, sz in
                var tri = Path()
                let c = CGPoint(x: sz.width / 2, y: sz.height / 2 + 1)
                tri.move(to: CGPoint(x: c.x - size, y: c.y + size * 0.7))
                tri.addLine(to: CGPoint(x: c.x, y: c.y - size))
                tri.addLine(to: CGPoint(x: c.x + size, y: c.y + size * 0.7))
                tri.closeSubpath()
                ctx.fill(tri, with: .color(fill))
                if let stroke { ctx.stroke(tri, with: .color(stroke), lineWidth: 0.9) }
            }
            .frame(width: 14, height: 14)
            Text(text).font(Typo.body(11.5)).foregroundStyle(Palette.mutedOnSand).fixedSize()
        }
    }
}

/// The route panel: the chosen (or inspected) peak with its scene card and facts.
/// The scene card opens the poster (a large postcard of the art).
struct RoutePanel: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.posterNamespace) private var posterNS
    @State private var cardHover = false

    static let card = CGSize(width: 236, height: 176)

    var body: some View {
        @Bindable var model = model
        let id = model.atlasFocus ?? model.plan.peakID
        let m = model.mountain(id)
        HStack(alignment: .top, spacing: 18) {
            ZStack {
                if let m, model.poster != m.id {
                    Button {
                        cardHover = false
                        // Reduced motion: a short crossfade instead of the card growing.
                        withAnimation(reduceMotion ? .easeInOut(duration: 0.2) : .smooth(duration: 0.42)) { model.poster = m.id }
                    } label: {
                        let lifted = cardHover || model.snapshotAtlasCardHover
                        ScaledScene(renderSize: Self.card, scene: SceneHost(mountain: m, progress: 0, look: model.look))
                            .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))
                            .posterMatch(m.id, in: reduceMotion ? nil : posterNS)
                            .overlay(alignment: .bottomLeading) { openTab(lifted: lifted) }
                            // Hovered: a 2 pt accent keyline round the picture, so the whole card reads as the target.
                            .overlay {
                                RoundedRectangle(cornerRadius: 10, style: .continuous)
                                    .strokeBorder(Palette.accent, lineWidth: 2)
                                    .opacity(lifted ? 1 : 0)
                            }
                            // The card lifts off the panel on hover: a deeper offset print shadow, no blur.
                            .background {
                                RoundedRectangle(cornerRadius: 10, style: .continuous)
                                    .fill(Palette.ink.opacity(lifted ? 0.30 : 0.16))
                                    .offset(x: lifted ? 4 : 2, y: lifted ? 6 : 3)
                            }
                            .offset(y: lifted ? -3 : 0)
                    }
                    .buttonStyle(PressableStyle())
                    .onHover { h in
                        withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { cardHover = h }
                    }
                    // A pointing hand (no NSCursor push/pop: the card leaves mid-hover when it opens).
                    .pointerStyle(.link)
                    .help("Open the poster and the climb settings")
                    .accessibilityLabel("Open the poster and climb settings of \(m.name)")
                    .id(m.id)
                    .transition(.opacity)
                }
            }
            .frame(width: Self.card.width, height: Self.card.height)

            if let m {
                let f = PeakFacts(mountain: m, look: model.look)
                let fits = m.minutes == model.plan.minutes
                VStack(alignment: .leading, spacing: 0) {
                    Text(m.name)
                        .font(Typo.display(30))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .minimumScaleFactor(0.7)
                    HStack(spacing: 6) {
                        FlagView(code: m.countryCode, height: 10)
                        Text("\(m.country) · \(m.trail.name) · \(m.minutes) min")
                            .font(Typo.body(12))
                            .foregroundStyle(Self.detailInk)
                            .lineLimit(1)
                    }
                    .padding(.top, 2)
                    // Two columns of figures: the second starts on Begin's leading edge, so the
                    // details span the card's whole width above the task line (no empty right third).
                    HStack(alignment: .top, spacing: 0) {
                        Grid(alignment: .leading, horizontalSpacing: 12, verticalSpacing: 3) {
                            GridRow { rowLabel("Summit"); rowValue(f.summit) }
                            GridRow { rowLabel("Climb"); rowValue(f.gain) }
                        }
                        .frame(width: Self.detailsSplit, alignment: .leading)
                        Grid(alignment: .leading, horizontalSpacing: 12, verticalSpacing: 3) {
                            GridRow { rowLabel("Set off"); rowValue(f.setOff) }
                            GridRow { rowLabel("Top"); rowValue(f.top) }
                        }
                    }
                    .padding(.top, 10)
                    Spacer(minLength: 10)
                    if fits {
                        HStack(spacing: 10) {
                            TextField("", text: $model.task, prompt: Text("Today I'm working on…").foregroundStyle(Palette.muted.opacity(0.75)))
                                .textFieldStyle(.plain)
                                .font(Typo.body(13.5, .medium))
                                .padding(.horizontal, 10)
                                .frame(height: 38)
                                .background(RoundedRectangle(cornerRadius: 9).strokeBorder(Palette.rule, lineWidth: 1.2))
                            Button("Begin the climb") {
                                model.selectPeak(m.id)
                                model.openPermitForPlan()
                            }
                            .buttonStyle(FilledButtonStyle(fill: Palette.ink2, height: 38, font: Typo.body(13.5, .semibold)))
                            .frame(width: 150)
                        }
                    } else {
                        HStack(spacing: 10) {
                            Text("A \(m.minutes)-minute climb.")
                                .font(Typo.body(12.5))
                                .foregroundStyle(Self.detailInk)
                            Spacer()
                            Button("Choose \(m.minutes) min to climb it") {
                                withAnimation(Motion.respecting(reduceMotion, Motion.standard)) {
                                    model.selectDuration(m.minutes)
                                    model.selectPeak(m.id)
                                }
                            }
                            .buttonStyle(OutlineButtonStyle(height: 38))
                        }
                    }
                }
                .frame(width: 400, alignment: .leading)
                .id(m.id)
                .transition(.opacity.combined(with: .offset(y: 6)))
            }
        }
        .padding(14)
        .frame(height: 204)
        .background(
            RoundedRectangle(cornerRadius: 14, style: .continuous).fill(Palette.panel)
        )
        .overlay(RoundedRectangle(cornerRadius: 14, style: .continuous).strokeBorder(Palette.land, lineWidth: 1.2))
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: id)
    }

    /// The card's printed affordance: a paper tab that names what a click gives ("Poster &
    /// settings" with an expand mark). Hovered, the tab inverts to ink with paper type (and a
    /// paper keyline so it still reads on dark night art) while the whole card lifts.
    private func openTab(lifted: Bool) -> some View {
        HStack(spacing: 6) {
            Text("Poster & settings")
                .font(.custom(PlanForm.labelFace, size: 11.5))
                .textCase(.uppercase)
                .tracking(1.3)
            Image(systemName: "arrow.up.left.and.arrow.down.right")
                .font(.system(size: 9.5, weight: .bold))
        }
        .foregroundStyle(lifted ? PlanForm.paper : PlanForm.ink)
        .padding(.horizontal, 9)
        .frame(height: 24)
        .background {
            RoundedRectangle(cornerRadius: 3, style: .continuous)
                .fill(Color.black.opacity(0.22))
                .offset(x: 1.5, y: lifted ? 2.5 : 1.5)
            RoundedRectangle(cornerRadius: 3, style: .continuous)
                .fill(lifted ? PlanForm.ink : PlanForm.paper)
        }
        .overlay {
            RoundedRectangle(cornerRadius: 3, style: .continuous)
                .strokeBorder(PlanForm.paper, lineWidth: 1.5)
                .opacity(lifted ? 1 : 0)
        }
        .padding(8)
        .accessibilityHidden(true)
    }

    /// The card's small grey details (meta line and row labels): darker than `Palette.muted`
    /// so 12 pt text keeps >= 4.5:1 on the panel after anti-aliasing (muted measured ~3.7-4.0:1).
    private static let detailInk = Color(hex: 0x4E525A)

    /// Where the details' second column starts: Begin's leading edge (400 pt column - 150 pt
    /// Begin - 10 pt gap = the task field's width + the gap).
    private static let detailsSplit: CGFloat = 250

    private func rowLabel(_ s: String) -> some View {
        Text(s).font(Typo.body(12.5)).foregroundStyle(Self.detailInk)
    }

    private func rowValue(_ s: String) -> some View {
        Text(s).font(Typo.body(12.5, .semibold)).monospacedDigit().foregroundStyle(Palette.ink).gridColumnAlignment(.trailing)
            .contentTransition(.numericText())
    }
}
