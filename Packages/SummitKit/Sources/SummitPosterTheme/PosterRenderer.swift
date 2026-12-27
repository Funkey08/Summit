import CoreGraphics
import Foundation
import SummitCore
import SummitScene

/// Draws a ``SceneModel`` in the Poster (Colour Block) style with CoreGraphics:
/// flat inks, crisp edges, no blur. Works in any y-down CGContext (SwiftUI's
/// `GraphicsContext.withCGContext`, or a flipped bitmap via ``image(pixelSize:time:)``).
public final class PosterRenderer {
    public let scene: SceneModel
    public let assets: AssetLibrary
    public let palette: PosterPalette
    /// Draw the trail, camps, summit flag and hiker.
    public var showsTrail: Bool
    private var baseCache: [String: CGPath] = [:]
    private var artCache: [ArtInk: RGB] = [:]
    /// Extra darkening of the nearest grounds while the fore layer draws (night value separation).
    var foreShade = 0.0

    /// Static layers that can be cached between animation frames.
    public enum Layer: String, CaseIterable, Sendable {
        case sky, far, ridges, mid, water, fore
    }

    public init(scene: SceneModel, assets: AssetLibrary, showsTrail: Bool = true) {
        self.scene = scene
        self.assets = assets
        self.showsTrail = showsTrail
        palette = PosterPalette(sky: scene.sky, extra: assets.mapping)
    }

    let W = 1600.0
    let H = 900.0

    // MARK: entry points

    /// The frame -> rect transform (fills `rect` with the scene's viewport, centred).
    public func frameTransform(for rect: CGRect) -> CGAffineTransform {
        let vb = scene.viewport
        let s = max(rect.width / vb.width, rect.height / vb.height)
        let ox = rect.minX + (rect.width - vb.width * s) / 2
        let oy = rect.minY + (rect.height - vb.height * s) / 2
        return CGAffineTransform(translationX: ox, y: oy).scaledBy(x: s, y: s).translatedBy(x: -vb.minX, y: -vb.minY)
    }

    /// Draws the whole scene at animation time `t` (seconds; 0 = a still frame) into a y-down context.
    public func draw(in cg: CGContext, rect: CGRect, time t: Double, cache: PosterLayerCache? = nil) {
        let ft = frameTransform(for: rect)
        let unit = Double(scene.viewport.width / rect.width)   // frame units per point
        func layer(_ l: Layer) {
            if let cache, let img = cache.image(for: l, renderer: self, rect: rect, context: cg) {
                cg.saveGState()
                cg.translateBy(x: 0, y: rect.minY + rect.maxY)
                cg.scaleBy(x: 1, y: -1)
                cg.interpolationQuality = .none
                cg.draw(img, in: rect)
                cg.restoreGState()
            } else {
                cg.saveGState()
                cg.concatenate(ft)
                drawStatic(l, cg, unit: unit)
                cg.restoreGState()
            }
        }
        func dynamic(_ body: () -> Void) {
            cg.saveGState()
            cg.concatenate(ft)
            body()
            cg.restoreGState()
        }
        cg.saveGState()
        cg.clip(to: rect)
        layer(.sky)
        dynamic { drawStars(cg, t, unit: unit) }
        layer(.far)
        dynamic { for c in scene.backClouds { drawCloud(cg, c, t) } }
        layer(.ridges)
        dynamic {
            drawPlume(cg, t, unit: unit)
            for c in scene.frontClouds { drawCloud(cg, c, t) }
        }
        layer(.mid)
        if scene.water != nil {
            layer(.water)
            dynamic { drawWaterMotion(cg, t) }
        }
        dynamic {
            drawTrains(cg, t)
            drawKites(cg, t, unit: unit)
            drawHeadlamps(cg, t, unit: unit)
            if showsTrail { drawTrail(cg, unit: unit, t: t) }
        }
        layer(.fore)
        dynamic {
            drawFlags(cg, t, unit: unit)
            drawBirds(cg, t)
            drawGrass(cg, t)
        }
        cg.restoreGState()
    }

    /// Renders one static layer (frame coordinates already set up).
    public func drawStatic(_ l: Layer, _ cg: CGContext, unit: Double) {
        switch l {
        case .sky: drawSky(cg)
        case .far: for r in scene.ridges where r.role == .far { drawRidge(cg, r) }
        case .ridges: for r in scene.ridges where r.role != .far { drawRidge(cg, r) }
        case .mid: for item in scene.mid { drawItem(cg, item, unit: unit) }
        case .water: drawWaterStatic(cg)
        case .fore:
            // the nearest ground is a shade deeper, so the bands step forward like a poster
            // at night and in the blue hour the nearest grounds fall a little deeper still (near darker, far hazier)
            foreShade = 0.08 * max(0, min(1, (palette.night - 0.3) / 0.5))
            defer { foreShade = 0 }
            for item in scene.fore {
                if case .ground(let g) = item.kind, g.ink == nil { drawItem(cg, item, unit: unit, filter: { $0.darken(0.16) }) } else { drawItem(cg, item, unit: unit) }
            }
        }
    }

    /// A still image of the scene (sRGB, premultiplied), `pixelSize` in pixels.
    public func image(pixelSize: CGSize, time t: Double = 0) -> CGImage? {
        let w = max(1, Int(pixelSize.width)), h = max(1, Int(pixelSize.height))
        guard let cs = CGColorSpace(name: CGColorSpace.sRGB),
              let cg = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: cs,
                                 bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        cg.translateBy(x: 0, y: CGFloat(h))
        cg.scaleBy(x: 1, y: -1)
        cg.setShouldAntialias(true)
        draw(in: cg, rect: CGRect(x: 0, y: 0, width: w, height: h), time: t)
        return cg.makeImage()
    }

    // MARK: helpers

    func fill(_ cg: CGContext, _ pts: [CGPoint], _ c: RGB) {
        guard pts.count > 2 else { return }
        cg.setFillColor(c.cgColor)
        cg.beginPath()
        cg.addLines(between: pts)
        cg.closePath()
        cg.fillPath()
    }

    func silhouette(_ pts: [CGPoint]) -> CGPath {
        let p = CGMutablePath()
        p.move(to: CGPoint(x: -6, y: H + 6))
        if let f = pts.first { p.addLine(to: CGPoint(x: -6, y: f.y)) }
        for q in pts { p.addLine(to: q) }   // (addLines(between:) would start a new subpath)
        if let l = pts.last { p.addLine(to: CGPoint(x: W + 6, y: l.y)) }
        p.addLine(to: CGPoint(x: W + 6, y: H + 6))
        p.closeSubpath()
        return p
    }

    func polyPath(_ polys: [[CGPoint]]) -> CGPath {
        let p = CGMutablePath()
        for pts in polys where pts.count > 2 { p.addLines(between: pts); p.closeSubpath() }
        return p
    }

    // MARK: sky

    /// The sky as a stepped gradient: many narrow bands (finer toward the horizon) through the four sky
    /// inks, mixed in OKLab. Crisp steps like a screen print, but small enough that no single step
    /// reads as a hard colour edge (polar skies, blue hour).
    lazy var skyBands: [(y: Double, color: RGB)] = {
        let s = (0..<4).map { palette.ink("sky\($0)") }
        let hz = scene.horizonY
        let top = hz - 470
        // where each ink sits on the way from the band's top (0) to the horizon (1), as the board's 7 cuts
        let keys: [(Double, RGB)] = [(0.0, s[0]), (0.3, s[0]), (0.59, s[1]), (0.815, s[2]), (0.95, s[3])]
        func at(_ u: Double) -> RGB {
            if u <= keys[0].0 { return keys[0].1 }
            for k in 1..<keys.count where u <= keys[k].0 {
                let (u0, c0) = keys[k - 1], (u1, c1) = keys[k]
                return c0.mixLab(c1, (u - u0) / max(1e-6, u1 - u0))
            }
            return keys[keys.count - 1].1
        }
        let cuts = [0, 0.26, 0.37, 0.46, 0.54, 0.61, 0.675, 0.735, 0.79, 0.84, 0.885, 0.925, 0.96]
        return cuts.enumerated().map { i, u in
            let next = i + 1 < cuts.count ? cuts[i + 1] : 1.0
            let mid = i == 0 ? 0.13 : (u + next) / 2
            return (y: i == 0 ? -10 : top + (hz - top) * u, color: at(mid))
        }
    }()

    func skyBand(at y: Double) -> RGB {
        var c = skyBands[0].color
        for b in skyBands where y >= b.y { c = b.color }
        return c
    }

    func drawSky(_ cg: CGContext) {
        for b in skyBands {
            cg.setFillColor(b.color.cgColor)
            cg.fill(CGRect(x: -10, y: b.y, width: W + 20, height: H + 20 - b.y))
        }
        let night = palette.night
        if let sun = scene.sun, night < 0.9 {
            let c = sun.center, r = sun.radius
            if sun.low {
                cg.setFillColor(palette.ink("sky3").mix(palette.ink("sun"), 0.45).cgColor)
                cg.fillEllipse(in: CGRect(x: c.x - r * 1.65, y: c.y - r * 1.65, width: r * 3.3, height: r * 3.3))
            }
            cg.setFillColor(palette.ink("sun").cgColor)
            cg.fillEllipse(in: CGRect(x: c.x - r, y: c.y - r, width: r * 2, height: r * 2))
        }
        if let moon = scene.moon, night > 0.05 || scene.sun == nil {
            let c = moon.center
            let bg = skyBand(at: Double(c.y))
            cg.setFillColor(bg.mix(palette.ink("moon"), max(0.35, min(1, night * 1.2))).cgColor)
            cg.fillEllipse(in: CGRect(x: c.x - 26, y: c.y - 26, width: 52, height: 52))
            cg.setFillColor(bg.cgColor)
            cg.fillEllipse(in: CGRect(x: c.x + 11 - 23, y: c.y - 7 - 23, width: 46, height: 46))
        }
    }

