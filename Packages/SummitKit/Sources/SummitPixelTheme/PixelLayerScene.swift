import Compression
import Foundation
import SummitCore

/// A pixel scene loaded from pre-rendered layers (format: docs/pixel-layers.md, `summit-pixel-layers/1`):
/// indexed PNG layers and sprite sheets per layer set, keyframe palettes chosen whole by sky phase, colour
/// cycles, and a back-to-front stack of `layer`, `sprite` and `reflect` items in each set's motion.json.
///
/// The art is authored in Python (pixlib) and exported; this type only composes, so a new mountain is a new
/// folder, never new Swift.
public struct PixelLayerScene: PixelScene {
    public static let format = "summit-pixel-layers/1"

    public struct LoadError: Error, CustomStringConvertible {
        public let description: String
        init(_ s: String) { description = s }
    }

    public enum Item: Sendable {
        case layer(name: String, pixels: [UInt8])
        case sprite(name: String, sheet: [UInt8], sheetWidth: Int, frameWidth: Int, frameHeight: Int, track: [[Int]])
        case reflect(name: String, axis: Int, fill: UInt8, lut: [UInt8], shift: [[Int]])
    }

    public struct LayerSet: Sendable {
        public let name: String
        public let fps: Double
        public let loopFrames: Int
        public let cycles: [ColorCycle]
        public let stack: [Item]
    }

    public struct Keyframe: Sendable {
        public let name: String
        public let set: String
        public let palette: PixelPalette
    }

    public let width: Int
    public let height: Int
    public let transparent: UInt8
    public let mountain: Mountain?
    public let keyframes: [String: Keyframe]
    public let sets: [String: LayerSet]
    public let phases: [SkyPhase: String]
    public let defaultKeyframe: String

    /// Loads `<dir>/palettes.json` and every layer set it names (`<dir>/<set>/motion.json`).
    public init(directory dir: URL, mountain: Mountain?) throws {
        self.mountain = mountain
        let pj = try Self.json(dir.appendingPathComponent("palettes.json"))
        guard pj["format"] as? String == Self.format else { throw LoadError("palettes.json: format is not \(Self.format)") }
        width = pj["width"] as? Int ?? 320
        height = pj["height"] as? Int ?? 205
        transparent = UInt8(pj["transparent"] as? Int ?? 255)
        defaultKeyframe = pj["default"] as? String ?? ""
        var kfs: [String: Keyframe] = [:]
        var sets: [String: LayerSet] = [:]
        for (name, v) in pj["keyframes"] as? [String: Any] ?? [:] {
            guard let k = v as? [String: Any], let set = k["set"] as? String, let cols = k["colors"] as? [String] else {
                throw LoadError("palettes.json: keyframe \(name) needs set and colors")
            }
            let pal = PixelPalette(hex: cols.map { UInt32($0, radix: 16) ?? 0 })
            kfs[name] = Keyframe(name: name, set: set, palette: pal)
            if sets[set] == nil { sets[set] = try Self.loadSet(dir.appendingPathComponent(set), name: set, width: width, height: height) }
        }
        guard kfs[defaultKeyframe] != nil else { throw LoadError("palettes.json: default keyframe \(defaultKeyframe) missing") }
        keyframes = kfs
        self.sets = sets
        var ph: [SkyPhase: String] = [:]
        for (k, v) in pj["phases"] as? [String: String] ?? [:] { if let p = SkyPhase(rawValue: k), kfs[v] != nil { ph[p] = v } }
        phases = ph
    }

    /// True when `dir` holds a layer folder this loader can read (the app's switch for the Pixel look).
    public static func exists(at dir: URL) -> Bool {
        FileManager.default.fileExists(atPath: dir.appendingPathComponent("palettes.json").path)
    }

    /// The keyframe for an hour: the sky phase the hour is closest to (as the block look's `SkyState`), mapped
    /// through `phases`, else the default. Whole palettes switch; no blends.
    public func keyframe(hour: Double) -> Keyframe {
        guard let m = mountain else { return keyframes[defaultKeyframe]! }
        let s = SkyState(mountain: m, hour: hour)
        let p = s.blend < 0.5 ? s.from : s.to
        return keyframes[phases[p] ?? defaultKeyframe] ?? keyframes[defaultKeyframe]!
    }

