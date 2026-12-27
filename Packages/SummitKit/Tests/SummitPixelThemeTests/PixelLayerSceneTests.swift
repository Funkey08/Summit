import Foundation
import SummitCore
@testable import SummitPixelTheme
import Testing

/// The layer format (docs/pixel-layers.md) loaded from assets/pixel/fuji, the board Fuji's export.
@Suite struct PixelLayerSceneTests {
    static let dir = PixelRepo.root.appendingPathComponent("assets/pixel/fuji")
    static let scene = try! PixelLayerScene(directory: dir, mountain: PixelRepo.fuji)
    static let board = BoardFujiScene(mountain: PixelRepo.fuji)

    @Test func loadsBothSets() {
        #expect(PixelLayerScene.exists(at: Self.dir))
        #expect(Set(Self.scene.sets.keys) == ["noon", "night"])
        #expect(Self.scene.sets["noon"]?.loopFrames == 96)
        #expect(Self.scene.keyframe(hour: 12).name == "noon")
        #expect(Self.scene.keyframe(hour: 21).name == "night")
    }

    /// The composed layers equal the coded board port (itself 0 pixels from the Python prototype).
    @Test(arguments: [12.0, 21.0])
    func matchesTheBoardPort(hour: Double) {
        for f in [0, 11, 37, 64, 95] {
            let t = PixelTime(hour: hour, seconds: Double(f) / 12)
            var a = PixelCanvas(width: 320, height: 205), b = PixelCanvas(width: 320, height: 205)
            Self.scene.draw(into: &a, at: t)
            Self.board.draw(into: &b, at: t)
            let pa = Self.scene.palette(at: t), pb = Self.board.palette(at: t)
            let same = a.pixels.indices.allSatisfy { pa.colors[Int(a.pixels[$0])] == pb.colors[Int(b.pixels[$0])] }
            #expect(same, "frame \(f) at \(hour) h")
        }
    }

    @Test func loopIsSeamless() {
        var a = PixelCanvas(width: 320, height: 205), b = PixelCanvas(width: 320, height: 205)
        Self.scene.draw(into: &a, at: PixelTime(hour: 12, seconds: 0))
        Self.scene.draw(into: &b, at: PixelTime(hour: 12, seconds: 8))
        #expect(a == b)
    }

    @Test func rejectsAMissingFolder() {
        #expect(throws: (any Error).self) { try PixelLayerScene(directory: Self.dir.appendingPathComponent("nope"), mountain: nil) }
    }
}
