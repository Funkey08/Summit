import Foundation
import SummitCore
import SummitScene
@testable import SummitPixelTheme
import Testing

enum PixelRepo {
    static let root: URL = {
        var dir = URL(fileURLWithPath: #filePath)
        for _ in 0..<8 {
            dir = dir.deletingLastPathComponent()
            if FileManager.default.fileExists(atPath: dir.appendingPathComponent("extension/data/catalog.json").path) { return dir }
        }
        return dir
    }()
    static let fuji: Mountain = try! MountainLibrary(directory: root.appendingPathComponent("extension/data")).mountain(id: "fuji")
}

@Suite struct PixelCanvasTests {
    @Test func layoutIsIntegerAndFillsTheWindow() {
        let l = PixelLayout.fit(windowWidth: 1280, windowHeight: 820)
        #expect(l.scale == 4 && l.canvasWidth == 320 && l.canvasHeight == 205)
        // smaller window: the canvas shrinks, the pixel never does
        let s = PixelLayout.fit(windowWidth: 1100, windowHeight: 720)
        #expect(s.scale == 4 && s.canvasWidth == 275 && s.canvasHeight == 180)
        // larger window: whole scale, canvas grown to cover it
        let b = PixelLayout.fit(windowWidth: 1512, windowHeight: 982)
        #expect(b.scale == 4 && b.canvasWidth * b.scale >= 1512 && b.canvasHeight * b.scale >= 982)
        let r = PixelLayout.fit(windowWidth: 2560, windowHeight: 1640)
        #expect(r.scale == 8 && r.canvasWidth == 320 && r.canvasHeight == 205)
    }

    @Test(arguments: [1, 2, 3, 4, 5])
    func everyArtPixelIsAnExactBlock(scale: Int) {
        var c = PixelCanvas(width: 13, height: 7)
        for y in 0..<7 { for x in 0..<13 { c[x, y] = UInt8((x * 3 + y * 5) % 4) } }
        let pal = PixelPalette(hex: [0x101010, 0x808080, 0xff0000, 0x00ff00])
        let out = c.rgba(palette: pal, scale: scale)
        #expect(out.width == 13 * scale && out.height == 7 * scale)
        for y in 0..<out.height {
            for x in 0..<out.width {
                #expect(out.data[y * out.width + x] == pal[Int(c[x / scale, y / scale])].rgba)
            }
        }
        let stats = PixelFrameStats.measure(canvas: c, palette: pal, rgba: out.data, width: out.width, height: out.height, scale: scale)
        #expect(stats.brokenBlocks == 0 && stats.offPalettePixels == 0)
    }

    @Test func imageIsTheRgbaBuffer() throws {
        var c = PixelCanvas(width: 2, height: 1)
        c[1, 0] = 1
        let img = try #require(c.image(palette: PixelPalette(hex: [0x112233, 0xaabbcc]), scale: 3))
        #expect(img.width == 6 && img.height == 3 && img.bitsPerPixel == 32)
        let data = try #require(img.dataProvider?.data as Data?)
        #expect(Array(data[0..<3]) == [0x11, 0x22, 0x33])
        #expect(Array(data[12..<15]) == [0xaa, 0xbb, 0xcc])
    }

    @Test func polygonFillsPixelCentresOnly() {
        var c = PixelCanvas(width: 10, height: 10)
        c.fillPolygon([(2, 2), (6, 2), (6, 5), (2, 5)], 1)
        #expect(c.pixels.filter { $0 == 1 }.count == 12)          // 4 x 3 pixels exactly
        #expect(c[2, 2] == 1 && c[5, 4] == 1 && c[6, 2] == 0 && c[2, 5] == 0)
        var t = PixelCanvas(width: 10, height: 10)
        t.fillPolygon([(0, 0), (10, 10), (0, 10)], 2)
        #expect(t.pixels.filter { $0 == 2 }.count == 45)          // lower-left triangle incl. no diagonal half pixels
    }

