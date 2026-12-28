import AppKit
import Observation
import SummitCore
import SummitScene
import SwiftUI

// summit-looks/2 playback (docs/looks-format.md): a peak folder with `layers.json` is played as still
// layers (decoded once per phase as CGImages) plus moving sprites whose motion comes from
// `LookMaths.draws` (SummitCore; the same maths as tools/looks/layers.py's GIF preview). The route and
// hiker are drawn at the `route` slot, so nearer layers hide them; the hiker is paced along the stretches
// no nearer layer covers (a mask made from those layers' alpha). Phases crossfade by the in-game hour on the
// v1 ring. Motion ticks at <= 30 fps and stops when the view is gone, the app is inactive or every window
// is hidden/minimised; with Reduce Motion the scene is drawn still at t = 0.

@MainActor
enum LayeredLooks {
    /// Parsed `layers.json` for a peak folder, nil when absent or invalid (the v1 stills then play).
    static func load(dir: URL) -> LayeredLook? {
        let url = dir.appendingPathComponent("layers.json")
        guard let data = try? Data(contentsOf: url) else { return nil }
        do { return try LayeredLook.parse(data).clearingTitle() } catch {
            print("looks: \(url.path): \(error)")
            return nil
        }
    }

    /// Decoded images of one phase (file -> image), plus the pre-composed still runs.
    final class PhaseImages {
        var images: [String: CGImage] = [:]
        var bytes = 0
        /// `LayeredLook.staticRuns` with > 1 layer drawn once into one image: first layer index -> (image,
        /// canvas rect); the run's other layers are in `skip`.
        var runs: [Int: (image: CGImage, rect: CGRect)] = [:]
        var skip: Set<Int> = []
    }

    /// Snapshot-only SUMMIT_NO_PRECOMPOSE=1 draws every still layer each frame (for before/after timing).
    static let precompose = ProcessInfo.processInfo.environment["SUMMIT_NO_PRECOMPOSE"] == nil

    /// Only the phases on screen stay decoded: at most two (the pair being crossfaded).
    private static var cache: [String: PhaseImages] = [:]
    private static var order: [String] = []
    static let maxPhases = 2

    static func images(dir: URL, look: LayeredLook, phase key: String, fallbackRoute: Bool = false) -> PhaseImages {
        let id = dir.path + "#" + key + (fallbackRoute ? "#r" : "")
        if let hit = cache[id] {
            order.removeAll { $0 == id }; order.append(id)
            return hit
        }
        let out = PhaseImages()
        var files: [String] = []
        for item in look.drawOrder(key) {
            switch item {
            case .layer(let l): files.append(l.file)
            case .sprite(let s): files += s.frames
            case .route: break
            }
        }
        for f in files where out.images[f] == nil {
            let url = dir.appendingPathComponent(f)
            guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
                  let img = CGImageSourceCreateImageAtIndex(src, 0, [kCGImageSourceShouldCacheImmediately: true] as CFDictionary)
            else { continue }
            out.images[f] = img
            out.bytes += img.width * img.height * 4
        }
        if precompose, let ph = look.phases[key] {
            composeRuns(out, layers: ph.layers, runs: look.staticRuns(key, fallbackRoute: fallbackRoute),
                        spriteFiles: (ph.sprites ?? []).flatMap(\.frames))
        }
        cache[id] = out
        order.append(id)
        while order.count > maxPhases { cache[order.removeFirst()] = nil }
        return out
    }

    /// Decoded bytes held now (all cached phases).
    static var decodedBytes: Int { cache.values.reduce(0) { $0 + $1.bytes } }

