import CoreGraphics
import Foundation
import SummitCore

extension LandscapeFeature {
    func num(_ k: String) -> Double? { fields[k]?.number }
    func str(_ k: String) -> String? { fields[k]?.string }
    func pair(_ k: String) -> (Double, Double)? {
        guard let a = fields[k]?.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
        return (x, y)
    }
    func strings(_ k: String) -> [String] {
        if let s = fields[k]?.string { return [s] }
        return fields[k]?.array?.compactMap(\.string) ?? []
    }
    func points(_ k: String) -> [[Double]] {
        (fields[k]?.array ?? []).compactMap { $0.array?.compactMap(\.number) }
    }
}

extension JSONValue {
    func num(_ k: String) -> Double? { self[k]?.number }
}

/// Typical real heights (metres) of the landscape vocabulary's tree kinds; a feature's
/// `size` is the frame height of such a typical tree.
/// Frame units per metre for a plant of `kind` drawn `size` frame units tall (typical size), using
/// asset `a`: species of the kind's usual size keep their real proportions; a stand-in of a very
/// different size is drawn at the intended size instead.
func perMetreFor(kind: String, size: Double, asset a: SceneryAsset) -> Double {
    let typical = typicalHeight[kind] ?? 10
    let ratio = a.heightM / typical
    return ratio > 0.45 && ratio < 2.2 ? size / typical : size / a.heightM
}

let typicalHeight: [String: Double] = [
    "fir": 14, "spruce": 14, "pine": 14, "cedar": 14, "redpine": 10, "round": 10, "flame": 8, "jacaranda": 9,
    "blossom": 7, "aspen": 12, "acacia": 7, "palm": 12, "banana": 4, "shrub": 1.4, "kochia": 0.9, "restio": 1.2, "cactus": 3,
]

extension BuildContext {
    func stageOf(_ f: LandscapeFeature) -> Stage { f.front ? .fore : .mid }

    func append(_ item: DepthItem, _ stage: Stage) {
        if stage == .fore { fore.append(item) } else { mid.append(item) }
    }

    func placeFeatures() {
        let features = land.features
        // pass 1: the ground everything stands on
        for (i, f) in features.enumerated() {
            switch f.type {
            case "ground": ground(f, i)
            case "band": band(f, i)
            default: break
            }
        }
        for (i, f) in features.enumerated() where f.type == "canopy" { canopy(f, i) }
        // pass 2: things on the ground, in file order
        for (i, f) in features.enumerated() {
            var r = rng("feature:\(i):\(f.num("seed") ?? 0)")
            switch f.type {
            case "ground", "band", "canopy": break
            case "scatter": scatter(f, &r)
            case "trees": trees(f, &r)
            case "town": town(f, &r)
            case "city": city(f, &r)
            case "boulders": boulders(f, &r)
            case "landmark": landmark(kind: f.str("kind") ?? "", x: f.num("x") ?? 800, y: f.num("y") ?? H, h: f.num("h") ?? 30,
                                      stage: stageOf(f), haze: f.num("haze") ?? 0, r: &r)
            case "flowers": flowers(f, &r)
            case "fence": fence(f)
            case "rail": rail(f)
            case "boats": boatsFeature(f, &r)
            case "flags": flags(f, &r)
            case "headlamps": headlampsFeature(f)
            case "grass": grassFeature(f, &r)
            case "kites": kitesFeature(f.fields, &r)
            default: skipped.insert("feature." + f.type)
            }
        }
    }

    // MARK: ground

    func ground(_ f: LandscapeFeature, _ index: Int) {
        guard let y = f.num("y") else { return }
        let stage = stageOf(f)
        let x0 = f.num("from") ?? -40, x1 = f.num("to") ?? 1640
        let amp = f.num("amp") ?? 10, freq = f.num("freq") ?? 0.006
        let tilt = f.num("tilt") ?? 0, edges = f.num("edges") ?? 0
        let nz = Noise1D(seed: SceneRNG.hash("\(m.id):ground:\(index):\(f.num("seed") ?? 0)"))
        let yAt: (Double) -> Double = { x in
            var v = y + (nz(x * freq * 1.6) - 0.5) * 2 * amp
            v += tilt * (x - 800) / 1600
            if edges != 0 { v -= edges * pow(abs(x - 800) / 800, 3) }
            return v
        }
        let top = Geo.sample(x0, x1, step: 6, yAt)
        let poly = [CGPoint(x: x0, y: H + 6)] + top + [CGPoint(x: x1, y: H + 6)]
        var lip: [CGPoint]?
        if f.fields["lit"]?.bool != false {
            let t = f.num("lip") ?? 3
            lip = top + top.reversed().map { CGPoint(x: $0.x, y: $0.y + t) }
        }
        let material = f.str("material") ?? "meadow"
        let si = addSurface(Surface(kind: .ground, name: "ground\(index)", top: sampleTop { x in
            x < x0 || x > x1 ? H + 100 : yAt(x)
        }, bottom: nil, xRange: x0...x1), stage: stage)
        let mean = top.reduce(0) { $0 + Double($1.y) } / Double(max(1, top.count))
        append(DepthItem(depth: mean - 0.5, kind: .ground(GroundShape(polygon: poly, lip: lip, material: material,
                                                                       haze: f.num("haze") ?? 0, shade: 0, surface: si))), stage)
        if stage == .mid && ["farm", "dry", "savanna", "field", "grass", "meadow"].contains(material) {
            fieldPatches(yAt: yAt, x0: x0, x1: x1, depth: mean - 0.4, seed: index, stage: stage,
                         material: ["grass", "meadow"].contains(material) ? material : nil)
        }
    }

