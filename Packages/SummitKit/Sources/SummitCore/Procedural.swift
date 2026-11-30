import Foundation

/// The custom-mountain builder's parameters (`params` in procedural.js).
public struct CustomMountainParams: Codable, Sendable, Hashable {
    public var id: String?
    public var name: String
    /// Session length; rounded and clamped to 1...600 when generating (0 or NaN means 30).
    public var minutes: Double
    /// Summit height in metres; rounded and clamped to 300...8849 (0 or NaN means 3000).
    public var height: Double
    /// One of ``Procedural/shapes`` ids ("cone", "horn", "ridge", "mesa").
    public var shape: String
    /// One of ``Procedural/landscapes`` ids.
    public var biome: String
    /// A lake in the foreground.
    public var water: Bool
    /// A village in the landscape (used by the landscape builder; nil when unset).
    public var village: Bool?
    /// One of ``Procedural/summitTimes`` ids.
    public var summitAt: String
    /// Ridge seed (0 or NaN means 1).
    public var seed: Double

    public init(id: String? = nil, name: String, minutes: Double, height: Double, shape: String, biome: String,
                water: Bool, village: Bool? = nil, summitAt: String, seed: Double) {
        self.id = id; self.name = name; self.minutes = minutes; self.height = height; self.shape = shape
        self.biome = biome; self.water = water; self.village = village; self.summitAt = summitAt; self.seed = seed
    }
}

/// Custom mountains: a seeded generator that emits the same schema as the real
/// peaks (port of `extension/lib/procedural.js`). The same parameters give the
/// same mountain in the app and in the extension.
public enum Procedural {
    /// An option shown in the builder.
    public struct Option: Sendable, Hashable, Codable, Identifiable {
        public var id: String
        public var label: String
    }

    /// Mountain shapes.
    public static let shapes: [Option] = [
        Option(id: "cone", label: "Volcano"), Option(id: "horn", label: "Horn"),
        Option(id: "ridge", label: "Massif"), Option(id: "mesa", label: "Table"),
    ]

    /// Landscapes (biomes).
    public static let landscapes: [Option] = [
        Option(id: "conifer", label: "Forest"), Option(id: "alpine", label: "Alpine"), Option(id: "glacier", label: "Glacier"),
        Option(id: "granite", label: "Granite"), Option(id: "savanna", label: "Savanna"), Option(id: "desert", label: "Desert"),
        Option(id: "rainforest", label: "Rainforest"), Option(id: "volcanic", label: "Volcanic"),
        Option(id: "temperate", label: "Woodland"), Option(id: "highland", label: "Moorland"), Option(id: "polar", label: "Polar"),
    ]

    /// When the climber reaches the summit.
    public static let summitTimes: [Option] = [
        Option(id: "sunrise", label: "Sunrise"), Option(id: "midday", label: "Midday"),
        Option(id: "sunset", label: "Sunset"), Option(id: "starlight", label: "Starlight"),
    ]

    private static let width = 1600.0
    private static let samples = 401
    private static let step = 4.0
    private static let latitude = 42.0
    private static let date = "07-20"

    private static let snowlines: [String: Double] = [
        "glacier": 2300, "alpine": 2900, "conifer": 3200, "granite": 3700, "fynbos": 5200, "savanna": 5300, "desert": 5600,
        "rainforest": 4800, "volcanic": 4700, "temperate": 2700, "highland": 1300, "polar": 0,
    ]

    private static let heights: [String: (Double, Double)] = [
        "glacier": (3200, 8800), "alpine": (2600, 4800), "conifer": (1600, 4400), "granite": (1200, 3200), "savanna": (1500, 5900),
        "fynbos": (600, 1700), "desert": (1200, 4200), "rainforest": (900, 4100), "volcanic": (1500, 6000), "polar": (1200, 4900),
        "temperate": (700, 2400), "highland": (600, 1400),
    ]

    /// The builder's starting parameters.
    public static func defaultParams(seed: Double = 7) -> CustomMountainParams {
        CustomMountainParams(name: "Morning Ridge", minutes: 30, height: 3400, shape: "horn", biome: "alpine",
                             water: true, summitAt: "sunrise", seed: seed)
    }

