import Foundation

/// `numpy.random.default_rng(seed)` (SeedSequence + PCG64 XSL-RR) and its `random()` doubles, bit for bit.
///
/// The board direction (prototypes/pixel/b-dir-board/fuji_lakeside.py) places its trees, houses, clouds,
/// grass and glitter from numpy's default generator, so a faithful port needs the same stream. The spec
/// is `prototypes/pixel/b-dir-board/np_pcg_ref.py` (pure Python, 0 mismatches against numpy). A bulk draw
/// `rng.random((H, W))` is H*W successive `random()` calls in row-major order.
public struct NumpyRandom {
    private var state: UInt128
    private let inc: UInt128
    private static let mult: UInt128 = (0x2360_ed05_1fc6_5da4 as UInt128) << 64 | 0x4385_df64_9fcc_f645

    public init(seed: UInt64) {
        // SeedSequence: hash the entropy words into a 4-word pool, then draw 8 words for PCG64.
        var ent: [UInt32] = []
        var s = seed
        repeat { ent.append(UInt32(truncatingIfNeeded: s)); s >>= 32 } while s != 0
        var hc: UInt32 = 0x43b0_d7e5
        func hashmix(_ v0: UInt32) -> UInt32 {
            var v = v0 ^ hc
            hc = hc &* 0x931e_8875
            v = v &* hc
            return v ^ (v >> 16)
        }
        func mix(_ x: UInt32, _ y: UInt32) -> UInt32 {
            let r = (0xca01_f9dd as UInt32) &* x &- (0x4973_f715 as UInt32) &* y
            return r ^ (r >> 16)
        }
        var pool = (0..<4).map { _ in UInt32(0) }
        for i in 0..<4 { pool[i] = hashmix(i < ent.count ? ent[i] : 0) }
        for src in 0..<4 {
            for dst in 0..<4 where src != dst { pool[dst] = mix(pool[dst], hashmix(pool[src])) }
        }
        if ent.count > 4 {
            for src in 4..<ent.count {
                for dst in 0..<4 { pool[dst] = mix(pool[dst], hashmix(ent[src])) }
            }
        }
        var hb: UInt32 = 0x8b51_f9dd
        var words: [UInt32] = []
        for i in 0..<8 {
            var v = pool[i % 4] ^ hb
            hb = hb &* 0x58f3_8ded
            v = v &* hb
            words.append(v ^ (v >> 16))
        }
        let v = (0..<4).map { UInt64(words[2 * $0]) | UInt64(words[2 * $0 + 1]) << 32 }
        let initstate = UInt128(v[0]) << 64 | UInt128(v[1])
        let initseq = UInt128(v[2]) << 64 | UInt128(v[3])
        inc = initseq << 1 | 1
        state = 0
        state = state &* Self.mult &+ inc
        state = state &+ initstate
        state = state &* Self.mult &+ inc
    }

    public mutating func next64() -> UInt64 {
        state = state &* Self.mult &+ inc
        let rot = UInt64(truncatingIfNeeded: state >> 122)
        let x = UInt64(truncatingIfNeeded: state >> 64) ^ UInt64(truncatingIfNeeded: state)
        return x >> rot | x << ((64 &- rot) & 63)
    }

    /// `Generator.random()`: a double in [0, 1) from the top 53 bits.
    public mutating func random() -> Double {
        Double(next64() >> 11) * (1.0 / 9_007_199_254_740_992.0)
    }
}