    /// Hand-drawn field patches across a plain: larger and fewer toward the viewer, never a grid.
    func fieldPatches(yAt: (Double) -> Double, x0: Double, x1: Double, depth: Double, seed: Int, stage: Stage, material: String? = nil) {
        var r = rng("fields:\(seed)")
        let yTop = (yAt(x0) + yAt(x1) + yAt((x0 + x1) / 2)) / 3
        // the next ground nearer the viewer bounds the plain
        var yEnd = H + 30
        for s in surfaces.indices where surfaceStage[s] == stage && surfaces[s].kind == .ground {
            let t = surfaces[s].topAt(800)
            if t > yTop + 20 && t < yEnd { yEnd = t - 4 }
        }
        guard yEnd - yTop > 24 else { return }
        var patches: [FieldPatch] = []
        for row in 0..<7 {
            var x = x0 - 60 + r.next() * 80
            while x < x1 + 60 {
                let t = max(0.02, min(0.98, (Double(row) + 0.5 + (r.next() - 0.5) * 0.9) / 7))
                let w = 80 + 260 * t + r.next() * 120
                let h = 5 + 26 * t * t
                let cx = x + w / 2
                let cy = yTop + 6 + (yEnd - yTop - 10) * pow(t, 1.4) + 6 * sin(cx / 210 + t * 4) * (1 - t * 0.6)
                if r.chance(0.6) {
                    var pts: [CGPoint] = []
                    for k in 0..<9 {
                        let a = Double(k) / 9 * 2 * .pi
                        pts.append(CGPoint(x: cx + cos(a) * w / 2 * (0.86 + r.next() * 0.2), y: cy + sin(a) * h / 2 * (0.8 + r.next() * 0.3)))
                    }
                    let role = material.map { "mat.\($0).\(r.int(4))" } ?? "field.\(r.int(4))"
                    patches.append(FieldPatch(polygon: Geo.smooth(pts, closed: true, samples: 4), role: role))
                } else {
                    _ = r.next()
                }
                x += w + 10 + r.next() * 60
            }
        }
        if !patches.isEmpty { append(DepthItem(depth: depth, kind: .patches(patches)), stage) }
    }

    // MARK: band (another material over the top of a layer)

    func band(_ f: LandscapeFeature, _ index: Int) {
        let L = layerIndex(f.fields["layer"])
        guard L < ridges.count, let below = f.num("below") else { return }
        let amp = f.num("amp") ?? 20
        let nz = Noise1D(seed: SceneRNG.hash("\(m.id):band:\(index)"))
        var poly = [CGPoint(x: -10, y: -10)]
        poly += Geo.sample(-10, 1610, step: 8) { x in below + (nz(x * 0.016) - 0.5) * 2 * amp }
        poly.append(CGPoint(x: 1610, y: -10))
        ridges[L].bands.append(RidgeBand(polygon: poly, material: f.str("material") ?? "rock", haze: f.num("haze") ?? 0))
    }

    // MARK: canopy (forest on a ridge or below a tree line)

