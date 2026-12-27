import Foundation
import SummitCore
import SummitScene

/// The "craft" direction (prototypes/pixel/b-dir-craft/fuji_pixel.py) ported onto the engine: Mt. Fuji from
/// Oishi Park, late November, 320x205 native, 59 indices. Noon and night are palette swaps over one index
/// buffer; three colour-cycled water ranges; movers (mackerel sky, stratus streak, summit plume, reflection,
/// ripples, boat, susuki, momiji, kites) on clocks that close an 8 s loop.
///
/// The port keeps the prototype's arithmetic (its hash, Python's round-half-even, floor division and modulo)
/// so the frames match the prototype pixel for pixel.
public struct CraftFujiScene: PixelScene {
    public static let W = 320, H = 205
    public static let loopSeconds = 8.0
    static let shore = 151, bank = 180

    /// Index layout by role, as the prototype's NAMES list.
    public enum Ix {
        public static let sky: [UInt8] = [0, 1, 2, 3, 4, 5]
        public static let star: UInt8 = 6, moon: UInt8 = 7, moonring: UInt8 = 8
        public static let clLit: UInt8 = 9, clBody: UInt8 = 10, clShade: UInt8 = 11
        public static let snLit: UInt8 = 12, snMid: UInt8 = 13, snShade: UInt8 = 14
        public static let sc: UInt8 = 15, scShade: UInt8 = 16, fo: UInt8 = 17, foDark: UInt8 = 18
        public static let hillLit: UInt8 = 19, hill: UInt8 = 20, hillDark: UInt8 = 21
        public static let wall: UInt8 = 22, roof: UInt8 = 23, win: UInt8 = 24, lamp: UInt8 = 25
        public static let watFar: UInt8 = 26, wat: UInt8 = 27, watDeep: UInt8 = 28, refl: UInt8 = 29, lampref: UInt8 = 30
        public static let reedDark: UInt8 = 31, reed: UInt8 = 32, plume: UInt8 = 33, plumeHi: UInt8 = 34
        public static let lav: UInt8 = 35, lavHi: UInt8 = 36, lawn: UInt8 = 37, lawnDk: UInt8 = 38, earth: UInt8 = 39
        public static let maDark: UInt8 = 40, ma: UInt8 = 41, maHi: UInt8 = 42
        public static let r1: [UInt8] = [43, 44, 45, 46, 47, 48]
        public static let r2: [UInt8] = [49, 50, 51, 52, 53, 54]
        public static let r3: [UInt8] = [55, 56, 57, 58]
        // aliases
        public static let path = wall, boat = wall, bird = hillDark
        public static let count = 59
    }

    static let staticDay: [UInt32] = [
        0x2b56c4, 0x3866d0, 0x4878da, 0x5d8de2, 0x7aa6e8, 0xa3c3ec,
        0x2b56c4, 0x2b56c4, 0x2b56c4,
        0xfbfcff, 0xdfe8f5, 0xa9bddb,
        0xf4f6fd, 0xd3ddf2, 0xa5b4dc,
        0x6e6ea6, 0x5f5f98, 0x46548a, 0x3c4879,
        0x6f5c58, 0x38404f, 0x2b3242,
        0xbdb9b0, 0x454b62, 0x8f92a2, 0x2b3242,
        0x6493d2, 0x3a6cb4, 0x2e5c9f, 0x2d4a7e, 0x3a6cb4,
        0x6b5236, 0xa17d4c, 0xd2b077, 0xeedcab,
        0x7d7688, 0xa7a2b3, 0x7c7a48, 0x5d5d3c, 0x45342c,
        0x7c1f2b, 0xc2352b, 0xec7436,
        // R1, R2, R3 at phase 0
        0x3a6cb4, 0x3a6cb4, 0x4c7ec2, 0x78a0da, 0x4c7ec2, 0x3a6cb4,
        0x2e5c9f, 0x2e5c9f, 0x3e6cb0, 0x8fb6e8, 0x5a88c8, 0x3e6cb0,
        0x2e5c9f, 0x3e6cb0, 0x5a88c8, 0x3e6cb0,
    ]
    static let staticNight: [UInt32] = [
        0x0b1130, 0x10183a, 0x152045, 0x1b2851, 0x22315c, 0x2c3c68,
        0xe8ecff, 0xf3efd9, 0x22305e,
        0x56628f, 0x3a4573, 0x2a345d,
        0xc3cdec, 0x9aa7d2, 0x7482b4,
        0x2c3260, 0x262b55, 0x1d2547, 0x19203f,
        0x1f2436, 0x161b2c, 0x111526,
        0x2e3246, 0x171b2b, 0xffc66a, 0xffe3a4,
        0x1d2b52, 0x16234a, 0x111c3e, 0x0f1834, 0xa8763e,
        0x1c1a28, 0x2c2a3c, 0x4a4a64, 0x5e6080,
        0x22223a, 0x2e2f4a, 0x1e2030, 0x181a28, 0x141220,
        0x1e1226, 0x2e1a30, 0x3c2236,
        0x16234a, 0x16234a, 0x1f3060, 0x2c4276, 0x1f3060, 0x16234a,
        0x111c3e, 0x111c3e, 0x1a2a56, 0x2f4a80, 0x253a6c, 0x1a2a56,
        0x5a6ea0, 0xc8d2ee, 0xf2f0e0, 0x8a9aca,
    ]