    /// "Surprise me": shape, landscape, height, time of day, lake, village, ridges
    /// and name all drawn from `seed`; only `minutes` (default 45; 0 means 45) carries over.
    public static func randomParams(seed: Double, minutes: Double? = nil) -> CustomMountainParams {
        var r = SeededRandom(seed: "surprise:" + JS.string(seed))
        let shape = r.pick(shapes).id
        let biome = r.pick(landscapes).id
        let (lo, hi) = heights[biome] ?? (1500, 4500)
        let ridgeSeed = (r.next() * 1e6).rounded(.down)
        let name = MountainNames.name(seed: ridgeSeed, shape: shape, biome: biome)
        let height = JS.round((lo + r.next() * (hi - lo)) / 10) * 10
        let water = r.next() < 0.45
        let village = r.next() < 0.4
        let summitAt = r.pick(summitTimes).id
        let keep = minutes.flatMap { $0 == 0 || $0.isNaN ? nil : $0 } ?? 45
        return CustomMountainParams(name: name, minutes: keep, height: height, shape: shape, biome: biome,
                                    water: water, village: village, summitAt: summitAt, seed: ridgeSeed)
    }

    private struct Bump { var x: Double; var h: Double; var w: Double }

    private static func round1(_ v: Double) -> Double { JS.round(v * 10) / 10 }

    private static func heightProfile(_ shape: String, _ u: Double, _ side: Double, _ x: Double, _ noise: ValueNoise, _ bumps: [Bump]) -> Double {
        if u >= 1 { return 0 }
        switch shape {
        case "cone":
            var h = pow(1 - u, 1.9)
            if u < 0.03 { h *= 0.992 }
            return h + 0.012 * Noise.fbm(noise, x / 50, octaves: 4) * (1 - u)
        case "horn":
            var h = pow(1 - u, side < 0 ? 1.12 : 1.5)
            if side > 0 { h += 0.16 * exp(-pow((u - 0.38) / 0.11, 2)) * (1 - u) }
            return h + 0.05 * (Noise.ridged(noise, x / 70, octaves: 4) - 0.5) * (1 - u)
        case "ridge":
            var h = pow(1 - u, 1.3)
            for b in bumps { h = Swift.max(h, b.h * exp(-pow((x - b.x) / b.w, 2))) }
            return h + 0.06 * (Noise.ridged(noise, x / 60, octaves: 5) - 0.5)
        case "mesa":
            let h: Double
            if u < 0.3 { h = 1 } else if u < 0.38 { h = 1 - ((u - 0.3) / 0.08) * 0.38 } else { h = 0.62 * pow((1 - u) / 0.62, 1.25) }
            return h + 0.012 * Noise.fbm(noise, x / 40, octaves: 4)
        default:
            return pow(1 - u, 1.5)
        }
    }

    /// `Number(x) || fallback`.
    private static func orDefault(_ x: Double, _ fallback: Double) -> Double { x == 0 || x.isNaN ? fallback : x }

