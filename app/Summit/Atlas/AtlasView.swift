import SummitCore
import SwiftUI

/// Atlas: the map first. Every peak sits on a dot-matrix world with its label
/// inside the map (leader lines keep labels apart); the chosen time's peaks are
/// drawn larger. A time scale chooses the length; clicking a peak zooms to it
/// and the route panel shows its details while the map stays in view.
struct AtlasView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var world: [(Double, Double)] = []
    @State private var zoom: CGFloat = 1
    @State private var focus = CGPoint(x: 0, y: 0) // lon, lat
    @State private var emphasis: Double = 0
    @State private var emphasisTarget: Int = 0
    @State private var fromMinutes: Int = 45
    @State private var hovered: String?

    var body: some View {
        VStack(spacing: 0) {
            Color.clear.frame(height: TopBar.height)
            GeometryReader { geo in
                let rect = mapRect(in: geo.size)
                ZStack(alignment: .topTrailing) {
                    AtlasCanvas(
                        world: world, peaks: model.entries, minutes: model.plan.minutes, fromMinutes: fromMinutes,
                        selected: model.plan.peakID, focused: model.atlasFocus, hovered: hovered,
                        mapRect: rect, zoom: zoom, focusLon: focus.x, focusLat: focus.y,
                        emphasis: emphasis, emphasisTarget: emphasisTarget
                    )
                    .contentShape(Rectangle())
                    .onTapGesture { loc in tap(at: loc, rect: rect) }
                    .onContinuousHover { phase in
                        switch phase {
                        case .active(let loc): hovered = hit(loc, rect: rect)
                        case .ended: hovered = nil
                        }
                    }
                    if zoom > 1.01 {
                        Button {
                            zoomOut()
                        } label: {
                            Label("Whole world", systemImage: "globe.europe.africa")
                                .font(Typo.body(12.5, .semibold))
                        }
                        .buttonStyle(OutlineButtonStyle(height: 30))
                        .background(RoundedRectangle(cornerRadius: 10).fill(Palette.panel))
                        .padding(.top, rect.minY + 10)
                        .padding(.trailing, geo.size.width - rect.maxX + 10)
                        .transition(.opacity.combined(with: .scale(scale: 0.9)))
                    }
                }
            }
            HStack(alignment: .top, spacing: 28) {
                TimeScale(minutes: model.plan.minutes) { m in
                    withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.selectDuration(m) }
                }
                .frame(width: 360)
                .padding(.top, 14)
                Spacer(minLength: 0)
                RoutePanel(zoomOut: zoomOut)
            }
            .padding(.horizontal, 32)
            .padding(.bottom, 24)
            .padding(.top, 8)
        }
        .background(Palette.sand)
        .onAppear {
            if world.isEmpty { world = WorldDots.load(from: model.library?.directory)?.cells() ?? [] }
            fromMinutes = model.plan.minutes
            if let f = model.atlasFocus, let e = model.entry(f) {
                zoom = 2.4
                focus = CGPoint(x: e.lon, y: e.lat)
            }
        }
        .onChange(of: model.plan.minutes) { old, _ in
            fromMinutes = old
            emphasis = Double(emphasisTarget)
            emphasisTarget += 1
            withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.45))) { emphasis = Double(emphasisTarget) }
            if model.atlasFocus == nil, zoom > 1 { zoomOut() }
        }
        .animation(Motion.quick, value: zoom > 1.01)
    }

    /// The equirectangular map, fitted to the space and centred.
    private func mapRect(in size: CGSize) -> CGRect {
        let latSpan = WorldDots.latTop - WorldDots.latBottom
        let aspect = 360 / latSpan
        let avail = CGRect(x: 32, y: 4, width: size.width - 64, height: size.height - 8)
        var w = avail.width, h = w / aspect
        if h > avail.height { h = avail.height; w = h * aspect }
        return CGRect(x: avail.midX - w / 2, y: avail.minY + (avail.height - h) / 2, width: w, height: h)
    }

    private func tap(at loc: CGPoint, rect: CGRect) {
        if let id = hit(loc, rect: rect) {
            focusOn(id)
        } else if zoom > 1.01 {
            zoomOut()
        }
    }

    private func hit(_ loc: CGPoint, rect: CGRect) -> String? {
        let proj = AtlasProjection(rect: rect, zoom: zoom, focusLon: focus.x, focusLat: focus.y)
        var best: (String, CGFloat)?
        for e in model.entries {
            let p = proj.point(lon: e.lon, lat: e.lat)
            let d = hypot(p.x - loc.x, p.y - loc.y)
            if d < 14, d < (best?.1 ?? .infinity) { best = (e.id, d) }
        }
        if let best { return best.0 }
        // Labels are hit targets too.
        let layout = AtlasCanvas.layout(peaks: model.entries, minutes: model.plan.minutes, selected: model.plan.peakID,
                                        focused: model.atlasFocus, proj: proj, emphasisT: 1, fromMinutes: model.plan.minutes)
        return layout.labels.first { $0.value.rect.insetBy(dx: -3, dy: -3).contains(loc) }?.key
    }

    private func focusOn(_ id: String) {
        guard let e = model.entry(id) else { return }
        model.selectPeak(id)
        withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.55))) {
            model.atlasFocus = id
            zoom = 2.4
            focus = CGPoint(x: e.lon, y: e.lat)
        }
    }

    private func zoomOut() {
        withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.5))) {
            model.atlasFocus = nil
            zoom = 1
            focus = .zero
        }
    }
}

