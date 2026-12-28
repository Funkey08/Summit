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
                    // Hover hint: the peak's climb length in one printed line under its label.
                    if let h = hovered, h != model.atlasSlip, let l = labels.first(where: { $0.id == h }) {
                        Text(l.minutes == model.plan.minutes ? "\(l.minutes) min · click to plan" : "\(l.minutes)-minute climb")
                            .font(Typo.body(11, .medium))
                            .monospacedDigit()
                            .foregroundStyle(Palette.ink2)
                            .padding(.horizontal, 6)
                            .frame(height: 18)
                            .background(RoundedRectangle(cornerRadius: 3, style: .continuous).fill(Palette.paper))
                            .overlay(RoundedRectangle(cornerRadius: 3, style: .continuous).strokeBorder(Palette.rule, lineWidth: 1))
                            .fixedSize()
                            .position(x: min(max(l.rect.midX, 70), geo.size.width - 70), y: l.rect.maxY + 12)
                            .allowsHitTesting(false)
                            .transition(.opacity)
                    }
                    if let id = model.atlasSlip, let l = labels.first(where: { $0.id == id }) {
                        // The slip is laid out in the whole map area (inset a little), beside its pin.
                        PinSlipPlacement(anchor: l.point, keepClear: Self.pinBox(l.point).union(l.rect.insetBy(dx: -6, dy: -3)),
                                         label: l.rect, margin: 10,
                                         area: Self.slipArea(map: rect, in: geo.size)) {
                            AtlasSlip(id: id, close: { closeSlip() })
                                .contentShape(Rectangle())
                                .onTapGesture {}
                            PinSlipString(leftward: false).stroke(Palette.ink2.opacity(0.6), lineWidth: 1).allowsHitTesting(false)
                            PinSlipString(leftward: true).stroke(Palette.ink2.opacity(0.6), lineWidth: 1).allowsHitTesting(false)
                            Rectangle().fill(Palette.ink2.opacity(0.6)).allowsHitTesting(false)
                            Circle().fill(Palette.sand)
                                .overlay(Circle().strokeBorder(Palette.kraftDeep, lineWidth: 1.4))
                                .allowsHitTesting(false)
                        }
                        .frame(width: geo.size.width, height: geo.size.height)
                        .id(id)
                        .transition(.opacity.combined(with: .scale(scale: 0.97)))
                    }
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
            // Map first: the route panel is gone; the time choice is one printed scale bar along the map's foot.
            AtlasScaleBar(minutes: model.plan.minutes) { m in
                withAnimation(Motion.respecting(reduceMotion, Motion.standard)) {
                    model.selectDuration(m)
                    if let s = model.atlasSlip, model.entry(s)?.minutes == m { model.atlasFocus = nil }
                }
            }
            .padding(.leading, TopBar.leading)
            .padding(.trailing, 24)
            .padding(.bottom, 18)
            .padding(.top, 2)
        }
        .background(Palette.sand)
        .onExitCommand { if model.atlasSlip != nil { closeSlip() } }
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

    /// The box a pin draws in (the slip never covers it).
    static func pinBox(_ p: CGPoint) -> CGRect {
        CGRect(x: p.x - 9, y: p.y - 10, width: 18, height: 18)
    }

    /// The slip stays over the printed map: its width inset 10 pt, its height a little taller (24 pt above,
    /// 4 pt below) so a tall slip still fits at 1100 pt; never outside the map's space.
    static func slipArea(map r: CGRect, in size: CGSize) -> CGRect {
        let x0 = max(10, r.minX + 10), x1 = min(size.width - 10, r.maxX - 10)
        let y0 = max(4, r.minY - 24), y1 = min(size.height - 4, r.maxY + 4)
        return CGRect(x: x0, y: y0, width: x1 - x0, height: y1 - y0)
    }

    private func closeSlip() {
        withAnimation(Motion.respecting(reduceMotion, Motion.quick)) {
            model.atlasSlip = nil
            model.atlasFocus = nil
        }
    }

    /// The equirectangular map, fitted to the space and centred.
    static func mapRect(in size: CGSize) -> CGRect {
        let latSpan = WorldDots.latTop - WorldDots.latBottom
        let aspect = 360 / latSpan
        let avail = CGRect(x: 24, y: 4, width: size.width - 48, height: size.height - 8)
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
                // A second click on the open pin folds its slip away.
                model.atlasSlip = model.atlasSlip == id ? nil : id
            }
        } else if model.atlasFocus != nil || model.atlasSlip != nil {
            withAnimation(anim) {
                model.atlasFocus = nil
                model.atlasSlip = nil
            }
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
            // Small markers first, the chosen one on top. The chosen time's peaks stand as printed
            // map pins (accent when chosen), the other lengths as quiet dots; both fit the label room.
            for (l, s, fill, _, ring) in styled.sorted(by: { $0.1 < $1.1 }) {
                let c = l.point
                let pin = min(1, max(0, (s - 3.8) / 2.2))
                if pin < 0.999 {
                    let r: CGFloat = 2.4
                    ctx.fill(Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: r * 2, height: r * 2)),
                             with: .color(Palette.mutedOnSand.opacity(0.62 * (1 - pin))))
                }
                if pin > 0.001 {
                    AtlasPin.draw(in: ctx, at: c, size: s, fill: fill.color, opacity: pin)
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
                        withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.42))) { model.poster = m.id }
                    } label: {
                        ScaledScene(renderSize: Self.card, scene: SceneHost(mountain: m, progress: 0, look: model.look))
                            .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))
                            .overlay(alignment: .bottomTrailing) {
                                Label("Poster", systemImage: "arrow.up.left.and.arrow.down.right")
                                    .font(Typo.body(11.5, .semibold))
                                    .foregroundStyle(.white)
                                    .padding(.horizontal, 9)
                                    .frame(height: 24)
                                    .background(Capsule().fill(Palette.glass))
                                    .padding(8)
                                    .opacity(cardHover ? 1 : 0)
                                    .scaleEffect(cardHover ? 1 : 0.92, anchor: .bottomTrailing)
                            }
                            .scaleEffect(cardHover ? 1.015 : 1)
                    }
                    .buttonStyle(PressableStyle())
                    .onHover { h in withAnimation(Motion.quick) { cardHover = h } }
                    .help("Open the poster")
                    .accessibilityLabel("Open the poster of \(m.name)")
                    .posterMatch(m.id, in: posterNS)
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
                            .foregroundStyle(Palette.muted)
                            .lineLimit(1)
                    }
                    .padding(.top, 2)
                    Grid(alignment: .leading, horizontalSpacing: 12, verticalSpacing: 3) {
                        GridRow {
                            rowLabel("Summit"); rowValue(f.summit)
                            rowLabel("Set off"); rowValue(f.setOff)
                        }
                        GridRow {
                            rowLabel("Climb"); rowValue(f.gain)
                            rowLabel("Top"); rowValue(f.top)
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
                                .foregroundStyle(Palette.muted)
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

    private func rowLabel(_ s: String) -> some View {
        Text(s).font(Typo.body(12.5)).foregroundStyle(Palette.muted)
    }

    private func rowValue(_ s: String) -> some View {
        Text(s).font(Typo.body(12.5, .semibold)).monospacedDigit().foregroundStyle(Palette.ink).gridColumnAlignment(.trailing)
            .contentTransition(.numericText())
    }
}

/// A printed map pin: a round head on a short point, with a paper eye and a tiny ground tick.
/// It fits the marker room the labels keep clear of (tip at +0.72 s, head top at -1.0 s).
enum AtlasPin {
    static func draw(in ctx: GraphicsContext, at c: CGPoint, size s: CGFloat, fill: Color, opacity: Double) {
        let r = s * 0.58
        let hc = CGPoint(x: c.x, y: c.y - s * 0.42)
        let tip = CGPoint(x: c.x, y: c.y + s * 0.72)
        var tick = Path()
        tick.move(to: CGPoint(x: tip.x - s * 0.42, y: tip.y))
        tick.addLine(to: CGPoint(x: tip.x + s * 0.42, y: tip.y))
        ctx.stroke(tick, with: .color(Palette.ink2.opacity(0.4 * opacity)), lineWidth: 1)
        var p = Path(ellipseIn: CGRect(x: hc.x - r, y: hc.y - r, width: r * 2, height: r * 2))
        p.move(to: CGPoint(x: hc.x - r * 0.7, y: hc.y + r * 0.5))
        p.addLine(to: tip)
        p.addLine(to: CGPoint(x: hc.x + r * 0.7, y: hc.y + r * 0.5))
        p.closeSubpath()
        ctx.fill(p, with: .color(fill.opacity(opacity)))
        let e = r * 0.38
        ctx.fill(Path(ellipseIn: CGRect(x: hc.x - e, y: hc.y - e, width: e * 2, height: e * 2)),
                 with: .color(Palette.paper.opacity(opacity)))
    }
}

/// The slip's string: from the pin's head (bottom corner) straight up, then over to the eyelet
/// (top corner), as one quadratic curve so it clears the pin's own label.
nonisolated struct PinSlipString: Shape {
    var leftward: Bool

    func path(in r: CGRect) -> Path {
        var p = Path()
        guard r.width > 0.5, r.height > 0.5 else { return p }
        let start = CGPoint(x: leftward ? r.maxX : r.minX, y: r.maxY)
        let end = CGPoint(x: leftward ? r.minX : r.maxX, y: r.minY)
        p.move(to: start)
        p.addQuadCurve(to: end, control: CGPoint(x: start.x, y: end.y))
        return p
    }
}

/// Places one view (the slip) beside an anchor inside the container: right of the pin when
/// there is room, else left, else above or below; always clamped inside, never over `keepClear`.
struct PinSlipPlacement: Layout {
    var anchor: CGPoint
    var keepClear: CGRect
    var label: CGRect
    var margin: CGFloat
    /// Where the slip may go (the printed map, a little extended); nil = the whole container inset by margin.
    var area: CGRect? = nil

    func sizeThatFits(proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) -> CGSize {
        proposal.replacingUnspecifiedDimensions()
    }

    func placeSubviews(in bounds: CGRect, proposal: ProposedViewSize, subviews: Subviews, cache: inout ()) {
        guard let v = subviews.first else { return }
        let s = v.sizeThatFits(.unspecified)
        let k = keepClear.offsetBy(dx: bounds.minX, dy: bounds.minY)
        let r = Self.frame(size: s, keepClear: k, area: area.map { $0.offsetBy(dx: bounds.minX, dy: bounds.minY) }
                           ?? bounds.insetBy(dx: margin, dy: margin))
        v.place(at: r.origin, proposal: ProposedViewSize(s))
        // The tag string runs from the pin to an eyelet (subview 4) on the slip's near edge: subviews 1 and 2
        // (rising right / rising left) go up from the pin's head and over the pin's label when the label sits
        // between pin and slip; subview 3 is a level string at the pin's height when nothing is in between.
        guard subviews.count >= 5 else { return }
        let p = CGPoint(x: anchor.x + bounds.minX, y: anchor.y + bounds.minY)
        let lab = label.offsetBy(dx: bounds.minX, dy: bounds.minY)
        let right = r.minX >= k.maxX
        let left = r.maxX <= k.minX
        let none = ProposedViewSize(width: 0, height: 0)
        for i in 1...4 { subviews[i].place(at: r.origin, proposal: none) }
        guard right || left else { return }
        let ex = right ? r.minX + 7 : r.maxX - 7
        let between = right ? lab.minX > p.x + 2 : lab.maxX < p.x - 2
        if between {
            let head = CGPoint(x: p.x, y: p.y - 9)
            let ey = min(max(lab.minY - 10, r.minY + 7), r.maxY - 7)
            guard ey < head.y - 6 else { return }
            let box = CGRect(x: min(head.x, ex), y: ey, width: abs(ex - head.x), height: head.y - ey)
            subviews[right ? 1 : 2].place(at: box.origin, proposal: ProposedViewSize(box.size))
            subviews[4].place(at: CGPoint(x: ex, y: ey), anchor: .center, proposal: ProposedViewSize(width: 7, height: 7))
        } else {
            let y = p.y - 4
            guard y > r.minY + 7, y < r.maxY - 7 else { return }
            let x0 = right ? p.x + 6 : ex
            let x1 = right ? ex : p.x - 6
            subviews[3].place(at: CGPoint(x: x0, y: y - 0.5), proposal: ProposedViewSize(width: max(0, x1 - x0), height: 1))
            subviews[4].place(at: CGPoint(x: ex, y: y), anchor: .center, proposal: ProposedViewSize(width: 7, height: 7))
        }
    }

    static func frame(size s: CGSize, keepClear k: CGRect, area: CGRect, gap: CGFloat = 14) -> CGRect {
        let clampY = { (y: CGFloat) in min(max(area.minY, y), area.maxY - s.height) }
        // Beside the pin, its top a little above the pin so the slip reads as hung from it.
        let y = clampY(k.minY - 30)
        if k.maxX + gap + s.width <= area.maxX { return CGRect(x: k.maxX + gap, y: y, width: s.width, height: s.height) }
        if k.minX - gap - s.width >= area.minX { return CGRect(x: k.minX - gap - s.width, y: y, width: s.width, height: s.height) }
        let x = min(max(area.minX, k.midX - s.width / 2), area.maxX - s.width)
        let above = k.minY - gap - s.height
        let yy = above >= area.minY ? above : clampY(k.maxY + gap)
        return CGRect(x: x, y: yy, width: s.width, height: s.height)
    }
}

/// The paper slip pinned beside a peak: a small poster (opens the big poster), the name in the
/// poster face, flag and country, height and trail, set-off and season, the task and Begin.
struct AtlasSlip: View {
    var id: String
    var close: () -> Void
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.posterNamespace) private var posterNS
    @State private var thumbHover = false

    static let width: CGFloat = 292
    static let thumb = CGSize(width: 268, height: 128)

    var body: some View {
        @Bindable var model = model
        if let m = model.mountain(id) {
            let f = PeakFacts(mountain: m, look: model.look)
            let fits = m.minutes == model.plan.minutes
            VStack(alignment: .leading, spacing: 0) {
                thumbnail(m)
                HStack(alignment: .firstTextBaseline, spacing: 8) {
                    Text(m.name)
                        .font(Typo.poster(25))
                        .tracking(Typo.posterTracking(25))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .minimumScaleFactor(0.6)
                    Spacer(minLength: 0)
                    Text("\(m.minutes) min")
                        .font(Typo.body(12, .semibold))
                        .monospacedDigit()
                        .foregroundStyle(fits ? Palette.accentInk : Palette.muted)
                        .fixedSize()
                }
                .padding(.top, 10)
                HStack(spacing: 6) {
                    FlagView(code: m.countryCode, height: 10)
                    Text("\(m.country) · \(f.summit)")
                        .font(Typo.body(12))
                        .foregroundStyle(Palette.muted)
                        .lineLimit(1)
                }
                .padding(.top, 3)
                Text("\(m.trail.name) · set off \(f.setOff), top \(f.topMarked)")
                    .font(Typo.body(12))
                    .monospacedDigit()
                    .foregroundStyle(Palette.muted)
                    .lineLimit(1)
                    .minimumScaleFactor(0.85)
                    .padding(.top, 2)
                perforation.padding(.vertical, 10)
                VStack(alignment: .leading, spacing: 2) {
                    Text("Set off").kickerStyle(Palette.muted, size: 9.5).padding(.leading, 6)
                    LookControls(mountain: m, look: $model.look, only: .setOff, printed: true)
                    if SeasonRule.applies(to: m) {
                        Text("Season").kickerStyle(Palette.muted, size: 9.5).padding(.leading, 6).padding(.top, 6)
                        LookControls(mountain: m, look: $model.look, only: .season, printed: true)
                    }
                }
                .padding(.leading, -6)
                if fits {
                    TextField("", text: $model.task, prompt: Text("Today I'm working on…").foregroundStyle(Palette.muted))
                        .textFieldStyle(.plain)
                        .font(Typo.body(13, .medium))
                        .foregroundStyle(Palette.ink)
                        .padding(.vertical, 6)
                        .overlay(alignment: .bottom) { Rectangle().fill(Palette.ink2.opacity(0.35)).frame(height: 1) }
                        .padding(.top, 8)
                        .accessibilityLabel("Task")
                    Button("Begin the climb") {
                        model.selectPeak(m.id)
                        model.openPermitForPlan()
                    }
                    .buttonStyle(FilledButtonStyle(fill: Palette.ink2, height: 34, font: Typo.body(13, .semibold)))
                    .keyboardShortcut(.defaultAction)
                    .padding(.top, 10)
                } else {
                    Text("A \(m.minutes)-minute climb; your time is \(model.plan.minutes) min.")
                        .font(Typo.body(12))
                        .foregroundStyle(Palette.muted)
                        .padding(.top, 8)
                    Button("Choose \(m.minutes) min") {
                        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) {
                            model.selectDuration(m.minutes)
                            model.selectPeak(m.id)
                            model.atlasFocus = nil
                        }
                    }
                    .buttonStyle(OutlineButtonStyle(height: 34))
                    .padding(.top, 8)
                }
            }
            .padding(12)
            .frame(width: Self.width, alignment: .leading)
            .background {
                ZStack {
                    // Offset paper shadow, no blur.
                    RoundedRectangle(cornerRadius: 4, style: .continuous)
                        .fill(Palette.ink2.opacity(0.16))
                        .offset(x: 3, y: 4)
                    RoundedRectangle(cornerRadius: 4, style: .continuous)
                        .fill(Palette.paper)
                    RoundedRectangle(cornerRadius: 4, style: .continuous)
                        .strokeBorder(Palette.rule, lineWidth: 1)
                }
            }
            .overlay(alignment: .topTrailing) {
                Button(action: close) {
                    Image(systemName: "xmark")
                        .font(.system(size: 10, weight: .bold))
                        .foregroundStyle(Palette.ink2)
                        .frame(width: 22, height: 22)
                        .background(RoundedRectangle(cornerRadius: 11, style: .circular).fill(Palette.paper.opacity(0.92)))
                        .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .padding(18)
                .help("Close (Esc)")
                .accessibilityLabel("Close the slip")
            }
            .accessibilityElement(children: .contain)
            .accessibilityLabel("\(m.name), \(m.minutes)-minute climb")
        }
    }

    private func thumbnail(_ m: Mountain) -> some View {
        ZStack {
            if model.poster != m.id {
                Button {
                    withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.42))) { model.poster = m.id }
                } label: {
                    ScaledScene(renderSize: Self.thumb, scene: SceneHost(mountain: m, progress: 0, look: model.look))
                        .clipShape(RoundedRectangle(cornerRadius: 2, style: .continuous))
                        .overlay(alignment: .bottomTrailing) {
                            Label("Poster", systemImage: "arrow.up.left.and.arrow.down.right")
                                .font(Typo.body(11, .semibold))
                                .foregroundStyle(.white)
                                .padding(.horizontal, 8)
                                .frame(height: 22)
                                .background(RoundedRectangle(cornerRadius: 11, style: .circular).fill(Palette.glass))
                                .padding(6)
                                .opacity(thumbHover ? 1 : 0)
                        }
                }
                .buttonStyle(PressableStyle())
                .onHover { h in withAnimation(Motion.quick) { thumbHover = h } }
                .help("Open the poster")
                .accessibilityLabel("Open the poster of \(m.name)")
                .posterMatch(m.id, in: posterNS)
            }
        }
        .frame(width: Self.thumb.width, height: Self.thumb.height)
    }

    /// A printed perforation, like the tear line of a tag.
    private var perforation: some View {
        Canvas { ctx, sz in
            var p = Path()
            p.move(to: CGPoint(x: 0, y: sz.height / 2))
            p.addLine(to: CGPoint(x: sz.width, y: sz.height / 2))
            ctx.stroke(p, with: .color(Palette.ink2.opacity(0.3)), style: StrokeStyle(lineWidth: 1, dash: [3, 3]))
        }
        .frame(height: 2)
    }
}

