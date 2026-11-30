import CoreGraphics
import Foundation
import SummitCore

/// Builds a ``SceneModel`` for a mountain at a trail progress and in-game hour.
/// Deterministic: the same inputs and seed give the same scene.
public struct SceneBuilder: Sendable {
    public let assets: AssetLibrary
    /// Hand-made compositions by peak id; nil = the asset library's (`data/scenes`).
    public let compositions: [String: SceneComposition]?

    public init(assets: AssetLibrary, compositions: [String: SceneComposition]? = nil) {
        self.assets = assets
        self.compositions = compositions
    }

    /// Builds the scene.
    /// - Parameters:
    ///   - mountain: a mountain in the schema of docs/mountain-schema.md.
    ///   - landscape: its landscape; nil = `mountain.landscape`, else one derived from the biome.
    ///   - progress: trail fraction 0...1 (hiker position).
    ///   - hour: in-game hour; nil = the trail clock at `progress`.
    ///   - season: nil = typical for the climbing date and latitude.
    ///   - seed: varies placement (0 = the canonical scene).
    ///   - size: output size; sets the visible crop and the level of detail.
    ///   - focusX: where the summit sits across the view (0...1) when the frame is wider than the view
    ///     (the app's Expedition uses 0.66); nil = centred. Compositions frame the visible edges.
    public func build(mountain: Mountain, landscape: Landscape? = nil, progress: Double, hour: Double? = nil,
                      season: Season? = nil, seed: UInt32 = 0, size: CGSize = SceneModel.frame,
                      focusX: CGFloat? = nil) -> SceneModel {
        let comp = mountain.custom ? nil : (compositions ?? assets.compositions)[mountain.id]
        let ctx = BuildContext(assets: assets, mountain: mountain, landscape: landscape, progress: progress, hour: hour,
                               season: season, seed: seed, size: size, focusX: focusX.map(Double.init), composition: comp)
        return ctx.run()
    }

    /// Convenience: build with a library.
    public static func build(assets: AssetLibrary, mountain: Mountain, landscape: Landscape? = nil, progress: Double,
                             hour: Double? = nil, season: Season? = nil, seed: UInt32 = 0, size: CGSize = SceneModel.frame,
                             focusX: CGFloat? = nil) -> SceneModel {
        SceneBuilder(assets: assets).build(mountain: mountain, landscape: landscape, progress: progress, hour: hour,
                                          season: season, seed: seed, size: size, focusX: focusX)
    }

    /// The visible crop of the 1600 x 900 frame for an output size (keeps the summit in view, as scene.js).
    /// With `focusX` the summit sits at that fraction of the view's width (clamped to the frame), exactly as
    /// the app's SceneHost crops for Expedition (0.66), the climb (0.64) and the summit (0.7).
    public static func viewport(for size: CGSize, summit: CGPoint, focusX: CGFloat? = nil) -> CGRect {
        let W = 1600.0, H = 900.0
        let aspect = max(0.2, Double(size.width) / max(1, Double(size.height)))
        var vbW: Double, vbH: Double
        if aspect >= W / H { vbW = W; vbH = W / aspect } else { vbH = H; vbW = H * aspect }
        let fx = focusX.map { max(0, min(1, Double($0))) } ?? 0.5
        let vx = max(0, min(W - vbW, Double(summit.x) - fx * vbW))
        let vy = max(0, min(H - vbH, min(Double(summit.y) - 0.2 * vbH, H - vbH)))
        return CGRect(x: vx, y: vy, width: vbW, height: vbH)
    }
}

/// Mutable state of one build.
final class BuildContext {
    let assets: AssetLibrary
    let m: Mountain
    let land: Landscape
    let progress: Double
    let hour: Double
    let season: Season
    let seed: UInt32
    let size: CGSize
    let sky: SkyState
    let mapping: FeatureMapping
    let lightFromLeft: Bool
    let away: Int
    let hz: Double
    let wy: Double?
    let base: Double
    let peak: Int
    let pxPerM: Double
    let detail: Double
    let focusX: Double?
    /// The visible part of the frame (compositions place framing elements at its edges).
    let viewport: CGRect
    let composition: SceneComposition?
    let W = Geo.W
    let H = Geo.H

