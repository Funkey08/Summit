import CoreGraphics
import Foundation
import SummitCore

// `skyline`: a city seen across water or a plain. Distant, hazed, irregular stepped
// silhouettes in a few depth layers (the back one can climb the hero's slope, like Hong Kong's
// Mid-Levels), varied roof tops (setbacks, tanks, slants, masts, a few pointed crowns), a few
// landmark towers from the asset library, and at night sparse warm window lights mirrored as
// short dashes in the water. Never uniform window stripes, never a wall of identical boxes.

struct SkylineLayerSpec {
    var haze: Double
    var heights: (Double, Double)?
    var profile: [CGPoint]
    var climb: Double?
    var width: (Double, Double)
    var gap: (Double, Double)
    var lift: Double
    var tall: Double
    var tones: [(String, Double)]
    var windowScale: Double
    var roofs: [String: Double]
    /// 0 = a flat hazed silhouette (no shade, no lit edge), 1 = full detail.
    var detail: Double
    /// Share of buildings that light up at night.
    var lit: Double
    /// Rows of buildings standing on the hero's slope behind the city (Mid-Levels), top row first:
    /// (rows, reach = how far up the slope the top row stands, 0...1).
    var slope: (Int, Double)?
    /// One stepped mass in a single tone (no shade, no lit edge, no gaps): the city behind the city.
    var mass: Bool
    /// Weighted roof tones of pitched roofs (`roof.rust`, `roof.tin`...).
    var roofTones: [(String, Double)] = []
    /// Roof pitch range (rise over half the width) of pitched roofs.
    var pitch: (Double, Double) = (0.35, 0.6)
    /// Share of buildings that show their windows by day (`dayWindows`, layer or element; 0 = none, the default),
    /// plus a parapet lip on every flat top when above 0: the town look's detail, on a skyline.
    var dayWindows: Double = 0
}

