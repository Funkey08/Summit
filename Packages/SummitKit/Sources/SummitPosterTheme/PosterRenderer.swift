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
            drawHeadlamps(cg, t, unit: unit)
            if showsTrail { drawTrail(cg, unit: unit) }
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

    func skyBand(at y: Double) -> RGB {
        let tones = skyTones()
        let hz = scene.horizonY
        let top = hz - 470
        let cuts = [0, 0.34, 0.52, 0.66, 0.77, 0.86, 0.93]
        var c = tones[0]
        for (i, cut) in cuts.enumerated() where y >= top + (hz - top) * cut { c = tones[i] }
        return c
    }

    func skyTones() -> [RGB] {
        let s = (0..<4).map { palette.ink("sky\($0)") }
        return [s[0], s[0].mix(s[1], 0.5), s[1], s[1].mix(s[2], 0.5), s[2], s[2].mix(s[3], 0.5), s[3]]
    }

    func drawSky(_ cg: CGContext) {
        let tones = skyTones()
        let hz = scene.horizonY
        let top = hz - 470
        let cuts = [0, 0.34, 0.52, 0.66, 0.77, 0.86, 0.93]
        for (i, c) in tones.enumerated() {
            let y = i == 0 ? -10 : top + (hz - top) * cuts[i]
            cg.setFillColor(c.cgColor)
            cg.fill(CGRect(x: -10, y: y, width: W + 20, height: H + 20 - y))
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

    func drawRidge(_ cg: CGContext, _ r: RidgeLayer, filter: ((RGB) -> RGB)? = nil) {
        let f = filter ?? { $0 }
        let sil = silhouette(r.points)
        let cols = ridgeColors(r)
        cg.addPath(sil)
        cg.setFillColor(f(cols.base).cgColor)
        cg.fillPath()
        cg.saveGState()
        cg.addPath(sil)
        cg.clip()
        for p in r.facets { fill(cg, p, f(cols.facet)) }
        for p in r.faces { fill(cg, p, f(cols.face)) }
        for b in r.bands {
            let col = palette.material(b.material, haze: b.haze)
            cg.saveGState()
            cg.addLines(between: b.polygon)
            cg.closePath()
            cg.clip()
            cg.setFillColor(f(col).cgColor)
            cg.fill(CGRect(x: -10, y: -10, width: W + 20, height: H + 20))
            for p in r.faces { fill(cg, p, f(col.darken(0.17))) }
            cg.restoreGState()
        }
        if !r.snow.isEmpty {
            let s0 = palette.ink("snow0"), s1 = palette.ink("snow1")
            let near = r.role == .near
            for sh in r.snow { fill(cg, sh, f(near ? s0.mix(s1, 0.15) : s0)) }
            if !r.faces.isEmpty {
                cg.saveGState()
                cg.addPath(polyPath(r.faces))
                cg.clip()
                for sh in r.snow { fill(cg, sh, f(s1)) }
                cg.restoreGState()
            }
        }
        cg.restoreGState()
    }

    // MARK: landscape items

    func drawItem(_ cg: CGContext, _ item: DepthItem, unit: Double, filter: ((RGB) -> RGB)? = nil) {
        let f = filter ?? { $0 }
        switch item.kind {
        case .ground(let g):
            var c = g.ink.map { inkColor($0) } ?? palette.material(g.material, haze: g.haze)
            if let (k, a) = g.inkMix { c = c.mix(inkColor(k), a) }
            if g.ink != nil && g.haze > 0 { c = c.mix(palette.ink("haze"), g.haze * (1 - 0.5 * palette.night)) }
            if g.shade > 0 { c = c.darken(g.shade) }
            fill(cg, g.polygon, f(c))
            if let lip = g.lip {
                let lit = c.lighten(0.06).mix(palette.ink("sun"), 0.16 * (1 - palette.night))
                fill(cg, lip, f(lit))
            }
        case .instance(let i):
            drawInstance(cg, i, unit: unit, filter: filter)
        case .patches(let ps):
            for p in ps {
                let parts = p.role.split(separator: ".").map(String.init)
                let idx = Int(parts.last ?? "0") ?? 0
                if parts.first == "mat", parts.count == 3 {
                    let c = palette.material(parts[1])
                    let shift = [0.07, -0.06, 0.12, -0.1][idx % 4]
                    fill(cg, p.polygon, f(shift > 0 ? c.lighten(shift).mix(palette.ink("sun"), 0.05 * (1 - palette.night)) : c.darken(-shift)))
                } else {
                    fill(cg, p.polygon, f(palette.ink("field\(idx)")))
                }
            }
        case .flowers(let bed):
            drawFlowers(cg, bed, filter: f)
        case .tower(let tb):
            drawTower(cg, tb, filter: f)
        case .skyline(let layer):
            drawSkyline(cg, layer, filter: f)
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
            cg.restoreGState()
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
            drawRidge(cg, scene.ridges[i], filter: { $0.mix(water, 0.36) })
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
        if w.reflect {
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
        cg.setFillColor(palette.ink("lamp").alpha(0.95).cgColor)
        let s = max(1.4, 2.2 * unit)
        for (i, p) in scene.headlamps.enumerated() {
            if t > 0 && sin(t * 0.7 + Double(i) * 1.7) < -0.6 { continue }
            cg.fill(CGRect(x: Double(p.x) - s / 2, y: Double(p.y) - s / 2, width: s, height: s))
        }
    }

    // MARK: trail and hiker

    static let accent = RGB(hex: "#ff6b3d")

    func drawTrail(_ cg: CGContext, unit px: Double) {
        let tr = scene.trail
        let label = palette.ink("label")
        let pts = tr.points
        guard !pts.isEmpty else { return }
        cg.saveGState()
        cg.setLineCap(.round)
        cg.setLineJoin(.round)
        // the route behind ridges: sparse dots
        cg.setFillColor(label.alpha(0.4).cgColor)
        var i = 0
        while i < pts.count {
            if !pts[i].visible { cg.fill(CGRect(x: Double(pts[i].point.x) - 0.8 * px, y: Double(pts[i].point.y) - 0.8 * px, width: 1.6 * px, height: 1.6 * px)) }
            i += 2
        }
        func runs(_ upto: Double) -> CGPath {
            let p = CGMutablePath()
            var pen = false
            for (k, q) in pts.enumerated() {
                if q.t > upto {
                    if pen, k > 0, pts[k - 1].visible, q.visible, let h = tr.hiker { p.addLine(to: h) }
                    break
                }
                if !q.visible { pen = false; continue }
                if pen { p.addLine(to: q.point) } else { p.move(to: q.point); pen = true }
            }
            return p
        }
        cg.setStrokeColor(label.alpha(0.72).cgColor)
        cg.setLineWidth(1.4 * px)
        cg.setLineDash(phase: 0, lengths: [2.5 * px, 3.5 * px])
        cg.addPath(runs(1.01))
        cg.strokePath()
        cg.setLineDash(phase: 0, lengths: [])
        cg.setStrokeColor(Self.accent.cgColor)
        cg.setLineWidth(2.2 * px)
        cg.addPath(runs(tr.progress))
        cg.strokePath()
        // camps: little tents
        let tent = 4.2 * px
        for c in tr.camps where c.visible {
            let x = Double(c.point.x), y = Double(c.point.y)
            fill(cg, [CGPoint(x: x - tent, y: y), CGPoint(x: x, y: y - tent * 1.5), CGPoint(x: x + tent, y: y)], c.reached ? Self.accent : label.alpha(0.8))
        }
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