    /// Two keyframes, as in the prototype: day for every lit phase, night for night and blue hour.
    public static let book = PaletteBook(keyframes: [
        PaletteKey(.day): PixelPalette(hex: staticDay),
        PaletteKey(.night): PixelPalette(hex: staticNight),
        PaletteKey(.blue): PixelPalette(hex: staticNight),
    ])
    /// 8 s loop: 24/6, 36/6, 32/4 whole turns.
    public static let cycles = [
        ColorCycle(start: 43, length: 6, stepsPerSecond: 3.0),
        ColorCycle(start: 49, length: 6, stepsPerSecond: 4.5),
        ColorCycle(start: 55, length: 4, stepsPerSecond: 4.0),
    ]

    public var width: Int { Self.W }
    public var height: Int { Self.H }
    public let mountain: Mountain
    public var book: PaletteBook { Self.book }
    public var cycles: [ColorCycle] { Self.cycles }

    let cone: [Int]
    let hills: [Int]
    let sx: Int, sy: Int
    let moonx = 252
    let base: [UInt8]
    let lamps: [Int]

    public init(mountain m: Mountain) {
        mountain = m
        let W = Self.W
        func ridge(_ r: [Double]) -> [Double] {
            (0..<W).map { nx in
                let fx = (Double(nx * 4 + 2) + 88.6) / 0.911
                let j = fx / 4.0
                let j0 = max(0, min(r.count - 2, Int(j)))
                let f = j - Double(j0)
                return (r[j0] * (1 - f) + r[j0 + 1] * f) * 0.911 / 4.0
            }
        }
        let pk = min(max(0, m.peakLayer), m.layers.count - 1)
        cone = ridge(m.layers[pk].ridge).map { pyRound($0) }
        hills = ridge(m.layers[min(3, m.layers.count - 1)].ridge).map { pyRound($0) }
        var best = 0
        for x in 1..<W where (cone[x], abs(x - 158)) < (cone[best], abs(best - 158)) { best = x }
        sx = best
        sy = cone[best]
        var p = Painter(cone: cone, hills: hills, sx: sx, sy: sy)
        p.paintStatic()
        base = p.buf
        lamps = p.lamps
    }

    /// Night geometry (lamp reflections, moon glitter, no kites) follows the palette keyframe that dominates.
    public func isNight(hour: Double) -> Bool {
        let s = SkyState(mountain: mountain, hour: hour)
        let ph = s.blend < 0.5 ? s.from : s.to
        return ph == .night || ph == .blue
    }

    public func palette(at time: PixelTime) -> PixelPalette {
        var p = book.palette(for: SkyState(mountain: mountain, hour: time.hour))
        for c in cycles { c.apply(to: &p, at: time.seconds) }
        return p
    }

    public func draw(into canvas: inout PixelCanvas, at time: PixelTime) {
        var p = Movers(buf: base, base: base, cone: cone, sx: sx, sy: sy, moonx: moonx, lamps: lamps)
        p.frame(t: time.seconds, night: isNight(hour: time.hour))
        if canvas.width == Self.W && canvas.height == Self.H {
            canvas.pixels = p.buf
        } else {
            for y in 0..<min(canvas.height, Self.H) {
                for x in 0..<min(canvas.width, Self.W) { canvas[x, y] = p.buf[y * Self.W + x] }
            }
        }
    }
}

// MARK: - Python arithmetic

/// Python's `round()` (half to even) to Int.
@inline(__always) func pyRound(_ v: Double) -> Int { Int(v.rounded(.toNearestOrEven)) }
/// Python's `//` on ints.
@inline(__always) func pyDiv(_ a: Int, _ b: Int) -> Int { Int((Double(a) / Double(b)).rounded(.down)) }
/// Python's `%` on ints.
@inline(__always) func pyMod(_ a: Int, _ b: Int) -> Int { ((a % b) + b) % b }
/// Python's `%` on floats.
@inline(__always) func pyFMod(_ a: Double, _ b: Double) -> Double {
    var r = fmod(a, b)
    if r != 0 && ((r < 0) != (b < 0)) { r += b }
    return r
}