    func drawStars(_ cg: CGContext, _ t: Double, unit: Double) {
        let n = palette.night
        guard n > 0.03 else { return }
        let col = palette.ink("star")
        for s in scene.stars {
            let tw = sin(t * 1.3 + s.phase) > 0.5 ? 1 : 0.55
            let a = n * s.brightness * (t == 0 ? 1 : tw)
            cg.setFillColor(col.alpha(a).cgColor)
            let r = max(s.radius, 0.6 * unit)
            cg.fillEllipse(in: CGRect(x: Double(s.point.x) - r, y: Double(s.point.y) - r, width: r * 2, height: r * 2))
        }
    }

    // MARK: ridges

    func nearColor(_ r: RidgeLayer) -> RGB {
        // the board's near hills: rock shade mixed with the ground (a calm olive-grey band)
        if r.material == "hills" { return palette.ink("rock1").mix(palette.ink("ground2"), 0.55) }
        let mat = palette.material(r.material ?? "forest")
        if r.rocky { return palette.ink("rock0").darken(0.12).mixLab(mat, 0.35) }
        return mat.mixLab(palette.ink("rock1"), 0.25)
    }

    func ridgeColors(_ r: RidgeLayer) -> (base: RGB, face: RGB, facet: RGB) {
        switch r.role {
        case .far:
            let t = 0.22 + 0.2 * r.distanceTone
            let sky3 = palette.ink("sky3")
            return (sky3.mix(palette.ink("rock0"), t), sky3.mix(palette.ink("rock1"), t), sky3.mix(palette.ink("rock2"), t))
        case .hero:
            return (palette.ink("rock0"), palette.ink("rock1"), palette.ink("rock2"))
        case .near:
            let b = nearColor(r)
            return (b, r.rocky ? palette.ink("rock1").darken(0.12).mixLab(b, 0.3) : b.darken(0.14), b.darken(0.07))
        }
    }

    func drawRidge(_ cg: CGContext, _ r: RidgeLayer, filter: ((RGB) -> RGB)? = nil, rims: Bool = true) {
        let f = filter ?? { $0 }
        let sil = silhouette(r.points)
        var cols = ridgeColors(r)
        if let w = r.winter { cols = (winterize(cols.base, w), winterize(cols.face, w), winterize(cols.facet, w)) }
        cg.addPath(sil)
        cg.setFillColor(f(cols.base).cgColor)
        cg.fillPath()
        cg.saveGState()
        cg.addPath(sil)
        cg.clip()
        // a little block shading: faces are a step from the lit tone by their strength, facets a softer one
        let facetCol = cols.base.mixLab(cols.facet, max(0.25, min(1, r.shade + 0.2)))
        for p in r.facets { fill(cg, p, f(facetCol)) }
        for (i, p) in r.faces.enumerated() { fill(cg, p, f(cols.base.mixLab(cols.face, r.faceStrength(i)))) }
        func paintBand(_ b: RidgeBand) {
            var col = palette.material(b.material, haze: b.haze)
            // under the moon a distant mountain's own colour (red granite, rust, forest) quiets toward the
            // moonlit slate of the rock, so it keeps its family without turning wine-red or neon
            if r.role != .near, palette.night > 0.3 { col = col.mixLab(cols.base, 0.4 * min(1, (palette.night - 0.3) / 0.5)) }
            cg.saveGState()
            cg.addLines(between: b.polygon)
            cg.closePath()
            cg.clip()
            cg.setFillColor(f(col).cgColor)
            cg.fill(CGRect(x: -10, y: -10, width: W + 20, height: H + 20))
            for (i, p) in r.faces.enumerated() { fill(cg, p, f(col.darken(0.2 * r.faceStrength(i)))) }
            cg.restoreGState()
        }
        for b in r.bands where !b.overSnow && !b.over { paintBand(b) }
        if let forest = r.forest { drawForest(cg, forest, r, filter: f) }
        cg.restoreGState()
        // moonlit rims on the slopes that face the moon (night and the blue hour): they part one layer
        // from the next where values sit close together
        if rims, palette.night > 0.3 {
            let k = min(1, (palette.night - 0.3) / 0.4)
            let w = (r.role == .far ? 1.8 : r.role == .hero ? 2.6 : 3.0) * k
            let rim = cols.base.mixLab(palette.ink("rim"), r.role == .far ? 0.22 : 0.3)
            for p in rimPolygons(r.points, width: w) { fill(cg, p, f(rim)) }
        }
        if !r.snow.isEmpty {
            cg.saveGState()
            cg.addPath(sil)
            cg.clip()
            if !r.snowHoles.isEmpty {
                // rock islands showing through the snow field: an even-odd clip with the islands as holes
                let p = CGMutablePath()
                p.addRect(CGRect(x: -20, y: -20, width: W + 40, height: H + 40))
                for h in r.snowHoles where h.count > 2 { p.addLines(between: h); p.closeSubpath() }
                cg.addPath(p)
                cg.clip(using: .evenOdd)
            }
            let s0 = palette.ink("snow0"), s1 = palette.ink("snow1")
            let near = r.role == .near
            for sh in r.snow { fill(cg, sh, f(near ? s0.mix(s1, 0.15) : s0)) }
            for (i, p) in r.faces.enumerated() {
                cg.saveGState()
                cg.addPath(polyPath([p]))
                cg.clip()
                let shadeSnow = s0.mixLab(s1, min(1, 0.25 + r.faceStrength(i)))
                for sh in r.snow { fill(cg, sh, f(shadeSnow)) }
                cg.restoreGState()
            }
            cg.restoreGState()
        }
        // rock ribs standing out of the snow (`mountain.bands` with "over": "snow"), clipped to the layer
        if r.bands.contains(where: { $0.overSnow || $0.over }) {
            cg.saveGState()
            cg.addPath(sil)
            cg.clip()
            for b in r.bands where b.overSnow || b.over { paintBand(b) }
            cg.restoreGState()
        }
    }

    /// Forest rows over a layer: each a line of soft crowns along the contour, in the leaf's tones; the
    /// shaded faces darken the crowns they cross (a translucent step, so the rows stay readable).
    func drawForest(_ cg: CGContext, _ fo: RidgeForest, _ r: RidgeLayer, filter f: (RGB) -> RGB) {
        let tones = palette.tones(material: "foliage", tint: "leaf." + fo.leaf)
        let hazeCol = palette.ink("haze")
        let hz = fo.haze * (1 - 0.15 * palette.night)
        for (k, row) in fo.rows.enumerated() {
            let t = k < fo.tones.count ? fo.tones[k] : 0
            var c = t >= 0 ? tones[0].mixLab(tones[2], min(1, t)) : tones[0].mixLab(tones[1], min(1, -t))
            if hz > 0 { c = c.mix(hazeCol, hz) }
            fill(cg, row, f(c))
        }
        guard let first = fo.rows.first, !r.faces.isEmpty else { return }
        cg.saveGState()
        cg.addPath(polyPath([first]))
        cg.clip()
        for (i, p) in r.faces.enumerated() { fill(cg, p, f(tones[2].darken(0.25)).alpha(0.45 * r.faceStrength(i) + 0.1)) }
        cg.restoreGState()
    }

    /// Thin crescents along a ground or ridge line where it faces the light (the moon's side): full width on
    /// slopes turned toward it, none on flats and far sides, tapered at both ends of each run.
    func rimPolygons(_ pts: [CGPoint], width: Double) -> [[CGPoint]] {
        guard pts.count >= 2, width > 0.2 else { return [] }
        let L = scene.lightFromLeft ? (-0.85, -0.53) : (0.85, -0.53)
        // per-vertex width from the neighbouring segments' facing
        var w = [Double](repeating: 0, count: pts.count)
        var nrm = [(Double, Double)](repeating: (0, -1), count: pts.count)
        for k in 0..<(pts.count - 1) {
            let a = pts[k], b = pts[k + 1]
            let dx = Double(b.x - a.x), dy = Double(b.y - a.y)
            let len = hypot(dx, dy)
            guard len > 1e-6 else { continue }
            let nx = dy / len, ny = -dx / len            // outward (up) normal
            let facing = nx * L.0 + ny * L.1
            let s = max(0, min(1, (facing - 0.6) / 0.32))
            let ws = width * s * s * (3 - 2 * s)
            w[k] = max(w[k], ws)
            w[k + 1] = max(w[k + 1], ws)
            nrm[k] = (nx, ny)
            nrm[k + 1] = (nx, ny)
        }
        var out: [[CGPoint]] = []
        var run: [Int] = []
        func flush() {
            defer { run = [] }
            guard run.count >= 2 else { return }
            // arc length for the taper
            var acc: [Double] = [0]
            for j in 1..<run.count { acc.append(acc[j - 1] + hypot(Double(pts[run[j]].x - pts[run[j - 1]].x), Double(pts[run[j]].y - pts[run[j - 1]].y))) }
            let total = acc.last ?? 0
            guard total > 12 else { return }
            var inner: [CGPoint] = []
            for (j, i) in run.enumerated() {
                let taper = min(1, acc[j] / 22, (total - acc[j]) / 22)
                let ww = w[i] * max(0, taper)
                inner.append(CGPoint(x: Double(pts[i].x) - nrm[i].0 * ww, y: Double(pts[i].y) - nrm[i].1 * ww))
            }
            out.append(run.map { pts[$0] } + Array(inner.reversed()))
        }
        for i in 0..<pts.count {
            if w[i] > 0.15 { run.append(i) } else { flush() }
        }
        flush()
        return out
    }