/// Lon/lat to view points, with zoom about a focus (clamped so the map always fills its frame).
struct AtlasProjection {
    var rect: CGRect
    var zoom: CGFloat
    var focusLon: Double
    var focusLat: Double

    private var base: (CGFloat, CGFloat) {
        let latSpan = WorldDots.latTop - WorldDots.latBottom
        return (rect.width / 360, rect.height / CGFloat(latSpan))
    }

    func unzoomed(lon: Double, lat: Double) -> CGPoint {
        let (sx, sy) = base
        return CGPoint(x: rect.minX + CGFloat(lon + 180) * sx, y: rect.minY + CGFloat(WorldDots.latTop - lat) * sy)
    }

    /// The point of the focus after clamping, so the zoomed map never shows past its edges.
    private var center: CGPoint {
        let f = unzoomed(lon: focusLon, lat: focusLat)
        guard zoom > 1 else { return CGPoint(x: rect.midX, y: rect.midY) }
        let halfW = rect.width / 2 / zoom, halfH = rect.height / 2 / zoom
        return CGPoint(x: min(max(f.x, rect.minX + halfW), rect.maxX - halfW),
                       y: min(max(f.y, rect.minY + halfH), rect.maxY - halfH))
    }

    func point(lon: Double, lat: Double) -> CGPoint {
        let p = unzoomed(lon: lon, lat: lat)
        let c = zoom > 1 ? center : CGPoint(x: rect.midX, y: rect.midY)
        // Interpolate the centre as zoom grows from 1, so zooming in is smooth.
        let t = min(1, max(0, (zoom - 1) / 1.4))
        let cx = rect.midX + (c.x - rect.midX) * t
        let cy = rect.midY + (c.y - rect.midY) * t
        return CGPoint(x: rect.midX + (p.x - cx) * zoom, y: rect.midY + (p.y - cy) * zoom)
    }
}

/// The map itself, redrawn every animation frame (zoom, focus and time emphasis are animatable).
struct AtlasCanvas: View, Animatable {
    var world: [(Double, Double)]
    var peaks: [CatalogEntry]
    var minutes: Int
    var fromMinutes: Int
    var selected: String
    var focused: String?
    var hovered: String?
    var mapRect: CGRect
    var zoom: CGFloat
    var focusLon: Double
    var focusLat: Double
    var emphasis: Double
    var emphasisTarget: Int