extension BuildContext {
    func skylineElement(_ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let base = e.num("y") ?? wy ?? (hz + 4)
        let x0 = xValue(e["from"], -20), x1 = xValue(e["to"], 1620)
        let lightsK = e.num("lights") ?? 0.14
        let defaultTones = parseTones(e["tones"]) ?? [("wall.cream", 3), ("wall.concrete", 3), ("wall.white", 2), ("glass", 2),
                                                       ("wall.stone", 1), ("wall.peach", 0.5), ("wall.mint", 0.4)]
        let layerList = e["layers"]?.array ?? [.object(["haze": .number(0.42), "climb": .number(0.3), "width": .array([.number(6), .number(11)])]),
                                                .object(["haze": .number(0.2), "height": .array([.number(30), .number(90)])]),
                                                .object(["haze": .number(0.08), "height": .array([.number(10), .number(24)]),
                                                         "width": .array([.number(16), .number(40)]), "gap": .array([.number(2), .number(12)])])]
        let n = layerList.count
        let stage = stageFor(base, e)
        // the ground the city stands on (landmark towers need a surface)
        let si = addSurface(Surface(kind: .ground, name: e.str("name") ?? "city", top: sampleTop { _ in base - Double(n) - 1 },
                                    bottom: base + 2, xRange: max(-40, x0)...min(1640, max(x0 + 1, x1))), stage: stage)
        var lights: [GlitterBar] = []
        for (li, L) in layerList.enumerated() {
            let spec = SkylineLayerSpec(
                haze: L["haze"]?.number ?? 0.2,
                heights: pairOf(L["height"]),
                profile: (L["profile"]?.array ?? []).compactMap { $0.array?.compactMap(\.number) }.filter { $0.count >= 2 }
                    .map { CGPoint(x: $0[0], y: $0[1]) }.sorted { $0.x < $1.x },
                climb: L["climb"]?.number,
                width: pairOf(L["width"]) ?? (10, 22),
                gap: pairOf(L["gap"]) ?? (0, 3),
                lift: L["lift"]?.number ?? Double(n - 1 - li),
                tall: L["tall"]?.number ?? 0.1,
                tones: parseTones(L["tones"]) ?? defaultTones,
                windowScale: L["windows"]?.number ?? (0.7 + 0.3 * Double(li) / Double(max(1, n - 1))),
                roofs: (L["roofs"]?.object ?? [:]).compactMapValues(\.number),
                detail: L["detail"]?.number ?? 1,
                lit: L["lit"]?.number ?? 1,
                slope: L["slope"].map { (Int($0["rows"]?.number ?? 4), $0["reach"]?.number ?? 0.33) },
                mass: L["mass"]?.bool ?? false,
                roofTones: parseTones(L["roofTones"] ?? e["roofTones"]) ?? [],
                pitch: pairOf(L["pitch"] ?? e["pitch"]) ?? (0.35, 0.6),
                dayWindows: L["dayWindows"]?.number ?? e.num("dayWindows") ?? 0)
            let yb = base - spec.lift
            let from = xValue(L["from"], x0), to = xValue(L["to"], x1)
            if let onName = L["on"]?.string ?? e.str("on") {
                groundedSkylineLayer(L, li: li, spec: spec, on: onName, from: from, to: to, lightsK: lightsK, e, &r)
                continue
            }
            if let (rows, reach) = spec.slope {
                // buildings standing on the hillside in rows, the farther (higher) rows first and sparser
                for k in 0..<max(1, rows) {
                    // the last row stands at the shore, the first `reach` of the way up the slope
                    let f = reach * (1 - Double(k) / Double(max(1, rows - 1)))
                    var buildings: [SkylineBuilding] = []
                    var x = from - r.next() * spec.width.1
                    var guardN = 0
                    // the top row thins out into the trees
                    let sparse = f / max(0.01, reach)
                    var runTone = pickTone(spec.tones, &r), runLeft = 0
                    while x < to && guardN < 600 {
                        guardN += 1
                        let w = r.range(spec.width.0, spec.width.1)
                        let rise = yb - ridgeY(peak, x + w / 2)
                        let bx = x
                        x += w + r.range(spec.gap.0, spec.gap.1) + (k == 0 ? r.range(0, 2.5) * w * sparse : 0)
                        guard rise > (k == rows - 1 ? 0 : 60) else { continue }
                        let by = yb - f * rise + r.range(-3, 3)
                        let (h0, h1) = spec.heights ?? (12, 30)
                        let h = r.range(h0, h1) * (1 - 0.25 * f / max(0.01, reach))
                        // never above the slope's own line
                        guard by - h > ridgeY(peak, bx + w / 2) + 12 else { continue }
                        if runLeft <= 0 { runTone = pickTone(spec.tones, &r); runLeft = 2 + r.int(4) }
                        runLeft -= 1
                        var b = building(x: bx, w: w, h: h, yb: by, spec: spec, lightsK: lightsK, r: &r)
                        if r.chance(0.75) { b.tone = runTone }
                        if spec.mass { b.tone = spec.tones.first?.0 ?? b.tone; b.variation = 0 }
                        if spec.detail < 0.5 || spec.mass { b.shade = []; b.lit = [] }
                        if !r.chance(spec.lit) { b.windows = Array(b.windows.prefix(b.windows.count / 5)) }
                        buildings.append(b)
                    }
                    append(DepthItem(depth: yb - 0.9 + Double(k) * 0.01, kind: .skyline(SkylineLayer(index: li, buildings: buildings,
                                                                                                    haze: spec.haze * (1 + 0.25 * f)))), stage)
                }
                continue
            }
            var buildings: [SkylineBuilding] = []
            var x = from - r.next() * spec.width.1
            var guardN = 0
            // neighbours share a tone family for a few buildings (a block of one developer, one era),
            // so the street reads as runs of colour rather than speckle
            var runTone = pickTone(spec.tones, &r), runLeft = 0
            while x < to && guardN < 900 {
                guardN += 1
                if runLeft <= 0 { runTone = pickTone(spec.tones, &r); runLeft = 2 + r.int(4) }
                runLeft -= 1
                let w = r.range(spec.width.0, spec.width.1) * (r.chance(0.15) ? 1.5 : 1)
                var hT: Double
                if let climb = spec.climb {
                    hT = climb * max(0, yb - ridgeY(peak, x + w / 2))
                } else if !spec.profile.isEmpty {
                    hT = Geo.yAt(spec.profile, x + w / 2)
                } else if let (h0, h1) = spec.heights {
                    hT = r.range(h0, h1)
                } else {
                    hT = 40
                }
                // a climbing band keeps its line (0.72-1); a district varies more (0.6-1)
                var h = hT * (spec.climb != nil ? r.range(0.72, 1.0) : !spec.profile.isEmpty ? r.range(0.6, 1.0) : 1)
                if r.chance(spec.tall) { h *= r.range(1.2, 1.45) }
                if let (h0, _) = spec.heights { h = max(h, h0 * 0.7) }
                if h > 1 {
                    var b = building(x: x, w: w, h: h, yb: yb, spec: spec, lightsK: lightsK, r: &r)
                    if r.chance(0.75) { b.tone = runTone }
                    if spec.mass { b.tone = spec.tones.first?.0 ?? b.tone; b.variation = 0 }
                    if spec.detail < 0.5 || spec.mass { b.shade = []; b.lit = [] }
                    if !r.chance(spec.lit) { b.windows = Array(b.windows.prefix(b.windows.count / 5)) }
                    buildings.append(b)
                }
                x += w + r.range(spec.gap.0, spec.gap.1)
            }
            if (L["look"]?.string ?? e.str("look")) == "blocks" && !spec.mass && spec.detail >= 0.5 {
                // the `blocks` look: each building drawn like a town's block, in the towns' inks
                let VX = e.num("vanish") ?? 800, HY = e.num("horizon") ?? (yb - 6)
                let share = L["dayWindows"]?.number ?? e.num("dayWindows") ?? 0.75
                for (i, b) in buildings.enumerated() {
                    let o = cityBlock(b, VX: VX, HY: HY, dayShare: share, windowScale: spec.windowScale)
                    // about one building in nine stays dark at night (a hash of its place: no draw from the stream)
                    let dark = Int(abs(Double(b.box.minX)) * 7) % 9 == 0
                    appendArt(o.shapes, windows: dark ? [] : b.windows, haze: spec.haze, depth: yb - 0.5 + Double(i) * 1e-7, stage: stage)
                }
            } else {
                append(DepthItem(depth: yb - 0.5, kind: .skyline(SkylineLayer(index: li, buildings: buildings, haze: spec.haze))), stage)
            }
            // the busiest buildings throw broken streaks of light on the water: the nearer layers long and bright,
            // the farther ones (a city across the harbour) shorter, fainter and fewer (`streaks`: share of buildings)
            if let wy, abs(base - wy) < 6 {
                let near = li >= n - 2
                let closeness = n <= 1 ? 1 : Double(li) / Double(n - 1)
                let share = L["streaks"]?.number ?? (near ? 0.4 : 0.24)
                var lr = near ? r : rng("skyline-lights:\(li)")
                for b in buildings where b.windows.count > (near ? 6 : 3) && lr.chance(share) {
                    let xs = b.windows.map { Double($0.midX) }
                    var cx = xs[lr.int(xs.count)]
                    let k = near ? 3 + lr.int(6) : 2 + lr.int(3) + Int(closeness * 3)
                    var yy = wy + 2 + lr.next() * 3
                    let bright = near ? 1 : 0.55 + 0.35 * closeness
                    for j in 0..<k {
                        if yy > H { break }
                        if !lr.chance(0.18) {
                            let ww = lr.range(1.4, 5) * (1 + Double(j) * 0.1) * (near ? 1 : 0.7 + 0.3 * closeness)
                            lights.append(GlitterBar(rect: CGRect(x: cx - ww / 2, y: yy, width: ww, height: lr.range(0.8, 1.4)),
                                                     opacity: lr.range(0.45, 0.85) * (1 - Double(j) / Double(k + 2)) * bright, phase: lr.next() * 6.28))
                        }
                        yy += lr.range(2, 6) + Double(j) * 0.9
                        cx += lr.range(-1.6, 1.6)
                    }
                }
                if near { r = lr }
            }
        }
        harbourLights += lights
        // landmark towers from the asset library, in their layer
        for lm in e["landmarks"]?.array ?? [] {
            guard let name = lm["asset"]?.string, let a = assets[name] ?? assets[assets.variants(name).first ?? ""] else {
                skipped.insert("skyline.\(lm["asset"]?.string ?? "?")"); continue
            }
            let li = Int(lm["layer"]?.number ?? Double(n - 2))
            let lift = layerList.indices.contains(li) ? (layerList[li]["lift"]?.number ?? Double(n - 1 - li)) : 0
            let h = lm["h"]?.number ?? 120
            let hazeL = layerList.indices.contains(li) ? (layerList[li]["haze"]?.number ?? 0.2) : 0.2
            let lx = xValue(lm["x"], 800)
            let tints = (lm["tint"]?.string).map { ["glass": $0, "wall": $0] } ?? [:]
            if let onName = lm["on"]?.string ?? (layerList.indices.contains(li) ? layerList[li]["on"]?.string : nil) ?? e.str("on") {
                // a landmark among houses that stand on a bank or plain stands on that ground too
                let t = lm["t"]?.number ?? (layerList.indices.contains(li) ? layerList[li]["t"]?.number : nil)
                guard let g = groundY(on: onName, x: lx, t: t) else { skipped.insert("skyline.landmark.ground"); continue }
                let y = g.y + (lm["sink"]?.number ?? 1)
                place(a.name, x: lx, y: y, perMetre: h / a.heightM, stage: g.stage, tints: tints, haze: lm["haze"]?.number ?? hazeL,
                      support: .ground(g.surface), r: &r)
                continue
            }
            place(a.name, x: lx, y: base - lift, perMetre: h / a.heightM, stage: stage,
                  tints: tints, haze: lm["haze"]?.number ?? hazeL,
                  support: .ground(si), r: &r)
        }
    }