    /// A ground colour under its winter cover: snow-dusted, frosted, or the straw of dry winter grass.
    func winterize(_ c: RGB, _ mode: String) -> RGB {
        switch mode {
        case "snow": return c.mixLab(palette.ink("snow0"), 0.72)
        case "frost": return c.mixLab(palette.ink("snow0"), 0.34)
        case "straw": return c.mixLab(palette.material("tussock"), 0.62)
        default: return c
        }
    }

    // MARK: landscape items

    func drawItem(_ cg: CGContext, _ item: DepthItem, unit: Double, filter: ((RGB) -> RGB)? = nil) {
        let f = filter ?? { $0 }
        switch item.kind {
        case .ground(let g):
            var c = g.ink.map { inkColor($0) } ?? palette.material(g.material, haze: g.haze)
            if let (k, a) = g.inkMix { c = c.mix(inkColor(k), a) }
            if g.ink != nil && g.haze > 0 { c = c.mix(palette.ink("haze"), g.haze * (1 - 0.15 * palette.night)) }
            if g.shade > 0 { c = c.darken(g.shade) }
            if let w = g.winter { c = winterize(c, w) }
            if g.water {
                // water lying on the land reflects the sky above it
                c = palette.ink("water").mixLab(palette.ink("sky1"), 0.32)
            }
            if foreShade > 0 { c = c.darken(foreShade) }
            fill(cg, g.polygon, f(c))
            if g.water && !g.streaks.isEmpty {
                let s = palette.ink("ripple").mix(palette.ink("sky3"), 0.3)
                for p in g.streaks { fill(cg, p, f(s.alpha(0.85))) }
            }
            if let lip = g.lip {
                let lit = c.lighten(0.06).mix(palette.ink("sun"), 0.16 * (1 - palette.night))
                fill(cg, lip, f(lit))
            }
            if g.rim, palette.night > 0.3, g.polygon.count > 4 {
                let k = min(1, (palette.night - 0.3) / 0.4)
                let line = Array(g.polygon.dropFirst().dropLast())
                let rim = c.mixLab(palette.ink("rim"), 0.26)
                for p in rimPolygons(line, width: 2.6 * k) { fill(cg, p, f(rim)) }
            }
        case .instance(let i):
            drawInstance(cg, i, unit: unit, filter: filter)
        case .patches(let ps):
            for p in ps {
                let parts = p.role.split(separator: ".").map(String.init)
                let idx = Int(parts.last ?? "0") ?? 0
                var c: RGB
                if parts.first == "mat", parts.count == 3 {
                    let m = palette.material(parts[1])
                    let shift = [0.07, -0.06, 0.12, -0.1][idx % 4]
                    c = shift > 0 ? m.lighten(shift).mix(palette.ink("sun"), 0.05 * (1 - palette.night)) : m.darken(-shift)
                } else {
                    c = palette.ink("field\(idx)")
                }
                if let w = p.winter { c = winterize(c, w) }
                if foreShade > 0 { c = c.darken(foreShade) }
                fill(cg, p.polygon, f(c))
            }
        case .flowers(let bed):
            drawFlowers(cg, bed, filter: f)
        case .tower(let tb):
            drawTower(cg, tb, filter: f)
        case .skyline(let layer):
            drawSkyline(cg, layer, filter: f)
        case .art(let group):
            drawArt(cg, group, filter: f)
        case .fence(let fe):
            let c = f(palette.material("fence"))
            cg.setFillColor(c.cgColor)
            for p in fe.posts { cg.fill(CGRect(x: Double(p.x) - 0.9, y: Double(p.y) - fe.height, width: 1.8, height: fe.height)) }
            cg.setStrokeColor(c.cgColor)
            cg.setLineWidth(1.4)
            for k in [0.8, 0.42] {
                cg.beginPath()
                cg.addLines(between: fe.posts.map { CGPoint(x: $0.x, y: $0.y - k * fe.height) })
                cg.strokePath()
            }
        case .track(let pts):
            cg.setStrokeColor(f(palette.material("rail")).cgColor)
            cg.setLineWidth(1.6)
            cg.beginPath()
            cg.addLines(between: pts)
            cg.strokePath()
        }
    }

    /// The colour a ground has at this hour (bank, plain, foreground crest), as drawItem paints it.
    func groundColor(_ g: GroundShape) -> RGB {
        var c = g.ink.map { inkColor($0) } ?? palette.material(g.material, haze: g.haze)
        if let (k, a) = g.inkMix { c = c.mix(inkColor(k), a) }
        if g.ink != nil && g.haze > 0 { c = c.mix(palette.ink("haze"), g.haze * (1 - 0.15 * palette.night)) }
        if g.shade > 0 { c = c.darken(g.shade) }
        if let w = g.winter { c = winterize(c, w) }
        return c
    }

    /// One art ink at this hour (see ``ArtInk``).
    func artColor(_ ink: ArtInk) -> RGB {
        if let c = artCache[ink] { return c }
        var c = artKey(ink.key)
        if let m = ink.mix, ink.amount > 0 { c = c.mixLab(artKey(m), ink.amount) }
        if ink.shift > 0 { c = c.lighten(ink.shift) } else if ink.shift < 0 { c = c.darken(-ink.shift) }
        artCache[ink] = c
        return c
    }

    func artKey(_ key: String) -> RGB {
        if key.hasPrefix("surface:"), let si = Int(key.dropFirst(8)) {
            for item in scene.mid + scene.fore {
                if case .ground(let g) = item.kind, g.surface == si { return groundColor(g) }
            }
            return palette.ink("ground1")
        }
        if key.hasPrefix("ridge:"), let i = Int(key.dropFirst(6)), i >= 0, i < scene.ridges.count {
            let r = scene.ridges[i]
            let b = ridgeColors(r).base
            return r.winter.map { winterize(b, $0) } ?? b
        }
        let parts = key.split(separator: ".").map(String.init)
        if parts.count == 3, ["wall", "roof"].contains(parts[0]), let k = Int(parts[2]) {
            return palette.tones(material: parts[0], tint: parts[0] + "." + parts[1])[max(0, min(2, k))]
        }
        if key == "snow" { return palette.ink("snow0") }
        return inkColor(key)
    }

    /// Flat block-art shapes (woods, meadows, a town grown into the land): each shape one crisp fill,
    /// clipped to the group's ground and, for a wood's body, to its crowns; windows glow at night.
    func drawArt(_ cg: CGContext, _ group: ArtGroup, filter f: (RGB) -> RGB) {
        let hazeCol = palette.ink("haze")
        let haze = group.haze * (1 - 0.15 * palette.night)
        cg.saveGState()
        if let clip = group.clip, clip.count > 2 {
            cg.addPath(polyPath([clip]))
            cg.clip()
        }
        for s in group.shapes {
            var c = artColor(s.ink)
            if haze > 0 { c = c.mix(hazeCol, haze) }
            if foreShade > 0 { c = c.darken(foreShade) }
            if let k = s.clipTo, k >= 0, k < group.shapes.count {
                cg.saveGState()
                cg.addPath(polyPath(group.shapes[k].polygons))
                cg.clip()
                cg.addPath(polyPath(s.polygons))
                cg.setFillColor(f(c).alpha(s.alpha).cgColor)
                cg.fillPath()
                cg.restoreGState()
            } else {
                cg.addPath(polyPath(s.polygons))
                cg.setFillColor(f(c).alpha(s.alpha).cgColor)
                cg.fillPath()
            }
        }
        cg.restoreGState()
        let night = palette.night
        if night > 0.35, !group.windows.isEmpty {
            let lamp = palette.ink("lamp")
            let k = min(1, (night - 0.35) / 0.4)
            for (i, w) in group.windows.enumerated() {
                let c = i % 5 == 1 ? lamp.mix(RGB(255, 190, 120), 0.35) : (i % 7 == 3 ? lamp.mix(RGB(232, 238, 255), 0.4) : lamp)
                cg.setFillColor(f(c.mix(hazeCol, group.haze * 0.5)).alpha((0.6 + 0.35 * Double((i * 37) % 10) / 10) * k).cgColor)
                cg.fill(w)
            }
        }
    }

