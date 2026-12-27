import CoreGraphics
import Foundation
import SummitCore

extension PlacedInstance {
    /// Asset units -> frame units, in the same order as SVG `translate rotate skewX scale`.
    public var transform: CGAffineTransform {
        var t = CGAffineTransform(translationX: anchor.x, y: anchor.y)
        t = t.rotated(by: rotation * .pi / 180)
        if skew != 0 { t = CGAffineTransform(a: 1, b: 0, c: tan(skew * .pi / 180), d: 1, tx: 0, ty: 0).concatenating(t) }
        return t.scaledBy(x: flip ? -scale : scale, y: scale)
    }

    /// Where a point of the asset (asset units) lands in the frame.
    public func framePoint(_ p: CGPoint) -> CGPoint { p.applying(transform) }

    /// The asset's tip (`data-tip`, or the top centre) in the frame.
    public func tip(of asset: SceneryAsset) -> CGPoint {
        framePoint(asset.tip ?? CGPoint(x: 0, y: asset.viewBox.minY + 2))
    }
}

extension SceneModel {
    /// Flag-string ends that hang from nothing: neither off the frame, nor at a pole tip,
    /// nor on a cairn or a stone on the ground. A correct scene returns 0.
    public func unsupportedFlagEnds(assets: AssetLibrary) -> Int {
        var holds: [CGPoint] = []
        for i in instances {
            guard let a = assets[i.asset] else { continue }
            if a.kind.contains("pole") || i.asset.contains("pole") {
                let t = i.tip(of: a)
                holds.append(t)
                // a string may be tied anywhere down the shaft
                for k in 1...40 {
                    let u = Double(k) / 40
                    holds.append(CGPoint(x: Double(t.x) + Double(i.anchor.x - t.x) * u, y: Double(t.y) + Double(i.anchor.y - t.y) * u))
                }
            }
            if a.kind.hasPrefix("rock") || i.asset.hasPrefix("rock/") || a.kind.contains("cairn") || a.kind.contains("chorten") {
                // the top of a stone holds a tied string
                holds.append(i.framePoint(CGPoint(x: 0, y: a.viewBox.minY + 2)))
                holds.append(i.anchor)
            }
        }
        func ok(_ p: CGPoint, _ s: FlagSupport) -> Bool {
            if p.x < 0 || p.x > 1600 || p.y > 900 { return true }
            if case .offFrame = s { return false }
            return holds.contains { hypot($0.x - p.x, $0.y - p.y) < 6 }
        }
        return flagStrings.reduce(0) { $0 + (ok($1.from, $1.fromSupport) ? 0 : 1) + (ok($1.to, $1.toSupport) ? 0 : 1) }
    }
}

// MARK: - clouds at their real altitude

struct CloudPlanner {
    let ctx: BuildContext

    struct Spec {
        var family: String
        var alt: Double
        var f: Double
        var x: Double
        var flip = false
        var dayOnly = false
        var mirror = false
        var front = false
        /// Kept at night (night clouds are fewer: only the ones marked or the first few).
        var night: Bool? = nil
        var scale = 1.0
        /// Volcanic smoke: drawn in ash tones, lit by the lava from below at night (opt-in).
        var smoke = false
    }

    /// Clouds of a composition: `[{"asset": "cloud/stratus-a", "alt": 2250, "f": 1, "x": 1010, "front": true,
    /// "mirror": true, "day": true, "night": false, "flip": true, "scale": 0.9}]`.
    func composed(_ list: [JSONValue]) -> [Spec] {
        list.compactMap { c in
            guard let fam = (c["asset"] ?? c["family"])?.string, let alt = c["alt"]?.number else { return nil }
            return Spec(family: fam, alt: alt, f: max(0.3, c["f"]?.number ?? 1), x: ctx.xValue(c["x"], 800), flip: c["flip"]?.bool ?? false,
                        dayOnly: c["day"]?.bool ?? false, mirror: c["mirror"]?.bool ?? false, front: c["front"]?.bool ?? false,
                        night: c["night"]?.bool, scale: c["scale"]?.number ?? 1, smoke: c["smoke"]?.bool ?? false)
        }
    }

