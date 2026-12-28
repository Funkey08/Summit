import Foundation

// summit-looks/2: layered, animated looks (docs/looks-format.md). Pure data + maths, no UI, so the
// app and the tests share it. `LookMaths` mirrors tools/looks/layers.py (`phase_weights`, `sprite_draws`)
// line by line: the Python preview GIF composes exactly what the app plays.

/// A look's manifest (`looks/<look>/look.json`), format `summit-looks/1` or `summit-looks/2`.
public struct LookManifestFile: Codable, Sendable, Hashable {
    public var format: String?
    public var id: String
    public var name: String
    public var frame: String?
    public var projection: Bool?
    public var order: Double?
    /// Kept out of Settings (reachable through SUMMIT_SNAPSHOT_LOOK only).
    public var hidden: Bool?

    public static let formats: Set<String> = ["summit-looks/1", "summit-looks/2"]

    /// Parses a manifest; nil for bad JSON, a missing id/name or an unknown format (a missing format = v1).
    public static func parse(_ data: Data) -> LookManifestFile? {
        guard let m = try? JSONDecoder().decode(LookManifestFile.self, from: data) else { return nil }
        if let f = m.format, !formats.contains(f) { return nil }
        guard !m.name.isEmpty else { return nil }
        return m
    }
}

public enum LayeredLookError: Error, Equatable, CustomStringConvertible {
    case badJSON(String)
    case invalid(String)
    public var description: String {
        switch self {
        case .badJSON(let s): return "layers.json: \(s)"
        case .invalid(let s): return "layers.json: \(s)"
        }
    }
}

/// One peak's `layers.json` (`summit-looks/2`).
public struct LayeredLook: Codable, Sendable {
    public static let format = "summit-looks/2"
    public static let canvas = (w: 2560.0, h: 1640.0)
    public static let requiredPhases = ["h12.00", "h21.00"]
    public static let motionTypes: Set<String> = ["static", "drift", "bob", "breathe", "frames", "path", "twinkle"]

    public struct Layer: Codable, Sendable, Equatable {
        public var name: String
        public var file: String
        public var x: Double
        public var y: Double
        public var w: Double
        public var h: Double
    }

    public struct Motion: Codable, Sendable, Equatable {
        public var type: String
        public var period: Double?
        public var phase: Double?
        public var fps: Double?
        public var vx: Double?
        public var vy: Double?
        public var ax: Double?
        public var ay: Double?
        public var amp: Double?
        public var anchor: [Double]?
        public var points: [[Double]]?
        public var cells: [[Double]]?
        public var min: Double?
        public var max: Double?
        public var closed: Bool?

        public init(type: String, period: Double? = nil, phase: Double? = nil, fps: Double? = nil, vx: Double? = nil,
                    vy: Double? = nil, ax: Double? = nil, ay: Double? = nil, amp: Double? = nil, anchor: [Double]? = nil,
                    points: [[Double]]? = nil, cells: [[Double]]? = nil, min: Double? = nil, max: Double? = nil) {
            self.type = type; self.period = period; self.phase = phase; self.fps = fps; self.vx = vx; self.vy = vy
            self.ax = ax; self.ay = ay; self.amp = amp; self.anchor = anchor; self.points = points; self.cells = cells
            self.min = min; self.max = max
        }
    }

    public struct Sprite: Codable, Sendable, Equatable {
        public var name: String
        public var z: String
        public var frames: [String]
        public var x: Double
        public var y: Double
        public var w: Double
        public var h: Double
        public var alpha: Double?
        public var motion: Motion?

        public init(name: String, z: String, frames: [String], x: Double, y: Double, w: Double, h: Double,
                    alpha: Double? = nil, motion: Motion? = nil) {
            self.name = name; self.z = z; self.frames = frames; self.x = x; self.y = y; self.w = w; self.h = h
            self.alpha = alpha; self.motion = motion
        }
    }

    public struct Phase: Codable, Sendable {
        public var loop: Double
        public var layers: [Layer]
        public var sprites: [Sprite]?
    }

    public struct Route: Codable, Sendable {
        public var slot: String
        /// [x, y, t] in canvas px, t = route progress 0...1 ascending.
        public var points: [[Double]]
    }

    public var format: String
    public var size: [Double]
    public var peak: String?
    public var look: String?
    public var route: Route?
    public var phases: [String: Phase]
    /// Drifting sprites (`drift` with vx, i.e. cloud belts) keep out of the poster title's band
    /// (`titleBand`, canvas y): nil/true = on (the app default), false = drawn where the art put them.
    public var cloudsClearTitle: Bool?

