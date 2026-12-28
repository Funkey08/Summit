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
        var mountain = mountain
        // a composition may redraw stretches of the route where the data's line reads wrong from this view
        // (out-and-back spurs, loops); before the lift below, so edited points climb with the hero like the rest
        if let edits = comp?["routeEdits"]?.array, !edits.isEmpty {
            mountain.trail.points = Self.routeEdited(mountain.trail.points, edits: edits)
        }
        // ...and may draw the approach to the data's first point (`routeLeadup`, frame points [[x, y, visible], ...]
        // in walking order) where the data starts mid-face: the route then comes out from behind the near ridge.
        // The lead-up gets t below 0 (in units of the data route's frame length), so camps and clock keep theirs.
        if let lead = comp?["routeLeadup"]?.array, !lead.isEmpty, let first = mountain.trail.points.first {
            let q = lead.compactMap { v -> (Double, Double, Bool)? in
                guard let a = v.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
                return (x, y, (a.count > 2 ? a[2].number ?? 1 : 1) != 0)
            }
            let data = mountain.trail.points
            let dataLen = max(zip(data, data.dropFirst()).reduce(0) { $0 + hypot($1.1.x - $1.0.x, $1.1.y - $1.0.y) }, 1)
            var toStart = 0.0, prev = (first.x, first.y), pre: [TrailPoint] = []
            for p in q.reversed() {
                toStart += hypot(p.0 - prev.0, p.1 - prev.1); prev = (p.0, p.1)
                pre.insert(TrailPoint(x: p.0, y: p.1, elevation: first.elevation, visible: p.2, t: -toStart / dataLen), at: 0)
            }
            mountain.trail.points = pre + data
        }
        // a composition may lift a flat skyline (low-relief views) within the allowed 1-2x
        if let ex = comp?["mountain"]?["exaggeration"]?.number, ex > 1.0001 {
            mountain = Self.exaggerated(mountain, by: ex)
        }
        // a composition may take back the projection's built-in vertical stretch (true proportions, opt-in)
        if let r = comp?["mountain"]?["relief"]?.number, r < 0.9999 {
            mountain = Self.flattened(mountain, by: r)
        }
        let ctx = BuildContext(assets: assets, mountain: mountain, landscape: landscape, progress: progress, hour: hour,
                               season: season, seed: seed, size: size, focusX: focusX.map(Double.init), composition: comp)
        return ctx.run()
    }

    /// The route with the scene's `routeEdits` applied: each `{"from": i, "to": j, "points": [[x, y, visible], ...]}`
    /// replaces data points i...j (indices into the data's route, 1 <= i <= j < count - 1) with the given frame
    /// points; their elevation and t are interpolated by length between points i-1 and j+1, so camps, clock and
    /// pacing keep the data's t. Edits are applied from the last range back, so every index refers to the data.
    public static func routeEdited(_ pts: [TrailPoint], edits: [JSONValue]) -> [TrailPoint] {
        var out = pts
        let ranges = edits.compactMap { e -> (Int, Int, [JSONValue])? in
            guard let a = e["from"]?.number, let b = e["to"]?.number, let p = e["points"]?.array else { return nil }
            return (Int(a), Int(b), p)
        }.sorted { $0.0 > $1.0 }
        for (a, b, spec) in ranges where a >= 1 && b >= a && b + 1 < out.count {
            let p0 = out[a - 1], p1 = out[b + 1]
            let new = spec.compactMap { v -> (Double, Double, Bool)? in
                guard let q = v.array, q.count >= 2, let x = q[0].number, let y = q[1].number else { return nil }
                return (x, y, (q.count > 2 ? q[2].number ?? 1 : 1) != 0)
            }
            let chain = [(p0.x, p0.y)] + new.map { ($0.0, $0.1) } + [(p1.x, p1.y)]
            var seg: [Double] = []
            for i in 0..<(chain.count - 1) { seg.append(hypot(chain[i + 1].0 - chain[i].0, chain[i + 1].1 - chain[i].1)) }
            let total = max(seg.reduce(0, +), 1e-9)
            var acc = 0.0
            var pts: [TrailPoint] = []
            for (i, n) in new.enumerated() {
                acc += seg[i]
                let f = acc / total
                pts.append(TrailPoint(x: n.0, y: n.1, elevation: p0.elevation + (p1.elevation - p0.elevation) * f,
                                      visible: n.2, t: p0.t + (p1.t - p0.t) * f))
            }
            out.replaceSubrange(a...b, with: pts)
        }
        return out
    }

    /// The mountain with its vertical relief above the horizon scaled by `factor` (clamped to 1...2, the
    /// project's allowed exaggeration): every ridge, the summit, the snow data and the trail move away
    /// from the horizon line; things at or below the horizon stay put, so lakes and plains keep their place.
    public static func exaggerated(_ m: Mountain, by factor: Double) -> Mountain {
        let ex0 = max(1, min(2, factor.isFinite ? factor : 1))
        let hz = m.projection.horizonY
        // never lift the summit out of the frame (it stays at least 60 units below the top)
        let ex = hz - m.summit.y > 1 ? min(ex0, max(1, (hz - 60) / (hz - m.summit.y))) : 1
        guard ex > 1.0001 else { return m }
        func f(_ y: Double) -> Double { y < hz ? hz - (hz - y) * ex : y }
        var out = m
        // the far ranges and the hero rise; the near layers (foothills in front) keep their height, so more of
        // the mountain shows over them instead of a wall of foreground filling the view
        let peak = max(0, min(m.layers.count - 1, m.peakLayer))
        for i in out.layers.indices where i <= peak { out.layers[i].ridge = out.layers[i].ridge.map { $0.isFinite ? f($0) : $0 } }
        if var s = out.snow { s.lower = s.lower.map { $0.map(f) }; out.snow = s }
        out.summit.y = f(out.summit.y)
        // trail points on the near layers stay with them; the rest climb with the hero
        let near = m.layers.indices.filter { $0 > peak }.map { m.layers[$0].ridge }
        func onNear(_ x: Double, _ y: Double) -> Bool {
            let k = max(0, min(400, Int((x / 4).rounded())))
            return near.contains { k < $0.count && $0[k].isFinite && y >= $0[k] - 3 }
        }
        for i in out.trail.points.indices where !onNear(Double(out.trail.points[i].x), Double(out.trail.points[i].y)) { out.trail.points[i].y = f(out.trail.points[i].y) }
        return out
    }

    /// The mountain with the relief of EVERY layer above the horizon scaled by `factor` (clamped to 0.5...1):
    /// undoes the vertical stretch the projection bakes in (`pxPerDegY / pxPerDegX`), so a low, broad landform
    /// (Table Mountain, Ben Nevis, Hallasan) keeps the proportions it has in photographs. Unlike
    /// ``exaggerated(_:by:)`` the near layers scale too, so the hero never sinks behind its foothills; the snow,
    /// summit and every trail point move with their ground, and anything at or below the horizon stays put.
    public static func flattened(_ m: Mountain, by factor: Double) -> Mountain {
        let k = max(0.5, min(1, factor.isFinite ? factor : 1))
        guard k < 0.9999 else { return m }
        let hz = m.projection.horizonY
        func f(_ y: Double) -> Double { y < hz ? hz - (hz - y) * k : y }
        var out = m
        for i in out.layers.indices { out.layers[i].ridge = out.layers[i].ridge.map { $0.isFinite ? f($0) : $0 } }
        if var s = out.snow { s.lower = s.lower.map { $0.map(f) }; out.snow = s }
        out.summit.y = f(out.summit.y)
        for i in out.trail.points.indices { out.trail.points[i].y = f(out.trail.points[i].y) }
        return out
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
    /// `shift` (a scene's `view.shift`, frame units) then slides the crop sideways, still inside the frame and
    /// keeping the summit in view, when a landmark the photographs always show lies off the default crop
    /// (Table Mountain's Lion's Head, at the frame's right end).
    public static func viewport(for size: CGSize, summit: CGPoint, focusX: CGFloat? = nil, shift: Double = 0) -> CGRect {
        let W = 1600.0, H = 900.0
        let aspect = max(0.2, Double(size.width) / max(1, Double(size.height)))
        var vbW: Double, vbH: Double
        if aspect >= W / H { vbW = W; vbH = W / aspect } else { vbH = H; vbW = H * aspect }
        let fx = focusX.map { max(0, min(1, Double($0))) } ?? 0.5
        var vx = max(0, min(W - vbW, Double(summit.x) - fx * vbW))
        if shift != 0 {
            vx = max(0, min(W - vbW, vx + shift))
            vx = max(min(vx, Double(summit.x) - 40), Double(summit.x) + 40 - vbW)
            vx = max(0, min(W - vbW, vx))
        }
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
    /// Surfaces that carry a town, with their ground's depth (``orderTownGrounds()``).
    var townSurfaces: [Int: Double] = [:]
    var flagStrings: [FlagString] = []
    var grass: [GrassTuft] = []
    var boats: [BoatLane] = []
    var trains: [TrainSpec] = []
    var headlamps: [CGPoint] = []
    var kites: [KiteSpec] = []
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
                                         focusX: focusX.map { CGFloat($0) }, shift: composition?["view"]?["shift"]?.number ?? 0)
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
        if let composition { compose(composition); orderTownGrounds() } else { placeFeatures() }
        let water = makeWater(sun: sun, moon: moon)
        let (back, front) = CloudPlanner(ctx: self).plan()
        let birds = sky.night < 0.5 ? BirdPlanner(ctx: self).plan() : []
        let trail = makeTrail()
        let plume = makePlume()
        mid.sort { $0.depth < $1.depth }
        fore.sort { $0.depth < $1.depth }
        var model = SceneModel(
            mountainID: m.id, mountainName: m.name, size: size,
            viewport: viewport, focusX: focusX, composed: composition != nil,
            seed: seed, hour: hour, progress: progress, sky: sky, season: season, lightFromLeft: lightFromLeft,
            horizonY: hz, pxPerMetre: pxPerM, sun: sun, moon: moon, stars: stars, ridges: ridges, peakLayer: peak,
            backClouds: back, frontClouds: front, plume: plume, mid: mid, water: water, trail: trail, fore: fore,
            flagStrings: flagStrings, birds: birds, grass: grass, boats: boats, trains: trains, headlamps: headlamps,
            surfaces: surfaces, skipped: skipped.sorted())
        model.kites = kites
        if composition != nil { model.notes = foregroundNotes() }
        return model
    }

    /// The board frames every view with something big and near: a scene whose nearest 15 % of the view
    /// holds nothing taller than about 90 frame units reads as a tiny, sparse foreground.
    func foregroundNotes() -> [String] {
        let vb = viewport
        let band = Double(vb.maxY) - 0.15 * Double(vb.height)
        var tallest = 0.0
        for item in mid + fore {
            guard case .instance(let i) = item.kind, let a = assets[i.asset] else { continue }
            let x = Double(i.anchor.x)
            guard x > Double(vb.minX) - 60, x < Double(vb.maxX) + 60, Double(i.anchor.y) >= band else { continue }
            tallest = max(tallest, a.heightM * i.pxPerMetre)
        }
        guard tallest < 90 else { return [] }
        return [String(format: "foreground.small: nothing taller than 90 units in the nearest 15%% of the view (tallest %.0f); add a `foreground` element or a big `framing` tree", tallest)]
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
        // a little block shading: faces are a gentle step from the lit tone unless a composition asks for more
        let shade = max(0, min(1, seasonalValue(mo?["shade"])?.number ?? Self.defaultShade))
        let specs = faceSpecs(mo?["faces"])
        let tracedFaces = tracedFaceSpecs(mo?["faces"])
        for (i, L) in layers.enumerated() {
            guard L.ridge.count >= 3 else { continue }
            var ridge = L.ridge.map { $0.isFinite ? $0 : 900 }
            // `mountain.profile`: a hand-drawn outline replacing the hero's ridge over its x range (Sigiriya's sheer
            // inselberg, which the 30 m DEM smears into a dome)
            // `mountain.near.profile` does the same for the first near layer, when a landmark stands nearer than
            // the hero (Mount Kenya's Batian and Nelion, 4.3 km, in front of Point Lenana's 5.3 km)
            if let prof = (i == peak ? mo?["profile"] : i == peak + 1 ? nearOpt?["profile"] : nil)?.array {
                let pts = prof.compactMap { v -> CGPoint? in
                    guard let a = v.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
                    return CGPoint(x: x, y: y)
                }.sorted { $0.x < $1.x }
                if pts.count >= 2 {
                    for j in ridge.indices {
                        let x = Double(j) * 4
                        if x >= Double(pts[0].x) && x <= Double(pts[pts.count - 1].x) { ridge[j] = Geo.yAt(pts, x) }
                    }
                }
            }
            // `mountain.near.ceiling`: a hand-drawn line the near layers never rise above over its x range, for a
            // foothill that the DEM draws taller than the hero behind it (Manaslu's left ridge from Lho)
            if i > peak, let ceil = nearOpt?["ceiling"]?.array {
                let pts = ceil.compactMap { v -> CGPoint? in
                    guard let a = v.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
                    return CGPoint(x: x, y: y)
                }.sorted { $0.x < $1.x }
                if pts.count >= 2 {
                    for j in ridge.indices {
                        let x = Double(j) * 4
                        if x >= Double(pts[0].x) && x <= Double(pts[pts.count - 1].x) { ridge[j] = max(ridge[j], Geo.yAt(pts, x)) }
                    }
                }
            }
            var layer: RidgeLayer
            if i < peak {
                let pts = Geo.rdp(Geo.ridgePoints(ridge), 3)
                layer = RidgeLayer(index: i, role: .far, points: pts, distanceTone: peak > 1 ? Double(i) / Double(peak - 1) : 1,
                                   material: nil, rocky: true,
                                   faces: MountainShapes.faces(ridge, away: away, seed: 31 + UInt32(i), minProminence: 28, bottom: base),
                                   facets: [], snow: [], bands: [])
                layer.shade = max(0, min(1, seasonalValue(mo?["farShade"])?.number ?? shade))
            } else if i == peak {
                let pts = Geo.rdp(Geo.ridgePoints(ridge), 1.1)
                let snowline = seasonalValue(snowOpt?["line"])?.number ?? seasonalValue(snowOpt)?.number ?? land.snowline ?? (m.snow != nil ? 0.3 : 0)
                let snowBase = seasonalValue(snowOpt?["base"])?.number ?? base
                let heroFaces = MountainShapes.shadeFaces(ridge, away: away, seed: 5, minProminence: seasonalValue(mo?["faceProminence"])?.number ?? 40,
                                                          bottom: base, depthFraction: seasonalValue(mo?["faceDepth"])?.number, specs: specs) + tracedFaces
                layer = RidgeLayer(index: i, role: .hero, points: pts, distanceTone: 1, material: nil, rocky: true,
                                   faces: heroFaces.map(\.polygon),
                                   facets: mo?["facets"]?.bool == false ? [] : MountainShapes.shadeFaces(ridge, away: away, seed: 77, minProminence: 12,
                                                                                                         bottom: base, depthFraction: 0.45,
                                                                                                         lean: specs?.map(\.lean).max() ?? 0).map(\.polygon),
                                   snow: MountainShapes.snowCap(ridge, summitY: m.summit.y, base: snowBase, fraction: snowline,
                                                                seed: UInt32(snowOpt?["seed"]?.number ?? 41),
                                                                streaks: seasonalValue(snowOpt?["streaks"])?.number.map { Int($0) },
                                                                wander: snowOpt?["wander"]?.number ?? 12,
                                                                streakLength: seasonalValue(snowOpt?["streakLength"])?.number ?? 1),
                                   bands: [])
                layer.shade = shade
                // `snow.lobes`: the cap's outline from the photographs (lobes, bays, rock islands, ice fields)
                if let lo = seasonalValue(snowOpt?["lobes"]), lo.array == nil, snowline > 0 {
                    func nums(_ v: JSONValue?) -> [[Double]] { (v?.array ?? []).map { ($0.array ?? []).compactMap(\.number) } }
                    let lobed = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: snowBase, fraction: snowline,
                                                         seed: UInt32(snowOpt?["seed"]?.number ?? 41),
                                                         wander: lo["wander"]?.number ?? 4,
                                                         lobes: nums(lo["at"]), islands: nums(lo["islands"]), fields: nums(lo["fields"]), patches: nums(lo["patches"]), cap: lo["cap"]?.bool ?? true,
                                                         taper: max(0, lo["taper"]?.number ?? 0),
                                                         angular: lo["profile"]?.string == "angular")
                    layer.snow = lobed.shapes
                    layer.snowHoles = lobed.holes
                }
                layer.faceStrengths = heroFaces.map { max(0, min(1, $0.strength ?? shade)) }
                // a vegetated or differently coloured peak (Victoria Peak's forest): one material over the rock
                if let mat = seasonalValue(mo?["material"])?.string {
                    layer.bands.append(RidgeBand(polygon: [CGPoint(x: -10, y: -10), CGPoint(x: 1610, y: -10), CGPoint(x: 1610, y: 910), CGPoint(x: -10, y: 910)],
                                                 material: mat, haze: mo?["materialHaze"]?.number ?? 0))
                }
                // `mountain.bands`: areas of another material on the hero (a cliff's coloured stripe), clipped to it
                for b in mo?["bands"]?.array ?? [] {
                    let poly = (b["points"]?.array ?? []).compactMap { v -> CGPoint? in
                        guard let a = v.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
                        return CGPoint(x: x, y: y)
                    }
                    guard poly.count > 2, let mat = seasonalValue(b["material"])?.string else { continue }
                    layer.bands.append(RidgeBand(polygon: poly, material: mat, haze: b["haze"]?.number ?? mo?["materialHaze"]?.number ?? 0,
                                                 overSnow: b["over"]?.string == "snow" || b["over"]?.bool == true))
                }
                if let fo = mo?["forest"], (fo["layer"]?.string ?? "hero") == "hero" {
                    layer.forest = makeForest(fo, ridge: ridge, base: base, seed: 101)
                }
            } else {
                let pts = Geo.rdp(Geo.ridgePoints(ridge), 2)
                let material = seasonalValue(nearOpt?["material"])?.string ?? land.near ?? "forest"
                let top = ridge.min() ?? H
                let relief = min(H, ridge.max() ?? H) - top
                let rocky = nearOpt?["rock"]?.bool ?? (Self.rockyNear.contains(material) || land.nearSnow != nil || (relief > 260 && top < hz - 120))
                // composed scenes keep the board's full faces on a rocky near wall (Nuptse); others a touch of shade
                let faceDepth: Double? = nearOpt?["faceDepth"]?.number ?? (nearOpt?["rock"]?.bool == true ? nil : max(50, min(150, relief * 0.35)))
                let faces = rocky ? MountainShapes.faces(ridge, away: away, seed: 13 + UInt32(i), minProminence: 30, bottom: H,
                                                         maxDepth: faceDepth) : []
                let nearSnow = seasonalValue(nearOpt?["snow"])?.number ?? (land.nearSnow ?? 0) * 0.72
                let snow = nearSnow > 0 && i == layers.count - 1
                    ? MountainShapes.snowCap(ridge, summitY: top, base: H, fraction: nearSnow, seed: 57,
                                             streaks: nearOpt?["streaks"]?.number.map { Int($0) }) : []
                layer = RidgeLayer(index: i, role: .near, points: pts, distanceTone: 1, material: material, rocky: rocky,
                                   faces: faces, facets: [], snow: snow, bands: [])
                // `near.lobes`: the near wall's snow outline placed like `snow.lobes` (lobes, bays, rock islands)
                // instead of the streaked cap's level lower edge (Nuptse); opt-in, absent = unchanged
                if nearSnow > 0, i == layers.count - 1, let lo = seasonalValue(nearOpt?["lobes"]), lo.array == nil {
                    func nums(_ v: JSONValue?) -> [[Double]] { (v?.array ?? []).map { ($0.array ?? []).compactMap(\.number) } }
                    let lobed = MountainShapes.snowLobed(ridge, summitY: top, base: H, fraction: nearSnow, seed: 57,
                                                         wander: lo["wander"]?.number ?? 4,
                                                         lobes: nums(lo["at"]), islands: nums(lo["islands"]), fields: nums(lo["fields"]),
                                                         patches: nums(lo["patches"]), cap: lo["cap"]?.bool ?? true,
                                                         taper: max(0, lo["taper"]?.number ?? 0),
                                                         angular: lo["profile"]?.string == "angular")
                    layer.snow = lobed.shapes
                    layer.snowHoles = lobed.holes
                }
                layer.shade = max(0, min(1, seasonalValue(nearOpt?["shade"])?.number ?? shade))
                // `mountain.near.bands`: areas of another material on the first near layer (ice in a wall's gullies)
                if i == peak + 1 {
                    for b in nearOpt?["bands"]?.array ?? [] {
                        let poly = (b["points"]?.array ?? []).compactMap { v -> CGPoint? in
                            guard let a = v.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
                            return CGPoint(x: x, y: y)
                        }
                        guard poly.count > 2, let mat = seasonalValue(b["material"])?.string else { continue }
                        layer.bands.append(RidgeBand(polygon: poly, material: mat, haze: b["haze"]?.number ?? 0))
                    }
                }
                if !rocky, let w = winterGround(nearOpt?.object, material: material) { layer.winter = w }
                if let fo = mo?["forest"], fo["layer"]?.string == "near", i == layers.count - 1 {
                    layer.forest = makeForest(fo, ridge: ridge, base: H, seed: 103)
                }
            }
            ridges.append(layer)
            let surf = Surface(kind: .ridge, name: "layer\(i)", top: sampleTop { Geo.yAt(layer.points, $0) }, bottom: nil,
                               xRange: -40...1640)
            ridgeSurface.append(addSurface(surf, stage: .ridge))
        }
    }

    /// The default face strength (composition `mountain.shade`): a gentle step, "a little block shading".
    static let defaultShade = 0.5

    /// Ground materials that turn with the winter (`winterGround`); rock, sand and forest do not.
    static func vegetated(_ material: String) -> Bool {
        ["meadow", "grass", "alpine", "farm", "field", "hills", "savanna", "moor", "tussock", "dry", "scrub", "heather", "leaf", "shrub"].contains(material)
    }

    /// `mountain.faces`: `[{"x": 640, "side": "auto"|"left"|"right", "strength": 0.5, "depth": 0.6}]`.
    func faceSpecs(_ v: JSONValue?) -> [FaceSpec]? {
        guard let list = seasonalValue(v)?.array else { return nil }
        return list.compactMap { f -> FaceSpec? in
            guard f.object != nil, f["points"] == nil else { return nil }
            let x = xValue(f["x"], m.summit.x)
            let side: Int? = f["side"]?.string == "left" ? -1 : f["side"]?.string == "right" ? 1 : nil
            return FaceSpec(x: x, side: side, strength: f["strength"]?.number.map { max(0, min(1, $0)) }, depth: f["depth"]?.number,
                            lean: max(0, min(2, f["lean"]?.number ?? 0)))
        }
    }

    /// `mountain.faces` entries with `points`: a shaded face traced by hand from a photograph (frame
    /// units, clipped to the hero), `[{"points": [[x, y], ...], "strength": 0.45}]`. It shades rock and snow
    /// exactly like a computed face, so it follows the real crest instead of a generated spine.
    func tracedFaceSpecs(_ v: JSONValue?) -> [ShadeFace] {
        guard let list = seasonalValue(v)?.array else { return [] }
        return list.compactMap { f -> ShadeFace? in
            guard let raw = f["points"]?.array else { return nil }
            let poly = raw.compactMap { p -> CGPoint? in
                guard let a = p.array, a.count >= 2, let x = a[0].number, let y = a[1].number else { return nil }
                return CGPoint(x: x, y: y)
            }
            guard poly.count >= 3 else { return nil }
            return ShadeFace(polygon: poly, strength: f["strength"]?.number.map { max(0, min(1, $0)) })
        }
    }

    /// `mountain.forest`: rows of soft crowns along the slope's contours between `from` and `to` (fractions
    /// of the layer's height from its top to the base), in a leaf colour; never a speckle of tiny trees.
    func makeForest(_ o: JSONValue, ridge: [Double], base: Double, seed: UInt32) -> RidgeForest? {
        let topY = ridge.min() ?? H
        let span = max(20, base - topY)
        let from = max(0, min(1, seasonalValue(o["from"])?.number ?? 0.5))
        let to = max(from + 0.02, min(1.2, seasonalValue(o["to"])?.number ?? 1))
        let leaf = seasonalKey(o["leaf"]) ?? "deep"
        guard leaf != "none" else { return nil }
        let (xa, xb) = pairOf(o["x"]) ?? (-40, 1640)
        var r = rng("forest:\(seed)")
        let wander = o["wander"]?.number ?? 10
        let ph = (r.next() * 6.28, r.next() * 6.28, r.next() * 6.28)
        let c0 = max(4, o["crown"]?.number ?? 12)
        let grow = o["grow"]?.number ?? 0.1
        let maxRows = max(1, min(60, Int(o["rows"]?.number ?? 40)))
        func ridgeAt(_ x: Double) -> Double {
            let f = max(0, min(Double(ridge.count - 1) - 0.001, x / 4))
            let i = Int(f)
            return ridge[i] + (ridge[i + 1] - ridge[i]) * (f - Double(i))
        }
        func treeLine(_ x: Double) -> Double {
            topY + from * span + wander * (0.6 * sin(x / 97 + ph.0) + 0.4 * sin(x / 41 + ph.1))
        }
        func lower(_ x: Double) -> Double {
            to >= 0.999 ? H + 20 : topY + to * span + 0.6 * wander * sin(x / 83 + ph.2)
        }
        func forestTop(_ x: Double) -> Double { max(ridgeAt(x), treeLine(x)) }
        // `"kind": "conifer"` (opt-in): each crown a narrow pointed spire (subalpine fir, spruce), so the
        // forest's top edge is a ragged line of spires instead of soft lumps; sampled finer to keep the tips
        let spires = o["kind"]?.string == "conifer"
        let xs = Array(stride(from: -20.0, through: 1620.0, by: spires ? 1.5 : 3.0))
        let lows = xs.map(lower)
        let deepest = zip(xs, lows).map { $1 - forestTop($0) }.max() ?? 0
        var rows: [[CGPoint]] = []
        var tones: [Double] = []
        var offset = 0.0
        var k = 0
        while k < maxRows && offset < deepest {
            let ch = c0 * (1 + grow * Double(k)) * (0.85 + 0.3 * r.next())
            // crowns along the row: soft caps of uneven width and height, overlapping a little
            var caps: [(c: Double, w: Double, h: Double)] = []
            var cx = -20 - r.next() * ch * 2
            while cx < 1640 {
                if spires {
                    let w = ch * (0.32 + 0.2 * r.next())
                    caps.append((cx, w, ch * (0.9 + 0.9 * r.next())))
                    cx += w * (1.0 + 0.7 * r.next())
                } else {
                    let w = ch * (0.7 + 0.55 * r.next())
                    caps.append((cx, w, ch * (0.55 + 0.4 * r.next())))
                    cx += w * (1.25 + 0.5 * r.next())
                }
            }
            var top: [CGPoint] = []
            var ci = 0
            for (n, x) in xs.enumerated() {
                while ci + 1 < caps.count && caps[ci + 1].c <= x { ci += 1 }
                var bump = 0.0
                for c in caps[max(0, ci - 1)...min(caps.count - 1, ci + 2)] {
                    let u = (x - c.c) / c.w
                    if abs(u) < 1 { bump = max(bump, spires ? c.h * (1 - abs(u)) : c.h * (1 - u * u).squareRoot()) }
                }
                let y = forestTop(x) + offset + ch * 0.45 - bump
                // outside its x range the forest thins out to nothing over 40 units
                let edgeT = max(0, min(1, min(x - xa, xb - x) / 40))
                let yy = edgeT >= 1 ? y : y + (1 - edgeT) * (lows[n] - y)
                top.append(CGPoint(x: x, y: min(yy, lows[n])))
            }
            let bottom = stride(from: 1620.0, through: -20.0, by: -20.0).map { CGPoint(x: $0, y: lower($0) + 1) }
            rows.append(Geo.rdp(top, 0.4) + bottom)
            // rows alternate gently between the leaf's base and a step toward its shade; the top row catches the light
            let t = k == 0 ? -0.3 : (k % 2 == 1 ? 0.24 : 0.04) + (r.next() - 0.5) * 0.2
            tones.append(t)
            offset += ch * (0.9 + 0.35 * r.next())
            k += 1
        }
        guard !rows.isEmpty else { return nil }
        return RidgeForest(rows: rows, tones: tones, leaf: leaf, haze: o["haze"]?.number ?? 0.12)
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
               support: Support? = nil, snap: Double = 10, reflect: Bool = false, seat: [CGPoint]? = nil,
               r: inout SceneRNG) -> PlacedInstance? {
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
        // a `cloth.N` tint (species entry ["tent/dome-a", "cloth.4", 1]) colours a tent's or flag's cloth
        let clothTint = leafKey.map { $0.hasPrefix("cloth.") && a.materials.contains("cloth") } ?? false
        if let leafKey, let mat = clothTint ? "cloth" : primaryMaterial(a), tints[mat] == nil { tints[mat] = leafKey.contains(".") ? leafKey : "leaf." + leafKey }
        if let fk = a.data["flower"], tints["flower"] == nil, a.materials.contains("flower") { tints["flower"] = "flower." + fk }
        let scale = perMetre * a.heightM / Double(a.unitHeight)
        guard scale.isFinite, scale > 0 else { return nil }
        // mirror so the lit tones face the light
        let flip = a.litFromLeft != lightFromLeft
        var inst = PlacedInstance(asset: name, anchor: CGPoint(x: x, y: yy), scale: scale, pxPerMetre: perMetre, flip: flip,
                                  rotation: rotation, skew: 0, haze: max(0, min(0.9, haze)), tints: tints,
                                  variation: r.next() * 2 - 1, support: sup, reflect: reflect)
        inst.seat = seat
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
        var wm = WaterModel(y: wy, reflect: reflect, fit: fit, reflectedRidges: reflect ? reflected : [], windLines: lines,
                          glitter: glitter, moonlit: moonlit, lights: harbourLights)
        if let t = wo?["mirrorTint"]?.number { wm.mirrorTint = max(0, min(1, t)) }
        return wm
    }

    // MARK: trail

    /// A middle-ground thing the route can pass behind: its outline as drawn, its foot, and what covers it.
    struct StandingOutline {
        var path: CGPath
        /// The y of its foot: a route point at or below `foot - footClear` passes in front of it.
        var foot: CGFloat
        /// The ground its art is clipped to (nil = none).
        var clip: [CGPoint]?
        /// Grounds drawn after it (nearer): where they cover the outline it is not seen, so it hides nothing there.
        var nearer: [[CGPoint]]

        func hides(_ q: CGPoint) -> Bool {
            guard q.y < foot - TrailShaping.footClear, path.boundingBoxOfPath.contains(q), path.contains(q) else { return false }
            if let clip, clip.count > 2, !Geo.contains(clip, q) { return false }
            return !nearer.contains(where: { Geo.contains($0, q) })
        }
    }

    /// Houses, trees and structures of the middle ground (placed assets, and town/wood `.art` shapes inked roof,
    /// wall or leaf; never meadows, fields or lanes), as the route-hiding outlines ``makeTrail()`` uses.
    func standingOutlines() -> [StandingOutline] { Self.standingOutlines(mid, assets: assets) }

    static func standingOutlines(_ mid: [DepthItem], assets: AssetLibrary) -> [StandingOutline] {
        let grounds: [(Double, [CGPoint], CGRect)] = mid.compactMap {
            guard case .ground(let g) = $0.kind, g.polygon.count > 2 else { return nil }
            let xs = g.polygon.map(\.x), ys = g.polygon.map(\.y)
            let box = CGRect(x: xs.min()!, y: ys.min()!, width: xs.max()! - xs.min()!, height: ys.max()! - ys.min()!)
            return ($0.depth, g.polygon, box)
        }
        func nearer(_ d: Double, _ box: CGRect) -> [[CGPoint]] {
            grounds.filter { $0.0 > d && $0.2.intersects(box) }.map(\.1)
        }
        var out: [StandingOutline] = []
        for item in mid {
            switch item.kind {
            case .instance(let i):
                guard ["tree/", "house/", "structure/", "city/", "shrub/"].contains(where: { i.asset.hasPrefix($0) }),
                      let a = assets[i.asset] else { continue }
                let p = CGMutablePath(), t = i.transform
                for l in a.layers where l.tone == .base || l.tone == .line { p.addPath(l.path.cgPath, transform: t) }
                if !p.isEmpty { out.append(StandingOutline(path: p, foot: i.anchor.y, clip: nil, nearer: nearer(item.depth, p.boundingBoxOfPath))) }
            case .art(let g):
                for s in g.shapes where ["roof.", "wall.", "leaf."].contains(where: { s.ink.key.hasPrefix($0) }) {
                    for poly in s.polygons where poly.count > 2 {
                        let p = CGMutablePath()
                        p.addLines(between: poly)
                        p.closeSubpath()
                        let box = p.boundingBoxOfPath
                        out.append(StandingOutline(path: p, foot: box.maxY, clip: g.clip, nearer: nearer(item.depth, box)))
                    }
                }
            default: continue
            }
        }
        return out
    }

    func makeTrail() -> TrailModel {
        let raw = m.trail.points.map { TrailModel.Point(point: CGPoint(x: $0.x, y: $0.y), visible: $0.visible, t: $0.t) }
        // routes that start behind or beside the viewpoint project far outside the frame (and wrap at +-180
        // degrees of azimuth): cut them to the frame, then fit the line of sight to the ridges this scene draws
        // (runs end at a ridge line), and keep the hiker on the visible part of the route
        var pts = TrailShaping.shape(TrailModel.onFrame(raw, frame: CGRect(origin: .zero, size: SceneModel.frame)), ridges: ridges)
        // houses and trees of the middle ground are drawn under the route but stand in front of the stretch that
        // runs behind them (a point inside one, above its foot): that stretch is out of sight like one behind a
        // ridge, so the dashes and the walked line never cross roofs or tree crowns
        let standing = standingOutlines()
        if !standing.isEmpty {
            var changed = false
            let shaped = pts
            for k in pts.indices {
                guard standing.contains(where: { $0.hides(pts[k].point) }) else { continue }
                pts[k].behindArt = true
                if pts[k].visible { pts[k].visible = false; changed = true }
            }
            if changed {
                // a short stretch of dashes between two things it passes behind (between two crowns) reads as a
                // stray dash: the route stays hidden across it
                for (s, e, vis) in TrailShaping.runs(pts) where vis && s > 0 && e < pts.count - 1
                    && TrailShaping.length(pts, s, e) < TrailShaping.bridgeRun
                    && (shaped[s - 1].visible || shaped[e + 1].visible) {
                    for k in s...e { pts[k].visible = false }
                }
                pts = TrailShaping.dropSpecks(TrailShaping.widenGaps(pts))
            }
        }
        // `routeFrom` (0...1): a route that sets off beside or behind the viewpoint first crosses the near ground,
        // where a line reads as lying on the foreground, detached from the mountain: it is drawn only from where
        // it enters the middle distance, and until then the hiker waits there
        let routeFrom = max(0, min(1, composition?["routeFrom"]?.number ?? 0))
        if routeFrom > 0 {
            pts = TrailShaping.dropSpecks(pts.filter { $0.t >= routeFrom })
            // a sliver of hidden route left before the first dash would draw as a stray dot
            if let fv = pts.firstIndex(where: \.visible), fv > 0, TrailShaping.length(pts, 0, fv) < TrailShaping.minRun {
                pts.removeFirst(fv)
            }
        }
        let walkAt = max(progress, routeFrom)
        let pos = m.trail.position(at: walkAt)
        var hiker = pos.map { CGPoint(x: $0.x, y: $0.y) }, drawnTo = walkAt
        var hikerVisible = pos == nil ? false : (TrailShaping.visible(pts, at: walkAt) ?? false)
        // nearer foreground grounds and things (trees, rocks) paint over the route: a hiker there would vanish too
        var fg: [CGPath] = []
        for item in fore {
            switch item.kind {
            case .ground(let g) where g.polygon.count > 2:
                let p = CGMutablePath(); p.addLines(between: g.polygon); p.closeSubpath(); fg.append(p)
            case .instance(let i):
                guard let a = assets[i.asset] else { continue }
                let p = CGMutablePath(), t = i.transform
                for l in a.layers where l.tone == .base || l.tone == .line { p.addPath(l.path.cgPath, transform: t) }
                if !p.isEmpty { fg.append(p) }
            default: continue
            }
        }
        let covered = { (q: CGPoint) in fg.contains { $0.boundingBoxOfPath.contains(q) && $0.contains(q) } }
        // the walk is paced along the route as it is SEEN: progress is the share of the visible route in view
        // (drawn dashes inside the viewport, not under the foreground) walked so far. The hiker is always on a
        // visible dash, and the walked line (the dashes up to the hiker, turned solid) always ends at the hiker:
        // a route whose first stretch is out of sight (behind ridges, houses or trees) still shows its walk
        if let (h, t) = TrailModel.seenWalk(pts, progress: progress, view: viewport, covered: covered) {
            hiker = h; hikerVisible = true; drawnTo = t
        } else if let h = hiker,
                  let k = TrailModel.holdIndex(pts, hiker: h, progress: walkAt, view: viewport, covered: covered) {
            hiker = pts[k].point; hikerVisible = pts[k].visible; drawnTo = pts[k].t
        }
        let camps = m.trail.camps.filter { $0.t >= routeFrom }.map { c -> TrailModel.CampMark in
            let p = m.trail.position(at: c.t)
            return TrailModel.CampMark(name: c.name, point: CGPoint(x: p?.x ?? 0, y: p?.y ?? 0),
                                       visible: p == nil ? false : (TrailShaping.visible(pts, at: c.t) ?? false),
                                       reached: drawnTo >= c.t - 1e-6)
        }
        return TrailModel(points: pts, progress: drawnTo, hiker: hiker,
                          hikerVisible: hikerVisible, camps: camps, summit: CGPoint(x: m.summit.x, y: m.summit.y),
                          reached: progress >= 1)
    }

    func makePlume() -> Plume? {
        guard (mountainOptions?["plume"]?.bool ?? land.plume) != false, m.elevation > 4500, let hero = ridges.first(where: { $0.role == .hero }), !hero.snow.isEmpty else { return nil }
        return Plume(origin: CGPoint(x: m.summit.x, y: m.summit.y), direction: lightFromLeft ? 1 : -1)
    }
}