    /// Hand-set cloud climatology for the reference views (assets-v1 board).
    static func presets(_ id: String) -> [Spec]? {
        switch id {
        case "fuji":
            return [Spec(family: "cloud/cumulus-c", alt: 2700, f: 1.9, x: 1290), Spec(family: "cloud/cumulus-a", alt: 2300, f: 1.5, x: 170, dayOnly: true),
                    Spec(family: "cloud/cumulus-b", alt: 1900, f: 3.2, x: 1500),
                    // the cloud belt across Fuji's flank, mirrored in the lake
                    Spec(family: "cloud/stratus-a", alt: 2250, f: 1, x: 1010, mirror: true, front: true),
                    Spec(family: "cloud/stratus-b", alt: 2450, f: 1.1, x: 560, flip: true, mirror: true, front: true)]
        case "kilimanjaro":
            return [Spec(family: "cloud/cumulus-a", alt: 3200, f: 1.6, x: 230, dayOnly: true), Spec(family: "cloud/cumulus-c", alt: 2400, f: 2.6, x: 1460),
                    // the belt sits on the forest zone with Kibo's snow above it
                    Spec(family: "cloud/stratus-a", alt: 2500, f: 1, x: 640, front: true),
                    Spec(family: "cloud/stratus-b", alt: 2750, f: 1.05, x: 1330, flip: true, front: true),
                    Spec(family: "cloud/cumulus-b", alt: 2900, f: 1, x: 960, front: true)]
        case "everest":
            return [Spec(family: "cloud/cumulus-a", alt: 6600, f: 2.2, x: 150, dayOnly: true),
                    // afternoon cloud on Nuptse's flank, and a sea of cloud in the valley below the viewpoint
                    Spec(family: "cloud/cumulus-b", alt: 6250, f: 1.1, x: 1220, front: true),
                    Spec(family: "cloud/stratus-a", alt: 4950, f: 1.25, x: 1150, front: true),
                    Spec(family: "cloud/stratus-b", alt: 5050, f: 1.5, x: 1500, flip: true, front: true)]
        default:
            return nil
        }
    }

    func plan() -> ([CloudInstance], [CloudInstance]) {
        let m = ctx.m
        var specs: [Spec]
        if let list = ctx.composition?["clouds"]?.array { specs = composed(list) } else { specs = Self.presets(m.id) ?? generic() }
        let night = ctx.sky.night
        if night > 0.5 {
            // night clouds: fewer and smaller, so a moonlit belt never reads as a slab
            specs.removeAll { $0.dayOnly || $0.night == false }
            // one belt piece: the one marked `"night": true`, else the first
            let markedBelt = specs.contains { $0.night == true && $0.family.contains("stratus") }
            var kept: [Spec] = []
            var belt = 0
            for s in specs {
                let isBelt = s.family.contains("stratus")
                if isBelt {
                    if markedBelt ? s.night != true : belt >= 1 { continue }
                    belt += 1
                    kept.append(s)
                    continue
                }
                kept.append(s)
            }
            // at most three: drop unmarked heaps from the end, never the belt
            while kept.count > 3, let i = kept.lastIndex(where: { !$0.family.contains("stratus") && $0.night != true }) { kept.remove(at: i) }
            specs = kept
        }
        var back: [CloudInstance] = []
        var front: [CloudInstance] = []
        var r = ctx.rng("cloud-pick")
        for s in specs {
            let names = ctx.assets.variants(s.family).isEmpty ? ctx.assets.variants("cloud/cumulus") : ctx.assets.variants(s.family)
            guard !names.isEmpty else { ctx.skipped.insert("cloud"); continue }
            let name = ctx.assets[s.family] != nil ? s.family : names[r.int(names.count)]
            guard let a = ctx.assets[name] else { continue }
            let perM = ctx.pxPerM / s.f
            let y = ctx.hz - (s.alt - m.view.elevation) * perM
            // night: smaller and softer (more haze toward the night air), never a heavy slab
            let nightK = night > 0.5 ? 0.82 : 1
            let scale = perM * a.heightM / Double(a.unitHeight) * s.scale * nightK
            var haze = min(0.5, max(0, (s.f - 1) * 0.22)) + (night > 0.5 ? 0.38 : night > 0.2 ? 0.15 : 0)
            // smoke keeps its dark body at night (the lava lights it, not the moon)
            if s.smoke { haze = min(0.5, max(0, (s.f - 1) * 0.22)) + (night > 0.5 ? 0.1 : 0) }
            var inst = CloudInstance(asset: name, anchor: CGPoint(x: s.x, y: y), scale: scale, flip: s.flip,
                                     haze: min(0.75, haze), speed: 2.2 / s.f, altitude: s.alt, distance: s.f,
                                     mirrored: s.mirror && ctx.wy != nil)
            if s.smoke { inst.smoke = true; inst.speed = 0 }
            if s.front { front.append(inst) } else { back.append(inst) }
        }
        return (back, front)
    }

