import Foundation

/// Seeded randomness and 1-D noise for procedural scenery: a bit-exact port of
/// `extension/lib/noise.js`, so a seed gives the same mountain and the same name
/// in the Safari extension and in the app.
public enum Noise {
    /// Deterministic 32-bit FNV-1a hash of a string, over its UTF-16 code units
    /// (as JavaScript's `charCodeAt`).
    public static func hashString(_ s: String) -> UInt32 {
        var h: UInt32 = 2_166_136_261
        for unit in s.utf16 {
            h ^= UInt32(unit)
            h = h &* 16_777_619
        }
        return h
    }

    /// Fractal sum of value noise, roughly in [-1, 1]. `octaves` 0 means 5, as in JS.
    public static func fbm(_ noise: ValueNoise, _ x: Double, octaves: Int = 5, gain: Double = 0.5, lacunarity: Double = 2) -> Double {
        let count = octaves == 0 ? 5 : octaves
        var amp = 1.0
        var freq = 1.0
        var sum = 0.0
        var norm = 0.0
        var o = 0
        while o < count {
            sum += amp * noise(x * freq + Double(o) * 17.31)
            norm += amp
            amp *= gain
            freq *= lacunarity
            o += 1
        }
        return sum / norm
    }

    /// Ridged noise in [0, 1]: sharp crests, like eroded mountain skylines.
    /// `octaves` 0 means 5, as in JS.
    public static func ridged(_ noise: ValueNoise, _ x: Double, octaves: Int = 5) -> Double {
        let count = octaves == 0 ? 5 : octaves
        var amp = 1.0
        var freq = 1.0
        var sum = 0.0
        var norm = 0.0
        var o = 0
        while o < count {
            sum += amp * (1 - Swift.abs(noise(x * freq + Double(o) * 31.7)))
            norm += amp
            amp *= 0.5
            freq *= 2
            o += 1
        }
        return sum / norm
    }
}

/// mulberry32, the seeded PRNG of `rng()` in noise.js. Returns doubles in [0, 1).
public struct SeededRandom: Sendable {
    private var state: UInt32

    /// Seeded from a number, which is converted as JavaScript's `seed >>> 0` (0 becomes 1).
    public init(seed: Double) {
        let s = JS.toUint32(seed)
        state = s == 0 ? 1 : s
    }

    /// Seeded from `Noise.hashString(seed)` (0 becomes 1).
    public init(seed: String) {
        let s = Noise.hashString(seed)
        state = s == 0 ? 1 : s
    }

    /// The next value in [0, 1).
    public mutating func next() -> Double {
        state = state &+ 0x6D2B_79F5
        let a = state
        var t = (a ^ (a >> 15)) &* (1 | a)
        t = (t &+ ((t ^ (t >> 7)) &* (61 | t))) ^ t
        return Double(t ^ (t >> 14)) / 4_294_967_296
    }

    /// `list[Math.floor(r() * list.length) % list.length]`.
    mutating func pick<T>(_ list: [T]) -> T {
        list[Int((next() * Double(list.count)).rounded(.down)) % list.count]
    }
}

/// Smooth, seeded 1-D value noise in [-1, 1] (`valueNoise()` in noise.js). The
/// table holds 32-bit floats, as the JS `Float32Array` does.
public struct ValueNoise: Sendable {
    private let table: [Float]

    /// Noise seeded from a number (`seed >>> 0`).
    public init(seed: Double) { self.init(random: SeededRandom(seed: seed)) }
    /// Noise seeded from a string hash.
    public init(seed: String) { self.init(random: SeededRandom(seed: seed)) }

    private init(random: SeededRandom) {
        var r = random
        var t = [Float](repeating: 0, count: 512)
        for i in 0..<512 { t[i] = Float(r.next() * 2 - 1) }
        table = t
    }

    /// The noise value at `x`.
    public func callAsFunction(_ x: Double) -> Double {
        let i = x.rounded(.down)
        let f = x - i
        let a = Double(table[Self.wrap(i)])
        let b = Double(table[Self.wrap(i + 1)])
        let u = f * f * (3 - 2 * f)
        return a + (b - a) * u
    }

    private static func wrap(_ i: Double) -> Int {
        Int((i.truncatingRemainder(dividingBy: 512) + 512).truncatingRemainder(dividingBy: 512))
    }
}