    var ridges: [RidgeLayer] = []
    var ridgeSurface: [Int] = []          // layer index -> surface index
    var surfaces: [Surface] = []
    var surfaceStage: [Stage] = []        // which stage each surface is drawn in
    var mid: [DepthItem] = []
    var fore: [DepthItem] = []
    var skipped: Set<String> = []
    var flagStrings: [FlagString] = []
    var grass: [GrassTuft] = []
    var boats: [BoatLane] = []
    var trains: [TrainSpec] = []
    var headlamps: [CGPoint] = []
    var reflectShore = false
    /// City lights mirrored in the water (skyline at night).
    var harbourLights: [GlitterBar] = []
    /// Named anchor points of a composition (`cairn`, `pole`...), for flag strings.
    var anchors: [String: CGPoint] = [:]
    /// Named plains and banks of a composition.
    var plains: [String: Plain] = [:]
    var banks: [String: Bank] = [:]

    enum Stage { case ridge, mid, fore }

    init(assets: AssetLibrary, mountain: Mountain, landscape: Landscape?, progress: Double, hour: Double?, season: Season?,
         seed: UInt32, size: CGSize, focusX: Double? = nil, composition: SceneComposition? = nil) {
        self.assets = assets
        m = mountain
        self.focusX = focusX
        self.composition = composition
        viewport = SceneBuilder.viewport(for: size, summit: CGPoint(x: mountain.summit.x, y: mountain.summit.y),
                                         focusX: focusX.map { CGFloat($0) })
        land = landscape ?? mountain.landscape ?? DefaultLandscape.make(for: mountain)
        self.progress = max(0, min(1, progress.isFinite ? progress : 0))
        let h = hour ?? mountain.trail.hour(at: self.progress)
        self.hour = h.isFinite ? h : 12
        self.season = season ?? Season.typical(date: mountain.trail.date, latitude: mountain.lat)
        self.seed = seed
        self.size = size
        sky = SkyState(mountain: mountain, hour: self.hour)
        mapping = FeatureMapping(assets: assets, mountainID: mountain.id, biome: mountain.biome, season: self.season, latitude: mountain.lat)
        hz = mountain.projection.horizonY
        wy = mountain.water?.y
        base = mountain.water?.y ?? 900
        peak = max(0, min(mountain.layers.count - 1, mountain.peakLayer))
        let rel = mountain.elevation - mountain.view.elevation
        pxPerM = rel > 1 ? max(0.0005, (hz - mountain.summit.y) / rel) : 0.1
        detail = max(0.35, min(1, Double(size.width) / 1200))
        // light side: the sun's bearing relative to the view; moonlight from the moon's side at night
        let relAz = Self.wrap180(sky.sun.azimuth - mountain.projection.azimuth)
        if sky.night > 0.6 {
            lightFromLeft = !(mountain.summit.x < 800)
        } else {
            lightFromLeft = relAz < 0
        }
        away = lightFromLeft ? 1 : -1
    }

    static func wrap180(_ a: Double) -> Double {
        var x = (a + 180).truncatingRemainder(dividingBy: 360)
        if x < 0 { x += 360 }
        return x - 180
    }

    func rng(_ key: String) -> SceneRNG { SceneRNG(m.id + ":" + key, seed) }

    // MARK: run

