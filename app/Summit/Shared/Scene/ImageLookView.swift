import AppKit
import SummitCore
import SummitScene
import SwiftUI

// Image looks (Settings > Look = Terrain, Golden-age, Silhouette, ...).
//
// A look is a folder of finished still images per peak, rendered offline by a method and bundled as
// `looks/<look>/<peak>/hHH.MM.jpg` with a manifest `looks/<look>/look.json` (format `summit-looks/1`,
// docs/looks-format.md). Images are the 1280 x 820 app crop: the viewport of the 1600 x 900 scene frame
// for a 1280 x 820 view with the summit at 0.66 across (SceneBuilder.viewport), so frame points map to
// image pixels with one scale. The app draws the image aspect-fill, bottom-aligned, keeping the summit at
// the screen's focusX; picks the image for the in-game hour (phases on a 24 h ring, a 1.5 h crossfade
// into the next phase); and draws the route and hiker over it when the look shares the app projection.
// A peak with no images in the look keeps the Colour Block look (SceneHost falls back).

nonisolated struct LookManifest: Codable, Sendable, Hashable {
    var format: String?
    var id: String
    var name: String
    var frame: String?
    /// The images use the app's scene projection, so the route can be drawn over them.
    var projection: Bool?
    var order: Double?
    /// Left out of Settings (reachable through SUMMIT_SNAPSHOT_LOOK only).
    var hidden: Bool?
}

/// One peak's images in one look: (in-game hour, file), sorted by hour.
nonisolated struct LookPhases: Sendable {
    var look: LookManifest
    var phases: [(hour: Double, url: URL)]
    /// The method's own route (`trail.json`, image px) and where it may show (`trail-mask.png`), if shipped.
    var trail: LookTrail? = nil
    /// summit-looks/2: the peak's `layers.json` (layers + moving sprites), played instead of the stills;
    /// the stills (written by the exporter) still drive UI ink and title keep-outs.
    var layered: LayeredLook? = nil
    /// The peak folder (layer files are relative to it).
    var dir: URL? = nil
}