    public func loopFrame(_ seconds: Double, in set: LayerSet) -> Int {
        let f = FrameClock.frame(seconds: seconds, fps: set.fps)
        return ((f % set.loopFrames) + set.loopFrames) % set.loopFrames
    }

    public func palette(at time: PixelTime) -> PixelPalette {
        let k = keyframe(hour: time.hour)
        var p = k.palette
        for c in sets[k.set]?.cycles ?? [] { c.apply(to: &p, at: time.seconds) }
        return p
    }

    public func draw(into canvas: inout PixelCanvas, at time: PixelTime) {
        let k = keyframe(hour: time.hour)
        guard let set = sets[k.set] else { return }
        let f = loopFrame(time.seconds, in: set)
        let W = width, H = height, T = transparent
        var img = [UInt8](repeating: 0, count: W * H)
        for item in set.stack {
            switch item {
            case let .layer(_, px):
                for i in 0..<px.count where px[i] != T { img[i] = px[i] }
            case let .sprite(_, sheet, sw, fw, fh, track):
                let e = track[f % track.count]
                let n = e[0], x0 = e[1], y0 = e[2]
                guard n >= 0 else { continue }
                for y in 0..<fh where y0 + y >= 0 && y0 + y < H {
                    for x in 0..<fw where x0 + x >= 0 && x0 + x < W {
                        let v = sheet[y * sw + n * fw + x]
                        if v != T { img[(y0 + y) * W + x0 + x] = v }
                    }
                }
            case let .reflect(_, axis, fill, lut, shift):
                let sh = shift[f % shift.count]
                let upper = img
                for y in axis..<H {
                    let src = 2 * axis - y - 1
                    if src < 0 {
                        for x in 0..<W { img[y * W + x] = fill }
                        continue
                    }
                    let s = sh[y - axis]
                    for x in 0..<W {
                        let sx = (((x - s) % W) + W) % W
                        img[y * W + x] = lut[Int(upper[src * W + sx])]
                    }
                }
            }
        }
        for y in 0..<min(canvas.height, H) {
            for x in 0..<min(canvas.width, W) { canvas[x, y] = img[y * W + x] }
        }
    }

    // MARK: - loading

    static func json(_ url: URL) throws -> [String: Any] {
        guard let o = try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any] else {
            throw LoadError("\(url.lastPathComponent): not a JSON object")
        }
        return o
    }

    static func loadSet(_ dir: URL, name: String, width: Int, height: Int) throws -> LayerSet {
        let m = try json(dir.appendingPathComponent("motion.json"))
        let loopFrames = m["loopFrames"] as? Int ?? 1
        let fps = (m["fps"] as? NSNumber)?.doubleValue ?? 12
        var cycles: [ColorCycle] = []
        for c in m["cycles"] as? [[String: Any]] ?? [] {
            cycles.append(ColorCycle(start: c["start"] as? Int ?? 0, length: c["length"] as? Int ?? 1,
                                     stepsPerSecond: (c["stepsPerSecond"] as? NSNumber)?.doubleValue ?? 0,
                                     reverse: c["reverse"] as? Bool ?? false, phase: c["phase"] as? Int ?? 0))
        }
        var stack: [Item] = []
        for it in m["stack"] as? [[String: Any]] ?? [] {
            let nm = it["name"] as? String ?? ""
            switch it["type"] as? String {
            case "layer":
                let png = try IndexedPNG(url: dir.appendingPathComponent(it["png"] as? String ?? ""))
                guard png.width == width, png.height == height else { throw LoadError("\(name)/\(nm): layer is \(png.width)x\(png.height)") }
                stack.append(.layer(name: nm, pixels: png.pixels))
            case "sprite":
                let png = try IndexedPNG(url: dir.appendingPathComponent(it["sheet"] as? String ?? ""))
                let fw = it["frameWidth"] as? Int ?? png.width, fh = it["frameHeight"] as? Int ?? png.height
                let track = it["track"] as? [[Int]] ?? [[0, 0, 0]]
                guard !track.isEmpty, loopFrames % track.count == 0, fh <= png.height,
                      track.allSatisfy({ $0.count == 3 && ($0[0] + 1) * fw <= png.width }) else {
                    throw LoadError("\(name)/\(nm): bad track or sheet size")
                }
                stack.append(.sprite(name: nm, sheet: png.pixels, sheetWidth: png.width, frameWidth: fw, frameHeight: fh, track: track))
            case "reflect":
                let axis = it["axis"] as? Int ?? height
                let shift = it["shift"] as? [[Int]] ?? [Array(repeating: 0, count: height - axis)]
                guard !shift.isEmpty, loopFrames % shift.count == 0, shift.allSatisfy({ $0.count == height - axis }) else {
                    throw LoadError("\(name)/\(nm): shift table needs \(height - axis) rows per entry")
                }
                var lut = (it["lut"] as? [Int] ?? []).map { UInt8(clamping: $0) }
                lut += (lut.count..<256).map { UInt8($0) }      // indices past the table reflect as themselves
                stack.append(.reflect(name: nm, axis: axis, fill: UInt8(it["fill"] as? Int ?? 0), lut: lut, shift: shift))
            default:
                throw LoadError("\(name)/\(nm): unknown item type")
            }
        }
        return LayerSet(name: name, fps: fps, loopFrames: loopFrames, cycles: cycles, stack: stack)
    }
}

