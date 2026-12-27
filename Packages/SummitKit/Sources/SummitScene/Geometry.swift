import CoreGraphics
import Foundation

/// The board's seeded generator (`rng` in assets-v1.part.js): deterministic for a seed.
struct SceneRNG {
    private var a: UInt32
    init(_ seed: UInt32) { a = seed }
    init(_ key: String, _ seed: UInt32 = 0) { a = SceneRNG.hash(key) ^ (seed &* 0x9E37_79B9) }

    mutating func next() -> Double {
        a = a &+ 0x6D2B_79F5
        var t = a
        t = (t ^ (t >> 15)) &* (t | 1)
        t ^= t &+ ((t ^ (t >> 7)) &* (t | 61))
        return Double(t ^ (t >> 14)) / 4_294_967_296
    }

    /// Approximately normal, mean 0, sd 1 (sum of four uniforms).
    mutating func gauss() -> Double {
        var u = 0.0
        for _ in 0..<4 { u += next() }
        return (u - 2) / 0.58
    }

    mutating func range(_ lo: Double, _ hi: Double) -> Double { lo + (hi - lo) * next() }
    mutating func int(_ n: Int) -> Int { n <= 0 ? 0 : min(n - 1, Int(next() * Double(n))) }
    mutating func pick<T>(_ a: [T]) -> T { a[int(a.count)] }
    mutating func chance(_ p: Double) -> Bool { next() < p }

    /// FNV-1a.
    static func hash(_ s: String) -> UInt32 {
        var h: UInt32 = 2_166_136_261
        for b in s.utf8 { h = (h ^ UInt32(b)) &* 16_777_619 }
        return h
    }
}

/// Smooth 1D value noise in 0...1 (seeded), for lumpy ground lines.
struct Noise1D {
    private var values: [Double]
    init(seed: UInt32) {
        var r = SceneRNG(seed)
        values = (0..<256).map { _ in r.next() }
    }
    func callAsFunction(_ x: Double) -> Double {
        let i = Int(floor(x))
        let f = x - floor(x)
        let a = values[((i % 256) + 256) % 256]
        let b = values[(((i + 1) % 256) + 256) % 256]
        let s = f * f * (3 - 2 * f)
        return a + (b - a) * s
    }
}

enum Geo {
    static let W = 1600.0
    static let H = 900.0

    /// Ramer–Douglas–Peucker simplification.
    static func rdp(_ pts: [CGPoint], _ eps: Double) -> [CGPoint] {
        if pts.count < 3 { return pts }
        var keep = [Bool](repeating: false, count: pts.count)
        keep[0] = true
        keep[pts.count - 1] = true
        var stack: [(Int, Int)] = [(0, pts.count - 1)]
        while let (s, e) = stack.popLast() {
            let a = pts[s], b = pts[e]
            let dx = Double(b.x - a.x), dy = Double(b.y - a.y)
            let len = max(1e-9, hypot(dx, dy))
            var dmax = 0.0
            var idx = s
            if e - s < 2 { continue }
            for i in (s + 1)..<e {
                let p = pts[i]
                let d = abs(dy * Double(p.x) - dx * Double(p.y) + Double(b.x) * Double(a.y) - Double(b.y) * Double(a.x)) / len
                if d > dmax { dmax = d; idx = i }
            }
            if dmax > eps {
                keep[idx] = true
                stack.append((s, idx))
                stack.append((idx, e))
            }
        }
        return pts.indices.filter { keep[$0] }.map { pts[$0] }
    }

    /// The ridge as points (x = 4 i).
    static func ridgePoints(_ ridge: [Double]) -> [CGPoint] {
        ridge.enumerated().map { CGPoint(x: Double($0.offset) * 4, y: $0.element) }
    }

    /// True when p lies inside the polygon (even-odd rule).
    static func contains(_ poly: [CGPoint], _ p: CGPoint) -> Bool {
        var inside = false
        var j = poly.count - 1
        for i in 0..<poly.count {
            let a = poly[i], b = poly[j]
            if (a.y > p.y) != (b.y > p.y), p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x { inside.toggle() }
            j = i
        }
        return inside
    }

