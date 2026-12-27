import CoreGraphics
import Foundation
@testable import SummitScene
import Testing

@Suite("Trail shaping")
struct TrailShapingTests {
    static func ridge(_ role: RidgeRole, _ index: Int, y: (Double) -> Double) -> RidgeLayer {
        RidgeLayer(index: index, role: role, points: stride(from: 0.0, through: 1600, by: 20).map { CGPoint(x: $0, y: y($0)) },
                   distanceTone: 0, material: nil, rocky: false, faces: [], facets: [], snow: [], bands: [])
    }
    static func line(_ from: CGPoint, _ to: CGPoint, n: Int, visible: (Int) -> Bool) -> [TrailModel.Point] {
        (0...n).map { k in
            let f = Double(k) / Double(n)
            return TrailModel.Point(point: CGPoint(x: Double(from.x) + Double(to.x - from.x) * f, y: Double(from.y) + Double(to.y - from.y) * f),
                                    visible: visible(k), t: f)
        }
    }

    @Test func runEndsMoveToTheRidgeLine() {
        // a near ridge at y = 500; the path climbs from y 600 (in front of it, hidden by the data too early) to 300
        let ridges = [Self.ridge(.hero, 0) { _ in 200 }, Self.ridge(.near, 1) { _ in 500 }]
        // path runs left to right at falling y: visible on the hero above the near ridge, then the data hides it at
        // y 460 although the near ridge's line is at y 500
        let pts = Self.line(CGPoint(x: 100, y: 300), CGPoint(x: 500, y: 700), n: 40) { $0 < 17 }
        let out = TrailShaping.shape(pts, ridges: ridges)
        let lastSeen = out.lastIndex { $0.visible }!
        #expect(abs(Double(out[lastSeen].point.y) - 500) < 1)
        #expect(out.count == pts.count + 1)
        let ordered = zip(out, out.dropFirst()).allSatisfy { $0.t <= $1.t }
        #expect(ordered)
    }

    @Test func specksAreDroppedAndUnexplainedGapsClosed() {
        let ridges = [Self.ridge(.hero, 0) { _ in 100 }]
        // one 2-unit visible speck amid hidden points, and a short hidden gap on an open face
        var pts = Self.line(CGPoint(x: 100, y: 400), CGPoint(x: 500, y: 400), n: 200) { _ in true }
        for k in 20...40 where k != 30 { pts[k].visible = false }       // speck at 30 (2 units long, no ridge explains it either)
        for k in 100...110 { pts[k].visible = false }                   // 24-unit gap, nothing drawn hides it
        let out = TrailShaping.shape(pts, ridges: ridges)
        let filled = out[100...110].allSatisfy { $0.visible }
        #expect(filled)
        let view = CGRect(x: 0, y: 0, width: 1600, height: 900)
        let trail = TrailModel(points: out, progress: 0.4, hiker: nil, hikerVisible: false, camps: [], summit: .zero, reached: false)
        #expect(TrailShaping.stats(trail, ridges: ridges, view: view).specks == 0)
    }

    @Test func noPeakShowsADashSpeck() throws {
        let b = SceneBuilder(assets: Repo.assets)
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            let s = b.build(mountain: m, progress: 0.4, hour: 12, size: CGSize(width: 1280, height: 820), focusX: 0.5)
            let st = TrailShaping.stats(s.trail, ridges: s.ridges, view: s.viewport)
            #expect(st.specks == 0, "\(e.id)")
            #expect(st.strayHidden == 0, "\(e.id)")
        }
    }
}
