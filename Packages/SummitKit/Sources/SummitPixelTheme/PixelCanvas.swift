import CoreGraphics
import Foundation

/// An indexed pixel canvas: `width x height` art pixels, each a palette index (`UInt8`).
///
/// Every drawing primitive writes whole indices, never colours, so a frame can only ever show colours from
/// the palette it is resolved with (no alpha, no anti-aliasing). Row 0 is the top. Coordinates outside the
/// canvas are clipped silently.
public struct PixelCanvas: Sendable, Hashable {
    public let width: Int
    public let height: Int
    public var pixels: [UInt8]

    public init(width: Int, height: Int, fill: UInt8 = 0) {
        precondition(width > 0 && height > 0, "canvas must be at least 1x1")
        self.width = width
        self.height = height
        pixels = [UInt8](repeating: fill, count: width * height)
    }

    @inlinable public func contains(_ x: Int, _ y: Int) -> Bool { x >= 0 && y >= 0 && x < width && y < height }

    @inlinable public subscript(x: Int, y: Int) -> UInt8 {
        get { pixels[y * width + x] }
        set { pixels[y * width + x] = newValue }
    }

    /// Sets one pixel if it is on the canvas.
    @inlinable public mutating func set(_ x: Int, _ y: Int, _ index: UInt8) {
        if contains(x, y) { pixels[y * width + x] = index }
    }

    /// The index at a pixel, or nil off the canvas.
    @inlinable public func get(_ x: Int, _ y: Int) -> UInt8? { contains(x, y) ? pixels[y * width + x] : nil }

    public mutating func fill(_ index: UInt8) {
        for i in pixels.indices { pixels[i] = index }
    }

    /// Fills the half-open span `x0..<x1` of row `y`.
    public mutating func fillSpan(y: Int, x0: Int, x1: Int, _ index: UInt8) {
        guard y >= 0, y < height else { return }
        let a = max(0, x0), b = min(width, x1)
        guard a < b else { return }
        let base = y * width
        for x in a..<b { pixels[base + x] = index }
    }

    /// Fills whole rows `y0..<y1`.
    public mutating func fillRows(_ y0: Int, _ y1: Int, _ index: UInt8) {
        for y in max(0, y0)..<max(max(0, y0), min(height, y1)) { fillSpan(y: y, x0: 0, x1: width, index) }
    }

    /// Fills the rectangle `x..<x+w`, `y..<y+h`.
    public mutating func fillRect(x: Int, y: Int, w: Int, h: Int, _ index: UInt8) {
        for yy in y..<(y + max(0, h)) { fillSpan(y: yy, x0: x, x1: x + w, index) }
    }

    /// Fills each column `x` from row `top[x]` (rounded to the pixel grid) down to `bottom` (exclusive).
    /// `top` holds one value per column; nil leaves the column empty. The shape of every ridge layer.
    public mutating func fillColumns(top: [Double?], bottom: Int, _ index: UInt8) {
        for x in 0..<min(width, top.count) {
            guard let t = top[x] else { continue }
            let y0 = max(0, Int(t.rounded()))
            for y in y0..<max(y0, min(height, bottom)) { pixels[y * width + x] = index }
        }
    }

    /// Scanline polygon fill on the pixel grid (even-odd rule): a pixel is filled when its centre
    /// `(x + 0.5, y + 0.5)` is inside. Points are in art pixels; no partial pixels, so edges are hard steps.
    public mutating func fillPolygon(_ points: [(x: Double, y: Double)], _ index: UInt8) {
        guard points.count >= 3 else { return }
        let ys = points.map(\.y)
        let y0 = max(0, Int(floor(ys.min()!))), y1 = min(height - 1, Int(ceil(ys.max()!)))
        guard y0 <= y1 else { return }
        var xs: [Double] = []
        for y in y0...y1 {
            let cy = Double(y) + 0.5
            xs.removeAll(keepingCapacity: true)
            for i in 0..<points.count {
                let a = points[i], b = points[(i + 1) % points.count]
                if (a.y <= cy && b.y > cy) || (b.y <= cy && a.y > cy) {
                    xs.append(a.x + (cy - a.y) / (b.y - a.y) * (b.x - a.x))
                }
            }
            xs.sort()
            var i = 0
            while i + 1 < xs.count {
                // pixel x is in when x + 0.5 lies in [xs[i], xs[i+1])
                let xa = Int(ceil(xs[i] - 0.5)), xb = Int(ceil(xs[i + 1] - 0.5))
                fillSpan(y: y, x0: xa, x1: xb, index)
                i += 2
            }
        }
    }