    /// y of a polyline (sorted by x) at x.
    static func yAt(_ pts: [CGPoint], _ x: Double) -> Double {
        guard let first = pts.first else { return H }
        if x <= Double(first.x) { return Double(first.y) }
        var lo = 0, hi = pts.count - 1
        if x >= Double(pts[hi].x) { return Double(pts[hi].y) }
        while hi - lo > 1 {
            let mid = (lo + hi) / 2
            if Double(pts[mid].x) <= x { lo = mid } else { hi = mid }
        }
        let a = pts[lo], b = pts[hi]
        let dx = Double(b.x - a.x)
        let t = dx == 0 ? 0 : (x - Double(a.x)) / dx
        return Double(a.y) + Double(b.y - a.y) * t
    }

    /// Catmull-Rom spline through points, sampled (crisp polygon, hand-drawn feel).
    static func smooth(_ pts: [CGPoint], closed: Bool, samples: Int = 6) -> [CGPoint] {
        let n = pts.count
        guard n > 2 else { return pts }
        func P(_ i: Int) -> CGPoint { closed ? pts[((i % n) + n) % n] : pts[max(0, min(n - 1, i))] }
        var out: [CGPoint] = []
        let segs = closed ? n : n - 1
        for i in 0..<segs {
            let p0 = P(i - 1), p1 = P(i), p2 = P(i + 1), p3 = P(i + 2)
            for k in 0..<samples {
                let t = Double(k) / Double(samples)
                let t2 = t * t, t3 = t2 * t
                func c(_ a: CGFloat, _ b: CGFloat, _ c: CGFloat, _ d: CGFloat) -> Double {
                    0.5 * (2 * Double(b) + (-Double(a) + Double(c)) * t + (2 * Double(a) - 5 * Double(b) + 4 * Double(c) - Double(d)) * t2
                        + (-Double(a) + 3 * Double(b) - 3 * Double(c) + Double(d)) * t3)
                }
                out.append(CGPoint(x: c(p0.x, p1.x, p2.x, p3.x), y: c(p0.y, p1.y, p2.y, p3.y)))
            }
        }
        if !closed, let last = pts.last { out.append(last) }
        return out
    }

    /// Sample a function of x every `step` from x0 to x1.
    static func sample(_ x0: Double, _ x1: Double, step: Double = 6, _ f: (Double) -> Double) -> [CGPoint] {
        var out: [CGPoint] = []
        var x = x0
        while x < x1 { out.append(CGPoint(x: x, y: f(x))); x += step }
        out.append(CGPoint(x: x1, y: f(x1)))
        return out
    }
}

/// A hand-placed shaded face (`mountain.faces` in a composition): the summit nearest `x`, the side
/// (nil = away from the light), its strength (nil = the layer's) and how far down it runs (fraction of
/// the summit's height above the base; nil = all the way).
public struct FaceSpec: Sendable, Hashable {
    public var x: Double
    public var side: Int?
    public var strength: Double?
    public var depth: Double?

    public init(x: Double, side: Int? = nil, strength: Double? = nil, depth: Double? = nil) {
        self.x = x
        self.side = side
        self.strength = strength
        self.depth = depth
    }
}

/// One shaded face: its polygon (clipped to the layer by themes) and its strength 0...1
/// (0 = the lit tone, 1 = the full shade ink).
struct ShadeFace {
    var polygon: [CGPoint]
    var strength: Double?
}

/// The mountain: shaded faces and snow caps (ports of `faces()` and `snowCap()` in assets-v1.part.js).
enum MountainShapes {
    /// One shaded face behind each real summit of a ridge: bounded by the ridge down
    /// to the next col and a spine falling from the summit, away from the light
    /// (`away` = +1 shades the right-hand slopes).
    /// `maxDepth` (near layers) stops a face that far below its summit: the spine bends out and meets
    /// the outline there, so foreground hills get a touch of shade that tapers to a point, never a
    /// wedge down to the frame's edge or a flat-cut slab.
    static func faces(_ ridge: [Double], away: Int, seed: UInt32, minProminence: Double, bottom: Double,
                      maxDepth: Double? = nil) -> [[CGPoint]] {
        shadeFaces(ridge, away: away, seed: seed, minProminence: minProminence, bottom: bottom, maxDepth: maxDepth).map(\.polygon)
    }

