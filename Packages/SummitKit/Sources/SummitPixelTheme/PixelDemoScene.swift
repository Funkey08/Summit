import CoreGraphics
import Foundation
import SummitCore
import SummitScene

/// A minimal demonstration scene that proves the engine on real data: a peak's ridge layers projected onto
/// the native grid, stepped sky bands with ordered-dither seams, a snow cap, a lake with a whole-pixel
/// reflection and colour-cycled shimmer, swaying grass tufts, drifting clouds and circling birds.
///
/// It is NOT an art direction: the Track B directions replace it by conforming to ``PixelScene``.
public struct PixelDemoScene: PixelScene {
    /// Index layout by role (sky first, ground last, cycling block, accents last).
    public enum Ix {
        public static let sky: [UInt8] = [0, 1, 2, 3, 4, 5]   // top -> horizon
        public static let disc: UInt8 = 6, ring: UInt8 = 7
        public static let star0: UInt8 = 8, star1: UInt8 = 9
        public static let cloudLit: UInt8 = 10, cloud: UInt8 = 11, cloudBase: UInt8 = 12
        public static let far0: UInt8 = 13, far1: UInt8 = 14
        public static let heroLit: UInt8 = 15, heroHalf: UInt8 = 16, heroShade: UInt8 = 17, heroDeep: UInt8 = 18
        public static let snow: UInt8 = 19, snowShade: UInt8 = 20, snowDeep: UInt8 = 21
        public static let nearLit: UInt8 = 22, near: UInt8 = 23, nearDark: UInt8 = 24
        public static let grassLit: UInt8 = 25, grass: UInt8 = 26, grassDark: UInt8 = 27
        public static let water: UInt8 = 28, waterDark: UInt8 = 29, waterLight: UInt8 = 30
        public static let cycle: [UInt8] = [31, 32, 33, 34]
        public static let reflFar: UInt8 = 35, reflHero: UInt8 = 36, reflSnow: UInt8 = 37
        public static let bird: UInt8 = 38, accent: UInt8 = 39
        public static let count = 40
    }

    public let width: Int
    public let height: Int
    public let mountain: Mountain
    public let season: Season?
    /// When set, movers close a loop of this many seconds (clouds use a there-and-back drift).
    public let loopSeconds: Double?
    public let book: PaletteBook
    public let cycles: [ColorCycle]

    /// Static layers per hour band: the sky disc and lit side depend on the hour, so the cache is keyed by
    /// the canvas itself being rebuilt per `draw` hour (cheap at 320x205).
    let waterRow: Int
    let horizonRow: Int
    let ridges: [[Double?]]          // per layer, per column: top row (art px)
    let snowLower: [Double?]         // per column: snow cap lower edge (art px), hero layer only
    let summitX: Int

    public init(mountain m: Mountain, season: Season? = nil, width: Int = 320, height: Int = 205, loopSeconds: Double? = nil) {
        self.width = width
        self.height = height
        mountain = m
        self.season = season
        self.loopSeconds = loopSeconds
        book = Self.fujiBook
        cycles = [ColorCycle(start: Int(Ix.cycle[0]), length: 4, stepsPerSecond: 2),
                  ColorCycle(start: Int(Ix.star0), length: 2, stepsPerSecond: 0.5)]
        let vp = SceneBuilder.viewport(for: CGSize(width: width, height: height),
                                       summit: CGPoint(x: m.summit.x, y: m.summit.y), focusX: 0.5)
        let k = Double(width) / Double(vp.width)                      // art px per frame unit
        func row(_ fy: Double) -> Double { (fy - Double(vp.minY)) * k }
        func ridgeAt(_ layer: Mountain.Layer, _ fx: Double) -> Double? {
            let r = layer.ridge
            guard !r.isEmpty else { return nil }
            let u = max(0, min(Double(r.count - 1), fx / 4))
            let i = Int(u), f = u - Double(i)
            return r[i] + (r[min(r.count - 1, i + 1)] - r[i]) * f
        }
        var rs: [[Double?]] = []
        for layer in m.layers {
            rs.append((0..<width).map { x in ridgeAt(layer, Double(vp.minX) + (Double(x) + 0.5) / k).map(row) })
        }
        ridges = rs
        waterRow = Int(row(m.water?.y ?? Double(vp.maxY) + 10).rounded())
        horizonRow = Int(row(m.projection.horizonY).rounded())
        summitX = Int(((m.summit.x - Double(vp.minX)) * k).rounded())
        // Snow: the data's own snow line when present, else a cap over the top 24 % of the hero's height
        // above the horizon, notched in 1-2 px steps with three short gullies (no dripping paint).
        let peak = min(max(0, m.peakLayer), max(0, rs.count - 1))
        let top = row(m.summit.y)
        let base = top + (Double(horizonRow) - top) * 0.24
        var lower: [Double?] = []
        for x in 0..<width {
            guard !rs.isEmpty, let t = rs[peak][x], t < base else { lower.append(nil); continue }
            if let s = m.snow, x < s.lower.count, s.lower[x] != nil {
                lower.append(s.lower[x].map(row)); continue
            }
            var notch = Double(Int(PixelMotion.hash01(x / 3 + 17) * 3)) - 1      // -1...1 px in 3-px steps
            let g = (x - summitX)
            if [-9, 4, 13].contains(g) || [-8, 5].contains(g) { notch += g == 4 || g == 5 ? 7 : 5 }   // gullies
            lower.append(max(t + 1, base + notch))
        }
        snowLower = lower
    }

