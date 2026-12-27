// `summit-scene-snap --audit out.json`: raw measures of every scene, as Expedition shows it (1280x820, summit at
// focus 0.5, noon). For each peak: the viewport and the frame -> app-crop mapping, the surfaces (ground lines),
// and every painted item of the mid and fore stages in drawing order (grounds, instances with their frame box,
// metres and foot profile, skyline buildings, towers, art groups), each with the nearer ground it is painted
// over (the depth audit of DepthAuditTests), and the trail at progress 0.05, 0.4 and 0.95. Renders nothing.
// tools/overnight/measures.py turns this into the per-peak report (sizes, floating, layering, trail, detail).
import CoreGraphics
import Foundation
import SummitCore
import SummitScene

enum Audit {
    static func r(_ x: Double) -> Double { (x * 10).rounded() / 10 }
    static func r(_ x: CGFloat) -> Double { r(Double(x)) }
    static func box(_ b: CGRect) -> [Double] { [r(b.minX), r(b.minY), r(b.width), r(b.height)] }

    static func contains(_ poly: [CGPoint], _ p: CGPoint) -> Bool {
        var inside = false
        var j = poly.count - 1
        for i in 0..<poly.count {
            let a = poly[i], b = poly[j]
            if (a.y > p.y) != (b.y > p.y), p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x { inside.toggle() }
            j = i
        }
        return inside
    }

    static func bounds(_ pts: [CGPoint]) -> CGRect {
        guard let f = pts.first else { return .null }
        var b = CGRect(origin: f, size: .zero)
        for p in pts { b = b.union(CGRect(origin: p, size: .zero)) }
        return b
    }

    /// The asset's painted silhouette: its base paths (lit and shade tones are clipped to their material's base,
    /// and may hold big clip rectangles reaching far outside the viewBox; glow only shows at night).
    static func shape(_ a: SceneryAsset) -> CGPath {
        let p = CGMutablePath()
        for l in a.layers where l.tone == .base || l.tone == .line { p.addPath(l.path.cgPath) }
        if p.isEmpty { for l in a.layers where l.tone != .glow { p.addPath(l.path.cgPath) } }
        return p
    }

    /// The lowest painted point of the shape in each of `n` columns across its frame box (nil = empty column).
    static func footProfile(_ i: PlacedInstance, _ path: CGPath, _ fb: CGRect, n: Int = 9) -> [(Double, Double?)] {
        let inv = i.transform.inverted()
        let step = max(0.5, Double(fb.height) / 80)
        var out: [(Double, Double?)] = []
        for c in 0..<n {
            let x = Double(fb.minX) + Double(fb.width) * (0.04 + 0.92 * Double(c) / Double(max(1, n - 1)))
            var y = Double(fb.maxY)
            var hit: Double? = nil
            while y >= Double(fb.minY) {
                if path.contains(CGPoint(x: x, y: y).applying(inv), using: .winding),
                   i.seat.map({ contains($0, CGPoint(x: x, y: y)) }) ?? true { hit = y; break }
                y -= step
            }
            out.append((x, hit))
        }
        return out
    }

    /// A middle-ground house, tree or structure as drawn (the outlines a route can pass behind): its silhouette,
    /// its foot, the ground its art is clipped to, and the nearer middle grounds that cover it.
    struct Standing {
        var path: CGPath
        var box: CGRect
        var foot: CGFloat
        var clip: [CGPoint]?
        var nearer: [[CGPoint]]

        /// True when `q` lies inside the outline, above its foot (by more than `footClear`), inside its clip and
        /// not under a nearer ground: a route point there runs behind the thing.
        func covers(_ q: CGPoint, footClear: CGFloat = 3) -> Bool {
            guard q.y < foot - footClear, box.contains(q), path.contains(q) else { return false }
            if let clip, clip.count > 2, !Audit.contains(clip, q) { return false }
            return !nearer.contains { Audit.contains($0, q) }
        }
    }