    func canopy(_ f: LandscapeFeature, _ index: Int) {
        let L = layerIndex(f.fields["layer"])
        guard L < ridges.count else { return }
        let stage = stageOf(f)
        var r = rng("canopy:\(index):\(f.num("seed") ?? 0)")
        let x0 = f.num("from") ?? -20, x1 = f.num("to") ?? 1620
        let kinds = f.strings("kind").isEmpty ? ["spruce"] : f.strings("kind")
        let (s0, s1) = f.pair("size") ?? (12, 22)
        let rows = max(1, Int((f.num("rows") ?? 3).rounded()))
        let haze = f.num("haze") ?? 0
        let nz = Noise1D(seed: SceneRNG.hash("\(m.id):canopy:\(index)"))
        let amp = f.num("amp") ?? 14
        let topNumber = f.num("top")
        let offset = f.num("offset") ?? 0
        let top: (Double) -> Double = { x in
            if let t = topNumber { return max(self.ridgeY(L, x) + 1, t + (nz(x * 0.012) - 0.5) * 2 * amp) }
            return self.ridgeY(L, x) + offset
        }
        let bottomV: Double = {
            if f.str("bottom") == "water", let wy { return wy }
            if let b = f.num("bottom") { return b }
            return H + 4
        }()
        let depthV = f.num("depth")
        let nzd = Noise1D(seed: SceneRNG.hash("\(m.id):canopyd:\(index)"))
        let floorAt: (Double) -> Double = { x in
            if let d = depthV { return min(bottomV, top(x) + d * (0.6 + 0.8 * nzd(x * 0.02))) }
            return bottomV
        }
        let taper: (Double) -> Double = { x in max(0, min(1, min((x - x0) / 40, (x1 - x) / 40))) }
        // the forest mass: a lumpy band of crowns along the top
        let bump = Noise1D(seed: SceneRNG.hash("\(m.id):canopyb:\(index)"))
        let crown = max(3, s0 * 0.9)
        let floorTop: (Double) -> Double = { x in
            let t = taper(x)
            let f = floorAt(x)
            let y = top(x) + s0 * 0.25 - s0 * 0.5 * bump(x / crown)
            // the ends thin out toward the forest floor, never below it
            return min(f - 0.5, y + (1 - t) * max(0, f - y))
        }
        let upper = Geo.sample(x0, x1, step: 4) { floorTop($0) }
        let lower = Geo.sample(x0, x1, step: 8) { floorAt($0) }.reversed()
        let poly = upper + lower
        // colour of the forest mass: the darkest tone of the main leaf, or the `under` material
        let firstChoice = mapping.trees(kinds[0], role: "canopy").first
        let material = f.str("under") ?? (firstChoice?.tint.map { "leaf." + $0 } ?? "forest")
        let bottomMax = lower.map { Double($0.y) }.max() ?? bottomV
        let si = addSurface(Surface(kind: .canopyFloor, name: "canopy\(index)", top: sampleTop { x in
            x < x0 || x > x1 ? H + 100 : floorTop(x)
        }, bottom: bottomMax + 2, xRange: x0...x1), stage: stage)
        let minTop = upper.map { Double($0.y) }.min() ?? 0
        append(DepthItem(depth: minTop - 1, kind: .ground(GroundShape(polygon: poly, lip: nil, material: material,
                                                                       haze: haze + 0.08, shade: 0.1, surface: si,
                                                                       reflect: f.str("bottom") == "water"))), stage)
        if f.str("bottom") == "water" { reflectShore = true }
        // crowns standing out of the mass, in clumps with clearings; spacing follows each tree's own width,
        // so narrow conifers stand closer than round broadleaf crowns
        let clump = Noise1D(seed: SceneRNG.hash("\(m.id):clump:\(index)"))
        let gap = f.num("gap") ?? 0.5
        let reflectIt = f.str("bottom") == "water"
        func crownRow(size: Double, yOff: Double, density: Double, darker: Bool, row: Int) {
            var x = x0 + r.next() * size * 2
            var budget = 700
            while x < x1 && budget > 0 {
                budget -= 1
                let kind = kinds[r.int(kinds.count)]
                let choices = mapping.trees(kind, role: "canopy")
                guard let pick = mapping.pick(choices, &r), let a = assets[pick.name] else {
                    skipped.insert("tree." + kind)
                    x += size
                    continue
                }
                let pm = perMetreFor(kind: kind, size: size * (0.75 + r.next() * 0.5), asset: a)
                let width = max(2, a.widthM * pm)
                let step = width * (0.55 + r.next() * 0.7) * (gap / 0.5) / detail
                defer { x += step }
                let t = taper(x)
                if t <= 0 || r.next() > t + 0.15 { continue }
                if clump(x * 0.012 + Double(row) * 5.3) < 0.3 || r.next() > density { continue }
                let base = top(x) + yOff + (r.next() - 0.5) * size * 0.3
                if base > floorAt(x) + (depthV != nil ? size * 0.3 : -2) { continue }
                let yy = max(base, floorTop(x) + 0.6)
                guard yy <= bottomMax + 1.5 else { continue }
                place(pick.name, x: x, y: yy, perMetre: pm, stage: stage, tint: pick.tint,
                      haze: haze + distanceHaze(yy, stage: stage) * 0.6 + (darker ? 0.06 : 0), rotation: (r.next() - 0.5) * 3,
                      support: .ground(si), reflect: reflectIt && !darker, r: &r)
            }
        }
        for row in 0..<rows {
            let k = rows == 1 ? 0 : Double(row) / Double(rows - 1)
            let size = s0 + (s1 - s0) * k
            crownRow(size: size, yOff: Double(row) * (f.num("rowGap") ?? size * 0.55), density: 1, darker: false, row: row)
        }
        // texture inside a deep forest: sparser crowns further down the slope, in the forest's shade
        let rowsDepth = Double(rows) * s1 * 0.55
        var yOff = rowsDepth + s1 * 0.7
        var extra = 0
        while extra < 6 {
            let probe = stride(from: x0 + 40, to: x1 - 40, by: 80).map { floorAt($0) - top($0) }
            let deep = probe.isEmpty ? 0 : probe.reduce(0, +) / Double(probe.count)
            if yOff > deep - s1 * 0.4 { break }
            crownRow(size: s1 * (1 + 0.12 * Double(extra)), yOff: yOff, density: 0.4, darker: true, row: rows + extra)
            yOff += s1 * 0.95
            extra += 1
        }
    }

    // MARK: scatter (clumped trees or plants over a band of ground)

    func scatter(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        guard let (y0, y1) = f.pair("y") else { return }
        let stage = stageOf(f)
        let x0 = f.num("from") ?? 0, x1 = f.num("to") ?? W
        let (s0, s1) = f.pair("size") ?? (10, 30)
        let kinds = f.strings("kind")
        guard !kinds.isEmpty else { return }
        let n = Int(((f.num("count") ?? 20) * max(0.5, detail)).rounded())
        let haze = f.num("haze") ?? 0
        // clumps: a few centres, most plants gathered around them, a few loners
        let nc = max(2, n / 5)
        var centres: [(Double, Double)] = []
        for _ in 0..<nc { centres.append((x0 + r.next() * (x1 - x0), y0 + r.next() * (y1 - y0))) }
        var placed: [(Double, Double, Double)] = []
        for i in 0..<n {
            let kind = kinds[r.int(kinds.count)]
            var x: Double, y: Double
            if i % 5 == 4 {
                x = x0 + r.next() * (x1 - x0)
                y = y0 + r.next() * (y1 - y0)
            } else {
                let c = centres[r.int(centres.count)]
                let spread = 18 + (s0 + s1) * 1.4
                x = c.0 + r.gauss() * spread
                y = c.1 + r.gauss() * (y1 - y0) * 0.18
            }
            x = max(x0, min(x1, x))
            y = max(y0, min(y1, y))
            let k = y1 == y0 ? 1 : (y - y0) / (y1 - y0)
            let size = (s0 + (s1 - s0) * k) * (0.8 + r.next() * 0.4)
            if placed.contains(where: { abs($0.0 - x) < size * 0.35 && abs($0.1 - y) < size * 0.12 }) { continue }
            placed.append((x, y, size))
            let choices = mapping.trees(kind, role: "scatter")
            guard let pick = mapping.pick(choices, &r), let a = assets[pick.name] else { skipped.insert("scatter." + kind); continue }
            let pm = perMetreFor(kind: kind, size: size, asset: a)
            place(pick.name, x: x, y: y, perMetre: pm, stage: stage, tint: pick.tint,
                  haze: haze + distanceHaze(y, stage: stage), rotation: (r.next() - 0.5) * 4, snap: 14, r: &r)
        }
    }