    /// The light comes from the left when the sun stands left of the view direction.
    func lightFromLeft(_ sky: SkyState) -> Bool {
        var rel = sky.sunAzimuth - mountain.projection.azimuth
        rel = (rel + 540).truncatingRemainder(dividingBy: 360) - 180
        return rel < 0
    }

    public func palette(at time: PixelTime) -> PixelPalette {
        var p = book.palette(for: SkyState(mountain: mountain, hour: time.hour), season: season)
        for c in cycles { c.apply(to: &p, at: time.seconds) }
        return p
    }

    public func draw(into c: inout PixelCanvas, at time: PixelTime) {
        let sky = SkyState(mountain: mountain, hour: time.hour)
        let t = time.seconds
        let night = sky.sunElevation < -4
        let fromLeft = lightFromLeft(sky)

        // 1. Sky: flat bands with 3-row ordered-dither seams between neighbouring steps.
        let skyBottom = min(height, max(8, horizonRow))
        let bandH = Double(skyBottom) / Double(Ix.sky.count)
        for (i, ix) in Ix.sky.enumerated() {
            c.fillRows(Int(Double(i) * bandH), Int(Double(i + 1) * bandH), ix)
        }
        c.fillRows(skyBottom, height, Ix.sky.last!)
        for i in 1..<Ix.sky.count {
            let y = Int(Double(i) * bandH)
            c.ditherBand(y0: y - 2, y1: y + 2, from: Ix.sky[i - 1], to: Ix.sky[i])
        }

        // 2. Stars (night) or nothing; the two star indices cycle so they twinkle without moving.
        if night {
            for s in 0..<70 {
                let x = Int(PixelMotion.hash01(s * 7 + 1) * Double(width))
                let y = Int(PixelMotion.hash01(s * 13 + 5) * Double(skyBottom) * 0.62)
                c.set(x, y, s % 3 == 0 ? Ix.star1 : Ix.star0)
            }
        }

        // 3. Sun or moon: a flat disc with one flat ring (no glow).
        let disc = discPosition(sky)
        if let d = disc {
            let r = night ? 4 : 5
            for dy in -(r + 2)...(r + 2) {
                for dx in -(r + 2)...(r + 2) {
                    let q = dx * dx + dy * dy
                    if q <= r * r { c.set(d.x + dx, d.y + dy, Ix.disc) } else if q <= (r + 1) * (r + 1) + 1 { c.set(d.x + dx, d.y + dy, Ix.ring) }
                }
            }
        }

        // 4. Back cloud (behind the ridges).
        drawCloud(&c, x: cloudX(t, x0: 30, speed: 0.5, seed: 1, loopDistance: 3), y: Int(Double(skyBottom) * 0.30), w: 34, seed: 3)

        // 5. Ridge layers far -> near. The peak layer gets lit and shaded faces split at the summit,
        //    a 1 px rim on the lit crest, a few fall-line clefts, and its snow cap.
        let peak = min(max(0, mountain.peakLayer), max(0, ridges.count - 1))
        for (li, top) in ridges.enumerated() {
            if li < peak {
                c.fillColumns(top: top, bottom: height, li == 0 ? Ix.far0 : Ix.far1)
            } else if li == peak {
                drawHero(&c, top: top, fromLeft: fromLeft)
            } else {
                c.fillColumns(top: top, bottom: height, Ix.near)
                // lit crest and a darker toe toward the shore
                for x in 0..<width { if let y = top[x] { c.set(x, Int(y.rounded()), Ix.nearLit) } }
            }
        }

        // 6. Front cloud band (lower, faster).
        drawCloud(&c, x: cloudX(t, x0: 200, speed: 1.2, seed: 2, loopDistance: 6), y: Int(Double(skyBottom) * 0.48), w: 46, seed: 9)

        // 7. Lake: reflection of everything above the waterline, re-indexed to the water's ramp,
        //    row offsets on a slow wave, broken by water lines that open up toward the viewer.
        if waterRow < height - 2 {
            drawLake(&c, t: t, disc: disc)
        }

        // 8. Foreground bank with grass tufts (deciduous shore, no conifers), then birds.
        drawForeground(&c, t: t)
        for b in 0..<(night ? 0 : 3) {
            let p = PixelMotion.circle(t: t, period: loopSeconds ?? 8, cx: Double(summitX) - 70 + Double(b * 9),
                                       cy: Double(skyBottom) * 0.42 + Double(b * 4), rx: 16 + Double(b * 5), ry: 5, seed: b * 31)
            drawBird(&c, x: p.x, y: p.y, frame: PixelMotion.flapFrame(t: t, period: b == 1 ? 1.0 : 0.5, seed: b))
        }
    }