/// A look's route for one peak, projected by the method that drew the images (`<peak>/trail.json`,
/// format `summit-trail/1`: points `[x, y, t]` in 1280 x 820 image px, t = route progress 0...1),
/// with the optional `trail-mask.png` (white = the route may show).
nonisolated struct LookTrail: Sendable {
    var points: [(x: Double, y: Double, t: Double)]
    /// The mask as an image (drawn as a luminance mask over the route).
    var mask: CGImage?
    /// The mask's grey values, 1280 x 820 row-major (top row first), to hide the hiker under cover.
    var maskGrey: [UInt8]?

    static func load(dir: URL) -> LookTrail? {
        struct File: Decodable { var format: String?; var points: [[Double]] }
        guard let data = try? Data(contentsOf: dir.appendingPathComponent("trail.json")),
              let f = try? JSONDecoder().decode(File.self, from: data) else { return nil }
        let pts = f.points.filter { $0.count >= 3 }.map { (x: $0[0], y: $0[1], t: $0[2]) }.sorted { $0.t < $1.t }
        guard pts.count > 1 else { return nil }
        var out = LookTrail(points: pts)
        if let src = CGImageSourceCreateWithURL(dir.appendingPathComponent("trail-mask.png") as CFURL, nil),
           let img = CGImageSourceCreateImageAtIndex(src, 0, nil) {
            let w = 1280, h = 820
            var grey = [UInt8](repeating: 0, count: w * h)
            if let ctx = CGContext(data: &grey, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                                   space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue) {
                ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
                out.maskGrey = grey
                out.mask = ctx.makeImage()
            }
        }
        return out
    }

    /// The route point at progress `p` (linear between points).
    func point(at p: Double) -> CGPoint {
        guard let i = points.firstIndex(where: { $0.t >= p }) else { return CGPoint(x: points.last!.x, y: points.last!.y) }
        if i == 0 { return CGPoint(x: points[0].x, y: points[0].y) }
        let a = points[i - 1], b = points[i]
        let u = b.t > a.t ? (p - a.t) / (b.t - a.t) : 1
        return CGPoint(x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u)
    }

    /// Whether the mask lets the route show at image point `c` (no mask: always).
    func shows(_ c: CGPoint) -> Bool {
        guard let g = maskGrey else { return c.x >= 0 && c.x < 1280 && c.y >= 0 && c.y < 820 }
        let x = Int(c.x.rounded(.down)), y = Int(c.y.rounded(.down))
        guard x >= 0, x < 1280, y >= 0, y < 820 else { return false }
        return g[y * 1280 + x] >= 128
    }

    /// The route up to progress `upto` (route t; nil = all of it) cut into the runs the mask lets show, in
    /// image px. The route is walked in steps of at most `step` px and each sample tested against the mask,
    /// so the walked line, the dashes and the hiker obey the same mask pixels (no view-level mask needed).
    func shownRuns(upto: Double? = nil, step: Double = 1.0) -> [[CGPoint]] {
        var pts = points.map { (p: CGPoint(x: $0.x, y: $0.y), t: $0.t) }
        if let u = upto {
            let end = point(at: u)
            pts = pts.filter { $0.t < u } + [(end, u)]
        }
        var runs: [[CGPoint]] = []
        var cur: [CGPoint] = []
        func add(_ c: CGPoint) {
            if shows(c) { cur.append(c) } else if !cur.isEmpty { runs.append(cur); cur = [] }
        }
        guard let first = pts.first else { return [] }
        add(first.p)
        for i in pts.indices.dropFirst() {
            let a = pts[i - 1].p, b = pts[i].p
            let n = max(1, Int((hypot(b.x - a.x, b.y - a.y) / step).rounded(.up)))
            for s in 1...n {
                let u = Double(s) / Double(n)
                add(CGPoint(x: a.x + (b.x - a.x) * u, y: a.y + (b.y - a.y) * u))
            }
        }
        if !cur.isEmpty { runs.append(cur) }
        return runs.filter { $0.count > 1 }
    }

    /// The climb's progress paced along the route stretches that show (both ends in the image and
    /// unmasked), as the Colour Block look paces its hiker along the dashes in view: the hiker never
    /// waits off-frame or under cover, and the walked line ends at it. Returns route t.
    func paced(_ p: Double) -> Double {
        var segs: [(a: Int, len: Double)] = []
        var total = 0.0
        for i in 1..<points.count {
            let a = points[i - 1], b = points[i]
            guard shows(CGPoint(x: a.x, y: a.y)), shows(CGPoint(x: b.x, y: b.y)) else { continue }
            let len = hypot(b.x - a.x, b.y - a.y)
            guard len > 0 else { continue }
            segs.append((i - 1, len))
            total += len
        }
        guard total > 0 else { return p }
        var s = max(0, min(1, p)) * total
        for seg in segs {
            if s <= seg.len {
                let a = points[seg.a], b = points[seg.a + 1]
                return a.t + (b.t - a.t) * (s / seg.len)
            }
            s -= seg.len
        }
        return points[segs.last!.a + 1].t
    }

    /// The climb's progress along the WHOLE route by its real t (visible and hidden stretches alike) and how
    /// the hiker is drawn there (solid in view, outlined under nearer ground, hidden off the picture).
    /// Replaces `paced` for drawing: pacing only along the stretches in view put the hiker at the summit at
    /// 40% when only the top of the route shows (Half Dome / Denali Terrain).
    func pacedWhole(_ p: Double) -> (t: Double, hiker: LookRoute.Hiker) {
        LookRoute.pace(p, points: points.map { LookRoute.Point(x: $0.x, y: $0.y, t: $0.t) },
                       shows: { shows(CGPoint(x: $0, y: $1)) })
    }
}