    /// A plausible cloud climatology from the biome and the mountain's scale.
    func generic() -> [Spec] {
        let m = ctx.m
        var r = ctx.rng("clouds")
        let view = m.view.elevation
        let rel = max(50, m.elevation - view)
        let summitY = m.summit.y
        let hz = ctx.hz
        let pxPerM = ctx.pxPerM
        let dry = ["desert", "polar"].contains(m.biome)
        var specs: [Spec] = []
        func asset(_ fam: String) -> SceneryAsset? {
            let v = ctx.assets.variants(fam)
            return v.isEmpty ? nil : ctx.assets[v[0]]
        }
        // beside the peak, never over the summit
        func sideX(_ k: Int, halfWidth: Double) -> Double {
            let left = (60.0 + halfWidth * 0.3, Double(m.summit.x) - 240 - halfWidth * 0.5)
            let right = (Double(m.summit.x) + 240 + halfWidth * 0.5, 1540.0 - halfWidth * 0.3)
            let useLeft = (k % 2 == 0) == (m.summit.x > 800)
            let zone = useLeft ? left : right
            let alt = useLeft ? right : left
            let z = zone.1 > zone.0 ? zone : (alt.1 > alt.0 ? alt : (60.0, 1540.0))
            return z.0 + r.next() * (z.1 - z.0)
        }
        // 1. far fair-weather cumulus
        // a towering cumulus only reads when it is big; small far clouds are fair-weather heaps
        let fams = dry ? ["cloud/cumulus-b"] : ["cloud/cumulus-a", "cloud/cumulus-b", "cloud/cumulus-c"]
        let nFar = dry ? (r.chance(0.6) ? 1 : 0) : 2 + (r.chance(0.4) ? 1 : 0)
        for k in 0..<nFar {
            let fam = fams[k % fams.count]
            guard let a = asset(fam) else { continue }
            let hT = fam.hasSuffix("cumulus-c") ? r.range(85, 120) : r.range(42, k == 0 ? 100 : 70)
            let f = max(1.3, a.heightM * pxPerM / hT)
            let yT = r.range(summitY - 70, summitY + 0.45 * (hz - summitY))
            let alt = view + (hz - yT) * f / pxPerM
            let widthF = a.widthM * pxPerM / f
            specs.append(Spec(family: fam, alt: alt, f: f, x: sideX(k, halfWidth: widthF / 2), flip: r.chance(0.5), dayOnly: k == 1))
        }
        // 2. a cloud belt across the flank (wet climates, big mountains)
        if !dry, rel > 1100, !["glacier", "alpine"].contains(m.biome) || r.chance(0.35), let a = asset("cloud/stratus-a") {
            var f = r.range(1.0, 1.12)
            let hT = a.heightM * pxPerM / f
            if hT > 90 { f *= hT / 90 }
            let alt = view + rel * r.range(0.36, 0.5)
            let y = hz - (alt - view) * pxPerM / f
            if y > summitY + 70 && y < hz - 30 {
                let x = Double(m.summit.x) + r.range(-220, 220)
                specs.append(Spec(family: "cloud/stratus-a", alt: alt, f: f, x: x, flip: r.chance(0.5), mirror: true, front: true))
                if let b = asset("cloud/stratus-b") {
                    let side: Double = x > Double(m.summit.x) ? -1 : 1
                    let w = b.widthM * pxPerM / (f * 1.08)
                    specs.append(Spec(family: "cloud/stratus-b", alt: alt + rel * 0.06, f: f * 1.08,
                                      x: x + side * (w * 0.5 + a.widthM * pxPerM / f * 0.5 + r.range(40, 160)), flip: side < 0,
                                      mirror: true, front: true))
                }
            }
        }
        // 3. a small cloud on a flank in the afternoon of high mountains
        if !dry, rel > 2500, ctx.sky.solarHour > 11, let a = asset("cloud/cumulus-b") {
            let f = max(1.0, a.heightM * pxPerM / 60)
            let alt = view + rel * r.range(0.55, 0.75)
            let y = hz - (alt - view) * pxPerM / f
            if y > summitY + 50 && y < hz - 40 {
                specs.append(Spec(family: "cloud/cumulus-b", alt: alt, f: f, x: sideX(1, halfWidth: a.widthM * pxPerM / f / 2), dayOnly: true, front: true))
            }
        }
        return specs
    }
}

// MARK: - birds

struct BirdPlanner {
    let ctx: BuildContext