    @Test func ditherUsesOnlyTheTwoIndicesAndHitsItsLevel() {
        var c = PixelCanvas(width: 16, height: 16, fill: 9)
        for y in 0..<16 { c.ditherSpan(y: y, x0: 0, x1: 16, 3, 4, level: 8) }
        #expect(Set(c.pixels) == [3, 4])
        #expect(c.pixels.filter { $0 == 4 }.count == 128)
        var b = PixelCanvas(width: 8, height: 12, fill: 9)
        b.ditherBand(y0: 0, y1: 12, from: 1, to: 2)
        #expect(Set(b.pixels) == [1, 2])
        #expect(b[0, 0] == 1 || b[1, 0] == 1)
    }

    @Test func spriteBlitSkipsTransparencyAndClips() {
        var c = PixelCanvas(width: 4, height: 4, fill: 7)
        let s = PixelSprite(rows: ["#.", ".#"], key: ["#": 5])
        c.blit(s, x: 3, y: 3)
        #expect(c[3, 3] == 5 && c[2, 2] == 7)
        c.blit(s, x: 0, y: 0, flipX: true)
        #expect(c[1, 0] == 5 && c[0, 0] == 7 && c[0, 1] == 5)
    }
}

@Suite struct PixelPaletteTests {
    let a = PixelPalette(hex: [0x000000, 0x202020, 0x404040, 0x606060])
    let b = PixelPalette(hex: [0xff0000, 0x00ff00, 0x0000ff, 0xffffff])