    func cloudX(_ t: Double, x0: Double, speed: Double, seed: Int, loopDistance: Int) -> Int {
        if let L = loopSeconds { return Int(x0) + PixelMotion.loopDrift(t: t, period: L, distance: loopDistance, seed: seed) }
        return PixelMotion.drift(t: t, x0: x0, speed: speed, width: width, margin: 60)
    }

    func discPosition(_ sky: SkyState) -> (x: Int, y: Int)? {
        if sky.sunElevation < -4 { return (Int(Double(width) * 0.18), Int(Double(horizonRow) * 0.16)) } // moon
        var rel = sky.sunAzimuth - mountain.projection.azimuth
        rel = (rel + 540).truncatingRemainder(dividingBy: 360) - 180
        let fx = 800 + rel * mountain.projection.pxPerDegX
        let fy = mountain.projection.horizonY - sky.sunElevation * mountain.projection.pxPerDegY
        let vp = SceneBuilder.viewport(for: CGSize(width: width, height: height),
                                       summit: CGPoint(x: mountain.summit.x, y: mountain.summit.y), focusX: 0.5)
        let k = Double(width) / Double(vp.width)
        let x = Int(((fx - Double(vp.minX)) * k).rounded()), y = Int(((fy - Double(vp.minY)) * k).rounded())
        return (x >= 6 && x < width - 6 && y >= 6 && y < horizonRow - 4) ? (x, y) : nil
    }

    func drawHero(_ c: inout PixelCanvas, top: [Double?], fromLeft: Bool) {
        for x in 0..<width {
            guard let tt = top[x] else { continue }
            let y0 = max(0, Int(tt.rounded()))
            guard y0 < height else { continue }
            let leftFace = x < summitX
            let lit = leftFace == fromLeft
            let face = lit ? Ix.heroLit : Ix.heroShade
            for y in y0..<height { c[x, y] = face }
            // half-tone band where the face turns (a few columns either side of the summit axis)
            if abs(x - summitX) <= 2 && !lit { for y in y0..<height { c[x, y] = Ix.heroHalf } }
            if lit, y0 < height { c[x, y0] = Ix.heroHalf }   // rim the lit crest with the next step
            // clefts: 1 px fall-line lines of the deep step, a few per face, varying length
            if x % 13 == 3 {
                let len = 3 + Int(PixelMotion.hash01(x) * 6)
                let start = y0 + 3 + Int(PixelMotion.hash01(x + 99) * 6)
                for y in start..<max(start, min(height, start + len)) { c[x, y] = Ix.heroDeep }
            }
            // snow cap
            if let lo = snowLower[x] {
                let y1 = min(height, Int(lo.rounded()))
                for y in y0..<max(y0, y1) { c[x, y] = lit ? Ix.snow : Ix.snowShade }
                if !lit, abs(x - summitX) <= 1 { for y in y0..<max(y0, y1) { c[x, y] = Ix.snowDeep } }
            }
        }
    }