    func plan() -> [BirdSpec] {
        let m = ctx.m
        var r = ctx.rng("birds")
        if let list = ctx.composition?["birds"]?.array {
            return list.compactMap { b -> BirdSpec? in
                if b["kind"]?.string == "flock" {
                    var fr = ctx.rng("flock:\(b["seed"]?.number ?? 3)")
                    return flock(ctx.xValue(b["x0"] ?? b["x"], 300), b["y0"]?.number ?? b["y"]?.number ?? 600, Int(b["n"]?.number ?? 6),
                                 b["v"]?.number ?? 34, b["spread"]?.number ?? 26, b["w"]?.number ?? 9, &fr)
                }
                return soar(ctx.xValue(b["cx"] ?? b["x"], 800), b["cy"]?.number ?? b["y"]?.number ?? 500, b["R"]?.number ?? 100,
                            b["om"]?.number ?? 0.16, b["a0"]?.number ?? 0, b["w"]?.number ?? 24)
            }
        }
        if m.id == "fuji" {
            return [soar(1010, 560, 130, 0.16, 0.4, 26), soar(1180, 500, 80, -0.21, 2.2, 19), flock(300, 712, 6, 34, 26, 9, &r)]
        }
        if m.id == "kilimanjaro" { return [flock(100, 610, 10, 46, 34, 8, &r), soar(420, 430, 100, 0.13, 1, 22)] }
        if m.id == "everest" { return [soar(1180, 400, 150, 0.09, 0.3, 34), soar(560, 640, 70, 0.3, 1.7, 15), soar(600, 610, 50, -0.36, 4, 14)] }
        var out: [BirdSpec] = []
        let summitY = m.summit.y
        let hz = ctx.hz
        let nSoar = m.biome == "polar" ? (r.chance(0.5) ? 1 : 0) : 1 + (r.chance(0.6) ? 1 : 0)
        for k in 0..<nSoar {
            let side: Double = (k % 2 == 0) == (m.summit.x > 800) ? -1 : 1
            let cx = max(120, min(1480, Double(m.summit.x) + side * r.range(240, 520)))
            let cy = r.range(summitY + 0.3 * (hz - summitY), hz - 70)
            out.append(soar(cx, cy, r.range(60, 150), (r.chance(0.5) ? 1 : -1) * r.range(0.1, 0.3), r.next() * 6, r.range(16, 30)))
        }
        if m.view.elevation < 4000 && m.biome != "polar" && r.chance(0.75) {
            let y0 = min(hz + 30, max(summitY + 120, hz - r.range(30, 120)))
            out.append(flock(r.next() * 1600, y0, 5 + r.int(6), r.range(30, 46), r.range(24, 34), r.range(7.5, 9.5), &r))
        }
        return out
    }

    func soar(_ cx: Double, _ cy: Double, _ R: Double, _ om: Double, _ a0: Double, _ w: Double) -> BirdSpec {
        BirdSpec(kind: .soar, center: CGPoint(x: cx, y: cy), radius: R, omega: om, phase: a0, wingspan: w, speed: 0, members: [])
    }

    func flock(_ x0: Double, _ y0: Double, _ n: Int, _ v: Double, _ spread: Double, _ w: Double, _ r: inout SceneRNG) -> BirdSpec {
        var members: [SIMD4<Double>] = []
        for _ in 0..<n { members.append(SIMD4(r.gauss() * spread, r.gauss() * spread * 0.35, r.next() * 6, w * (0.8 + r.next() * 0.35))) }
        return BirdSpec(kind: .flock, center: CGPoint(x: x0, y: y0), radius: 0, omega: 0, phase: 0, wingspan: w, speed: v, members: members)
    }
}

// MARK: - prayer flags: every string end tied to something