    var animatableData: AnimatablePair<AnimatablePair<CGFloat, Double>, AnimatablePair<Double, Double>> {
        get { AnimatablePair(AnimatablePair(zoom, focusLon), AnimatablePair(focusLat, emphasis)) }
        set {
            zoom = newValue.first.first
            focusLon = newValue.first.second
            focusLat = newValue.second.first
            emphasis = newValue.second.second
        }
    }

    struct Layout {
        var peaks: [MapPeak]
        var labels: [String: LabelPlacement]
    }

    /// Marker size for a peak: chosen > fits the time > other.
    static func markerSize(_ e: CatalogEntry, minutes: Int, selected: String, focused: String?) -> CGFloat {
        if e.id == selected && e.minutes == minutes { return 9 }
        if e.id == focused { return 8 }
        return e.minutes == minutes ? 6.5 : 3.6
    }

    static func layout(peaks: [CatalogEntry], minutes: Int, selected: String, focused: String?, proj: AtlasProjection,
                       emphasisT: Double, fromMinutes: Int) -> Layout {
        var list: [MapPeak] = []
        let bounds = proj.rect
        for e in peaks {
            let p = proj.point(lon: e.lon, lat: e.lat)
            guard bounds.insetBy(dx: 2, dy: 2).contains(p) else { continue }
            let to = markerSize(e, minutes: minutes, selected: selected, focused: focused)
            let from = markerSize(e, minutes: fromMinutes, selected: selected, focused: focused)
            let size = from + (to - from) * CGFloat(emphasisT)
            let fits = e.minutes == minutes
            let isSel = e.id == selected && fits
            let isFocus = e.id == focused
            let name = PeakFacts.shortName(e.name)
            let label = (isSel || isFocus) ? "\(name) · \(SummitFormat.elevation(e.elevation)) m" : name
            let priority = isFocus ? 0 : (isSel ? 1 : (fits ? 2 : 3))
            let font: CGFloat = (isSel || isFocus) ? 13 : (fits ? 12 : 10)
            list.append(MapPeak(id: e.id, point: p, label: label, marker: size, fontSize: font,
                                bold: fits || isFocus, priority: priority))
        }
        // Keep labels clear of the "Whole world" button while zoomed.
        let button = CGRect(x: bounds.maxX - 150, y: bounds.minY, width: 150, height: 52)
        return Layout(peaks: list, labels: AtlasLabelLayout.place(list, in: bounds, avoiding: proj.zoom > 1.01 ? [button] : []))
    }