    // MARK: trees placed by hand

    func trees(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        let stage = stageOf(f)
        let fallbackKind = f.str("kind") ?? "round"
        for a in f.fields["at"]?.array ?? [] {
            guard let v = a.array, v.count >= 3, let x = v[0].number, let y = v[1].number, let h = v[2].number else { continue }
            let kind = v.count > 3 ? (v[3].string ?? fallbackKind) : fallbackKind
            let choices = mapping.trees(kind, role: "trees")
            guard let pick = mapping.pick(choices, &r), let asset = assets[pick.name] else { skipped.insert("tree." + kind); continue }
            // `h` is this tree's frame height; a stand-in of another size keeps its real proportion
            let typical = typicalHeight[kind] ?? 10
            let pm = asset.heightM < typical * 0.45 ? h / typical : h / asset.heightM
            guard place(pick.name, x: x, y: y, perMetre: pm, stage: stage, tint: pick.tint, haze: f.num("haze") ?? 0,
                        rotation: (r.next() - 0.5) * 3, snap: 40, r: &r) != nil else { continue }
            // trees grow in clumps: a big foreground tree gets a few smaller companions of its kind
            guard stage == .fore, h > 60 else { continue }
            for _ in 0..<(2 + r.int(3)) {
                guard let cp = mapping.pick(choices, &r), let ca = assets[cp.name] else { continue }
                let side: Double = x < 800 ? 1 : -1
                let cx = x + side * h * (0.25 + r.next() * 0.9) + r.gauss() * h * 0.15
                let ch = h * (0.32 + r.next() * 0.38)
                let cpm = ca.heightM < typical * 0.6 ? ch / typical : ch / ca.heightM
                place(cp.name, x: cx, y: y - r.next() * 14, perMetre: cpm, stage: stage, tint: cp.tint, haze: f.num("haze") ?? 0,
                      rotation: (r.next() - 0.5) * 4, snap: 30, r: &r)
            }
        }
    }

    // MARK: towns: clustered villages with gardens, never rows

