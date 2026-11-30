import CoreGraphics
import Foundation
import SummitCore

// The composition layer: a per-peak, hand-composed scene (extension/data/scenes/<id>.json,
// docs/scene-composition.md), ported from the assets-v1 board's vignettes. A scene is a few
// deliberate elements — a near bank, clumps of trees, a framing tree at the edge of the view,
// a soft far-shore band with a few standout crowns, fields and a road on a plain, villages in
// clusters, a skyline across the water, a cairn with flag strings — instead of feature rows.

/// A plain seen in depth (board `depthY` / `scaleAt`): t = 0 at its far edge, 1 at the frame bottom.
struct Plain {
    var name: String
    var y0: Double
    var y1: Double
    var power: Double
    var wobble: Double
    /// Frame units per metre at the far edge and at the bottom of the frame.
    var far: Double
    var near: Double
    var surface: Int
    var stage: BuildContext.Stage

    func y(_ t: Double, _ x: Double) -> Double {
        y0 + (y1 - y0) * pow(max(0, t), power) + wobble * sin(x / 210 + t * 4) * (1 - t * 0.6)
    }
    func scale(_ t: Double) -> Double { far + (near - far) * pow(max(0, t), power) }
}

/// A hand-drawn ground line (near bank, a crest) things stand on.
struct Bank {
    var name: String
    var line: [CGPoint]
    var surface: Int
    var stage: BuildContext.Stage
    /// Default frame units per metre of things on it.
    var scale: Double
    func y(_ x: Double) -> Double { Geo.yAt(line, x) }
}

extension JSONValue {
    /// A weighted species/asset table: `[[prefix, tint, weight], "prefix", {"prefix":..}]`.
    var choices: [AssetChoice] {
        if let s = string { return [AssetChoice(s)] }
        if let o = object, let p = (o["prefix"] ?? o["asset"])?.string {
            return [AssetChoice(p, (o["tint"] ?? o["leaf"])?.string, o["weight"]?.number ?? 1)]
        }
        guard let list = array else { return [] }
        var out: [AssetChoice] = []
        for e in list {
            if e.string != nil || e.object != nil { out += e.choices; continue }
            guard let arr = e.array, let p = arr.first?.string else { continue }
            var tint: String?
            var w = 1.0
            for x in arr.dropFirst() {
                if let s = x.string { tint = s } else if let n = x.number { w = n }
            }
            out.append(AssetChoice(p, tint, w))
        }
        return out
    }
}

extension BuildContext {
    // MARK: entry

    func compose(_ c: SceneComposition) {
        for (i, e) in c.elements.enumerated() {
            var r = rng("compose:\(i):\(e.type):\(e.num("seed") ?? 0)")
            switch e.type {
            case "bank": bankElement(e, i)
            case "plain": plainElement(e, i)
            case "farBand": farBand(e, &r)
            case "fields": fieldsElement(e, &r)
            case "road": roadElement(e, &r)
            case "clump": clumpElement(e, &r)
            case "framing": framingElement(e, &r)
            case "scatter": scatterElement(e, &r)
            case "village": villageElement(e, &r)
            case "rocks": rocksElement(e, &r)
            case "cairn": cairnElement(e, &r)
            case "pole": poleElement(e, &r)
            case "flagStrings": flagStringsElement(e, &r)
            case "skyline": skylineElement(e, &r)
            case "landmark": landmarkElement(e, &r)
            case "boats": boatsElement(e, &r)
            case "headlamps": headlampsFeature(LandscapeFeature(json: .object(e.fields))!)
            case "grass": grassFeature(LandscapeFeature(json: .object(e.fields))!, &r)
            case "feature":
                // an old landscape feature, for things the vocabulary does not cover yet (rail, lavender...)
                if let f = e["feature"].flatMap(LandscapeFeature.init(json:)) { legacyFeature(f, 1000 + i, &r) }
            default: skipped.insert("compose." + e.type)
            }
        }
    }

    /// One old-style landscape feature inside a composition.
    func legacyFeature(_ f: LandscapeFeature, _ i: Int, _ r: inout SceneRNG) {
        switch f.type {
        case "ground": ground(f, i)
        case "band": band(f, i)
        case "canopy": canopy(f, i)
        case "scatter": scatter(f, &r)
        case "trees": trees(f, &r)
        case "town": town(f, &r)
        case "city": city(f, &r)
        case "boulders": boulders(f, &r)
        case "flowers": flowers(f, &r)
        case "fence": fence(f)
        case "rail": rail(f)
        case "boats": boatsFeature(f, &r)
        case "flags": flags(f, &r)
        case "headlamps": headlampsFeature(f)
        case "grass": grassFeature(f, &r)
        default: skipped.insert("feature." + f.type)
        }
    }

    // MARK: helpers

    /// Things at or behind the lake's shore are mid ground (drawn before the water); the rest is fore.
    func stageFor(_ y: Double, _ e: SceneComposition.Element? = nil) -> Stage {
        if let s = e?.str("stage") { return s == "mid" ? .mid : .fore }
        if let wy, y <= wy + 2 { return .mid }
        return .fore
    }