/// One way to ink a picture look's own route (v1 stills and v2 layered looks share it): the dashes ahead with
/// a crisp dark keyline (the same dash drawn darker and 1 pt wider underneath, so white dashes read on snow and
/// pale sky alike; no blur), the accent walked line on the stretches in view up to the hiker, and the hiker
/// (solid in view, an accent ring under nearer ground, as Colour Block draws it behind a ridge).
enum LookRouteInk {
    static func draw(_ ctx: inout GraphicsContext, trail: LookTrail, progress p0: Double,
                     map: (CGPoint) -> CGPoint, scale: CGFloat) {
        let pace = trail.pacedWhole(p0)
        let lw = max(1.4, 2.0 * scale)
        var all = Path()
        for r in trail.shownRuns() { all.addLines(r.map(map)) }
        var walked = Path()
        for r in trail.shownRuns(upto: pace.t) { walked.addLines(r.map(map)) }
        let dash: [CGFloat] = [lw * 1.6, lw * 2.2]
        // Keyline: the same dashes 1 pt wider (round caps overhang 0.5 pt at every edge and end).
        let kw = lw + 1.0
        ctx.stroke(all, with: .color(Color(red: 0.12, green: 0.13, blue: 0.16).opacity(0.55)),
                   style: StrokeStyle(lineWidth: kw, lineCap: .round, lineJoin: .round, dash: dash))
        ctx.stroke(all, with: .color(.white.opacity(0.9)),
                   style: StrokeStyle(lineWidth: lw, lineCap: .round, lineJoin: .round, dash: dash))
        ctx.stroke(walked, with: .color(Palette.accent),
                   style: StrokeStyle(lineWidth: lw * 1.2, lineCap: .round, lineJoin: .round))
        let c = map(trail.point(at: pace.t))
        let r = max(4.5, 7 * scale)
        let dot = Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r))
        // A hiker whose own point does not show: once it has passed a stretch in view, a small outlined marker
        // where it was last in view (the walked line ends there); else the ring/nothing below. `LookRoute.hiddenMark`.
        let seen: CGPoint? = pace.hiker == .solid || LookRoute.hiddenMark == .ring ? nil : {
            let pts = trail.points.map { LookRoute.Point(x: $0.x, y: $0.y, t: $0.t) }
            guard let m = LookRoute.lastSeen(t: pace.t, points: pts, shows: { trail.shows(CGPoint(x: $0, y: $1)) }),
                  LookRoute.marksLastSeen(passed: m.passed)
            else { return nil }
            return map(CGPoint(x: m.x, y: m.y))
        }()
        if let s = seen {
            let rs = max(3.5, 5 * scale)
            let ring = Path(ellipseIn: CGRect(x: s.x - rs, y: s.y - rs, width: 2 * rs, height: 2 * rs))
            let w = max(1.5, 2.0 * scale)
            // Same crisp dark keyline as the dashes (no blur), then a pale centre and the accent ring.
            ctx.stroke(ring, with: .color(Color(red: 0.12, green: 0.13, blue: 0.16).opacity(0.55)), lineWidth: w + 1.0)
            ctx.fill(ring, with: .color(.white.opacity(0.9)))
            ctx.stroke(ring, with: .color(Palette.accent), lineWidth: w)
            return
        }
        switch pace.hiker {
        case .solid:
            ctx.fill(dot, with: .color(Palette.accent))
            ctx.stroke(dot, with: .color(.white), lineWidth: max(1.5, 2.2 * scale))
        case .outlined:
            ctx.stroke(dot, with: .color(Palette.accent), lineWidth: max(1.5, 2.0 * scale))
        case .hidden:
            break
        }
    }
}

@MainActor
enum ImageLooks {
    /// The bundled `looks` folder, if any.
    static let root: URL? = Bundle.main.url(forResource: "looks", withExtension: nil)