    /// Draw each still run of > 1 layer once into one image over the run's bounding box (canvas px), and drop
    /// the run's single layer images (a layer file used elsewhere, e.g. as a sprite frame, is kept).
    private static func composeRuns(_ out: PhaseImages, layers: [LayeredLook.Layer], runs: [[Int]], spriteFiles: [String]) {
        for run in runs where run.count > 1 {
            let ls = run.map { layers[$0] }
            guard ls.allSatisfy({ out.images[$0.file] != nil }) else { continue }
            let box = ls.map { CGRect(x: $0.x, y: $0.y, width: $0.w, height: $0.h) }.reduce(CGRect.null) { $0.union($1) }
                .integral
            let w = Int(box.width), h = Int(box.height)
            guard w > 0, h > 0, let cs = CGColorSpace(name: CGColorSpace.sRGB),
                  let ctx = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8, bytesPerRow: 0, space: cs,
                                      bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) else { continue }
            ctx.interpolationQuality = .high
            for l in ls {
                // CG's origin is bottom-left; canvas y runs down.
                ctx.draw(out.images[l.file]!, in: CGRect(x: l.x - box.minX, y: box.maxY - (l.y + l.h), width: l.w, height: l.h))
            }
            guard let img = ctx.makeImage() else { continue }
            out.runs[run[0]] = (img, box)
            out.bytes += w * h * 4
            for i in run.dropFirst() { out.skip.insert(i) }
        }
        // Free the single images no longer drawn (layers only inside a composed run; sprite frames stay).
        var used = Set<String>(spriteFiles)
        for (i, l) in layers.enumerated() where out.runs[i] == nil && !out.skip.contains(i) { used.insert(l.file) }
        let composed = Set(out.runs.keys).union(out.skip).map { layers[$0].file }
        for f in Set(composed) where !used.contains(f) {
            guard let img = out.images[f] else { continue }
            out.bytes -= img.width * img.height * 4
            out.images[f] = nil
        }
    }

    private static var trailCache: [String: LookTrail] = [:]

    /// The route as a LookTrail in 1280 x 820 image px, masked where the layers above its slot (in the
    /// noon phase, else the first) cover it, so the hiker is paced along the stretches in view. Without a
    /// `route` in layers.json, `fallback` (the look's v1 `trail.json`, or the app's projected route) is used at
    /// `LayeredLook.defaultSlot`, keeping its own mask too.
    static func trail(dir: URL, look: LayeredLook, fallback: () -> LookTrail? = { nil }) -> LookTrail? {
        if let hit = trailCache[dir.path] { return hit }
        var t: LookTrail
        if let r = look.route {
            let pts = r.points.filter { $0.count >= 3 }.map { (x: $0[0] / 2, y: $0[1] / 2, t: $0[2]) }
            guard pts.count > 1 else { return nil }
            t = LookTrail(points: pts)
        } else {
            guard let f = fallback() else { return nil }
            t = f
        }
        let key = look.phases["h12.00"] != nil ? "h12.00" : (look.phaseKeys.first ?? "")
        if let ph = look.phases[key], let slotName = look.routeSlot(key, fallback: true),
           let slot = ph.layers.firstIndex(where: { $0.name == slotName }) {
            let w = 1280, h = 820
            var px = [UInt8](repeating: 0, count: w * h * 4)
            if let cs = CGColorSpace(name: CGColorSpace.sRGB),
               let ctx = CGContext(data: &px, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w * 4, space: cs,
                                   bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue) {
                for l in ph.layers[(slot + 1)...] {
                    let url = dir.appendingPathComponent(l.file)
                    guard let src = CGImageSourceCreateWithURL(url as CFURL, nil),
                          let img = CGImageSourceCreateImageAtIndex(src, 0, nil) else { continue }
                    // CG's origin is bottom-left; memory row 0 is the top row.
                    ctx.draw(img, in: CGRect(x: l.x / 2, y: Double(h) - (l.y + l.h) / 2, width: l.w / 2, height: l.h / 2))
                }
                let own = t.maskGrey
                t.maskGrey = (0..<(w * h)).map { i in
                    px[i * 4 + 3] >= 128 ? 0 : (own.map { $0[i] } ?? 255)
                }
            }
        }
        trailCache[dir.path] = t
        return t
    }

    /// The app's projected route (frame units, at the 1280 x 820 crop) as a LookTrail in image px; the
    /// stretches the scene builder hides (behind ridges or art) are cut out through the mask.
    /// `sky` (the picture's skyline per 4 image px column, `ImageLooks.skyline`) clips the route to land: no
    /// dashes over the picture's sky. Stretches left shorter than `LookRoute.minRun` image px are dropped (no
    /// route rather than a stub ending mid-air or on a roof).
    static func projected(_ trail: TrailModel, crop: CGRect, sky: [CGFloat]?) -> LookTrail? {
        guard var out = projected(trail, crop: crop) else { return nil }
        guard var grey = out.maskGrey else { return out }
        let w = 1280, h = 820
        if let sky, !sky.isEmpty {
            for x in 0..<w {
                let top = min(h, max(0, Int((sky[min(sky.count - 1, x / 4)] + 4).rounded(.up))))
                for y in 0..<top { grey[y * w + x] = 0 }
            }
            out.maskGrey = grey
        }
        // Keep only stretches long enough to read as a route.
        let runs = out.shownRuns().map { $0.map { (x: Double($0.x), y: Double($0.y)) } }
        let keep = LookRoute.longRuns(runs, minLength: LookRoute.minRun)
        guard !keep.isEmpty else { return nil }
        if keep.count < runs.count {
            var kept = [UInt8](repeating: 0, count: w * h)
            if let ctx = CGContext(data: &kept, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                                   space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue) {
                ctx.translateBy(x: 0, y: CGFloat(h)); ctx.scaleBy(x: 1, y: -1)
                ctx.setStrokeColor(gray: 1, alpha: 1)
                ctx.setLineWidth(6); ctx.setLineCap(.round); ctx.setLineJoin(.round)
                for r in keep {
                    ctx.move(to: CGPoint(x: r[0].x, y: r[0].y))
                    for p in r.dropFirst() { ctx.addLine(to: CGPoint(x: p.x, y: p.y)) }
                }
                ctx.strokePath()
            }
            out.maskGrey = zip(kept, grey).map { min($0, $1) }
        }
        return out
    }

    static func projected(_ trail: TrailModel, crop: CGRect) -> LookTrail? {
        let unit = 1280.0 / crop.width
        let pts = trail.points.map { (x: Double(($0.point.x - crop.minX) * unit), y: Double(($0.point.y - crop.minY) * unit), t: $0.t) }
        guard pts.count > 1 else { return nil }
        var out = LookTrail(points: pts)
        let w = 1280, h = 820
        var grey = [UInt8](repeating: 0, count: w * h)
        if let ctx = CGContext(data: &grey, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w,
                               space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue) {
            // Flip so path y runs down like the image rows.
            ctx.translateBy(x: 0, y: CGFloat(h)); ctx.scaleBy(x: 1, y: -1)
            ctx.setStrokeColor(gray: 1, alpha: 1)
            ctx.setLineWidth(6); ctx.setLineCap(.round); ctx.setLineJoin(.round)
            for i in pts.indices.dropFirst() where trail.points[i - 1].visible && trail.points[i].visible {
                ctx.move(to: CGPoint(x: pts[i - 1].x, y: pts[i - 1].y))
                ctx.addLine(to: CGPoint(x: pts[i].x, y: pts[i].y))
            }
            ctx.strokePath()
            out.maskGrey = grey
        }
        return out
    }
}

