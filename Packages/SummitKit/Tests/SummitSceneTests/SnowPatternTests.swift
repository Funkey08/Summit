import CoreGraphics
import Foundation
import SummitCore
@testable import SummitScene
import Testing

// `snow.pattern` (docs/scene-composition.md, "Patterned snow"): the cap breaks into gully fingers
// between rock ribs, with one soft diagonal shade split; peaks without it keep the calm cap.
@Suite("Patterned snow")
struct SnowPatternTests {
    func hero(_ id: String, season: Season = .summer, _ edit: @escaping (inout [String: Any]) -> Void = { _ in }) throws -> RidgeLayer {
        let m = try Repo.library.mountainWithLandscape(id: id)
        let b = try Comp.builder(id, edit)
        return try #require(b.build(mountain: m, progress: 0.4, hour: 12, season: season).ridges.first { $0.role == .hero })
    }

    @Test func patternBreaksTheCapIntoFingersWithASlantedShade() throws {
        let plain = try hero("cotopaxi") { o in Comp.mountain(&o) { m in
            var s = m["snow"] as? [String: Any] ?? [:]; s["pattern"] = nil; m["snow"] = s } }
        let pat = try hero("cotopaxi") { o in Comp.mountain(&o) { m in
            var s = m["snow"] as? [String: Any] ?? [:]; s["pattern"] = "radial"; s["fingers"] = 12; m["snow"] = s } }
        #expect(plain.snowShade == nil, "no pattern: the faces shade the snow as before")
        #expect(pat.snow.count >= 12, "the cap plus one shape per finger")
        let side = try #require(pat.snowShade?.first)
        // the split leaves the summit and leans outward: its lowest point is well off the summit's x
        let xs = side.filter { abs(Double($0.x)) < 1700 && $0.y > 400 }.map { Double($0.x) }
        let m = try Repo.library.mountainWithLandscape(id: "cotopaxi")
        #expect(xs.allSatisfy { abs($0 - m.summit.x) > 40 }, "a diagonal split, not a vertical seam")
    }

    @Test func fingersArePointedNotDrips() {
        // a simple cone: summit at column 200
        let ridge = (0..<401).map { 300 + abs(Double($0) - 200) * 1.2 }
        let shapes = MountainShapes.snowGullies(ridge, summitY: 300, base: 800, fraction: 0.3, seed: 41,
                                                fingers: 8, fingerLength: 1, ribs: 0.4, spread: 1)
        let fingers = shapes.suffix(8)
        #expect(fingers.count == 8)
        for f in fingers {
            // polygon: left side root..tip (0...5), right side back to the root (6...10); the sides
            // close in to a point, so the last fifth is far narrower than the root: no rounded blob
            #expect(f.count == 11)
            func d(_ a: CGPoint, _ b: CGPoint) -> Double { hypot(Double(a.x - b.x), Double(a.y - b.y)) }
            #expect(d(f[4], f[6]) < 0.35 * d(f[0], f[10]), "finger tips are pointed")
        }
        // radial: fingers left of the summit lean left, right of it lean right
        for f in fingers {
            let root = f[0], tip = f[5]
            if root.x < 780 { #expect(tip.x <= root.x + 1) } else if root.x > 820 { #expect(tip.x >= root.x - 1) }
        }
    }

    @Test func spanKeepsTheIceOnOneSide() {
        let ridge = (0..<401).map { 300 + abs(Double($0) - 200) * 0.6 }
        let shapes = MountainShapes.snowGullies(ridge, summitY: 300, base: 800, fraction: 0.2, seed: 41,
                                                fingers: 4, ribs: 0.9, span: 500...820)
        let xs = shapes.flatMap { $0 }.map { Double($0.x) }
        #expect((xs.min() ?? 0) > 420 && (xs.max() ?? 2000) < 900, "snow stays near its span")
    }
}
