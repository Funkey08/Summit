import CoreGraphics
import Foundation
import SummitCore

// Block-art greens and towns (docs/scene-composition.md, "Greens" and "Towns grown into the land").
// Everything here is drawn as flat, crisp shapes in theme inks: woods built from many packed crowns,
// meadow patches in a few greens, a scrub belt under a crest, groves of hand-cut trees, and a town
// that is one place grown into its ground (lanes first, houses in clusters along them, fields,
// hedges, yards, orchards and big trees in the gaps) instead of a row of house icons.

/// The ground art lies on: a bank, a plain, a foreground crest or a ridge layer.
struct ArtGround {
    var y: (Double) -> Double
    /// The visible region of the ground (art that lies flat on it is clipped to this).
    var clip: [CGPoint]
    /// Depth of the ground itself: art grown into it draws right after it, before nearer grounds.
    var depth: Double
    var stage: BuildContext.Stage
    /// Its colour as an art ink key (`surface:<i>`, `ridge:<i>`).
    var ink: String
    var plain: Plain?
    /// The ground's surface index (nil for a ridge layer).
    var surface: Int? = nil
    /// Where the things standing on it begin, when the ground carries flat things of its own after it (a
    /// plain's patches, road and river, at +1...+3): standing things draw over those, never under them.
    var standBase: Double? = nil

    /// Depth of a thing standing at y on this ground (after the ground, ordered by y among its things).
    func itemDepth(_ yy: Double) -> Double { (standBase ?? depth) + 0.002 + max(0, min(2000, yy)) * 1e-6 }
    /// Depth of something lying flat on it (fields, lanes, patches): before everything standing on it.
    var flatDepth: Double { depth + 0.001 }
    func slope(_ x: Double) -> Double { (y(x + 10) - y(x - 10)) / 20 }
}

/// A tree or house being assembled: shapes in drawing order, plus lit windows.
struct ArtPiece {
    var shapes: [ArtShape] = []
    var windows: [CGRect] = []
    /// The simple look (`artDetail: simple`): flat blocks like the Victoria Peak and Diamond Head skylines.
    /// Detail shapes (windows, trunks, tanks, balconies, hedges) are computed but not kept, so the layout is
    /// the same in both looks.
    var simple = false
    init(simple: Bool = false) { self.simple = simple }
    mutating func add(_ pts: [CGPoint], _ ink: ArtInk, alpha: Double = 1) {
        guard pts.count > 2 else { return }
        shapes.append(ArtShape([pts], ink, alpha: alpha))
    }
    mutating func rect(_ x: Double, _ y: Double, _ w: Double, _ h: Double, _ ink: ArtInk) {
        add([CGPoint(x: x, y: y), CGPoint(x: x + w, y: y), CGPoint(x: x + w, y: y + h), CGPoint(x: x, y: y + h)], ink)
    }
    /// A detail shape: dropped in the simple look.
    mutating func detail(_ pts: [CGPoint], _ ink: ArtInk, alpha: Double = 1) { if !simple { add(pts, ink, alpha: alpha) } }
    mutating func detailRect(_ x: Double, _ y: Double, _ w: Double, _ h: Double, _ ink: ArtInk) { if !simple { rect(x, y, w, h, ink) } }
}

extension BuildContext {
    // MARK: grounds