    func run() -> SceneModel {
        let (sun, moon) = celestials()
        let stars = makeStars()
        buildRidges()
        if let composition { compose(composition) } else { placeFeatures() }
        let water = makeWater(sun: sun, moon: moon)
        let (back, front) = CloudPlanner(ctx: self).plan()
        let birds = sky.night < 0.5 ? BirdPlanner(ctx: self).plan() : []
        let trail = makeTrail()
        let plume = makePlume()
        mid.sort { $0.depth < $1.depth }
        fore.sort { $0.depth < $1.depth }
        return SceneModel(
            mountainID: m.id, mountainName: m.name, size: size,
            viewport: viewport, focusX: focusX, composed: composition != nil,
            seed: seed, hour: hour, progress: progress, sky: sky, season: season, lightFromLeft: lightFromLeft,
            horizonY: hz, pxPerMetre: pxPerM, sun: sun, moon: moon, stars: stars, ridges: ridges, peakLayer: peak,
            backClouds: back, frontClouds: front, plume: plume, mid: mid, water: water, trail: trail, fore: fore,
            flagStrings: flagStrings, birds: birds, grass: grass, boats: boats, trains: trains, headlamps: headlamps,
            surfaces: surfaces, skipped: skipped.sorted())
    }

    // MARK: sky

    func celestials() -> (Celestial?, Celestial?) {
        let proj = m.projection
        let e = sky.sun.elevation
        let relAz = Self.wrap180(sky.sun.azimuth - proj.azimuth)
        var sun: Celestial?
        // keep the discs inside the visible crop (a sun cut off by the view's edge would leave its glitter orphaned)
        let lo = max(150, Double(viewport.minX) + 110), hi = min(W - 150, Double(viewport.maxX) - 110)
        if e > -1.5 && abs(relAz) < 100 {
            let x = max(lo, min(hi, W / 2 + relAz * proj.pxPerDegX))
            let y = max(110, min(hz - 30, hz - e * proj.pxPerDegY))
            let low = e < 10
            sun = Celestial(center: CGPoint(x: x, y: y), radius: low ? 52 : 26, low: low)
        }
        var moon: Celestial?
        if sky.night > 0.05 || sky.from == .night || sky.to == .night || sky.from == .blue || sky.to == .blue {
            let s = ((sky.solarHour + 12).truncatingRemainder(dividingBy: 24)) - 12
            let mx = (m.summit.x < W / 2 ? W * 0.78 : W * 0.22) + s * 10
            let my = 120 + abs(s) * 7
            moon = Celestial(center: CGPoint(x: max(lo, min(hi, mx)), y: min(my, hz - 220)), radius: 26, low: false)
        }
        return (sun, moon)
    }

    func makeStars() -> [Star] {
        var r = rng("stars")
        let top = max(120, hz - 240)
        return (0..<120).map { _ in
            Star(point: CGPoint(x: r.next() * W, y: r.next() * top), radius: 0.7 + r.next() * 1.2,
                 brightness: 0.35 + r.next() * 0.6, phase: r.next() * 6.28)
        }
    }

    // MARK: ridges

    static let rockyNear: Set<String> = ["rock", "moraine", "granite", "snowfield", "ice", "ash", "cinder", "soil", "desert"]

    /// The composition's `mountain` options (snow, near layer, hero material).
    var mountainOptions: JSONValue? { composition?["mountain"] }