    /// A composition ink: a palette ink (`ground1`, `road`, `field2`, `rock1`, `haze`), a leaf tone
    /// (`leaf.mapleRed` = its shade, `leaf.deep.0` = base), a material (`mat.meadow`) or an asset material (`M.rock.2`).
    func inkColor(_ key: String) -> RGB {
        if key.hasPrefix("leaf.") {
            let parts = key.split(separator: ".").map(String.init)
            let k = parts.count > 2 ? max(0, min(2, Int(parts[2]) ?? 2)) : 2
            return palette.tones(material: "foliage", tint: "leaf." + (parts.count > 1 ? parts[1] : "green"))[k]
        }
        if key.hasPrefix("mat.") { return palette.material(String(key.dropFirst(4))) }
        return palette.ink(key)
    }

    /// A city skyline layer: flat facades, a shaded side, a thin lit edge by day, sparse warm windows at night.
    func drawSkyline(_ cg: CGContext, _ layer: SkylineLayer, filter f: (RGB) -> RGB) {
        let night = palette.night
        let hazeCol = palette.ink("haze")
        let haze = layer.haze * (1 - 0.45 * night)
        for b in layer.buildings where b.outline.count > 2 {
            let tones: [RGB] = b.tone.hasPrefix("wall.") || b.tone.hasPrefix("roof.")
                ? palette.tones(material: String(b.tone.split(separator: ".")[0]), tint: b.tone)
                : palette.tones(material: b.tone, tint: nil)
            func ink(_ c: RGB) -> RGB {
                var x = b.variation > 0 ? c.lighten(0.04 * b.variation) : c.darken(-0.04 * b.variation)
                // at night the towers are dark shapes for their lights, never pale ghosts
                if night > 0.3 { x = x.darken(0.3 * min(1, (night - 0.3) / 0.5)) }
                if haze > 0 { x = x.mix(hazeCol, haze) }
                return f(x)
            }
            let outline = CGMutablePath()
            outline.addLines(between: b.outline)
            outline.closeSubpath()
            cg.addPath(outline)
            cg.setFillColor(ink(tones[0]).cgColor)
            cg.fillPath()
            cg.saveGState()
            cg.addPath(outline)
            cg.clip()
            fill(cg, b.shade, ink(tones[2]))
            if night < 0.35 { fill(cg, b.lit, ink(tones[1])) }
            if night < 0.5, !b.dayWindows.isEmpty || !b.lips.isEmpty {
                // the skyline's day detail: parapet lips in the lit tone, window openings a step below the shade
                if !b.lips.isEmpty { cg.setFillColor(ink(tones[1].lighten(0.04)).cgColor); for l in b.lips { cg.fill(l) } }
                if !b.dayWindows.isEmpty {
                    cg.setFillColor(ink(tones[2].darken(0.28)).alpha(0.9 * (1 - night / 0.5)).cgColor)
                    for w in b.dayWindows { cg.fill(w) }
                }
            }
            cg.restoreGState()
            if !b.roof.isEmpty {
                // a village house's pitched roof, in its own tone (tin, rust, painted), over the walls
                let rt: [RGB] = b.roofTone.map { palette.tones(material: "roof", tint: $0) } ?? tones
                for face in b.roof where face.points.count > 2 {
                    let p = CGMutablePath()
                    p.move(to: face.points[0])
                    for q in face.points.dropFirst() { p.addLine(to: q) }
                    p.closeSubpath()
                    cg.addPath(p)
                    cg.setFillColor(ink(face.shade ? rt[2] : rt[0]).cgColor)
                    cg.fillPath()
                }
            }
            if night > 0.35, !b.windows.isEmpty || !b.crown.isEmpty {
                let lamp = palette.ink("lamp")
                let k = min(1, (night - 0.35) / 0.4)
                for (i, w) in b.windows.enumerated() {
                    // warm, slightly uneven lights (a few cooler ones), never a grid of identical dots
                    let c = i % 7 == 3 ? lamp.mix(RGB(232, 238, 255), 0.55) : (i % 5 == 1 ? lamp.mix(RGB(255, 190, 120), 0.35) : lamp)
                    cg.setFillColor(f(c.mix(hazeCol, layer.haze * 0.5)).alpha((0.55 + 0.4 * Double((i * 37) % 10) / 10) * k).cgColor)
                    cg.fill(w)
                }
                cg.setFillColor(f(lamp.mix(RGB(255, 255, 255), 0.3)).alpha(0.9 * k).cgColor)
                for c in b.crown { cg.fill(c) }
            }
        }
    }

    func basePath(_ a: SceneryAsset, _ mat: String) -> CGPath? {
        let key = a.name + "|" + mat
        if let p = baseCache[key] { return p }
        guard let p = a.basePath(of: mat) else { return nil }
        baseCache[key] = p
        return p
    }

    func drawInstance(_ cg: CGContext, _ i: PlacedInstance, unit: Double, filter: ((RGB) -> RGB)? = nil) {
        guard let a = assets[i.asset] else { return }
        // cull what would be smaller than a pixel
        if a.heightM * i.pxPerMetre < unit * 0.7 { return }
        if let seat = i.seat, seat.count > 2 {
            // a seated instance: the part below its ground's line stays buried
            cg.saveGState()
            cg.addPath(polyPath([seat]))
            cg.clip()
            drawAsset(cg, a, transform: i.transform, tints: i.tints, haze: i.haze, variation: i.variation, filter: filter)
            cg.restoreGState()
            return
        }
        drawAsset(cg, a, transform: i.transform, tints: i.tints, haze: i.haze, variation: i.variation, filter: filter)
    }

    /// Draws an asset: lit and shade tones clipped to their material's base, line tones stroked,
    /// glow tones only at night.
    func drawAsset(_ cg: CGContext, _ a: SceneryAsset, transform: CGAffineTransform, tints: [String: String], haze: Double,
                   variation: Double, filter: ((RGB) -> RGB)? = nil, toneOverride: ((String) -> [RGB]?)? = nil) {
        cg.saveGState()
        cg.concatenate(transform)
        let hazeCol = palette.ink("haze")
        let showGlow = palette.night > 0.35
        for l in a.layers {
            let cols = toneOverride?(l.material) ?? palette.tones(material: l.material, tint: tints[l.material])
            var c: RGB
            switch l.tone {
            case .glow:
                guard showGlow else { continue }
                c = palette.ink("glow")
                // a small soft halo round each lit opening: two stepped, translucent rings of its light
                // (crisp edges like the rest of the poster, never a blur)
                let k = min(1, (palette.night - 0.35) / 0.3) * (1 - 0.7 * haze)
                for bb in Self.subpathBounds(l.path.cgPath) where bb.width > 0 && bb.height > 0 {
                    // never more than a few frame units, so big lit crowns of towers don't become spotlights
                    let scale = max(1e-6, Double(hypot(transform.a, transform.b)))
                    let r0 = min(Double(max(bb.width, bb.height)) * 0.5, 3.2 / scale)
                    for (sc, al) in [(3.4, 0.07), (2.1, 0.12)] {
                        let r = r0 * sc
                        var hc = c.alpha(al * k)
                        if let filter { hc = filter(hc) }
                        cg.setFillColor(hc.cgColor)
                        cg.fillEllipse(in: CGRect(x: bb.midX - r, y: bb.midY - r, width: r * 2, height: r * 2))
                    }
                }
            case .line:
                var lc = palette.ink("line")
                if haze > 0 { lc = lc.alpha(lc.a * (1 - haze)) }
                cg.setStrokeColor((filter?(lc) ?? lc).cgColor)
                cg.setLineWidth(l.strokeWidth)
                cg.setLineCap(.round)
                cg.setLineJoin(.round)
                cg.addPath(l.path.cgPath)
                cg.strokePath()
                continue
            case .base: c = cols[0]
            case .lit: c = cols[1]
            case .shade: c = cols[2]
            }
            if variation != 0 && l.tone != .glow { c = variation > 0 ? c.lighten(0.045 * variation) : c.darken(-0.045 * variation) }
            if haze > 0 && l.tone != .glow { c = c.mix(hazeCol, haze * (1 - 0.4 * palette.night)) }
            if let filter { c = filter(c) }
            cg.setFillColor(c.cgColor)
            if (l.tone == .lit || l.tone == .shade), let base = basePath(a, l.material) {
                cg.saveGState()
                cg.addPath(base)
                cg.clip()
                cg.addPath(l.path.cgPath)
                cg.fillPath()
                cg.restoreGState()
            } else {
                cg.addPath(l.path.cgPath)
                cg.fillPath()
            }
        }
        cg.restoreGState()
    }

    /// The bounding box of every subpath of a path (each lit window of a glow layer).
    static func subpathBounds(_ path: CGPath) -> [CGRect] {
        var out: [CGRect] = []
        var cur = CGRect.null
        path.applyWithBlock { el in
            let e = el.pointee
            let n: Int
            switch e.type {
            case .moveToPoint:
                if !cur.isNull { out.append(cur) }
                cur = .null
                n = 1
            case .addLineToPoint: n = 1
            case .addQuadCurveToPoint: n = 2
            case .addCurveToPoint: n = 3
            case .closeSubpath: n = 0
            @unknown default: n = 0
            }
            for j in 0..<n { cur = cur.union(CGRect(origin: e.points[j], size: .zero)) }
        }
        if !cur.isNull { out.append(cur) }
        return out
    }