    /// The 4x4 Bayer threshold matrix (0...15), fixed to the canvas grid so patterns never crawl.
    public static let bayer4: [[UInt8]] = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]

    /// Ordered-dither choice at a pixel: true (use `b`) when `level` (0...16, sixteenths of `b`) exceeds the
    /// Bayer threshold there. 0 = all `a`, 8 = checkerboard, 16 = all `b`.
    @inlinable public static func ditherPicksB(x: Int, y: Int, level: Int) -> Bool {
        Int(bayer4[y & 3][x & 3]) < level
    }

    /// Ordered-dither fill of a span between two palette indices at a fixed level (0...16).
    public mutating func ditherSpan(y: Int, x0: Int, x1: Int, _ a: UInt8, _ b: UInt8, level: Int) {
        guard y >= 0, y < height else { return }
        for x in max(0, x0)..<max(max(0, x0), min(width, x1)) {
            pixels[y * width + x] = Self.ditherPicksB(x: x, y: y, level: level) ? b : a
        }
    }

    /// Ordered-dither band: rows `y0..<y1` step from all `a` at the top to all `b` at the bottom, using
    /// only the two indices (a soft transition between neighbouring ramp steps, rule 6).
    public mutating func ditherBand(y0: Int, y1: Int, x0: Int = 0, x1: Int? = nil, from a: UInt8, to b: UInt8) {
        let rows = max(1, y1 - y0)
        for y in y0..<y1 {
            let level = Int((Double(y - y0) + 0.5) / Double(rows) * 16)
            ditherSpan(y: y, x0: x0, x1: x1 ?? width, a, b, level: level)
        }
    }

    /// Copies a sprite with its top-left at `(x, y)`; pixels equal to `sprite.transparent` are skipped.
    public mutating func blit(_ sprite: PixelSprite, x: Int, y: Int, flipX: Bool = false) {
        for sy in 0..<sprite.height {
            let ty = y + sy
            guard ty >= 0, ty < height else { continue }
            for sx in 0..<sprite.width {
                let v = sprite.pixels[sy * sprite.width + (flipX ? sprite.width - 1 - sx : sx)]
                if v == sprite.transparent { continue }
                let tx = x + sx
                if tx >= 0, tx < width { pixels[ty * width + tx] = v }
            }
        }
    }

    /// Replaces every pixel with index `from` by `to` inside rows `y0..<y1` (re-indexing a region, e.g. a
    /// reflection pulled toward the water's own ramp).
    public mutating func remap(rows y0: Int, _ y1: Int, _ map: [UInt8: UInt8]) {
        for y in max(0, y0)..<max(max(0, y0), min(height, y1)) {
            for x in 0..<width {
                if let t = map[pixels[y * width + x]] { pixels[y * width + x] = t }
            }
        }
    }

    /// The set of indices in use.
    public var usedIndices: Set<UInt8> { Set(pixels) }
}

/// A small indexed image with one transparent index, drawn with ``PixelCanvas/blit(_:x:y:flipX:)``.
public struct PixelSprite: Sendable, Hashable {
    public let width: Int
    public let height: Int
    public var pixels: [UInt8]
    public var transparent: UInt8

    public init(width: Int, height: Int, pixels: [UInt8], transparent: UInt8 = 255) {
        precondition(pixels.count == width * height)
        self.width = width
        self.height = height
        self.pixels = pixels
        self.transparent = transparent
    }

    /// A sprite from rows of characters: `.` is transparent, other characters map through `key`.
    public init(rows: [String], key: [Character: UInt8], transparent: UInt8 = 255) {
        let w = rows.map(\.count).max() ?? 0
        var px: [UInt8] = []
        for r in rows {
            let chars = Array(r)
            for x in 0..<w { px.append(x < chars.count ? (key[chars[x]] ?? transparent) : transparent) }
        }
        self.init(width: w, height: rows.count, pixels: px, transparent: transparent)
    }
}