/// The prototype's deterministic hash -> [0, 1).
@inline(__always) func craftHash(_ a: Int...) -> Double {
    var h: UInt32 = 2166136261
    for v in a {
        h ^= UInt32(truncatingIfNeeded: v)
        h = h &* 16777619
        h ^= h >> 13
    }
    return Double(h % 10007) / 10007.0
}

private typealias Ix = CraftFujiScene.Ix
private let W = CraftFujiScene.W, H = CraftFujiScene.H
private let SHORE = CraftFujiScene.shore, BANK = CraftFujiScene.bank
private let LOOP = CraftFujiScene.loopSeconds

private func isHillLike(_ i: UInt8) -> Bool {
    i == Ix.hillLit || i == Ix.hill || i == Ix.hillDark || i == Ix.roof || i == Ix.fo || i == Ix.foDark
}
private func isWaterLike(_ i: UInt8) -> Bool { i == Ix.watFar || i == Ix.wat || i == Ix.watDeep || i == Ix.refl }

private struct Buffer {
    var buf: [UInt8]
    @inline(__always) mutating func put(_ x: Int, _ y: Int, _ i: UInt8) {
        if x >= 0 && x < W && y >= 0 && y < H { buf[y * W + x] = i }
    }
    @inline(__always) func get(_ x: Int, _ y: Int) -> UInt8 { buf[y * W + x] }
}

// MARK: - static layers

private struct Painter {
    var b = Buffer(buf: [UInt8](repeating: 0, count: W * H))
    let cone: [Int], hills: [Int], sx: Int, sy: Int
    var lamps: [Int] = []
    var snowline: [Int: Int] = [:]
    var buf: [UInt8] { b.buf }

    init(cone: [Int], hills: [Int], sx: Int, sy: Int) {
        self.cone = cone; self.hills = hills; self.sx = sx; self.sy = sy
    }

    func skyIndex(_ x: Int, _ y: Int) -> UInt8 {
        let seams = [20, 42, 66, 92, 120]
        var bnd = seams.filter { y >= $0 }.count
        if bnd < 5 {
            let d = seams[bnd] - y
            if d == 1 && pyMod(x + y, 2) == 0 { bnd += 1 }
            else if d == 2 && (pyMod(x, 4) == 0 && pyMod(y, 2) == 0 || pyMod(x, 4) == 2 && pyMod(y, 2) == 1) { bnd += 1 }
        }
        return UInt8(bnd)
    }

    mutating func paintStatic() {
        for y in 0..<H { for x in 0..<W { b.put(x, y, skyIndex(x, y)) } }
        for i in 0..<70 {
            let x = Int(craftHash(i, 1) * Double(W)), y = Int(craftHash(i, 2) * 17)
            if b.get(x, y) == Ix.sky[0] { b.put(x, y, Ix.star) }
        }
        let mx = 252, my = 10
        for y in (my - 6)..<(my + 7) {
            for x in (mx - 6)..<(mx + 7) {
                let d = hypot(Double(x - mx), Double(y - my))
                if d <= 3.2 { b.put(x, y, Ix.moon) }
                else if d <= 5.6 && pyMod(x + y, 2) == 0 { b.put(x, y, Ix.moonring) }
            }
        }
        paintCone()
        cumulus(100, 95, 34, 11, 5)
        cumulus(82, 98, 18, 7, 9)
        paintHillsTown()
        for y in (SHORE + 1)..<BANK { for x in 0..<W { b.put(x, y, lakeBase(y, x)) } }
        paintBank()
    }

