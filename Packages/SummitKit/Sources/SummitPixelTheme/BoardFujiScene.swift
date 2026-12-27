import Foundation
import SummitCore
import SummitScene

/// The "board" direction (prototypes/pixel/b-dir-board/fuji_lakeside.py, cycle 2) ported onto the engine:
/// Mt. Fuji from Lake Kawaguchi (Oishi Park) in the concept board's "Pixel - Lakeside" style, 320x205 native.
/// Noon and night are two separately built palettes (each merged down to at most 48 entries, so their index
/// layouts differ) over two index buffers; motion on a 96-frame (12 fps, 8 s) loop.
///
/// The port keeps the prototype's arithmetic (numpy's default_rng via `NumpyRandom`, Python's
/// round-half-even, floor division and modulo, truncating int()) so frames match the prototype pixel for pixel.
public struct BoardFujiScene: PixelScene {
    public static let W = 320, H = 205, SCALE = 4
    public static let fps = 12, loopSeconds = 8.0
    public static let NF = 96
    static let palTarget = 48
    static let seam = 4.0

    public var width: Int { Self.W }
    public var height: Int { Self.H }
    public let mountain: Mountain
    public let day: Board
    public let night: Board
    public let book: PaletteBook
    let dayPalette: PixelPalette, nightPalette: PixelPalette
    public var cycles: [ColorCycle] { [] }

    public init(mountain m: Mountain) {
        mountain = m
        let g = Geometry(m)
        day = Board(tod: "day", g: g)
        night = Board(tod: "night", g: g)
        let n = max(day.P.cols.count, night.P.cols.count)
        func pad(_ c: [UInt32]) -> PixelPalette { PixelPalette(hex: c + Array(repeating: c[0], count: n - c.count)) }
        dayPalette = pad(day.P.cols)
        nightPalette = pad(night.P.cols)
        book = PaletteBook(keyframes: [
            PaletteKey(.day): dayPalette,
            PaletteKey(.night): nightPalette,
            PaletteKey(.blue): nightPalette,
        ])
    }

    public func isNight(hour: Double) -> Bool {
        let s = SkyState(mountain: mountain, hour: hour)
        let ph = s.blend < 0.5 ? s.from : s.to
        return ph == .night || ph == .blue
    }

    /// The prototype has one palette per time of day and their index layouts differ, so no blending:
    /// the hour picks the day or the night board whole.
    public func palette(at time: PixelTime) -> PixelPalette {
        isNight(hour: time.hour) ? nightPalette : dayPalette
    }

    public static func frameIndex(_ seconds: Double) -> Int { pyMod(Int((seconds * Double(fps)).rounded()), NF) }

    public func draw(into canvas: inout PixelCanvas, at time: PixelTime) {
        let b = isNight(hour: time.hour) ? night : day
        let img = b.frame(Self.frameIndex(time.seconds))
        for y in 0..<min(canvas.height, Self.H) {
            for x in 0..<min(canvas.width, Self.W) { canvas[x, y] = UInt8(img[y * Self.W + x]) }
        }
    }
}

// MARK: - palettes

private let palSpec: [String: [(String, [UInt32])]] = [
    "day": [
        ("sky", [0x3a7fd0, 0x4791dd, 0x5da2e4, 0x78b3ea, 0x95c5ef, 0xb3d6f2, 0xcfe4f3]),
        ("sun", [0xfffbea]),
        ("cloud", [0xffffff, 0xe2ebf4, 0xb9cadc, 0x97adc8]),
        ("snow", [0xf6f8fc, 0xd5e0ef, 0xaebfdb, 0x8e9fc6]),
        ("rock", [0x8389b2, 0x6c739e, 0x5b628c, 0x4b5279]),
        ("forest", [0x4d6680, 0x3f566f, 0x33485f, 0x283a4f]),
        ("haze", [0x9fb4d2, 0x8aa1c4]),
        ("hill", [0x5b6f6a, 0x4c5d5a, 0x3e4d4c, 0x313e3f]),
        ("hillwarm", [0x8b6a58, 0x7a5a50, 0x6f7350]),
        ("roof", [0x4a5772, 0x38435c]), ("wall", [0xd9d6cc, 0xb9b7b2, 0x8d8d93]), ("win", [0x6c7a90]), ("lamp", [0x6c7a90]),
        ("water", [0xa8c9e6, 0x7fb0dc, 0x5b95c9, 0x4a83b9, 0x3c70a6, 0x305e91, 0x264d7c]),
        ("glint", [0xffffff]),
        ("bank", [0x7d7a4a, 0x626238, 0x4a4c2c, 0x35381f, 0x252817]),
        ("susuki", [0xefe3c0, 0xd6c597, 0xad9a6c]), ("reed", [0x6e6a40, 0x4d4b2c]),
        ("maple", [0xf0874a, 0xd9542e, 0xb53a26, 0x86281f, 0x5a1d1b]), ("trunk", [0x4a3428, 0x2e211b]),
        ("bird", [0x2b3446]), ("hiker", [0xff6b3d]), ("trail", [0xb8b6c8]), ("star", [0xffffff]), ("star2", [0xffffff]),
    ],
    "night": [
        ("sky", [0x04070f, 0x070c1b, 0x0b1328, 0x101b37, 0x162447, 0x1e2f56, 0x283c66]),
        ("sun", [0xf1edd8]),
        ("cloud", [0x6f7ea6, 0x56648d, 0x414e76, 0x2f3a5c]),
        ("snow", [0xc9d5f0, 0xa1afd6, 0x7987b5, 0x5a6795]),
        ("rock", [0x3f4670, 0x353b62, 0x2c3255, 0x242947]),
        ("forest", [0x222c44, 0x1c253b, 0x161e32, 0x111829]),
        ("haze", [0x2c3a62, 0x263356]),
        ("hill", [0x1a2232, 0x151c2a, 0x111723, 0x0d121c]),
        ("hillwarm", [0x241f2c, 0x1f1a26, 0x1c2226]),
        ("roof", [0x1b2236, 0x141a2a]), ("wall", [0x3a3f52, 0x2d3244, 0x23283a]), ("win", [0xffcf6e]), ("lamp", [0xffaf52]),
        ("water", [0x3b4f80, 0x2c3d6a, 0x223259, 0x1b2a4c, 0x152241, 0x101b36, 0x0b142a]),
        ("glint", [0xf1edd8]),
        ("bank", [0x2a2d2a, 0x202420, 0x191c19, 0x121512, 0x0b0d0b]),
        ("susuki", [0x8f90a0, 0x6c6e80, 0x4b4d5e]), ("reed", [0x1d211c, 0x141712]),
        ("maple", [0x5a2a34, 0x4a222d, 0x3a1c27, 0x2c1620, 0x1f1018]), ("trunk", [0x17121a, 0x0f0c12]),
        ("bird", [0x9aa6c8]), ("hiker", [0xfff0be]), ("trail", [0x3d4566]), ("star", [0xfff8e6]), ("star2", [0x9aa6c8]),
    ],
]