    /// A species table by name (`species` in the composition, seasonal or flat) or inline.
    func species(_ v: JSONValue?) -> [AssetChoice] {
        guard let v else { return [] }
        if let name = v.string, let table = composition?["species"]?[name] { return seasonal(table) }
        if v.object != nil, v["prefix"] == nil, v["asset"] == nil { return seasonal(v) }
        return assets.available(v.choices)
    }

    /// A seasonal table `{"spring": [...], "autumn": [...]}` (missing seasons fall back to summer, then any).
    func seasonal(_ table: JSONValue) -> [AssetChoice] {
        if table.array != nil { return assets.available(table.choices) }
        guard let o = table.object else { return [] }
        let order: [String]
        switch season {
        case .winter: order = ["winter", "autumn", "summer", "spring"]
        case .spring: order = ["spring", "summer", "autumn", "winter"]
        case .summer: order = ["summer", "spring", "autumn", "winter"]
        case .autumn: order = ["autumn", "summer", "spring", "winter"]
        }
        for k in order { if let t = o[k] { let a = assets.available(t.choices); if !a.isEmpty { return a } } }
        return []
    }

    /// A leaf key that may depend on the season: `"fresh"` or `{"spring": "fresh", "autumn": "zelkovaAutumn"}`.
    func seasonalKey(_ v: JSONValue?) -> String? {
        guard let v else { return nil }
        if let s = v.string { return s }
        guard let o = v.object else { return nil }
        let order: [String] = season == .winter ? ["winter", "autumn", "summer"] : [season.rawValue, "summer", "autumn", "spring"]
        for k in order { if let s = o[k]?.string { return s } }
        return nil
    }

    /// A ground line from hand-placed points, smoothed (Catmull-Rom), extended to the frame sides.
    func smoothLine(_ pts: [[Double]]) -> [CGPoint] {
        var p = pts.filter { $0.count >= 2 }.map { CGPoint(x: $0[0], y: $0[1]) }.sorted { $0.x < $1.x }
        guard p.count >= 2 else { return [CGPoint(x: -40, y: H), CGPoint(x: 1640, y: H)] }
        if Double(p[0].x) > -40 { p.insert(CGPoint(x: -40, y: p[0].y), at: 0) }
        if Double(p[p.count - 1].x) < 1640 { p.append(CGPoint(x: 1640, y: p[p.count - 1].y)) }
        return Geo.smooth(p, closed: false, samples: 8)
    }

    /// x given as a number, or relative to the visible view: `"left+40"`, `"right-30"`, `"center"`.
    func xValue(_ v: JSONValue?, _ fallback: Double) -> Double {
        guard let v else { return fallback }
        if let n = v.number { return n }
        guard let s = v.string?.replacingOccurrences(of: " ", with: "") else { return fallback }
        let vp = viewport
        func off(_ prefix: String) -> Double { Double(s.dropFirst(prefix.count)) ?? 0 }
        if s.hasPrefix("left") { return Double(vp.minX) + off("left") }
        if s.hasPrefix("right") { return Double(vp.maxX) + off("right") }
        if s.hasPrefix("center") { return Double(vp.midX) + off("center") }
        if s.hasPrefix("summit") { return m.summit.x + off("summit") }
        return Double(s) ?? fallback
    }

    /// The ground y at x on a named bank or plain (t for plains), else on any surface.
    func groundY(on name: String?, x: Double, t: Double?) -> (y: Double, surface: Int, scale: Double, stage: Stage)? {
        if let name, let p = plains[name] { let tt = t ?? 0.5; return (p.y(tt, x), p.surface, p.scale(tt), p.stage) }
        if let name, let b = banks[name] { return (b.y(x), b.surface, b.scale, b.stage) }
        if let p = plains.values.first, t != nil { let tt = t ?? 0.5; return (p.y(tt, x), p.surface, p.scale(tt), p.stage) }
        if let b = banks.values.first { return (b.y(x), b.surface, b.scale, b.stage) }
        return nil
    }

    /// Places an asset of a table at (x, y) standing on surface `si`.
    @discardableResult
    func put(_ choices: [AssetChoice], x: Double, y: Double, perMetre: Double, surface si: Int, stage: Stage,
             haze: Double = 0, rotation: Double = 0, tints: [String: String] = [:], reflect: Bool = false,
             r: inout SceneRNG) -> PlacedInstance? {
        // beyond the frame's sides there is no ground (and nothing to see)
        guard x > Surface.x0 + 2, x < 1640 - 2, let pick = mapping.pick(choices, &r) else { return nil }
        return place(pick.name, x: x, y: y, perMetre: perMetre, stage: stage, tint: pick.tint, tints: tints, haze: haze,
                     rotation: rotation, support: .ground(si), reflect: reflect, r: &r)
    }

    // MARK: grounds