    func pickTone(_ tones: [(String, Double)], _ r: inout SceneRNG) -> String {
        let tot = tones.reduce(0) { $0 + $1.1 }
        var u = r.next() * tot
        for (k, w) in tones { u -= w; if u <= 0 { return k } }
        return tones.first?.0 ?? "wall.cream"
    }

    func pairOf(_ v: JSONValue?) -> (Double, Double)? {
        guard let a = v?.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
        return (x, y)
    }

    func parseTones(_ v: JSONValue?) -> [(String, Double)]? {
        guard let a = v?.array, !a.isEmpty else { return nil }
        return a.compactMap { t in
            if let s = t.string { return (s, 1) }
            if let p = t.array, let s = p.first?.string { return (s, p.count > 1 ? (p[1].number ?? 1) : 1) }
            return nil
        }
    }

    /// One building: an irregular stepped silhouette (body + setback tiers, roof boxes, a slant or a
    /// mast or a pointed crown), a slight lean, a shaded side away from the light, and sparse night windows.
    func building(x: Double, w: Double, h: Double, yb: Double, spec: SkylineLayerSpec, lightsK: Double, r: inout SceneRNG) -> SkylineBuilding {
        // roof kind by weight
        // mostly flat tops with setbacks and roof boxes; spires and masts are rare, so the few landmarks lead
        var weights: [String: Double] = ["flat": 0.34, "setback": 0.26, "boxes": 0.24, "slant": 0.07, "mast": 0.05, "crown": 0.03, "twin": 0.01]
        for (k, v) in spec.roofs { weights[k] = v }
        if h < 14 { weights["crown"] = 0; weights["mast"] = (weights["mast"] ?? 0) * 0.3; weights["twin"] = 0 }
        let kinds = weights.keys.sorted()
        let tot = kinds.reduce(0) { $0 + max(0, weights[$1] ?? 0) }
        var u = r.next() * tot
        var kind = "flat"
        for k in kinds { u -= max(0, weights[k] ?? 0); if u <= 0 { kind = k; break } }
        if kind == "gable" || kind == "hip" || kind == "saddle" {
            return pitchedBuilding(kind: kind, x: x, w: w, h: h, yb: yb, spec: spec, lightsK: lightsK, r: &r)
        }
        // blocks: (xL, xR, top at xL, top at xR)
        let top = yb - h
        var blocks: [(Double, Double, Double, Double)] = []
        let tilt = r.range(-0.35, 0.35)
        switch kind {
        case "slant":
            let d = min(h * 0.18, r.range(2.5, 8))
            blocks.append(r.chance(0.5) ? (x, x + w, top, top + d) : (x, x + w, top + d, top))
        case "crown":
            let ph = min(h * 0.16, w * r.range(0.5, 0.9))
            blocks.append((x, x + w, top + tilt, top - tilt))
            let a = x + w * r.range(0.1, 0.2), b = x + w * r.range(0.8, 0.9)
            let mid = (a + b) / 2 + r.range(-0.5, 0.5)
            blocks.append((a, mid, top, top - ph))
            blocks.append((mid, b, top - ph, top))
            blocks.append((mid - 0.35, mid + 0.35, top - ph - h * 0.05, top - ph - h * 0.05))
        default:
            blocks.append((x, x + w, top + tilt, top - tilt))
        }
        if kind == "setback" {
            var xl = x, xr = x + w, t = top
            for _ in 0..<(1 + (r.chance(0.35) ? 1 : 0)) {
                let nw = (xr - xl) * r.range(0.55, 0.8)
                let off = r.range(0, (xr - xl) - nw)
                let th = min(h * 0.22, r.range(3, 3 + h * 0.12))
                xl += off; xr = xl + nw; t -= th
                blocks.append((xl, xr, t, t))
            }
        }
        if h > 6 && (kind == "boxes" || (kind == "flat" && r.chance(0.35))) {
            for _ in 0..<(1 + r.int(2)) {
                let bw = w * r.range(0.14, 0.3), bh = r.range(1.4, 3.6)
                let bx = x + r.range(0.08, 0.9 - 0.3) * w
                blocks.append((bx, bx + bw, top - bh, top - bh))
            }
        }
        if kind == "mast" || kind == "twin" {
            let mh = h * r.range(0.1, 0.24)
            let mx = x + w * r.range(0.3, 0.7)
            blocks.append((mx - 0.35, mx + 0.35, top - mh, top - mh))
            if kind == "twin" { blocks.append((mx + w * 0.18 - 0.35, mx + w * 0.18 + 0.35, top - mh * 0.8, top - mh * 0.8)) }
        }
        // the upper envelope of the blocks, as one outline
        var xs = Set<Double>()
        for b in blocks { xs.insert(b.0); xs.insert(b.1) }
        let sorted = xs.sorted()
        func topAt(_ xx: Double, _ side: Int) -> Double {
            var best = yb
            for b in blocks {
                let inside = side < 0 ? (xx > b.0 + 1e-6 && xx <= b.1 + 1e-6) : (xx >= b.0 - 1e-6 && xx < b.1 - 1e-6)
                if inside {
                    let t = b.1 > b.0 ? (xx - b.0) / (b.1 - b.0) : 0
                    best = min(best, b.2 + (b.3 - b.2) * t)
                }
            }
            return best
        }
        let lean = r.range(-0.006, 0.006)
        func sk(_ p: CGPoint) -> CGPoint { CGPoint(x: Double(p.x) + (yb - Double(p.y)) * lean, y: p.y) }
        var outline: [CGPoint] = [CGPoint(x: x, y: yb + 1.5)]
        for xx in sorted {
            let l = topAt(xx, -1), rr = topAt(xx, 1)
            if xx > x - 1e-6 { outline.append(sk(CGPoint(x: xx, y: l))) }
            if xx < x + w + 1e-6 { outline.append(sk(CGPoint(x: xx, y: rr))) }
        }
        outline.append(CGPoint(x: x + w, y: yb + 1.5))
        // dedupe consecutive points
        var clean: [CGPoint] = []
        for p in outline where clean.last.map({ abs($0.x - p.x) > 0.01 || abs($0.y - p.y) > 0.01 }) ?? true { clean.append(p) }
        let highest = clean.map { Double($0.y) }.min() ?? top
        // shade on the side away from the light, a thin lit edge on the other
        let sf = r.range(0.22, 0.4)
        let shade: [CGPoint]
        let lit: [CGPoint]
        if lightFromLeft {
            let sx = x + w * (1 - sf)
            shade = [sk(CGPoint(x: sx, y: yb + 2)), sk(CGPoint(x: sx, y: highest - 30)), CGPoint(x: x + w + 40, y: highest - 30), CGPoint(x: x + w + 40, y: yb + 2)]
            lit = [sk(CGPoint(x: x - 2, y: yb + 2)), sk(CGPoint(x: x - 2, y: highest - 30)), sk(CGPoint(x: x + max(0.9, w * 0.09), y: highest - 30)),
                   sk(CGPoint(x: x + max(0.9, w * 0.09), y: yb + 2))]
        } else {
            let sx = x + w * sf
            shade = [CGPoint(x: x - 40, y: yb + 2), CGPoint(x: x - 40, y: highest - 30), sk(CGPoint(x: sx, y: highest - 30)), sk(CGPoint(x: sx, y: yb + 2))]
            lit = [sk(CGPoint(x: x + w - max(0.9, w * 0.09), y: yb + 2)), sk(CGPoint(x: x + w - max(0.9, w * 0.09), y: highest - 30)),
                   sk(CGPoint(x: x + w + 2, y: highest - 30)), sk(CGPoint(x: x + w + 2, y: yb + 2))]
        }
        // tone
        let tot2 = spec.tones.reduce(0) { $0 + $1.1 }
        var u2 = r.next() * tot2
        var tone = spec.tones.first?.0 ?? "wall.cream"
        for (k, wgt) in spec.tones { u2 -= wgt; if u2 <= 0 { tone = k; break } }
        // night windows: sparse, irregular; some buildings dark, some busy, some floors brighter
        var windows: [CGRect] = []
        let ws = spec.windowScale
        let floorH = 2.7 * ws, colW = 2.3 * ws
        let mood = r.next()
        let p0 = lightsK / 0.14 * (mood < 0.22 ? 0.03 : mood < 0.75 ? r.range(0.08, 0.2) : r.range(0.26, 0.42))
        var fy = yb - 3 * ws
        let minY = top + 2.5 * ws
        while fy > minY {
            let floorK = r.chance(0.18) ? 2.2 : (r.chance(0.25) ? 0.3 : 1)
            var fx = x + 1.2 * ws + r.next() * colW * 0.5
            while fx < x + w - 1.4 * ws {
                if r.next() < p0 * floorK {
                    windows.append(CGRect(x: fx + (yb - fy) * lean, y: fy, width: 1.05 * ws, height: 0.85 * ws))
                }
                fx += colW
            }
            fy -= floorH
        }
        if windows.count > 160 { windows = Array(windows.prefix(160)) }
        var crown: [CGRect] = []
        if kind == "crown" || (kind == "setback" && h > 70 && r.chance(0.5)) {
            crown.append(CGRect(x: x + w * 0.25, y: top - 0.6, width: w * 0.5, height: 0.7))
        }
        if kind == "mast" || kind == "twin" { crown.append(CGRect(x: x + w * 0.5 - 0.5, y: highest - 0.5, width: 1, height: 1)) }
        var b = SkylineBuilding(outline: clean, shade: shade, lit: lit, tone: tone, variation: r.range(-1, 1), windows: windows, crown: crown)
        b.box = CGRect(x: x, y: top, width: w, height: h)
        if kind == "setback" || kind == "boxes" || kind == "flat" || kind == "mast" || kind == "twin" {
            b.parts = blocks.dropFirst().map { CGRect(x: $0.0, y: min($0.2, $0.3), width: $0.1 - $0.0, height: max(0.5, top - min($0.2, $0.3))) }
        }
        if spec.dayWindows > 0 && !spec.mass && spec.detail >= 0.5 {
            dayDetail(&b, x: x, w: w, yb: yb, top: top, lean: lean, flatTop: kind != "slant" && kind != "crown", spec: spec)
        }
        return b
    }