private let protect: Set<String> = ["sun", "win", "lamp", "hiker", "star", "glint"]

/// The prototype's `Palette`: unique colours in spec order, then near-duplicates of different ramps merged.
public struct BoardPalette: Sendable {
    public var cols: [UInt32]
    var idx: [String: [Int]]
    public let rawEntries: Int

    init(_ spec: [(String, [UInt32])], target: Int) {
        var cols: [UInt32] = []
        var keys: [Set<String>] = []
        var raw: [String: [Int]] = [:]
        for (k, v) in spec {
            var l: [Int] = []
            for c in v {
                if !cols.contains(c) { cols.append(c); keys.append([]) }
                let i = cols.firstIndex(of: c)!
                keys[i].insert(k)
                l.append(i)
            }
            raw[k] = l
        }
        rawEntries = cols.count
        func ch(_ c: UInt32) -> (Int, Int, Int) { (Int(c >> 16 & 255), Int(c >> 8 & 255), Int(c & 255)) }
        var alive = Array(0..<cols.count)
        var remap = alive
        while alive.count > target {
            var best: (Int, Int, Int)?
            for a in 0..<alive.count {
                let i = alive[a]
                if !keys[i].isDisjoint(with: protect) { continue }
                for b in (a + 1)..<max(a + 1, alive.count) {
                    let j = alive[b]
                    if !keys[j].isDisjoint(with: protect) || !keys[i].isDisjoint(with: keys[j]) { continue }
                    if keys[i].union(keys[j]).isSuperset(of: ["rock", "forest"]) { continue }
                    let ci = ch(cols[i]), cj = ch(cols[j])
                    let d = 2 * (ci.0 - cj.0) * (ci.0 - cj.0) + 4 * (ci.1 - cj.1) * (ci.1 - cj.1) + 3 * (ci.2 - cj.2) * (ci.2 - cj.2)
                    if best == nil || d < best!.0 { best = (d, i, j) }
                }
            }
            guard let (_, i, j) = best else { break }
            keys[i].formUnion(keys[j])
            alive.removeAll { $0 == j }
            for k in remap.indices where remap[k] == j { remap[k] = i }
        }
        var order: [Int: Int] = [:]
        for (n, old) in alive.enumerated() { order[old] = n }
        self.cols = alive.map { cols[$0] }
        idx = raw.mapValues { $0.map { order[remap[$0]]! } }
    }

    func callAsFunction(_ k: String, _ j: Int = 0) -> Int { idx[k]![j] }
    func ramp(_ k: String) -> [Int] { idx[k]! }
}

// MARK: - geometry and noise

private let bayer: [[Double]] = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]].map { $0.map { (Double($0) + 0.5) / 16 } }
@inline(__always) private func BY(_ y: Int, _ x: Int) -> Double { bayer[y & 3][x & 3] }

struct Geometry {
    let fuji: [Double], shoreHills: [Double]
    let sx: Double, sy: Double
    let waterY: Int
    let hz: Double
    let trail: [(x: Double, y: Double, vis: Bool, t: Double)]

    init(_ m: Mountain) {
        let K = 820.0 / 900.0
        let OX = (1600.0 * K - 1280.0) / 2
        let S = Double(BoardFujiScene.SCALE)
        func toNative(_ X: Double, _ Y: Double) -> (Double, Double) { ((X * K - OX) / S, Y * K / S) }
        func ridge(_ r: [Double]) -> [Double] {
            (0..<BoardFujiScene.W).map { x in
                let X = ((Double(x) + 0.5) * S + OX) / K
                let f = min(399.999, max(0, X / 4))
                let i = Int(f)
                let Y = r[i] + (r[i + 1] - r[i]) * (f - Double(i))
                return Y * K / S
            }
        }
        fuji = ridge(m.layers[2].ridge)
        shoreHills = ridge(m.layers[3].ridge)
        (sx, sy) = toNative(m.summit.x, m.summit.y)
        waterY = pyRound((m.water?.y ?? 0) * K / S)
        hz = m.projection.horizonY * K / S
        trail = m.trail.points.map { p in
            let (x, y) = toNative(p.x, p.y)
            return (x, y, p.visible, p.t)
        }
    }
}