    /// Manifests of every bundled image look, in `order`.
    static let manifests: [LookManifest] = {
        guard let root, let dirs = try? FileManager.default.contentsOfDirectory(at: root, includingPropertiesForKeys: nil) else { return [] }
        var out: [LookManifest] = []
        for d in dirs {
            guard let data = try? Data(contentsOf: d.appendingPathComponent("look.json")),
                  var m = try? JSONDecoder().decode(LookManifest.self, from: data),
                  LookManifestFile.parse(data) != nil else { continue }
            m.id = d.lastPathComponent
            out.append(m)
        }
        return out.sorted { ($0.order ?? 100, $0.id) < ($1.order ?? 100, $1.id) }
    }()

    static func manifest(_ id: String) -> LookManifest? { manifests.first { $0.id == id } }

    private static var phaseCache: [String: LookPhases?] = [:]
    private static var imageCache: [URL: CGImage] = [:]
    private static var imageOrder: [URL] = []

    /// The phases for a catalog peak in a look, or nil when the peak has fewer than two images there.
    static func phases(look id: String, mountain: Mountain) -> LookPhases? {
        guard !mountain.custom, let root, let look = manifest(id) else { return nil }
        let key = id + "/" + mountain.id
        if let hit = phaseCache[key] { return hit }
        var found: [Double: URL] = [:]
        let dir = root.appendingPathComponent(id).appendingPathComponent(mountain.id)
        for f in (try? FileManager.default.contentsOfDirectory(at: dir, includingPropertiesForKeys: nil)) ?? [] {
            let name = f.deletingPathExtension().lastPathComponent
            let ext = f.pathExtension.lowercased()
            guard name.hasPrefix("h"), ext == "jpg" || ext == "png", let h = Double(name.dropFirst()) else { continue }
            if found[h] == nil || ext == "jpg" { found[h] = f }
        }
        let result = found.count >= 2
            ? LookPhases(look: look, phases: found.keys.sorted().map { ($0, found[$0]!) }, trail: LookTrail.load(dir: dir),
                         layered: LayeredLooks.load(dir: dir), dir: dir)
            : nil
        phaseCache[key] = result
        return result
    }

    private static var skylineCache: [URL: [CGFloat]] = [:]

    /// The picture's skyline: per image column (1280), the first row (image px) where the colour jumps from
    /// the sky above and stays changed for 3 more rows (land, moon or cloud; stars and birds do not count).
    /// A route drawn by the app projection is clipped below it, so it never crosses the picture's sky.
    static func skyline(_ url: URL) -> [CGFloat]? {
        if let hit = skylineCache[url] { return hit }
        guard let img = image(url) else { return nil }
        let w = 320, h = 205
        var px = [UInt8](repeating: 0, count: w * h * 4)
        guard let cs = CGColorSpace(name: CGColorSpace.sRGB),
              let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: cs,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { return nil }
        ctx.interpolationQuality = .high
        ctx.draw(img, in: CGRect(x: 0, y: 0, width: w, height: h))
        func d(_ a: Int, _ b: Int) -> Int {
            abs(Int(px[a]) - Int(px[b])) + abs(Int(px[a + 1]) - Int(px[b + 1])) + abs(Int(px[a + 2]) - Int(px[b + 2]))
        }
        var cols = [CGFloat](repeating: 820, count: w)
        for x in 0..<w {
            var y = 1
            while y + 8 < h {
                let prev = ((y - 1) * w + x) * 4
                // Land holds for 8 more rows (32 image px); a star, bird or dash of haze does not.
                if d((y * w + x) * 4, prev) > 36, (2...8).allSatisfy({ d(((y + $0) * w + x) * 4, prev) > 36 }) {
                    cols[x] = CGFloat(y) * 4
                    break
                }
                y += 1
            }
        }
        skylineCache[url] = cols
        return cols
    }