    /// Canvas y range of the app's poster title (top left, about y 120-440 at 2560 x 1640; widened from 330 so
    /// the title can grow past ~35 px where a cloud sat just under the old band).
    public static let titleBand = (top: 120.0, bottom: 440.0)

    /// The y a drifting sprite of height `h` at `y` moves to so it stays out of `titleBand`: unchanged when it
    /// misses the band, else just below it, or just above it when that is the smaller move and fits on the
    /// canvas. Same as layers.py `clear_title_y`.
    public static func clearTitleY(_ y: Double, h: Double) -> Double {
        let b = titleBand
        guard y < b.bottom, y + h > b.top else { return y }
        let down = b.bottom - y, up = y + h - b.top
        return (up < down && b.top - h >= 0) ? b.top - h : b.bottom
    }

    /// This look with every drifting sprite moved out of the title band (when `cloudsClearTitle` is not false).
    public func clearingTitle() -> LayeredLook {
        guard cloudsClearTitle != false else { return self }
        var out = self
        for (k, ph) in phases {
            guard var sps = ph.sprites else { continue }
            for i in sps.indices where sps[i].motion?.type == "drift" && (sps[i].motion?.vx ?? 0) != 0 {
                sps[i].y = Self.clearTitleY(sps[i].y, h: sps[i].h)
            }
            out.phases[k]?.sprites = sps
        }
        return out
    }
    /// `hHH.MM` -> hours (nil when the key is not a phase tag).
    public static func hour(ofPhase key: String) -> Double? {
        let p = key.split(separator: ".")
        guard key.count == 6, key.hasPrefix("h"), p.count == 2, let hh = Int(p[0].dropFirst()), let mm = Int(p[1]),
              (0..<24).contains(hh), (0..<60).contains(mm) else { return nil }
        return Double(hh) + Double(mm) / 60
    }

    /// Phase keys sorted by hour.
    public var phaseKeys: [String] {
        phases.keys.compactMap { k in Self.hour(ofPhase: k).map { (k, $0) } }.sorted { $0.1 < $1.1 }.map(\.0)
    }

    /// Back-to-front draw list of a phase: each layer, then the route if its slot is that layer, then the
    /// sprites above that layer (file order; clouds above the slot pass in front of the route).
    public enum Item: Sendable, Equatable {
        case layer(Layer)
        case sprite(Sprite)
        case route
    }

    /// The layer the route + hiker sit above when `layers.json` has no `route` (the app then draws the look's
    /// v1 `trail.json` or its own projected route): the layer just before the nearest (last) layer, so the
    /// nearest land hides them; the back layer when a phase has only one layer.
    public static func defaultSlot(_ layers: [Layer]) -> String? {
        guard let last = layers.last else { return nil }
        return layers.count >= 2 ? layers[layers.count - 2].name : last.name
    }

    /// Where the route is drawn in a phase: `route.slot`, else (with `fallback`) `defaultSlot`.
    public func routeSlot(_ key: String, fallback: Bool = false) -> String? {
        if let r = route { return r.slot }
        guard fallback, let ph = phases[key] else { return nil }
        return Self.defaultSlot(ph.layers)
    }

    /// Runs of still layers that can be pre-composed into one image per phase: consecutive layers with no
    /// route and no sprites between them (the route/sprites drawn above a layer end its run). Each run is a
    /// list of layer indices, back to front; a run of one needs no compositing. Draw items per frame drop from
    /// layers + sprites + route to runs + sprites + route.
    public func staticRuns(_ key: String, fallbackRoute: Bool = false) -> [[Int]] {
        guard let ph = phases[key] else { return [] }
        let slot = routeSlot(key, fallback: fallbackRoute)
        var runs: [[Int]] = []
        var cur: [Int] = []
        for (i, l) in ph.layers.enumerated() {
            cur.append(i)
            let hasSprites = (ph.sprites ?? []).contains { $0.z == l.name }
            if slot == l.name || hasSprites { runs.append(cur); cur = [] }
        }
        if !cur.isEmpty { runs.append(cur) }
        return runs
    }

    public func drawOrder(_ key: String, fallbackRoute: Bool = false) -> [Item] {
        guard let ph = phases[key] else { return [] }
        let slot = routeSlot(key, fallback: fallbackRoute)
        var out: [Item] = []
        for l in ph.layers {
            out.append(.layer(l))
            if slot == l.name { out.append(.route) }
            for s in ph.sprites ?? [] where s.z == l.name { out.append(.sprite(s)) }
        }
        return out
    }