    mutating func paintCone() {
        let snowBase = 85
        let tongues = [sx - 46, sx - 31, sx - 12, sx + 9, sx + 27, sx + 44, sx + 63]
        for x in 0..<W {
            let top = cone[x]
            var tl = 101 + pyRound(1.2 * sin(Double(x) * 0.31) + craftHash(pyDiv(x, 4), 7) * 1.5)
            for tx in tongues where abs(x - tx) <= 1 { tl -= 3 - abs(x - tx) }
            if top <= SHORE {
                for y in top...SHORE {
                    let rel = Double(x - sx) - Double(y - sy) * 0.35
                    b.put(x, y, y < tl ? (rel > 0 ? Ix.scShade : Ix.sc) : Ix.fo)
                }
            }
        }
        for x in 0..<W {
            let edge = 117 + pyRound(1.5 * sin(Double(x) * 0.13) + craftHash(pyDiv(x, 5), 8) * 2)
            let y0 = max(edge, cone[x])
            if y0 < SHORE { for y in y0..<SHORE { b.put(x, y, Ix.foDark) } }
        }
        let fingers = [(sx - 19, 11), (sx - 3, 14), (sx + 18, 9)]
        let teeth = [(sx - 30, 3), (sx + 8, 3), (sx + 30, 3)]
        let shapes = fingers.map { ($0, 1.6) } + teeth.map { ($0, 0.9) }
        for x in 0..<W {
            let top = cone[x]
            if top >= snowBase + 3 { continue }
            var edge = snowBase + pyRound(1.0 * sin(Double(x) * 0.21) + 0.8 * sin(Double(x) * 0.57 + 1.0)
                                          + craftHash(pyDiv(x, 5), 11) * 1.2)
            for ((fx, ln), wide) in shapes {
                for dy in 0..<ln {
                    let yy = snowBase + 1 + dy
                    let cx = Double(fx) + Double((fx - sx) * (yy - snowBase)) / Double(snowBase - sy)
                    let width = wide * (1.0 - Double(dy) / Double(ln)) + 0.45
                    if abs(Double(x) - cx) <= width { edge = max(edge, yy) }
                }
            }
            snowline[x] = edge
            if top <= edge {
                for y in top...edge {
                    let rel = Double(x - sx) - Double(y - sy) * 0.30
                    let n: UInt8
                    if rel < -1 { n = Ix.snLit }
                    else if rel < 7 { n = Ix.snMid }
                    else { n = y - top > 1 ? Ix.snShade : Ix.snMid }
                    b.put(x, y, n)
                }
            }
        }
        for (gx, g0, ln, name) in [(sx - 9, sy + 7, 12, Ix.snMid), (sx + 11, sy + 5, 14, Ix.snShade)] {
            for dy in 0..<ln {
                let y = g0 + dy
                let x = pyRound(Double(gx) + Double((gx - sx) * dy) / 18.0)
                guard x >= 0 && x < W else { continue }
                if cone[x] + 1 < y && y < (snowline[x] ?? -1) { b.put(x, y, name) }
            }
        }
    }

    mutating func cumulus(_ cx: Int, _ cy: Int, _ w: Int, _ h: Int, _ seed: Int) {
        var bumps: [(Double, Double)] = []
        let n = max(3, w / 7)
        for i in 0..<n {
            let bx = Double(cx) - Double(w) / 2 + (Double(i) + 0.5) * Double(w) / Double(n) + (craftHash(seed, i) - 0.5) * 4
            let br = Double(h) * (0.55 + 0.45 * sin(Double.pi * (Double(i) + 0.5) / Double(n))) * (0.8 + 0.3 * craftHash(seed, i, 3))
            bumps.append((bx, br))
        }
        let bottom = cy + h / 2
        let xa = Int(Double(cx) - Double(w) / 2 - 4), xb = Int(Double(cx) + Double(w) / 2 + 5)
        for y in (cy - h)...bottom {
            for x in xa..<xb {
                var inside = false
                var topD = 99.0
                for (bx, br) in bumps {
                    let d = hypot((Double(x) - bx) * 0.8, Double(y) - (Double(bottom) - br * 0.35))
                    if d <= br * 0.85 { inside = true; topD = min(topD, br * 0.85 - d) }
                }
                if !inside { continue }
                let n: UInt8
                if y == bottom {
                    if topD < 2.0 { continue }
                    n = Ix.clShade
                } else if y == bottom - 1 {
                    n = topD < 1.2 ? Ix.clShade : Ix.clBody
                } else if topD < 1.6 && Double(y) < Double(bottom) - Double(h) * 0.4 {
                    n = Ix.clLit
                } else {
                    n = Ix.clBody
                }
                b.put(x, y, n)
            }
        }
    }