    func drawFlowers(_ cg: CGContext, _ bed: FlowerBed, filter f: (RGB) -> RGB) {
        let cols = bed.colors.map { f(palette.material($0)) }
        let stem = f(palette.material("meadow").darken(0.12))
        switch bed.shape {
        case .mound:
            let c = cols.first ?? RGB(142, 124, 195)
            let dark = c.darken(0.2), lit = c.lighten(0.1).mix(palette.ink("sun"), 0.1 * (1 - palette.night))
            for d in bed.items {
                let x = Double(d.point.x), y = Double(d.point.y), s = d.size
                let rect = CGRect(x: x - s * 0.58, y: y - s * 0.78, width: s * 1.16, height: s * 1.56)
                cg.saveGState()
                cg.clip(to: CGRect(x: rect.minX - 1, y: rect.minY - 1, width: rect.width + 2, height: s * 0.78 + 1))
                cg.setFillColor(c.cgColor)
                cg.fillEllipse(in: rect)
                cg.setFillColor(lit.cgColor)
                let lx = scene.lightFromLeft ? x - s * 0.2 : x + s * 0.2
                cg.fillEllipse(in: CGRect(x: lx - s * 0.22, y: y - s * 0.7, width: s * 0.44, height: s * 0.5))
                cg.restoreGState()
                cg.setFillColor(dark.cgColor)
                cg.fill(CGRect(x: x - s * 0.55, y: y - s * 0.12, width: s * 1.1, height: max(0.6, s * 0.14)))
            }
        case .dot:
            for d in bed.items {
                cg.setFillColor(cols[d.color % cols.count].cgColor)
                let r = d.size * 0.45
                cg.fillEllipse(in: CGRect(x: Double(d.point.x) - r, y: Double(d.point.y) - r, width: r * 2, height: r * 2))
            }
        case .spike, .puff:
            for d in bed.items {
                let x = Double(d.point.x), y = Double(d.point.y), s = d.size
                cg.setFillColor(stem.cgColor)
                cg.fill(CGRect(x: x - 0.3, y: y - s * (bed.shape == .puff ? 2 : 0.6), width: 0.6, height: s * (bed.shape == .puff ? 2 : 0.6)))
                cg.setFillColor(cols[d.color % cols.count].cgColor)
                if bed.shape == .puff {
                    cg.fillEllipse(in: CGRect(x: x - s * 0.55, y: y - s * 2.55, width: s * 1.1, height: s * 1.1))
                } else {
                    fill(cg, [CGPoint(x: x, y: y - s * 2.6), CGPoint(x: x + s * 0.42, y: y - s * 0.6), CGPoint(x: x - s * 0.42, y: y - s * 0.6)],
                         cols[d.color % cols.count])
                }
            }
        }
    }

    func drawTower(_ cg: CGContext, _ tb: TowerBlock, filter f: (RGB) -> RGB) {
        let x = Double(tb.base.x), y = Double(tb.base.y), w = tb.width, h = tb.height
        let base = f(palette.material(tb.material, haze: tb.haze))
        let lean = tb.lean * h
        let quad = [CGPoint(x: x - w / 2, y: y), CGPoint(x: x - w / 2 + lean + w * 0.02, y: y - h), CGPoint(x: x + w / 2 + lean - w * 0.02, y: y - h * 0.985),
                    CGPoint(x: x + w / 2, y: y)]
        fill(cg, quad, base)
        let sw = w * 0.35
        let shadeQuad = scene.lightFromLeft
            ? [CGPoint(x: x + w / 2 - sw, y: y), CGPoint(x: x + w / 2 - sw + lean, y: y - h * 0.99), quad[2], quad[3]]
            : [quad[0], quad[1], CGPoint(x: x - w / 2 + sw + lean, y: y - h), CGPoint(x: x - w / 2 + sw, y: y)]
        fill(cg, shadeQuad, base.darken(0.16))
        var r = SplitMix(tb.seed)
        if palette.night > 0.35 {
            cg.setFillColor(palette.ink("lamp").cgColor)
            var yy = y - h + 2
            while yy < y - 2 {
                var xx = x - w / 2 + 1.2
                while xx < x + w / 2 - 1.2 { if r.next() < 0.4 { cg.fill(CGRect(x: xx, y: yy, width: 1, height: 1.2)) }; xx += 2.2 }
                yy += 2.6
            }
        } else {
            cg.setFillColor(base.darken(0.28).cgColor)
            var yy = y - h + 2.5
            while yy < y - 2 { cg.fill(CGRect(x: x - w * 0.38, y: yy, width: w * 0.76, height: 0.7)); yy += 3.2 }
        }
    }

    // MARK: clouds, plume

    func cloudTransform(_ c: CloudInstance, x: Double) -> CGAffineTransform {
        CGAffineTransform(translationX: x, y: c.anchor.y).scaledBy(x: c.flip ? -c.scale : c.scale, y: c.scale)
    }

    func drawCloud(_ cg: CGContext, _ c: CloudInstance, _ t: Double, filter: ((RGB) -> RGB)? = nil) {
        guard let a = assets[c.asset] else { return }
        // at night a cloud is moonlit and soft: its three tones close together, its base never darker
        // than the mountain behind it (a dark lens reads as a heavy slab)
        let n = palette.night
        var override: ((String) -> [RGB]?)?
        if n > 0.3 {
            let k = min(1, (n - 0.3) / 0.5)
            let tn = palette.tones(material: "cloud", tint: nil)
            let floor = palette.ink("rock0").lighten(0.06)
            let base = tn[0].mix(tn[1], 0.25 * k), shade = tn[2].mix(base, 0.55 * k)
            let lifted = shade.mix(floor, 0.5 * k)
            override = { $0 == "cloud" ? [base, tn[1], lifted] : nil }
        }
        drawAsset(cg, a, transform: cloudTransform(c, x: c.x(at: t)), tints: [:], haze: c.haze, variation: 0, filter: filter,
                  toneOverride: override)
    }

    func drawPlume(_ cg: CGContext, _ t: Double, unit: Double) {
        guard let p = scene.plume, t > 0 else { return }
        let snow = palette.ink("snow0")
        let d = 2 * unit
        for i in 0..<26 {
            let age = ((t * 0.9 + Double(i) * 0.137).truncatingRemainder(dividingBy: 3.2)) / 3.2
            let j = sin(Double(i) * 12.9898) * 0.5 + 0.5
            cg.setFillColor(snow.alpha((1 - age) * 0.6).cgColor)
            cg.fill(CGRect(x: Double(p.origin.x) + p.direction * (6 + age * 120), y: Double(p.origin.y) + 4 - age * 10 + (j - 0.5) * 16 * age, width: d, height: d))
        }
    }

    // MARK: water

    func mirror(_ cg: CGContext, _ w: WaterModel) {
        cg.translateBy(x: 0, y: w.y)
        cg.scaleBy(x: 1, y: -w.fit)
        cg.translateBy(x: 0, y: -w.y)
    }

    func drawWaterStatic(_ cg: CGContext) {
        guard let w = scene.water else { return }
        let water = palette.ink("water")
        cg.setFillColor(water.cgColor)
        cg.fill(CGRect(x: -10, y: w.y, width: W + 20, height: H - w.y + 10))
        guard w.reflect else { return }
        cg.saveGState()
        cg.clip(to: CGRect(x: -10, y: w.y, width: W + 20, height: H - w.y + 10))
        mirror(cg, w)
        for i in w.reflectedRidges where i < scene.ridges.count {
            drawRidge(cg, scene.ridges[i], filter: { $0.mix(water, w.mirrorTint) })
        }
        for item in scene.mid {
            switch item.kind {
            case .ground(let g) where g.reflect:
                drawItem(cg, item, unit: 1, filter: { $0.mix(water, 0.4) })
            case .instance(let i) where i.reflect:
                drawInstance(cg, i, unit: 1, filter: { $0.mix(water, 0.4) })
            default: break
            }
        }
        cg.restoreGState()
    }