    /// Parses and checks a `layers.json` (schema, names, motions; files are checked by the loader).
    public static func parse(_ data: Data) throws -> LayeredLook {
        let doc: LayeredLook
        do { doc = try JSONDecoder().decode(LayeredLook.self, from: data) } catch {
            throw LayeredLookError.badJSON("\(error)")
        }
        try doc.check()
        return doc
    }

    public func check() throws {
        func bad(_ s: String) -> LayeredLookError { .invalid(s) }
        guard format == Self.format else { throw bad("format must be \(Self.format)") }
        guard size == [Self.canvas.w, Self.canvas.h] else { throw bad("size must be 2560 x 1640") }
        for r in Self.requiredPhases where phases[r] == nil { throw bad("missing phase \(r)") }
        for (key, ph) in phases {
            guard Self.hour(ofPhase: key) != nil else { throw bad("bad phase key \(key)") }
            guard ph.loop > 0 else { throw bad("\(key): loop must be > 0") }
            guard let back = ph.layers.first else { throw bad("\(key): no layers") }
            guard back.x == 0, back.y == 0, back.w == Self.canvas.w, back.h == Self.canvas.h else {
                throw bad("\(key): the back layer must cover the canvas")
            }
            let names = ph.layers.map(\.name)
            guard Set(names).count == names.count else { throw bad("\(key): duplicate layer names") }
            for s in ph.sprites ?? [] {
                guard names.contains(s.z) else { throw bad("\(key)/\(s.name): z \(s.z) is not a layer") }
                guard !s.frames.isEmpty, s.w > 0, s.h > 0 else { throw bad("\(key)/\(s.name): no frames") }
                let m = s.motion ?? Motion(type: "static")
                guard Self.motionTypes.contains(m.type) else { throw bad("\(key)/\(s.name): unknown motion \(m.type)") }
                if m.type != "static" || s.frames.count > 1 {
                    guard let p = m.period, p > 0 else { throw bad("\(key)/\(s.name): period must be > 0") }
                    let k = ph.loop / p
                    guard abs(k - k.rounded()) < 1e-6 else { throw bad("\(key)/\(s.name): period does not divide loop") }
                }
                if s.frames.count > 1 {
                    guard let f = m.fps, f > 0 else { throw bad("\(key)/\(s.name): frames need fps") }
                }
                if m.type == "path", (m.points?.count ?? 0) < 2 { throw bad("\(key)/\(s.name): path needs 2 points") }
                if m.type == "drift", (m.vx ?? 0) == 0, (m.vy ?? 0) == 0 { throw bad("\(key)/\(s.name): drift needs vx or vy") }
                if m.type == "twinkle" {
                    for c in (m.points ?? []) where c.count != 3 { throw bad("\(key)/\(s.name): twinkle point \(c)") }
                    for c in (m.cells ?? []) where c.count != 5 { throw bad("\(key)/\(s.name): twinkle cell \(c)") }
                }
            }
            if let r = route, !names.contains(r.slot) { throw bad("route slot \(r.slot) is not a layer of \(key)") }
        }
        if let r = route {
            let ts = r.points.map { $0.count >= 3 ? $0[2] : -1 }
            guard ts.count >= 2, ts == ts.sorted(), ts.first! >= 0, ts.last! <= 1 else {
                throw bad("route points need [x, y, t] with t ascending in 0...1")
            }
        }
    }
}

/// One draw of a sprite: frame index, top-left and size in canvas px, opacity, and an optional
/// source sub-rect of the frame (twinkle cells).
public struct SpriteDraw: Sendable, Equatable {
    public var frame: Int
    public var x: Double
    public var y: Double
    public var w: Double
    public var h: Double
    public var alpha: Double
    public var src: [Double]?
}

/// The shared maths (tools/looks/layers.py: phase_weights, frame_index, path_point, sprite_draws).
public enum LookMaths {
    @inline(__always) static func frac(_ v: Double) -> Double { v - v.rounded(.down) }

    /// The two phases showing at in-game `hour` (any real; taken mod 24) and the weight of the second:
    /// each phase holds until min(fade, span / 2) before the next, then crossfades (smoothstep).
    /// `hours` must be sorted ascending. Same as summit-looks/1.
    public static func blend(hour: Double, phases hours: [Double], fade: Double = 1.5) -> (a: Int, b: Int, t: Double) {
        guard hours.count > 1 else { return (0, 0, 0) }
        let h = (hour.truncatingRemainder(dividingBy: 24) + 24).truncatingRemainder(dividingBy: 24)
        var i = hours.count - 1
        for (k, ph) in hours.enumerated() where ph <= h { i = k }
        let j = (i + 1) % hours.count
        var next = hours[j]
        if next <= hours[i] { next += 24 }
        var hh = h
        if hh < hours[i] { hh += 24 }
        let span = next - hours[i]
        let f = Swift.min(fade, span / 2)
        let t = Swift.max(0, Swift.min(1, (hh - (next - f)) / f))
        return (i, j, t * t * (3 - 2 * t))
    }