    /// Day detail of a skyline building (`dayWindows`): a parapet lip on a flat top and, on some buildings, window
    /// openings: punched windows in loose columns (flats) or a dark ribbon per floor (offices). Its own random stream,
    /// so the skyline's layout is the same with or without it.
    func dayDetail(_ b: inout SkylineBuilding, x: Double, w: Double, yb: Double, top: Double, lean: Double, flatTop: Bool,
                   spec: SkylineLayerSpec) {
        var dr = SceneRNG("skyline-day:\(Int(x * 8))", UInt32(max(0, Int(yb * 4))))
        let ws = spec.windowScale
        func sk(_ y: Double) -> Double { (yb - y) * lean }
        if flatTop && w > 3 { b.lips.append(CGRect(x: x - 0.3 + sk(top), y: top - 0.1, width: w + 0.6, height: max(0.55, 0.4 * ws))) }
        guard yb - top > 7, w > 4, dr.chance(spec.dayWindows) else { return }
        let fh = max(2.8, 4.2 * ws)
        var fy = top + fh * 0.8
        if dr.chance(0.35) && w > 9 {
            // ribbon windows: one dark band per floor, sometimes a floor without
            while fy < yb - fh * 0.7 {
                if dr.chance(0.9) { b.dayWindows.append(CGRect(x: x + w * 0.1 + sk(fy), y: fy, width: w * 0.8, height: max(0.5, 0.3 * fh))) }
                fy += fh
            }
        } else {
            let cols = max(1, Int(w / max(2.6, 3.4 * ws)))
            let cw = w / Double(cols)
            let ww = max(0.6, cw * 0.4), wh = max(0.7, 0.42 * fh)
            while fy < yb - fh * 0.7 {
                for c in 0..<cols where dr.chance(0.6) {
                    b.dayWindows.append(CGRect(x: x + (Double(c) + 0.5) * cw - ww / 2 + sk(fy), y: fy, width: ww, height: wh))
                }
                fy += fh
            }
        }
        if b.dayWindows.count > 200 { b.dayWindows = Array(b.dayWindows.prefix(200)) }
    }