    mutating func paintHillsTown() {
        for x in 0..<W {
            let clump = pyDiv(x, 5)
            let bump = (craftHash(clump, 21) > 0.45 ? 1 : 0) + (craftHash(clump, 22) > 0.8 ? 1 : 0)
            var top = hills[x] - bump
            let k = 16 - Double(abs(x - 214)) * 0.6
            if k > 0 { top = min(top, Int(Double(SHORE - 8) - k * 0.5)) }
            if top < SHORE {
                for y in top..<SHORE { b.put(x, y, y == top && craftHash(x, 23) > 0.3 ? Ix.hillLit : Ix.hill) }
            }
        }
        let clusters: [(Int, Int, Double)] = [(4, 46, 1.0), (48, 116, 0.9), (122, 162, 0.5), (172, 198, 0.35), (228, 264, 0.4), (280, 308, 0.3)]
        let hotels = [(12, 5, 6), (24, 6, 8), (40, 4, 7), (54, 5, 10), (66, 6, 6), (76, 8, 7), (99, 4, 6), (141, 6, 5), (244, 6, 5)]
        for (hx, w, h) in hotels {
            for xx in hx..<(hx + w) {
                b.put(xx, SHORE - 1 - h, Ix.roof)
                for yy in (SHORE - h)..<SHORE {
                    var n = Ix.wall
                    if pyMod(yy - (SHORE - h), 2) == 1 && 0 < xx - hx && xx - hx < w - 1 && yy < SHORE - 2 {
                        n = craftHash(xx, yy, 37) > 0.35 ? Ix.win : Ix.roof
                    }
                    b.put(xx, yy, n)
                }
            }
        }
        for (x0, x1, dens) in clusters {
            var x = x0
            while x < x1 {
                if craftHash(x, 31) < dens {
                    let w = 2 + Int(craftHash(x, 32) * 2)
                    let yb = SHORE - 1
                    let xe = min(x + w, x1)
                    if x < xe {
                        for xx in x..<xe {
                            b.put(xx, yb - 2, Ix.roof)
                            b.put(xx, yb - 1, Ix.wall)
                            b.put(xx, yb, xx != x + w - 1 ? Ix.wall : Ix.roof)
                        }
                    }
                    if craftHash(x, 34) > 0.45 { b.put(x, yb - 1, Ix.win) }
                    x += w + 1 + Int(craftHash(x, 35) * 4)
                } else {
                    x += 2
                }
            }
            for xx in stride(from: x0, to: x1, by: 5) {
                let lx = xx + Int(craftHash(xx, 36) * 3)
                b.put(lx, SHORE - 1, Ix.lamp)
                lamps.append(lx)
            }
        }
        var x = 0
        while x < W {
            if craftHash(x, 39) > 0.35 {
                let w = 3 + Int(craftHash(x, 40) * 4)
                let h = 2 + Int(craftHash(x, 41) * 3)
                for xx in 0..<w {
                    let hh = pyRound(Double(h) * sin(Double.pi * (Double(xx) + 0.5) / Double(w))) + 1
                    for yy in (SHORE - hh)..<SHORE {
                        var n = Ix.hillDark
                        if yy == SHORE - hh && xx < w / 2 + 1 && craftHash(x, xx, 44) > 0.4 { n = Ix.hillLit }
                        b.put(x + xx, yy, n)
                    }
                }
                x += w - 1
            } else {
                x += 3 + Int(craftHash(x, 42) * 6)
            }
        }
        for x in 0..<W { b.put(x, SHORE, Ix.watFar) }
    }

    func lakeBase(_ y: Int, _ x: Int) -> UInt8 {
        if y < SHORE + 5 || (y == SHORE + 5 && pyMod(x + y, 2) == 0) { return Ix.watFar }
        if y < SHORE + 15 || (y == SHORE + 15 && pyMod(x + y, 2) == 0) { return Ix.wat }
        return Ix.watDeep
    }

    mutating func paintBank() {
        for x in 0..<W {
            let lip = BANK + (craftHash(pyDiv(x, 5), 41) > 0.5 ? 1 : 0)
            b.put(x, lip, Ix.earth)
            b.put(x, lip + 1, craftHash(x, 45) > 0.5 ? Ix.earth : Ix.lawnDk)
            if lip + 2 < H { for y in (lip + 2)..<H { b.put(x, y, craftHash(pyDiv(x, 2), y, 46) > 0.12 ? Ix.lawn : Ix.lawnDk) } }
            let py = 189 + pyRound(2.0 * sin(Double(x) / 55.0 + 0.6))
            b.put(x, py - 1, Ix.lawnDk)
            for y in py..<(py + 3) { b.put(x, y, Ix.path) }
            if py + 3 < H { for y in (py + 3)..<H { b.put(x, y, Ix.lawnDk) } }
        }
        for (row, y0) in [(0, 199), (1, 206)] {
            var x = -6 + row * 6
            while x < W {
                let w = 8 + Int(craftHash(x, row, 42) * 13)
                let hmax = 3 + row + Int(craftHash(x, row, 47) * 4)
                let yb = y0 + Int(craftHash(x, row, 49) * 3) - 1
                for xx in x..<(x + w) {
                    let f = (Double(xx - x) + 0.5) / Double(w)
                    var hgt = pyRound(Double(hmax) * pow(sin(Double.pi * f), 0.6))
                    if hgt > 1 && craftHash(pyDiv(xx, 2), row, 50) > 0.72 { hgt += 1 }
                    let ye = min(H, yb + 2)
                    if yb - hgt < ye {
                        for yy in (yb - hgt)..<ye {
                            let dtop = yy - (yb - hgt)
                            let n: UInt8
                            if dtop == 0 && f < 0.7 { n = Ix.lavHi }
                            else if dtop == 1 && f < 0.4 { n = Ix.lavHi }
                            else if f > 0.78 && dtop > 1 { n = f > 0.9 ? Ix.lawnDk : Ix.lav }
                            else { n = Ix.lav }
                            b.put(xx, yy, n)
                        }
                    }
                }
                x += w - 2
            }
        }
    }
}