    func drawWaterMotion(_ cg: CGContext, _ t: Double) {
        guard let w = scene.water else { return }
        let water = palette.ink("water")
        cg.saveGState()
        cg.clip(to: CGRect(x: -10, y: w.y, width: W + 20, height: H - w.y + 10))
        if w.reflect && w.mirrorClouds {
            cg.saveGState()
            mirror(cg, w)
            for c in scene.frontClouds where c.mirrored { drawCloud(cg, c, t, filter: { $0.mix(water, 0.55) }) }
            cg.restoreGState()
        }
        cg.setFillColor(water.alpha(0.85).cgColor)
        for (i, r) in w.windLines.enumerated() {
            let dx = t == 0 ? 0 : sin(t * 0.25 + Double(i)) * 6
            let p = CGPath(roundedRect: r.offsetBy(dx: dx, dy: 0), cornerWidth: 1, cornerHeight: min(1, r.height / 2), transform: nil)
            cg.addPath(p)
            cg.fillPath()
        }
        // city lights mirrored at night: short warm dashes that shimmer
        if palette.night > 0.35, !w.lights.isEmpty {
            let lamp = palette.ink("lamp")
            for (i, g) in w.lights.enumerated() {
                let shimmer = t == 0 ? 1 : 0.6 + 0.4 * sin(t * 2.6 + g.phase)
                let dx = t == 0 ? 0 : sin(t * 1.7 + g.phase * 2) * 1.2
                cg.setFillColor((i % 6 == 2 ? lamp.mix(RGB(255, 170, 120), 0.4) : lamp).alpha(g.opacity * shimmer * min(1, (palette.night - 0.35) / 0.4)).cgColor)
                cg.fill(g.rect.offsetBy(dx: dx, dy: 0))
            }
        }
        let col = w.moonlit ? palette.ink("glitter") : palette.ink("sun").mix(RGB(255, 255, 255), 0.2)
        for g in w.glitter {
            let shimmer = t == 0 ? 1 : 0.7 + 0.3 * sin(t * 2.2 + g.phase)
            cg.setFillColor(col.alpha(g.opacity * shimmer).cgColor)
            cg.addPath(CGPath(roundedRect: g.rect, cornerWidth: 1, cornerHeight: min(1, g.rect.height / 2), transform: nil))
            cg.fillPath()
        }
        cg.restoreGState()
        // the shore line catches the light
        cg.setFillColor(palette.ink("sky3").mix(RGB(255, 255, 255), 0.3).alpha(0.8).cgColor)
        cg.fill(CGRect(x: -10, y: w.y, width: W + 20, height: 1))
        drawBoats(cg, t)
    }

    func drawBoats(_ cg: CGContext, _ t: Double) {
        let hull = palette.material("hull"), sail = palette.material("sail")
        for b in scene.boats {
            let p = b.position(at: t)
            let x = Double(p.x), y = Double(p.y), sz = b.size
            if let name = b.asset, let a = assets[name] {
                let s = sz * 1.5 / Double(a.unitHeight)
                drawAsset(cg, a, transform: CGAffineTransform(translationX: x, y: y).scaledBy(x: b.reverse ? -s : s, y: s), tints: [:], haze: 0, variation: 0)
                continue
            }
            if b.kind == .ship {
                fill(cg, [CGPoint(x: x - sz * 2.4, y: y - sz * 0.5), CGPoint(x: x + sz * 2.6, y: y - sz * 0.5), CGPoint(x: x + sz * 2.2, y: y), CGPoint(x: x - sz * 2.2, y: y)],
                     palette.material(b.hull))
                fill(cg, [CGPoint(x: x + sz * 1.2, y: y - sz * 1.3), CGPoint(x: x + sz * 2.1, y: y - sz * 1.3), CGPoint(x: x + sz * 2.1, y: y - sz * 0.5), CGPoint(x: x + sz * 1.2, y: y - sz * 0.5)],
                     palette.material("wall"))
            } else {
                fill(cg, [CGPoint(x: x - sz * 0.7, y: y - sz * 0.22), CGPoint(x: x + sz * 0.7, y: y - sz * 0.22), CGPoint(x: x + sz * 0.5, y: y), CGPoint(x: x - sz * 0.5, y: y)], hull)
                fill(cg, [CGPoint(x: x, y: y - sz * 1.5), CGPoint(x: x + sz * 0.55, y: y - sz * 0.3), CGPoint(x: x, y: y - sz * 0.3)], sail)
                fill(cg, [CGPoint(x: x - 0.4, y: y - sz * 1.25), CGPoint(x: x - sz * 0.42, y: y - sz * 0.3), CGPoint(x: x - 0.4, y: y - sz * 0.3)], sail.darken(0.12))
            }
        }
    }

    /// Kitesurfers: a small rider on a board, two thin lines up to the kite (the `cloth/kite` asset, tinted
    /// with a cloth colour), the kite swinging slowly ahead of the rider.
    func drawKites(_ cg: CGContext, _ t: Double, unit: Double) {
        guard !scene.kites.isEmpty else { return }
        let dark = palette.ink("bird")
        for k in scene.kites {
            let p = k.rider(at: t), q = k.kite(at: t)
            let dir = k.heading(at: t)
            let x = Double(p.x), y = Double(p.y)
            // the board and the rider leaning back against the pull
            fill(cg, [CGPoint(x: x - 3.2, y: y), CGPoint(x: x + 3.2, y: y), CGPoint(x: x + 2.6, y: y + 0.9), CGPoint(x: x - 2.6, y: y + 0.9)], dark)
            fill(cg, [CGPoint(x: x - 0.7, y: y), CGPoint(x: x + 0.7, y: y), CGPoint(x: x + 0.7 - dir * 1.3, y: y - 4.6), CGPoint(x: x - 0.7 - dir * 1.3, y: y - 4.6)], dark)
            let hx = x - dir * 1.5, hy = y - 5.6
            cg.setFillColor(dark.cgColor)
            cg.fillEllipse(in: CGRect(x: hx - 1, y: hy - 1, width: 2, height: 2))
            // the kite
            var tips = [CGPoint(x: Double(q.x) - k.size * 0.45, y: Double(q.y) + k.size * 0.07), CGPoint(x: Double(q.x) + k.size * 0.45, y: Double(q.y) + k.size * 0.07)]
            if let name = k.asset, let a = assets[name] {
                let s = k.size / max(1, Double(a.viewBox.width))
                let tr = CGAffineTransform(translationX: q.x, y: q.y).rotated(by: dir * 0.12).scaledBy(x: s, y: s)
                if let lf = a.data["lines-from"] {
                    let nums = lf.split(whereSeparator: { $0 == "," || $0 == " " }).compactMap { Double($0) }
                    if nums.count >= 4 { tips = [CGPoint(x: nums[0], y: nums[1]).applying(tr), CGPoint(x: nums[2], y: nums[3]).applying(tr)] }
                }
                drawAsset(cg, a, transform: tr, tints: ["cloth": "cloth.\(k.color)"], haze: 0, variation: 0)
            } else {
                let c = PosterPalette.clothColor(k.color, palette)
                fill(cg, [tips[0], CGPoint(x: Double(q.x), y: Double(q.y) - k.size * 0.3), tips[1], CGPoint(x: Double(q.x), y: Double(q.y) - k.size * 0.12)], c)
            }
            cg.setStrokeColor(dark.alpha(0.55).cgColor)
            cg.setLineWidth(max(0.35, 0.5 * unit))
            for tip in tips {
                cg.move(to: tip)
                cg.addLine(to: CGPoint(x: hx + dir * 1.2, y: hy + 1.5))
            }
            cg.strokePath()
        }
    }

    // MARK: moving land things

    func drawTrains(_ cg: CGContext, _ t: Double) {
        for tr in scene.trains {
            let cols = tr.colors.map { palette.material($0) }
            let loco = tr.loco.map { palette.material($0) }
            let band = tr.band.map { palette.material($0) }
            for (p, a, i) in tr.cars(at: t) {
                cg.saveGState()
                cg.translateBy(x: p.x, y: p.y)
                cg.rotate(by: a)
                let body = i == 0 ? (loco ?? cols[0]) : cols[i % max(1, cols.count)]
                cg.setFillColor(body.cgColor)
                cg.fill(CGRect(x: -tr.carLength / 2, y: -tr.carHeight, width: tr.carLength, height: tr.carHeight))
                cg.setFillColor(body.darken(0.35).cgColor)
                cg.fill(CGRect(x: -tr.carLength / 2, y: -tr.carHeight * 0.18, width: tr.carLength, height: tr.carHeight * 0.18))
                if let band { cg.setFillColor(band.cgColor); cg.fill(CGRect(x: -tr.carLength / 2, y: -tr.carHeight * 0.62, width: tr.carLength, height: tr.carHeight * 0.2)) }
                if !(i > 0 && tr.freight) {
                    cg.setFillColor((palette.night > 0.35 ? palette.ink("lamp") : body.darken(0.45)).cgColor)
                    var k = -tr.carLength / 2 + 2.2
                    while k < tr.carLength / 2 - 2 { cg.fill(CGRect(x: k, y: -tr.carHeight * 0.92, width: 2, height: tr.carHeight * 0.26)); k += 3.4 }
                }
                cg.restoreGState()
            }
        }
    }

    func drawHeadlamps(_ cg: CGContext, _ t: Double, unit: Double) {
        guard palette.night > 0.4, !scene.headlamps.isEmpty else { return }
        let lamp = palette.ink("lamp")
        let k = min(1, (palette.night - 0.4) / 0.3)
        let s = max(1.4, 2.2 * unit)
        for (i, p) in scene.headlamps.enumerated() {
            if t > 0 && sin(t * 0.7 + Double(i) * 1.7) < -0.6 { continue }
            // a small stepped halo around each lamp, then the lamp itself
            for (r, al) in [(s * 3.2, 0.1), (s * 2, 0.18)] {
                cg.setFillColor(lamp.alpha(al * k).cgColor)
                cg.fillEllipse(in: CGRect(x: Double(p.x) - r, y: Double(p.y) - r, width: r * 2, height: r * 2))
            }
            cg.setFillColor(lamp.alpha(0.95).cgColor)
            cg.fill(CGRect(x: Double(p.x) - s / 2, y: Double(p.y) - s / 2, width: s, height: s))
        }
    }

    // MARK: trail and hiker

    static let accent = RGB(hex: "#ff6b3d")