    func town(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        let stage = stageOf(f)
        let x0 = f.num("from") ?? 0, x1 = f.num("to") ?? W
        let haze = f.num("haze") ?? 0
        let style = f.str("style") ?? "japan"
        var rows = f.fields["rows"]?.array ?? []
        if rows.isEmpty, let y = f.num("y") {
            rows = [.object(["y": .number(y), "h": f.fields["h"] ?? .array([.number(5), .number(9)])])]
        }
        let rowYs: [Double] = rows.map { $0.num("y") ?? wy ?? 700 }
        for (ri, row) in rows.enumerated() {
            let rowStyle = row["style"]?.string ?? style
            let houses = mapping.houses(rowStyle)
            if houses.isEmpty { skipped.insert("town." + rowStyle); continue }
            let tints = FeatureMapping.houseTints(rowStyle)
            let rowY = rowYs[ri]
            let h0 = row["h"]?[0]?.number ?? 5, h1 = row["h"]?[1]?.number ?? 9
            let density = row.num("density") ?? 0.8
            let wide = row.num("wide") ?? 1.3
            let treeKinds = row["trees"]?.array?.compactMap(\.string) ?? []
            let treeChance = row.num("treeChance") ?? 0.25
            let treeScale = row.num("treeScale") ?? 2.2
            let hm = (h0 + h1) / 2
            let pmRow = hm / 5.2                       // frame units per metre at this row
            let avgW = hm * wide * 1.15
            let dyPrev = ri > 0 ? rowY - rowYs[ri - 1] : 14
            let dyNext = ri + 1 < rowYs.count ? rowYs[ri + 1] - rowY : 14
            let spreadY = max(0.5, min(abs(dyPrev), abs(dyNext)) * 0.32)
            let count = max(1, min(120, Int(density * (x1 - x0) / (avgW * 3.6) * max(0.5, detail))))
            // villages: a few centres apart from each other, each a gaussian clump of its own size
            let nVillages = max(1, min(10, Int(Double(count) / 5.5 + 0.5)))
            var centres: [Double] = []
            for _ in 0..<nVillages {
                var best = x0 + r.next() * (x1 - x0)
                for _ in 0..<8 {
                    let c = x0 + r.next() * (x1 - x0)
                    if centres.allSatisfy({ abs($0 - c) > (x1 - x0) / Double(nVillages + 1) * 0.8 }) { best = c; break }
                }
                centres.append(best)
            }
            var weights = centres.map { _ in 0.35 + r.next() * 1.5 }
            let wsum = weights.reduce(0, +)
            weights = weights.map { $0 / wsum }
            let spreads = weights.map { w in avgW * (0.8 + 0.55 * (w * Double(count)).squareRoot()) }
            // garden trees: the row's kinds, with showy flowering trees kept rarer than shade trees
            var garden: [AssetChoice] = []
            for kind in treeKinds {
                let prominence: Double = ["flame": 0.22, "jacaranda": 0.4, "blossom": 0.6][kind] ?? 1
                let cs = mapping.trees(kind, role: "garden")
                if cs.isEmpty { skipped.insert("tree." + kind) }
                let tot = cs.reduce(0.0) { $0 + $1.weight }
                for c in cs { garden.append(AssetChoice(c.prefix, c.tint, c.weight / max(0.001, tot) * prominence)) }
            }
            var placedH: [(Double, Double, Double)] = []
            var tries = 0
            var made = 0
            while made < count && tries < count * 14 {
                tries += 1
                var u = r.next()
                var vi = 0
                for (k, w) in weights.enumerated() { u -= w; if u <= 0 { vi = k; break } }
                let x = centres[vi] + r.gauss() * spreads[vi]
                guard x > x0 - 4 && x < x1 + 4 else { continue }
                var y = rowY + r.gauss() * spreadY
                if let wy, stage == .mid { y = min(y, wy + 0.5) }
                let persp = rowY - hz > 20 ? max(0.75, min(1.3, (y - hz) / (rowY - hz))) : 1
                let pm = pmRow * persp * (0.9 + r.next() * 0.2)
                let w = avgW * persp
                if placedH.contains(where: { abs($0.0 - x) < (w + $0.2) * 0.45 && abs($0.1 - y) < max(1.2, hm * 0.28) }) { continue }
                guard let pick = mapping.pick(houses, &r) else { break }
                var ht: [String: String] = [:]
                if let wt = r.pick(tints.walls) { ht["wall"] = wt }
                if let rt = r.pick(tints.roofs) { ht["roof"] = rt }
                guard place(pick.name, x: x, y: y, perMetre: pm, stage: stage, tints: ht,
                            haze: haze + distanceHaze(y, stage: stage), snap: 8, r: &r) != nil else { continue }
                placedH.append((x, y, w))
                made += 1
                // a garden: trees and plants beside the house
                if !garden.isEmpty {
                    var g = 0
                    while g < 3 && r.chance(g == 0 ? min(0.95, treeChance * 1.8) : treeChance * 0.9) {
                        g += 1
                        guard let tp = mapping.pick(garden, &r), let ta = assets[tp.name] else { continue }
                        let side: Double = r.chance(0.5) ? -1 : 1
                        let tx = x + side * w * (0.55 + r.next() * 0.6)
                        let ty = y + (r.next() - 0.3) * max(1, spreadY * 0.8)
                        let small = ta.heightM < 5
                        let frameH = hm * persp * treeScale * (0.75 + r.next() * 0.5) * (small ? 0.45 : 1)
                        let tpm = min(frameH / ta.heightM, pm * 1.6)
                        place(tp.name, x: tx, y: ty, perMetre: tpm, stage: stage, tint: tp.tint,
                              haze: haze + distanceHaze(ty, stage: stage), rotation: (r.next() - 0.5) * 5, snap: 8, r: &r)
                    }
                }
            }
            // a few lone shade trees out in the fields between the villages
            let loners = garden.filter { !$0.prefix.contains("flame") && !$0.prefix.contains("jacaranda") && !$0.prefix.contains("banana") }
            if !loners.isEmpty {
                for _ in 0..<max(0, count / 6) {
                    let x = x0 + r.next() * (x1 - x0)
                    if centres.indices.contains(where: { abs(centres[$0] - x) < spreads[$0] * 1.6 }) { continue }
                    let y = rowY + r.gauss() * spreadY * 1.5
                    guard let tp = mapping.pick(loners, &r), let ta = assets[tp.name] else { continue }
                    let persp = rowY - hz > 20 ? max(0.75, min(1.3, (y - hz) / (rowY - hz))) : 1
                    let tpm = hm * persp * treeScale * (0.8 + r.next() * 0.5) / ta.heightM
                    place(tp.name, x: x, y: y, perMetre: min(tpm, pmRow * persp * 1.6), stage: stage, tint: tp.tint,
                          haze: haze + distanceHaze(y, stage: stage), rotation: (r.next() - 0.5) * 4, snap: 8, r: &r)
                }
            }
            for lm in f.fields["landmarks"]?.array ?? [] where Int(lm.num("row") ?? 0) == ri {
                landmark(kind: lm["kind"]?.string ?? "", x: lm.num("x") ?? 800, y: rowY, h: lm.num("h") ?? 40, stage: stage, haze: haze, r: &r)
            }
        }
    }

    // MARK: city: low-rise along the shore, a business district, landmarks