    /// A skyline layer whose houses stand on a named bank or plain (`on`, and `t` on a plain): each
    /// house is sunk into the ground by `sink` and stands at the ground's lowest point under it, so a
    /// village steps up a slope; with `metres: true` heights, widths and gaps are metres at the
    /// ground's scale there. Each house is its own depth item, so trees on the same ground stand in
    /// front of the houses above them and behind the ones below.
    func groundedSkylineLayer(_ L: JSONValue, li: Int, spec: SkylineLayerSpec, on onName: String, from: Double, to: Double,
                              lightsK: Double, _ e: SceneComposition.Element, _ r: inout SceneRNG) {
        let t = L["t"]?.number
        guard groundY(on: onName, x: (from + to) / 2, t: t) != nil else { skipped.insert("skyline.on.\(onName)"); return }
        let metres = L["metres"]?.bool ?? e["metres"]?.bool ?? false
        let homes = L["homes"]?.bool ?? e["homes"]?.bool ?? false
        let blocks = (L["look"]?.string ?? e.str("look")) == "blocks" && !spec.mass && spec.detail >= 0.5
        let (k0, k1) = pairOf(L["sink"]) ?? (L["sink"]?.number).map { ($0, $0) } ?? (1, 3)
        var x = from - r.next() * spec.width.1 * 0.5
        var guardN = 0
        var runTone = pickTone(spec.tones, &r), runLeft = 0
        while x < to && guardN < 600 {
            guardN += 1
            guard let g0 = groundY(on: onName, x: x, t: t) else { x += 4; continue }
            let s = metres ? (L["scale"]?.number ?? e.num("scale") ?? g0.scale) : 1
            if runLeft <= 0 { runTone = pickTone(spec.tones, &r); runLeft = 2 + r.int(4) }
            runLeft -= 1
            let w = r.range(spec.width.0, spec.width.1) * s
            guard let g1 = groundY(on: onName, x: x + w, t: t) else { x += w; continue }
            let sink = r.range(k0, k1)
            let lowest = max(g0.y, g1.y), highest = min(g0.y, g1.y)
            let yb = lowest + sink - spec.lift
            var h: Double
            if !spec.profile.isEmpty {
                // a district of towers on its ground peaks where the real towers are, like a flat-based layer
                h = Geo.yAt(spec.profile, x + w / 2) * r.range(0.6, 1.0) * s
            } else {
                let (h0, h1) = spec.heights ?? (4, 9)
                h = r.range(h0, h1) * s
            }
            if r.chance(spec.tall) { h *= r.range(1.2, 1.45) }
            // measured from the uphill side, so the roofline stands clear of the slope
            h += lowest - highest
            var b = building(x: x, w: w, h: h, yb: yb, spec: spec, lightsK: lightsK, r: &r)
            if homes && b.roof.isEmpty {
                // one- and two-storey homes light a window or two, never a tower's grid
                b.windows = homeWindows(x: x, w: w, yb: yb, wallTop: yb - h, lean: 0, spec: spec, lightsK: lightsK, r: &r)
            }
            if r.chance(0.75) { b.tone = runTone }
            if spec.mass {
                b.tone = spec.tones.first?.0 ?? b.tone; b.variation = 0; b.roofTone = nil
                for i in b.roof.indices { b.roof[i].shade = false }
            }
            if spec.detail < 0.5 || spec.mass { b.shade = []; b.lit = [] }
            if !r.chance(spec.lit) { b.windows = Array(b.windows.prefix(b.windows.count / 5)) }
            if blocks, let g = artGround(onName) {
                // the `blocks` look on a ground (towers among a town's houses): drawn in the town's order, and left out
                // where a nearer ground would hide their walls, like the town's own houses
                if !coveredByNearer(g, x + w / 2, yb, margin: h * 0.3) {
                    let o = cityBlock(b, VX: e.num("vanish") ?? 800, HY: e.num("horizon") ?? (yb - 6),
                                      dayShare: L["dayWindows"]?.number ?? e.num("dayWindows") ?? 0.75, windowScale: spec.windowScale)
                    appendArt(o.shapes, windows: b.windows, haze: spec.haze, depth: townDepth(g, yb), stage: g.stage)
                }
            } else {
                append(DepthItem(depth: yb - 0.5, kind: .skyline(SkylineLayer(index: li, buildings: [b], haze: spec.haze))), g0.stage)
            }
            x += w + r.range(spec.gap.0, spec.gap.1) * s
        }
    }