    /// Decoded image, kept for the few most recent files.
    static func image(_ url: URL) -> CGImage? {
        if let hit = imageCache[url] { return hit }
        guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
              let img = CGImageSourceCreateImageAtIndex(src, 0, [kCGImageSourceShouldCacheImmediately: true] as CFDictionary)
        else { return nil }
        imageCache[url] = img
        imageOrder.append(url)
        if imageOrder.count > 8 { imageCache[imageOrder.removeFirst()] = nil }
        return img
    }

    /// Which two phases show at in-game `hour` and the weight of the second (0 = only the first).
    /// Each phase holds from its hour until `fade` hours before the next one, then crossfades into it.
    nonisolated static func blend(hour: Double, phases hours: [Double], fade: Double = 1.5) -> (a: Int, b: Int, t: Double) {
        guard hours.count > 1 else { return (0, 0, 0) }
        let h = (hour.truncatingRemainder(dividingBy: 24) + 24).truncatingRemainder(dividingBy: 24)
        // The phase in force: the last one whose hour is <= h (wrapping to the last of the day).
        var i = hours.count - 1
        for (k, ph) in hours.enumerated() where ph <= h { i = k }
        let j = (i + 1) % hours.count
        var next = hours[j]
        if next <= hours[i] { next += 24 }
        var hh = h
        if hh < hours[i] { hh += 24 }
        let span = next - hours[i]
        let f = min(fade, span / 2)
        let t = max(0, min(1, (hh - (next - f)) / f))
        return (i, j, t * t * (3 - 2 * t))
    }
}

/// The 1280 x 820 app crop's frame rect for a mountain (SceneBuilder.viewport at 0.66).
func appCropRect(_ m: Mountain) -> CGRect {
    SceneBuilder.viewport(for: CGSize(width: 1280, height: 820), summit: CGPoint(x: m.summit.x, y: m.summit.y), focusX: 0.66)
}

struct ImageLookView: View {
    var mountain: Mountain
    var look: LookPhases
    /// In-game hour (picks and blends the phase images).
    var hour: Double
    /// The scene's trail (frame units) when the look shares the app projection; nil draws no route.
    var trail: TrailModel?
    /// Climb progress 0...1 when the route shows; with a look's own `trail.json` the route is drawn from it.
    var progress: Double? = nil
    var focusX: CGFloat?

    var body: some View {
        GeometryReader { geo in
            let crop = appCropRect(mountain)
            let imgW = 1280.0, imgH = 820.0
            let k = max(geo.size.width / imgW, geo.size.height / imgH)
            let drawn = CGSize(width: imgW * k, height: imgH * k)
            let unit = imgW / crop.width   // image px per frame unit
            let summitX = (mountain.summit.x - crop.minX) * unit * k
            let fx = focusX ?? 0.5
            let ox = min(0, max(geo.size.width - drawn.width, fx * geo.size.width - summitX))
            let oy = geo.size.height - drawn.height
            let b = ImageLooks.blend(hour: hour, phases: look.phases.map(\.hour))
            ZStack(alignment: .topLeading) {
                phaseImage(look.phases[b.a].url, drawn: drawn, at: CGPoint(x: ox, y: oy))
                if b.t > 0.001 {
                    phaseImage(look.phases[b.b].url, drawn: drawn, at: CGPoint(x: ox, y: oy)).opacity(b.t)
                }
                if let lt = look.trail, let p0 = progress {
                    // The method's own route (image px), hidden where its mask says nearer ground covers it.
                    let mapImg: (CGPoint) -> CGPoint = { CGPoint(x: ox + $0.x * k, y: oy + $0.y * k) }
                    // Cut by the mask in geometry (LookTrail.shownRuns): a view-level luminance mask was not
                    // applied in the app (walked lines crossed nearer land where the mask is black). Progress
                    // walks the whole route by its real t (LookRouteInk / LookTrail.pacedWhole).
                    ImageTrailOverlay(trail: lt, progress: p0, map: mapImg, scale: unit * k)
                } else if let trail {
                    TrailOverlay(trail: trail, map: { x, y in
                        CGPoint(x: ox + (x - crop.minX) * unit * k, y: oy + (y - crop.minY) * unit * k)
                    }, scale: unit * k)
                    .mask {
                        // Grounded: the projected route only shows below the picture's own skyline.
                        if let sky = ImageLooks.skyline(look.phases[b.a].url) {
                            Path { p in
                                p.move(to: CGPoint(x: ox, y: oy + drawn.height))
                                for (i, y) in sky.enumerated() {
                                    let x0 = ox + CGFloat(i) * 4 * k
                                    p.addLine(to: CGPoint(x: x0, y: oy + (y + 4) * k))
                                    p.addLine(to: CGPoint(x: x0 + 4 * k, y: oy + (y + 4) * k))
                                }
                                p.addLine(to: CGPoint(x: ox + drawn.width, y: oy + drawn.height))
                                p.closeSubpath()
                            }
                            .fill(Color.white)
                        } else {
                            Color.white
                        }
                    }
                }
            }
            .frame(width: geo.size.width, height: geo.size.height, alignment: .topLeading)
            .clipped()
        }
    }