    /// A ground by name: `ridge:near`, `ridge:<i>`, a bank, a plain or a foreground crest.
    func artGround(_ name: String?) -> ArtGround? {
        guard let name else { return nil }
        if name.hasPrefix("ridge") {
            let tail = name.dropFirst(5).drop { $0 == ":" }
            let i = tail.isEmpty || tail == "near" ? ridges.count - 1 : (tail == "hero" ? peak : Int(tail) ?? ridges.count - 1)
            guard i >= 0, i < ridges.count else { return nil }
            let pts = ridges[i].points
            // the part of the layer no nearer ridge hides: from its line down to the nearest line in front
            var top: [CGPoint] = [], bottom: [CGPoint] = []
            var x = -8.0
            while x <= W + 8 {
                let yt = Geo.yAt(pts, x)
                var yb = H + 10
                for j in (i + 1)..<max(i + 1, ridges.count) { yb = min(yb, Geo.yAt(ridges[j].points, x)) }
                top.append(CGPoint(x: x, y: yt))
                bottom.append(CGPoint(x: x, y: max(yt, yb)))
                x += 4
            }
            return ArtGround(y: { Geo.yAt(pts, $0) }, clip: top + bottom.reversed(), depth: -10_000 + Double(i) * 10,
                             stage: .mid, ink: "ridge:\(i)", plain: nil)
        }
        if let b = banks[name] {
            let line = b.line
            return ArtGround(y: { Geo.yAt(line, $0) }, clip: [CGPoint(x: -40, y: H + 10)] + line + [CGPoint(x: 1640, y: H + 10)],
                             depth: b.depth, stage: b.stage, ink: "surface:\(b.surface)", plain: nil, surface: b.surface)
        }
        if let p = plains[name] {
            let s = surfaces[p.surface]
            let edge = (0..<s.top.count).map { CGPoint(x: Surface.x0 + Double($0) * Surface.step, y: s.top[$0]) }
            return ArtGround(y: { s.topAt($0) }, clip: [CGPoint(x: -40, y: H + 10)] + edge + [CGPoint(x: 1640, y: H + 10)],
                             depth: p.depth, stage: p.stage, ink: "surface:\(p.surface)", plain: p, surface: p.surface,
                             standBase: p.depth + 3.05)
        }
        return nil
    }

    /// y of a point given as `[x, dy]` (below the ground line) or, on a plain, `[x, t]`.
    func artY(_ g: ArtGround, _ x: Double, _ v: Double) -> Double {
        if let p = g.plain { return p.y(v, x) }
        return g.y(x) + v
    }

    /// True when a nearer ground (drawn after this one, in the same stage) covers the point `margin` above y:
    /// a house there would show only its roof over that ground's line, so the town leaves the spot empty.
    /// Grounds on the same surface (a road on a plain) don't count.
    func coveredByNearer(_ g: ArtGround, _ x: Double, _ y: Double, margin: Double) -> Bool {
        guard let si = g.surface else { return false }
        let p = CGPoint(x: x, y: y - max(1, margin))
        for it in (g.stage == .fore ? fore : mid) where it.depth > g.depth + 0.01 {
            guard case .ground(let gs) = it.kind, gs.surface != si, gs.polygon.count > 2 else { continue }
            if Geo.contains(gs.polygon, p) { return true }
        }
        return false
    }

    /// Depth of a town's house or tree at y on its ground; registers the ground as a town's, so the things
    /// standing on it (trees, landmarks) are ordered by y among the houses (see ``orderTownGrounds()``).
    func townDepth(_ g: ArtGround, _ y: Double) -> Double {
        if let si = g.surface { townSurfaces[si] = g.standBase ?? g.depth }
        return g.itemDepth(y)
    }

    /// Things standing on a town's ground draw in the town's order: right after that ground, by y among the
    /// houses (an instance drawn at its own y paints over the houses in front of it). An instance whose foot a
    /// nearer ground covers reads as standing on that nearer ground, so it keeps its own y.
    func orderTownGrounds() {
        guard !townSurfaces.isEmpty else { return }
        func fix(_ list: inout [DepthItem]) {
            let grounds: [(Double, GroundShape)] = list.compactMap { if case .ground(let g) = $0.kind { return ($0.depth, g) } else { return nil } }
            for k in list.indices {
                guard case .instance(let i) = list[k].kind, case .ground(let si) = i.support, let d = townSurfaces[si] else { continue }
                let foot = CGPoint(x: i.anchor.x, y: i.anchor.y - 1)
                if grounds.contains(where: { $0.0 > d + 0.01 && $0.1.surface != si && $0.1.polygon.count > 2 && Geo.contains($0.1.polygon, foot) }) { continue }
                list[k].depth = d + 0.002 + max(0, min(2000, Double(i.anchor.y))) * 1e-6
            }
        }
        fix(&mid)
        fix(&fore)
    }