    func city(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        let stage = stageOf(f)
        guard let y = f.num("y") else { return }
        let from = f.num("from") ?? 0, to = f.num("to") ?? W
        let haze = f.num("haze") ?? 0
        let (c0, c1) = f.pair("cbd") ?? (from, from)
        let tall = f.num("tall") ?? 40
        let houses = mapping.houses("cape")
        let tints = FeatureMapping.houseTints("city")
        // low-rise: dense blocks, two depths
        for pass in 0..<2 {
            var x = from + r.next() * 4
            while x < to {
                let h = (pass == 1 ? 3 : 5) + r.next() * (pass == 1 ? 4 : 6)
                let w = h * 1.4
                if let pick = mapping.pick(houses, &r) {
                    var ht: [String: String] = [:]
                    if let wt = r.pick(tints.walls) { ht["wall"] = wt }
                    if let rt = r.pick(tints.roofs) { ht["roof"] = rt }
                    place(pick.name, x: x + w / 2, y: y + Double(pass) * 2.5, perMetre: h / 5.2, stage: stage, tints: ht,
                          haze: haze + distanceHaze(y, stage: stage), snap: 8, r: &r)
                }
                x += w * (0.75 + r.next() * 0.5) / max(0.6, detail)
            }
        }
        // towers: tallest in the middle of the district
        if c1 > c0 {
            let towerAssets = mapping.towers()
            var x = c0
            while x < c1 {
                let w = 6 + r.next() * 8
                let k = 1 - pow((x + w / 2 - (c0 + c1) / 2) / ((c1 - c0) / 2), 2)
                let h = 10 + (tall - 10) * max(0, min(1, k)) * (0.55 + r.next() * 0.45)
                if let pick = mapping.pick(towerAssets, &r), let a = assets[pick.name] {
                    place(pick.name, x: x + w / 2, y: y + r.next(), perMetre: h / a.heightM, stage: stage,
                          haze: haze + distanceHaze(y, stage: stage), snap: 8, r: &r)
                } else if let (yy, _) = stand(x + w / 2, y, stage: stage, snap: 8) {
                    let tb = TowerBlock(base: CGPoint(x: x + w / 2, y: yy + 0.5), width: w, height: h, lean: (r.next() - 0.5) * 0.06,
                                        material: r.pick(["tower", "concrete", "glass", "wall", "tower"]),
                                        haze: haze + distanceHaze(y, stage: stage), seed: UInt32(r.next() * 1e9))
                    append(DepthItem(depth: yy - 0.2 + r.next() * 0.1, kind: .tower(tb)), stage)
                }
                x += w + r.next() * 2.5
            }
        }
        for cx in f.fields["cranes"]?.array?.compactMap(\.number) ?? [] {
            let cranes = mapping.landmark("crane")
            if let pick = mapping.pick(cranes, &r), let a = assets[pick.name] {
                place(pick.name, x: cx, y: y, perMetre: (f.num("craneH") ?? 26) / a.heightM, stage: stage,
                      haze: haze + distanceHaze(y, stage: stage), snap: 8, r: &r)
            }
        }
        for lm in f.fields["landmarks"]?.array ?? [] {
            landmark(kind: lm["kind"]?.string ?? "", x: lm.num("x") ?? 800, y: y, h: lm.num("h") ?? 30, stage: stage, haze: haze, r: &r)
        }
    }

    // MARK: rocks

    func boulders(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        let stage = stageOf(f)
        let material = f.str("material") ?? "rock"
        let rocks = mapping.rocks(material)
        guard !rocks.isEmpty else { skipped.insert("boulders"); return }
        let tint = material == "snowfield" || material == "ice" ? "snow" : "mat." + material
        for v in f.points("at") where v.count >= 3 {
            let (x, y, rad) = (v[0], v[1], v[2])
            guard let pick = mapping.pick(rocks, &r), let a = assets[pick.name] else { continue }
            // the boulder spans about 2.6 radii
            let pm = 2.6 * rad / max(0.1, a.widthM)
            place(pick.name, x: x, y: y + rad * 0.1, perMetre: pm, stage: stage, tints: ["rock": tint],
                  haze: (f.num("haze") ?? 0) + distanceHaze(y, stage: stage), snap: max(12, rad), r: &r)
            // a few smaller stones around the big ones
            if rad > 12 {
                for _ in 0..<(1 + r.int(3)) {
                    guard let sp = mapping.pick(rocks, &r), let sa = assets[sp.name] else { continue }
                    let sx = x + (r.next() < 0.5 ? -1 : 1) * rad * (1.3 + r.next() * 0.9)
                    let srad = rad * (0.18 + r.next() * 0.25)
                    place(sp.name, x: sx, y: y + rad * 0.15 + r.next() * rad * 0.3, perMetre: 2.6 * srad / max(0.1, sa.widthM),
                          stage: stage, tints: ["rock": tint], haze: (f.num("haze") ?? 0) + distanceHaze(y, stage: stage), snap: 14, r: &r)
                }
            }
        }
    }

    // MARK: landmarks

    func landmark(kind: String, x: Double, y: Double, h: Double, stage: Stage, haze: Double, r: inout SceneRNG) {
        let choices = mapping.landmark(kind)
        if let pick = mapping.pick(choices, &r), let a = assets[pick.name] {
            place(pick.name, x: x, y: y, perMetre: h / a.heightM, stage: stage, haze: haze + distanceHaze(y, stage: stage), snap: 14, r: &r)
            return
        }
        if kind == "cairn" || kind == "chorten" {
            _ = cairn(x: x, y: y, h: h, stage: stage, haze: haze, r: &r)
            return
        }
        skipped.insert("landmark." + kind)
    }

