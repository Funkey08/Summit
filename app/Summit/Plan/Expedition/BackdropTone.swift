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
        /// The walked route's visible points and the hiker, in window points.
        var walked: [CGPoint] = []
        /// The drawn walked line as runs of consecutive visible points (window points).
        var walkedRuns: [[CGPoint]] = []
        /// The moon's disc in window points, when the scene draws it.
        var moon: CGRect?
        /// The top edge of the land (every ridge line) per bitmap column, in window points
        /// (infinity where no ridge rises), so the title can stay in open sky.
        var skyline: [CGFloat]
        /// The summit in window points.
        var summit: CGPoint
        /// The sun's disc (with a little halo room) in window points, when the scene has one.
        var sun: CGRect?
        /// Every cloud's drawn box (its silhouette paths) in window points, where the scene
        /// draws it when the screen appears (animation time 0; clouds drift slowly after).
        var clouds: [CGRect] = []
        /// The pixels are an image look's picture (Terrain, Golden Age ...), not the Colour Block render.
        var fromLook = false
    }

    private static var samples: [String: Sample] = [:]
    private static let scale: CGFloat = 0.25
    /// The image look chosen in Settings (nil for Colour Block and Pixel): the ink and the title's tone
    /// are then measured on that look's image, where the peak has one (RootView sets it every update).
    private(set) static var imageLook: String?

    static func useImageLook(_ style: SceneStyle) {
        let id: String? = (style == .colourBlock || style == .pixel) ? nil : style.rawValue
        if id != imageLook { imageLook = id }
    }

    /// View rects of the image look's anchored moving sprites (prayer flags, banners, surf: every sprite
    /// that is not a drifting cloud or a flying path), in any phase, placed as LayeredLookView places them
    /// (cover, bottom-aligned, summit at focusX). nil on Colour Block, Pixel or a still-only look.
    static func anchoredSprites(mountain: Mountain, size: CGSize, focusX: CGFloat) -> [CGRect]? {
        guard let id = imageLook, let look = ImageLooks.phases(look: id, mountain: mountain), let layered = look.layered
        else { return nil }
        let crop = appCropRect(mountain)
        let k = max(size.width / 1280, size.height / 820)
        let drawn = CGSize(width: 1280 * k, height: 820 * k)
        let summitX = (mountain.summit.x - crop.minX) * (1280 / crop.width) * k
        let ox = min(0, max(size.width - drawn.width, focusX * size.width - summitX))
        let oy = size.height - drawn.height
        var out: [CGRect] = []
        for ph in layered.phases.values {
            for s in ph.sprites ?? [] {
                let type = s.motion?.type ?? ""
                if type == "drift" || type == "path" { continue }
                // Canvas px are 2x the 1280 image; pad by a bob's amplitude.
                let pad = (s.motion?.amp ?? 0) * k / 2
                out.append(CGRect(x: ox + s.x * k / 2, y: oy + s.y * k / 2, width: s.w * k / 2, height: s.h * k / 2)
                    .insetBy(dx: -pad, dy: -pad))
            }
        }
        return out
    }

    /// Paint the image look's picture (the phase in force at `hour`) over the sample bitmap, placed as
    /// ImageLookView places it (cover, bottom-aligned, summit at focusX).
    private static func paintImageLook(_ ctx: CGContext, mountain: Mountain, hour: Double, small: CGSize, focusX: CGFloat) -> Bool {
        guard let id = imageLook, let look = ImageLooks.phases(look: id, mountain: mountain) else { return false }
        let b = ImageLooks.blend(hour: hour, phases: look.phases.map(\.hour))
        guard let img = ImageLooks.image(look.phases[b.t > 0.5 ? b.b : b.a].url) else { return false }
        let crop = appCropRect(mountain)
        let k = max(small.width / 1280, small.height / 820)
        let drawn = CGSize(width: 1280 * k, height: 820 * k)
        let summitX = (mountain.summit.x - crop.minX) * (1280 / crop.width) * k
        let ox = min(0, max(small.width - drawn.width, focusX * small.width - summitX))
        // Bottom-aligned: in the bitmap's bottom-left coordinates the image's foot sits at y 0.
        ctx.interpolationQuality = .high
        ctx.draw(img, in: CGRect(x: ox, y: 0, width: drawn.width, height: drawn.height))
        return true
    }

    private static func sample(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                               size: CGSize, focusX: CGFloat, progress: Double = 0) -> Sample? {
        guard let assets = SceneLibraries.bundledAssets, size.width > 1, size.height > 1 else { return nil }
        let season = look.season(for: mountain)
        // The climb samples its scene at the climb's progress (the in-game hour moves with it),
        // in 5% steps so a running climb redraws the small sample at most 20 times.
        let pb = (min(1, max(0, progress)) * 20).rounded(.down) / 20
        // Snapshot-only SUMMIT_SNAPSHOT_HOUR: sample the scene at the same in-game hour SceneHost draws.
        let shift = SceneHost.snapshotHour.map { $0 - mountain.trail.hour(at: pb) } ?? look.hourShift(for: mountain)
        let key = "\(mountain.id)|\(mountain.hashValue)|\(Int((shift * 100).rounded()))|\(season.map { "\($0)" } ?? "-")|"
            + "\(Int(size.width))x\(Int(size.height))|\(focusX)" + (pb > 0 ? "|p\(Int(pb * 100))" : "")
            + (imageLook.map { "|look:\($0)" } ?? "")
        if let s = samples[key] { return s }

        var m = mountain
        if m.landscape == nil, !m.custom, let library, let full = try? library.mountainWithLandscape(id: m.id) {
            m.landscape = full.landscape
        }
        let small = CGSize(width: (size.width * scale).rounded(), height: (size.height * scale).rounded())
        let scene = SceneBuilder(assets: assets).build(mountain: m, progress: pb, hour: m.trail.hour(at: pb) + shift,
                                                       season: season, size: small, focusX: focusX)
        let renderer = PosterRenderer(scene: scene, assets: assets, showsTrail: false)
        guard let image = renderer.image(pixelSize: small) else { return nil }
        let w = Int(small.width), h = Int(small.height)
        var px = [UInt8](repeating: 0, count: w * h * 4)
        guard let cs = CGColorSpace(name: CGColorSpace.sRGB),
              let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: cs,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        ctx.draw(image, in: CGRect(x: 0, y: 0, width: w, height: h))
        // An image look measures its own picture (tone, edges, and below its skyline incl. its moon and clouds).
        let paintedLook = paintImageLook(ctx, mountain: m, hour: m.trail.hour(at: pb) + shift, small: small, focusX: focusX)

        // The moon as the renderer places it (it draws it at night or when the sun is down).
        var moonRect: CGRect?
        if let moon = scene.moon, scene.sky.night > 0.05 || scene.sun == nil {
            let t = renderer.frameTransform(for: CGRect(origin: .zero, size: small))
            let c = moon.center.applying(t)
            let r = CGFloat(moon.radius) * abs(t.a)
            moonRect = CGRect(x: (c.x - r) / scale, y: (c.y - r) / scale, width: 2 * r / scale, height: 2 * r / scale)
        }
        // The land's top edge: every ridge line, through the same frame transform.
        let ft = renderer.frameTransform(for: CGRect(origin: .zero, size: small))
        var sunRect: CGRect?
        if let sun = scene.sun {
            let c = sun.center.applying(ft)
            let r = CGFloat(sun.radius) * abs(ft.a) * (sun.low ? 1.8 : 1.3)
            sunRect = CGRect(x: (c.x - r) / scale, y: (c.y - r) / scale, width: 2 * r / scale, height: 2 * r / scale)
        }
        var sky = [CGFloat](repeating: .infinity, count: w)
        for ridge in scene.ridges {
            let p = ridge.points.map { $0.applying(ft) }
            guard p.count > 1 else { continue }
            for i in 0..<(p.count - 1) {
                let a = p[i], b = p[i + 1]
                let lo = max(0, Int(min(a.x, b.x).rounded(.down)))
                let hi = min(w - 1, Int(max(a.x, b.x).rounded(.up)))
                guard lo <= hi else { continue }
                for j in lo...hi {
                    // The column's highest point on this segment (both column edges).
                    var y = CGFloat.infinity
                    for x in [CGFloat(j), CGFloat(j + 1)] {
                        let cx = min(max(x, min(a.x, b.x)), max(a.x, b.x))
                        let t = b.x == a.x ? 0 : (cx - a.x) / (b.x - a.x)
                        y = min(y, a.y + (b.y - a.y) * t)
                    }
                    if b.x == a.x { y = min(a.y, b.y) }
                    sky[j] = min(sky[j], y / scale)
                }
            }
        }
        // Clouds as the renderer places them at time 0: the asset's silhouette (base and line
        // paths; lit/shade layers carry large clip shapes) through the cloud's own transform.
        var cloudRects: [CGRect] = []
        for c in scene.backClouds + scene.frontClouds {
            guard let a = assets[c.asset] else { continue }
            var bounds = CGRect.null
            for l in a.layers where l.tone == .base || l.tone == .line {
                bounds = bounds.union(l.path.cgPath.boundingBoxOfPath.insetBy(dx: -l.strokeWidth / 2, dy: -l.strokeWidth / 2))
            }
            if bounds.isNull { bounds = a.viewBox }
            let ct = CGAffineTransform(translationX: c.x(at: 0), y: c.anchor.y)
                .scaledBy(x: c.flip ? -c.scale : c.scale, y: c.scale)
            let r = bounds.applying(ct).applying(ft)
            let v = CGRect(x: r.minX / scale, y: r.minY / scale, width: r.width / scale, height: r.height / scale)
            if v.intersects(CGRect(origin: .zero, size: size)) { cloudRects.append(v) }
        }
        let top = scene.trail.summit.applying(ft)
        if paintedLook {
            // The look's own picture: its land, moon and clouds start where a column's colour first jumps
            // from the sky above it and stays changed (stars and birds are a row or two and do not count).
            // The title keeps out of both the scene's skyline and the picture's.
            func d(_ a: Int, _ b: Int) -> Int {
                abs(Int(px[a]) - Int(px[b])) + abs(Int(px[a + 1]) - Int(px[b + 1])) + abs(Int(px[a + 2]) - Int(px[b + 2]))
            }
            // A painted sky can be laid in soft stepped bands (gouache, golden-age): a soft jump (< 72) that
            // many columns share within +-3 rows is a band edge of the sky, not land; skip it and look on.
            func firstJump(_ x: Int, from y0: Int) -> (y: Int, soft: Bool)? {
                var y = max(1, y0)
                while y + 3 < h {
                    let prev = ((y - 1) * w + x) * 4
                    let j = d((y * w + x) * 4, prev)
                    if j > 36, d(((y + 2) * w + x) * 4, prev) > 36, d(((y + 3) * w + x) * 4, prev) > 36 {
                        return (y, j < 72)
                    }
                    y += 1
                }
                return nil
            }
            var start = [Int](repeating: 1, count: w)
            var jumps = (0..<w).map { firstJump($0, from: 1) }
            for _ in 0..<4 {
                var soft = [Int](repeating: 0, count: h)
                for x in 0..<w { if let j = jumps[x], j.soft { soft[j.y] += 1 } }
                var moved = false
                for x in 0..<w {
                    guard let j = jumps[x], j.soft else { continue }
                    let near = soft[max(0, j.y - 3)...min(h - 1, j.y + 3)].reduce(0, +)
                    if near * 4 > w {
                        start[x] = j.y + 4
                        jumps[x] = firstJump(x, from: start[x])
                        moved = true
                    }
                }
                if !moved { break }
            }
            // The picture covers the whole window, so its own skyline replaces the Colour Block scene's
            // (whose ridges are drawn elsewhere and squeezed titles to 40 pt, e.g. Matterhorn); a column
            // where the picture shows no land keeps the scene's.
            var pic = jumps.map { $0.map { CGFloat($0.y) } }
            // At night, stars with their glow pass the 3-row test and one star column squeezed every night
            // title (to the top 12 px): drop land features narrower than 7 columns (28 pt) by an opening of
            // the skyline (max then min over +-3 columns). Days keep the raw skyline.
            var topLum = 0.0
            for x in 0..<w { let i = x * 4; topLum += Double(px[i]) + Double(px[i + 1]) + Double(px[i + 2]) }
            if topLum / Double(w * 3) < 90 {
                let raw = pic.map { $0 ?? CGFloat(h) }
                let r = 3
                let mx = (0..<w).map { i in raw[max(0, i - r)...min(w - 1, i + r)].max()! }
                let op = (0..<w).map { i in mx[max(0, i - r)...min(w - 1, i + r)].min()! }
                pic = op.map { $0 >= CGFloat(h) ? nil : $0 }
            }
            for x in 0..<w { if let y = pic[x] { sky[x] = y / scale } }
        }
        var imageMoon: CGRect?
        if paintedLook {
            // The picture's own moon at night: the box of bright pixels whose four neighbours are bright too
            // (stars are a pixel or two at this size), in the upper half, when the sky is dark.
            func bright(_ x: Int, _ y: Int) -> Bool {
                let i = (y * w + x) * 4
                return px[i] > 205 && px[i + 1] > 195 && px[i + 2] > 150
            }
            var topLum = 0.0
            for x in 0..<w { let i = x * 4; topLum += Double(px[i]) + Double(px[i + 1]) + Double(px[i + 2]) }
            if topLum / Double(w * 3) < 90 {
                // Bright cores, split into connected blobs: the moon is the biggest round, compact one
                // (lit snow on a summit is bright too, but wide and ragged; stars are a pixel or two).
                var core = [Bool](repeating: false, count: w * h)
                for y in 1..<(h / 2) {
                    for x in 1..<(w - 1) where bright(x, y) && bright(x - 1, y) && bright(x + 1, y) && bright(x, y - 1) && bright(x, y + 1) {
                        core[y * w + x] = true
                    }
                }
                var seen = [Bool](repeating: false, count: w * h)
                var box = CGRect.null
                var bestArea = 0
                for i0 in 0..<(w * h) where core[i0] && !seen[i0] {
                    var stack = [i0], area = 0
                    var x0 = w, x1 = 0, y0 = h, y1 = 0
                    seen[i0] = true
                    while let i = stack.popLast() {
                        area += 1
                        let x = i % w, y = i / w
                        x0 = min(x0, x); x1 = max(x1, x); y0 = min(y0, y); y1 = max(y1, y)
                        for n in [i - 1, i + 1, i - w, i + w] where n >= 0 && n < w * h && core[n] && !seen[n] {
                            seen[n] = true
                            stack.append(n)
                        }
                    }
                    let bw = x1 - x0 + 1, bh = y1 - y0 + 1
                    let round = bw * 2 >= bh && bh * 2 >= bw && area * 2 >= bw * bh
                    if area >= 4, round, bw * 8 < w, area > bestArea {
                        bestArea = area
                        box = CGRect(x: x0, y: y0, width: bw, height: bh)
                    }
                }
                if !box.isNull, box.width < CGFloat(w) / 4 {
                    imageMoon = CGRect(x: box.minX / scale, y: box.minY / scale, width: box.width / scale,
                                       height: box.height / scale).insetBy(dx: -14, dy: -14)
                }
            }
        }
        var s = Sample(pixels: px, w: w, h: h, moon: paintedLook ? imageMoon : moonRect, skyline: sky,
                       summit: CGPoint(x: top.x / scale, y: top.y / scale), sun: paintedLook ? nil : sunRect,
                       clouds: paintedLook ? [] : cloudRects)
        s.fromLook = paintedLook
        // The drawn walked line: runs of consecutive visible points up to the progress, so the
        // keep-out follows the segments between route points, not only the points.
        let toView = { (p: CGPoint) -> CGPoint in let q = p.applying(ft); return CGPoint(x: q.x / scale, y: q.y / scale) }
        var runs: [[CGPoint]] = [], run: [CGPoint] = []
        for p in scene.trail.points where p.t <= scene.trail.progress {
            if p.visible { run.append(toView(p.point)) } else if !run.isEmpty { runs.append(run); run = [] }
        }
        if !run.isEmpty { runs.append(run) }
        if let hk = scene.trail.hiker { runs.append([toView(hk)]) }
        s.walked = runs.flatMap { $0 }
        s.walkedRuns = runs
        samples[key] = s
        return s
    }

    /// The highest land (smallest y, window points) between window x `x0` and `x1`, or
    /// infinity when no ridge rises there; nil when the scenery could not be drawn.
    static func landTop(mountain: Mountain, library: MountainLibrary?, look: SceneLook, size: CGSize,
                        focusX: CGFloat, from x0: CGFloat, to x1: CGFloat, progress: Double = 0) -> CGFloat? {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                             progress: progress) else { return nil }
        let a = max(0, Int((x0 * scale).rounded(.down))), b = min(s.w - 1, Int((x1 * scale).rounded(.up)))
        guard a <= b else { return .infinity }
        return s.skyline[a...b].min() ?? .infinity
    }

    /// The sun's disc in window points, when the scene shows one.
    static func sun(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                    size: CGSize, focusX: CGFloat) -> CGRect? {
        sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX)?.sun
    }

    /// Every cloud's drawn box in window points (empty when the scene has none).
    static func clouds(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                       size: CGSize, focusX: CGFloat) -> [CGRect] {
        sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX)?.clouds ?? []
    }

    /// The summit in window points.
    static func summit(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                       size: CGSize, focusX: CGFloat, progress: Double = 0) -> CGPoint? {
        sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX, progress: progress)?.summit
    }

    /// The lowest contrast of `inkLuminance` against the scene in any 4 pt column strip of
    /// `rect` (each strip's mean over the rect's height): one pale cliff under a single
    /// letter shows here even when the whole box's mean reads fine.
    static func worstStripContrast(mountain: Mountain, library: MountainLibrary?, look: SceneLook, size: CGSize,
                                   focusX: CGFloat, rect: CGRect, inkLuminance: Double) -> Double? {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX) else { return nil }
        let x0 = max(0, Int(rect.minX * scale)), x1 = min(s.w, Int(rect.maxX * scale))
        let y0 = max(0, Int(rect.minY * scale)), y1 = min(s.h, Int(rect.maxY * scale))
        guard x1 > x0, y1 > y0 else { return nil }
        var worst = Double.infinity
        for x in x0..<x1 {
            var sum = 0.0
            for y in y0..<y1 {
                let i = (y * s.w + x) * 4
                sum += relativeLuminance(Double(s.pixels[i]) / 255, Double(s.pixels[i + 1]) / 255,
                                         Double(s.pixels[i + 2]) / 255)
            }
            worst = min(worst, contrast(inkLuminance, sum / Double(y1 - y0)))
        }
        return worst
    }

    /// The darkest and brightest `share` (1%) of the scene's luminances under `rect` (window
    /// points): what decides a printed line's worst contrast (dark ink against `lo`, cream
    /// against `hi`) over busy ground, where the mean hides a dark tree crown or a pale shore.
    static func extremes(mountain: Mountain, library: MountainLibrary?, look: SceneLook, size: CGSize,
                         focusX: CGFloat, rect: CGRect, progress: Double = 0, share: Double = 0.01) -> (lo: Double, hi: Double)? {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                             progress: progress) else { return nil }
        let x0 = max(0, Int(rect.minX * scale)), x1 = min(s.w, Int(rect.maxX * scale))
        let y0 = max(0, Int(rect.minY * scale)), y1 = min(s.h, Int(rect.maxY * scale))
        guard x1 > x0, y1 > y0 else { return nil }
        var v: [Double] = []
        v.reserveCapacity((x1 - x0) * (y1 - y0))
        for y in y0..<y1 {
            let row = y * s.w * 4
            for x in x0..<x1 {
                let i = row + x * 4
                v.append(relativeLuminance(Double(s.pixels[i]) / 255, Double(s.pixels[i + 1]) / 255,
                                           Double(s.pixels[i + 2]) / 255))
            }
        }
        v.sort()
        let k = min(v.count - 1, Int(Double(v.count) * share))
        return (v[k], v[v.count - 1 - k])
    }

    /// True when segment a-b passes through `r` (sampled every 2 pt; the line is 10 pt off).
    private static func segment(_ a: CGPoint, _ b: CGPoint, meets r: CGRect) -> Bool {
        let n = max(1, Int((hypot(b.x - a.x, b.y - a.y) / 2).rounded(.up)))
        for i in 0...n {
            let t = CGFloat(i) / CGFloat(n)
            if r.contains(CGPoint(x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t)) { return true }
        }
        return false
    }

    /// Share (0...1) of crown-coloured pixels under `rect`: strongly saturated tones (HSV
    /// saturation > 0.45, value > 0.25), i.e. autumn/green tree crowns and flowers, the busy
    /// ground a printed line should not sit on (lawns, lakes, rock and sky stay below it).
    static func crownShare(mountain: Mountain, library: MountainLibrary?, look: SceneLook, size: CGSize,
                           focusX: CGFloat, rect: CGRect, progress: Double = 0) -> Double? {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                             progress: progress) else { return nil }
        let x0 = max(0, Int(rect.minX * scale)), x1 = min(s.w, Int(rect.maxX * scale))
        let y0 = max(0, Int(rect.minY * scale)), y1 = min(s.h, Int(rect.maxY * scale))
        guard x1 > x0, y1 > y0 else { return nil }
        // The walked trail and hiker within 10 pt of the line: never print there.
        let near = rect.insetBy(dx: -10, dy: -10)
        if s.walked.contains(where: { near.contains($0) }) { return 1 }
        for r in s.walkedRuns where r.count > 1 {
            for (a, b) in zip(r, r.dropFirst()) where segment(a, b, meets: near) { return 1 }
        }
        var n = 0
        for y in y0..<y1 {
            let row = y * s.w * 4
            for x in x0..<x1 {
                let i = row + x * 4
                let r = Int(s.pixels[i]), g = Int(s.pixels[i + 1]), b = Int(s.pixels[i + 2])
                let mx = max(r, g, b), mn = min(r, g, b)
                if mx > 64, Double(mx - mn) > 0.45 * Double(mx) { n += 1 }
            }
        }
        return Double(n) / Double((x1 - x0) * (y1 - y0))
    }

    /// The busy test of `busyShare` on an image look (quarter-size sample): an RGB jump >= `busyJump` to the
    /// right or lower neighbour (palm fronds, rock teeth, roofs, kites, people on a beach).
    static let busyJump = 84
    /// Busy share under the climb print block above which an image look prints the block with a keyline.
    static let busyKeyline = 0.10
    private static func isBusy(_ s: Sample, x: Int, y: Int) -> Bool {
        let i = (y * s.w + x) * 4
        for j in [x + 1 < s.w ? i + 4 : -1, y + 1 < s.h ? i + s.w * 4 : -1] where j >= 0 {
            var d = 0
            for c in 0..<3 { d += abs(Int(s.pixels[i + c]) - Int(s.pixels[j + c])) }
            if d >= busyJump { return true }
        }
        return false
    }

    /// Share (0...1) of busy pixels under `rect` on an image look's picture, nil for Colour Block / Pixel:
    /// the look's "busy map" (`isBusy`) a printed line should not sit on bare.
    static func busyShare(mountain: Mountain, library: MountainLibrary?, look: SceneLook, size: CGSize,
                          focusX: CGFloat, rect: CGRect, progress: Double = 0) -> Double? {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                             progress: progress), s.fromLook else { return nil }
        let x0 = max(0, Int(rect.minX * scale)), x1 = min(s.w, Int(rect.maxX * scale))
        let y0 = max(0, Int(rect.minY * scale)), y1 = min(s.h, Int(rect.maxY * scale))
        guard x1 > x0, y1 > y0 else { return nil }
        var n = 0
        for y in y0..<y1 { for x in x0..<x1 where isBusy(s, x: x, y: y) { n += 1 } }
        let share = Double(n) / Double((x1 - x0) * (y1 - y0))
        if ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil {
            let line = String(format: "busy %@ %dx%d y=%.0f share=%.3f", mountain.id, Int(size.width), Int(size.height), rect.minY, share)
            if loggedEdges.insert(line).inserted { FileHandle.standardError.write((line + "\n").data(using: .utf8)!) }
        }
        return share
    }

    /// Mean relative luminance (0...1) of the scene under `rect` (window points), or nil
    /// when the scenery could not be drawn.
    static func luminance(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                          size: CGSize, focusX: CGFloat, rect: CGRect, progress: Double = 0) -> Double? {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                             progress: progress) else { return nil }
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

    /// Strong horizontal edges of the drawn scene inside `rect` (window points): rows where
    /// the colour jumps over most of the rect's width (a lake's shoreline, a far town's foot),
    /// returned as window y, so printed lines can keep clear of them.
    static func horizontalEdges(mountain: Mountain, library: MountainLibrary?, look: SceneLook, size: CGSize,
                                focusX: CGFloat, rect: CGRect, progress: Double = 0) -> [CGFloat] {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                             progress: progress) else { return [] }
        let x0 = max(0, Int(rect.minX * scale)), x1 = min(s.w, Int(rect.maxX * scale))
        let y0 = max(0, Int(rect.minY * scale)), y1 = min(s.h - 1, Int(rect.maxY * scale))
        guard x1 > x0, y1 > y0 else { return [] }
        var out: [CGFloat] = []
        var soft: [CGFloat] = []
        for y in y0..<y1 {
            var hits = 0, softHits = 0
            for x in x0..<x1 {
                let a = (y * s.w + x) * 4, b = ((y + 1) * s.w + x) * 4
                var d = 0
                for c in 0..<3 { d += abs(Int(s.pixels[a + c]) - Int(s.pixels[b + c])) }
                // A soft band edge (a reflection's foot) spreads over two sample rows.
                var d2 = 0
                if y + 2 < s.h {
                    let b2 = ((y + 2) * s.w + x) * 4
                    for c in 0..<3 { d2 += abs(Int(s.pixels[a + c]) - Int(s.pixels[b2 + c])) }
                }
                if d >= 18 || d2 >= 40 { hits += 1 }
                if d >= 18 || d2 >= 30 { softHits += 1 }
            }
            // A line across nearly the whole block (a shoreline), not ripples or a tree's crown.
            if Double(hits) >= 0.75 * Double(x1 - x0) { out.append(CGFloat(y + 1) / scale) }
            else if Double(softHits) >= 0.75 * Double(x1 - x0) { soft.append(CGFloat(y + 1) / scale) }
        }
        // By day, the soft foot of a shore's reflection band (12-32 pt under a hard edge) reads too.
        if let lum = luminance(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                               rect: rect, progress: progress), lum > 0.12 {
            out += soft.filter { y in out.contains { y - $0 >= 12 && y - $0 <= 32 } }
            out.sort()
        }
        if ProcessInfo.processInfo.environment["SUMMIT_TITLE_LOG"] != nil {
            let line = "climbedges \(mountain.id) \(Int(size.width))x\(Int(size.height)) " + out.map { "\(Int($0))" }.joined(separator: ",")
            if loggedEdges.insert(line).inserted { FileHandle.standardError.write((line + "\n").data(using: .utf8)!) }
        }
        return out
    }
    private static var loggedEdges: Set<String> = []

    /// The moon's disc in window points, when the scene shows one.
    static func moon(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                     size: CGSize, focusX: CGFloat, progress: Double = 0) -> CGRect? {
        sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX, progress: progress)?.moon
    }

    /// The sun and moon discs and every cloud's box the scene draws (window points), for the
    /// climb title's keep-out.
    static func sky(mountain: Mountain, library: MountainLibrary?, look: SceneLook,
                    size: CGSize, focusX: CGFloat, progress: Double) -> [CGRect] {
        guard let s = sample(mountain: mountain, library: library, look: look, size: size, focusX: focusX,
                             progress: progress) else { return [] }
        return [s.moon, s.sun].compactMap { $0 } + s.clouds
    }

    static func relativeLuminance(_ r: Double, _ g: Double, _ b: Double) -> Double {
        func lin(_ c: Double) -> Double { c <= 0.04045 ? c / 12.92 : pow((c + 0.055) / 1.055, 2.4) }
        return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)
    }

    static func contrast(_ a: Double, _ b: Double) -> Double { (max(a, b) + 0.05) / (min(a, b) + 0.05) }
}
