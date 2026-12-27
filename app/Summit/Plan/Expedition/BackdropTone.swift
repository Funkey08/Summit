import CoreGraphics
import SummitCore
import SummitPosterTheme
import SummitScene
import SwiftUI

/// How bright the scene is behind a piece of type, so the poster title can print in
/// whichever ink reads best on it (dark ink or paper cream). Renders the same scene the
/// window shows (same peak, look, aspect and summit placement) at a quarter size,
/// without the trail, and averages the WCAG relative luminance of the pixels under the
/// given rect. Cached per peak, look, window size and rect.
@MainActor
enum BackdropTone {
    private static var cache: [String: Double] = [:]
    private static let scale: CGFloat = 0.25

    /// Mean relative luminance (0...1) of the scene under `rect` (window points), or nil
    /// when the scenery could not be drawn.
    static func luminance(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                          size: CGSize, focusX: CGFloat, rect: CGRect) -> Double? {
        guard let assets = SceneLibraries.bundledAssets, size.width > 1, size.height > 1 else { return nil }
        let shift = look.hourShift(for: mountain)
        let season = look.season(for: mountain)
        let key = "\(mountain.id)|\(mountain.hashValue)|\(Int((shift * 100).rounded()))|\(season.map { "\($0)" } ?? "-")|"
            + "\(Int(size.width))x\(Int(size.height))|\(Int(rect.minX)),\(Int(rect.minY)),\(Int(rect.width)),\(Int(rect.height))"
        if let v = cache[key] { return v }

        var m = mountain
        if m.landscape == nil, !m.custom, let library, let full = try? library.mountainWithLandscape(id: m.id) {
            m.landscape = full.landscape
        }
        let small = CGSize(width: (size.width * scale).rounded(), height: (size.height * scale).rounded())
        let scene = SceneBuilder(assets: assets).build(mountain: m, progress: 0, hour: m.trail.hour(at: 0) + shift,
                                                       season: season, size: small, focusX: focusX)
        guard let image = PosterRenderer(scene: scene, assets: assets, showsTrail: false).image(pixelSize: small)
        else { return nil }

        let w = Int(small.width), h = Int(small.height)
        var px = [UInt8](repeating: 0, count: w * h * 4)
        guard let cs = CGColorSpace(name: CGColorSpace.sRGB),
              let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: cs,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        ctx.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))
        // Bitmap memory runs top row first (the context's origin is its bottom-left = the last row).
        let x0 = max(0, Int(rect.minX * scale)), x1 = min(w, Int(rect.maxX * scale))
        let y0 = max(0, Int(rect.minY * scale)), y1 = min(h, Int(rect.maxY * scale))
        guard x1 > x0, y1 > y0 else { return nil }
        var sum = 0.0
        for y in y0..<y1 {
            let row = y * w * 4
            for x in x0..<x1 {
                let i = row + x * 4
                sum += relativeLuminance(Double(px[i]) / 255, Double(px[i + 1]) / 255, Double(px[i + 2]) / 255)
            }
        }
        let v = sum / Double((x1 - x0) * (y1 - y0))
        cache[key] = v
        return v
    }

    static func relativeLuminance(_ r: Double, _ g: Double, _ b: Double) -> Double {
        func lin(_ c: Double) -> Double { c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4) }
        return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    }

    static func contrast(_ a: Double, _ b: Double) -> Double { (max(a, b) + 0.05) / (min(a, b) + 0.05) }
}