    /// A village house with a pitched roof: `gable` shows the gable end (a triangle over the walls,
    /// its two verges in the roof tone), `hip` the eave side of a hipped roof (a trapezoid with the
    /// hip away from the light in shade), `saddle` the eave side of a gabled roof (a band with
    /// sloping verges). Walls keep the skyline's shade side and lit edge; sparse windows at night.
    func pitchedBuilding(kind: String, x: Double, w: Double, h: Double, yb: Double, spec: SkylineLayerSpec, lightsK: Double,
                         r: inout SceneRNG) -> SkylineBuilding {
        let pitch = r.range(spec.pitch.0, spec.pitch.1)
        let eave = max(0.5, w * 0.07)
        var roof: [SkylineRoofFace] = []
        var outline: [CGPoint]
        let wallTop: Double
        let lean = r.range(-0.004, 0.004)
        func sk(_ p: CGPoint) -> CGPoint { CGPoint(x: Double(p.x) + (yb - Double(p.y)) * lean, y: p.y) }
        switch kind {
        case "gable":
            let rh = min(h * 0.5, (w / 2) * pitch * 1.25)
            wallTop = yb - (h - rh)
            let apex = CGPoint(x: x + w / 2, y: wallTop - rh)
            outline = [CGPoint(x: x, y: yb + 1.5), CGPoint(x: x, y: wallTop), apex, CGPoint(x: x + w, y: wallTop), CGPoint(x: x + w, y: yb + 1.5)].map(sk)
            // the verges: a band along each slope, overhanging the walls
            let band = max(1.0, min(3.2, w * 0.13))
            let dy = eave * pitch
            let l0 = CGPoint(x: x - eave, y: wallTop + dy), r0 = CGPoint(x: x + w + eave, y: wallTop + dy)
            let top = CGPoint(x: apex.x, y: apex.y - band)
            let leftArm = [l0, top, CGPoint(x: apex.x, y: apex.y + band * 0.4), CGPoint(x: x - eave + band * 0.6, y: wallTop + dy + band)].map(sk)
            let rightArm = [CGPoint(x: apex.x, y: apex.y + band * 0.4), top, r0, CGPoint(x: x + w + eave - band * 0.6, y: wallTop + dy + band)].map(sk)
            roof = [SkylineRoofFace(points: leftArm, shade: !lightFromLeft), SkylineRoofFace(points: rightArm, shade: lightFromLeft)]
        case "hip":
            let rh = min(h * 0.45, max(w * 0.2, w * pitch * 0.6))
            wallTop = yb - (h - rh)
            outline = [CGPoint(x: x, y: yb + 1.5), CGPoint(x: x, y: wallTop), CGPoint(x: x + w, y: wallTop), CGPoint(x: x + w, y: yb + 1.5)].map(sk)
            let inset = min(w * 0.3, rh * r.range(0.8, 1.2))
            let bl = CGPoint(x: x - eave, y: wallTop + 0.6), br = CGPoint(x: x + w + eave, y: wallTop + 0.6)
            let tl = CGPoint(x: x + inset, y: wallTop - rh), tr = CGPoint(x: x + w - inset, y: wallTop - rh)
            roof = [SkylineRoofFace(points: [bl, tl, tr, br].map(sk), shade: false)]
            // the hip end away from the light, a step darker
            roof.append(lightFromLeft
                ? SkylineRoofFace(points: [CGPoint(x: tr.x, y: br.y), tr, br].map(sk), shade: true)
                : SkylineRoofFace(points: [bl, tl, CGPoint(x: tl.x, y: bl.y)].map(sk), shade: true))
        default: // saddle
            let rh = min(h * 0.45, max(w * 0.16, w * pitch * 0.5))
            wallTop = yb - (h - rh)
            outline = [CGPoint(x: x, y: yb + 1.5), CGPoint(x: x, y: wallTop), CGPoint(x: x + w, y: wallTop), CGPoint(x: x + w, y: yb + 1.5)].map(sk)
            let slope = rh * r.range(0.15, 0.35)
            let bl = CGPoint(x: x - eave, y: wallTop + 0.6), br = CGPoint(x: x + w + eave, y: wallTop + 0.6)
            let tl = CGPoint(x: x - eave + slope, y: wallTop - rh), tr = CGPoint(x: x + w + eave - slope, y: wallTop - rh)
            roof = [SkylineRoofFace(points: [bl, tl, tr, br].map(sk), shade: false)]
        }
        let highest = wallTop - h
        let sf = r.range(0.2, 0.34)
        let shade: [CGPoint], lit: [CGPoint]
        if lightFromLeft {
            let sx = x + w * (1 - sf)
            shade = [sk(CGPoint(x: sx, y: yb + 2)), sk(CGPoint(x: sx, y: highest)), CGPoint(x: x + w + 40, y: highest), CGPoint(x: x + w + 40, y: yb + 2)]
            lit = [sk(CGPoint(x: x - 2, y: yb + 2)), sk(CGPoint(x: x - 2, y: highest)), sk(CGPoint(x: x + max(0.6, w * 0.07), y: highest)),
                   sk(CGPoint(x: x + max(0.6, w * 0.07), y: yb + 2))]
        } else {
            let sx = x + w * sf
            shade = [CGPoint(x: x - 40, y: yb + 2), CGPoint(x: x - 40, y: highest), sk(CGPoint(x: sx, y: highest)), sk(CGPoint(x: sx, y: yb + 2))]
            lit = [sk(CGPoint(x: x + w - max(0.6, w * 0.07), y: yb + 2)), sk(CGPoint(x: x + w - max(0.6, w * 0.07), y: highest)),
                   sk(CGPoint(x: x + w + 2, y: highest)), sk(CGPoint(x: x + w + 2, y: yb + 2))]
        }
        let tone = pickTone(spec.tones, &r)
        let roofTone = spec.roofTones.isEmpty ? "roof.tin" : pickTone(spec.roofTones, &r)
        let windows = homeWindows(x: x, w: w, yb: yb, wallTop: wallTop, lean: lean, spec: spec, lightsK: lightsK, r: &r)
        return SkylineBuilding(outline: outline, shade: shade, lit: lit, tone: tone, variation: r.range(-1, 1), windows: windows,
                               crown: [], roof: roof, roofTone: roofTone)
    }

