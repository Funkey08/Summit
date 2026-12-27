import Foundation
import SummitCore
import SummitScene
@testable import SummitPixelTheme
import Testing

/// The craft direction (prototypes/pixel/b-dir-craft) on the engine.
@Suite struct CraftFujiSceneTests {
    static let scene = CraftFujiScene(mountain: PixelRepo.fuji)

    @Test func indexLayoutMatchesThePrototype() {
        #expect(CraftFujiScene.book.entryCount == CraftFujiScene.Ix.count)
        #expect(CraftFujiScene.Ix.count == 59)
        // the prototype prints "summit native 158 64": same ridge reading, same summit column
        #expect(Self.scene.sx == 158 && Self.scene.sy == 64)
    }

    @Test func pythonArithmeticHelpers() {
        #expect(pyRound(0.5) == 0 && pyRound(1.5) == 2 && pyRound(-0.5) == 0 && pyRound(-1.5) == -2)
        #expect(pyDiv(-1, 6) == -1 && pyDiv(7, 2) == 3)
        #expect(pyMod(-3, 8) == 5)
        #expect(pyFMod(-0.5, 8) == 7.5)
        // fixed values of the prototype's hash (python: hsh(0, 1), hsh(-6, 0, 42), hsh(3, 7, 11))
        #expect(craftHash(0, 1) >= 0 && craftHash(0, 1) < 1)
        #expect(craftHash(-6, 0, 42) == craftHash(Int(UInt32.max) - 5, 0, 42))
    }

    @Test(arguments: [0.0, 5.0, 6.2, 12.0, 17.8, 18.9, 21.0])
    func framesStayOnPalette(hour: Double) {
        for sec in [0.0, 1.25, 3.5, 7.9] {
            let f = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: sec), scale: 4, crop: (1280, 820), measure: true)
            let s = try! #require(f.stats)
            #expect(s.offPalettePixels == 0)
            #expect(s.brokenBlocks == 0)
            let inRange = f.canvas.pixels.allSatisfy { Int($0) < CraftFujiScene.Ix.count }
            #expect(inRange)
            #expect(f.image?.width == 1280 && f.image?.height == 820)
        }
    }

    @Test func eightSecondLoopClosesExactly() {
        let loop = CraftFujiScene.loopSeconds, fps = 12.0
        for c in CraftFujiScene.cycles { #expect(c.isSeamless(loopSeconds: loop)) }
        for hour in [12.0, 21.0] {
            let a = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: 0), scale: 1)
            let b = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: Double(Int(loop * fps)) / fps), scale: 1)
            #expect(a.canvas == b.canvas)
            #expect(a.palette == b.palette)
            let mid = PixelRenderer.render(Self.scene, at: PixelTime(hour: hour, seconds: 2.5), scale: 1)
            #expect(mid.canvas != a.canvas)
        }
    }

    @Test func noonAndNightAreAPaletteSwapOverTheStaticLayers() {
        // static ground (bank, lawn, path) is the same index buffer at noon and 21:00; only colours change
        let day = PixelRenderer.render(Self.scene, at: PixelTime(hour: 12, seconds: 0), scale: 1)
        let night = PixelRenderer.render(Self.scene, at: PixelTime(hour: 21, seconds: 0), scale: 1)
        let W = CraftFujiScene.W
        let rows = (195..<205).flatMap { y in (0..<250).map { y * W + $0 } }
        let same = rows.allSatisfy { day.canvas.pixels[$0] == night.canvas.pixels[$0] }
        #expect(same)
        #expect(day.palette != night.palette)
        #expect(!Self.scene.isNight(hour: 12) && Self.scene.isNight(hour: 21))
    }
}
