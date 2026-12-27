import CoreGraphics
import Foundation
import SummitCore
import SummitScene

/// One opaque sRGB colour.
public struct PixelColor: Sendable, Hashable {
    public var r: UInt8, g: UInt8, b: UInt8
    public init(_ r: UInt8, _ g: UInt8, _ b: UInt8) { self.r = r; self.g = g; self.b = b }
    /// From `0xRRGGBB`.
    public init(hex: UInt32) { self.init(UInt8((hex >> 16) & 0xff), UInt8((hex >> 8) & 0xff), UInt8(hex & 0xff)) }
    /// Linear mix in sRGB, rounded to whole bytes.
    public func mixed(with o: PixelColor, _ t: Double) -> PixelColor {
        func m(_ a: UInt8, _ b: UInt8) -> UInt8 { UInt8(max(0, min(255, (Double(a) + (Double(b) - Double(a)) * t).rounded()))) }
        return PixelColor(m(r, o.r), m(g, o.g), m(b, o.b))
    }
    public var rgba: UInt32 { UInt32(r) | UInt32(g) << 8 | UInt32(b) << 16 | 0xff00_0000 }
}

/// An indexed palette (at most 256 entries). A scene keeps one index layout by role (sky first, ground last,
/// cycling ranges in a block, accents at the end) so keyframes are drop-in swaps (craft guide, rule 4).
public struct PixelPalette: Sendable, Hashable {
    public var colors: [PixelColor]
    public init(_ colors: [PixelColor]) {
        precondition(!colors.isEmpty && colors.count <= 256, "a palette holds 1...256 colours")
        self.colors = colors
    }
    public init(hex: [UInt32]) { self.init(hex.map { PixelColor(hex: $0) }) }
    public var count: Int { colors.count }
    public subscript(i: Int) -> PixelColor {
        get { colors[i] }
        set { colors[i] = newValue }
    }
    /// A copy with some entries replaced.
    public func replacing(_ entries: [Int: PixelColor]) -> PixelPalette {
        var p = self
        for (i, c) in entries where i < p.count { p.colors[i] = c }
        return p
    }
}

/// How a keyframe pair is resolved into one palette.
public enum PaletteMix: Sendable, Hashable {
    /// Every entry mixed by `t` (safe only for close pairs: night-blue, golden-day).
    case blend
    /// Entries switch one by one in order of `rank` as `t` passes each threshold: sky first, ground last,
    /// so warm and cool keyframes never meet as beige (Colour Block's sweep).
    case sweep
}

/// A keyframe key: a sky phase, optionally for one season (nil = every season).
public struct PaletteKey: Sendable, Hashable {
    public var phase: SkyPhase
    public var season: Season?
    public init(_ phase: SkyPhase, _ season: Season? = nil) { self.phase = phase; self.season = season }
}

/// Hand-made palette keyframes per sky phase (and per season where it shows), resolved for any hour.
///
/// The result of ``palette(for:season:)`` is always one ``PixelPalette`` with the same entry count as the
/// keyframes, so the indexed canvas stays on-palette whatever the hour: between keyframes each entry is
/// either switched (``PaletteMix/sweep``) or mixed (``PaletteMix/blend``), never per pixel.
public struct PaletteBook: Sendable {
    public var keyframes: [PaletteKey: PixelPalette]
    /// Switch order for sweeps: `rank[i]` in 0..<1 is when entry `i` changes (default: index order, so the
    /// role layout sky -> ground is also the sweep order).
    public var rank: [Double]

    public init(keyframes: [PaletteKey: PixelPalette], rank: [Double]? = nil) {
        precondition(!keyframes.isEmpty)
        let n = keyframes.values.first!.count
        precondition(keyframes.values.allSatisfy { $0.count == n }, "every keyframe needs the same entry count")
        self.keyframes = keyframes
        self.rank = rank ?? (0..<n).map { (Double($0) + 0.5) / Double(n) }
    }

    public var entryCount: Int { keyframes.values.first!.count }

    /// The keyframe for a phase and season (falls back to the all-season keyframe, then to `day`).
    public func keyframe(_ phase: SkyPhase, season: Season? = nil) -> PixelPalette {
        if let s = season, let p = keyframes[PaletteKey(phase, s)] { return p }
        if let p = keyframes[PaletteKey(phase)] { return p }
        if let s = season, let p = keyframes[PaletteKey(.day, s)] { return p }
        return keyframes[PaletteKey(.day)] ?? keyframes.values.first!
    }