    /// A cairn of stacked boulders, slightly off-axis (assets-v1 board). Returns the top point.
    func cairn(x: Double, y: Double, h: Double, stage: Stage, haze: Double, r: inout SceneRNG) -> CGPoint? {
        let rocks = mapping.rocks("rock")
        guard !rocks.isEmpty, let (by, si) = stand(x, y, stage: stage, snap: 16) else { return nil }
        var cy = by
        // stone heights as fractions of the cairn, each a little off-axis
        let stones: [(Double, Double)] = [(0.3, 0), (0.25, 0.1), (0.2, -0.08), (0.16, 0.05), (0.13, -0.03)]
        var first = true
        let names = assets.variants("rock/boulder-a").isEmpty ? assets.variants(rocks[0].prefix) : assets.variants("rock/boulder-a")
        for (k, off) in stones {
            guard let a = assets[names[r.int(names.count)]] else { continue }
            let hk = h * k
            let pm = hk / a.heightM
            place(a.name, x: x + off * h * (0.8 + r.next() * 0.4), y: cy, perMetre: pm, stage: stage, tints: ["rock": "mat.cairn"],
                  haze: haze + distanceHaze(y, stage: stage), support: first ? .ground(si) : .stacked, r: &r)
            first = false
            cy -= hk * 0.86
        }
        return CGPoint(x: x, y: cy)
    }

    // MARK: flowers

    func flowers(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        guard let (y0, y1) = f.pair("y") else { return }
        let stage = stageOf(f)
        let kind = f.str("kind") ?? "meadow"
        let x0 = f.num("from") ?? 0, x1 = f.num("to") ?? W
        let plants = mapping.flowers(kind)
        let colors: [String] = [
            "lavender": ["lavender"], "lupine": ["lupine", "lupine", "bloomWhite"], "paintbrush": ["paintbrush"], "cotton": ["cotton"],
            "meadow": ["bloomWhite", "bloomYellow", "paintbrush", "lupine"], "wild": ["bloomYellow", "bloomWhite"],
        ][kind] ?? ["bloomWhite"]
        if kind == "lavender" {
            // planted rows that follow the slope; ragged ends and the odd gap, a field tended by hand
            var mounds: [FlowerDot] = []
            let rows = Int(f.num("rows") ?? 7)
            for i in 0..<rows {
                let k = Double(i) / Double(max(1, rows - 1))
                let y = y0 + (y1 - y0) * k
                let sz = 8 + 22 * k
                var x = x0 + Double(i % 2) * sz * 0.5 + r.next() * sz * (2 + 3 * (1 - k))
                let end = x1 - r.next() * (30 + 60 * (1 - k))
                while x < end {
                    if r.chance(0.05) { x += sz * (1.5 + r.next() * 2); continue }
                    let w = sz * (0.85 + r.next() * 0.3)
                    if let pick = mapping.pick(plants, &r), let a = assets[pick.name] {
                        place(pick.name, x: x, y: y + r.next() * 0.8, perMetre: w / max(0.1, a.widthM), stage: stage, tint: pick.tint, snap: 6, r: &r)
                    } else if let (yy, _) = stand(x, y, stage: stage, snap: 6) {
                        mounds.append(FlowerDot(point: CGPoint(x: x, y: yy + r.next() * 0.8), size: w, color: 0))
                    }
                    x += sz * (1.0 + r.next() * 0.35)
                }
            }
            if !mounds.isEmpty { append(DepthItem(depth: y0 + 0.5, kind: .flowers(FlowerBed(shape: .mound, items: mounds, colors: colors))), stage) }
            return
        }
        // drifts: flowers gather in patches
        let n = Int((f.num("count") ?? 200) * max(0.4, detail))
        var centres: [(Double, Double)] = []
        for _ in 0..<max(3, n / 25) { centres.append((x0 + r.next() * (x1 - x0), y0 + r.next() * (y1 - y0))) }
        if !plants.isEmpty {
            // designed flower plants: fewer, larger, in drifts
            for _ in 0..<max(4, n / 6) {
                let c = centres[r.int(centres.count)]
                let x = max(x0, min(x1, c.0 + r.gauss() * 50))
                let y = max(y0, min(y1, c.1 + r.gauss() * (y1 - y0) * 0.2))
                guard let pick = mapping.pick(plants, &r), let a = assets[pick.name] else { break }
                let k = (y - y0) / max(1, y1 - y0)
                let frameH = 4 + 16 * k
                place(pick.name, x: x, y: y, perMetre: frameH / max(0.1, a.heightM) * (0.8 + r.next() * 0.4), stage: stage, tint: pick.tint,
                      snap: 8, r: &r)
            }
            return
        }
        var items: [FlowerDot] = []
        for _ in 0..<n {
            let c = centres[r.int(centres.count)]
            let x = max(x0, min(x1, c.0 + r.gauss() * 60))
            let y = max(y0, min(y1, c.1 + r.gauss() * (y1 - y0) * 0.2))
            guard let (yy, _) = stand(x, y, stage: stage, snap: 6) else { continue }
            let k = (yy - y0) / max(1, y1 - y0)
            items.append(FlowerDot(point: CGPoint(x: x, y: yy), size: 1.2 + 3.2 * k, color: r.int(colors.count)))
        }
        items.sort { $0.point.y < $1.point.y }
        let shape: FlowerBed.Shape = kind == "lupine" || kind == "paintbrush" ? .spike : kind == "cotton" ? .puff : .dot
        append(DepthItem(depth: y0 + 0.5, kind: .flowers(FlowerBed(shape: shape, items: items, colors: colors))), stage)
    }

    // MARK: fence, rail, boats, headlamps, grass

