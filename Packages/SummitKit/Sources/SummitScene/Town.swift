import CoreGraphics
import Foundation
import SummitCore

// `town`: a village or town drawn as one place grown into its ground (docs/scene-composition.md,
// "Towns grown into the land"). Two layouts:
//
// - `slope`: a mountain village on a hillside (Gergeti). The fields are laid first, as strips on the
//   hill's contours with hedgerows between them; then lanes along the contours and a road climbing
//   the hill; houses gather in 2-D clusters along the lanes (big in the core, single farmsteads at the
//   edge), neighbours sharing roof colours; yards, stone walls, walnuts, orchards and birches fill the
//   gaps and half hide the houses.
// - `grid`: a town on a plain seen in perspective (Doğubayazıt, Metepec): field plots and streets run to
//   a vanishing point; the town has an irregular, fraying edge with fields reaching in; flat-roofed
//   blocks with tanks and solar heaters, garden lots with fruit trees, poplars in windbreaks and over
//   the roofs, a double avenue of poplars and minarets.
//
// Lengths of the art (house sizes, jitters) are in the board's view units times `size` (frame units per
// view unit, default 1); positions (contours, lanes, rows, the edge) are frame coordinates.

extension BuildContext {
    struct Weighted {
        var items: [(ArtInk, Double)]
        init(_ v: JSONValue?, _ fallback: [(String, Double)]) {
            var out: [(ArtInk, Double)] = []
            for e in v?.array ?? [] {
                guard let a = e.array, let k = a.first?.string else { continue }
                let w = a.count > 1 ? (a[1].number ?? 1) : 1
                let shift = a.count > 2 ? (a[2].number ?? 0) : 0
                // [key, weight, shift, mixKey, amount]
                let mix = a.count > 4 ? a[3].string : nil
                out.append((ArtInk(k, mix: mix, mix == nil ? 0 : (a[4].number ?? 0), shift: shift), w))
            }
            items = out.isEmpty ? fallback.map { (ArtInk($0.0), $0.1) } : out
        }
        init(items: [(ArtInk, Double)]) { self.items = items }
        /// `ground` in a key stands for the colour of the ground the town lies on.
        func on(_ g: ArtGround) -> Weighted {
            Weighted(items: items.map { ($0.0.key == "ground" ? ArtInk(g.ink, mix: $0.0.mix, $0.0.amount, shift: $0.0.shift) : $0.0, $0.1) })
        }
        func pick(_ r: inout SceneRNG) -> ArtInk {
            let tot = items.reduce(0) { $0 + $1.1 }
            var u = r.next() * tot
            for (v, w) in items { u -= w; if u <= 0 { return v } }
            return items.last!.0
        }
    }