struct VNoise {
    let p: [Double]
    init(_ seed: UInt64, _ n: Int = 512) {
        var r = NumpyRandom(seed: seed)
        p = (0..<n).map { _ in r.random() }
    }
    func callAsFunction(_ x: Double) -> Double {
        let fi = x.rounded(.down)
        let i = Int(fi)
        let t = x - fi
        let u = t * t * (3 - 2 * t)
        let n = p.count
        return p[pyMod(i, n)] + (p[pyMod(i + 1, n)] - p[pyMod(i, n)]) * u
    }
}

/// An H x W index image; -1 = empty, -2 = the inlet marker.
struct Img {
    var a: [Int]
    init(_ v: Int) { a = Array(repeating: v, count: BoardFujiScene.W * BoardFujiScene.H) }
    subscript(_ y: Int, _ x: Int) -> Int {
        get { a[y * BoardFujiScene.W + x] }
        set { a[y * BoardFujiScene.W + x] = newValue }
    }
}

private let W = BoardFujiScene.W, H = BoardFujiScene.H

private func crown(_ img: inout Img, _ cx: Double, _ cy: Double, _ rx: Double, _ ry: Double, _ ramp: [Int],
                   _ r: inout NumpyRandom, litDx: Int = -1) {
    let n = ramp.count
    var lumps: [(Double, Double, Double, Double)] = []
    for _ in 0..<5 {
        let a = cx + (r.random() - 0.5) * rx * 1.2
        let b = cy + (r.random() - 0.5) * ry * 0.8
        let c = rx * (0.45 + r.random() * 0.35)
        let d = ry * (0.45 + r.random() * 0.35)
        lumps.append((a, b, c, d))
    }
    lumps.append((cx, cy, rx, ry))
    for y in (Int(cy - ry * 1.5) - 1)..<(Int(cy + ry * 1.5) + 2) {
        for x in (Int(cx - rx * 1.6) - 1)..<(Int(cx + rx * 1.6) + 2) {
            if !(0 <= x && x < W && 0 <= y && y < H) { continue }
            var best = 9.0
            for (lx, ly, lrx, lry) in lumps {
                let nx = (Double(x) + 0.5 - lx) / lrx, ny = (Double(y) + 0.5 - ly) / lry
                let dd = nx * nx + ny * ny
                if dd <= 1 { best = min(best, ny * 0.8 + nx * 0.45 * Double(-litDx) * -1) }
            }
            if best == 9 { continue }
            let v = (best + 1) / 2 * Double(n - 1) + (BY(y, x) - 0.5) * 0.7
            img[y, x] = ramp[max(0, min(n - 1, pyRound(v)))]
        }
    }
}

private func cloudSprite(_ P: BoardPalette, _ r: inout NumpyRandom, _ w: Int, _ h: Int, flat: Bool = false) -> [[Int]] {
    var spr = Array(repeating: Array(repeating: -1, count: w), count: h)
    let ramp = P.ramp("cloud")
    let n = 7 + Int(r.random() * 4)
    var circles: [(Double, Double, Double)] = []
    let hd = Double(h), wd = Double(w)
    for i in 0..<n {
        let u = (Double(i) + 0.5 + (r.random() - 0.5) * 0.6) / Double(n)
        var cr = hd * (0.22 + 0.42 * sin(Double.pi * u)) * (0.85 + r.random() * 0.3)
        cr = min(hd / 1.75, cr, wd / 2.2)
        circles.append((cr + u * (wd - 2 * cr), hd - cr * (flat ? 0.55 : 0.7), cr))
    }
    for y in 0..<h {
        for x in 0..<w {
            var v = 9.0
            for (cx, cy, cr) in circles {
                let nx = (Double(x) + 0.5 - cx) / cr, ny = (Double(y) + 0.5 - cy) / cr
                if nx * nx + ny * ny <= 1 { v = min(v, ny * 0.85 + nx * 0.3) }
            }
            if v == 9 { continue }
            let th = (BY(y, x) - 0.5) * 0.22
            var k = v + th < -0.35 ? 0 : v + th < 0.2 ? 1 : v + th < 0.55 ? 2 : 3
            if y >= h - 2 { k = max(k, 2) }
            spr[y][x] = ramp[k]
        }
    }
    return spr
}

private func blit(_ img: inout Img, _ spr: [[Int]], _ x0: Int, _ y0: Int) {
    for y in 0..<spr.count {
        let yy = y0 + y
        if !(0 <= yy && yy < H) { continue }
        for x in 0..<spr[y].count {
            let xx = x0 + x
            if 0 <= xx && xx < W && spr[y][x] >= 0 { img[yy, xx] = spr[y][x] }
        }
    }
}

// MARK: - one time of day

public struct Board: Sendable {
    struct Cloud: Sendable { let x: Int, y: Int, back: Bool, spr: [[Int]], ph: Double }
    struct Blade: Sendable { let x: Int, base: Int, h: Int, ph: Double, plume: Bool, reed: Bool }

    let night: Bool
    public let P: BoardPalette
    let g: Geometry
    let sky: Img, fuji: Img, shore: Img, fg: Img, crownImg: Img
    let orbX: Int
    let lights: [(Int, Int)]
    let edge: [Int], edgePost: [Int]
    let clouds: [Cloud]
    let blades: [Blade]
    let lut: [Int]
    let stars: [(Int, Int, Double, Double)]