    func buildRidges() {
        let layers = m.layers
        let mo = mountainOptions
        let snowOpt = mo?["snow"]
        let nearOpt = mo?["near"]
        for (i, L) in layers.enumerated() {
            guard L.ridge.count >= 3 else { continue }
            let ridge = L.ridge.map { $0.isFinite ? $0 : 900 }
            var layer: RidgeLayer
            if i < peak {
                let pts = Geo.rdp(Geo.ridgePoints(ridge), 3)
                layer = RidgeLayer(index: i, role: .far, points: pts, distanceTone: peak > 1 ? Double(i) / Double(peak - 1) : 1,
                                   material: nil, rocky: true,
                                   faces: MountainShapes.faces(ridge, away: away, seed: 31 + UInt32(i), minProminence: 28, bottom: base),
                                   facets: [], snow: [], bands: [])
            } else if i == peak {
                let pts = Geo.rdp(Geo.ridgePoints(ridge), 1.1)
                let snowline = snowOpt?["line"]?.number ?? snowOpt?.number ?? land.snowline ?? (m.snow != nil ? 0.3 : 0)
                let snowBase = snowOpt?["base"]?.number ?? base
                layer = RidgeLayer(index: i, role: .hero, points: pts, distanceTone: 1, material: nil, rocky: true,
                                   faces: MountainShapes.faces(ridge, away: away, seed: 5, minProminence: mo?["faceProminence"]?.number ?? 40, bottom: base),
                                   facets: mo?["facets"]?.bool == false ? [] : MountainShapes.faces(ridge, away: away, seed: 77, minProminence: 12, bottom: base),
                                   snow: MountainShapes.snowCap(ridge, summitY: m.summit.y, base: snowBase, fraction: snowline,
                                                                seed: UInt32(snowOpt?["seed"]?.number ?? 41),
                                                                streaks: snowOpt?["streaks"]?.number.map { Int($0) },
                                                                wander: snowOpt?["wander"]?.number ?? 12,
                                                                streakLength: snowOpt?["streakLength"]?.number ?? 1),
                                   bands: [])
                // a vegetated or differently coloured peak (Victoria Peak's forest): one material over the rock
                if let mat = mo?["material"]?.string {
                    layer.bands.append(RidgeBand(polygon: [CGPoint(x: -10, y: -10), CGPoint(x: 1610, y: -10), CGPoint(x: 1610, y: 910), CGPoint(x: -10, y: 910)],
                                                 material: mat, haze: mo?["materialHaze"]?.number ?? 0))
                }
            } else {
                let pts = Geo.rdp(Geo.ridgePoints(ridge), 2)
                let material = nearOpt?["material"]?.string ?? land.near ?? "forest"
                let top = ridge.min() ?? H
                let relief = min(H, ridge.max() ?? H) - top
                let rocky = nearOpt?["rock"]?.bool ?? (Self.rockyNear.contains(material) || land.nearSnow != nil || (relief > 260 && top < hz - 120))
                // composed scenes keep the board's full faces on a rocky near wall (Nuptse); others a touch of shade
                let faceDepth: Double? = nearOpt?["faceDepth"]?.number ?? (nearOpt?["rock"]?.bool == true ? nil : max(50, min(150, relief * 0.35)))
                let faces = rocky ? MountainShapes.faces(ridge, away: away, seed: 13 + UInt32(i), minProminence: 30, bottom: H,
                                                         maxDepth: faceDepth) : []
                let nearSnow = nearOpt?["snow"]?.number ?? (land.nearSnow ?? 0) * 0.72
                let snow = nearSnow > 0 && i == layers.count - 1
                    ? MountainShapes.snowCap(ridge, summitY: top, base: H, fraction: nearSnow, seed: 57,
                                             streaks: nearOpt?["streaks"]?.number.map { Int($0) }) : []
                layer = RidgeLayer(index: i, role: .near, points: pts, distanceTone: 1, material: material, rocky: rocky,
                                   faces: faces, facets: [], snow: snow, bands: [])
            }
            ridges.append(layer)
            let surf = Surface(kind: .ridge, name: "layer\(i)", top: sampleTop { Geo.yAt(layer.points, $0) }, bottom: nil,
                               xRange: -40...1640)
            ridgeSurface.append(addSurface(surf, stage: .ridge))
        }
    }

    func sampleTop(_ f: (Double) -> Double) -> [Double] {
        var out: [Double] = []
        var x = Surface.x0
        while x <= 1640.0001 { out.append(f(x)); x += Surface.step }
        return out
    }

    @discardableResult
    func addSurface(_ s: Surface, stage: Stage) -> Int {
        surfaces.append(s)
        surfaceStage.append(stage)
        return surfaces.count - 1
    }

    /// Ridge layer index named by a feature's `layer` ("near", "hero", or a number).
    func layerIndex(_ v: JSONValue?) -> Int {
        if let n = v?.number { return max(0, min(m.layers.count - 1, Int(n))) }
        if v?.string == "hero" { return peak }
        return m.layers.count - 1
    }

