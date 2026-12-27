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
}

/// One peak's images in one look: (in-game hour, file), sorted by hour.
nonisolated struct LookPhases: Sendable {
    var look: LookManifest
    var phases: [(hour: Double, url: URL)]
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
                  var m = try? JSONDecoder().decode(LookManifest.self, from: data) else { continue }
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
        let result = found.count >= 2 ? LookPhases(look: look, phases: found.keys.sorted().map { ($0, found[$0]!) }) : nil
        phaseCache[key] = result
        return result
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
private func appCropRect(_ m: Mountain) -> CGRect {
    SceneBuilder.viewport(for: CGSize(width: 1280, height: 820), summit: CGPoint(x: m.summit.x, y: m.summit.y), focusX: 0.66)
}

struct ImageLookView: View {
    var mountain: Mountain
    var look: LookPhases
    /// In-game hour (picks and blends the phase images).
    var hour: Double
    /// Climb progress for the route and hiker; nil hides them.
    var progress: Double?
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
                if let p = progress, look.look.projection ?? false {
                    TrailOverlay(mountain: mountain, progress: p, map: { x, y in
                        CGPoint(x: ox + (x - crop.minX) * unit * k, y: oy + (y - crop.minY) * unit * k)
                    }, scale: unit * k)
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

/// The route over an image look: dashed ahead, the walked part in the accent, the hiker ring on top.
private struct TrailOverlay: View {
    var mountain: Mountain
    var progress: Double
    var map: (Double, Double) -> CGPoint
    var scale: CGFloat

    var body: some View {
        Canvas(rendersAsynchronously: false) { ctx, _ in
            let pts = mountain.trail.points
            guard pts.count > 1 else { return }
            let lw = max(1.4, 2.4 * scale)
            // Ahead: only stretches the data marks visible from the viewpoint.
            var ahead = Path()
            var open = false
            for p in pts {
                let q = map(p.x, p.y)
                if p.visible { if open { ahead.addLine(to: q) } else { ahead.move(to: q); open = true } } else { open = false }
            }
            ctx.stroke(ahead, with: .color(.white.opacity(0.78)),
                       style: StrokeStyle(lineWidth: lw, lineCap: .round, lineJoin: .round, dash: [lw * 1.6, lw * 2.2]))
            guard let pos = mountain.trail.position(at: progress) else { return }
            var walked = Path()
            open = false
            for p in pts where p.t <= progress {
                let q = map(p.x, p.y)
                if p.visible { if open { walked.addLine(to: q) } else { walked.move(to: q); open = true } } else { open = false }
            }
            if open, pos.visible { walked.addLine(to: map(pos.x, pos.y)) }
            ctx.stroke(walked, with: .color(Palette.accent), style: StrokeStyle(lineWidth: lw * 1.15, lineCap: .round, lineJoin: .round))
            let c = map(pos.x, pos.y)
            let r = max(4.5, 7 * scale)
            let dot = Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r))
            if pos.visible {
                ctx.fill(dot, with: .color(Palette.accent))
                ctx.stroke(dot, with: .color(.white), lineWidth: max(1.5, 2.2 * scale))
            } else {
                ctx.stroke(dot, with: .color(Palette.accent), lineWidth: max(1.5, 2.2 * scale))
            }
        }
        .allowsHitTesting(false)
    }
}