    /// The faces of a ridge: one per summit above `minProminence`, or exactly the hand-placed `specs`.
    /// `depthFraction` (0...1) stops every face that fraction of the way from its summit to `bottom`.
    static func shadeFaces(_ ridge: [Double], away: Int, seed: UInt32, minProminence: Double, bottom: Double,
                           maxDepth: Double? = nil, depthFraction: Double? = nil, specs: [FaceSpec]? = nil) -> [ShadeFace] {
        let pts = Geo.rdp(Geo.ridgePoints(ridge), 4)
        guard pts.count >= 3 else { return [] }
        var out: [ShadeFace] = []
        var r = SceneRNG(seed)
        if let specs {
            for (n, s) in specs.enumerated() {
                // the highest point within reach of x (a summit, or the top of a shoulder)
                var best = -1
                for (k, p) in pts.enumerated() where abs(Double(p.x) - s.x) < 90 && (best < 0 || p.y < pts[best].y) { best = k }
                if best < 0 { best = pts.indices.min { abs(Double(pts[$0].x) - s.x) < abs(Double(pts[$1].x) - s.x) } ?? 0 }
                var rr = SceneRNG(seed &+ UInt32(n * 97 + 13))
                let depth = s.depth.map { max(0.05, min(1, $0)) * max(60, bottom - Double(pts[best].y)) } ?? maxDepth
                if let f = face(pts, best, side: s.side ?? away, bottom: bottom, maxDepth: depth, r: &rr) {
                    out.append(ShadeFace(polygon: f, strength: s.strength))
                }
            }
            return out
        }
        for i in 1..<(pts.count - 1) {
            guard pts[i].y < pts[i - 1].y && pts[i].y < pts[i + 1].y else { continue }
            var l = i
            while l > 0 && pts[l - 1].y >= pts[l].y { l -= 1 }
            var k = i
            while k < pts.count - 1 && pts[k + 1].y >= pts[k].y { k += 1 }
            if Double(min(pts[l].y, pts[k].y) - pts[i].y) < minProminence { continue }
            let depth = depthFraction.map { max(0.05, min(1, $0)) * max(60, bottom - Double(pts[i].y)) } ?? maxDepth
            if let f = face(pts, i, side: away, bottom: bottom, maxDepth: depth, r: &r) { out.append(ShadeFace(polygon: f, strength: nil)) }
        }
        return out
    }