    func ridgeY(_ layer: Int, _ x: Double) -> Double {
        guard layer < ridges.count else { return H }
        return Geo.yAt(ridges[layer].points, x)
    }

    // MARK: standing on the ground

    /// Finds the ground under an anchor in a stage, snapping down at most `snap` units.
    /// Returns the (possibly moved) y and the surface index, or nil when nothing holds it up.
    func stand(_ x: Double, _ y: Double, stage: Stage, snap: Double = 10, foreOnly: Bool = false) -> (Double, Int)? {
        if foreOnly && surfaceStage.contains(.fore), let r = standIn(x, y, stage: stage, snap: snap, only: .fore) { return r }
        return standIn(x, y, stage: stage, snap: snap, only: nil)
    }

    func standIn(_ x: Double, _ y: Double, stage: Stage, snap: Double, only: Stage?) -> (Double, Int)? {
        if stage == .mid, let wy, y > wy + 1.5 { return nil }
        var best: (Double, Int)?
        var bestTop = -Double.infinity
        var below: (Double, Int)?
        var belowTop = Double.infinity
        for (i, s) in surfaces.enumerated() {
            let st = surfaceStage[i]
            if let only, st != only { continue }
            if stage == .mid && st == .fore { continue }
            if stage == .fore && st != .fore && wy != nil { continue }
            guard s.xRange.contains(x) else { continue }
            let t = s.topAt(x)
            if let b = s.bottom, y > b { continue }
            if t <= y + 0.01 {
                if t > bestTop { bestTop = t; best = (y, i) }
            } else if t - y <= snap, t < belowTop, (s.bottom.map { t + 0.6 <= $0 } ?? true) {
                belowTop = t
                below = (t + 0.6, i)
            }
        }
        if let best { return best }
        if let below {
            if stage == .mid, let wy, below.0 > wy + 1.5 { return nil }
            return below
        }
        return nil
    }

    /// Haze of something standing at y in the mid ground (more toward the horizon).
    func distanceHaze(_ y: Double, stage: Stage) -> Double {
        guard stage == .mid else { return 0 }
        if y <= hz { return 0.22 }
        return 0.24 * max(0, min(1, 1 - (y - hz) / 200))
    }

    func primaryMaterial(_ a: SceneryAsset) -> String? {
        let mats = a.materials
        for k in ["foliage", "leaf", "needles", "crown", "bloom"] where mats.contains(k) { return k }
        return nil
    }

    /// Places one asset with its anchor at (x, y), `perMetre` frame units per metre.
    @discardableResult
    func place(_ name: String, x: Double, y: Double, perMetre: Double, stage: Stage, tint: String? = nil,
               tints extra: [String: String] = [:], haze: Double = 0, rotation: Double = 0,
               support: Support? = nil, snap: Double = 10, reflect: Bool = false, r: inout SceneRNG) -> PlacedInstance? {
        guard let a = assets[name] else { skipped.insert(name); return nil }
        var yy = y
        var sup: Support
        if let support {
            sup = support
        } else {
            guard let (y2, si) = stand(x, y, stage: stage, snap: snap) else { return nil }
            yy = y2
            sup = .ground(si)
        }
        var tints = extra
        let leafKey = tint ?? a.data["leaf"]
        if let leafKey, let mat = primaryMaterial(a), tints[mat] == nil { tints[mat] = leafKey.contains(".") ? leafKey : "leaf." + leafKey }
        if let fk = a.data["flower"], tints["flower"] == nil, a.materials.contains("flower") { tints["flower"] = "flower." + fk }
        let scale = perMetre * a.heightM / Double(a.unitHeight)
        guard scale.isFinite, scale > 0 else { return nil }
        // mirror so the lit tones face the light
        let flip = a.litFromLeft != lightFromLeft
        let inst = PlacedInstance(asset: name, anchor: CGPoint(x: x, y: yy), scale: scale, pxPerMetre: perMetre, flip: flip,
                                  rotation: rotation, skew: 0, haze: max(0, min(0.9, haze)), tints: tints,
                                  variation: r.next() * 2 - 1, support: sup, reflect: reflect)
        let item = DepthItem(depth: yy, kind: .instance(inst))
        if stage == .fore { fore.append(item) } else { mid.append(item) }
        return inst
    }