// MARK: - movers

private struct Movers {
    var b: Buffer
    let base: [UInt8], cone: [Int], sx: Int, sy: Int, moonx: Int, lamps: [Int]
    var buf: [UInt8] { b.buf }

    init(buf: [UInt8], base: [UInt8], cone: [Int], sx: Int, sy: Int, moonx: Int, lamps: [Int]) {
        b = Buffer(buf: buf); self.base = base; self.cone = cone; self.sx = sx; self.sy = sy; self.moonx = moonx; self.lamps = lamps
    }

    mutating func frame(t: Double, night: Bool) {
        mackerel(t); streak(t); plume(t); reflection(t, night); ripples(t, night); boat(t); reeds(t); maple(t)
        if !night { birds(t) }
    }

    mutating func mackerel(_ t: Double) {
        let d = pyMod(Int(floor(t * 1.0)), 8)
        var y = 6, r = 0
        while y < 46 {
            let rowphase = Int(craftHash(r, 51) * 8)
            let scale = 0.45 + craftHash(r, 52) * 0.9
            for x in 0..<124 {
                let m1 = 1.0 - pow((Double(x) - 34) / 40.0, 2) - pow((Double(y) - 20) / 13.0, 2)
                let m2 = 1.0 - pow((Double(x) - 80) / 36.0, 2) - pow((Double(y) - 32) / 10.0, 2)
                let m = max(m1, m2 * 0.85)
                if m <= 0.08 { continue }
                let p = pyMod(x + d + rowphase, 8)
                let ln = 1 + Int(m * 5.5 * scale)
                if p >= min(ln, 6) { continue }
                let inner = 0 < p && p < ln - 1
                if m < 0.28 || ln < 3 { b.put(x, y, Ix.sky[5]); continue }
                b.put(x, y, inner ? Ix.clLit : Ix.sky[5])
                if ln >= 4 && inner && m > 0.5 { b.put(x, y + 1, Ix.clBody) }
            }
            y += 3 + Int(craftHash(r, 53) * 3)
            r += 1
        }
    }

    mutating func plume(_ t: Double) {
        let n = 110
        for k in 0..<n {
            let t0 = Double(k) * LOOP / Double(n) + craftHash(k, 111) * 0.15
            let age = pyFMod(t - t0, LOOP)
            let life = 2.6 + craftHash(k, 112) * 1.4
            if age >= life { continue }
            let x = Int(floor(Double(sx) + 3 - craftHash(k, 113) * 5 - age * (4.0 + craftHash(k, 114) * 1.5)))
            let y = Int(floor(Double(sy) - 1 - craftHash(k, 115) * 1.8 - age * (0.25 + craftHash(k, 116) * 0.5)))
            let n2 = age < life * 0.35 ? Ix.snLit : (age < life * 0.7 ? Ix.clBody : Ix.sky[5])
            for dx in (age < life * 0.7 ? [0, 1] : [0]) {
                if 0 <= x + dx && x + dx < W && 0 <= y && y < H && b.get(x + dx, y) <= 5 { b.put(x + dx, y, n2) }
            }
        }
    }

    mutating func streak(_ t: Double) {
        let d = pyMod(Int(floor(t * 2.0)), 16)
        for (y, x0, x1, ph) in [(84, 214, 318, 0), (86, 236, 300, 7), (79, 268, 312, 3)] {
            for x in x0..<x1 {
                let v = b.get(x, y)
                if !(v == Ix.sky[3] || v == Ix.sky[4] || v == Ix.sky[2]) { continue }
                let p = pyMod(x - d + ph, 16)
                let edge = min(x - x0, x1 - x)
                if p < min(12, 3 + edge / 3) { b.put(x, y, p > 1 ? Ix.clBody : Ix.clLit) }
            }
        }
    }