    /// `bank`: a smooth hand-drawn ground line (lake bank, crest, promenade) filled down to the frame bottom.
    func bankElement(_ e: SceneComposition.Element, _ i: Int) {
        let line = smoothLine(e.points("points"))
        let minTop = line.map { Double($0.y) }.min() ?? H
        let stage: Stage = e.str("stage") == "mid" ? .mid : .fore
        let poly = [CGPoint(x: -40, y: H + 10)] + line + [CGPoint(x: 1640, y: H + 10)]
        let name = e.str("name") ?? "bank\(i)"
        let si = addSurface(Surface(kind: .ground, name: name, top: sampleTop { Geo.yAt(line, $0) }, bottom: nil, xRange: -40...1640), stage: stage)
        var g = GroundShape(polygon: poly, lip: nil, material: e.str("material") ?? "meadow", haze: e.num("haze") ?? 0, shade: 0, surface: si)
        g.ink = e.str("ink") ?? (e.str("material") == nil ? "ground1" : nil)
        if let mx = e["mix"]?.array, mx.count >= 2, let k = mx[0].string, let a = mx[1].number { g.inkMix = (k, a) }
        append(DepthItem(depth: minTop - 1 + (e.num("depth") ?? 0), kind: .ground(g)), stage)
        banks[name] = Bank(name: name, line: line, surface: si, stage: stage, scale: e.num("scale") ?? 12)
    }

    /// `plain`: flat ground seen in depth from `y0` (far edge) to `y1` (below the frame), with a
    /// scale for things standing on it (`scale: [far, near]` frame units per metre).
    func plainElement(_ e: SceneComposition.Element, _ i: Int) {
        let y0 = e.num("y0") ?? 690, y1 = e.num("y1") ?? H + 40
        let (far, near) = e.pair("scale") ?? (1.6, 13.6)
        let name = e.str("name") ?? "plain\(i)"
        var edgePts = e.points("edge")
        if edgePts.isEmpty { edgePts = [[0, y0 - 6], [400, y0 - 12], [800, y0 - 4], [1200, y0 - 14], [1600, y0 - 6]] }
        let edge = smoothLine(edgePts)
        let stage: Stage = e.str("stage") == "mid" ? .mid : (wy != nil && y0 < wy! ? .mid : .fore)
        let si = addSurface(Surface(kind: .plain, name: name, top: sampleTop { Geo.yAt(edge, $0) }, bottom: nil, xRange: -40...1640), stage: stage)
        var g = GroundShape(polygon: [CGPoint(x: -40, y: H + 10)] + edge + [CGPoint(x: 1640, y: H + 10)], lip: nil,
                            material: e.str("material") ?? "meadow", haze: e.num("haze") ?? 0, shade: 0, surface: si)
        g.ink = e.str("ink") ?? (e.str("material") == nil ? "ground0" : nil)
        append(DepthItem(depth: y0 - 40, kind: .ground(g)), stage)
        plains[name] = Plain(name: name, y0: y0, y1: y1, power: e.num("power") ?? 1.5, wobble: e.num("wobble") ?? 8,
                             far: far, near: near, surface: si, stage: stage)
    }

    /// `farBand`: a soft lumpy silhouette (a far shore of trees, a forest belt) in a hazed leaf colour,
    /// with a few standout crowns; mirrored in the lake. `along: "water"` (default with a lake) or `"near"`
    /// (the nearest ridge, e.g. Kilimanjaro's forest belt).
    func farBand(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let along = e.str("along") ?? (wy != nil ? "water" : "near")
        let nearIdx = ridges.count - 1
        let baseAt: (Double) -> Double = { x in
            if along == "water", let wy = self.wy { return wy }
            if let y = e.num("y") { return y }
            return self.ridgeY(nearIdx, x)
        }
        let height = e.num("height") ?? 10, amp = e.num("amp") ?? 8, jitter = e.num("jitter") ?? 7
        let x0 = e.num("from") ?? -20, x1 = e.num("to") ?? W + 20
        let step = e.num("step") ?? 26
        var top: [CGPoint] = []
        var x = x0
        let ph = r.next() * 6
        while x <= x1 + 0.1 {
            top.append(CGPoint(x: x, y: baseAt(x) - height - amp * sin(x / 180 + ph) - r.next() * jitter))
            x += step
        }
        let line = Geo.smooth(top, closed: false, samples: 6)
        let depth = e.num("depth") ?? 0
        let bottomAt: (Double) -> Double = { x in along == "water" ? baseAt(x) + 2 : (depth > 0 ? baseAt(x) + depth : self.H + 10) }
        let lower = Array(Geo.sample(x0, x1, step: 8) { bottomAt($0) }.reversed())
        let poly = line + lower
        // a band on the mountain's foot is mid ground (the trail may pass over it); a lake's far shore too
        let stage: Stage = e.str("stage") == "fore" ? .fore : .mid
        let name = e.str("name") ?? "farBand"
        let si = addSurface(Surface(kind: .canopyFloor, name: name, top: sampleTop { xx in xx < x0 || xx > x1 ? self.H + 100 : Geo.yAt(line, xx) },
                                    bottom: along == "water" ? (wy ?? H) + 2 : nil, xRange: x0...x1), stage: stage)
        let leaf = seasonalKey(e["leaf"]) ?? "deep"
        var g = GroundShape(polygon: poly, lip: nil, material: "leaf", haze: 0, shade: 0, surface: si, reflect: along == "water" && e.bool("reflect") != false)
        g.ink = "leaf.\(leaf).\(Int(e.num("tone") ?? 2))"
        g.inkMix = ("haze", e.num("haze") ?? 0.45)
        append(DepthItem(depth: (line.map { Double($0.y) }.min() ?? H) - 1, kind: .ground(g)), stage)
        if along == "water" { reflectShore = true }
        // standout crowns: a few, at random, never a row
        let table = species(e["species"])
        let n = Int(e.num("crowns") ?? 30)
        let (s0, s1) = e.pair("scale") ?? (0.85, 1.35)
        let crownHaze = e.num("crownHaze") ?? 0.42
        guard !table.isEmpty else { if n > 0 { skipped.insert("farBand.species") }; return }
        for _ in 0..<max(0, n) {
            let cx = x0 + r.next() * (x1 - x0)
            let gy = along == "water" ? baseAt(cx) + 1 : Geo.yAt(line, cx) + r.next() * (e.num("sink") ?? 6)
            put(table, x: cx, y: gy, perMetre: s0 + r.next() * (s1 - s0), surface: si, stage: stage, haze: crownHaze,
                reflect: along == "water" && e.bool("reflect") != false, r: &r)
        }
    }

