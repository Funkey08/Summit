@testable import SummitPixelTheme
import Testing

/// numpy.random.default_rng(seed).random() vectors (printed by prototypes/pixel/b-dir-board/np_pcg_ref.py,
/// checked there against numpy), needed by the board port.
@Suite struct NumpyRandomTests {
    @Test func matchesNumpyDefaultRng() {
        var a = NumpyRandom(seed: 41)
        #expect(a.random() == 0.9541511029620046)
        #expect(a.random() == 0.7679320906355993)
        #expect(a.random() == 0.12597074678820208)
        var b = NumpyRandom(seed: 1000)
        #expect(b.random() == 0.5213857379750627)
        #expect(b.random() == 0.6038418470063296)
        #expect(b.random() == 0.47094179732225394)
    }
}
