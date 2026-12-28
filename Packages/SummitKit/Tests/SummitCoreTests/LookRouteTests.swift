import Foundation
import Testing
@testable import SummitCore

// A picture look's own route: progress walks the whole route by its real t (visible and hidden stretches),
// the hiker is solid in view, outlined under nearer ground, hidden off the picture.

@Suite("Looks: route pacing")
struct LookRouteTests {
    /// A route from the frame foot (t 0) to the summit (t 1) in 1280 x 820 image px, straight up.
    static let route: [LookRoute.Point] = (0...10).map { i in
        let t = Double(i) / 10
        return LookRoute.Point(x: 640, y: 800 - 600 * t, t: t)
    }
    /// Only the top 30% of the route shows (y < 380), as on Half Dome / Denali Terrain.
    static func topOnly(_ x: Double, _ y: Double) -> Bool { y < 380 }

    @Test func progressWalksTheWholeRouteByRealT() {
        for p in [0.0, 0.1, 0.4, 0.55, 0.9, 1.0] {
            let r = LookRoute.pace(p, points: Self.route, shows: Self.topOnly)
            #expect(abs(r.t - p) < 1e-12)
        }
    }

    @Test func hikerAtFortyPercentIsNotAtTheSummitWhenOnlyTheTopShows() {
        let r = LookRoute.pace(0.4, points: Self.route, shows: Self.topOnly)
        let c = LookRoute.point(at: r.t, points: Self.route)
        #expect(abs(c.y - 560) < 1e-9)          // 40% of the way up, not near y 200
        #expect(r.hiker == .outlined)            // covered by nearer ground inside the picture
    }

    @Test func hikerIsSolidOnTheVisibleStretch() {
        let r = LookRoute.pace(0.9, points: Self.route, shows: Self.topOnly)
        #expect(r.hiker == .solid)
    }

    @Test func hikerOffThePictureIsHidden() {
        let pts = [LookRoute.Point(x: -200, y: 900, t: 0), LookRoute.Point(x: 640, y: 200, t: 1)]
        let r = LookRoute.pace(0.05, points: pts, shows: { x, y in x >= 0 && y < 820 })
        #expect(r.hiker == .hidden)
    }

    @Test func progressIsClampedToTheRoutesOwnTRange() {
        let pts = [LookRoute.Point(x: 100, y: 700, t: 0.2), LookRoute.Point(x: 640, y: 200, t: 0.9)]
        #expect(LookRoute.routeT(0.05, points: pts) == 0.2)
        #expect(LookRoute.routeT(0.95, points: pts) == 0.9)
        #expect(LookRoute.routeT(0.5, points: pts) == 0.5)
    }

    // Item: projected routes without a trail export left stubs (Aconcagua, Diamond Head GA).

    @Test func stubsShorterThanTheMinimumAreDropped() {
        let stub: [(x: Double, y: Double)] = [(0, 0), (20, 0), (20, 15)]          // 35 px
        let route: [(x: Double, y: Double)] = [(100, 500), (130, 460), (160, 420)] // 100 px
        #expect(abs(LookRoute.length(stub) - 35) < 1e-9)
        let kept = LookRoute.longRuns([stub, route])
        #expect(kept.count == 1)
        #expect(kept.first?.first?.x == 100)
        #expect(LookRoute.longRuns([stub]).isEmpty)                                // no route rather than a stub
        #expect(LookRoute.length([(5, 5)]) == 0)
    }

    // Item: "40 % climbed" read with no walker and no walked line on a hidden stretch.

    @Test func hiddenHikerIsMarkedWhereLastSeen() {
        // Bottom 30% shows (y > 620), middle hidden, top shows: at 0.5 the walker passed the lower stretch.
        let shows: (Double, Double) -> Bool = { _, y in y > 620 || y < 300 }
        let m = LookRoute.lastSeen(t: 0.5, points: Self.route, shows: shows)
        #expect(m != nil)
        #expect(m?.passed == true)
        #expect(abs((m?.y ?? 0) - 622) < 3)      // the last visible point below the hidden middle
        #expect((m?.t ?? 1) <= 0.5)
    }

    @Test func hiddenHikerBeforeTheRouteShowsWaitsWhereItWillAppear() {
        // Only the top 30% shows: at 0.4 nothing has been passed in view, so the marker waits at y < 380.
        let m = LookRoute.lastSeen(t: 0.4, points: Self.route, shows: Self.topOnly)
        #expect(m?.passed == false)
        #expect(abs((m?.y ?? 0) - 380) < 3)
        #expect((m?.t ?? 0) > 0.4)
    }

    @Test func markerWaitsAheadOnlyInAheadMode() {
        #expect(LookRoute.marksLastSeen(passed: true, mode: .lastSeen))
        #expect(!LookRoute.marksLastSeen(passed: false, mode: .lastSeen))   // falls back to the Colour Block ring
        #expect(LookRoute.marksLastSeen(passed: false, mode: .ahead))
        #expect(!LookRoute.marksLastSeen(passed: true, mode: .ring))
    }

    @Test func routeThatNeverShowsHasNoMarker() {
        #expect(LookRoute.lastSeen(t: 0.4, points: Self.route, shows: { _, _ in false }) == nil)
    }

    @Test func lastSeenOnAShownPointIsThatPoint() {
        let m = LookRoute.lastSeen(t: 0.9, points: Self.route, shows: Self.topOnly)
        let c = LookRoute.point(at: 0.9, points: Self.route)
        #expect(m?.passed == true)
        #expect(abs((m?.y ?? 0) - c.y) < 2.5)
    }
}