    func drawCloud(_ c: inout PixelCanvas, x: Int, y: Int, w: Int, seed: Int) {
        // a flat-bottomed cumulus from three stacked lobes; lit top, body, shaded base (hard edges)
        let lobes = [(0.30, 0.45, 5), (0.58, 0.40, 7), (0.80, 0.30, 4)]
        for (i, l) in lobes.enumerated() {
            let cx = x + Int(Double(w) * l.0) + Int(PixelMotion.hash01(seed + i) * 3)
            let rx = Int(Double(w) * l.1 * 0.5), ry = l.2
            for dy in -ry...0 {
                let half = Int(Double(rx) * sqrt(max(0, 1 - Double(dy * dy) / Double(ry * ry))))
                c.fillSpan(y: y + dy, x0: cx - half, x1: cx + half + 1, dy <= -ry + 1 ? Ix.cloudLit : Ix.cloud)
            }
        }
        c.fillSpan(y: y + 1, x0: x + 3, x1: x + w - 2, Ix.cloudBase)
    }

    func drawLake(_ c: inout PixelCanvas, t: Double, disc: (x: Int, y: Int)?) {
        let src = c
        let map: [UInt8: UInt8] = {
            var m: [UInt8: UInt8] = [:]
            for s in Ix.sky { m[s] = Ix.water }
            m[Ix.disc] = Ix.waterLight; m[Ix.ring] = Ix.water
            m[Ix.star0] = Ix.water; m[Ix.star1] = Ix.water
            for i in [Ix.cloudLit, Ix.cloud, Ix.cloudBase] { m[i] = Ix.reflFar }
            for i in [Ix.far0, Ix.far1] { m[i] = Ix.reflFar }
            for i in [Ix.heroLit, Ix.heroHalf, Ix.heroShade, Ix.heroDeep] { m[i] = Ix.reflHero }
            for i in [Ix.snow, Ix.snowShade, Ix.snowDeep] { m[i] = Ix.reflSnow }
            for i in [Ix.nearLit, Ix.near, Ix.nearDark] { m[i] = Ix.waterDark }
            m[Ix.bird] = Ix.waterDark
            return m
        }()
        for y in waterRow..<height {
            let d = y - waterRow
            let sy = waterRow - 1 - d
            let off = PixelMotion.ripple(t: t, row: d, period: loopSeconds.map { $0 / 2 } ?? 4)
            for x in 0..<width {
                let v = sy >= 0 ? src[max(0, min(width - 1, x + off)), sy] : Ix.sky[0]
                c[x, y] = map[v] ?? Ix.water
            }
            // water lines, further apart toward the viewer
            let gap = 4 + d / 6
            if d > 0, d % gap == 0 {
                for x in 0..<width where (x / 7 + d) % 4 == 0 { c[x, y] = Ix.water }
            }
            // shimmer dashes in the cycling block, sparse
            if d > 1, d % 4 == 2 {
                for x in stride(from: (d * 11) % 29, to: width, by: 29) {
                    let ci = Ix.cycle[(x / 29 + d / 4) % 4]
                    c.fillSpan(y: y, x0: x, x1: x + 2 + (x / 29) % 3, ci)
                }
            }
        }
        c.fillSpan(y: waterRow, x0: 0, x1: width, Ix.waterLight)   // light line at the far shore
        // glitter path under the sun or moon: short dashes in the cycling entries
        if let dsc = disc {
            for y in (waterRow + 2)..<height where (y - waterRow) % 2 == 0 {
                let spread = 2 + (y - waterRow) / 4
                let jitter = Int(PixelMotion.hash01(y) * Double(spread)) - spread / 2
                let x = dsc.x + jitter
                c.fillSpan(y: y, x0: x - 1, x1: x + 2 + (y % 3), Ix.cycle[(y / 2) % 4])
            }
        }
    }