    func appendArt(_ shapes: [ArtShape], windows: [CGRect] = [], haze: Double, clip: [CGPoint]? = nil, depth: Double, stage: Stage) {
        guard !shapes.isEmpty else { return }
        append(DepthItem(depth: depth, kind: .art(ArtGroup(shapes: shapes, haze: haze, clip: clip, windows: windows))), stage)
    }

    /// A leaf key for this season (`"deep"` or `{"autumn": "aspenGold", "winter": "winterBare"}`).
    func artLeaf(_ v: JSONValue?, _ fallback: String) -> String { seasonalValue(v)?.string ?? fallback }

    /// True in a winter with a winter ground (`winterGround` set: a temperate winter): broadleaf trees stand
    /// bare. Subtropical highland winters (no `winterGround`) keep their leaves.
    var bareWinter: Bool { season == .winter && composition?["winterGround"]?.string != nil }

    /// Leaf keys of trees that keep their leaves in winter (conifers, palms, evergreen broadleaves).
    static let evergreenLeaves: Set<String> = ["conifer", "coniferWinter", "pine", "cedar", "palm", "mango", "olive", "scrub",
                                               "shrub", "acacia", "restio", "rainforest", "kochia"]

    /// True when a tree with this leaf stands bare now (`evergreen` forces leaves on).
    func bareTree(_ leaf: String, evergreen: Bool = false) -> Bool {
        bareWinter && !evergreen && !Self.evergreenLeaves.contains(leaf)
    }

    /// Leaf keys: a key, a list of keys, or a seasonal object of either.
    func leafList(_ v: JSONValue?, _ fallback: String) -> [String] {
        let s = seasonalValue(v)
        if let list = s?.array?.compactMap(\.string), !list.isEmpty { return list }
        if let k = s?.string { return [k] }
        return [fallback]
    }

    /// True when an element is drawn in the simple look: its own `detail: "simple"`, else the composition's
    /// `artDetail: "simple"` (flat blocks like the Victoria Peak and Diamond Head skylines).
    func artSimple(_ e: SceneComposition.Element) -> Bool {
        if let d = e.str("detail") { return d == "simple" }
        return composition?["artDetail"]?.string == "simple"
    }

    /// True when the ground lies under snow this season (the composition's `winterGround: snow`).
    var snowCovered: Bool { season == .winter && composition?["winterGround"]?.string == "snow" }

    // MARK: shapes

    /// A hand-cut rounded blob (crisp, irregular lobes).
    static func blob(_ cx: Double, _ cy: Double, _ rx: Double, _ ry: Double, n: Int = 9, jag: Double = 0.16,
                     _ r: inout SceneRNG) -> [CGPoint] {
        let ph = r.next() * 6.283
        var pts: [CGPoint] = []
        for i in 0..<n {
            let a = ph + Double(i) / Double(n) * 6.283
            let k = 1 + r.range(-jag, jag)
            pts.append(CGPoint(x: cx + cos(a) * rx * k, y: cy + sin(a) * ry * k))
        }
        return Geo.smooth(pts, closed: true, samples: 4)
    }

    /// A band of width w along a polyline (a lane, a hedge): a thin filled shape, never a stroke.
    static func ribbon(_ pts: [CGPoint], _ w: Double) -> [CGPoint] {
        guard pts.count > 1 else { return [] }
        var left: [CGPoint] = [], right: [CGPoint] = []
        for i in 0..<pts.count {
            let a = pts[max(0, i - 1)], b = pts[min(pts.count - 1, i + 1)]
            let dx = Double(b.x - a.x), dy = Double(b.y - a.y)
            let L = max(1e-6, hypot(dx, dy))
            let nx = -dy / L * w / 2, ny = dx / L * w / 2
            left.append(CGPoint(x: Double(pts[i].x) + nx, y: Double(pts[i].y) + ny))
            right.append(CGPoint(x: Double(pts[i].x) - nx, y: Double(pts[i].y) - ny))
        }
        return left + right.reversed()
    }