    /// One face from the summit `pts[i]` on `side` (+1 = right). The inner edge is a spur ridge that leaves
    /// the summit steeply (about 9 degrees off vertical), bends outward as it descends (about 26 degrees)
    /// and wanders in one or two slow bends; the outer edge is the outline down to the col, then a gully
    /// line. With `maxDepth` the spur swings out to meet the outer edge, so the face ends in a point.
    static func face(_ pts: [CGPoint], _ i: Int, side: Int, bottom: Double, maxDepth: Double?, r: inout SceneRNG) -> [CGPoint]? {
        let away = side >= 0 ? 1 : -1
        let sd = Double(away)
        var edge = [pts[i]]
        var j = i
        while j + away >= 0 && j + away < pts.count && pts[j + away].y >= pts[j].y {
            j += away
            edge.append(pts[j])
        }
        let px = Double(pts[i].x), py = Double(pts[i].y)
        let H = max(60, bottom - py)
        let yEnd = maxDepth.map { py + max(24, $0) } ?? bottom + 40
        let tapered = maxDepth != nil
        let col = edge[edge.count - 1]
        // the gully below the col heads outward and wanders a little
        let gPh = r.next() * 6.28, gAmp = 3 + r.next() * 5
        func outer(_ y: Double) -> Double {
            if y <= Double(col.y) {
                // the outline (monotone in y along the edge)
                for e in 1..<max(2, edge.count) where e < edge.count {
                    let a = edge[e - 1], b = edge[e]
                    if y <= Double(b.y) {
                        let dy = Double(b.y - a.y)
                        return dy < 1e-6 ? Double(b.x) : Double(a.x) + Double(b.x - a.x) * (y - Double(a.y)) / dy
                    }
                }
                return Double(col.x)
            }
            let u = y - Double(col.y)
            return Double(col.x) + sd * (0.55 * u + gAmp * sin(u / 70 + gPh) * min(1, u / 40))
        }
        // the spur: steep at the top, bending out below, with one or two slow bends
        let k = max(0.6, min(1.1, H / 420))
        let bends = 0.8 + r.next() * 1.4
        let wPh = r.next() * 6.28
        let wAmp = max(6, min(30, 0.06 * H)) * (0.7 + 0.5 * r.next())
        let spread = 0.85 + r.next() * 0.35
        let jPh = (r.next() * 6.28, r.next() * 6.28)
        func spurOffset(_ y: Double) -> Double {
            let t = max(0, (y - py) / H)
            let g = k * H * (0.16 * t + 0.15 * t * t) * spread
            // one or two slow bends plus a little wander (the spur's knolls and steps); both fade in below
            // the summit, so the face always starts at the top
            let jitter = 3.2 * sin(y / 23 + jPh.0) + 1.6 * sin(y / 9.5 + jPh.1)
            let w = (wAmp * (sin(.pi * bends * t + wPh) - sin(wPh)) + jitter * min(1, H / 200)) * min(1, t / 0.15)
            return max(-0.02 * H, g + w)
        }
        var spine: [CGPoint] = []
        var valley: [CGPoint] = []
        var y = py
        let step = 6.0
        while y < yEnd + 0.01 {
            let yy = min(y, yEnd)
            let xo = outer(yy)
            var xs = px + sd * spurOffset(yy)
            if tapered {
                // swing the spur out to the outer edge as the face ends
                let u = (yy - py) / max(1, yEnd - py)
                let s = max(0, min(1, (u - 0.45) / 0.55))
                xs += (xo - xs) * s * s * (3 - 2 * s)
            }
            // never past the outline: the face narrows to nothing instead of folding over
            xs = away > 0 ? min(xs, xo) : max(xs, xo)
            spine.append(CGPoint(x: xs, y: yy))
            if yy > Double(col.y) { valley.append(CGPoint(x: xo, y: yy)) }
            if yy >= yEnd { break }
            y += step
        }
        guard spine.count >= 2 else { return nil }
        // the outline part pushed a little outward so the clip to the layer, not the polygon, draws the edge
        let rim = edge.filter { Double($0.y) <= yEnd }.map { CGPoint(x: Double($0.x) + sd * 3, y: Double($0.y) - 3) }
        var poly = rim + valley
        if !tapered, let last = valley.last ?? rim.last {
            poly.append(CGPoint(x: Double(last.x) + sd * 20, y: max(Double(last.y), bottom + 40)))
        }
        poly += spine.reversed()
        // a face thinner than a few units everywhere is a sliver: drop it
        let widest = spine.map { abs(outer(Double($0.y)) - Double($0.x)) }.max() ?? 0
        return widest > 4 && poly.count > 3 ? poly : nil
    }

    /// Snow from a snowline fraction (summit to `base`): a calm, irregular lower edge (two slow
    /// sines, as the assets-v1 board) with a few gully streaks of different widths and lengths,
    /// rounded at the tip. Never teeth: no depth-scaled wander, no comb of evenly spaced streaks.
    /// - Parameters:
    ///   - streaks: number of gullies (the board's 5); they are spread over the snow-covered columns.
    ///   - wander: amplitude of the slow sine of the edge (the board's 12 frame units).
    static func snowCap(_ ridge: [Double], summitY: Double, base: Double, fraction: Double, seed: UInt32,
                        streaks streakCount: Int? = nil, wander: Double = 12, streakLength: Double = 1) -> [[CGPoint]] {
        guard fraction > 0 else { return [] }
        var r = SceneRNG(seed)
        let line = summitY + fraction * (base - summitY)
        let ph = [r.next() * 6, r.next() * 6]
        var streaks: [(j: Double, w: Double, len: Double)] = []
        let lenScale = min(fraction, 0.34) / 0.25 * streakLength
        // gullies where there is snow to streak, at uneven spacing
        let snowy = ridge.indices.filter { ridge[$0] < line - 6 }
        // about one gully per 40 snow-covered columns (the board's five spread over the whole ridge land 1-3 on a cap)
        let count = streakCount ?? max(2, min(5, Int((Double(snowy.count) / 55).rounded())))
        if let lo = snowy.first, let hi = snowy.last, count > 0 {
            for k in 0..<count {
                let j = Double(lo) + Double(hi - lo) * (Double(k) + 0.12 + 0.76 * r.next()) / Double(count)
                // one long gully, the others shorter: never a comb of equal teeth. A gully is at most
                // ~40% of the cap's own depth there, so on a narrow spire it stays a notch, never a drip.
                let jc = max(0, min(ridge.count - 1, Int(j.rounded())))
                let depth = max(0, line - ridge[jc])
                let long = r.next()
                let len = min((10 + long * long * 60) * lenScale, 6 + 0.4 * depth)
                streaks.append((j, 3 + r.next() * 5, len))
            }
        }
        var edge: [Double] = []
        for j in 0..<ridge.count {
            let jd = Double(j)
            var e = line + wander * sin(jd / 23 + ph[0]) + 5 * sin(jd / 7.7 + ph[1])
            for st in streaks {
                // tapered like a gully (a narrow wedge), not a rounded drip
                let u = abs(jd - st.j) / st.w
                if u < 1 { e += st.len * pow(1 - u, 1.7) }
            }
            edge.append(e)
        }
        var shapes: [[CGPoint]] = []
        var run: [Int] = []
        for j in 0...ridge.count {
            let on = j < ridge.count && edge[j] > ridge[j] + 4
            if on { run.append(j); continue }
            if run.count > 2 {
                let top = Geo.rdp(run.map { CGPoint(x: Double($0) * 4, y: ridge[$0] - 2) }, 1)
                let bottom = Geo.rdp(run.reversed().map { CGPoint(x: Double($0) * 4, y: edge[$0]) }, 1.4)
                shapes.append(top + bottom)
            }
            run = []
        }
        return shapes
    }

