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

/// The mountain: shaded faces and snow caps (ports of `faces()` and `snowCap()` in assets-v1.part.js).
enum MountainShapes {
    /// One shaded face behind each real summit of a ridge: bounded by the ridge down
    /// to the next col and a spine falling from the summit, away from the light
    /// (`away` = +1 shades the right-hand slopes).
    /// `maxDepth` (near layers) stops a face that far below its summit, with a ragged lower edge,
    /// so foreground hills get a touch of shade instead of a wedge down to the frame's edge.
    static func faces(_ ridge: [Double], away: Int, seed: UInt32, minProminence: Double, bottom: Double,
                      maxDepth: Double? = nil) -> [[CGPoint]] {
        let pts = Geo.rdp(Geo.ridgePoints(ridge), 4)
        var out: [[CGPoint]] = []
        var r = SceneRNG(seed)
        guard pts.count >= 3 else { return [] }
        for i in 1..<(pts.count - 1) {
            guard pts[i].y < pts[i - 1].y && pts[i].y < pts[i + 1].y else { continue }
            var l = i
            while l > 0 && pts[l - 1].y >= pts[l].y { l -= 1 }
            var k = i
            while k < pts.count - 1 && pts[k + 1].y >= pts[k].y { k += 1 }
            if Double(min(pts[l].y, pts[k].y) - pts[i].y) < minProminence { continue }
            var edge = [pts[i]]
            var j = i
            while j + away >= 0 && j + away < pts.count && pts[j + away].y >= pts[j].y {
                j += away
                edge.append(pts[j])
            }
            let px = Double(pts[i].x), py = Double(pts[i].y)
            let depth = max(60, bottom - py)
            var spine = [CGPoint(x: px, y: py)]
            var x = px
            var y = py + 20
            while y < bottom + 30 {
                // the shadow edge leans away from the light (15-25 degrees), like a real ridge line, never a plumb line
                x += Double(away) * (5.5 + r.next() * 4) * max(0.75, min(1.2, depth / 420)) + (r.next() - 0.5) * 5
                spine.append(CGPoint(x: x, y: y))
                y += 22
            }
            let last = edge[edge.count - 1]
            let valley = CGPoint(x: Double(last.x) + Double(away) * (bottom - Double(last.y)) * 0.55, y: bottom + 40)
            var face = edge + [valley] + spine.reversed()
            if let maxDepth {
                let cap = py + maxDepth
                let ph = r.next() * 6
                face = face.map { p in
                    let limit = cap + 9 * sin(Double(p.x) / 37 + ph) + 5 * sin(Double(p.x) / 11 + ph * 2)
                    return Double(p.y) > limit ? CGPoint(x: p.x, y: limit) : p
                }
            }
            out.append(face)
        }
        return out
    }

    /// Snow from a snowline fraction (summit to `base`): an irregular lower edge with
    /// streaks down the gullies, never a band of constant depth.
    static func snowCap(_ ridge: [Double], summitY: Double, base: Double, fraction: Double, seed: UInt32) -> [[CGPoint]] {
        guard fraction > 0 else { return [] }
        var r = SceneRNG(seed)
        let line = summitY + fraction * (base - summitY)
        let ph = [r.next() * 6, r.next() * 6]
        var streaks: [(j: Double, w: Double, len: Double)] = []
        let lenScale = min(fraction, 0.32) / 0.25
        // gullies only where there is snow to streak: spread along the snow-covered part of the ridge
        let snowy = ridge.indices.filter { ridge[$0] < line - 8 }
        if let lo = snowy.first, let hi = snowy.last {
            let n = max(4, min(9, (hi - lo) / 14))
            for k in 0..<n {
                let j = Double(lo) + (Double(hi - lo)) * (Double(k) + 0.2 + 0.6 * r.next()) / Double(n)
                streaks.append((j, 2 + r.next() * 4.5, (14 + r.next() * 52) * lenScale))
            }
        }
        let bays = Noise1D(seed: seed &+ 911)
        var edge: [Double] = []
        for j in 0..<ridge.count {
            let jd = Double(j)
            // where the cap is deep (a broad massif) its edge wanders more, so it never reads as a band
            let depth = max(0, line - ridge[j])
            let amp = 12 + 0.22 * depth
            var e = line + amp * (0.6 * sin(jd / 23 + ph[0]) + 0.3 * sin(jd / 7.7 + ph[1])) + 4.5 * sin(jd / 3.3 + ph[1] * 2)
            e += 0.5 * depth * (bays(jd / 34) - 0.5) * 2
            // gullies: streaks that taper to a point
            for st in streaks {
                let u = abs(jd - st.j) / st.w
                if u < 1 { e += st.len * pow(1 - u, 1.6) }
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
}