    /// A broadleaf tree: a short trunk under a crown of two to four lobes, each with a shade side, so no two
    /// trees share a silhouette. `leaf` is a leaf key; `bare` draws a winter crown (thin, see-through).
    func roundTree(_ o: inout ArtPiece, _ x: Double, _ y: Double, _ h: Double, leaf: String, bare: Bool = false,
                   _ r: inout SceneRNG) {
        let cw = h * r.range(0.55, 0.85), ch = h * r.range(0.55, 0.72)
        let cy = y - h + ch / 2
        if h > 10 && (bare || r.chance(0.7)) {
            if bare { o.rect(x - h * 0.025, cy + ch * 0.25, max(0.6, h * 0.05), y - cy - ch * 0.25, ArtInk("M.trunk.0")) }
            else { o.detailRect(x - h * 0.025, cy + ch * 0.25, max(0.6, h * 0.05), y - cy - ch * 0.25, ArtInk("M.trunk.0")) }
        }
        let shift = r.range(-0.07, 0.05)
        let lobes = h < 9 ? 1 : 2 + r.int(3)
        var crowns: [[CGPoint]] = []
        for _ in 0..<lobes {
            let lx = x + (lobes > 1 ? r.range(-0.3, 0.3) * cw : 0)
            let ly = cy + (lobes > 1 ? r.range(-0.2, 0.25) * ch : 0)
            let rx = cw / 2 * (lobes > 1 ? r.range(0.6, 0.8) : 1)
            let ry = ch / 2 * (lobes > 1 ? r.range(0.6, 0.85) : 1)
            let crown = Self.blob(lx, ly, rx, ry, n: 8, jag: 0.18, &r)
            crowns.append(crown)
            if o.simple { continue }
            o.add(crown, ArtInk("leaf.\(leaf).0", shift: shift), alpha: bare ? 0.55 : 1)
            let sx = lx + (lightFromLeft ? rx * 0.15 : -rx * 0.15)
            let shade = crown.filter { (lightFromLeft ? Double($0.x) > sx : Double($0.x) < sx) && Double($0.y) > ly - ry * 0.6 }
            if shade.count > 2 { o.add(shade, ArtInk("leaf.\(leaf).2", shift: shift), alpha: bare ? 0.55 : 1) }
        }
        if o.simple {
            // one crown in two flat tones: the whole silhouette in shade, the lit part on top of it (one clean edge)
            let k = o.shapes.count
            o.shapes.append(ArtShape(crowns, ArtInk("leaf.\(leaf).2", shift: shift), alpha: bare ? 0.55 : 1))
            let dx = (lightFromLeft ? -1.0 : 1.0) * cw * 0.14, dy = -ch * 0.1
            o.shapes.append(ArtShape(crowns.map { $0.map { CGPoint(x: Double($0.x) + dx, y: Double($0.y) + dy) } },
                                     ArtInk("leaf.\(leaf).0", shift: shift), clipTo: k, alpha: bare ? 0.55 : 1))
        }
    }

    /// A birch: a pale trunk and a narrow crown.
    func birchTree(_ o: inout ArtPiece, _ x: Double, _ y: Double, _ h: Double, leaf: String, bare: Bool = false, _ r: inout SceneRNG) {
        let cw = h * 0.36
        if bare { o.rect(x - 0.5, y - h * 0.9, 1.1, h * 0.9, ArtInk("mat.trunkPale")) } else { o.detailRect(x - 0.5, y - h * 0.9, 1.1, h * 0.9, ArtInk("mat.trunkPale")) }
        let crown = Self.blob(x, y - h * 0.62, cw / 2, h * 0.36, n: 8, jag: 0.22, &r)
        o.add(crown, ArtInk("leaf.\(leaf).0"), alpha: bare ? 0.5 : 1)
        let side = crown.filter { lightFromLeft ? Double($0.x) > x + cw * 0.08 : Double($0.x) < x - cw * 0.08 }
        o.add(side, ArtInk("leaf.\(leaf).2"), alpha: bare ? 0.5 : 1)
    }