    func fence(_ f: LandscapeFeature) {
        guard let from = f.num("from"), let to = f.num("to"), let y = f.num("y") else { return }
        let stage = stageOf(f)
        let step = f.num("step") ?? 26
        var posts: [CGPoint] = []
        var x = from
        var r = rng("fence")
        // designed fence segments, end to end along the line, each standing on the ground
        let segs = mapping.fences()
        if !segs.isEmpty {
            let h = f.num("h") ?? 10
            var x = from
            var guardN = 0
            while x < to && guardN < 400 {
                guardN += 1
                guard let pick = mapping.pick(segs, &r), let a = assets[pick.name] else { break }
                let pm = h / a.heightM * (0.95 + r.next() * 0.1)
                let w = a.widthM * pm
                place(pick.name, x: x + w / 2, y: y + (r.next() - 0.5) * 1.5, perMetre: pm, stage: stage, rotation: (r.next() - 0.5) * 2, snap: 12, r: &r)
                x += w * 0.97
            }
            return
        }
        while x <= to {
            if let (yy, _) = stand(x, y, stage: stage, snap: 12) { posts.append(CGPoint(x: x + (r.next() - 0.5) * 2, y: yy)) }
            x += step * (0.85 + r.next() * 0.3)
        }
        guard posts.count >= 2 else { return }
        append(DepthItem(depth: y, kind: .fence(FenceSpec(from: posts[0], to: posts[posts.count - 1], height: f.num("h") ?? 10, posts: posts))), stage)
    }

    func rail(_ f: LandscapeFeature) {
        let path = f.points("path").filter { $0.count >= 2 }.map { CGPoint(x: $0[0], y: $0[1]) }
        guard path.count >= 2 else { return }
        let stage = stageOf(f)
        if f.fields["track"]?.bool != false {
            let depth = path.map { Double($0.y) }.max() ?? 0
            append(DepthItem(depth: depth - 0.3, kind: .track(path)), stage)
        }
        trains.append(TrainSpec(path: path, cars: Int(f.num("cars") ?? 3), carLength: f.num("carLen") ?? 20, carHeight: f.num("carH") ?? 6,
                                period: f.num("period") ?? 40, duty: f.num("duty") ?? 0.5, reverse: f.fields["reverse"]?.bool ?? false,
                                loco: f.str("loco"), colors: f.strings("colors").isEmpty ? ["trainRed"] : f.strings("colors"),
                                band: f.str("band"), freight: f.fields["freight"]?.bool ?? false))
    }

    func boatsFeature(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        let n = Int(f.num("count") ?? 2)
        let kinds = f.strings("kind").isEmpty ? ["sail"] : f.strings("kind")
        let lanes: [Double] = f.fields["lane"]?.array?.compactMap(\.number) ?? [f.num("lane") ?? (wy.map { $0 + 30 } ?? 700)]
        for i in 0..<max(0, n) {
            let kind = kinds[i % kinds.count]
            let asset = mapping.pick(mapping.boat(kind), &r)?.name
            boats.append(BoatLane(kind: kind == "ship" ? .ship : .sail, asset: asset, y: lanes[i % max(1, lanes.count)],
                                  from: f.num("from") ?? -60, to: f.num("to") ?? W + 60,
                                  period: (f.num("period") ?? 160) * (1 + Double(i) * 0.37), offset: Double(i) * 53 + r.next() * 20,
                                  size: (f.num("size") ?? 10) * (1 - 0.15 * Double(i % 2)), reverse: i % 2 == 1,
                                  hull: f.str("hull") ?? "hull"))
        }
    }

    func headlampsFeature(_ f: LandscapeFeature) {
        let every = max(1, Int(f.num("every") ?? 3))
        // `from` (0...1, opt-in): no lamps before that route fraction, e.g. the scene's `routeFrom`, so lamps never
        // glow on a stretch of route that is not drawn (Mount Kenya's valley approach)
        let from = f.num("from") ?? 0
        let pts = m.trail.points
        var i = 1
        while i < pts.count {
            if pts[i].visible && pts[i].t >= from { headlamps.append(CGPoint(x: pts[i].x, y: pts[i].y)) }
            i += every
        }
    }

    func grassFeature(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        let n = Int(f.num("count") ?? 40)
        let x0 = f.num("from") ?? 0, x1 = f.num("to") ?? W
        let h = f.num("h") ?? 26
        let material = f.str("material") ?? "meadow"
        // tufts in clumps
        var centres: [Double] = []
        for _ in 0..<max(2, n / 6) { centres.append(x0 + r.next() * (x1 - x0)) }
        let tufts = mapping.grassTufts(material)
        if !tufts.isEmpty {
            // designed tussocks stand in the clumps; a few loose blades still sway between them
            for i in 0..<max(3, n / 3) {
                let x = max(x0, min(x1, centres[i % centres.count] + r.gauss() * 40))
                guard let pick = mapping.pick(tufts, &r), let a = assets[pick.name] else { break }
                let hh = h * (0.7 + r.next() * 0.7)
                place(pick.name, x: x, y: H + 2 + r.next() * 8, perMetre: hh / a.heightM, stage: .fore, tint: pick.tint, snap: 40, r: &r)
            }
        }
        for i in 0..<(tufts.isEmpty ? n : n / 2) {
            let x = max(x0, min(x1, centres[i % centres.count] + r.gauss() * 34))
            grass.append(GrassTuft(base: CGPoint(x: x, y: H + 2), height: h * (0.5 + r.next() * 0.8), lean: (r.next() - 0.5) * 0.4,
                                   phase: r.next() * 6.28, material: material))
        }
    }
}