    /// `fields`: hand-drawn field patches on a plain, larger and fewer toward the viewer (board `moshi`).
    func fieldsElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        guard let p = plains[e.str("on") ?? ""] ?? plains.values.first else { skipped.insert("fields.noPlain"); return }
        let rows = Int(e.num("rows") ?? 7)
        let (t0, t1) = e.pair("t") ?? (0, 1)
        let density = e.num("density") ?? 0.62
        let x0 = e.num("from") ?? 0, x1 = e.num("to") ?? W
        let inks = (e["inks"]?.array?.compactMap(\.string)).flatMap { $0.isEmpty ? nil : $0 } ?? ["field0", "field1", "field2", "field3"]
        var patches: [FieldPatch] = []
        for row in 0..<rows {
            let t = t0 + (t1 - t0) * (Double(row) + 0.5) / Double(rows)
            var x = x0 - 60 + r.next() * 80
            while x < x1 + 60 {
                let w = 80 + 260 * t + r.next() * 120
                let h = 6 + 40 * t * t
                let cx = x + w / 2, cy = p.y(t, cx)
                var pts: [CGPoint] = []
                for k in 0..<9 {
                    let a = Double(k) / 9 * 2 * .pi
                    pts.append(CGPoint(x: cx + cos(a) * w / 2 * (0.86 + r.next() * 0.2), y: cy + sin(a) * h / 2 * (0.8 + r.next() * 0.3)))
                }
                let ink = inks[r.int(inks.count)]
                if r.next() < density { patches.append(FieldPatch(polygon: Geo.smooth(pts, closed: true, samples: 4), role: ink)) }
                x += w + 10 + r.next() * 60
            }
        }
        if !patches.isEmpty { append(DepthItem(depth: p.y0 - 39, kind: .patches(patches)), p.stage) }
    }

    /// `road`: a road winding toward the viewer across a plain, wider as it nears.
    func roadElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        guard let p = plains[e.str("on") ?? ""] ?? plains.values.first else { skipped.insert("road.noPlain"); return }
        var centre: [(Double, Double)] = []   // (x, t)
        let given = e.points("points")
        if given.count >= 2 {
            centre = given.map { ($0[0], $0.count > 1 ? $0[1] : 0) }
        } else {
            let x0 = e.num("x") ?? 900, swing = e.num("swing") ?? 260, freq = e.num("freq") ?? 2.6, drift = e.num("drift") ?? -300
            var t = 0.0
            while t <= 1.001 { centre.append((x0 + swing * sin(t * freq) - drift * -t, t)); t += 0.05 }
        }
        let (w0, w1) = e.pair("width") ?? (1.2, 26)
        let n = Double(max(1, centre.count - 1))
        let left = centre.enumerated().map { i, c in CGPoint(x: c.0 - (w0 + w1 * pow(Double(i) / n, 1.5)), y: p.y(c.1, c.0)) }
        let right = centre.enumerated().map { i, c in CGPoint(x: c.0 + (w0 + w1 * pow(Double(i) / n, 1.5)), y: p.y(c.1, c.0)) }.reversed()
        var g = GroundShape(polygon: Geo.smooth(left + right, closed: true, samples: 5), lip: nil, material: "soil", haze: 0, shade: 0, surface: p.surface)
        g.ink = e.str("ink") ?? "road"
        append(DepthItem(depth: p.y0 - 38, kind: .ground(g)), p.stage)
    }

    // MARK: trees and plants

    /// `clump`: n trees (or plants) of a species table gathered around x with a gaussian spread.
    /// On a bank: `scale` frame units per metre, standing 2-12 units below the bank line; on a plain: depth `t`.
    func clumpElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let table = species(e["species"])
        guard !table.isEmpty else { skipped.insert("clump.species"); return }
        let cx = xValue(e["x"], 800), n = Int(e.num("n") ?? 4), spread = e.num("spread") ?? 60
        let onName = e.str("on")
        let t0 = e.num("t")
        let (dy0, dy1) = e.pair("sink") ?? (2, 12)
        for _ in 0..<max(0, n) {
            let x = cx + r.gauss() * spread
            var t = t0
            if let tt = t0 { t = max(0.02, min(0.99, tt + r.gauss() * (e.num("tSpread") ?? 0.03))) }
            guard let g = groundY(on: onName, x: x, t: t) else { skipped.insert("clump.ground"); return }
            let sBase = e.num("scale") ?? g.scale
            let s = sBase * (0.88 + r.next() * 0.24)
            let y = g.y + (t == nil ? dy0 + r.next() * (dy1 - dy0) : 1 + r.next() * 2)
            put(table, x: x, y: y, perMetre: s, surface: g.surface, stage: g.stage, haze: e.num("haze") ?? 0,
                rotation: (r.next() - 0.5) * (e.num("lean") ?? 3), r: &r)
        }
    }

    /// `framing`: one big tree (or rock) at an edge of the visible view, partly cropped, nearest of all.
    func framingElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let side = e.str("side") ?? "right"
        let inset = e.num("inset") ?? 10
        let x = e["x"] != nil ? xValue(e["x"], 0) : (side == "left" ? Double(viewport.minX) + inset : Double(viewport.maxX) - inset)
        let table: [AssetChoice] = e.str("asset").map { assets.available([AssetChoice($0)]) } ?? species(e["species"])
        guard !table.isEmpty else { skipped.insert("framing.species"); return }
        let y = e.num("y") ?? Double(viewport.maxY) + (e.num("drop") ?? 6)
        guard let g = groundY(on: e.str("on"), x: x, t: 0.99) else { skipped.insert("framing.ground"); return }
        put(table, x: x, y: max(y, g.y + 1), perMetre: e.num("scale") ?? 34, surface: g.surface, stage: g.stage,
            rotation: e.num("rotation") ?? (side == "left" ? 2 : -2), r: &r)
        // a few smaller companions on the inner side
        let companions = Int(e.num("companions") ?? 0)
        for _ in 0..<companions {
            let cx = x + (side == "left" ? 1 : -1) * (60 + r.next() * 120)
            guard let cg = groundY(on: e.str("on"), x: cx, t: 0.95) else { continue }
            put(table, x: cx, y: cg.y + 4 + r.next() * 10, perMetre: (e.num("scale") ?? 34) * (0.45 + r.next() * 0.25),
                surface: cg.surface, stage: cg.stage, rotation: (r.next() - 0.5) * 4, r: &r)
        }
    }

    /// `scatter`: lone trees in the open on a plain, more of them far away, never in a row
    /// (board acacias): depth t = u^power * tMax, with a minimum distance between them.
    func scatterElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let table = species(e["species"])
        guard !table.isEmpty, let p = plains[e.str("on") ?? ""] ?? plains.values.first else { skipped.insert("scatter.species"); return }
        let n = Int(e.num("n") ?? 16)
        let power = e.num("power") ?? 1.6, (tMin, tMax) = e.pair("t") ?? (0, 0.9)
        let x0 = e.num("from") ?? 0, x1 = e.num("to") ?? W
        let hazeFar = e.num("haze") ?? 0.25
        let avoid = (e["avoid"]?.array ?? []).compactMap { $0.array?.compactMap(\.number) }.filter { $0.count >= 2 }
        var placed: [(Double, Double)] = []
        var tries = 0
        while placed.count < n && tries < n * 12 {
            tries += 1
            let t = tMin + pow(r.next(), power) * (tMax - tMin)
            let x = x0 + r.next() * (x1 - x0)
            let s = p.scale(t)
            if placed.contains(where: { abs($0.0 - x) < 40 * s / 1.6 && abs($0.1 - t) < 0.04 }) { continue }
            if avoid.contains(where: { abs($0[0] - x) < ($0.count > 2 ? $0[2] : 60) && (abs($0[1] - t) < 0.08) }) { continue }
            placed.append((x, t))
            put(table, x: x, y: p.y(t, x) + 1, perMetre: s * (0.85 + r.next() * 0.3), surface: p.surface, stage: p.stage,
                haze: (1 - t) * hazeFar, r: &r)
        }
    }

    /// `village`: clusters of houses along a road or on the flat, each house with a garden and the odd
    /// shade tree; sizes follow depth; houses keep a gap so they never stack into a block (board `cluster`).
    func villageElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let houses = species(e["houses"])
        guard !houses.isEmpty else { skipped.insert("village.houses"); return }
        let gardens = species(e["gardens"])
        let shade = species(e["shade"])
        let onName = e.str("on")
        let plain = plains[onName ?? ""] ?? (banks[onName ?? ""] == nil ? plains.values.first : nil)
        let roofs = e["roofs"]?.object?.compactMap { k, v in v.number.map { (k, $0) } }.sorted { $0.0 < $1.0 } ?? [("roof.rust", 0.55)]
        let walls = (e["walls"]?.array?.compactMap(\.string)) ?? []
        let wallChance = e.num("wallChance") ?? 0.35
        let (g0, g1) = e.pair("garden") ?? (1, 3)
        let shadeChance = e.num("shadeChance") ?? 0.6
        let gap = e.num("gap") ?? 24
        let (sp0, sp1) = e.pair("spread") ?? (60, 220)
        let tSpread = e.num("tSpread") ?? 0.06
        let sizeK = e.num("size") ?? 1
        for c in e.points("at") where c.count >= 2 {
            let cx = c[0]
            var placed: [(Double, Double)] = []
            if let p = plain {
                let ct = c[1], n = Int(c.count > 2 ? c[2] : 6)
                var made = 0, tries = 0
                while made < n && tries < n * 20 {
                    tries += 1
                    let t = max(0.02, min(0.98, ct + r.gauss() * tSpread))
                    let s = p.scale(t) * sizeK
                    let x = cx + r.gauss() * (sp0 + sp1 * t)
                    if placed.contains(where: { abs($0.0 - x) < gap * s / 1.6 && abs($0.1 - t) < 0.035 }) { continue }
                    placed.append((x, t))
                    made += 1
                    house(houses, x: x, y: p.y(t, x) + 1, s: s, surface: p.surface, stage: p.stage, haze: (1 - t) * (e.num("haze") ?? 0.12),
                          roofs: roofs, walls: walls, wallChance: wallChance, r: &r)
                    let ng = Int(g0) + r.int(Int(g1 - g0) + 1)
                    if !gardens.isEmpty {
                        for _ in 0..<ng {
                            let bx = x + (r.chance(0.5) ? -1 : 1) * (14 + r.next() * 14) * s / 1.6
                            put(gardens, x: bx, y: p.y(t, bx) + 2 + r.next() * 3, perMetre: s * (0.9 + r.next() * 0.3), surface: p.surface,
                                stage: p.stage, haze: (1 - t) * 0.1, rotation: (r.next() - 0.5) * 6, r: &r)
                        }
                    }
                    if !shade.isEmpty && r.chance(shadeChance) {
                        let tx = x + (r.next() - 0.5) * 50 * s / 1.6
                        put(shade, x: tx, y: p.y(t, tx) + 3, perMetre: s * 0.85, surface: p.surface, stage: p.stage, haze: (1 - t) * 0.1, r: &r)
                    }
                }
            } else if let g = groundY(on: onName, x: cx, t: nil) {
                // along a bank or shore line: x, n; scale from the element or the bank
                let n = Int(c[1])
                let s = (e.num("scale") ?? g.scale) * sizeK
                var made = 0, tries = 0
                while made < n && tries < n * 20 {
                    tries += 1
                    let x = cx + r.gauss() * sp0
                    if placed.contains(where: { abs($0.0 - x) < gap * s / 1.6 }) { continue }
                    placed.append((x, 0))
                    made += 1
                    guard let gx = groundY(on: onName, x: x, t: nil) else { continue }
                    let y = gx.y + (e.num("sink") ?? 1) + r.next() * 2
                    house(houses, x: x, y: y, s: s, surface: gx.surface, stage: stageFor(y, e), haze: e.num("haze") ?? 0,
                          roofs: roofs, walls: walls, wallChance: wallChance, r: &r)
                    if !gardens.isEmpty {
                        for _ in 0..<(Int(g0) + r.int(Int(g1 - g0) + 1)) {
                            let bx = x + (r.chance(0.5) ? -1 : 1) * (14 + r.next() * 14) * s / 1.6
                            guard let gb = groundY(on: onName, x: bx, t: nil) else { continue }
                            put(gardens, x: bx, y: gb.y + 1 + r.next() * 2, perMetre: s * (0.9 + r.next() * 0.3), surface: gb.surface,
                                stage: stageFor(gb.y + 1, e), haze: e.num("haze") ?? 0, r: &r)
                        }
                    }
                    if !shade.isEmpty && r.chance(shadeChance) {
                        let tx = x + (r.next() - 0.5) * 50 * s / 1.6
                        guard let gt = groundY(on: onName, x: tx, t: nil) else { continue }
                        put(shade, x: tx, y: gt.y + 1.5, perMetre: s * 0.85, surface: gt.surface, stage: stageFor(gt.y + 1.5, e),
                            haze: e.num("haze") ?? 0, r: &r)
                    }
                }
            }
        }
    }

    func house(_ houses: [AssetChoice], x: Double, y: Double, s: Double, surface: Int, stage: Stage, haze: Double,
               roofs: [(String, Double)], walls: [String], wallChance: Double, r: inout SceneRNG) {
        var tints: [String: String] = [:]
        var u = r.next()
        for (k, w) in roofs { u -= w; if u < 0 { tints["roof"] = k; break } }
        if !walls.isEmpty && r.chance(wallChance) { tints["wall"] = walls[r.int(walls.count)] }
        put(houses, x: x, y: y, perMetre: s, surface: surface, stage: stage, haze: haze, tints: tints, r: &r)
    }

    // MARK: rocks, cairn, pole, flags

    /// `rocks`: boulders at `at: [[x, s], ...]` (s = frame units per metre) on a bank, or `[[x, t, s]]` on a plain.
    func rocksElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let table = e["species"] != nil ? species(e["species"]) : assets.available([AssetChoice("rock/boulder")])
        guard !table.isEmpty else { skipped.insert("rocks"); return }
        let tint = e.str("tint").map { ["rock": $0] } ?? [:]
        var list = e.points("at")
        if list.isEmpty, let n = e.num("n") {
            let x0 = e.num("from") ?? 0, x1 = e.num("to") ?? W
            let (s0, s1) = e.pair("scale") ?? (8, 14)
            list = (0..<Int(n)).map { _ in [x0 + r.next() * (x1 - x0), s0 + r.next() * (s1 - s0)] }
        }
        for v in list where v.count >= 2 {
            let plainHere = plains[e.str("on") ?? ""] != nil
            let x = v[0]
            let t: Double? = plainHere ? v[1] : nil
            let s = plainHere ? (v.count > 2 ? v[2] : 9) : v[1]
            guard let g = groundY(on: e.str("on"), x: x, t: t) else { continue }
            let (k0, k1) = e.pair("sink") ?? (e.num("sink") ?? 4, (e.num("sink") ?? 4) + 6)
            let y = g.y + (plainHere ? 1 : k0 + r.next() * (k1 - k0))
            put(table, x: x, y: y, perMetre: s, surface: g.surface, stage: g.stage, haze: e.num("haze") ?? 0,
                rotation: (r.next() - 0.5) * 8, tints: tint, r: &r)
        }
    }

    /// `cairn`: stacked boulders of decreasing size, slightly off-axis; its top is the anchor `name`.
    func cairnElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let x = xValue(e["x"], 300)
        guard let g = groundY(on: e.str("on"), x: x, t: e.num("t")) else { skipped.insert("cairn.ground"); return }
        let stones = e.points("stones").isEmpty ? [[46, 0], [36, 10], [29, -8], [22, 5], [16, -3]] : e.points("stones")
        let k = e.num("size") ?? 1
        var cy = g.y + (e.num("sink") ?? 12)
        var first = true
        var top: CGPoint?
        for st in stones where st.count >= 2 {
            let s = st[0] * k
            let name = s > 30 * k ? "rock/boulder-b" : "rock/boulder-a"
            guard let a = assets[name] ?? assets[assets.variants("rock/boulder").first ?? ""] else { continue }
            guard let inst = place(a.name, x: x + st[1] * k, y: cy, perMetre: s, stage: g.stage, tints: e.str("tint").map { ["rock": $0] } ?? [:],
                                   support: first ? .ground(g.surface) : .stacked, r: &r) else { continue }
            first = false
            top = inst.framePoint(CGPoint(x: 0, y: a.viewBox.minY + 2))
            cy -= s * (s > 30 * k ? 0.95 : 1.4)
        }
        if let top { anchors[e.str("name") ?? "cairn"] = top }
    }

    /// `pole`: a prayer-flag pole on the ground (steadied by two stones); its tip is the anchor `name`.
    func poleElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let x = xValue(e["x"], 1060)
        guard let g = groundY(on: e.str("on"), x: x, t: e.num("t")) else { skipped.insert("pole.ground"); return }
        let names = assets.variants(e.str("asset") ?? "structure/flag-pole")
        guard let name = names.first, let a = assets[name] else { skipped.insert("pole.asset"); return }
        let s = e.num("scale") ?? 42, rot = e.num("rotation") ?? 4
        let y = g.y + (e.num("sink") ?? 4)
        guard let inst = place(name, x: x, y: y, perMetre: s, stage: g.stage, rotation: rot, support: .ground(g.surface), r: &r) else { return }
        if let rb = assets["rock/boulder-b"], let ra = assets["rock/boulder-a"] {
            place(rb.name, x: x - 6, y: y + 6, perMetre: s * 0.19, stage: g.stage, support: .ground(g.surface), r: &r)
            place(ra.name, x: x + 12, y: y + 8, perMetre: s * 0.14, stage: g.stage, support: .ground(g.surface), r: &r)
        }
        anchors[e.str("name") ?? "pole"] = inst.tip(of: a)
    }

    /// `flagStrings`: lungta strings between anchors (`"cairn"`, `"pole"`) or off-frame points; an end that
    /// is neither is dropped (the string is skipped), so nothing ever hangs in the air.
    func flagStringsElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let cloths = mapping.prayerFlags()
        guard !cloths.isEmpty else { skipped.insert("flags"); return }
        for (li, s) in (e["strings"]?.array ?? []).enumerated() {
            var ends: [CGPoint] = []
            var sups: [FlagSupport] = []
            for key in ["from", "to"] {
                let v = s[key]
                if let name = v?.string, let p = anchors[name] {
                    // tied a little way down the top stone or the shaft (at most 5 units from the anchor)
                    let off = s[key + "Offset"]?.array?.compactMap(\.number) ?? []
                    var q = p
                    if off.count >= 2 {
                        let d = max(1e-9, hypot(off[0], off[1])), k = min(1, 5 / d)
                        q = CGPoint(x: Double(p.x) + off[0] * k, y: Double(p.y) + off[1] * k)
                    }
                    ends.append(q)
                    sups.append(name.hasPrefix("pole") ? .poleTip(q) : .cairn(q))
                } else if let a = v?.array?.compactMap(\.number), a.count >= 2 {
                    let p = CGPoint(x: a[0], y: a[1])
                    ends.append(p)
                    sups.append(.offFrame)
                } else {
                    skipped.insert("flags.anchor")
                }
            }
            guard ends.count == 2 else { continue }
            // an end in the frame must be an anchor
            let ok = zip(ends, sups).allSatisfy { p, sup in
                if case .offFrame = sup { return p.x < 0 || p.x > 1600 || p.y > 900 }
                return true
            }
            guard ok else { skipped.insert("flags.unsupported"); continue }
            let len = hypot(Double(ends[1].x - ends[0].x), Double(ends[1].y - ends[0].y))
            let spacing = s["spacing"]?.number ?? e.num("spacing") ?? 46
            let n = max(2, Int((len / spacing).rounded()))
            let size = s["size"]?.number ?? e.num("size") ?? 115
            var flags: [FlagCloth] = []
            for i in 1..<n {
                guard let pick = mapping.pick(cloths, &r), let ca = assets[pick.name] else { continue }
                let scale = ca.heightM * size * (0.85 + r.next() * 0.3) / Double(ca.unitHeight)
                flags.append(FlagCloth(u: Double(i) / Double(n), asset: pick.name, scale: scale, color: (i - 1) % 5,
                                       fade: r.next() * 0.25, lean: (r.next() - 0.5) * 10, phase: Double(i) * 0.9 + Double(li) * 2.1))
            }
            flagStrings.append(FlagString(from: ends[0], to: ends[1], sag: s["sag"]?.number ?? 50, flags: flags,
                                          seed: UInt32(li * 17) &+ SceneRNG.hash(m.id), fromSupport: sups[0], toSupport: sups[1]))
        }
    }

    // MARK: landmarks, boats

    /// `landmark`: one named asset (torii, chorten, church, wheel) at x on a bank or plain, `h` frame units tall
    /// (or `scale` frame units per metre).
    func landmarkElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let choices: [AssetChoice] = e.str("asset").map { assets.available([AssetChoice($0)]) } ?? mapping.landmark(e.str("kind") ?? "")
        guard let pick = mapping.pick(choices, &r), let a = assets[pick.name] else { skipped.insert("landmark.\(e.str("asset") ?? e.str("kind") ?? "?")"); return }
        let x = xValue(e["x"], 800)
        guard let g = groundY(on: e.str("on"), x: x, t: e.num("t")) else { skipped.insert("landmark.ground"); return }
        let pm = e.num("h").map { $0 / a.heightM } ?? e.num("scale") ?? g.scale
        let y = e.num("y").map { max($0, g.y) } ?? g.y + (e.num("sink") ?? 1)
        place(pick.name, x: x, y: y, perMetre: pm, stage: stageFor(y, e), tint: pick.tint, haze: e.num("haze") ?? 0,
              support: .ground(g.surface), reflect: e.bool("reflect") ?? false, r: &r)
    }

    /// `boats`: lanes of boats crossing the water (`asset`, `y`, `size`, `period`, `reverse`).
    func boatsElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        for (i, l) in (e["lanes"]?.array ?? []).enumerated() {
            let kind: BoatLane.Kind = l["kind"]?.string == "sail" ? .sail : .ship
            let asset = l["asset"]?.string.flatMap { name in assets.variants(name).first }
            if l["asset"]?.string != nil && asset == nil { skipped.insert("boats.\(l["asset"]?.string ?? "")") }
            boats.append(BoatLane(kind: kind, asset: asset, y: l["y"]?.number ?? (wy.map { $0 + 30 } ?? 700),
                                  from: l["from"]?.number ?? -80, to: l["to"]?.number ?? W + 80,
                                  period: l["period"]?.number ?? 200, offset: l["offset"]?.number ?? Double(i) * 53 + r.next() * 20,
                                  size: l["size"]?.number ?? 10, reverse: l["reverse"]?.bool ?? (i % 2 == 1),
                                  hull: l["hull"]?.string ?? "hull"))
        }
    }
}