    /// A Lombardy poplar: a tall flame, widest a third of the way up.
    func poplarTree(_ o: inout ArtPiece, _ x: Double, _ y: Double, _ h: Double, leaf: String, shift: Double = 0, bare: Bool = false,
                    _ r: inout SceneRNG) {
        let w = h * r.range(0.15, 0.2)
        var pts: [CGPoint] = []
        for i in 0..<14 {
            let a = Double(i) / 14 * 6.283
            let yy = sin(a)
            let k = 1 + r.range(-0.1, 0.1)
            let rx = w / 2 * k * (yy > -0.4 ? 1 : 0.75)
            pts.append(CGPoint(x: x + cos(a) * rx, y: y - h * 0.46 + yy * h * 0.5))
        }
        let crown = Geo.smooth(pts, closed: true, samples: 3)
        o.detailRect(x - 0.4, y - h * 0.12, 0.9, h * 0.12, ArtInk("M.trunk.0"))
        o.add(crown, ArtInk("leaf.\(leaf).0", shift: shift), alpha: bare ? 0.5 : 1)
        let side = crown.filter { lightFromLeft ? Double($0.x) > x + w * 0.05 : Double($0.x) < x - w * 0.05 }
        if side.count > 2 { o.add(side, ArtInk("leaf.\(leaf).2", shift: shift), alpha: bare ? 0.5 : 1) }
    }

    /// A conical conifer (fir, Cryptomeria, pine at a distance): three or four stacked tiers, the shade half a
    /// step darker; it keeps its needles in winter.
    func coniferTree(_ o: inout ArtPiece, _ x: Double, _ y: Double, _ h: Double, leaf: String, _ r: inout SceneRNG) {
        let w = h * r.range(0.32, 0.42)
        o.detailRect(x - 0.45, y - h * 0.12, 0.9, h * 0.12, ArtInk("M.trunk.0"))
        let tiers = h < 10 ? 2 : 3 + r.int(2)
        let shift = r.range(-0.05, 0.04)
        for k in 0..<tiers {
            let t0 = Double(k) / Double(tiers)
            let base = y - h * 0.1 - t0 * h * 0.62
            let half = w / 2 * (1 - t0 * 0.62) * r.range(0.9, 1.08)
            let top = base - h * (0.5 - t0 * 0.12)
            let tri = [CGPoint(x: x - half, y: base), CGPoint(x: x + r.range(-0.4, 0.4), y: top), CGPoint(x: x + half, y: base)]
            o.add(tri, ArtInk("leaf.\(leaf).0", shift: shift))
            let sh = lightFromLeft ? [tri[1], tri[2], CGPoint(x: x + half * 0.1, y: base)] : [tri[0], tri[1], CGPoint(x: x - half * 0.1, y: base)]
            o.add(sh, ArtInk("leaf.\(leaf).2", shift: shift))
        }
    }

    /// A low cushion of sage, thyme or heather: a flat blob with its shade side.
    func cushion(_ o: inout ArtPiece, _ x: Double, _ y: Double, _ s: Double, leaf: String, _ r: inout SceneRNG) {
        var blob: [CGPoint] = []
        for i in 0..<8 {
            let a = Double(i) / 8 * 6.283
            blob.append(CGPoint(x: x + cos(a) * s * r.range(0.85, 1.15), y: y - s * 0.4 + sin(a) * s * 0.5))
        }
        o.add(blob, ArtInk("leaf.\(leaf).0"))
        let side = blob.filter { lightFromLeft ? Double($0.x) > x : Double($0.x) < x }.map { CGPoint(x: Double($0.x) + s * 0.25 * (lightFromLeft ? 1 : -1), y: Double($0.y) + 1) }
        o.add(side, ArtInk("leaf.\(leaf).2"))
    }

    // MARK: wood, meadows, scrub, grove