    init(tod: String, g: Geometry) {
        self.g = g
        night = tod == "night"
        let P = BoardPalette(palSpec[tod]!, target: BoardFujiScene.palTarget)
        self.P = P
        var sky = Img(0)
        Self.paintSky(P, &sky, g)
        orbX = Self.paintOrb(P, &sky, night)
        self.sky = sky
        var fuji = Img(-1)
        Self.paintFuji(P, &fuji, g)
        self.fuji = fuji
        var shore = Img(-1)
        lights = Self.paintFarShore(P, &shore, night, g)
        self.shore = shore
        let water = P.ramp("water")
        var edge = Array(repeating: -1, count: W), post = Array(repeating: -1, count: W)
        let en = VNoise(97)
        for x in 0..<W {
            if en(Double(x) * 0.18) > 0.74 && !night { edge[x] = water[1] }
            else if en(Double(x) * 0.18) > 0.72 { edge[x] = water[2] }
        }
        for (dx0, dl) in [(22, 5), (64, 4), (104, 6), (150, 3), (187, 4)] {
            for x in dx0..<(dx0 + dl) { edge[x] = !night ? P("wall", 1) : P("wall", 2) }
            post[dx0 + dl - 1] = P("roof", 1)
            post[dx0] = P("roof", 1)
        }
        self.edge = edge
        edgePost = post
        var r = NumpyRandom(seed: 19)
        var cl: [Cloud] = []
        for (x, y, w, h, band) in [(14, 18, 46, 13, "back"), (92, 34, 30, 9, "back"), (206, 22, 38, 11, "back"),
                                   (290, 46, 30, 8, "back"), (96, 99, 44, 12, "flank")] {
            let spr = cloudSprite(P, &r, w, h, flat: false)
            cl.append(Cloud(x: x, y: y, back: band == "back", spr: spr, ph: r.random() * 6.283))
        }
        clouds = cl
        let fgp = Self.makeForeground(P, night)
        fg = fgp.0
        crownImg = fgp.1
        blades = fgp.2
        // water lookup table
        func rgb(_ c: UInt32) -> [Double] { [Double(c >> 16 & 255), Double(c >> 8 & 255), Double(c & 255)] }
        let wr = P.ramp("water")
        let cand = Array(Set(wr + Array(P.ramp("snow").dropFirst()) + Array(P.ramp("rock").dropFirst()) + P.ramp("forest") + P.ramp("hill"))).sorted()
        let cc = cand.map { rgb(P.cols[$0]) }
        let tint = rgb(P.cols[wr[4]])
        var lut: [Int] = []
        let nightNow = night
        for c in P.cols {
            let cv = rgb(c)
            let t = (0..<3).map { (cv[$0] * 0.58 + tint[$0] * 0.42) * (!nightNow ? 0.92 : 0.95) }
            var bi = 0, bd = Double.infinity
            for (n, q) in cc.enumerated() {
                let d0 = q[0] - t[0], d1 = q[1] - t[1], d2 = q[2] - t[2]
                let d = d0 * d0 + d1 * d1 + d2 * d2
                if d < bd { bd = d; bi = n }
            }
            lut.append(cand[bi])
        }
        self.lut = lut
        var rs = NumpyRandom(seed: 5)
        stars = (0..<110).map { _ in
            let a = Int(rs.random() * Double(W)), b = Int(rs.random() * 120), c = rs.random(), d = rs.random() * 6.283
            return (a, b, c, d)
        }
    }

    static func paintSky(_ P: BoardPalette, _ img: inout Img, _ g: Geometry) {
        let ramp = P.ramp("sky")
        let n = ramp.count - 1
        let bounds = (1...n).map { k in pow(Double(k) / Double(n), 1 / 0.9) * Double(g.waterY - 2) }
        let bx: [[Double]] = bounds.enumerated().map { bi, b in
            (0..<W).map { x in
                let xs = Double(x) + 0.5
                return b + 2.2 * sin(xs * 0.031 + Double(bi) * 1.9) + 0.9 * sin(xs * 0.087 + Double(bi) * 0.7)
            }
        }
        for y in 0..<H {
            let yc = Double(y) + 0.5
            for x in 0..<W {
                var k = 0
                for b in bx where yc >= b[x] { k += 1 }
                var c = ramp[min(n, k)]
                for (bi, bb) in bx.enumerated() {
                    let b = bb[x]
                    let f = (yc - (b - seamHalf)) / BoardFujiScene.seam
                    if abs(yc - b) < seamHalf { c = f > BY(y, x) ? ramp[bi + 1] : ramp[bi] }
                }
                img[y, x] = c
            }
        }
    }
    static let seamHalf = BoardFujiScene.seam / 2

    static func paintOrb(_ P: BoardPalette, _ img: inout Img, _ night: Bool) -> Int {
        let (cx, cy, r): (Double, Double, Double) = night ? (262, 24, 4.6) : (276, 9, 5.5)
        for y in max(0, Int(cy - r) - 1)..<(Int(cy + r) + 2) {
            for x in (Int(cx - r) - 1)..<(Int(cx + r) + 2) {
                if !(0 <= x && x < W && 0 <= y && y < H) { continue }
                if hypot(Double(x) + 0.5 - cx, Double(y) + 0.5 - cy) <= r {
                    if night && hypot(Double(x) + 0.5 - cx - r * 0.5, Double(y) + 0.5 - cy + r * 0.25) < r * 0.82 { continue }
                    img[y, x] = P("sun")
                }
            }
        }
        return Int(cx)
    }