/// Snapshot-only clock (SUMMIT_SNAPSHOT_FRAMES): when set, every layered look plays at exactly this t.
@MainActor @Observable
final class LookClock {
    static let shared = LookClock()
    var frozen: Double? = nil
}

/// Whether any of the app's windows can be seen (not minimised, hidden or fully covered).
@MainActor @Observable
final class AppVisibility {
    static let shared = AppVisibility()
    var visible = true
    private var token: NSObjectProtocol?

    private init() {
        token = NotificationCenter.default.addObserver(forName: NSApplication.didChangeOcclusionStateNotification,
                                                       object: nil, queue: .main) { _ in
            MainActor.assumeIsolated {
                AppVisibility.shared.visible = NSApp.map { $0.occlusionState.contains(.visible) } ?? true
            }
        }
    }
}

struct LayeredLookView: View {
    var mountain: Mountain
    var look: LookPhases
    var layered: LayeredLook
    var dir: URL
    /// In-game hour (picks and blends the phases; any real, taken mod 24).
    var hour: Double
    /// Climb progress 0...1; nil draws no route.
    var progress: Double?
    var focusX: CGFloat?
    /// When the animation clock started.
    var start: Date
    var animated: Bool
    /// The route when layers.json has none: the look's v1 `trail.json` or the app's projected route.
    var fallback: () -> LookTrail? = { nil }

    @Environment(\.scenePhase) private var scenePhase
    @State private var onScreen = false