    /// `wood`: a wood of many packed, overlapping crowns filling two or three lobes that lie along the slope,
    /// dense inside and fraying into single trees at the edge: one flat body, a lit rim on the sunny side,
    /// a darker foot. `lobes: [[x, dy, rx, ry], ...]` (dy below the ground line; `[x, t, rx, ry]` on a plain).
    func woodElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        guard let g = artGround(e.str("on")) else { skipped.insert("wood.on"); return }
        let leaf = artLeaf(e["leaf"], "deep")
        let crown = e.num("crown") ?? 10
        let density = e.num("density") ?? 4.2
        let fringe = e.num("fringe") ?? 0.7
        var crowns: [(Double, Double, Double)] = []
        var deepest = 0.0
        for L in e.points("lobes") where L.count >= 4 {
            let cx = L[0], cy = artY(g, cx, L[1]), rx = L[2], ry = L[3]
            let tilt = L.count > 4 ? L[4] : g.slope(cx) * 0.9
            deepest = max(deepest, cy)
            let n = Int(rx * ry / (crown * crown) * density) + 6
            for _ in 0..<n {
                let a = r.range(0, 6.283), d = pow(r.next(), 0.7)
                let x = cx + cos(a) * rx * d
                crowns.append((x, cy + sin(a) * ry * d + (x - cx) * tilt, crown * r.range(0.7, 1.3)))
            }
            for _ in 0..<Int(rx / crown * fringe) {
                let a = r.range(0, 6.283), d = r.range(1.05, 1.35)
                let x = cx + cos(a) * rx * d
                crowns.append((x, cy + sin(a) * ry * d + (x - cx) * tilt, crown * r.range(0.55, 0.85)))
            }
        }
        guard !crowns.isEmpty else { return }
        crowns.sort { $0.1 < $1.1 }
        // `"kind": "conifer"`: a plantation or a fir wood, each crown a narrow spire instead of a round lobe
        let spires = e.str("kind") == "conifer"
        let blobs = crowns.map { c -> [CGPoint] in
            if spires {
                let w = c.2 * r.range(0.36, 0.48), hgt = c.2 * r.range(1.3, 1.7), x = c.0, y = c.1 + c.2 * 0.3
                return [CGPoint(x: x - w, y: y), CGPoint(x: x - w * 0.55, y: y - hgt * 0.45), CGPoint(x: x - w * 0.7, y: y - hgt * 0.42),
                        CGPoint(x: x + r.range(-0.3, 0.3), y: y - hgt), CGPoint(x: x + w * 0.7, y: y - hgt * 0.42),
                        CGPoint(x: x + w * 0.55, y: y - hgt * 0.45), CGPoint(x: x + w, y: y)]
            }
            return Self.blob(c.0, c.1 - c.2 * 0.5, c.2 * 0.62, c.2 * 0.55, n: 9, jag: 0.12, &r)
        }
        let dx = lightFromLeft ? 1.8 : -1.8
        let body = blobs.map { $0.map { CGPoint(x: Double($0.x) + dx, y: Double($0.y) + 1.6) } }
        let foot = zip(blobs, crowns).map { b, c in b.map { CGPoint(x: Double($0.x) + dx * 0.3, y: Double($0.y) + c.2 * 0.55) } }
        let shapes = [ArtShape(blobs, ArtInk("leaf.\(leaf).1")),
                      ArtShape(body, ArtInk("leaf.\(leaf).0"), clipTo: 0),
                      ArtShape(foot, ArtInk("leaf.\(leaf).2"), clipTo: 0)]
        appendArt(shapes, haze: e.num("haze") ?? 0, depth: g.itemDepth(deepest), stage: g.stage)
    }

    /// `meadows`: irregular patches lying along the slope in a few greens, so no slope is one flat colour.
    /// `patches: [[x, dy, rx, ry, kind], ...]`; kind `hay` (warm, light), `pasture` (cool), `rough` (deep),
    /// `dry`, `green` (irrigated) or an ink key. Each is the ground's own colour moved toward that tone, so it
    /// keeps its place at every hour. Under winter snow they are left out.
    func meadowsElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        guard let g = artGround(e.str("on")) else { skipped.insert("meadows.on"); return }
        if snowCovered && e.bool("winter") != true { return }
        var shapes: [ArtShape] = []
        for P in e["patches"]?.array ?? [] {
            guard let a = P.array, a.count >= 4, let x = a[0].number, let dy = a[1].number, let rx = a[2].number, let ry = a[3].number
            else { continue }
            let kind = a.count > 4 ? (a[4].string ?? "hay") : "hay"
            let amt = a.count > 5 ? a[5].number : nil
            let ink: ArtInk
            switch kind {
            case "hay": ink = ArtInk(g.ink, mix: "mat.field", amt ?? 0.28, shift: 0.02)
            case "pasture": ink = ArtInk(g.ink, mix: "leaf.deep.0", amt ?? 0.25)
            case "rough": ink = ArtInk(g.ink, mix: "leaf.deep.2", amt ?? 0.25)
            case "dry": ink = ArtInk(g.ink, mix: "mat.dry", amt ?? 0.3)
            case "green": ink = ArtInk(g.ink, mix: "leaf.fresh.0", amt ?? 0.35)
            default: ink = ArtInk(g.ink, mix: kind, amt ?? 0.3)
            }
            let cy = artY(g, x, dy)
            let tilt = a.count > 6 ? (a[6].number ?? 0) : g.slope(x) * 0.8
            var pts: [CGPoint] = []
            let p1 = r.range(0, 6.28), p2 = r.range(0, 6.28)
            for i in 0..<14 {
                let t = Double(i) / 14 * 6.283
                let k = 1 + 0.22 * sin(2 * t + p1) + 0.12 * sin(3 * t + p2)
                let px = x + cos(t) * rx * k
                let py = cy + sin(t) * ry * k * (sin(t) > 0 ? 1.25 : 0.85)
                pts.append(CGPoint(x: px, y: py + (px - x) * tilt))
            }
            shapes.append(ArtShape([Geo.smooth(pts, closed: true, samples: 3)], ink))
        }
        appendArt(shapes, haze: e.num("haze") ?? 0, clip: g.clip, depth: g.flatDepth, stage: g.stage)
    }

    /// `plan`: flat built shapes lying on a ground (pools, basins, paved courts, brick terraces), given in frame
    /// coordinates `[[x, y], ...]` in drawing order: `{"on": "gardens", "shapes": [{"ink": "water", "points": [...]}]}`.
    /// They draw right after the ground, before anything standing on it, clipped to its visible part; a generator
    /// works out the perspective (tools/scenes/sigiriya_garden.py).
    func planElement(_ e: SceneComposition.Element) {
        guard let g = artGround(e.str("on")) else { skipped.insert("plan.on"); return }
        var shapes: [ArtShape] = []
        for sh in e["shapes"]?.array ?? [] {
            let poly = (sh["points"]?.array ?? []).compactMap { v -> CGPoint? in
                guard let a = v.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
                return CGPoint(x: x, y: y)
            }
            guard poly.count > 2, let key = seasonalValue(sh["ink"])?.string else { continue }
            let ink: ArtInk
            if let m = sh["mix"]?.array, m.count >= 2, let k = m[0].string, let a = m[1].number {
                ink = ArtInk(key, mix: k == "ground" ? g.ink : k, a, shift: sh["shift"]?.number ?? 0)
            } else {
                ink = ArtInk(key == "ground" ? g.ink : key, shift: sh["shift"]?.number ?? 0)
            }
            shapes.append(ArtShape([poly], ink))
        }
        appendArt(shapes, haze: e.num("haze") ?? 0, clip: g.clip, depth: g.flatDepth + 0.0008, stage: g.stage)
    }

    /// The outward normal faces up for a clockwise outline in y-down screen coordinates.
    static func isClockwise(_ p: [CGPoint]) -> Bool {
        var s = 0.0
        for i in 0..<p.count {
            let a = p[i], b = p[(i + 1) % p.count]
            s += Double(b.x - a.x) * Double(b.y + a.y)
        }
        return s < 0
    }

    /// Replaces the upward- and sideways-facing parts of a closed outline with a run of rounded crowns of
    /// varied width and height (4 points each); the foot stays smooth.
    static func crowned(_ outline: [CGPoint], size: Double, _ r: inout SceneRNG) -> [CGPoint] {
        var out: [CGPoint] = []
        let pts = outline + [outline[0]]
        for k in 0..<(pts.count - 1) {
            let x0 = Double(pts[k].x), y0 = Double(pts[k].y), x1 = Double(pts[k + 1].x), y1 = Double(pts[k + 1].y)
            let L = hypot(x1 - x0, y1 - y0)
            guard L > 1e-6 else { continue }
            let nx = (y1 - y0) / L, ny = -(x1 - x0) / L
            if ny > 0.35 { out.append(pts[k]); continue }
            var t = 0.0
            while t < L {
                let w = size * r.range(0.6, 1.4), hgt = w * r.range(0.35, 0.6)
                let a = t / L, b = min(1, (t + w) / L)
                let ax = x0 + (x1 - x0) * a, ay = y0 + (y1 - y0) * a, bx = x0 + (x1 - x0) * b, by = y0 + (y1 - y0) * b
                for u in [0.0, 0.2, 0.5, 0.8] {
                    let bulge = pow(sin(.pi * u), 0.8) * hgt
                    out.append(CGPoint(x: ax + (bx - ax) * u + nx * bulge, y: ay + (by - ay) * u + ny * bulge))
                }
                t += w
            }
        }
        return out
    }

    /// `scrub`: a belt of shrubs (rhododendron, juniper) just under a crest, its top a run of small crowns.
    /// `from`/`to` x, `top`/`bottom` below the ground line, `crown`, `leaf`.
    func scrubElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        guard let g = artGround(e.str("on")) else { skipped.insert("scrub.on"); return }
        let x0 = e.num("from") ?? 0, x1 = e.num("to") ?? 300
        let top = e.num("top") ?? 9, bottom = e.num("bottom") ?? 22
        var band: [CGPoint] = []
        var x = x0
        while x < x1 { band.append(CGPoint(x: x, y: g.y(x) + top + 4 * sin(x / 37))); x += 6 }
        x = x1 - 6
        while x > x0 { band.append(CGPoint(x: x, y: g.y(x) + bottom + 6 * sin(x / 23))); x -= 6 }
        guard band.count > 4 else { return }
        if !Self.isClockwise(band) { band.reverse() }
        let leaf = artLeaf(e["leaf"], "scrub")
        let shape = Self.crowned(band, size: e.num("crown") ?? 6, &r)
        appendArt([ArtShape([shape], ArtInk("leaf.\(leaf).0", shift: e.num("shift") ?? -0.03))], haze: e.num("haze") ?? 0,
                  clip: g.clip, depth: g.flatDepth + 0.0005, stage: g.stage)
    }

    /// `grove`: small groups of hand-cut trees. `at: [[x, dy, n], ...]`, `kind` (`round`, `birch`, `poplar`,
    /// `cushion`), `h: [min, max]`, `spread: [sx, sy]` (gaussian), `leaf` (a key, a list, or seasonal).
    func groveElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        guard let g = artGround(e.str("on")) else { skipped.insert("grove.on"); return }
        let kind = e.str("kind") ?? "round"
        let (h0, h1) = e.pair("h") ?? (12, 20)
        let (sx, sy) = e.pair("spread") ?? (10, 3)
        let leaves = leafList(e["leaf"], kind == "cushion" ? "olive" : "deep")
        let evergreen = e.bool("evergreen") ?? false
        for A in e.points("at") where A.count >= 3 {
            var o = ArtPiece(simple: artSimple(e))
            var pts: [(Double, Double)] = []
            for _ in 0..<Int(A[2]) {
                let x = A[0] + r.gauss() * sx
                pts.append((x, artY(g, x, A[1]) + r.gauss() * sy))
            }
            pts.sort { $0.1 < $1.1 }
            for (x, y) in pts {
                let h = r.range(h0, h1)
                let leaf0 = r.pick(leaves)
                let bare = kind != "cushion" && kind != "conifer" && bareTree(leaf0, evergreen: evergreen)
                let leaf = bare ? "winterBare" : leaf0
                switch kind {
                case "birch": birchTree(&o, x, y, h, leaf: leaf, bare: bare, &r)
                case "poplar": poplarTree(&o, x, y, h, leaf: leaf, bare: bare, &r)
                case "conifer": coniferTree(&o, x, y, h, leaf: leaf0, &r)
                case "cushion": cushion(&o, x, y, h, leaf: leaf, &r)
                default: roundTree(&o, x, y, h, leaf: leaf, bare: bare, &r)
                }
            }
            let yb = pts.map(\.1).max() ?? g.y(A[0])
            appendArt(o.shapes, haze: e.num("haze") ?? 0, depth: g.itemDepth(yb), stage: g.stage)
        }
    }
}