    var body: some View {
        Canvas(rendersAsynchronously: false) { ctx, _ in
            let proj = AtlasProjection(rect: mapRect, zoom: zoom, focusLon: focusLon, focusLat: focusLat)
            let t = min(1, max(0, 1 - (Double(emphasisTarget) - emphasis)))
            ctx.clip(to: Path(roundedRect: mapRect.insetBy(dx: -2, dy: -2), cornerRadius: 6))

            // Graticule every 30 degrees.
            var grat = Path()
            for lon in stride(from: -150.0, through: 150, by: 30) {
                grat.move(to: proj.point(lon: lon, lat: WorldDots.latTop))
                grat.addLine(to: proj.point(lon: lon, lat: WorldDots.latBottom))
            }
            for lat in stride(from: -60.0, through: 60, by: 30) {
                grat.move(to: proj.point(lon: -180, lat: lat))
                grat.addLine(to: proj.point(lon: 180, lat: lat))
            }
            ctx.stroke(grat, with: .color(Palette.graticule), lineWidth: 1)

            // Land dots.
            let a = proj.point(lon: 0, lat: 0), b = proj.point(lon: 2, lat: 0)
            let cell = max(1.2, (b.x - a.x) * (zoom > 1.5 ? 0.62 : 0.72))
            var land = Path()
            for (lon, lat) in world {
                let p = proj.point(lon: lon, lat: lat)
                guard mapRect.insetBy(dx: -cell, dy: -cell).contains(p) else { continue }
                land.addRect(CGRect(x: p.x - cell / 2, y: p.y - cell / 2, width: cell, height: cell))
            }
            ctx.fill(land, with: .color(Palette.land))

            let lay = Self.layout(peaks: peaks, minutes: minutes, selected: selected, focused: focused, proj: proj,
                                  emphasisT: t, fromMinutes: fromMinutes)
            let byID = Dictionary(uniqueKeysWithValues: peaks.map { ($0.id, $0) })

            // Leader lines under everything else.
            for p in lay.peaks {
                guard let l = lay.labels[p.id], l.leader else { continue }
                var line = Path()
                line.move(to: CGPoint(x: p.point.x, y: p.point.y - p.marker * 0.2))
                line.addLine(to: l.anchor)
                ctx.stroke(line, with: .color(Palette.ink2.opacity(0.6)), lineWidth: 0.9)
            }

            // Markers: others first, the chosen one on top.
            for p in lay.peaks.sorted(by: { $0.priority > $1.priority }) {
                guard let e = byID[p.id] else { continue }
                let fits = e.minutes == minutes
                let isSel = e.id == selected && fits
                let s = p.marker
                var tri = Path()
                tri.move(to: CGPoint(x: p.point.x - s, y: p.point.y + s * 0.7))
                tri.addLine(to: CGPoint(x: p.point.x, y: p.point.y - s))
                tri.addLine(to: CGPoint(x: p.point.x + s, y: p.point.y + s * 0.7))
                tri.closeSubpath()
                if isSel || e.id == focused {
                    ctx.fill(tri, with: .color(Palette.accent))
                } else if fits {
                    ctx.fill(tri, with: .color(Palette.ink2))
                } else {
                    ctx.fill(tri, with: .color(Palette.panel))
                    ctx.stroke(tri, with: .color(Palette.ink2.opacity(0.75)), lineWidth: 0.9)
                }
            }

            // Labels.
            for p in lay.peaks {
                guard let l = lay.labels[p.id], let e = byID[p.id] else { continue }
                let fits = e.minutes == minutes
                let strong = (e.id == selected && fits) || e.id == focused || e.id == hovered
                let color = strong ? Palette.ink : (fits ? Palette.ink2 : Palette.muted)
                if strong {
                    ctx.fill(Path(roundedRect: l.rect.insetBy(dx: -4, dy: -1), cornerRadius: 4), with: .color(Palette.panel.opacity(0.92)))
                }
                let text = Text(p.label)
                    .font(Typo.body(p.fontSize, p.bold ? .semibold : .medium))
                    .foregroundStyle(color)
                ctx.draw(text, at: CGPoint(x: l.rect.minX + 2, y: l.rect.midY), anchor: .leading)
            }
        }
    }
}

/// The time scale: six segments like a map's scale bar; the chosen one is accent.
struct TimeScale: View {
    var minutes: Int
    var choose: (Int) -> Void
    @Namespace private var ns

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Time scale · minutes of focus").kickerStyle(size: 10.5)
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
            HStack(spacing: 16) {
                legend(fill: Palette.accent, stroke: nil, size: 6, "Chosen climb")
                legend(fill: Palette.ink2, stroke: nil, size: 5, "Fits your time")
                legend(fill: Palette.panel, stroke: Palette.ink2, size: 4, "Other peaks")
            }
            .padding(.top, 6)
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
            Text(text).font(Typo.body(11.5)).foregroundStyle(Palette.muted)
        }
    }
}

/// The route panel: the chosen (or inspected) peak with its scene and facts.
struct RoutePanel: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var zoomOut: () -> Void

    var body: some View {
        @Bindable var model = model
        let id = model.atlasFocus ?? model.plan.peakID
        let m = model.mountain(id)
        HStack(alignment: .top, spacing: 18) {
            ZStack {
                if let m {
                    SceneHost(mountain: m, progress: 0.97)
                        .id(m.id)
                        .transition(.opacity)
                }
            }
            .frame(width: 236, height: 176)
            .clipShape(RoundedRectangle(cornerRadius: 10, style: .continuous))

            if let m {
                let f = PeakFacts(mountain: m)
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
    }
}