    mutating func reflection(_ t: Double, _ night: Bool) {
        for y in (SHORE + 1)..<(SHORE + 8) {
            let src = SHORE - (y - SHORE)
            let off = pyRound(sin(2 * Double.pi * (t / 4.0 + Double(y) * 0.37)))
            for x in 0..<W {
                let s = base[src * W + min(W - 1, max(0, x + off))]
                if isHillLike(s) {
                    if pyMod(y - SHORE, 3) != 0 || craftHash(pyDiv(x + off, 6), y, 61) > 0.45 { b.put(x, y, Ix.refl) }
                } else if (s == Ix.wall || s == Ix.win) && y < SHORE + 6 {
                    b.put(x, y, Ix.watFar)
                }
            }
        }
        if !night { return }
        for lx in lamps {
            if craftHash(lx, 64) < 0.45 { continue }
            let ln = 4 + Int(craftHash(lx, 65) * 9)
            for y in (SHORE + 2)..<(SHORE + 2 + ln) where craftHash(lx, y, 63) > 0.3 {
                let off = sin(2 * Double.pi * (t / 4.0 + Double(y) * 0.37)) > 0.7 ? 1 : 0
                b.put(lx + off, y, Ix.lampref)
            }
        }
    }

    mutating func ripples(_ t: Double, _ night: Bool) {
        for y in (SHORE + 2)..<BANK {
            let depth = Double(y - SHORE) / Double(BANK - SHORE)
            let rng = depth < 0.45 ? Ix.r1 : Ix.r2
            let gap = 20 + Int(depth * 26)
            let dash = 4 + Int(depth * 9)
            var x = Int(craftHash(y, 71) * Double(gap))
            while x < W {
                let ln = max(2, dash + Int((craftHash(x, y, 72) - 0.5) * 4))
                let ph = Int(craftHash(x, y, 73) * Double(rng.count))
                for i in 0..<ln {
                    let xx = x + i
                    if 0 <= xx && xx < W && isWaterLike(b.get(xx, y)) { b.put(xx, y, rng[(i + ph) % rng.count]) }
                }
                x += ln + gap + Int(craftHash(x, y, 74) * Double(gap))
            }
        }
        if !night { return }
        let mx = moonx
        for y in (SHORE + 2)..<BANK {
            let half = 1 + (y - SHORE) / 5
            for x in (mx - half)...(mx + half) where craftHash(x, y, 75) > 0.5 && pyMod(y + pyDiv(x, 3), 2) == 0 {
                b.put(x, y, Ix.r3[pyMod(x + Int(craftHash(y, 76) * 4), 4)])
            }
        }
    }

    mutating func boat(_ t: Double) {
        let bob = pyFMod(t, 4.0) >= 2.0 ? 1 : 0
        let x0 = 118, y0 = 166 + bob
        let hull = [(0, 0), (1, 0), (2, 0), (3, 0), (4, 0), (5, 0), (1, 1), (2, 1), (3, 1), (4, 1)]
        for (dx, dy) in hull { b.put(x0 + dx, y0 + dy, dy == 0 ? Ix.boat : Ix.roof) }
        b.put(x0 + 2, y0 - 1, Ix.bird)
        b.put(x0 + 2, y0 - 2, Ix.reedDark)
        for dx in 0..<6 where dx % 2 == bob { b.put(x0 + dx, y0 + 2, Ix.refl) }
    }

    mutating func reeds(_ t: Double) {
        var x = 0, k = 0
        while x < W {
            if 294 <= x && x <= 304 { x += 4; continue }
            var h = 5 + Int(craftHash(k, 81) * 9)
            if craftHash(k, 86) < 0.22 {
                x += 4 + Int(craftHash(k, 87) * 8)
                k += 1
                continue
            }
            if 120 < x && x < 200 { h = max(4, h - 4) }
            let base = BANK + 1
            let period = [2.0, 4.0, 8.0 / 3.0][k % 3]
            let phase = craftHash(k, 82) + Double(x) / 90.0
            let pose = [0, 1, 0, -1][pyMod(Int(floor((t / period + phase) * 4)), 4)]
            let blades = 3 + Int(craftHash(k, 83) * 3)
            for bl in 0..<blades {
                let bx = x + bl - blades / 2
                let bh = h - Int(craftHash(k, bl, 84) * 3)
                let lean = Double(bl - blades / 2) * 0.45
                for i in 0..<max(0, bh) {
                    let yy = base - i
                    let frac = Double(i) / Double(bh)
                    var off = pyRound(lean * frac * 3)
                    if frac > 0.66 { off += pose }
                    else if frac > 0.4 && h > 10 { off += (pose > 0 && i % 2 != 0) ? pose : 0 }
                    let n = i < 2 ? Ix.reedDark : (frac < 0.7 ? Ix.reed : Ix.plume)
                    b.put(bx + off, yy, n)
                }
                if bh > 7 && bl % 2 == 0 {
                    let tx = bx + pyRound(lean * 3) + pose
                    b.put(tx, base - bh, Ix.plumeHi)
                    b.put(tx + pose, base - bh - 1, pose == 0 ? Ix.plumeHi : Ix.plume)
                }
            }
            x += blades + 1 + Int(craftHash(k, 85) * 3)
            k += 1
        }
    }

