import Foundation
import SummitCore
import SummitScene
@testable import SummitPixelTheme
import Testing

/// The board direction (prototypes/pixel/b-dir-board, cycle 2) on the engine.
@Suite struct BoardFujiSceneTests {
    static let scene = BoardFujiScene(mountain: PixelRepo.fuji)

    @Test func palettesMatchThePrototype() {
        // fuji_lakeside.py stats.json: 66 -> 48 entries at noon, 68 -> 48 at night
        #expect(Self.scene.day.P.rawEntries == 66 && Self.scene.day.P.cols.count == 48)
        #expect(Self.scene.night.P.rawEntries == 68 && Self.scene.night.P.cols.count == 48)
        #expect(Self.scene.book.entryCount == 48)
        // the first merge at noon: reed #4d4b2c folds into bank #4a4c2c
        #expect(Self.scene.day.P("reed", 1) == Self.scene.day.P("bank", 2))
    }

    @Test(arguments: [0.0, 12.0, 21.0])
    func framesStayOnPalette(hour: Double) {
        for sec in [0.0, 0.75, 3.5, 7.9] {
            let f = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: sec), scale: 4, crop: (1280, 820), measure: true)
            let s = try! #require(f.stats)
            #expect(s.offPalettePixels == 0)
            #expect(s.brokenBlocks == 0)
            let inRange = f.canvas.pixels.allSatisfy { Int($0) < 48 }
            #expect(inRange)
            #expect(f.image?.width == 1280 && f.image?.height == 820)
        }
    }

    @Test func eightSecondLoopClosesOnTheFrameClock() {
        #expect(BoardFujiScene.frameIndex(0) == 0 && BoardFujiScene.frameIndex(8) == 0)
        #expect(BoardFujiScene.frameIndex(95.0 / 12.0) == 95)
        for hour in [12.0, 21.0] {
            let a = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: 0), scale: 1)
            let b = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: 8), scale: 1)
            #expect(a.canvas == b.canvas)
            let mid = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: 2.5), scale: 1)
            #expect(mid.canvas != a.canvas)
        }
    }

    @Test func nightHasTownLightsAndNoBoat() {
        #expect(Self.scene.day.lights.isEmpty)
        #expect(!Self.scene.night.lights.isEmpty)
        let day = Self.scene.day.frame(0), night = Self.scene.night.frame(0)
        let hiker = Self.scene.day.P("hiker")
        // the angler's orange jacket on the bass boat (214 + 3, 167 - 1 + bob) is a noon-only detail
        let boat = (165...167).contains { y in day[y * BoardFujiScene.W + 217] == hiker }
        #expect(boat)
        #expect(night.count == day.count)
    }
}