    /// Snow as the photographs show it (composition `snow.pattern`): a cap whose lower edge climbs
    /// into pointed rock ribs and breaks into gully fingers of varied length and width that run down
    /// the fall lines (radial from the summit on a cone).
    /// Flat shapes, crisp edges; pointed tips, never rounded drips.
    /// - Parameters:
    ///   - fingers: number of gully fingers (nil: one per ~14 snowy columns, 5-14).
    ///   - fingerLength: finger length as a share of the cap's depth (longest about 1.15x this).
    ///   - ribs: how far the rock ribs between fingers climb into the cap (0-1 of the cap depth there;
    ///     near 1 they cut through and the cap falls apart into separate glaciers).
    ///   - spread: 0 = fingers run straight down, 1 = radial from the summit (a volcano cone).
    static func snowGullies(_ ridge: [Double], summitY: Double, base: Double, fraction: Double, seed: UInt32,
                            fingers: Int? = nil, fingerLength: Double = 0.8, ribs: Double = 0.45,
                            spread: Double = 0.5, wander: Double = 8,
                            span: ClosedRange<Double>? = nil) -> [[CGPoint]] {
        guard fraction > 0, ridge.count > 2 else { return [] }
        var r = SceneRNG(seed)
        let line = summitY + fraction * (base - summitY)
        let sj = ridge.indices.min { ridge[$0] < ridge[$1] } ?? 0
        let sx = Double(sj) * 4, sy = ridge[sj]
        let snowy = ridge.indices.filter { ridge[$0] < line - 6 && (span?.contains(Double($0) * 4) ?? true) }
        guard let lo = snowy.first, let hi = snowy.last, hi > lo else { return [] }
        let capDepth = max(10, line - sy)
        let count = max(1, fingers ?? max(5, min(14, Int(Double(hi - lo) / 14))))
        // fingers at uneven spacing: a few long, most short, every width different
        var fs: [(j: Double, w: Double, len: Double, bend: Double)] = []
        for k in 0..<count {
            let j = Double(lo) + Double(hi - lo) * (Double(k) + 0.15 + 0.7 * r.next()) / Double(count)
            let u = r.next()
            fs.append((j, 5 + r.next() * 11, (0.22 + 0.93 * u * u) * capDepth * fingerLength, (r.next() - 0.5) * 0.18))
        }
        let ph = [r.next() * 6, r.next() * 6, r.next() * 6]
        var edge: [Double] = []
        for j in 0..<ridge.count {
            let jd = Double(j)
            edge.append(line + wander * sin(jd / 23 + ph[0]) + 5 * sin(jd / 9.3 + ph[1]) + 2.5 * sin(jd / 3.7 + ph[2]))
        }
        // rock ribs: between neighbouring fingers the edge climbs to a point inside the cap
        if let span {
            // outside the span no snow; inside, the cap thins to the crest over the last ~25 columns
            // (a tapering end, never a cut-off vertical edge)
            for j in ridge.indices {
                let x = Double(j) * 4
                let inside = min(x - span.lowerBound, span.upperBound - x) / 100
                if inside <= 0 { edge[j] = ridge[j] } else if inside < 1 {
                    let k = inside * inside * (3 - 2 * inside)
                    edge[j] = ridge[j] + (edge[j] - ridge[j]) * k
                }
            }
        }
        let sorted = fs.map(\.j).sorted()
        let gaps = zip([Double(lo) - 12] + sorted, sorted + [Double(hi) + 12])
        for (a, b) in gaps where b - a > 3 {
            // narrow spurs at uneven places, some gaps without one: never a comb of equal teeth
            let keep = r.next() > 0.22
            let m = a + (b - a) * (0.3 + 0.4 * r.next()), hw = (b - a) / 2 * (0.3 + 0.4 * r.next())
            let mc = max(0, min(ridge.count - 1, Int(m.rounded())))
            let rise = ribs * max(0, line - ridge[mc]) * (0.4 + 0.6 * r.next())
            guard keep else { continue }
            for j in max(0, Int(m - hw))...min(ridge.count - 1, Int(m + hw) + 1) {
                let u = abs(Double(j) - m) / hw
                if u < 1 { edge[j] -= rise * pow(1 - u, 1.4) }
            }
        }
        var shapes: [[CGPoint]] = []
        var run: [Int] = []
        for j in 0...ridge.count {
            let on = j < ridge.count && edge[j] > ridge[j] + 4
            if on { run.append(j); continue }
            if run.count > 2 {
                let top = Geo.rdp(run.map { CGPoint(x: Double($0) * 4, y: ridge[$0] - 2) }, 1)
                let bottom = Geo.rdp(run.reversed().map { CGPoint(x: Double($0) * 4, y: edge[$0]) }, 1.2)
                shapes.append(top + bottom)
            }
            run = []
        }
        // gully fingers: pointed wedges from the cap edge down the fall line
        for f in fs {
            let jc = max(0, min(ridge.count - 1, Int(f.j.rounded())))
            // a finger is never much longer than the snow above it, so no stray streak runs down a bare
            // shoulder from a thin end of the cap
            let len = min(f.len, 20 + 1.5 * max(0, line - ridge[jc]))
            let x0 = f.j * 4, y0 = max(edge[jc] - 8, ridge[jc] + 2)
            var dx = (x0 - sx) / max(1, y0 - sy + 40) * spread, dy = 1.0
            let n = (dx * dx + dy * dy).squareRoot(); dx /= n; dy /= n
            let nx = -dy, ny = dx
            var left: [CGPoint] = [], right: [CGPoint] = []
            for s in 0...5 {
                let t = Double(s) / 5
                let bend = f.bend * len * sin(Double.pi * t)
                let cx = x0 + dx * len * t + nx * bend, cy = y0 + dy * len * t + ny * bend
                let h = f.w / 2 * (s == 0 ? 1.5 : pow(1 - t, 0.85))
                left.append(CGPoint(x: cx + nx * h, y: cy + ny * h))
                right.append(CGPoint(x: cx - nx * h, y: cy - ny * h))
            }
            shapes.append(left + right.reversed().dropFirst())
        }
        return shapes
    }

    /// The shaded part of a patterned snow cap: everything on the `away` side of a line that leaves
    /// the summit and slants outward as it falls (`slant` = horizontal run per unit of drop), so the
    /// lit and shaded snow meet on a diagonal, never one hard vertical seam.
    static func snowShadeSide(_ ridge: [Double], away: Int, slant: Double, bottom: Double) -> [CGPoint] {
        let sj = ridge.indices.min { ridge[$0] < ridge[$1] } ?? 0
        let sx = Double(sj) * 4, sy = ridge[sj]
        let a = Double(away >= 0 ? 1 : -1), far = a > 0 ? 1800.0 : -200.0
        var pts = [CGPoint(x: far, y: sy - 200), CGPoint(x: sx, y: sy - 200), CGPoint(x: sx, y: sy)]
        for s in 1...6 {
            let dy = (bottom + 100 - sy) * Double(s) / 6
            // gently curved: steeper near the top, leaning out further down
            pts.append(CGPoint(x: sx + a * slant * dy * (0.7 + 0.3 * Double(s) / 6), y: sy + dy))
        }
        pts.append(CGPoint(x: far, y: bottom + 100))
        return pts
    }
}