    public static func frameIndex(_ m: LayeredLook.Motion, count n: Int, t: Double) -> Int {
        guard n > 1, let p = m.period, let fps = m.fps else { return 0 }
        let i = Int((frac(t / p) * p * fps + 1e-6).rounded(.down))
        return ((i % n) + n) % n
    }

    public static func pathPoint(_ pts: [[Double]], _ u: Double) -> (x: Double, y: Double) {
        var segs: [(a: [Double], b: [Double], len: Double)] = []
        var total = 0.0
        for k in 1..<pts.count {
            let a = pts[k - 1], b = pts[k]
            let L = hypot(b[0] - a[0], b[1] - a[1])
            segs.append((a, b, L))
            total += L
        }
        guard total > 0 else { return (pts[0][0], pts[0][1]) }
        var s = u * total
        for (k, sg) in segs.enumerated() {
            if s <= sg.len || k == segs.count - 1 {
                let f = sg.len == 0 ? 0 : Swift.min(1, s / sg.len)
                return (sg.a[0] + (sg.b[0] - sg.a[0]) * f, sg.a[1] + (sg.b[1] - sg.a[1]) * f)
            }
            s -= sg.len
        }
        return (pts[pts.count - 1][0], pts[pts.count - 1][1])
    }

    /// Where and how a sprite is drawn at time t (seconds).
    public static func draws(_ sp: LayeredLook.Sprite, t: Double) -> [SpriteDraw] {
        let m = sp.motion ?? LayeredLook.Motion(type: "static")
        let fi = frameIndex(m, count: sp.frames.count, t: t)
        let w = sp.w, h = sp.h, x0 = sp.x, y0 = sp.y
        let a0 = sp.alpha ?? 1
        let P = m.period ?? 1
        let u = frac(t / P + (m.phase ?? 0))
        let twoPi = 2 * Double.pi
        switch m.type {
        case "drift":
            let sx = (m.vx ?? 0) * P, sy = (m.vy ?? 0) * P
            let x = x0 + u * sx, y = y0 + u * sy
            return [SpriteDraw(frame: fi, x: x, y: y, w: w, h: h, alpha: a0),
                    SpriteDraw(frame: fi, x: x - sx, y: y - sy, w: w, h: h, alpha: a0)]
        case "bob":
            let s = sin(twoPi * u)
            return [SpriteDraw(frame: fi, x: x0 + (m.ax ?? 0) * s, y: y0 + (m.ay ?? 0) * s, w: w, h: h, alpha: a0)]
        case "breathe":
            let k = 1 + (m.amp ?? 0.03) * sin(twoPi * u)
            let an = m.anchor ?? [0.5, 1.0]
            let ax = x0 + an[0] * w, ay = y0 + an[1] * h
            return [SpriteDraw(frame: fi, x: ax - an[0] * w * k, y: ay - an[1] * h * k, w: w * k, h: h * k, alpha: a0)]
        case "path":
            let p = pathPoint(m.points ?? [[x0, y0], [x0, y0]], u)
            return [SpriteDraw(frame: fi, x: p.x - w / 2, y: p.y - h / 2, w: w, h: h, alpha: a0)]
        case "twinkle":
            let lo = m.min ?? 0.15, hi = m.max ?? 1
            func amp(_ p: Double) -> Double { lo + (hi - lo) * (0.5 - 0.5 * cos(twoPi * frac(t / P + p))) }
            var out: [SpriteDraw] = []
            for c in m.cells ?? [] {
                out.append(SpriteDraw(frame: fi, x: x0 + c[0], y: y0 + c[1], w: c[2], h: c[3], alpha: a0 * amp(c[4]),
                                      src: [c[0], c[1], c[2], c[3]]))
            }
            for c in m.points ?? [] {
                out.append(SpriteDraw(frame: fi, x: c[0] - w / 2, y: c[1] - h / 2, w: w, h: h, alpha: a0 * amp(c[2])))
            }
            return out
        default: // static, frames
            return [SpriteDraw(frame: fi, x: x0, y: y0, w: w, h: h, alpha: a0)]
        }
    }
}