    /// Chaikin corner cutting (two rounds, ends kept): a simplified route bends instead of kinking.
    static func rounded(_ p: [CGPoint]) -> [CGPoint] {
        var q = p
        for _ in 0..<2 where q.count > 2 {
            var r = [q[0]]
            for k in 0..<(q.count - 1) {
                let a = q[k], b = q[k + 1]
                if k > 0 { r.append(CGPoint(x: 0.75 * a.x + 0.25 * b.x, y: 0.75 * a.y + 0.25 * b.y)) }
                if k < q.count - 2 { r.append(CGPoint(x: 0.25 * a.x + 0.75 * b.x, y: 0.25 * a.y + 0.75 * b.y)) }
            }
            r.append(q[q.count - 1])
            q = r
        }
        return q
    }

    /// Douglas-Peucker simplification of a polyline (keeps both ends).
    static func simplified(_ p: [CGPoint], tolerance: Double) -> [CGPoint] {
        guard p.count > 2 else { return p }
        var keep = [Bool](repeating: false, count: p.count)
        keep[0] = true; keep[p.count - 1] = true
        var stack = [(0, p.count - 1)]
        while let (a, b) = stack.popLast() {
            guard b > a + 1 else { continue }
            let ax = Double(p[a].x), ay = Double(p[a].y), dx = Double(p[b].x) - ax, dy = Double(p[b].y) - ay
            let len = max(1e-9, hypot(dx, dy))
            var best = -1.0, k = a
            for j in (a + 1)..<b {
                let d = abs((Double(p[j].x) - ax) * dy - (Double(p[j].y) - ay) * dx) / len
                if d > best { best = d; k = j }
            }
            if best > tolerance { keep[k] = true; stack.append((a, k)); stack.append((k, b)) }
        }
        return p.indices.filter { keep[$0] }.map { p[$0] }
    }

    func drawTrail(_ cg: CGContext, unit px: Double, t: Double = 0) {
        let tr = scene.trail
        let label = palette.ink("label")
        let pts = tr.points
        guard !pts.isEmpty else { return }
        cg.saveGState()
        // the route runs on the mountain, behind the cloud banks drifting in front of it: its dots, dashes, walked
        // line and camps are not drawn where a front cloud is (the hiker and the summit flag stay on top)
        cg.saveGState()
        let clouds = CGMutablePath()
        for c in scene.frontClouds {
            guard let a = assets[c.asset] else { continue }
            let ct = cloudTransform(c, x: c.x(at: t))
            for l in a.layers where l.tone == .base || l.tone == .line { clouds.addPath(l.path.cgPath, transform: ct) }
        }
        if !clouds.isEmpty {
            let out = CGMutablePath()
            out.addRect(CGRect(x: -4000, y: -4000, width: 9600, height: 8900))
            out.addPath(clouds)
            cg.addPath(out)
            cg.clip(using: .evenOdd)
        }
        cg.setLineCap(.round)
        cg.setLineJoin(.round)
        // the route behind ridges: dots evenly spaced along each hidden stretch (from the switch into it to the
        // switch out), so it reads as one dotted line and never as specks where the data's points bunch up
        cg.setFillColor(label.alpha(0.4).cgColor)
        let gap = 7.0 * px, dot = 1.6 * px
        var hiddenHiker: CGPoint? = nil
        let emerges = Set(TrailModel.walkEmerges(pts, upto: tr.progress))
        var leadDots: [(CGRect, Double)] = []
        var i = 0
        while i < pts.count {
            guard !pts[i].visible else { i += 1; continue }
            var e = i
            while e + 1 < pts.count, !pts[e + 1].visible { e += 1 }
            // tight switchbacks behind a ridge would dot into a cloud: follow the route's general line instead;
            // a stretch that wanders far behind a ridge and comes back (path much longer than the gap between
            // its two switches) is linked straight across when the link is short, so the dots join the two dash
            // runs and draw no loops; a long stretch keeps its general line (a ruler line across a face reads false)
            let raw = pts[max(0, i - 1)...min(pts.count - 1, e + 1)].map(\.point)
            let rawLen = zip(raw, raw.dropFirst()).reduce(0.0) { $0 + hypot(Double($1.1.x - $1.0.x), Double($1.1.y - $1.0.y)) }
            let chord = hypot(Double(raw[raw.count - 1].x - raw[0].x), Double(raw[raw.count - 1].y - raw[0].y))
            let path = i > 0 && e < pts.count - 1 && rawLen > 1.6 * chord && chord <= 200 ? [raw[0], raw[raw.count - 1]]
                : Self.rounded(Self.simplified(raw, tolerance: 9 * px))
            // a hiker out of sight on this stretch rides the drawn dots, not the hidden switchbacks
            let t0 = pts[max(0, i - 1)].t, t1 = pts[min(pts.count - 1, e + 1)].t
            if tr.hiker != nil, !tr.hikerVisible, tr.progress >= t0, tr.progress <= t1, t1 > t0 {
                let total = zip(path, path.dropFirst()).reduce(0.0) { $0 + hypot(Double($1.1.x - $1.0.x), Double($1.1.y - $1.0.y)) }
                var want = (tr.progress - t0) / (t1 - t0) * total
                for (a, b) in zip(path, path.dropFirst()) {
                    let seg = hypot(Double(b.x - a.x), Double(b.y - a.y))
                    if want <= seg || b == path[path.count - 1] {
                        let f = seg > 1e-9 ? min(1, want / seg) : 0
                        hiddenHiker = CGPoint(x: Double(a.x) + Double(b.x - a.x) * f, y: Double(a.y) + Double(b.y - a.y) * f)
                        break
                    }
                    want -= seg
                }
            }
            // the first dot sits one spacing in from the switch; where the walked line comes out of hiding at the end
            // of this stretch, its last `leadIn` units are dotted in the accent, fading in toward the walked line
            var lead = emerges.contains(e + 1) ? Double(TrailModel.leadIn) * px : 0
            // where the route runs behind middle-ground houses or trees no dot is drawn: dots over roofs and crowns
            // read as a path across them
            let stretch = Array(pts[max(0, i - 1)...min(pts.count - 1, e + 1)])
            let artBehind = stretch.contains(where: \.behindArt)
            let dotted = TrailModel.dots(along: path, gap: gap)
            // a hidden stretch too short for a few lead-in dots gets none: one faint accent dot reads as a speck
            if lead > 0, dotted.filter({ $0.1 < lead }).count < TrailModel.leadInMinDots { lead = 0 }
            for (q, toEnd) in dotted {
                if artBehind, let near = stretch.min(by: { hypot(Double($0.point.x - q.x), Double($0.point.y - q.y))
                    < hypot(Double($1.point.x - q.x), Double($1.point.y - q.y)) }), near.behindArt { continue }
                if toEnd < lead {
                    let w = 1 - toEnd / lead, d = (1.7 + 0.6 * w) * px
                    leadDots.append((CGRect(x: Double(q.x) - d / 2, y: Double(q.y) - d / 2, width: d, height: d), 0.35 + 0.65 * w))
                } else {
                    cg.fill(CGRect(x: Double(q.x) - dot / 2, y: Double(q.y) - dot / 2, width: dot, height: dot))
                }
            }
            i = e + 1
        }
        // the dashed route and the walked part share one set of visible runs: walked = the visible dashes up to
        // the hiker turned solid, so the accent never crosses a stretch where the dashes are hidden
        func runs(_ upto: Double) -> CGPath {
            let p = CGMutablePath()
            for r in TrailModel.visibleRuns(pts, upto: upto) where r.count > 1 { p.addLines(between: r) }
            return p
        }
        let dashed = runs(1.01)
        cg.setStrokeColor(label.alpha(0.72).cgColor)
        cg.setLineWidth(1.4 * px)
        cg.setLineDash(phase: 0, lengths: [2.5 * px, 3.5 * px])
        cg.addPath(dashed)
        cg.strokePath()
        // white dashes vanish on sunlit snow: where the route crosses a snowfield still in view (not under a
        // nearer ridge), the same dashes are inked in a cool slate instead (flat, same dash rhythm); by night the
        // snow is dark and the white dashes read, so the slate fades out with the light
        let day = max(0, min(1, (0.55 - palette.night) / 0.3))
        if day > 0, !dashed.isEmpty {
            let slate = palette.ink("snow1").mixLab(RGB(hex: "#27323f"), 0.78)
            let big = CGRect(x: -4000, y: -4000, width: 9600, height: 8900)
            for (j, r) in scene.ridges.enumerated() where !r.snow.isEmpty && r.points.count > 2 {
                cg.saveGState()
                cg.addPath(silhouette(r.points))
                cg.clip()
                let snow = CGMutablePath()
                for sh in r.snow where sh.count > 2 { snow.addLines(between: sh); snow.closeSubpath() }
                cg.addPath(snow)
                cg.clip()
                for k in scene.ridges.indices where k > j && scene.ridges[k].role != .far && scene.ridges[k].points.count > 2 {
                    let out = CGMutablePath()
                    out.addRect(big)
                    out.addPath(silhouette(scene.ridges[k].points))
                    cg.addPath(out)
                    cg.clip(using: .evenOdd)
                }
                cg.setStrokeColor(slate.alpha(0.9 * day).cgColor)
                cg.addPath(dashed)
                cg.strokePath()
                cg.restoreGState()
            }
        }
        cg.setLineDash(phase: 0, lengths: [])
        cg.setStrokeColor(Self.accent.cgColor)
        cg.setLineWidth(2.2 * px)
        cg.addPath(runs(tr.progress))
        cg.strokePath()
        // the walk's lead-in: accent dots fading in where the walked line comes out from behind a ridge
        for (r, a) in leadDots {
            cg.setFillColor(Self.accent.alpha(a).cgColor)
            cg.fillEllipse(in: r)
        }
        // camps: little tents on the route still ahead. A camp already reached sits on the walked line, where a
        // filled triangle reads as an arrowhead (audit-14: Table Mountain, Cotopaxi, Ben Nevis, Hallasan,
        // Rucu Pichincha), so the walked line simply runs through it
        let tent = 4.2 * px
        for c in tr.camps where c.visible && !c.reached {
            let x = Double(c.point.x), y = Double(c.point.y)
            fill(cg, [CGPoint(x: x - tent, y: y), CGPoint(x: x, y: y - tent * 1.5), CGPoint(x: x + tent, y: y)], label.alpha(0.8))
        }
        cg.restoreGState()   // end of the cloud clip
        cg.setLineCap(.round)
        cg.setLineJoin(.round)
        // the summit flag
        let sx = Double(tr.summit.x), sy = Double(tr.summit.y)
        cg.setStrokeColor(label.cgColor)
        cg.setLineWidth(1.2 * px)
        cg.beginPath()
        cg.move(to: CGPoint(x: sx, y: sy))
        cg.addLine(to: CGPoint(x: sx, y: sy - 16 * px))
        cg.strokePath()
        fill(cg, [CGPoint(x: sx, y: sy - 16 * px), CGPoint(x: sx + 10 * px, y: sy - 13 * px), CGPoint(x: sx, y: sy - 10 * px)],
             tr.reached ? Self.accent : label.alpha(0.85))
        // the hiker: solid while in view, outlined behind a ridge
        if let h = tr.hiker {
            let r = 4.4 * px
            if tr.hikerVisible {
                if palette.night > 0.4 {
                    cg.setFillColor(palette.ink("lamp").alpha(0.3).cgColor)
                    cg.fillEllipse(in: CGRect(x: h.x - r * 2.3, y: h.y - r * 2.3, width: r * 4.6, height: r * 4.6))
                }
                let ring = r + 1.6 * px
                cg.setFillColor(label.cgColor)
                cg.fillEllipse(in: CGRect(x: h.x - ring, y: h.y - ring, width: ring * 2, height: ring * 2))
                cg.setFillColor(Self.accent.cgColor)
                cg.fillEllipse(in: CGRect(x: h.x - r, y: h.y - r, width: r * 2, height: r * 2))
            } else {
                let h = hiddenHiker ?? h
                cg.setStrokeColor(Self.accent.cgColor)
                cg.setLineWidth(2 * px)
                cg.strokeEllipse(in: CGRect(x: h.x - r, y: h.y - r, width: r * 2, height: r * 2))
            }
        }
        cg.restoreGState()
    }