extension BuildContext {
    func flags(_ f: LandscapeFeature, _ r: inout SceneRNG) {
        let stage: Stage = .fore
        let poles = mapping.flagPoles()
        let cloths = mapping.prayerFlags()
        guard !cloths.isEmpty else { skipped.insert("flags"); return }
        var tips: [CGPoint] = []
        var shafts: [(CGPoint, CGPoint)] = []   // (tip, foot) of each pole
        func addPole(baseX: Double, baseY: Double, height: Double) -> CGPoint? {
            guard height > 6, let pick = mapping.pick(poles, &r), let a = assets[pick.name] else { return nil }
            guard let inst = place(pick.name, x: baseX, y: baseY, perMetre: height / a.heightM, stage: stage,
                                   rotation: (r.next() - 0.5) * 6, snap: 30, r: &r) else { return nil }
            // a couple of stones steady its foot
            if let rock = mapping.pick(mapping.rocks("rock"), &r), let ra = assets[rock.name] {
                place(rock.name, x: Double(inst.anchor.x) - height * 0.05, y: Double(inst.anchor.y) + 2, perMetre: height * 0.13 / ra.widthM,
                      stage: stage, tints: ["rock": "mat.rock"], snap: 14, r: &r)
            }
            let t = inst.tip(of: a)
            tips.append(t)
            shafts.append((t, inst.anchor))
            return t
        }
        if let p = f.fields["pole"]?.array?.compactMap(\.number), p.count >= 3 {
            _ = addPole(baseX: p[0], baseY: p[1], height: p[2])
        }
        let lines = f.fields["lines"]?.array ?? []
        for (li, line) in lines.enumerated() {
            guard let a = line["from"]?.array?.compactMap(\.number), let b = line["to"]?.array?.compactMap(\.number), a.count >= 2, b.count >= 2 else { continue }
            var ends = [CGPoint(x: a[0], y: a[1]), CGPoint(x: b[0], y: b[1])]
            var supports: [FlagSupport] = [.offFrame, .offFrame]
            var ok = true
            for e in 0..<2 {
                let p = ends[e]
                if p.x < 0 || p.x > 1600 || p.y > 900 { supports[e] = .offFrame; continue }
                if let t = tips.min(by: { hypot($0.x - p.x, $0.y - p.y) < hypot($1.x - p.x, $1.y - p.y) }), hypot(t.x - p.x, t.y - p.y) < 14 {
                    ends[e] = t
                    supports[e] = .poleTip(t)
                    continue
                }
                // tied lower down a pole's shaft
                if let sh = shafts.first(where: { sh in
                    let (tp, ft) = sh
                    guard p.y >= tp.y - 2 && p.y <= ft.y - 4 else { return false }
                    let u = (Double(p.y) - Double(tp.y)) / max(1, Double(ft.y - tp.y))
                    return abs(Double(tp.x) + Double(ft.x - tp.x) * u - Double(p.x)) < 10
                }) {
                    let (tp, ft) = sh
                    let u = (Double(p.y) - Double(tp.y)) / max(1, Double(ft.y - tp.y))
                    let q = CGPoint(x: Double(tp.x) + Double(ft.x - tp.x) * u, y: Double(p.y))
                    ends[e] = q
                    supports[e] = .poleTip(q)
                    continue
                }
                if let (gy, _) = stand(Double(p.x), Double(p.y), stage: stage, snap: 18, foreOnly: true), gy - Double(p.y) < 18 {
                    // tied to a stone on the ground
                    if let rock = mapping.pick(mapping.rocks("rock"), &r), let ra = assets[rock.name],
                       let st = place(rock.name, x: Double(p.x), y: gy + 1, perMetre: 9 / ra.widthM * (0.9 + r.next() * 0.3),
                                      stage: stage, tints: ["rock": "mat.rock"], snap: 14, r: &r) {
                        let top = st.framePoint(CGPoint(x: 0, y: ra.viewBox.minY + 2))
                        ends[e] = top
                        supports[e] = .groundStake(top)
                        continue
                    }
                }
                // in the air: put up a pole whose tip carries the end
                var groundY: Double?
                var y = Double(p.y)
                while y < 900 && groundY == nil {
                    if let (gy, _) = stand(Double(p.x), y, stage: stage, snap: 0.5, foreOnly: true) { groundY = gy }
                    y += 4
                }
                if let gy = groundY, let t = addPole(baseX: Double(p.x), baseY: gy + 1, height: gy + 1 - Double(p.y)) {
                    ends[e] = t
                    supports[e] = .poleTip(t)
                    continue
                }
                ok = false
            }
            guard ok else { skipped.insert("flags.unsupported"); continue }
            let size = line.num("size") ?? 11
            let sag = line.num("sag") ?? 18
            let len = hypot(Double(ends[1].x - ends[0].x), Double(ends[1].y - ends[0].y))
            let flagW = max(14, size * 2.6)
            let n = max(3, Int((len / (flagW * 1.45)).rounded()))
            var flags: [FlagCloth] = []
            let seed = UInt32(li * 17) &+ SceneRNG.hash(m.id)
            for i in 1..<n {
                guard let pick = mapping.pick(cloths, &r), let ca = assets[pick.name] else { continue }
                let scale = flagW / max(1, Double(ca.viewBox.width) - 2) * (0.85 + r.next() * 0.3)
                flags.append(FlagCloth(u: Double(i) / Double(n), asset: pick.name, scale: scale, color: (i - 1) % 5,
                                       fade: r.next() * 0.25, lean: (r.next() - 0.5) * 10, phase: Double(i) * 0.9 + Double(li) * 2.1))
            }
            flagStrings.append(FlagString(from: ends[0], to: ends[1], sag: sag, flags: flags, seed: seed,
                                          fromSupport: supports[0], toSupport: supports[1]))
        }
    }
}