    var body: some View {
        let clock = LookClock.shared.frozen
        let running = animated && onScreen && scenePhase == .active && AppVisibility.shared.visible && clock == nil
        GeometryReader { geo in
            let crop = appCropRect(mountain)
            let k = max(geo.size.width / 1280, geo.size.height / 820)   // view pt per 1280-image px
            let drawn = CGSize(width: 1280 * k, height: 820 * k)
            let unit = 1280.0 / crop.width
            let summitX = (mountain.summit.x - crop.minX) * unit * k
            let fx = focusX ?? 0.5
            let ox = min(0, max(geo.size.width - drawn.width, fx * geo.size.width - summitX))
            let oy = geo.size.height - drawn.height
            let keys = layered.phaseKeys
            let b = LookMaths.blend(hour: hour, phases: keys.compactMap(LayeredLook.hour(ofPhase:)))
            let trail = progress != nil ? LayeredLooks.trail(dir: dir, look: layered, fallback: fallback) : nil
            let place = Placement(ox: ox, oy: oy, k: k, routeScale: unit * k)
            TimelineView(.animation(minimumInterval: 1.0 / 30, paused: !running)) { tl in
                let t = clock ?? (animated ? max(0, tl.date.timeIntervalSince(start)) : 0)
                ZStack(alignment: .topLeading) {
                    LayeredPhaseCanvas(look: layered, key: keys[b.a], dir: dir, t: t, place: place, trail: trail,
                                       progress: progress)
                    if b.t > 0.001 {
                        LayeredPhaseCanvas(look: layered, key: keys[b.b], dir: dir, t: t, place: place, trail: trail,
                                           progress: progress)
                            .opacity(b.t)
                    }
                }
            }
            .frame(width: geo.size.width, height: geo.size.height, alignment: .topLeading)
            .clipped()
        }
        .onAppear { onScreen = true }
        .onDisappear { onScreen = false }
    }
}

/// Canvas px (2560 x 1640) -> view: x * k / 2 + ox.
nonisolated struct Placement: Equatable, Sendable {
    var ox: CGFloat
    var oy: CGFloat
    /// View points per 1280-image px.
    var k: CGFloat
    /// The route's line scale (as the v1 trail overlay).
    var routeScale: CGFloat

    func rect(_ x: Double, _ y: Double, _ w: Double, _ h: Double) -> CGRect {
        CGRect(x: ox + x * k / 2, y: oy + y * k / 2, width: w * k / 2, height: h * k / 2)
    }
    func image(_ p: CGPoint) -> CGPoint { CGPoint(x: ox + p.x * k, y: oy + p.y * k) }
}

/// One phase drawn back to front at time t: layers, sprites above their layer, the route at its slot.
private struct LayeredPhaseCanvas: View {
    var look: LayeredLook
    var key: String
    var dir: URL
    var t: Double
    var place: Placement
    var trail: LookTrail?
    var progress: Double?

    var body: some View {
        let imgs = LayeredLooks.images(dir: dir, look: look, phase: key, fallbackRoute: trail != nil)
        Canvas(rendersAsynchronously: false) { ctx, _ in
            var li = -1   // index of the current layer in the phase's layers (drawOrder keeps their order)
            for item in look.drawOrder(key, fallbackRoute: trail != nil) {
                switch item {
                case .layer(let l):
                    // A pre-composed still run draws once at its first layer; its other layers are skipped.
                    li += 1
                    if imgs.skip.contains(li) { continue }
                    if let run = imgs.runs[li] {
                        ctx.draw(Image(decorative: run.image, scale: 1),
                                 in: place.rect(run.rect.minX, run.rect.minY, run.rect.width, run.rect.height))
                        continue
                    }
                    guard let img = imgs.images[l.file] else { continue }
                    ctx.draw(Image(decorative: img, scale: 1), in: place.rect(l.x, l.y, l.w, l.h))
                case .sprite(let s):
                    for d in LookMaths.draws(s, t: t) where d.alpha > 0.001 {
                        guard d.frame < s.frames.count, let img = imgs.images[s.frames[d.frame]] else { continue }
                        var c = ctx
                        c.opacity = d.alpha
                        if let src = d.src {
                            // A cell of the sprite drawn in place: clip to the cell, draw the whole sprite.
                            c.clip(to: Path(place.rect(d.x, d.y, d.w, d.h)))
                            c.draw(Image(decorative: img, scale: 1), in: place.rect(d.x - src[0], d.y - src[1], s.w, s.h))
                        } else {
                            c.draw(Image(decorative: img, scale: 1), in: place.rect(d.x, d.y, d.w, d.h))
                        }
                    }
                case .route:
                    // Dashed ahead with a keyline, the walked line, the hiker: as the v1 image looks draw it.
                    if let trail, let p0 = progress {
                        LookRouteInk.draw(&ctx, trail: trail, progress: p0, map: place.image, scale: place.routeScale)
                    }
                }
            }
        }
        .allowsHitTesting(false)
    }
}