/// A minimal decoder for 8-bit palette PNGs (colour type 3, bit depth 8, no interlace): it returns the raw
/// indices, which ImageIO would turn into RGB. Only what the layer format allows; anything else throws.
public struct IndexedPNG: Sendable {
    public let width: Int
    public let height: Int
    public let pixels: [UInt8]

    public init(url: URL) throws {
        let d = [UInt8](try Data(contentsOf: url))
        func fail(_ s: String) -> Error { PixelLayerScene.LoadError("\(url.lastPathComponent): \(s)") }
        guard d.count > 8, d[0..<8].elementsEqual([137, 80, 78, 71, 13, 10, 26, 10]) else { throw fail("not a PNG") }
        func be32(_ i: Int) -> Int { Int(d[i]) << 24 | Int(d[i + 1]) << 16 | Int(d[i + 2]) << 8 | Int(d[i + 3]) }
        var i = 8, w = 0, h = 0
        var idat: [UInt8] = []
        while i + 8 <= d.count {
            let len = be32(i)
            let type = String(bytes: d[(i + 4)..<(i + 8)], encoding: .ascii) ?? ""
            let body = (i + 8)..<(i + 8 + len)
            if type == "IHDR" {
                w = be32(i + 8); h = be32(i + 12)
                guard d[i + 16] == 8, d[i + 17] == 3, d[i + 20] == 0 else { throw fail("needs 8-bit indexed, non-interlaced") }
            } else if type == "IDAT" {
                idat += d[body]
            } else if type == "IEND" { break }
            i += 12 + len
        }
        guard w > 0, h > 0, idat.count > 2 else { throw fail("no image data") }
        let stride = w + 1
        var raw = [UInt8](repeating: 0, count: stride * h)
        let zs = Array(idat[2...])          // skip the zlib header; the Compression framework reads raw deflate
        let n = raw.withUnsafeMutableBufferPointer { dst in
            zs.withUnsafeBufferPointer { src in
                compression_decode_buffer(dst.baseAddress!, dst.count, src.baseAddress!, src.count, nil, COMPRESSION_ZLIB)
            }
        }
        guard n == raw.count else { throw fail("inflate gave \(n) of \(raw.count) bytes") }
        var out = [UInt8](repeating: 0, count: w * h)
        for y in 0..<h {
            let ft = raw[y * stride]
            for x in 0..<w {
                let r = raw[y * stride + 1 + x]
                let a = x > 0 ? Int(out[y * w + x - 1]) : 0
                let b = y > 0 ? Int(out[(y - 1) * w + x]) : 0
                let c = x > 0 && y > 0 ? Int(out[(y - 1) * w + x - 1]) : 0
                let p: Int
                switch ft {
                case 0: p = 0
                case 1: p = a
                case 2: p = b
                case 3: p = (a + b) / 2
                case 4:
                    let q = a + b - c, pa = abs(q - a), pb = abs(q - b), pc = abs(q - c)
                    p = pa <= pb && pa <= pc ? a : pb <= pc ? b : c
                default: throw fail("bad filter \(ft)")
                }
                out[y * w + x] = UInt8(truncatingIfNeeded: Int(r) + p)
            }
        }
        width = w; height = h; pixels = out
    }
}