    /// Night windows of a home: a lit window on some floors (one in a cottage, a few in a block of flats),
    /// many homes dark, never a grid.
    func homeWindows(x: Double, w: Double, yb: Double, wallTop: Double, lean: Double, spec: SkylineLayerSpec, lightsK: Double,
                     r: inout SceneRNG) -> [CGRect] {
        var windows: [CGRect] = []
        let wallH = yb - wallTop
        let ww = max(0.9, min(3.2, w * 0.1)) * spec.windowScale
        guard wallH > ww * 2.4 else { return windows }
        let floors = max(1, min(8, Int(wallH / (ww * 3.4))))
        let pLit = min(0.9, lightsK / 0.14 * 0.45)
        for f in 0..<floors where r.chance(pLit) {
            let fx = x + r.range(0.15, 0.8) * w
            let fy = wallTop + (Double(f) + r.range(0.25, 0.6)) * wallH / Double(floors)
            windows.append(CGRect(x: fx + (yb - fy) * lean, y: fy, width: ww, height: ww * 1.15))
        }
        return windows
    }
}

extension BuildContext {
    /// A skyline building in the `blocks` look: drawn the way a town draws its blocks (a front face, the side face
    /// toward the vanishing point, the roof seen from above when it is below eye level or a cornice above it, setback
    /// tiers and roof boxes as boxes of their own, sparse dark windows by day) in the same theme inks as the towns,
    /// so a city and a village in one view read as one hand. Its own random stream: the layout is the skyline's.
    func cityBlock(_ b: SkylineBuilding, VX: Double, HY: Double, dayShare: Double, windowScale ws: Double) -> ArtPiece {
        var o = ArtPiece()
        var r = SceneRNG("city-block", UInt32(max(0, Int(Double(b.box.minX) * 8 + 8000))))
        func ink(_ k: Int, _ shift: Double = 0) -> ArtInk {
            if b.tone.hasPrefix("wall.") { return ArtInk("\(b.tone).\(k)", shift: shift) }
            return ArtInk("mat.\(b.tone)", shift: shift + (k == 2 ? -0.16 : k == 1 ? 0.06 : 0))
        }
        func P(_ x: Double, _ y: Double) -> CGPoint { CGPoint(x: x, y: y) }
        func box(_ x: Double, _ top: Double, _ w: Double, _ yb: Double) {
            guard w > 0.3, yb - top > 0.3 else { return }
            if w < 1.2 { o.rect(x, top, w, yb - top, ink(2, -0.05)); return }   // a mast
            o.rect(x, top, w, yb - top, ink(0))
            let cx = x + w / 2
            let ex = cx < VX ? x + w : x
            let d = abs(VX - ex)
            let t = d > 1 && abs(VX - cx) > w * 0.5 ? min(0.08, 0.3 * w / d) : 0
            if t > 0 {
                let lit = (ex > cx) ? !lightFromLeft : lightFromLeft
                o.add([P(ex, yb), P(ex, top), P(ex + (VX - ex) * t, top + (HY - top) * t), P(ex + (VX - ex) * t, yb + (HY - yb) * t)],
                      ink(lit ? 1 : 2, lit ? 0.04 : -0.06))
            }
            if top > HY + 0.5 && t > 0 {
                // below eye level: the flat roof seen from above, a step lighter, with its lip
                o.add([P(x, top), P(x + w, top), P(x + w + (VX - x - w) * t, top + (HY - top) * t), P(x + (VX - x) * t, top + (HY - top) * t)],
                      ink(1, 0.1))
            }
            o.rect(x - 0.25, top - 0.6, w + 0.5, 0.7, ink(0, 0.12))   // the parapet or cornice
        }
        let x = Double(b.box.minX), w = Double(b.box.width), top = Double(b.box.minY), yb = Double(b.box.maxY)
        box(x, top, w, yb + 1.5)
        for p in b.parts { box(Double(p.minX), Double(p.minY), Double(p.width), top) }
        // windows by day: punched openings in loose columns, or a dark band per floor (offices, glass)
        if yb - top > 7, w > 4, r.chance(dayShare) {
            let fh = max(2.8, 4.0 * ws)
            var fy = top + fh * 0.8
            if b.tone == "glass" || (w > 9 && r.chance(0.3)) {
                while fy < yb - fh * 0.7 {
                    if r.chance(0.9) { o.rect(x + w * 0.1, fy, w * 0.8, max(0.5, 0.32 * fh), ink(2, -0.18)) }
                    fy += fh
                }
            } else {
                let cols = max(1, Int(w / max(2.8, 3.6 * ws)))
                let cw = w / Double(cols)
                let ww = max(0.6, cw * 0.4), wh = max(0.7, 0.45 * fh)
                while fy < yb - fh * 0.7 {
                    for c in 0..<cols where r.chance(0.62) {
                        o.rect(x + (Double(c) + 0.5) * cw - ww / 2, fy, ww, wh, ArtInk("wall.concrete.2", shift: -0.4))
                    }
                    fy += fh
                }
            }
        }
        return o
    }
}