    @Test func sweepSwitchesEntriesInRankOrderNeverMixing() {
        let book = PaletteBook(keyframes: [PaletteKey(.day): a, PaletteKey(.dusk): b])
        for t in stride(from: 0.0, through: 1.0, by: 0.05) {
            let p = book.resolve(a, b, t: t, mix: .sweep)
            for i in 0..<4 { #expect(p[i] == a[i] || p[i] == b[i]) }
            // sky (low index) switches no later than ground
            for i in 1..<4 where p[i] == b[i] { #expect(p[i - 1] == b[i - 1]) }
        }
    }

    @Test func seasonFallsBackToAllSeasonKeyframe() {
        let autumn = PixelPalette(hex: [1, 2, 3, 4])
        let book = PaletteBook(keyframes: [PaletteKey(.day): a, PaletteKey(.day, .autumn): autumn])
        #expect(book.keyframe(.day, season: .autumn) == autumn)
        #expect(book.keyframe(.day, season: .spring) == a)
        #expect(book.keyframe(.night, season: .spring) == a)
    }

    @Test(arguments: [0.0, 4.5, 6.0, 6.2, 12.0, 17.8, 18.4, 18.9, 19.3, 21.0])
    func demoFramesStayOnPalette(hour: Double) {
        let scene = PixelDemoScene(mountain: PixelRepo.fuji, loopSeconds: 8)
        for sec in [0.0, 1.25, 3.5, 7.9] {
            let f = PixelRenderer.render(scene, at: PixelTime(hour: hour, seconds: sec), scale: 4, crop: (1280, 820), measure: true)
            let s = try! #require(f.stats)
            #expect(s.offPalettePixels == 0)
            #expect(s.brokenBlocks == 0)
            #expect(s.colorsInImage <= s.paletteSize)
            #expect(f.canvas.pixels.allSatisfy { Int($0) < scene.book.entryCount })
            #expect(f.image?.width == 1280 && f.image?.height == 820)
        }
    }

    @Test func demoNeedsTheWholeRoleLayout() {
        #expect(PixelDemoScene.fujiBook.entryCount == PixelDemoScene.Ix.count)
        #expect((32...48).contains(PixelDemoScene.Ix.count))
    }
}

@Suite struct PixelClockTests {
    @Test func frameIndexIsDeterministic() {
        let c = FrameClock(fps: 12, origin: 100)
        #expect(c.frame(at: 100) == 0)
        #expect(c.frame(at: 100 + 1.0 / 12) == 1)
        #expect(c.frame(at: 101) == 12)
        #expect(c.frame(at: 110.49) == 125)
        #expect(FrameClock(fps: 12, origin: 100).frame(at: 107.3) == c.frame(at: 107.3))
        #expect(c.time(ofFrame: 24) == 2)
        for f in 0..<200 { #expect(c.frame(at: 100 + c.time(ofFrame: f)) == f) }
    }

    @Test func pauseFreezesAndResumeSkipsHiddenTime() {
        var c = FrameClock(fps: 10, origin: 0)
        #expect(c.frame(at: 2) == 20)
        c.pause(at: 2)
        #expect(c.isPaused)
        #expect(c.frame(at: 50) == 20)
        c.pause(at: 60)                       // a second pause keeps the first stop
        c.resume(at: 100)
        #expect(!c.isPaused)
        #expect(c.frame(at: 100) == 20)
        #expect(c.frame(at: 101) == 30)
    }
}

@Suite struct PixelMotionTests {
    @Test func cyclingRotatesAndLoopsSeamlessly() {
        var base = PixelPalette(hex: [0, 10, 20, 30, 40, 50])
        let cyc = ColorCycle(start: 1, length: 4, stepsPerSecond: 2)
        var p = base
        cyc.apply(to: &p, at: 0.5)        // one step
        #expect(p.colors.map { Int($0.b) } == [0, 20, 30, 40, 10, 50])
        #expect(cyc.isSeamless(loopSeconds: 8))
        #expect(!cyc.isSeamless(loopSeconds: 7.25))
        var end = base
        cyc.apply(to: &end, at: 8)
        cyc.apply(to: &base, at: 0)
        #expect(end == base)
        // the reversed range also closes
        let r = ColorCycle(start: 0, length: 3, stepsPerSecond: 1.5, reverse: true)
        #expect(r.isSeamless(loopSeconds: 8))
    }

    @Test func demoLoopClosesExactly() {
        // the frame after the last one (t = loop length) is identical to frame 0: palette and pixels
        let loop = 8.0, fps = 12.0
        let scene = PixelDemoScene(mountain: PixelRepo.fuji, loopSeconds: loop)
        for c in scene.cycles { #expect(c.isSeamless(loopSeconds: loop)) }
        for hour in [12.0, 21.0] {
            let a = PixelRenderer.render(scene, at: PixelTime(hour: hour, seconds: 0), scale: 1)
            let b = PixelRenderer.render(scene, at: PixelTime(hour: hour, seconds: Double(Int(loop * fps)) / fps), scale: 1)
            #expect(a.canvas == b.canvas)
            #expect(a.palette == b.palette)
            // and it does move in between
            let mid = PixelRenderer.render(scene, at: PixelTime(hour: hour, seconds: 2.5), scale: 1)
            #expect(mid.canvas != a.canvas || mid.palette != a.palette)
        }
    }

    @Test func moversStepInWholePixelsAndSmallSwings() {
        var poses = Set<Int>()
        for f in 0..<96 {
            let t = Double(f) / 12
            let s = PixelMotion.sway(t: t, period: 4, seed: 3)
            #expect(abs(s) <= 1)
            poses.insert(s)
            #expect(PixelMotion.sway(t: t, period: 4, seed: 3) == PixelMotion.sway(t: t + 4, period: 4, seed: 3))
            #expect((0...2).contains(PixelMotion.flapFrame(t: t, period: 0.5, seed: 1)))
            #expect(PixelMotion.loopDrift(t: t, period: 8, distance: 6) == PixelMotion.loopDrift(t: t + 8, period: 8, distance: 6))
        }
        #expect(poses == [-1, 0, 1])
        // a real drift never reverses within one crossing
        var last = PixelMotion.drift(t: 0, x0: 10, speed: 1, width: 320, margin: 40)
        for i in 1..<100 {
            let x = PixelMotion.drift(t: Double(i) * 0.5, x0: 10, speed: 1, width: 320, margin: 40)
            #expect(x >= last)
            last = x
        }
    }
}
