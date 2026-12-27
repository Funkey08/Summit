import Foundation
import SummitCore
@testable import SummitPixelTheme
import Testing

/// The layer format's `trail` item (docs/pixel-layers.md): the route and hiker drawn from progress, on the pixel
/// set's Rainier (assets/pixel/rainier-set), and the app's folder lookup (`<id>-set` before `<id>`).
@Suite struct PixelTrailTests {
    static let root = PixelRepo.root.appendingPathComponent("assets/pixel")
    static let dir = root.appendingPathComponent("rainier-set")
    static let scene = try! PixelLayerScene(directory: dir, mountain: nil)

    /// Frame 0 of the default (noon) keyframe at a progress.
    static func frame(_ progress: Double?) -> [UInt8] {
        var c = PixelCanvas(width: 320, height: 205)
        scene.draw(into: &c, at: PixelTime(hour: 12, seconds: 0, progress: progress))
        return c.pixels
    }

    static var trail: PixelLayerScene.Trail {
        for item in scene.sets["noon"]!.stack { if case let .trail(t) = item { return t } }
        fatalError("rainier-set/noon has no trail item")
    }

    @Test func lookupPrefersTheSetExport() {
        #expect(PixelLayerScene.directory(forPeak: "fuji", in: Self.root)?.lastPathComponent == "fuji-set")
        #expect(PixelLayerScene.directory(forPeak: "rainier", in: Self.root)?.lastPathComponent == "rainier-set")
        #expect(PixelLayerScene.directory(forPeak: "table-mountain", in: Self.root)?.lastPathComponent == "table-mountain-set")
        #expect(PixelLayerScene.directory(forPeak: "no-such-peak", in: Self.root) == nil)
    }

    @Test func rasterJoinsPointsWithWholePixelLines() {
        let px = PixelLayerScene.Trail.raster([(x: 0, y: 0, p: 0), (x: 3, y: 1, p: 1), (x: 3, y: 1, p: 1), (x: 3, y: -1, p: 1)])
        #expect(px.map { [$0.x, $0.y] } == [[0, 0], [1, 0], [2, 1], [3, 1], [3, 0], [3, -1]])
        #expect(abs(px[1].progress - 1.0 / 3) < 1e-12)
    }

    /// Without a progress the trail item draws nothing: the frame equals the exported art (Python stills).
    @Test func noProgressNoTrail() {
        let t = Self.trail
        let a = Self.frame(nil)
        let b = Self.frame(0.6)
        let changed = a.indices.filter { a[$0] != b[$0] }.count
        #expect(changed > 0)
        let walkedInArt = a.filter { $0 == t.walked }.count
        #expect(b.filter { $0 == t.walked }.count > walkedInArt)
    }

    /// More progress, more walked pixels; the hiker moves up the mountain (to the summit at 1).
    @Test func walkedGrowsWithProgress() {
        let t = Self.trail
        var counts: [Int] = []
        for p in [0.35, 0.5, 0.7, 0.9, 1.0] {
            let f = Self.frame(p)
            counts.append(f.filter { $0 == t.walked }.count)
        }
        let rising = zip(counts, counts.dropFirst()).allSatisfy { $0 < $1 }
        #expect(rising, "walked pixels \(counts)")
        // at 1.0 the hiker stands on the route's last visible pixel (the crater rim)
        let end = t.path.last!
        let f = Self.frame(1.0)
        let hk = t.hiker!
        let feet = f[end.y * 320 + end.x]
        #expect(feet == hk.sheet[hk.anchorY * hk.sheetWidth + hk.anchorX] || feet == t.walked)
    }

    /// The trail never draws where its mask hides it (behind the near forest).
    @Test func maskHidesTheForestStretch() {
        let t = Self.trail
        let mask = t.mask!
        let a = Self.frame(nil), b = Self.frame(0.3)
        let hiker = t.hiker!
        let hiddenChanged = a.indices.filter { a[$0] != b[$0] && mask[$0] == 255 }
        // only hiker pixels may stand in front of hidden ground (its body rises above its feet)
        #expect(hiddenChanged.count <= hiker.frameWidth * hiker.frameHeight)
    }
}