    func drawForeground(_ c: inout PixelCanvas, t: Double) {
        // a low grassy bank in the near corners, flat tones, lit top edge
        let bank: [(x: Double, y: Double)] = [(-1, Double(height) - 14), (40, Double(height) - 11), (78, Double(height) - 5),
                                              (96, Double(height) + 1), (-1, Double(height) + 1)]
        c.fillPolygon(bank, Ix.grassDark)
        let bankR: [(x: Double, y: Double)] = [(Double(width) + 1, Double(height) - 10), (Double(width) - 50, Double(height) - 7),
                                               (Double(width) - 80, Double(height) + 1), (Double(width) + 1, Double(height) + 1)]
        c.fillPolygon(bankR, Ix.grassDark)
        for x in 0..<width {
            for y in min(height, max(0, waterRow))..<height where c[x, y] == Ix.grassDark {
                if y == 0 || c[x, y - 1] != Ix.grassDark { c[x, y] = Ix.grass }
                break
            }
        }
        // tufts: 3-5 blades, the tip sways 1 px through 4 poses; period divides the loop
        let period = (loopSeconds ?? 4) / 2
        var seed = 0
        for x in stride(from: 2, to: width, by: 5) {
            guard let surface = (min(height, max(0, waterRow))..<height).first(where: { c[x, $0] == Ix.grass }) else { continue }
            seed += 1
            let h = 4 + Int(PixelMotion.hash01(seed * 3) * 4)
            let sway = PixelMotion.sway(t: t, period: period, seed: seed)
            for b in -1...1 {
                let bx = x + b * 2
                for k in 0..<(h - abs(b)) {
                    let lean = k >= (h - abs(b)) - 2 ? sway : 0
                    c.set(bx + lean, surface - k, k == h - abs(b) - 1 ? Ix.grassLit : (b == 0 ? Ix.grass : Ix.grassDark))
                }
            }
        }
    }

    static let birdFrames: [[String]] = [
        ["#...#", ".#.#.", "..#.."],   // wings up
        [".....", "##.##", "..#.."],   // level
        [".....", "..#..", "#...#"],   // down (wingtips below the body)
    ]

    func drawBird(_ c: inout PixelCanvas, x: Int, y: Int, frame: Int) {
        let s = PixelSprite(rows: Self.birdFrames[max(0, min(2, frame))], key: ["#": Ix.bird])
        c.blit(s, x: x - 2, y: y - 1)
    }
}

// MARK: - Fuji demo palettes (40 entries, same layout in every keyframe)

extension PixelDemoScene {
    static func pal(_ h: [UInt32]) -> PixelPalette {
        precondition(h.count == Ix.count, "demo keyframes need \(Ix.count) entries, got \(h.count)")
        return PixelPalette(hex: h)
    }