    @ViewBuilder
    private func phaseImage(_ url: URL, drawn: CGSize, at o: CGPoint) -> some View {
        if let img = ImageLooks.image(url) {
            Image(decorative: img, scale: 1)
                .resizable()
                .interpolation(.high)
                .frame(width: drawn.width, height: drawn.height)
                .offset(x: o.x, y: o.y)
        } else {
            Color.black
        }
    }
}

/// The route from a look's own `trail.json` (image px): dashed ahead, the walked part (t <= progress) in the
/// accent. Masked by the caller with the look's `trail-mask.png`.
private struct ImageTrailOverlay: View {
    var trail: LookTrail
    var progress: Double
    var map: (CGPoint) -> CGPoint
    var scale: CGFloat

    var body: some View {
        Canvas(rendersAsynchronously: false) { ctx, _ in
            LookRouteInk.draw(&ctx, trail: trail, progress: progress, map: map, scale: scale)
        }
        .allowsHitTesting(false)
    }
}

/// The route over an image look, from the scene builder's own trail model (the same visible runs, walk pacing
/// and hiker the Colour Block look draws, so stretches cut by `routeFrom` or hidden by ridges stay hidden):
/// dashed ahead, the walked part in the accent, the hiker on top.
private struct TrailOverlay: View {
    var trail: TrailModel
    var map: (Double, Double) -> CGPoint
    var scale: CGFloat

    var body: some View {
        Canvas(rendersAsynchronously: false) { ctx, _ in
            let pts = trail.points
            guard pts.count > 1 else { return }
            let lw = max(1.4, 2.0 * scale)
            func runs(_ upto: Double) -> Path {
                var p = Path()
                for r in TrailModel.visibleRuns(pts, upto: upto) where r.count > 1 {
                    p.addLines(r.map { map(Double($0.x), Double($0.y)) })
                }
                return p
            }
            ctx.stroke(runs(1.01), with: .color(.white.opacity(0.78)),
                       style: StrokeStyle(lineWidth: lw, lineCap: .round, lineJoin: .round, dash: [lw * 1.6, lw * 2.2]))
            ctx.stroke(runs(trail.progress), with: .color(Palette.accent),
                       style: StrokeStyle(lineWidth: lw * 1.2, lineCap: .round, lineJoin: .round))
            guard let h = trail.hiker, trail.hikerVisible else { return }
            let c = map(Double(h.x), Double(h.y))
            let r = max(4.5, 7 * scale)
            let dot = Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r))
            ctx.fill(dot, with: .color(Palette.accent))
            ctx.stroke(dot, with: .color(.white), lineWidth: max(1.5, 2.2 * scale))
        }
        .allowsHitTesting(false)
    }
}