    static func paintFuji(_ P: BoardPalette, _ img: inout Img, _ g: Geometry) {
        let gul = VNoise(7), gul2 = VNoise(13), edge = VNoise(29)
        let snow = P.ramp("snow"), rock = P.ramp("rock"), forest = P.ramp("forest")
        func elev(_ y: Double) -> Double { 830 + (g.hz - y) / (g.hz - g.sy) * (3776 - 830) }
        for x in 0..<W {
            let xd = Double(x)
            let top = Int((g.fuji[x] - 0.5).rounded(.up))
            if max(0, top) >= g.waterY { continue }
            for y in max(0, top)..<g.waterY {
                let yd = Double(y)
                let th = atan2(xd + 0.5 - g.sx, yd + 0.5 - (g.sy - 18))
                var gg = gul(th * 40 + 3) * 0.65 + gul2(th * 95) * 0.35
                let rad = hypot(xd + 0.5 - g.sx, yd + 0.5 - g.sy)
                gg = gg + (edge(rad * 0.35 + th * 30) - 0.5) * 0.28
                let e = elev(yd + 0.5)
                let line = 2700 + (edge(xd * 0.21) - 0.5) * 260
                let finger = max(0.0, (0.46 - gg)) / 0.46
                let snowline = max(2380.0, line - pow(finger, 1.3) * 700)
                let litSide = (gg + (xd + 0.5 >= g.sx ? 0.07 : 0.0)) > 0.47
                let distRidge = yd - g.fuji[x]
                var c: Int
                if e > snowline {
                    if e > 3550 && gg < 0.4 { gg = 0.4 }
                    if gg < 0.30 && e < 3500 { c = litSide ? snow[2] : snow[3] }
                    else if gg < 0.40 { c = litSide ? snow[1] : snow[2] }
                    else { c = litSide ? snow[0] : snow[1] }
                    if distRidge < 1.0 { c = snow[0] }
                    if e - snowline < 40 && gg < 0.5 && BY(y, x) > 0.75 { c = litSide ? rock[0] : rock[1] }
                    img[y, x] = c
                    continue
                }
                if e > 2300 + (edge(xd * 0.3 + 50) - 0.5) * 200 {
                    var k = litSide ? 0 : 1
                    if gg < 0.33 { k += 1 }
                    if e < 2500 + (edge(xd * 0.45 + 300) - 0.5) * 120 { k += 1 }
                    c = rock[min(3, k)]
                    if distRidge < 1.0 { c = rock[0] }
                } else {
                    var k = litSide ? 0 : 1
                    if gg < 0.3 { k += 1 }
                    if e < 1900 + (edge(xd * 0.4 + 700) - 0.5) * 160 { k += 1 }
                    c = forest[min(3, k)]
                    if distRidge < 1.0 { c = forest[0] }
                }
                img[y, x] = c
            }
        }
    }

    static func paintFarShore(_ P: BoardPalette, _ img: inout Img, _ night: Bool, _ g: Geometry) -> [(Int, Int)] {
        let hill = P.ramp("hill"), warm = P.ramp("hillwarm")
        var r = NumpyRandom(seed: 41)
        let nz = VNoise(53)
        let WY = g.waterY
        let top = g.shoreHills.map { min($0, Double(WY - 2)) }
        for x in 0..<W {
            let xd = Double(x)
            let bump = 1.2 * sin(xd * 0.9 + nz(xd * 0.3) * 4) + (nz(xd * 0.5 + 9) - 0.5) * 2
            let t = pyRound(top[x] + bump)
            if max(0, t) < WY {
                for y in max(0, t)..<WY {
                    let depth = y - t
                    var k = depth < 1 ? 0 : depth < 3 ? 1 : depth < 6 ? 2 : 3
                    if k < 3 && BY(y, x) > 0.75 { k += 1 }
                    img[y, x] = hill[k]
                }
            }
        }
        for x in stride(from: 0, to: W, by: 3) {
            if r.random() < 0.55 { continue }
            let cy = top[x] + 1 + r.random() * 3
            if cy > Double(WY - 3) { continue }
            let rx = 1.6 + r.random() * 1.6, ry = 1.3 + r.random()
            let rmp: [Int] = r.random() < 0.35 ? [warm[Int(r.random() * 3)], hill[1], hill[2]] : [hill[0], hill[1], hill[2]]
            let cx = Double(x) + r.random() * 2
            crown(&img, cx, cy, rx, ry, rmp, &r)
        }
        let roof = P.ramp("roof"), wall = P.ramp("wall")
        var lights: [(Int, Int)] = []

        func building(_ x: Int, _ b: Int, _ w: Int, _ h: Int, _ hotel: Bool) {
            let litWall = !night ? wall[0] : wall[1]
            for yy in (b - h + 1)...b {
                for xx in x..<(x + w) where 0 <= xx && xx < W {
                    img[yy, xx] = xx == x + w - 1 ? litWall : (!night ? wall[1] : wall[2])
                }
            }
            if hotel {
                for xx in x..<(x + w) where 0 <= xx && xx < W { img[b - h, xx] = roof[1] }
                for yy in stride(from: b - h + 2, to: b, by: 2) {
                    for xx in stride(from: x + 1, to: x + w - 1, by: 2) {
                        if 0 <= xx && xx < W && r.random() < (night ? 0.7 : 1) {
                            img[yy, xx] = night ? P("win") : wall[2]
                            if night { lights.append((xx, yy)) }
                        }
                    }
                }
            } else {
                for xx in (x - 1)..<(x + w + 1) where 0 <= xx && xx < W {
                    img[b - h, xx] = xx < x + pyDiv(w, 2) ? roof[0] : roof[1]
                }
                for xx in x..<(x + w) where 0 <= xx && xx < W { img[b - h - 1, xx] = roof[0] }
                let pick = r.random(), pos = r.random()
                if night && pick < 0.8 {
                    let xx = x + Int(pos * Double(w))
                    if 0 <= xx && xx < W { img[b, xx] = P("win"); lights.append((xx, b)) }
                } else if !night && pick < 0.7 {
                    let xx = x + Int(pos * Double(w - 1))
                    if 0 <= xx && xx < W { img[b, xx] = wall[2] }
                }
            }
        }

        let base = WY - 2
        let clusters = [(8, 30), (50, 24), (88, 34), (136, 18), (178, 12)]
        let singles = [200, 226, 251, 283, 305]
        for _ in 0..<60 {
            let tx = r.random() * Double(W)
            let cy = Double(WY) - 1.5 - r.random() * 2
            let rx = 1.8 + r.random() * 1.6
            let ry = 1.5 + r.random()
            let c0 = r.random() < 0.4 ? warm[Int(r.random() * 2)] : hill[1]
            crown(&img, tx, cy, rx, ry, [c0, hill[2], hill[3]], &r)
        }
        for (cx0, size) in clusters {
            let tiers = size > 20 ? 3 : 2
            for tier in stride(from: tiers - 1, through: 0, by: -1) {
                let b = base - tier * 3
                let inset = tier * 3
                if tier > 0 {
                    for xx in (cx0 + inset - 1)..<(cx0 + size - inset + 1) {
                        if 0 <= xx && xx < W && r.random() < 0.75 { img[b + 1, xx] = !night ? wall[1] : wall[2] }
                    }
                }
                for _ in 0..<max(1, pyDiv(size, 10)) {
                    let tx = Double(cx0 + inset) + r.random() * Double(size - 2 * inset)
                    let rx = 1.3 + r.random()
                    let ry = 1.4 + r.random() * 0.6
                    crown(&img, tx, Double(b) - 2.5, rx, ry, [hill[1], hill[2], hill[3]], &r)
                }
                var xx = cx0 + inset + Int(r.random() * 2)
                while xx < cx0 + size - inset - 3 {
                    let w = 3 + Int(r.random() * 3)
                    if r.random() < 0.85 { building(xx, b, w, 2, false) }
                    xx += w + 1 + Int(r.random() * 2)
                }
            }
            if cx0 < 130 {
                let hw = 5 + Int(r.random() * 3)
                let hx = cx0 + 2 + Int(r.random() * Double(max(1, size - hw - 4)))
                let hh = 6 + Int(r.random() * 4)
                building(hx, base, hw, hh, true)
            }
        }
        for sx in singles {
            let w = 3 + Int(r.random() * 2)
            building(sx, base, w, 2, false)
        }
        if night {
            for xx in stride(from: 6, to: 300, by: 7) {
                if r.random() < 0.7 && (xx < 190 || r.random() < 0.3) {
                    img[base + 1, xx] = P("lamp")
                    lights.append((xx, base + 1))
                }
            }
        }
        for (x0, w) in [(34, 5), (75, 4), (124, 6), (162, 5), (214, 8), (240, 6), (268, 7), (296, 5)] {
            for xx in x0..<(x0 + w) where 0 <= xx && xx < W { img[WY - 1, xx] = -2 }
        }
        return lights
    }

