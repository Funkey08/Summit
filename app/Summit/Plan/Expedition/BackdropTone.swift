import CoreGraphics
import SummitCore
import SummitPosterTheme
import SummitScene
import SwiftUI

/// What the scene shows behind the poster title: how bright it is under a box (so the
/// title prints in whichever ink reads best, dark ink or paper cream) and where the moon
/// sits (so the title never prints over it). Renders the same scene the window shows
/// (same peak, look, aspect and summit placement) at a quarter size without the trail,
/// once per peak, look and window size (cached).
@MainActor
enum BackdropTone {
    private struct Sample {
        var pixels: [UInt8]
        var w: Int, h: Int
        /// The moon's disc in window points, when the scene draws it.
        var moon: CGRect?
    }

    private static var samples: [String: Sample] = [:]
    private static let scale: CGFloat = 0.25

    private static func sample(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                               size: CGSize, focusX: CGFloat) -> Sample? {
        guard let assets = SceneLibraries.bundledAssets, size.width > 1, size.height > 1 else { return nil }
        let shift = look.hourShift(for: mountain)
        let season = look.season(for: mountain)
        let key = "\(mountain.id)|\(mountain.hashValue)|\(Int((shift * 100).rounded()))|\(season.map { "\($0)" } ?? "-")|"
            + "\(Int(size.width))x\(Int(size.height))|\(focusX)"
        if let s = samples[key] { return s }

        var m = mountain
        if m.landscape == nil, !m.custom, let library, let full = try? library.mountainWithLandscape(id: m.id) {
            m.landscape = full.landscape
        }
        let small = CGSize(width: (size.width * scale).rounded(), height: (size.height * scale).rounded())
        let scene = SceneBuilder(assets: assets).build(mountain: m, progress: 0, hour: m.trail.hour(at: 0) + shift,
                                                       season: season, size: small, focusX: focusX)
        let renderer = PosterRenderer(scene: scene, assets: assets, showsTrail: false)
        guard let image = renderer.image(pixelSize: small) else { return nil }
        let w = Int(small.width), h = Int(small.height)
        var px = [UInt8](repeating: 0, count: w * h * 4)
        guard let cs = CGColorSpace(name: CGColorSpace.sRGB),
              let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: cs,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        ctx.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))

        // The moon as the renderer places it (it draws it at night or when the sun is down).
        var moonRect: CGRect?
        if let moon = scene.moon, scene.sky.night > 0.05 || scene.sun == nil {
            let t = renderer.frameTransform(for: CGRect(origin: .zero, size: small))
            let c = moon.center.applying(t)
            let r = CGFloat(moon.radius) * abs(t.a)
            moonRect = CGRect(x: (c.x - r) / scale, y: (c.y - r) / scale, width: 2 * r / scale, height: 2 * r / scale)
        }
        let s = Sample(pixels: px, w: w, h: h, moon: moonRect)
        samples[key] = s
        return s
    }

    /// Mean relative luminance (0...1) of the scene under `rect` (window points), or nil
    /// when the scenery could not be drawn.
    static func luminance(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                          size: CGSize, focusX: CGFloat, rect: CGRect) -> Double? {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX) else { return nil }
        // Bitmap memory runs top row first (the context's origin is its bottom-left = the last row).
        let x0 = max(0, Int(rect.minX * scale)), x1 = min(s.w, Int(rect.maxX * scale))
        let y0 = max(0, Int(rect.minY * scale)), y1 = min(s.h, Int(rect.maxY * scale))
        guard x1 > x0, y1 > y0 else { return nil }
        var sum = 0.0
        for y in y0..<y1 {
            let row = y * s.w * 4
            for x in x0..<x1 {
                let i = row + x * 4
                sum += relativeLuminance(Double(s.pixels[i]) / 255, Double(s.pixels[i + 1]) / 255,
                                         Double(s.pixels[i + 2]) / 255)
            }
        }
        return sum / Double((x1 - x0) * (y1 - y0))
    }

    /// The moon's disc in window points, when the scene shows one.
    static func moon(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                     size: CGSize, focusX: CGFloat) -> CGRect? {
        sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX)?.moon
    }

    static func relativeLuminance(_ r: Double, _ g: Double, _ b: Double) -> Double {
        func lin(_ c: Double) -> Double { c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4) }
        return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    }

    static func contrast(_ a: Double, _ b: Double) -> Double { (max(a, b) + 0.05) / (min(a, b) + 0.05) }
}