    /// Frame units per metre from a frame height for a typical object of `typicalM` metres.
    func perMetre(frameHeight: Double, typicalM: Double) -> Double { frameHeight / max(0.1, typicalM) }

    // MARK: water

    func makeWater(sun: Celestial?, moon: Celestial?) -> WaterModel? {
        guard let wy else { return nil }
        let wo = composition?["water"]
        let reflect = wo?["reflect"]?.bool ?? (land.reflect != false)
        let fit = min(1, ((H - wy) * 0.92) / max(1, wy - m.summit.y))
        var r = rng("water")
        var lines: [CGRect] = []
        for i in 0..<Int(wo?["wind"]?.number ?? 9) {
            let y = wy + 10 + Double(i * i) * 2.6 + r.next() * 3
            if y > H { break }
            var x = -40 + r.next() * 200
            while x < W {
                lines.append(CGRect(x: x, y: y, width: 90 + r.next() * 200, height: 2 + Double(i) * 0.3))
                x += 260 + r.next() * 240
            }
        }
        var glitter: [GlitterBar] = []
        var moonlit = false
        let src: Celestial? = (sky.night > 0.4 ? moon : nil) ?? sun ?? moon
        if let S = src {
            moonlit = S.center == moon?.center && sky.night > 0.2
            let reach = moonlit ? 0.8 : S.low ? 1 : 0.35
            let n = Int(26 * reach)
            for i in 0..<n {
                let t = Double(i) / 26
                let y = wy + 4 + (H - wy) * t * t * 1.05
                let w = (10 + 140 * t) * (S.low ? 1 : 0.6) * (0.5 + r.next())
                let x = Double(S.center.x) - w / 2 + (r.next() - 0.5) * 30 * t
                let op = (moonlit ? 0.6 : S.low ? 1 : 0.55) * (1 - 0.4 * t)
                glitter.append(GlitterBar(rect: CGRect(x: x, y: y, width: w, height: 1.2 + 2.5 * t), opacity: op, phase: r.next() * 6.28))
            }
        }
        if wo?["glitter"]?.bool == false { glitter = [] }
        let reflected = ridges.filter { $0.role == .hero || $0.role == .near }.map(\.index)
        return WaterModel(y: wy, reflect: reflect, fit: fit, reflectedRidges: reflect ? reflected : [], windLines: lines,
                          glitter: glitter, moonlit: moonlit, lights: harbourLights)
    }

    // MARK: trail

    func makeTrail() -> TrailModel {
        let pts = m.trail.points.map { TrailModel.Point(point: CGPoint(x: $0.x, y: $0.y), visible: $0.visible, t: $0.t) }
        let pos = m.trail.position(at: progress)
        let camps = m.trail.camps.map { c -> TrailModel.CampMark in
            let p = m.trail.position(at: c.t)
            return TrailModel.CampMark(name: c.name, point: CGPoint(x: p?.x ?? 0, y: p?.y ?? 0), visible: p?.visible ?? false,
                                       reached: progress >= c.t - 1e-6)
        }
        return TrailModel(points: pts, progress: progress, hiker: pos.map { CGPoint(x: $0.x, y: $0.y) },
                          hikerVisible: pos?.visible ?? false, camps: camps, summit: CGPoint(x: m.summit.x, y: m.summit.y),
                          reached: progress >= 1)
    }

    func makePlume() -> Plume? {
        guard (mountainOptions?["plume"]?.bool ?? land.plume) != false, m.elevation > 4500, let hero = ridges.first(where: { $0.role == .hero }), !hero.snow.isEmpty else { return nil }
        return Plume(origin: CGPoint(x: m.summit.x, y: m.summit.y), direction: lightFromLeft ? 1 : -1)
    }
}