    func townElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        guard let g = artGround(e.str("on")) else { skipped.insert("town.on"); return }
        if e.str("layout") == "grid" { gridTown(e, g, &r) } else { slopeTown(e, g, &r) }
    }

    /// The leaf keys of a town's trees this season.
    func townLeaf(_ e: SceneComposition.Element, _ name: String, _ fallback: String) -> String {
        seasonalValue(e["trees"]?[name])?.string ?? fallback
    }

    // MARK: slope village

    func slopeTown(_ e: SceneComposition.Element, _ g: ArtGround, _ r: inout SceneRNG) {
        let S = e.num("size") ?? 1
        let haze = (e.num("haze") ?? 0.06) + (artSimple(e) ? 0.03 : 0)
        let winter = bareWinter
        let snow = snowCovered
        let axis = e["contour"]?["axis"]?.number ?? 640
        let bowTable: [(Double, Double)] = (e["contour"]?["bow"]?.array ?? []).compactMap { v in
            guard let a = v.array, a.count >= 2, let c = a[0].number, let b = a[1].number else { return nil }
            return (c, b)
        }.sorted { $0.0 < $1.0 }
        func bow(_ c: Double) -> Double {
            guard let f = bowTable.first, let l = bowTable.last else { return 0.0001 }
            if c <= f.0 { return f.1 }
            if c >= l.0 { return l.1 }
            for k in 1..<bowTable.count where c <= bowTable[k].0 {
                let a = bowTable[k - 1], b = bowTable[k]
                return a.1 + (b.1 - a.1) * (c - a.0) / max(1e-6, b.0 - a.0)
            }
            return l.1
        }
        /// A contour of the hill: lowest under its axis, rising toward its flanks.
        func cont(_ c: Double, _ x: Double) -> Double { c - bow(c) * (x - axis) * (x - axis) }
        let hill = g.y
        let walls = Weighted(e["walls"], [("wall.stone.0", 3), ("wall.stone.1", 1.4), ("wall.cream.0", 0.9), ("wall.concrete.0", 0.8)])
        var roofSets: [Weighted] = (e["roofSets"]?.array ?? []).map { Weighted($0, [("roof.tin.0", 1)]) }
        if roofSets.isEmpty { roofSets = [Weighted(nil, [("roof.tin.0", 3), ("roof.rust.0", 1)])] }
        let winterRoofs = Weighted(e["winterRoofs"], [("snow", 5), ("roof.rust.0", 0.6), ("roof.green.0", 0.4)])
        let walnut = townLeaf(e, "walnut", "deep"), fruit = townLeaf(e, "fruit", "green"), birch = townLeaf(e, "birch", "fresh")
        let evergreen = e["trees"]?["evergreen"]?.bool ?? false
        func seasonLeaf(_ k: String) -> String { bareTree(k, evergreen: evergreen) ? "winterBare" : k }
        let leafOf: [String: String] = ["walnut": seasonLeaf(walnut), "fruit": seasonLeaf(fruit), "birch": seasonLeaf(birch)]
        // `"trees": false` (a treeless hamlet: the Altiplano, Tibet, a polar station), or a share of the usual trees
        let treesOn = e["trees"]?.bool ?? true
        let treeShare = treesOn ? (e.num("treeShare") ?? 1) : 0
        let flatShare = e.num("flat") ?? 0
        let flatRoofs = Weighted(e["flatRoofs"], [("mat.soil", 1)]).on(g)
        let simple = artSimple(e)
        let lights = (e.num("lights") ?? 0.22) * (simple ? 0.6 : 1)

        // ---- the infield: strips on the hill's contours, hedgerows between them
        var flat = ArtPiece(simple: simple)
        var hedgeTrees: [(String, Double, Double, Double)] = []
        if let F = e["fields"]?.object {
            let c0 = F["from"]?.number ?? 700, c1 = F["to"]?.number ?? 800
            let (s0, s1) = (F["step"]?.array).flatMap { a in a.count >= 2 ? (a[0].number ?? 9, a[1].number ?? 16) : nil } ?? (8 * S, 15 * S)
            let xr = F["x"]?.array?.compactMap(\.number) ?? [500, 1060]
            let tones = Weighted(F["tones"], []).on(g)
            let toneList: [ArtInk] = tones.items.isEmpty
                ? [ArtInk(g.ink, mix: "mat.field", 0.12), ArtInk(g.ink, mix: "leaf.deep.0", 0.08), ArtInk(g.ink, mix: "mat.field", 0.25),
                   ArtInk(g.ink, mix: "mat.field", 0.06), ArtInk(g.ink, mix: "mat.field", 0.36), ArtInk(g.ink, mix: "mat.field", 0.18)]
                : tones.items.map(\.0)
            var levels: [Double] = []
            var c = c0
            while c < c1 { levels.append(c); c += r.range(s0, s1) }
            var hedges: [[CGPoint]] = []
            for li in 0..<max(0, levels.count - 1) {
                let ca = levels[li], cb = levels[li + 1]
                var x = xr[0] + r.range(-30, 30) * S + Double(li) * 6 * S
                let xEnd = (xr.count > 1 ? xr[1] : 1060) - Double(li) * 4 * S + r.range(-30, 30) * S
                while x < xEnd {
                    let w = r.range(28, 85) * S
                    let xa = x, xb = min(x + w, xEnd)
                    let edge = min(xa - xr[0], xEnd - xb)
                    // the infield frays into the open hillside toward its ends
                    if r.chance(edge < 60 * S ? 0.55 : 0.12) { x += w; continue }
                    let lean = r.range(-6, 6) * S
                    let top = (0...8).map { i -> CGPoint in
                        let xx = xa + Double(i) * (xb - xa) / 8
                        return CGPoint(x: xx, y: max(cont(ca, xx), hill(xx) + 4 * S))
                    }
                    let bot = (0...8).map { i -> CGPoint in
                        let xx = xb - Double(i) * (xb - xa) / 8
                        return CGPoint(x: xx + lean * 0.3, y: max(cont(cb, xx), hill(xx) + 4 * S))
                    }
                    let hgt = (bot.map { Double($0.y) }.max() ?? 0) - (top.map { Double($0.y) }.min() ?? 0)
                    if hgt < 3 * S { x += w; continue }
                    let tone = r.pick(toneList)
                    if !snow { flat.add(top + bot, tone) }
                    if r.chance(0.45) { hedges.append(bot.reversed()) }
                    if r.chance(0.35) { hedges.append([top[0], bot[bot.count - 1]]) }
                    x += w
                }
            }
            for hd in hedges {
                flat.detail(Self.ribbon(hd, 0.9 * S), ArtInk("leaf.\(leafOf["walnut"]!).0", mix: g.ink, 0.45))
                if r.chance(0.3) {
                    let p = hd[r.int(hd.count)]
                    for _ in 0..<(1 + r.int(3)) {
                        hedgeTrees.append(("walnut", Double(p.x) + r.range(-6, 6) * S, Double(p.y) + r.range(0, 2) * S, r.range(6, 10) * S))
                    }
                }
            }
        }

        // ---- lanes first: the village grows along them
        var lanes: [[CGPoint]] = []
        for L in e["lanes"]?.array ?? [] {
            guard let a = L.array?.compactMap(\.number), a.count >= 3 else { continue }
            var pts: [CGPoint] = []
            var x = a[1]
            while x <= a[2] { pts.append(CGPoint(x: x, y: cont(a[0], x))); x += 15 * S }
            if pts.count > 2 { lanes.append(Geo.smooth(pts, closed: false, samples: 3)) }
        }
        let roadPts = e.points("road").map { CGPoint(x: $0[0], y: $0[1]) }
        let road = roadPts.count > 2 ? Geo.smooth(roadPts, closed: false, samples: 6) : []
        let laneInk = ArtInk("mat.dry", mix: "wall.concrete.0", 0.35, shift: -0.04)
        for ln in lanes { flat.detail(Self.ribbon(ln, 1.5 * S), snow ? ArtInk("snow", shift: -0.06) : laneInk) }
        if !road.isEmpty { flat.add(Self.ribbon(road, 2.6 * S), snow ? ArtInk("snow", shift: -0.08) : ArtInk("mat.dry", mix: "wall.concrete.0", 0.45)) }

        // ---- clusters of houses along each lane, both sides; gardens, orchards and big trees in the gaps
        let cores: [[Double]] = e.points("cores")
        func core(_ x: Double, _ y: Double) -> Double {
            var d = 0.0
            for c in cores where c.count >= 4 { d += (c.count > 4 ? c[4] : 1) * exp(-pow((x - c[0]) / c[2], 2) - pow((y - c[1]) / c[3], 2)) }
            return min(1, d)
        }
        struct House { var x: Double; var yb: Double; var w: Double; var roofs: Int }
        var houses: [House] = []
        var trees: [(String, Double, Double, Double)] = hedgeTrees
        var yards: [(Double, Double, Double, Bool)] = []
        var stoneWalls: [(Double, Double, Double)] = []
        var lines = lanes
        if !road.isEmpty {
            let xr = e["roadHouses"]?.array?.compactMap(\.number) ?? [Double(road[0].x), Double(road[road.count - 1].x)]
            var pts: [CGPoint] = []
            var x = xr[0]
            while x <= (xr.count > 1 ? xr[1] : xr[0]) { pts.append(CGPoint(x: x, y: Geo.yAt(road, x))); x += 12 * S }
            if pts.count > 2 { lines.append(Geo.smooth(pts, closed: false, samples: 3)) }
        }
        for line in lines {
            let x0 = Double(line[0].x), x1 = Double(line[line.count - 1].x)
            var x = x0 + r.range(0, 20) * S
            while x < x1 {
                let y = Geo.yAt(line, x)
                let d = core(x, y)
                let n = max(1, Int(2 + 6 * d + r.gauss() * 1.3))
                // the simple look: about half as many houses, each half again as wide (one roof over a row of homes)
                let nHouses = simple ? max(1, (n + 1) / 2) : n
                let sideUp = r.chance(0.55)
                let rs = r.int(roofSets.count)
                let span = (7 + Double(n) * 6.5) * S
                let mid = x + span / 2
                var members: [(Double, Double, Double)] = []
                var tries = 0
                while members.count < nHouses && tries < n * 30 {
                    tries += 1
                    let w = r.range(8.5, 15) * S * (r.chance(0.2) ? 1.15 : 1) * (simple ? 1.55 : 1)
                    let hx = mid + r.gauss() * span / 3.2 - w / 2
                    let base = Geo.yAt(line, hx + w / 2)
                    let yb = base + (sideUp ? -3 : 7) * S + r.gauss() * 4.5 * S
                    if members.contains(where: { abs(hx - $0.0) < (w + $0.2) / 2 * 0.72 && abs(yb - $0.1) < 5 * S }) { continue }
                    if yb < hill(hx + w / 2) + 6 * S { continue }   // never above the hill's line
                    members.append((hx, yb, w))
                }
                for m in members { houses.append(House(x: m.0, yb: m.1, w: m.2, roofs: rs)) }
                if members.isEmpty { x += span + r.range(10, 26) * S; continue }   // no room here: no yard, no trees
                let cx = x + span
                yards.append((x, cx, Geo.yAt(line, mid), sideUp))
                if !sideUp && n >= 3 { stoneWalls.append((x + span * 0.15, cx - span * 0.1, Geo.yAt(line, mid) + 9.5 * S)) }
                for _ in 0..<(r.int(3) + (n > 4 ? 1 : 0)) {
                    trees.append(("walnut", mid + r.gauss() * span / 3, Geo.yAt(line, mid) + r.range(-6, 4) * S, r.range(18, 30) * S))
                }
                let gap = r.range(10, 26) * S + (1 - d) * r.range(15, 60) * S
                let gsel = r.next()
                let gx = cx + gap / 2
                let gy = Geo.yAt(line, min(gx, x1)) + r.range(-2, 8) * S
                if gsel < 0.45 {
                    for _ in 0..<(1 + r.int(3)) { trees.append(("walnut", gx + r.range(-gap / 3, gap / 3), gy + r.range(-2, 6) * S, r.range(20, 34) * S)) }
                } else if gsel < 0.6 {
                    for _ in 0..<(3 + r.int(4)) { trees.append(("fruit", gx + r.range(-gap / 2.4, gap / 2.4), gy + r.range(-3, 6) * S, r.range(7, 10) * S)) }
                } else if gsel < 0.8 {
                    trees.append(("birch", gx + r.range(-4, 4) * S, gy + 2 * S, r.range(16, 24) * S))
                    trees.append(("birch", gx + r.range(4, 9) * S, gy + 3 * S, r.range(13, 20) * S))
                }
                x = cx + gap
            }
        }
        // farmsteads off the lanes: a house and a tree on the open slope between
        if let F = e["farmsteads"]?.object {
            let xr = F["x"]?.array?.compactMap(\.number) ?? [500, 1050]
            let cr = F["c"]?.array?.compactMap(\.number) ?? [770, 870]
            for _ in 0..<Int(F["n"]?.number ?? 10) {
                let fx = r.range(xr[0], xr.count > 1 ? xr[1] : xr[0])
                let fy = cont(r.range(cr[0], cr.count > 1 ? cr[1] : cr[0]), fx)
                if fy < hill(fx) + 10 * S { continue }
                houses.append(House(x: fx, yb: fy, w: r.range(9, 12) * S, roofs: r.int(roofSets.count)))
                trees.append(("walnut", fx + r.range(-14, 18) * S, fy + 4 * S, r.range(14, 20) * S))
            }
        }
        // yards: a trodden, warmer ground under each cluster
        for (xa, xb, y, up) in yards where !snow {
            flat.detail(Self.blob((xa + xb) / 2, up ? y - 2 * S : y + 6 * S, (xb - xa) / 2 + 6 * S, 7 * S, n: 8, jag: 0.25, &r),
                     ArtInk(g.ink, mix: "mat.soil", 0.22))
        }
        appendArt(flat.shapes, haze: haze, clip: g.clip, depth: g.flatDepth, stage: g.stage)

        // ---- houses, walls and trees, far to near
        for h in houses {
            var o = ArtPiece(simple: simple)
            let roof = winter && snow ? winterRoofs.pick(&r) : roofSets[h.roofs].pick(&r)
            let flatRoof = flatShare > 0 && r.chance(flatShare) ? (snow ? ArtInk("snow", shift: -0.04) : flatRoofs.pick(&r)) : nil
            slopeHouse(&o, h.x, h.yb, h.w, wall: walls.pick(&r), roof: roof, flat: flatRoof, S: S, lights: lights, &r)
            // a house whose walls a nearer ground hides would show as a roof alone: leave the spot empty
            if coveredByNearer(g, h.x + h.w / 2, h.yb, margin: h.w * 0.2) { continue }
            appendArt(o.shapes, windows: o.windows, haze: haze, depth: townDepth(g, h.yb), stage: g.stage)
        }
        for (xa, xb, y) in stoneWalls where !simple {
            var o = ArtPiece()
            o.rect(xa, y - 1.6 * S, xb - xa, 2.2 * S, ArtInk("wall.stone.0", shift: -0.08))
            o.rect(xa, y + 0.4 * S, xb - xa, 0.7 * S, ArtInk("wall.stone.2", shift: -0.2))
            appendArt(o.shapes, haze: haze, depth: townDepth(g, y + 0.2), stage: g.stage)
        }
        var tr = SceneRNG("town-trees", UInt32(e.num("seed") ?? 0))
        let hedgeCount = hedgeTrees.count
        var sr = SceneRNG("town-simple-trees", UInt32(e.num("seed") ?? 0))
        for (i, (kind, x, y, h)) in trees.enumerated() where (treeShare >= 1 || tr.chance(treeShare)) && !(simple && i < hedgeCount)
            && !(simple && (kind == "fruit" || !sr.chance(0.5))) {
            var o = ArtPiece(simple: simple)
            let leaf = leafOf[kind] ?? walnut
            let bare = leaf == "winterBare"
            if kind == "birch" { birchTree(&o, x, y, h, leaf: leaf, bare: bare, &r) } else { roundTree(&o, x, y, h, leaf: leaf, bare: bare, &r) }
            appendArt(o.shapes, haze: haze, depth: townDepth(g, y), stage: g.stage)
        }
    }

    /// A mountain house: stone or plastered walls, a shallow tin hip or gable roof, sometimes a wooden
    /// balcony or a lean-to barn; a front face, a narrow side face and the roof.
    func slopeHouse(_ o: inout ArtPiece, _ x: Double, _ yb: Double, _ w: Double, wall: ArtInk, roof: ArtInk, flat: ArtInk? = nil, S: Double,
                    lights: Double = 0.22, _ r: inout SceneRNG) {
        let storeys = r.chance(0.55) ? 2 : 1
        let wh = w * (storeys == 1 ? 0.42 : 0.62) * r.range(0.9, 1.1)
        let rh = w * r.range(0.2, 0.3)
        // the side face, usually away from the light
        let away = r.chance(0.8)
        let side = o.simple ? 0 : w * r.range(0.18, 0.3) * ((away == lightFromLeft) ? 1 : -1)
        let top = yb - wh
        o.add([CGPoint(x: x, y: yb), CGPoint(x: x, y: top), CGPoint(x: x + w, y: top), CGPoint(x: x + w, y: yb)], wall)
        let shaded = (side > 0) == lightFromLeft
        let sideInk = ArtInk(wall.key, shift: shaded ? -0.24 : 0.1)
        if o.simple {
            // the skyline's shading: one shaded strip on the side away from the light, no side face
            let sw = w * 0.26
            o.rect(lightFromLeft ? x + w - sw : x, top, sw, wh, ArtInk(wall.key, shift: wall.shift - 0.14))
        } else if side > 0 {
            o.add([CGPoint(x: x + w, y: yb), CGPoint(x: x + w, y: top), CGPoint(x: x + w + side, y: top - side * 0.35),
                   CGPoint(x: x + w + side, y: yb - side * 0.35)], sideInk)
        } else {
            o.add([CGPoint(x: x, y: yb), CGPoint(x: x, y: top), CGPoint(x: x + side, y: top + side * 0.35),
                   CGPoint(x: x + side, y: yb + side * 0.35)], sideInk)
        }
        let roofDark = ArtInk(roof.key, shift: roof.shift - 0.25)
        let eave = max(0.6, w * 0.08)
        // the roof is built with the side face on the right, then mirrored about the house when the side face is
        // on the left, so the roof always covers the side face's top (it once showed a bare wall there)
        let sx = abs(side)
        let flip = side < 0
        func P(_ px: Double, _ py: Double) -> CGPoint { CGPoint(x: flip ? 2 * x + w - px : px, y: py) }
        if let flat {         // a flat earth or concrete roof seen a little from above, with its parapet lip
            let d = max(0.8, w * 0.12)
            o.add([P(x, top), P(x + w, top), P(x + w + sx, top - d - sx * 0.35), P(x + sx * 0.2, top - d)], flat)
            o.detailRect(x - 0.3, top - max(0.6, 0.9 * S), w + 0.6, max(0.6, 0.9 * S), ArtInk(wall.key, shift: wall.shift + 0.08))
        } else if r.chance(0.62) {   // hip
            let ri = w * r.range(0.22, 0.34)
            o.add([P(x - eave, top + 0.6), P(x + ri, top - rh), P(x + w + sx - ri * 0.6, top - rh - sx * 0.35),
                   P(x + w + sx + eave, top + 0.6 - sx * 0.35)], roof)
            o.add([P(x + w + sx - ri * 0.6, top - rh - sx * 0.35), P(x + w + sx + eave, top + 0.6 - sx * 0.35),
                   P(x + w - 0.2, top + 0.6)], roofDark)
        } else {              // gable end toward us; the roof's long slope runs back over the side face
            o.add([P(x + w / 2, top - rh * 1.5), P(x + w + eave, top + 0.8), P(x + w + eave + sx, top + 0.8 - sx * 0.35),
                   P(x + w / 2 + sx, top - rh * 1.5 - sx * 0.35)], roofDark)
            o.add([P(x - eave, top + 0.8), P(x + w / 2, top - rh * 1.5), P(x + w + eave, top + 0.8)], roof)
            o.add([P(x + w / 2, top - rh * 1.5), P(x + w + eave, top + 0.8), P(x + w / 2 + w * 0.12, top + 0.8)], roofDark)
            o.detail([P(x + w * 0.2, top + 0.6), P(x + w / 2, top - rh * 1.2), P(x + w * 0.8, top + 0.6)],
                  ArtInk(wall.key, shift: -0.05))
        }
        // windows and a balcony, only where there is room; a few lit at night
        if w > 9 * S {
            let n = 1 + Int(w / (7 * S))
            for f in 0..<storeys {
                let fy = yb - wh * (0.32 + 0.45 * Double(f)) - 1 * S
                for i in 0..<n where r.chance(0.7) {
                    let wx = x + w * (Double(i) + 0.5) / Double(n) + r.range(-0.6, 0.6) * S - 0.7 * S
                    o.detailRect(wx, fy, 1.4 * S, 1.9 * S, ArtInk("M.opening.0"))
                    if r.chance(lights) { o.windows.append(Self.litWindow(wx, fy, 1.4 * S, 1.9 * S)) }
                }
            }
            if storeys == 2 && r.chance(0.35) { o.detailRect(x + w * 0.15, yb - wh * 0.55, w * 0.6, 1.1 * S, ArtInk("M.trunk.1")) }
        } else if r.chance(min(1, lights * 1.4)) {
            o.windows.append(Self.litWindow(x + w * r.range(0.2, 0.7), yb - wh * 0.5, 1.4 * S, 1.8 * S))
        }
        // a lean-to barn on the side
        if r.chance(0.22) {
            let bw = w * 0.5, bh = wh * 0.45
            let bx = r.chance(0.5) ? x - bw + 0.5 + min(0, side) : x + w + max(0, side) - 0.5
            o.detail([CGPoint(x: bx, y: yb), CGPoint(x: bx, y: yb - bh), CGPoint(x: bx + bw, y: yb - bh), CGPoint(x: bx + bw, y: yb)],
                  ArtInk("M.trunk.1", mix: "wall.stone.0", 0.45))
            o.detail([CGPoint(x: bx - 0.6, y: yb - bh + 0.5), CGPoint(x: bx - 0.6, y: yb - bh - 1.6 * S), CGPoint(x: bx + bw + 0.6, y: yb - bh - 0.6 * S),
                   CGPoint(x: bx + bw + 0.6, y: yb - bh + 0.5)], r.chance(0.6) ? ArtInk("roof.rust.0") : ArtInk("roof.tin.2"))
        }
    }

    /// A lit window, never smaller than about two frame units, so a far village still shows its lights.
    static func litWindow(_ x: Double, _ y: Double, _ w: Double, _ h: Double) -> CGRect {
        let ww = max(1.8, w), hh = max(2.1, h)
        return CGRect(x: x - (ww - w) / 2, y: y - (hh - h) / 2, width: ww, height: hh)
    }

    // MARK: grid town on a plain

    func gridTown(_ e: SceneComposition.Element, _ g: ArtGround, _ r: inout SceneRNG) {
        let S = e.num("size") ?? 1
        let HY = e.num("horizon") ?? 650
        let VX = e.num("vanish") ?? 800
        let unit = e.num("unit") ?? 228
        let winter = bareWinter
        let snow = snowCovered
        func f(_ y: Double) -> Double { max(0.02, (y - HY) / unit) }
        let colW = (e.num("column") ?? 150) * S
        let edgePts = e.points("edge").map { CGPoint(x: $0[0], y: $0[1]) }.sorted { $0.x < $1.x }
        func edge(_ x: Double) -> Double { edgePts.isEmpty ? HY + 40 : Geo.yAt(edgePts, x) }
        // the town's near edge (where the fields begin again toward the viewer); none = to the frame bottom
        let nearPts = e.points("nearEdge").map { CGPoint(x: $0[0], y: $0[1]) }.sorted { $0.x < $1.x }
        func nearEdge(_ x: Double) -> Double { nearPts.isEmpty ? H + 100 : Geo.yAt(nearPts, x) }
        func inTown(_ x: Double, _ y: Double) -> Bool { y >= edge(x) - 4 * S && y <= nearEdge(x) + 4 * S }
        // open squares in front of a church: no blocks, a few trees
        let plazas = e.points("plazas").filter { $0.count >= 4 }
        func inPlaza(_ x: Double, _ y: Double) -> Bool { plazas.contains { pow((x - $0[0]) / $0[2], 2) + pow((y - $0[1]) / $0[3], 2) < 1 } }
        let floorTable = e["floors"]?.array?.compactMap(\.number).map { Int($0) } ?? [1, 2, 2, 2, 3, 3, 3, 4, 5]
        let heaterShare = e.num("heaters") ?? 0.55
        let tankInk = ArtInk(e.str("tank") ?? "wall.concrete.2")
        let tallKind = e.str("tall") ?? "poplar"
        let rows = e["rows"]?.array?.compactMap(\.number) ?? []
        guard rows.count > 2 else { skipped.insert("town.rows"); return }
        let fieldsTo = e.num("fieldsTo") ?? rows[rows.count / 2]
        let bottom = e.num("bottom") ?? H + 10
        let xs = e["x"]?.array?.compactMap(\.number) ?? [-40, 1640]
        let fieldInks = Weighted(e["fields"], [("ground", 2), ("mat.farm", 1), ("mat.field", 1)]).on(g).items.map(\.0)
        let walls = Weighted(e["walls"], [("wall.concrete.0", 3), ("wall.cream.0", 1.8), ("wall.stone.1", 1.2), ("wall.concrete.1", 1)])
        let flatRoofs = Weighted(e["flatRoofs"], [("wall.concrete.1", 1), ("wall.stone.1", 1), ("wall.concrete.2", 1), ("wall.stone.0", 1)])
        let pitched = Weighted(e["pitchedRoofs"], [("roof.tin.0", 3), ("roof.tin.2", 1), ("roof.rust.0", 1)])
        let flatShare = e.num("flat") ?? 0.68
        let poplarLeaves = leafList(e["trees"]?["poplar"], "deep")
        let treeLeaves = leafList(e["trees"]?["garden"], "green")
        let evergreen = e["trees"]?["evergreen"]?.bool ?? false
        // tree controls: `"trees": false` (none), `gardens` (share of garden lots, 0.24), `tallShare` (share of the tall
        // trees in windbreaks, lots and back gardens, 1), `treeScale` (their size, 1)
        let treesOn = e["trees"]?.bool ?? true
        let gardens = treesOn ? (e.num("gardens") ?? 0.24) : 0
        let tallShare = treesOn ? (e.num("tallShare") ?? 1) : 0
        let treeScale = e.num("treeScale") ?? 1
        let lights = (e.num("lights") ?? 0.2) * (artSimple(e) ? 0.6 : 1)
        let ruins = e.bool("ruins") ?? false
        let roofMax = e.num("roofMax")
        let simple = artSimple(e)
        // the town's ground: a dusty key, or (`"ground": "mat.dry"`) the plain's own colour moved toward it
        let townGround = e["ground"]?.string.map { ArtInk(g.ink, mix: $0, e.num("groundMix") ?? 0.45) }
            ?? ArtInk("mat.dry", mix: "wall.concrete.0", 0.4, shift: -0.08)
        let streetInk = ArtInk("mat.dry", mix: "wall.concrete.0", 0.55)

        // ---- the plain the town made: field plots in perspective
        var flat = ArtPiece(simple: simple)
        if !snow {
            for i in 0..<(rows.count - 1) where rows[i] < fieldsTo {
                let y0 = rows[i], y1 = rows[i + 1]
                for k in -14..<16 {
                    let xa0 = VX + Double(k) * colW * f(y0), xb0 = VX + Double(k + 1) * colW * f(y0)
                    let xa1 = VX + Double(k) * colW * f(y1), xb1 = VX + Double(k + 1) * colW * f(y1)
                    if xb1 < xs[0] || xa1 > xs[1] { continue }
                    if inTown((xa0 + xb1) / 2, (y0 + y1) / 2) { continue }   // inside the town
                    flat.add([CGPoint(x: xa0, y: y0), CGPoint(x: xb0, y: y0), CGPoint(x: xb1, y: y1), CGPoint(x: xa1, y: y1)], r.pick(fieldInks))
                }
            }
        }
        // the town's ground: trodden and dusty, with its streets running to the vanishing point
        var tg: [CGPoint] = [], tn: [CGPoint] = []
        var x = xs[0]
        while x <= xs[1] {
            tg.append(CGPoint(x: x, y: edge(x) - 3 * S))
            tn.append(CGPoint(x: x, y: max(edge(x) - 3 * S, min(bottom, nearEdge(x) + 3 * S))))
            x += 10
        }
        flat.add(tg + tn.reversed(), snow ? ArtInk("snow", shift: -0.04) : townGround)
        let streets = e["streets"]?.array?.compactMap(\.number) ?? [-9, -6, -4, -2.4, -1, 0.3, 1.6, 3, 4.6, 6.5, 9]
        for k in streets {
            // a street is drawn only inside the town: one ribbon per unbroken run
            var runs: [[CGPoint]] = [[]]
            var y = rows[0]
            while y < bottom {
                let sx = VX + k * colW * f(y) + (abs(k) > 3 ? 6 * S * sin(y / 30 + k) : 0)
                if inTown(sx, y) { runs[runs.count - 1].append(CGPoint(x: sx, y: y)) } else if !runs[runs.count - 1].isEmpty { runs.append([]) }
                y += 3
            }
            for pts in runs where pts.count > 2 {
                flat.add(Self.ribbon(pts, max(0.8, 2.2 * f(Double(pts[pts.count - 1].y))) * S), snow ? ArtInk("snow", shift: -0.1) : streetInk)
            }
        }
        appendArt(flat.shapes, haze: 0.04, clip: g.clip, depth: g.flatDepth, stage: g.stage)

        // the simple look keeps fewer garden lots
        let gardenShare = simple ? gardens * 0.4 : gardens
        // ---- what stands: blocks, garden trees and poplars, far to near
        enum Thing { case block(Double, Double, Double, Double), tree(Double, Double), poplar(Double, Double), minaret(Double, Double, Double) }
        var items: [(Double, Thing)] = []
        for (kk, yb) in ((e["windbreaks"]?.array ?? []).compactMap { $0.array?.compactMap(\.number) }.filter { $0.count >= 3 }.map { ($0[0], $0) }) {
            var y = yb[1]
            while y < yb[2] {
                items.append((y, .poplar(VX + kk * colW * f(y) + r.range(-1, 1) * S, y)))
                y += (2.2 + 6 * f(y)) * S
            }
        }
        for i in 0..<(rows.count - 1) {
            let y1 = rows[i + 1]
            for k in -14..<16 {
                let xa = VX + Double(k) * colW * f(y1), xb = VX + Double(k + 1) * colW * f(y1)
                if xb < xs[0] - 20 || xa > xs[1] + 20 { continue }
                let mid = (xa + xb) / 2
                if y1 < edge(mid) + 2 * S || y1 > nearEdge(mid) { continue }
                if inPlaza(mid, y1) {
                    if treesOn {
                        for _ in 0..<(1 + r.int(3)) { let yy = y1 - r.range(0, 6) * f(y1) * S; items.append((yy, .tree(r.range(xa, xb), yy))) }
                    }
                    continue
                }
                let fy = f(y1)
                let fray = min(y1 - edge(mid), nearEdge(mid) - y1) / (24 * S)   // the edge of town thins out into single houses and gardens
                if r.next() < (gardenShare > 0 ? gardenShare + max(0, 0.35 - fray * 0.3) * gardenShare / 0.24 : -1) {
                    // a garden lot: fruit trees, a stand of poplars, perhaps a house at the back
                    for _ in 0..<(simple ? 1 + r.int(2) : 2 + r.int(4)) { let yy = y1 - r.range(0, 6) * fy * S; items.append((yy, .tree(r.range(xa, xb), yy))) }
                    let gx = r.range(xa, xb)
                    for _ in 0..<(2 + r.int(5)) {
                        let py = y1 - r.range(4, 9) * fy * S
                        items.append((py, .poplar(gx + r.range(-10, 10) * fy * S, py)))
                    }
                    if r.chance(0.5) {
                        let yy = y1 - 9 * fy * S
                        items.append((yy, .block(r.range(xa, max(xa, xb - 16 * fy * S)), yy, 16 * fy * S, 16 * fy * S)))
                    }
                    continue
                }
                var bx = xa + 2.4 * fy * S
                // the simple look: neighbouring lots merge into one wider block (2-4 lots), like a skyline's buildings
                var run: (x: Double, w: Double, h: Double)? = nil
                var runLeft = 0
                while bx < xb - 2 * fy * S {
                    let w = r.range(14, 28) * fy * S * (r.chance(0.15) ? 1.35 : 1)
                    if bx + w > xb - 2.4 * fy * S { break }
                    if inPlaza(bx + w / 2, y1) { bx += w; continue }
                    if r.chance(min(0.92, 0.3 + fray * 0.6)) {
                        let floors = Double(r.pick(floorTable) + ((r.chance(0.05) && !ruins) ? 2 : 0))
                        let h = floors * 8.5 * fy * S * r.range(0.92, 1.08)
                        if simple {
                            if let q = run, runLeft > 0, bx - (q.x + q.w) < 3 * fy * S {
                                let nw = bx + w - q.x
                                run = (q.x, nw, (q.h * q.w + h * w) / (q.w + w))
                                runLeft -= 1
                            } else {
                                if let q = run { items.append((y1, .block(q.x, y1, q.w, q.h))) }
                                run = (bx, w, h); runLeft = 1 + r.int(3)
                            }
                        } else {
                            items.append((y1 + r.range(-0.6, 0.6), .block(bx, y1, w, h)))
                        }
                    } else if treesOn && r.chance(simple ? 0.25 : 0.7) {
                        items.append((y1, .tree(bx + w / 2, y1)))
                    }
                    bx += w + (simple && runLeft > 0 ? 0 : r.range(0, 2.5) * fy * S)
                }
                if let q = run { items.append((y1, .block(q.x, y1, q.w, q.h))) }
                // back gardens behind the street front: poplars rise over the roofs
                for _ in 0..<r.pick([0, 1, 1, 2, 3]) {
                    let py = y1 - r.range(5, 12) * fy * S
                    items.append((py, .poplar(r.range(xa, xb), py)))
                }
            }
        }
        // a few outlying houses and gardens in the fields beyond the edge
        for _ in 0..<Int(e.num("outlying") ?? 14) {
            let ox = r.range(xs[0], xs[1])
            let oy = edge(ox) - r.range(4, 22) * S
            // only beyond a visible far edge (an edge pushed below the rows to cut the town into villages has none)
            if oy < rows[0] + 4 * S || oy > rows[rows.count - 1] { continue }
            let fy = f(oy)
            items.append((oy, .block(ox, oy, r.range(14, 22) * fy * S, r.range(14, 22) * fy * S)))
            for _ in 0..<(1 + r.int(3)) { items.append((oy - 1, .poplar(ox + r.range(-8, 20) * fy * S, oy - 1))) }
        }
        // the main avenue: a double line of poplars
        if let av = e["avenue"]?.array?.compactMap(\.number), av.count >= 3 {
            var y = av[1]
            while y < av[2] {
                for s in [-1.0, 1.0] { items.append((y, .poplar(VX + (av[0] * colW + s * (av.count > 3 ? av[3] : 14) * S) * f(y), y))) }
                y += (3 + 9 * f(y)) * S
            }
        }
        for m in e.points("minarets") where m.count >= 3 { items.append((m[1], .minaret(m[0], m[1], m[2]))) }
        let tallKept = tallShare * (simple ? 0.3 : 1)
        if tallKept < 1 {
            var tr = SceneRNG("town-tall", UInt32(e.num("seed") ?? 0))
            items = items.filter { if case .poplar = $0.1 { return tr.chance(tallKept) } else { return true } }
        }
        if simple {
            // the simple look keeps about half the scattered garden trees
            var gr = SceneRNG("town-simple-gardens", UInt32(e.num("seed") ?? 0))
            items = items.filter { if case .tree = $0.1 { return gr.chance(0.5) } else { return true } }
        }
        items.sort { $0.0 < $1.0 }
        let mapHaze: (Double) -> Double = { y in max(0, 0.28 - 0.3 * f(y)) + (simple ? 0.05 : 0) }
        for (y, thing) in items {
            var o = ArtPiece(simple: simple)
            switch thing {
            case .block(let bx, let yb, let w, let h):
                gridBlock(&o, bx, yb, w, h, f: f(yb), HY: HY, VX: VX, S: S, wall: walls.pick(&r), flatRoof: flatRoofs.pick(&r),
                          pitched: pitched.pick(&r), flatShare: flatShare, snow: snow, heaters: heaterShare, tank: tankInk,
                          lights: lights, ruins: ruins ? g.ink : nil, roofMax: roofMax, &r)
            case .tree(let tx, let ty):
                let k = r.pick(treeLeaves), bare = bareTree(k, evergreen: evergreen)
                roundTree(&o, tx, ty, (26 * f(ty) + 3) * S * treeScale, leaf: bare ? "winterBare" : k, bare: bare, &r)
            case .poplar(let px, let py) where tallKind == "conifer":
                coniferTree(&o, px, py, (40 * f(py) + 5) * S * treeScale, leaf: r.pick(poplarLeaves), &r)
            case .poplar(let px, let py) where tallKind == "round":
                let k = r.pick(poplarLeaves), bare = bareTree(k, evergreen: evergreen)
                roundTree(&o, px, py, (34 * f(py) + 4) * S * treeScale, leaf: bare ? "winterBare" : k, bare: bare, &r)
            case .poplar(let px, let py):
                let k = r.pick(poplarLeaves), bare = bareTree(k, evergreen: evergreen)
                poplarTree(&o, px, py, ((62 + r.range(-12, 14)) * f(py) + 6) * S * treeScale, leaf: bare ? "winterBare" : k,
                           shift: r.range(-0.06, 0.06), bare: bare, &r)
            case .minaret(let mx, let my, let mh):
                minaretArt(&o, mx, my, mh)
            }
            if case .block(let bx, let yb, let w, let h) = thing, coveredByNearer(g, bx + w / 2, yb, margin: h * 0.3) { continue }
            appendArt(o.shapes, windows: o.windows, haze: mapHaze(y), depth: townDepth(g, y), stage: g.stage)
        }
    }

    /// A town block: flat facades, the side face toward the street's vanishing point hidden, a flat concrete
    /// roof (weathered greys and beiges, a parapet lip, tanks and solar heaters) or a tin hip roof; sparse
    /// windows by floor, never a grid.
    func gridBlock(_ o: inout ArtPiece, _ x: Double, _ yb: Double, _ w: Double, _ h: Double, f: Double, HY: Double, VX: Double, S: Double,
                   wall: ArtInk, flatRoof: ArtInk, pitched: ArtInk, flatShare: Double, snow: Bool, heaters: Double = 0.55,
                   tank: ArtInk = ArtInk("wall.concrete.2"), lights: Double = 0.2, ruins: String? = nil, roofMax: Double? = nil,
                   _ r: inout SceneRNG) {
        let top = yb - h
        let depth = 0.1 * (top - HY)
        // the receding side runs toward the vanishing point, foreshortened: never longer than the facade is wide
        let toVP = max(-0.8 * w, min(0.8 * w, (VX - (x + w / 2)) / max(1, yb - HY) * depth)) / max(0.01, depth)
        o.add([CGPoint(x: x, y: yb), CGPoint(x: x, y: top), CGPoint(x: x + w, y: top), CGPoint(x: x + w, y: yb)], wall)
        if o.simple {
            // the simple look: flat facades with no receding side and one shaded strip away from the light,
            // like the Victoria Peak skyline
            if ruins == nil {
                let sw = min(w * 0.3, max(w * 0.22, 6 * f * S))
                o.rect(lightFromLeft ? x + w - sw : x, top, sw, h, ArtInk(wall.key, shift: wall.shift - 0.14))
            }
        } else if x + w < VX {
            let sx = x + w
            o.add([CGPoint(x: sx, y: yb), CGPoint(x: sx, y: top), CGPoint(x: sx + toVP * depth, y: top - depth), CGPoint(x: sx + toVP * depth, y: yb - depth)],
                  ArtInk(wall.key, shift: wall.shift + (lightFromLeft ? (o.simple ? -0.1 : -0.2) : (o.simple ? 0.04 : 0.08))))
        } else if x > VX {
            o.add([CGPoint(x: x, y: yb), CGPoint(x: x, y: top), CGPoint(x: x + toVP * depth, y: top - depth), CGPoint(x: x + toVP * depth, y: yb - depth)],
                  ArtInk(wall.key, shift: wall.shift + (lightFromLeft ? (o.simple ? 0.04 : 0.08) : (o.simple ? -0.1 : -0.2))))
        }
        let tl = CGPoint(x: x, y: top), tr = CGPoint(x: x + w, y: top)
        let bl = CGPoint(x: x + toVP * depth, y: top - depth), br = CGPoint(x: x + w + toVP * depth, y: top - depth)
        if let ground = ruins {
            // roofless walls: the grass shows inside, a lit wall top, a shaded inner wall; no windows, tanks or lights
            o.add([tl, tr, br, bl], ArtInk(ground, mix: "leaf.green.0", 0.25, shift: -0.06))
            let lip = max(0.5, 1.1 * f) * S
            o.add([tl, tr, CGPoint(x: tr.x, y: Double(tr.y) - lip), CGPoint(x: tl.x, y: Double(tl.y) - lip)], ArtInk(wall.key, shift: wall.shift + 0.1))
            o.add([bl, br, CGPoint(x: br.x, y: Double(br.y) + lip * 0.7), CGPoint(x: bl.x, y: Double(bl.y) + lip * 0.7)],
                  ArtInk(wall.key, shift: wall.shift - 0.12))
            return
        }
        if r.next() * 0.97 < flatShare {
            // the simple look: the roof a step lighter than its own walls, so each block reads as one calm mass
            o.add([tl, tr, br, bl], snow ? ArtInk("snow", shift: -0.04) : (o.simple ? ArtInk(wall.key, shift: wall.shift + 0.07) : flatRoof))
            let lip = max(0.5, 1.3 * f) * S
            o.detail([tl, tr, CGPoint(x: tr.x, y: Double(tr.y) - lip), CGPoint(x: tl.x, y: Double(tl.y) - lip)], ArtInk(wall.key, shift: wall.shift + 0.12))
            if w > 6 * S && !snow {
                for _ in 0..<r.int(4) {
                    let u = r.range(0.1, 0.8), v = r.range(0.2, 0.8)
                    let px = Double(tl.x) + Double(tr.x - tl.x) * u + Double(bl.x - tl.x) * v
                    let py = Double(tl.y) + Double(bl.y - tl.y) * v
                    let s = max(0.8 * S, w * r.range(0.08, 0.14))
                    if r.chance(heaters) {   // a solar water heater: a dark tilted panel with its tank
                        o.detail([CGPoint(x: px, y: py), CGPoint(x: px + s * 1.6, y: py), CGPoint(x: px + s * 1.4, y: py - s * 0.9), CGPoint(x: px - 0.2, y: py - s * 0.9)],
                              ArtInk("roof.dark.0"))
                        o.detailRect(px, py - s * 1.3, s * 1.4, max(0.6, s * 0.4), ArtInk("wall.white.1"))
                    } else {
                        o.detailRect(px, py - s, s, s, tank)
                    }
                }
            }
        } else {
            let rh = min(depth * 0.9 + (o.simple ? min(w, 24 * f * S) : w) * 0.15, roofMax ?? .infinity)
            let m = CGPoint(x: (Double(tl.x) + Double(br.x)) / 2, y: (Double(tl.y) + Double(br.y)) / 2 - rh)
            let roof = snow ? ArtInk("snow") : pitched
            o.add([tl, tr, CGPoint(x: Double(m.x) + w * 0.2, y: m.y), CGPoint(x: Double(m.x) - w * 0.2, y: m.y)], roof)
            o.add([tr, br, CGPoint(x: Double(m.x) + w * 0.2, y: m.y)], ArtInk(roof.key, shift: roof.shift - 0.22))
            o.detail([tl, bl, CGPoint(x: Double(m.x) - w * 0.2, y: m.y)], ArtInk(roof.key, shift: roof.shift + 0.1))
        }
        // windows: sparse, by floors
        if f > 0.32 {
            let floors = max(1, Int(h / (8.5 * f * S)))
            for fl in 0..<floors {
                let fy = yb - (Double(fl) + 0.55) * h / Double(floors) - 1.2 * f * S
                let n = max(1, Int(w / (7 * f * S)))
                for i in 0..<n where r.chance(0.62) {
                    let wx = x + (Double(i) + 0.3 + r.range(-0.08, 0.08)) * w / Double(n)
                    let rect = CGRect(x: wx, y: fy, width: (2.0 * f + 0.6) * S, height: (2.6 * f + 0.6) * S)
                    o.detailRect(rect.minX, rect.minY, rect.width, rect.height, ArtInk("wall.concrete.2", shift: -0.4))
                    if r.chance(lights) { o.windows.append(Self.litWindow(rect.minX, rect.minY, rect.width, rect.height)) }
                }
            }
        } else if r.chance(0.5) {
            o.windows.append(Self.litWindow(x + w * r.range(0.2, 0.7), yb - h * r.range(0.3, 0.7), (1.2 + f) * S, (1.4 + f) * S))
        }
    }

    /// A slim minaret: a tapering white shaft, a balcony ring, a grey cone.
    func minaretArt(_ o: inout ArtPiece, _ x: Double, _ yb: Double, _ h: Double) {
        let w = h * 0.07
        o.add([CGPoint(x: x - w, y: yb), CGPoint(x: x - w * 0.8, y: yb - h * 0.82), CGPoint(x: x + w * 0.8, y: yb - h * 0.82), CGPoint(x: x + w, y: yb)],
              ArtInk("wall.white.1"))
        let sx = lightFromLeft ? 1.0 : -1.0
        o.add([CGPoint(x: x + w * 0.1 * sx, y: yb), CGPoint(x: x + w * 0.1 * sx, y: yb - h * 0.82), CGPoint(x: x + w * 0.8 * sx, y: yb - h * 0.82),
               CGPoint(x: x + w * sx, y: yb)], ArtInk("wall.stone.1"))
        o.rect(x - w * 1.5, yb - h * 0.68, w * 3, max(0.8, h * 0.025), ArtInk("wall.stone.1"))
        o.add([CGPoint(x: x - w * 0.8, y: yb - h * 0.82), CGPoint(x: x, y: yb - h), CGPoint(x: x + w * 0.8, y: yb - h * 0.82)], ArtInk("roof.grey.0"))
    }
}