    /// Generates a schema-compliant mountain from builder parameters.
    public static func generateMountain(_ p: CustomMountainParams) -> Mountain {
        let n = samples
        let minutes = JS.clamp(JS.round(orDefault(p.minutes, 30)), 1, 600)
        let height = JS.clamp(JS.round(orDefault(p.height, 3000)), 300, 8849)
        let seed = orDefault(p.seed, 1)
        var r = SeededRandom(seed: "custom:" + JS.string(seed) + ":" + p.shape + ":" + p.biome)
        let nPeak = ValueNoise(seed: seed * 13 + 1)
        let nFar = ValueNoise(seed: seed * 13 + 2)
        let nMid = ValueNoise(seed: seed * 13 + 3)
        let nNear = ValueNoise(seed: seed * 13 + 4)
        let nSnow = ValueNoise(seed: seed * 13 + 5)

        let horizonY = 640.0
        let water = p.water
        let wy = 664.0
        let hFrac = JS.clamp((height - 300) / (8849 - 300), 0, 1)
        let sxTarget = 650 + r.next() * 300
        let syTarget = 335 - hFrac * 100
        let baseY = water ? wy - 8 : horizonY + 36
        let wl = 470 + r.next() * 260
        let wr = 470 + r.next() * 260
        let startElevation = JS.round(JS.clamp(height * 0.36, 200, 5200) / 10) * 10

        var bumps: [Bump] = []
        if p.shape == "ridge" {
            for k in 0..<4 {
                let side: Double = k % 2 != 0 ? 1 : -1
                let x = sxTarget + side * (120 + r.next() * 300)
                let h = 0.55 + r.next() * 0.3
                let w = 70 + r.next() * 110
                bumps.append(Bump(x: x, h: h, w: w))
            }
        }

        // peak layer
        var peak = [Double](repeating: 0, count: n)
        for i in 0..<n {
            let x = Double(i) * step
            let dx = x - sxTarget
            let u = dx < 0 ? -dx / wl : dx / wr
            let side: Double = dx > 0 ? 1 : (dx < 0 ? -1 : 0)
            let h = heightProfile(p.shape, u, side, x, nPeak, bumps)
            let foot = 10 * Noise.fbm(nPeak, x / 120 + 40, octaves: 3)
            peak[i] = baseY - Swift.max(0, h) * (baseY - syTarget) + (u >= 1 ? foot : 0)
        }
        var si = 0
        for i in 1..<n where peak[i] < peak[si] { si = i }
        let summit = Mountain.Point(x: Double(si) * step, y: round1(peak[si]))

        // far and mid ranges, then the nearest foreground
        var far = [Double](repeating: 0, count: n)
        var mid = [Double](repeating: 0, count: n)
        var near = [Double](repeating: 0, count: n)
        for i in 0..<n {
            let x = Double(i) * step
            far[i] = horizonY - 70 - 120 * Noise.ridged(nFar, x / 300, octaves: 5) * (0.55 + 0.45 * hFrac)
            mid[i] = horizonY - 18 - 70 * Noise.ridged(nMid, x / 190, octaves: 5)
            if water {
                near[i] = wy - 6 - 22 * Swift.abs(Noise.fbm(nNear, x / 140, octaves: 4))
            } else {
                let edge = pow(Swift.abs(x - width / 2) / (width / 2), 2)
                near[i] = 842 - 120 * edge + 34 * Noise.fbm(nNear, x / 160, octaves: 4)
            }
        }
        let layers = [
            Mountain.Layer(km: [40, 90], ridge: far.map(round1)),
            Mountain.Layer(km: [15, 40], ridge: mid.map(round1)),
            Mountain.Layer(km: [5, 15], ridge: peak.map(round1)),
            Mountain.Layer(km: [0.3, 5], ridge: near.map(round1)),
        ]

        // snow, by elevation, thinned on steep faces
        let biomeSnow = snowlines[p.biome].flatMap { $0 == 0 ? nil : $0 } ?? 3000
        let snowline = Swift.max(biomeSnow, startElevation + 0.32 * (height - startElevation))
        var snow: Mountain.Snow?
        if height > snowline + 150 && p.shape != "mesa" {
            var depth = [Double](repeating: 0, count: n)
            for i in 1..<(n - 1) {
                let frac = (baseY - peak[i]) / (baseY - summit.y)
                let elev = startElevation + frac * (height - startElevation)
                if elev <= snowline { continue }
                let slope = Swift.abs(peak[Swift.min(n - 1, i + 3)] - peak[Swift.max(0, i - 3)]) / (6 * step)
                var d = (elev - snowline) / (height - snowline)
                d *= 0.8 + 0.3 * Noise.fbm(nSnow, Double(i) / 22, octaves: 3)
                d *= 1 / (1 + pow(slope / 1.3, 2))
                depth[i] = d
            }
            var lower = [Double?](repeating: nil, count: n)
            var any = false
            for i in 0..<n {
                var s = 0.0
                var wsum = 0.0
                for k in -6...6 {
                    let j = i + k
                    if j < 0 || j >= n { continue }
                    let w = 1 - Double(Swift.abs(k)) / 7
                    s += depth[j] * w
                    wsum += w
                }
                let d = depth[i] > 0 ? s / wsum : 0
                let v = peak[i] + d * (baseY - summit.y) * 0.5
                if d > 0.01 && v > peak[i] + 1.5 { lower[i] = round1(v); any = true }
            }
            if any { snow = Mountain.Snow(lower: lower) }
        }

        // trail: switchbacks up the face, kept inside the silhouette
        func ridgeAt(_ x: Double) -> Double {
            let f = JS.clamp(x / step, 0, Double(n - 1))
            let i = Int(f.rounded(.down))
            let j = Swift.min(n - 1, i + 1)
            return peak[i] + (peak[j] - peak[i]) * (f - Double(i))
        }
        let side: Double = r.next() < 0.5 ? -1 : 1
        let thX = summit.x + side * (150 + r.next() * 110)
        let thY = Swift.max(baseY - 6, ridgeAt(thX) + 16)
        let legs = 10 + Int((r.next() * 5).rounded(.down))
        var corners: [(Double, Double)] = [(thX, thY)]
        let drift = (r.next() - 0.5) * 60
        for k in 1..<legs {
            let u = Double(k) / Double(legs)
            let y = thY + (summit.y - thY) * (1 - pow(1 - u, 1.2))
            let amp = (34 + 0.28 * Swift.abs(thX - summit.x)) * pow(1 - u, 0.9) * (0.75 + 0.5 * r.next())
            let centre = summit.x + (thX - summit.x) * pow(1 - u, 1.6) + drift * sin(u * Double.pi)
            let x = centre + (k % 2 != 0 ? -1 : 1) * amp
            corners.append((x, y))
        }
        corners.append((summit.x, summit.y))
        var raw: [(Double, Double)] = []
        let steps = 14
        for k in 0..<(corners.count - 1) {
            let (x0, y0) = corners[k]
            let (x1, y1) = corners[k + 1]
            for s in 0..<steps {
                let f = Double(s) / Double(steps)
                let wobble = s != 0 ? 2.5 * Noise.fbm(nPeak, Double(k * steps + s) / 3, octaves: 2) : 0
                let x = x0 + (x1 - x0) * f + wobble
                var y = y0 + (y1 - y0) * f
                let margin = 3 + 9 * (1 - Double(k) / Double(corners.count))
                y = Swift.max(y, ridgeAt(x) + margin)
                raw.append((x, y))
            }
        }
        raw.append((summit.x, summit.y))
        var total = 0.0
        var cum = [0.0]
        for k in 1..<raw.count {
            total += JS.hypot(raw[k].0 - raw[k - 1].0, raw[k].1 - raw[k - 1].1)
            cum.append(total)
        }
        func elevAtY(_ y: Double) -> Double {
            JS.clamp(startElevation + ((baseY - y) / (baseY - summit.y)) * (height - startElevation), startElevation, height)
        }
        var points: [TrailPoint] = raw.enumerated().map { k, xy in
            TrailPoint(x: round1(xy.0), y: round1(xy.1),
                       elevation: JS.round(k == raw.count - 1 ? height : elevAtY(xy.1)),
                       visible: true, t: JS.round((cum[k] / total) * 10000) / 10000)
        }
        points[0].elevation = startElevation
        points[points.count - 1].t = 1

        var camps = [Camp(name: "Trailhead", elevation: startElevation, t: 0)]
        func campAt(_ t: Double, _ name: String) {
            var q = 0
            while q < points.count - 1 && points[q].t < t { q += 1 }
            camps.append(Camp(name: name, elevation: points[q].elevation, t: points[q].t))
        }
        if minutes >= 20 { campAt(0.38, "Lower Camp") }
        if minutes >= 40 && height > 2400 { campAt(0.72, "High Camp") }

        // clock: arrive at the chosen moment
        let doy = Sky.dayOfYear(date)
        let hikeHours = JS.clamp(1.5 + (height - startElevation) / 450, 2, 12)
        let rise = Sky.sunriseHour(latitude: latitude, dayOfYear: doy).flatMap { $0 == 0 ? nil : $0 } ?? 5
        let set = Sky.sunsetHour(latitude: latitude, dayOfYear: doy).flatMap { $0 == 0 ? nil : $0 } ?? 19
        let target: Double
        switch p.summitAt {
        case "midday": target = 12.4
        case "sunset": target = set - 0.5
        case "starlight": target = 23
        default: target = rise + 0.2
        }
        var start = target - hikeHours
        var end = target
        if start < 0 { start += 24; end += 24 }
        let clock = [ClockKey(t: 0, hour: JS.round(start * 100) / 100), ClockKey(t: 1, hour: JS.round(end * 100) / 100)]

        // face the sun for sunrise/sunset summits so the light plays on the peak
        var azimuth = 180.0
        if p.summitAt == "sunrise" { azimuth = Sky.solarPosition(latitude: latitude, dayOfYear: doy, hour: rise).azimuth + 14 }
        else if p.summitAt == "sunset" { azimuth = Sky.solarPosition(latitude: latitude, dayOfYear: doy, hour: set).azimuth - 14 }
        else if p.summitAt == "starlight" { azimuth = 10 }
        let fov = 50.0

        let displayName = p.name.isEmpty ? "Untitled Peak" : p.name
        var params = p
        params.minutes = minutes
        params.height = height
        params.seed = seed
        return Mountain(
            schema: 1,
            id: (p.id?.isEmpty ?? true) ? "custom-" + JS.string(seed) : p.id!,
            name: JS.prefixUTF16(displayName, 40),
            localName: nil,
            country: "Custom",
            countryCode: nil,
            region: "Custom",
            lat: latitude,
            lon: 0,
            elevation: height,
            startElevation: startElevation,
            minutes: Int(minutes),
            biome: p.biome,
            custom: true,
            params: params,
            view: Mountain.View(name: "your basecamp", lat: latitude, lon: 0, elevation: startElevation - 200, distanceKm: 12),
            projection: Mountain.Projection(azimuth: JS.round(azimuth * 10) / 10, fov: fov, pxPerDegX: width / fov,
                                            pxPerDegY: (width / fov) * 1.5, horizonY: horizonY),
            layers: layers,
            peakLayer: 2,
            snow: snow,
            water: water ? Mountain.Water(y: wy) : nil,
            summit: summit,
            trail: Mountain.Trail(name: displayName + " Route", source: "procedural", points: points, camps: camps,
                                  clock: clock, date: date),
            attribution: [],
            landscape: nil
        )
    }
}