    // MARK: flags, birds, grass

    func drawFlags(_ cg: CGContext, _ t: Double, unit: Double) {
        let string = palette.ink("string")
        for s in scene.flagStrings {
            let g = s.gust(at: t)
            var pts: [CGPoint] = []
            for i in 0...24 { pts.append(s.point(Double(i) / 24, gust: g)) }
            cg.setStrokeColor(string.cgColor)
            cg.setLineWidth(max(1.2, 0.8 * unit))
            cg.beginPath()
            cg.addLines(between: pts)
            cg.strokePath()
            for p in s.poses(at: t) {
                guard let a = assets[p.asset] else { continue }
                let base = PosterPalette.clothColor(p.color, palette)
                let col = base.mix(RGB(hex: "#d8d2c4").mix(base, palette.night), p.fade)
                let tones = [col, col.mix(RGB(255, 255, 255), 0.12 + p.fade * 0.5), col.darken(0.22)]
                var tr = CGAffineTransform(translationX: p.point.x, y: p.point.y).rotated(by: p.rotation * .pi / 180)
                tr = CGAffineTransform(a: 1, b: 0, c: tan(p.skew * .pi / 180), d: 1, tx: 0, ty: 0).concatenating(tr)
                tr = tr.scaledBy(x: p.scale, y: p.scale)
                drawAsset(cg, a, transform: tr, tints: [:], haze: 0, variation: 0, toneOverride: { $0 == "cloth" ? tones : nil })
            }
        }
    }

    func birdPath(_ w: Double, _ lift: Double) -> CGPath {
        let p = CGMutablePath()
        for sgn in [-1.0, 1.0] {
            p.move(to: .zero)
            p.addQuadCurve(to: CGPoint(x: sgn * w / 2, y: -lift), control: CGPoint(x: sgn * w * 0.22, y: -w * 0.15 - lift * 0.55))
            p.addQuadCurve(to: CGPoint(x: 0, y: w * 0.05), control: CGPoint(x: sgn * w * 0.24, y: -w * 0.05 - lift * 0.45))
            p.closeSubpath()
        }
        return p
    }

    func drawBirds(_ cg: CGContext, _ t: Double) {
        guard palette.night < 0.5 else { return }
        cg.setFillColor(palette.ink("bird").cgColor)
        for b in scene.birds {
            for pose in b.poses(at: t) {
                cg.saveGState()
                cg.translateBy(x: pose.point.x, y: pose.point.y)
                cg.rotate(by: pose.rotation * .pi / 180)
                cg.addPath(birdPath(pose.wingspan, pose.lift))
                cg.fillPath()
                cg.restoreGState()
            }
        }
    }

    func drawGrass(_ cg: CGContext, _ t: Double) {
        guard !scene.grass.isEmpty else { return }
        cg.setLineCap(.butt)
        for g in scene.grass {
            let c = palette.material(g.material).darken(0.28)
            cg.setStrokeColor(c.cgColor)
            cg.setLineWidth(1.4)
            let x = Double(g.base.x), y = Double(g.base.y), h = g.height
            let sw = (t == 0 ? 0.3 : sin(t * 1.3 + g.phase)) * h * 0.16 + g.lean * h
            for k in -1...1 {
                let bx = x + Double(k) * 2.2
                let hk = h * (k == 0 ? 1 : 0.72)
                cg.beginPath()
                cg.move(to: CGPoint(x: bx, y: y))
                cg.addQuadCurve(to: CGPoint(x: bx + sw + Double(k) * hk * 0.12, y: y - hk), control: CGPoint(x: bx + sw * 0.3, y: y - hk * 0.6))
                cg.strokePath()
            }
        }
    }
}

extension PosterPalette {
    static func clothColor(_ i: Int, _ p: PosterPalette) -> RGB { p.tones(material: "cloth", tint: "cloth.\(i)")[0] }
}

/// A tiny deterministic generator for renderer-only details (window lights).
struct SplitMix {
    var s: UInt64
    init(_ seed: UInt32) { s = UInt64(seed) &+ 0x9E37_79B9_7F4A_7C15 }
    mutating func next() -> Double {
        s = s &+ 0x9E37_79B9_7F4A_7C15
        var z = s
        z = (z ^ (z >> 30)) &* 0xBF58_476D_1CE4_E5B9
        z = (z ^ (z >> 27)) &* 0x94D0_49BB_1331_11EB
        return Double((z ^ (z >> 31)) >> 11) / Double(1 << 53)
    }
}

/// Cached static layers (images at device resolution) for animated drawing.
public final class PosterLayerCache {
    private var images: [PosterRenderer.Layer: CGImage] = [:]
    private var key = ""

    public init() {}

    /// Drops every cached layer.
    public func invalidate() { images.removeAll(); key = "" }

    func image(for layer: PosterRenderer.Layer, renderer: PosterRenderer, rect: CGRect, context: CGContext) -> CGImage? {
        let dev = context.userSpaceToDeviceSpaceTransform
        let scale = max(1, (abs(dev.a) + abs(dev.d)) / 2, sqrt(dev.a * dev.a + dev.b * dev.b))
        let pw = Int((rect.width * scale).rounded()), ph = Int((rect.height * scale).rounded())
        let s = renderer.scene
        let k = "\(s.mountainID)|\(s.seed)|\(Int((s.hour * 20).rounded()))|\(s.season.rawValue)|\(s.viewport.debugDescription)|\(pw)x\(ph)"
        if k != key { images.removeAll(); key = k }
        if let img = images[layer] { return img }
        guard pw > 0, ph > 0, pw * ph < 40_000_000, let cs = CGColorSpace(name: CGColorSpace.sRGB),
              let cg = CGContext(data: nil, width: pw, height: ph, bitsPerComponent: 8, bytesPerRow: 0, space: cs,
                                 bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        cg.translateBy(x: 0, y: CGFloat(ph))
        cg.scaleBy(x: 1, y: -1)
        let r = CGRect(x: 0, y: 0, width: pw, height: ph)
        cg.concatenate(renderer.frameTransform(for: r))
        renderer.drawStatic(layer, cg, unit: Double(s.viewport.width) / Double(rect.width))
        guard let img = cg.makeImage() else { return nil }
        images[layer] = img
        return img
    }
}