    static func makeForeground(_ P: BoardPalette, _ night: Bool) -> (Img, Img, [Blade]) {
        let bank = P.ramp("bank")
        var r = NumpyRandom(seed: 71)
        let nz = VNoise(83)
        var fg = Img(-1)
        var bankTop = Array(repeating: 0, count: W)
        for x in 0..<W {
            let xd = Double(x)
            var t = 191 + pyRound((nz(xd * 0.05) - 0.5) * 5 + (nz(xd * 0.23 + 40) - 0.5) * 2)
            if x < 70 { t -= Int(Double(70 - x) * 0.06) }
            bankTop[x] = t
            if t < H {
                for y in t..<H {
                    let d = y - t
                    var k = d == 0 ? 0 : d < 3 ? 1 : d < 7 ? 2 : 3
                    if d > 0 && k < 3 && BY(y, x) > 0.7 { k += 1 }
                    fg[y, x] = bank[k]
                }
            }
        }
        for x0 in stride(from: 96, to: 240, by: 12) {
            for x in x0..<(x0 + 9) {
                let ty = bankTop[x] + 3
                if 0 <= ty && ty < H {
                    fg[ty, x] = bank[0]
                    if ty + 1 < H { fg[ty + 1, x] = bank[1] }
                }
            }
        }
        let trunk = P.ramp("trunk")
        let tx = 14
        if 150 <= bankTop[tx] {
            for y in 150...bankTop[tx] {
                for dx in (y > 170 ? [0, 1, 2] : [0, 1]) { fg[y, tx + dx] = dx == 0 ? trunk[0] : trunk[1] }
            }
        }
        for (bx, by, ex, ey) in [(15, 170, 30, 151), (14, 163, 0, 150), (15, 158, 26, 140), (14, 150, 4, 139),
                                 (15, 146, 15, 130), (15, 168, 6, 159)] {
            for s in 0..<24 {
                let f = Double(s) / 23
                fg[Int(Double(by) + Double(ey - by) * f), Int(Double(bx) + Double(ex - bx) * f)] = trunk[1]
            }
        }
        let maple = P.ramp("maple")
        let crowns: [(Double, Double, Double, Double)] = [(15, 129, 10, 3.6), (9, 138, 17, 3.8), (17, 139, 15, 3.6), (6, 148, 19, 3.8),
                                                          (26, 150, 13, 3.4), (12, 157, 12, 3)]
        var crownImg = Img(-1)
        var clumps: [(Double, Double, Double)] = []
        for (cx, cy, rx, ry) in crowns {
            for _ in 0..<Int(rx * 1.4) {
                let a = r.random() * 2 * Double.pi
                let d = sqrt(r.random())
                let lr = 1.6 + r.random() * 1.6
                clumps.append((cx + cos(a) * rx * d, cy + sin(a) * ry * d * 0.8, lr))
            }
        }
        clumps = clumps.enumerated().sorted { ($0.element.1, $0.offset) < ($1.element.1, $1.offset) }.map { $0.element }
        let n = maple.count
        for (lx, ly, lr) in clumps {
            for y in (Int(ly - lr) - 1)..<(Int(ly + lr) + 2) {
                for x in (Int(lx - lr * 1.3) - 1)..<(Int(lx + lr * 1.3) + 2) {
                    if !(0 <= x && x < W && 0 <= y && y < H) { continue }
                    let nx = (Double(x) + 0.5 - lx) / (lr * 1.3), ny = (Double(y) + 0.5 - ly) / lr
                    let dd = nx * nx + ny * ny
                    if dd > 1 || (dd > 0.7 && BY(y, x) > 0.8) { continue }
                    let v = ny * 0.75 + nx * 0.35 + 0.15 * (ly - 128) / 26
                    var k = v < -0.45 ? 0 : v < 0.05 ? 1 : v < 0.5 ? 2 : 3
                    if dd > 0.55 && ny > 0.3 { k = 3 }
                    crownImg[y, x] = maple[min(n - 1, k)]
                }
            }
        }
        for y in 0..<H {
            for x in 0..<W {
                let hole = r.random() < 0.06
                if hole && crownImg[y, x] >= 0 && BY(y, x) > 0.5 { crownImg[y, x] = -1 }
            }
        }
        var blades: [Blade] = []
        for _ in 0..<190 {
            let x = Int(r.random() * Double(W))
            let edge = x < 80 || x > 230
            if !edge && r.random() < 0.45 { continue }
            let h = edge ? 6 + Int(r.random() * 11) : 3 + Int(r.random() * 6)
            let base = bankTop[x] + 1 + Int(r.random() * 3)
            let ph = Double(x) * 0.08 + r.random() * 1.2
            let plume = r.random() < 0.5
            let reed = r.random() < 0.25
            blades.append(Blade(x: x, base: base, h: h, ph: ph, plume: plume, reed: reed))
        }
        blades = blades.enumerated().sorted { ($0.element.base, $0.offset) < ($1.element.base, $1.offset) }.map { $0.element }
        return (fg, crownImg, blades)
    }