    /// The standing outlines of the middle ground: placed trees, houses, structures, city blocks and shrubs
    /// (base + line layers), and town/wood art shapes inked roof, wall or leaf (never meadows, fields or lanes).
    /// Read from the scene as built, so the audit works on any renderer (one that hides the route behind them
    /// or not).
    static func standing(_ s: SceneModel, assets: AssetLibrary) -> [Standing] {
        let grounds: [(Double, [CGPoint], CGRect)] = s.mid.compactMap {
            guard case .ground(let g) = $0.kind, g.polygon.count > 2 else { return nil }
            return ($0.depth, g.polygon, bounds(g.polygon))
        }
        func nearer(_ d: Double, _ b: CGRect) -> [[CGPoint]] { grounds.filter { $0.0 > d && $0.2.intersects(b) }.map(\.1) }
        var out: [Standing] = []
        for item in s.mid {
            switch item.kind {
            case .instance(let i):
                guard ["tree/", "house/", "structure/", "city/", "shrub/"].contains(where: { i.asset.hasPrefix($0) }),
                      let a = assets[i.asset] else { continue }
                let p = CGMutablePath()
                for l in a.layers where l.tone == .base || l.tone == .line { p.addPath(l.path.cgPath, transform: i.transform) }
                if !p.isEmpty {
                    let b = p.boundingBoxOfPath
                    out.append(Standing(path: p, box: b, foot: i.anchor.y, clip: nil, nearer: nearer(item.depth, b)))
                }
            case .art(let g):
                for sh in g.shapes where ["roof.", "wall.", "leaf."].contains(where: { sh.ink.key.hasPrefix($0) }) {
                    for poly in sh.polygons where poly.count > 2 {
                        let p = CGMutablePath()
                        p.addLines(between: poly)
                        p.closeSubpath()
                        let b = p.boundingBoxOfPath
                        out.append(Standing(path: p, box: b, foot: b.maxY, clip: g.clip, nearer: nearer(item.depth, b)))
                    }
                }
            default: continue
            }
        }
        return out
    }

    /// The route's visibility from the line of sight and the scene's ridges alone (the base renderer's trail),
    /// for each point of the scene's route (1 visible, 0 hidden, -1 unknown): a point the renderer hides that is
    /// visible here is hidden by something else (a house or tree it passes behind). Rebuilt from the scene's own
    /// points that come from the route's data (so a route drawn from `routeFrom`, or one with extra hiding, still
    /// matches), with the data's line of sight, shaped against the scene's ridges as the base renderer does.
    static func ridgeVisibility(_ s: SceneModel, _ m: Mountain) -> [Double] {
        let drawn = s.trail.points
        guard drawn.count > 2 else { return [] }
        // the scene's own points (positions as built: the builder may reshape the mountain) that come from the
        // route's data, in order, with the data's line-of-sight flag; points the shaping inserted (ridge
        // crossings) have no data point and are made again by the shaping below
        var base: [TrailModel.Point] = []
        var j = 0
        let data = m.trail.points
        for q in drawn {
            var k = j
            while k < data.count, data[k].t != q.t { k += 1 }
            if k < data.count { var p = q; p.visible = data[k].visible; base.append(p); j = k + 1 }
        }
        let shaped = TrailShaping.shape(base, ridges: s.ridges)
        var out: [Double] = []
        j = 0
        for q in drawn {
            var k = j
            while k < shaped.count, !(shaped[k].t == q.t && shaped[k].point == q.point) { k += 1 }
            if k < shaped.count { out.append(shaped[k].visible ? 1 : 0); j = k + 1 } else { out.append(-1) }
        }
        return out
    }