    mutating func line(_ a: (Int, Int), _ c: (Int, Int), _ n: UInt8, _ w: Int = 1) {
        let (x0, y0) = a, (x1, y1) = c
        let steps = max(abs(x1 - x0), abs(y1 - y0), 1)
        for i in 0...steps {
            let x = pyRound(Double(x0) + Double((x1 - x0) * i) / Double(steps))
            let y = pyRound(Double(y0) + Double((y1 - y0) * i) / Double(steps))
            for k in 0..<w { b.put(x + k, y, n) }
        }
    }

    mutating func maple(_ t: Double) {
        line((300, 188), (296, 160), Ix.earth, 3)
        line((297, 160), (292, 148), Ix.earth, 2)
        for (a, c) in [((297, 160), (272, 150)), ((298, 158), (318, 146)), ((293, 150), (282, 136)),
                       ((295, 150), (306, 134)), ((280, 152), (262, 150))] {
            line(a, c, Ix.earth)
        }
        let cx = 291.0, cy = 143.0, rx = 34.0, ry = 17.0
        let clocks = [(2.0, 0.1), (4.0, 0.6), (8.0 / 3.0, 0.3)]
        for i in 0..<70 {
            let a = craftHash(i, 101) * 2 * Double.pi
            let rr = sqrt(craftHash(i, 102))
            let bx = pyRound(cx + cos(a) * rx * rr)
            let by = pyRound(cy + sin(a) * ry * rr * (sin(a) > 0 ? 0.7 : 1.0))
            if by > 158 { continue }
            let r = 2 + Int(craftHash(i, 103) * 3)
            let (per, ph) = clocks[i % 3]
            let pose = [0, 1, 0, 0][pyMod(Int(floor((t / per + ph + craftHash(i, 104) * 0.25) * 4)), 4)]
            for yy in -r...r {
                for xx in (-r - 1)...(r + 1) {
                    let e = pow(Double(xx) / (Double(r) + 1.0), 2) + pow(Double(yy) / (Double(r) * 0.7 + 0.3), 2)
                    if e > 1.0 || (e > 0.6 && craftHash(bx + xx, by + yy, 92) > 0.65) { continue }
                    let x = bx + xx + pose, y = by + yy
                    let up = (Double(by) - cy) / ry + Double(yy) / Double(r + 1) * 0.6
                    let n: UInt8
                    if up < -0.55 { n = craftHash(x, y, 93) > 0.25 ? Ix.maHi : Ix.ma }
                    else if up > 0.45 { n = Ix.maDark }
                    else { n = craftHash(x, y, 94) > 0.18 ? Ix.ma : Ix.maHi }
                    b.put(x, y, n)
                }
            }
        }
    }

    mutating func birds(_ t: Double) {
        let glide = [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0), (0, 1)]
        let level = [(-2, 0), (-1, 0), (0, 0), (1, 0), (2, 0)]
        let up = [(-2, -1), (-1, -1), (0, 0), (1, -1), (2, -1)]
        let down = [(-2, 1), (-1, 0), (0, 0), (1, 0), (2, 1)]
        for (cx, cy, rx, ry, ph, flap0) in [(206.0, 44.0, 16.0, 5.0, 0.0, 1.0), (236.0, 60.0, 11.0, 4.0, 0.45, 5.0)] {
            let a = 2 * Double.pi * (t / LOOP + ph)
            let x = Int(floor(cx + rx * cos(a)))
            let y = Int(floor(cy + ry * sin(a)))
            let ft = pyFMod(t - flap0, LOOP)
            let shape: [(Int, Int)]
            if 0 <= ft && ft < 1.5 {
                shape = [up, level, down, level][Int(ft * 8) % 4]
            } else {
                shape = glide
            }
            for (dx, dy) in shape { b.put(x + dx, y + dy, Ix.bird) }
        }
    }
}