    func trailPoint(_ p: Double) -> (Double, Double, Int) {
        let tr = g.trail
        for i in 1..<tr.count where tr[i].t >= p {
            let a = tr[i - 1], b = tr[i]
            let f = (p - a.t) / max(1e-6, b.t - a.t)
            return (a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, i)
        }
        return (tr[tr.count - 1].x, tr[tr.count - 1].y, tr.count - 1)
    }

    /// The prototype's `Scene.frame(fi)`: index image, row-major.
    public func frame(_ fi: Int) -> [Int] {
        let NF = BoardFujiScene.NF, WY = g.waterY
        let ph = 2 * Double.pi * Double(fi) / Double(NF)
        var img = sky
        if night {
            for (x, y, b, sp) in stars {
                if Double(y) >= g.fuji[min(W - 1, x)] - 1 || img[y, x] == P("sun") { continue }
                let tw = sin(ph * Double(1 + Int(b * 3)) + sp) > 0.3
                if b > 0.55 || tw { img[y, x] = (b > 0.8 && tw) ? P("star") : P("star2") }
            }
            if 10 <= fi && fi < 16 {
                let k = fi - 10
                for j in 0..<4 {
                    let xx = 60 + k * 6 - j, yy = 20 + k * 2 - pyDiv(j, 2)
                    if j < 3 && 0 <= xx && xx < W { img[yy, xx] = j == 0 ? P("star") : P("star2") }
                }
            }
        }
        for c in clouds where c.back {
            let dx = pyRound(1.5 * sin(ph + c.ph) + 0.5)
            blit(&img, c.spr, c.x + dx, c.y)
        }
        for i in 0..<img.a.count where fuji.a[i] >= 0 { img.a[i] = fuji.a[i] }
        for c in clouds where !c.back {
            let dx = pyRound(1.5 * sin(ph + c.ph))
            blit(&img, c.spr, c.x + dx, c.y)
        }
        let tp = trailPoint(0.55)
        for (i, q) in g.trail.enumerated() {
            if i % 3 == 0 && q.vis && 0 <= Int(q.x) && Int(q.x) < W && img[Int(q.y), Int(q.x)] != P("cloud", 0) {
                img[pyRound(q.y), pyRound(q.x)] = P("trail")
            }
        }
        let hx = pyRound(tp.0), hy = pyRound(tp.1)
        img[hy - 1, hx] = P("hiker")
        img[hy, hx] = !night ? P("hiker") : P("trail")
        if night && pyMod(pyDiv(fi, 6), 4) != 3 { img[hy - 1, hx + 1] = P("hiker") }
        for i in 0..<img.a.count where shore.a[i] >= 0 { img.a[i] = shore.a[i] }
        for i in 0..<img.a.count where shore.a[i] == -2 { img.a[i] = P.ramp("water")[4] }
        let u = Double(fi) / Double(NF)
        let bx0 = -20 + u * Double(W + 60)
        let flock = [(0, 0), (-7, 3), (-12, -2), (-17, 5), (-21, 1)]
        let frames = [[(-2, -1), (2, -1), (-1, 0), (1, 0), (0, 0)], [(-2, 0), (-1, 0), (1, 0), (2, 0), (0, 0)],
                      [(-1, 0), (1, 0), (0, 0), (-2, 1), (2, 1)], [(-2, 0), (-1, 0), (1, 0), (2, 0), (0, 0)]]
        for (i, (dx, dy)) in flock.enumerated() {
            let x = pyRound(bx0 + Double(dx))
            let y = pyRound(40 + Double(dy) + 1.2 * sin(ph * 4 + Double(i)))
            let f = pyMod(pyDiv(fi, 2) + i, 4)
            for (ex, ey) in frames[f] where 0 <= x + ex && x + ex < W && 0 <= y + ey && y + ey < WY {
                img[y + ey, x + ex] = P("bird")
            }
        }
        let upper = img
        let water = P.ramp("water")
        for y in WY..<H {
            let src = 2 * WY - y - 1
            let dy = y - WY
            let amp = sin(Double(y) * 1.3 + ph * 4) * (0.35 + Double(dy) * 0.06)
            let sh = pyRound(amp)
            var row: [Int]
            if src < 0 {
                row = Array(repeating: water[5], count: W)
            } else {
                row = (0..<W).map { x in lut[upper[src, pyMod(x - sh, W)]] }
            }
            let drift = pyMod(y, 2) != 0 ? pyDiv(fi * 2, 3) : -pyDiv(fi * 2, 3)
            for x in 0..<W {
                let n = pyMod(x + drift + pyMod(y * 37, 64), 64)
                if dy > 7 && n < 1 + pyDiv(dy, 10) { row[x] = !night ? water[1] : water[2] }
                else if dy > 10 && 30 <= n && n < 31 + pyDiv(dy, 10) && pyMod(y, 3) == 0 { row[x] = water[5] }
            }
            for x in 0..<W { img[y, x] = row[x] }
            if dy == 0 { for x in 0..<W where edge[x] >= 0 { img[y, x] = edge[x] } }
            if dy == 1 { for x in 0..<W where edgePost[x] >= 0 { img[y, x] = edgePost[x] } }
        }
        var gr = NumpyRandom(seed: UInt64(1000 + pyMod(pyDiv(fi, 2), NF / 2)))
        for _ in 0..<(!night ? 26 : 18) {
            let yy = WY + 2 + Int(pow(gr.random(), 1.4) * Double(H - WY - 4))
            let spread = 6 + Double(yy - WY) * 0.9
            let xx = pyRound(Double(orbX) + (gr.random() - 0.5) * 2 * spread)
            let ln = 1 + Int(gr.random() * 4)
            for j in 0..<ln where 0 <= xx + j && xx + j < W {
                img[yy, xx + j] = (j < ln - 1 || ln == 1) ? P("glint") : water[0]
            }
        }
        if night {
            var lr = NumpyRandom(seed: UInt64(3000 + pyMod(pyDiv(fi, 3), NF / 3)))
            for (lx, ly) in lights {
                let ln = 6 + 2 * (WY - ly) + Int(lr.random() * 7)
                let end = min(H, WY + 1 + ln)
                if WY + 1 < end {
                    for yy in (WY + 1)..<end {
                        if lr.random() < 0.85 - 0.6 * Double(yy - WY) / Double(ln) {
                            let xx = lx + pyRound(sin(Double(yy) * 1.3 + ph * 4) * 0.6)
                            if 0 <= xx && xx < W {
                                img[yy, xx] = (yy - WY) < 4 ? P("lamp") : (lr.random() < 0.5 ? P("win") : water[0])
                            }
                        }
                    }
                }
            }
        }
        if !night {
            let bob = sin(ph * 2) > 0.3 ? 1 : 0
            let bx = 214, by = 167 + bob
            let hull = P("wall", 0)
            for x in bx..<(bx + 7) { img[by, x] = hull }
            img[by, bx + 6] = P("wall", 1)
            for x in bx..<(bx + 7) { img[by + 1, x] = P("roof", 1) }
            for x in (bx + 1)..<(bx + 6) { img[by + 2, x] = water[6] }
            img[by - 1, bx + 2] = P("roof", 1)
            img[by - 1, bx + 3] = P("hiker")
            img[by - 2, bx + 3] = P("trunk", 0)
        }
        for i in 0..<img.a.count where fg.a[i] >= 0 { img.a[i] = fg.a[i] }
        let cs = pyRound(0.6 * sin(ph * 2))
        for y in 0..<H {
            for x in 0..<W where crownImg[y, x] >= 0 {
                let xx = x + (y < 140 ? cs : 0)
                if 0 <= xx && xx < W { img[y, xx] = crownImg[y, x] }
            }
        }
        let sus = P.ramp("susuki"), reed = P.ramp("reed"), bank = P.ramp("bank")
        for b in blades {
            for k in 0..<b.h {
                let sway = pyRound(sin(ph * 3 + b.ph) * pow(Double(k) / Double(b.h), 1.5) * 2.2)
                let x = b.x + sway, y = b.base - k
                if !(0 <= x && x < W && 0 <= y && y < H) { continue }
                var c: Int
                if b.reed {
                    c = k % 3 != 0 ? reed[0] : reed[1]
                } else if b.plume && k >= b.h - 3 {
                    c = k == b.h - 1 ? sus[0] : k == b.h - 2 ? sus[1] : sus[2]
                    if x + 1 < W && k == b.h - 2 { img[y, x + 1] = sus[2] }
                } else {
                    c = k > pyDiv(b.h, 2) ? bank[0] : bank[1]
                }
                img[y, x] = c
            }
        }
        return img.a
    }
}