    /// Per route point: [x, y, drawn (1) or hidden (0), t, drawn under a nearer fore ground (1),
    /// inside a middle-ground standing outline (1), visible by line of sight and ridges alone (1; 0; -1 unknown)].
    static func trail(_ s: SceneModel, _ m: Mountain, assets: AssetLibrary) -> [[Double]] {
        let foreGrounds: [[CGPoint]] = s.fore.compactMap { if case .ground(let g) = $0.kind { return g.polygon } else { return nil } }
        let outlines = standing(s, assets: assets)
        let ridgeVis = ridgeVisibility(s, m)
        return s.trail.points.enumerated().map { n, q in
            let hidden = q.visible && foreGrounds.contains { contains($0, q.point) }
            let behind = outlines.contains { $0.covers(q.point) }
            return [r(q.point.x), r(q.point.y), q.visible ? 1 : 0, (q.t * 1000).rounded() / 1000, hidden ? 1 : 0,
                    behind ? 1 : 0, n < ridgeVis.count ? ridgeVis[n] : -1]
        }
    }

    static func peak(_ m: Mountain, builder: SceneBuilder, assets: AssetLibrary) -> [String: Any] {
        let size = CGSize(width: 1280, height: 820)
        let s = builder.build(mountain: m, progress: 0.4, hour: 12, season: nil, seed: 0, size: size, focusX: 0.5)
        let vb = s.viewport
        let k = max(size.width / vb.width, size.height / vb.height)
        let ox = (size.width - vb.width * k) / 2, oy = (size.height - vb.height * k) / 2
        var out: [String: Any] = [
            "id": m.id, "composed": s.composed, "pxPerMetre": r(s.pxPerMetre * 1000) / 1000, "horizonY": r(s.horizonY),
            "viewport": box(vb), "app": ["scale": Double(k), "ox": Double(ox - vb.minX * k), "oy": Double(oy - vb.minY * k)],
        ]
        out["surfaces"] = s.surfaces.map { sf -> [String: Any] in
            ["name": sf.name, "kind": sf.kind.rawValue, "x": [sf.xRange.lowerBound, sf.xRange.upperBound],
             "bottom": sf.bottom.map { r($0) } as Any, "top": sf.top.map { r($0) }]
        }
        var items: [[String: Any]] = []
        for (stage, list) in [("mid", s.mid), ("fore", s.fore)] {
            var groundAt: [Int: Int] = [:]
            for (n, it) in list.enumerated() { if case .ground(let g) = it.kind, g.surface >= 0 { groundAt[g.surface] = n } }
            /// The nearer ground (drawn before this item, after its own ground) that covers its foot.
            func over(_ n: Int, _ foot: CGPoint, own: Int?) -> String? {
                let start = (own ?? -1) + 1
                if start > n { return "before-own-ground" }
                for h in start..<n {
                    if case .ground(let g) = list[h].kind, h != own, contains(g.polygon, CGPoint(x: foot.x, y: foot.y - 1.5)) {
                        return g.surface >= 0 && g.surface < s.surfaces.count ? s.surfaces[g.surface].name : "ground#\(h)"
                    }
                }
                return nil
            }
            for (n, it) in list.enumerated() {
                var d: [String: Any] = ["stage": stage, "order": n, "depth": r(it.depth)]
                switch it.kind {
                case .ground(let g):
                    d["k"] = "ground"; d["surface"] = g.surface; d["box"] = box(bounds(g.polygon))
                    d["name"] = g.surface >= 0 && g.surface < s.surfaces.count ? s.surfaces[g.surface].name : ""
                    d["ink"] = g.ink ?? g.material
                case .instance(let i):
                    d["k"] = "instance"; d["asset"] = i.asset; d["anchor"] = [r(i.anchor.x), r(i.anchor.y)]
                    d["ppm"] = (i.pxPerMetre * 1000).rounded() / 1000
                    var own: Int? = nil
                    switch i.support {
                    case .ground(let si): d["support"] = si; own = groundAt[si]
                    case .stacked: d["support"] = "stacked"
                    case .water: d["support"] = "water"
                    }
                    if let a = assets[i.asset] {
                        d["akind"] = a.kind; d["heightM"] = a.heightM; d["species"] = a.species ?? ""
                        let path = shape(a)
                        let fb = path.boundingBoxOfPath.applying(i.transform)
                        d["box"] = box(fb)
                        if fb.height >= 4, !a.anchorTop, case .ground = i.support {
                            d["foot"] = footProfile(i, path, fb).map { [r($0.0), $0.1.map { r($0) } as Any] }
                        }
                    }
                    if case .ground = i.support, let o = over(n, i.anchor, own: own) { d["over"] = o }
                case .skyline(let L):
                    d["k"] = "skyline"; d["layer"] = L.index
                    d["buildings"] = L.buildings.map { b -> [String: Any] in
                        let bb = b.box == .zero ? bounds(b.outline) : b.box
                        var e: [String: Any] = ["box": box(bb), "windows": b.windows.count + b.dayWindows.count, "parts": max(1, b.parts.count)]
                        let xs = b.outline.map(\.x)
                        if let maxY = b.outline.map(\.y).max(), let x0 = xs.min(), let x1 = xs.max(),
                           let o = over(n, CGPoint(x: (x0 + x1) / 2, y: maxY - 2), own: nil) { e["over"] = o }
                        return e
                    }
                case .tower(let t):
                    d["k"] = "tower"; d["box"] = [r(t.base.x - t.width / 2), r(t.base.y - t.height), r(t.width), r(t.height)]
                case .art(let g):
                    let polys = g.shapes.flatMap(\.polygons)
                    d["k"] = "art"; d["box"] = box(bounds(polys.flatMap { $0 }))
                    d["polys"] = polys.map { p -> [Double] in
                        let b = bounds(p); return [r(b.midX), r(b.midY), Double(p.count)]
                    }
                    d["windows"] = g.windows.count
                case .patches(let ps):
                    d["k"] = "patches"; d["n"] = ps.count; d["box"] = box(bounds(ps.flatMap(\.polygon)))
                case .flowers(let f):
                    d["k"] = "flowers"; d["n"] = f.items.count; d["box"] = box(bounds(f.items.map(\.point)))
                case .fence(let f):
                    d["k"] = "fence"; d["box"] = box(bounds([f.from, f.to]))
                case .track(let p):
                    d["k"] = "track"; d["box"] = box(bounds(p))
                @unknown default:
                    d["k"] = "other"
                }
                items.append(d)
            }
        }
        out["items"] = items
        var trails: [String: Any] = [:]
        var hikers: [String: Any] = [:]
        for p in [0.05, 0.4, 0.95] {
            let t = builder.build(mountain: m, progress: p, hour: 12, season: nil, seed: 0, size: size, focusX: 0.5)
            trails[String(format: "%.2f", p)] = trail(t, m, assets: assets)
            // the hiker as drawn: [x, y, solid (1) or outlined behind a ridge (0), under a nearer fore ground (1)]
            let fg: [[CGPoint]] = t.fore.compactMap { if case .ground(let g) = $0.kind { return g.polygon } else { return nil } }
            hikers[String(format: "%.2f", p)] = t.trail.hiker.map { h in
                [r(h.x), r(h.y), t.trail.hikerVisible ? 1 : 0, fg.contains { contains($0, h) } ? 1 : 0] } ?? []
        }
        out["trail"] = trails
        out["hiker"] = hikers
        return out
    }

    static func run(_ mountains: [Mountain], builder: SceneBuilder, assets: AssetLibrary, out: URL) throws {
        var peaks: [[String: Any]] = []
        for m in mountains { peaks.append(peak(m, builder: builder, assets: assets)) }
        let data = try JSONSerialization.data(withJSONObject: ["frame": [1600, 900], "app": [1280, 820], "focus": 0.5, "hour": 12, "peaks": peaks],
                                              options: [.sortedKeys])
        try data.write(to: out)
        print("audit: \(peaks.count) peaks -> \(out.path)")
    }
}