    /// Resolves two keyframes at `t` (0...1).
    public func resolve(_ a: PixelPalette, _ b: PixelPalette, t: Double, mix: PaletteMix) -> PixelPalette {
        if t <= 0 { return a }
        if t >= 1 { return b }
        var out = a
        for i in 0..<a.count {
            switch mix {
            case .blend: out.colors[i] = a[i].mixed(with: b[i], t)
            case .sweep: out.colors[i] = t >= rank[min(i, rank.count - 1)] ? b[i] : a[i]
            }
        }
        return out
    }

    /// The palette for a sky state (the shared, renderer-agnostic sky model of SummitCore).
    public func palette(for sky: SkyState, season: Season? = nil) -> PixelPalette {
        let a = keyframe(sky.from, season: season), b = keyframe(sky.to, season: season)
        switch sky.transition {
        case .hold: return a
        case .blend: return resolve(a, b, t: sky.blend, mix: .blend)
        case .sweep: return resolve(a, b, t: sky.blend, mix: .sweep)
        }
    }
}

/// Integer scaling: how an art canvas fills a window (craft guide, section 2).
public struct PixelLayout: Sendable, Hashable {
    /// Points (or output pixels) per art pixel, a whole number.
    public var scale: Int
    /// The art canvas, grown (never stretched) to cover the window.
    public var canvasWidth: Int
    public var canvasHeight: Int

    /// scale = max(minScale, floor(min(W / nativeW, H / nativeH))) (at least 1), canvas = ceil(W / scale) x ceil(H / scale).
    /// At 1280x820 with a 320x205 native canvas this is exactly 320x205 at 4x.
    public static func fit(windowWidth W: Int, windowHeight H: Int, nativeWidth nw: Int = 320, nativeHeight nh: Int = 205,
                           minScale: Int = 4) -> PixelLayout {
        let s = max(1, max(minScale, min(W / max(1, nw), H / max(1, nh))))
        return PixelLayout(scale: s, canvasWidth: (W + s - 1) / s, canvasHeight: (H + s - 1) / s)
    }
}

public extension PixelCanvas {
    /// The canvas through a palette, scaled up `scale` times with nearest neighbour (every art pixel an exact
    /// `scale x scale` block), optionally cropped to `crop` output pixels from the top-left. Built byte by byte,
    /// never through a CoreGraphics resample, so no filter can blur it.
    func rgba(palette: PixelPalette, scale: Int, crop: (width: Int, height: Int)? = nil) -> (data: [UInt32], width: Int, height: Int) {
        precondition(scale >= 1)
        let W = crop?.width ?? width * scale, H = crop?.height ?? height * scale
        let lut = palette.colors.map(\.rgba)
        let fallback = lut[0]
        var out = [UInt32](repeating: 0, count: W * H)
        var row = [UInt32](repeating: 0, count: W)
        for y in 0..<H {
            let sy = min(height - 1, y / scale)
            if y % scale == 0 || y == 0 {
                let base = sy * width
                for x in 0..<W {
                    let i = Int(pixels[base + min(width - 1, x / scale)])
                    row[x] = i < lut.count ? lut[i] : fallback
                }
            }
            out.replaceSubrange(y * W..<(y + 1) * W, with: row)
        }
        return (out, W, H)
    }

    /// ``rgba(palette:scale:crop:)`` as an sRGB `CGImage`.
    func image(palette: PixelPalette, scale: Int, crop: (width: Int, height: Int)? = nil) -> CGImage? {
        let (data, W, H) = rgba(palette: palette, scale: scale, crop: crop)
        guard let cs = CGColorSpace(name: CGColorSpace.sRGB) else { return nil }
        let bytes = data.withUnsafeBufferPointer { Data(buffer: $0) }
        guard let provider = CGDataProvider(data: bytes as CFData) else { return nil }
        return CGImage(width: W, height: H, bitsPerComponent: 8, bitsPerPixel: 32, bytesPerRow: W * 4, space: cs,
                       // memory order R, G, B, X (the UInt32s are little-endian on Apple silicon and Intel)
                       bitmapInfo: CGBitmapInfo(rawValue: CGImageAlphaInfo.noneSkipLast.rawValue),
                       provider: provider, decode: nil, shouldInterpolate: false, intent: .defaultIntent)
    }
}