/// The time choice as one quiet printed scale bar along the map's foot, with the legend.
struct AtlasScaleBar: View {
    var minutes: Int
    var choose: (Int) -> Void
    @Namespace private var ns

    var body: some View {
        HStack(alignment: .center, spacing: 18) {
            Text("Minutes of focus").kickerStyle(Palette.mutedOnSand, size: 10.5).fixedSize()
            VStack(alignment: .leading, spacing: 4) {
                HStack(spacing: 0) {
                    ForEach(Array(Durations.all.enumerated()), id: \.element) { i, d in
                        Button { choose(d) } label: {
                            ZStack {
                                Rectangle().fill(i % 2 == 0 ? Palette.ink2 : Palette.panel)
                                if d == minutes {
                                    Rectangle().fill(Palette.accent).matchedGeometryEffect(id: "seg", in: ns)
                                }
                            }
                            .frame(height: 8)
                            .contentShape(Rectangle().inset(by: -8))
                        }
                        .buttonStyle(PressableStyle())
                        .accessibilityLabel("\(d) minutes")
                        .accessibilityAddTraits(d == minutes ? .isSelected : [])
                    }
                }
                .overlay(Rectangle().strokeBorder(Palette.ink2, lineWidth: 1.2))
                HStack(spacing: 0) {
                    ForEach(Durations.all, id: \.self) { d in
                        Button { choose(d) } label: {
                            Text("\(d)")
                                .font(Typo.body(12, d == minutes ? .bold : .regular))
                                .monospacedDigit()
                                .foregroundStyle(Palette.ink2)
                                .frame(maxWidth: .infinity, alignment: .leading)
                                .contentShape(Rectangle())
                        }
                        .buttonStyle(PressableStyle())
                        .accessibilityHidden(true)
                    }
                }
            }
            .frame(width: 300)
            .padding(.top, 6)
            Spacer(minLength: 12)
            HStack(spacing: 16) {
                legend(pin: Palette.accent, "Chosen climb")
                legend(pin: Palette.ink2, "Fits your time")
                legend(pin: nil, "Other lengths")
            }
            .fixedSize()
        }
        .frame(height: 40)
    }

    private func legend(pin: Color?, _ text: String) -> some View {
        HStack(spacing: 5) {
            Canvas { ctx, sz in
                let c = CGPoint(x: sz.width / 2, y: sz.height / 2 + 1)
                if let pin {
                    AtlasPin.draw(in: ctx, at: c, size: 6, fill: pin, opacity: 1)
                } else {
                    ctx.fill(Path(ellipseIn: CGRect(x: c.x - 2.4, y: c.y - 2.4, width: 4.8, height: 4.8)),
                             with: .color(Palette.mutedOnSand.opacity(0.62)))
                }
            }
            .frame(width: 14, height: 16)
            Text(text).font(Typo.body(11.5)).foregroundStyle(Palette.mutedOnSand).fixedSize()
        }
    }
}