    // sky x6, disc, ring, star x2, cloud x3, far x2, hero x4, snow x3, near x3, grass x3, water x3, cycle x4, refl x3, bird, accent
    static let day = pal([0x5d8fc9, 0x6c9dd0, 0x7eaad6, 0x91b8dc, 0xa6c6e0, 0xbdd5e3, 0xfff6d8, 0xe8eed8, 0x5d8fc9, 0x5d8fc9,
                          0xfbfaf4, 0xe3e6ea, 0xb9c3d3, 0x9fb4c9, 0x8aa1bb, 0x8c7f9a, 0x75698a, 0x5d5677, 0x463f5f,
                          0xfbfdff, 0xc9d6ea, 0xa3b2d3, 0x6f9a5a, 0x557f4d, 0x3d6043, 0xa3b856, 0x7b9a45, 0x55753a,
                          0x6f97bf, 0x557ca6, 0xc8dcea, 0x6f97bf, 0x86abd0, 0xc8dcea, 0x6f97bf, 0x87a6c6, 0x5e6f93, 0xb2c6de,
                          0x2f3448, 0xff6b3d])
    static let golden = pal([0x6f8fc0, 0x8ea3c6, 0xb4b2bf, 0xd7bba8, 0xecc596, 0xf5d39a, 0xfff1c2, 0xf8dca6, 0x6f8fc0, 0x6f8fc0,
                             0xfff0d6, 0xf0cfae, 0xc5a3a3, 0xc3aeb4, 0xa998a8, 0xb47f6e, 0x8f6a6e, 0x6a5470, 0x4b3d5b,
                             0xfff4e0, 0xe9c9b8, 0xb9a1b4, 0x8c9a4f, 0x687c45, 0x46593b, 0xc8b759, 0x98923f, 0x677233,
                             0x7d93b8, 0x62789f, 0xf3d9a8, 0x7d93b8, 0xa7a9b9, 0xf6deb0, 0x7d93b8, 0x9b9fb8, 0x7a6c86, 0xd9c6c2,
                             0x3a2f3a, 0xff6b3d])
    static let dusk = pal([0x3d4878, 0x5a5a8a, 0x82689a, 0xb47a99, 0xe09592, 0xf2b38c, 0xffd9a0, 0xf0a68a, 0x3d4878, 0x3d4878,
                           0xf4b6a0, 0xc98e9c, 0x8e6f8e, 0x9a7f9f, 0x84708f, 0x8a5e72, 0x6e4f69, 0x57425e, 0x3f3350,
                           0xf7d6d2, 0xc9a9c0, 0x9c87a8, 0x5a5f56, 0x474d4b, 0x363c40, 0x7c7a4e, 0x5f6245, 0x45493b,
                           0x6d6890, 0x57557c, 0xe8b3a0, 0x6d6890, 0x8f7d99, 0xf0c0a2, 0x6d6890, 0x8a7896, 0x5e4f6d, 0xb8a0b4,
                           0x2a2433, 0xff6b3d])
    static let blue = pal([0x1d2a52, 0x243463, 0x2e3f72, 0x3b4c80, 0x4b5b8c, 0x5e6b96, 0xe9ecf4, 0x47578a, 0xc8d0ea, 0x6c7aa6,
                           0x5d6a94, 0x4a577f, 0x3a466c, 0x4f5d88, 0x45527b, 0x3d4770, 0x353e64, 0x2e3658, 0x252c4a,
                           0xc3cde6, 0x96a3c6, 0x7380a8, 0x2e3a4a, 0x263140, 0x1f2835, 0x3c4c48, 0x31403e, 0x263333,
                           0x2b3863, 0x233057, 0x5f6e9e, 0x2b3863, 0x3a4a78, 0x8492bf, 0x2b3863, 0x3c4a76, 0x2c3659, 0x7d89b0,
                           0x151a2b, 0xffb347])
    static let night = pal([0x121a33, 0x17203d, 0x1c2747, 0x222e50, 0x2a3759, 0x334062, 0xf2efd9, 0x3a4768, 0xe9ecf5, 0x8e9bc0,
                            0x4a5577, 0x3a4566, 0x2c3654, 0x3b4668, 0x343e5e, 0x2f3857, 0x2a3250, 0x252c47, 0x1e243c,
                            0xd8dfee, 0xa7b3cf, 0x7f8cad, 0x252e3f, 0x1f2737, 0x19202e, 0x33433f, 0x2a3836, 0x212c2c,
                            0x1f2a48, 0x182240, 0x4a5a82, 0x1f2a48, 0x2c3a5e, 0x8a97bf, 0x1f2a48, 0x2b3656, 0x222b47, 0x6b7799,
                            0x10131f, 0xffb347])

    /// Keyframes by sun state; seasons would add `PaletteKey(.day, .autumn)` etc. (foliage/ground ramps only).
    public static let fujiBook = PaletteBook(keyframes: [
        PaletteKey(.day): day, PaletteKey(.goldenAM): golden, PaletteKey(.goldenPM): golden,
        PaletteKey(.dawn): dusk, PaletteKey(.dusk): dusk, PaletteKey(.blue): blue, PaletteKey(.night): night,
    ])
}

/// Renders any ``PixelScene`` frame to an integer-scaled image, with its checks.
public enum PixelRenderer {
    public struct Frame {
        public var canvas: PixelCanvas
        public var palette: PixelPalette
        public var image: CGImage?
        public var stats: PixelFrameStats?
    }

    /// One frame at `scale` (4 for 1280 x 820 from 320 x 205); `measure` runs the palette and block checks.
    public static func render(_ scene: some PixelScene, at time: PixelTime, scale: Int, crop: (width: Int, height: Int)? = nil,
                              measure: Bool = false) -> Frame {
        var canvas = PixelCanvas(width: scene.width, height: scene.height)
        scene.draw(into: &canvas, at: time)
        let pal = scene.palette(at: time)
        let out = canvas.rgba(palette: pal, scale: scale, crop: crop)
        let stats = measure ? PixelFrameStats.measure(canvas: canvas, palette: pal, rgba: out.data, width: out.width,
                                                      height: out.height, scale: scale) : nil
        return Frame(canvas: canvas, palette: pal, image: canvas.image(palette: pal, scale: scale, crop: crop), stats: stats)
    }
}
