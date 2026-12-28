import SummitCore
import SummitPosterTheme
import SummitScene
import SwiftUI

// SceneHost: the ONE place the app draws a mountain scene.
//
// Every screen (Expedition, Atlas route panel and poster, permit, climb, summit,
// Sketch, trail-closed overlay) shows scenes through `SceneHost`. It builds a
// renderer-agnostic `SceneModel` with SummitScene and draws it with the Poster
// theme (SummitPosterTheme). A different theme (pixel art, say) would only
// replace the `MountainSceneView` calls below. If the asset library failed to
// load, a plain placeholder drawn from the mountain data is shown instead.
//
// A change of what the scene shows (another mountain, a sketch toggle, another
// set-off time or season) crossfades: the new scene fades in over the old one.
// The hiker moving along the trail never fades.

/// What the scene renderer needs from the app besides the mountain.
struct SceneLibraries {
    var library: MountainLibrary?
    var assets: AssetLibrary? = SceneLibraries.bundledAssets

    /// The designed scenery (assets/scenery, bundled as the "scenery" folder), loaded once.
    static let bundledAssets: AssetLibrary? = {
        guard let url = Bundle.main.url(forResource: "scenery", withExtension: nil) else { return nil }
        return try? AssetLibrary(directory: url)
    }()
}

private struct SceneLibrariesKey: EnvironmentKey {
    static let defaultValue = SceneLibraries(library: nil)
}

private struct SceneStyleKey: EnvironmentKey {
    static let defaultValue = SceneStyle.colourBlock
}

extension EnvironmentValues {
    var sceneLibraries: SceneLibraries {
        get { self[SceneLibrariesKey.self] }
        set { self[SceneLibrariesKey.self] = newValue }
    }

    /// The look chosen in Settings (RootView sets it from `settings.sceneStyle`).
    var sceneStyle: SceneStyle {
        get { self[SceneStyleKey.self] }
        set { self[SceneStyleKey.self] = newValue }
    }
}

struct SceneHost: View {
    /// The full mountain (a catalog peak, or a sketched one from Procedural).
    var mountain: Mountain
    /// Trail progress 0...1; the in-game clock follows it.
    var progress: Double
    /// Wall-clock time, for moving details (clouds drift).
    var now: Date = .now
    /// Where the summit should sit across the view (0...1), when the frame is wider than the view.
    var focusX: CGFloat? = nil
    var showTrail: Bool = true
    /// Shows the poster label (peak name in condensed capitals) in a corner.
    var posterLabel: Bool = false
    /// Hours added to the trail clock (a chosen set-off time); 0 = the route's real timing.
    var hourShift: Double = 0
    /// The season drawn; nil = the season of the route's real climbing date.
    var season: Season? = nil
    /// Areas (view coordinates) where no star is drawn, e.g. behind overlaid type.
    var starClearings: [CGRect] = []

    init(mountain: Mountain, progress: Double, now: Date = .now, focusX: CGFloat? = nil, showTrail: Bool = true,
         posterLabel: Bool = false, hourShift: Double = 0, season: Season? = nil, starClearings: [CGRect] = []) {
        self.mountain = mountain
        self.progress = progress
        self.now = now
        self.focusX = focusX
        self.showTrail = showTrail
        self.posterLabel = posterLabel
        self.hourShift = hourShift
        self.season = season
        self.starClearings = starClearings
    }

    /// A scene in a chosen look (set-off time and season; the season only where seasons show).
    init(mountain: Mountain, progress: Double, now: Date = .now, focusX: CGFloat? = nil, showTrail: Bool = true,
         posterLabel: Bool = false, look: SceneLook, starClearings: [CGRect] = []) {
        self.init(mountain: mountain, progress: progress, now: now, focusX: focusX, showTrail: showTrail,
                  posterLabel: posterLabel, hourShift: look.hourShift(for: mountain), season: look.season(for: mountain),
                  starClearings: starClearings)
    }

    /// The scene without the stars that fall in `starClearings` (nothing else changes).
    private func clearingStars(_ scene: SceneModel, size: CGSize) -> SceneModel {
        guard !starClearings.isEmpty, !scene.stars.isEmpty, scene.viewport.width > 0 else { return scene }
        let k = size.width / scene.viewport.width
        var s = scene
        s.stars.removeAll { star in
            let p = CGPoint(x: (star.point.x - scene.viewport.minX) * k, y: (star.point.y - scene.viewport.minY) * k)
            return starClearings.contains { $0.contains(p) }
        }
        return s
    }

    /// Part of the scene view's identity: a new clearing means a fresh renderer.
    private var clearingKey: String {
        starClearings.map { "\(Int($0.minX)),\(Int($0.minY)),\(Int($0.width)),\(Int($0.height))" }.joined(separator: ";")
    }

    @Environment(\.sceneLibraries) private var libs
    @Environment(\.sceneStyle) private var style
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var memo = SceneHostMemo()
    @State private var start = Date()
    /// Bumped when a crossfade ends, so the old scene is dropped.
    @State private var fadeDone = 0

    /// Snapshot-only: `SUMMIT_SNAPSHOT_HOUR=<h>` with `--snapshot` shifts every scene so its in-game hour is h.
    static let snapshotHour: Double? = {
        guard CommandLine.arguments.contains("--snapshot") else { return nil }
        return ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_HOUR"].flatMap(Double.init)
    }()

    var body: some View {
        if let h = Self.snapshotHour {
            var copy = self
            copy.hourShift = h - mountain.trail.hour(at: max(0, min(1, progress)))
            return AnyView(copy.content)
        }
        return AnyView(content)
    }

    @ViewBuilder
    private var content: some View {
        let _ = fadeDone
        ZStack {
        Group {
            if style != .colourBlock, style != .pixel, let images = ImageLooks.phases(look: style.rawValue, mountain: mountain),
               let layered = images.layered, let dir = images.dir {
                // A layered, animated look (summit-looks/2): layers + moving sprites, the route at its slot.
                LayeredLookView(mountain: mountain, look: images, layered: layered, dir: dir,
                                hour: mountain.trail.hour(at: max(0, min(1, progress))) + hourShift,
                                progress: showTrail ? max(0, min(1, progress)) : nil, focusX: focusX,
                                start: start, animated: !reduceMotion,
                                fallback: {
                                    // No route in layers.json: the look's v1 trail.json, else the app's projection.
                                    if let lt = images.trail { return lt }
                                    guard let tm = libs.assets.flatMap({ memo.scene(mountain: mountain, library: libs.library,
                                                                                     assets: $0, progress: progress,
                                                                                     size: CGSize(width: 1280, height: 820),
                                                                                     focusX: 0.66, hourShift: hourShift,
                                                                                     season: season, fades: false)?.trail })
                                    else { return nil }
                                    // Clipped to the picture's land (no dashes over its sky); stubs are dropped.
                                    let noon = images.phases.min { abs($0.hour - 12) < abs($1.hour - 12) }?.url
                                    return LayeredLooks.projected(tm, crop: appCropRect(mountain),
                                                                  sky: noon.flatMap { ImageLooks.skyline($0) })
                                })
                    .overlay(alignment: .topTrailing) {
                        if posterLabel {
                            Text(mountain.name.uppercased())
                                .font(Typo.display(22))
                                .tracking(2)
                                .foregroundStyle(.white.opacity(0.92))
                                .padding(.top, 26).padding(.trailing, 28)
                        }
                    }
            } else if style != .colourBlock, style != .pixel, let images = ImageLooks.phases(look: style.rawValue, mountain: mountain) {
                // An image look (assets/looks), where the peak has images; every other peak keeps the block look.
                // The route comes from the scene builder at the images' own crop (1280 x 820, summit at 0.66), so it
                // matches the Colour Block trail; only looks that share the app projection draw it.
                let trail: TrailModel? = (showTrail && images.look.projection == true)
                    ? libs.assets.flatMap { memo.scene(mountain: mountain, library: libs.library, assets: $0, progress: progress,
                                                       size: CGSize(width: 1280, height: 820), focusX: 0.66,
                                                       hourShift: hourShift, season: season, fades: false)?.trail }
                    : nil
                ImageLookView(mountain: mountain, look: images,
                              hour: mountain.trail.hour(at: max(0, min(1, progress))) + hourShift,
                              trail: trail, progress: showTrail ? max(0, min(1, progress)) : nil, focusX: focusX)
                    .overlay(alignment: .topTrailing) {
                        if posterLabel {
                            Text(mountain.name.uppercased())
                                .font(Typo.display(22))
                                .tracking(2)
                                .foregroundStyle(.white.opacity(0.92))
                                .padding(.top, 26).padding(.trailing, 28)
                        }
                    }
            } else if style == .pixel, let pixel = PixelLook.scene(for: mountain, library: libs.library) {
                // The Pixel look, where the peak has a layer folder; every other peak keeps the block look.
                PixelSceneView(scene: pixel, hour: mountain.trail.hour(at: max(0, min(1, progress))) + hourShift,
                               progress: showTrail ? max(0, min(1, progress)) : nil,
                               focusX: focusX, start: start, animated: !reduceMotion)
                    .overlay(alignment: .topTrailing) {
                        if posterLabel {
                            Text(mountain.name.uppercased())
                                .font(Typo.display(22))
                                .tracking(2)
                                .foregroundStyle(.white.opacity(0.92))
                                .padding(.top, 26).padding(.trailing, 28)
                        }
                    }
            } else if let assets = libs.assets {
                GeometryReader { geo in
                    if let scene = memo.scene(mountain: mountain, library: libs.library, assets: assets, progress: progress,
                                              size: geo.size, focusX: focusX, hourShift: hourShift, season: season,
                                              fades: !reduceMotion) {
                        let fadeStart = memo.fadeStart
                        TimelineView(.animation(minimumInterval: 1.0 / 30, paused: fadeStart == nil)) { tl in
                            let a = memo.fadeAlpha(at: tl.date)
                            ZStack {
                                if let under = memo.under, a < 1 {
                                    MountainSceneView(scene: clearingStars(under, size: geo.size), assets: assets, animated: true, showsTrail: showTrail, start: start)
                                        .id("\(memo.underID)|\(clearingKey)")
                                }
                                // A new content id means a new view (and a fresh renderer and layer cache):
                                // the theme's renderer cache only keys on the peak id, hour and progress.
                                MountainSceneView(scene: clearingStars(scene, size: geo.size), assets: assets, animated: true, showsTrail: showTrail, start: start)
                                    .id("\(memo.contentID)|\(clearingKey)")
                                    .opacity(a)
                            }
                        }
                        .task(id: fadeStart) {
                            guard fadeStart != nil else { return }
                            try? await Task.sleep(for: .seconds(SceneHostMemo.fadeDuration + 0.05))
                            guard !Task.isCancelled else { return }
                            memo.endFade()
                            fadeDone &+= 1
                        }
                        .preference(key: SceneDiscsKey.self, value: SceneDiscsKey.discs(of: scene, size: geo.size))
                        .preference(key: SceneSummitKey.self, value: SceneSummitKey.summit(of: scene, size: geo.size))
                        .preference(key: SceneSkylineKey.self, value: SceneSkylineKey.skyline(of: scene, size: geo.size))
                        .preference(key: SceneCloudsKey.self,
                                    value: SceneCloudsKey.clouds(of: scene, assets: assets, size: geo.size,
                                                                 time: reduceMotion ? 0 : max(0, Date().timeIntervalSince(start))))
                        .overlay(alignment: .topTrailing) {
                            if posterLabel {
                                Text(mountain.name.uppercased())
                                    .font(Typo.display(max(14, min(34, geo.size.width / 28))))
                                    .tracking(2)
                                    .foregroundStyle(.white.opacity(0.92))
                                    .shadow(color: .black.opacity(0.18), radius: 1, y: 1)
                                    .padding(.top, 26).padding(.trailing, 28)
                            }
                        }
                    } else {
                        placeholder
                    }
                }
            } else {
                placeholder
            }
        }
        // Switching Settings > Look crossfades the old picture into the new one (a new id per look).
        .id(style.rawValue)
        .transition(.opacity)
        }
        .animation(reduceMotion ? nil : .easeInOut(duration: SceneHostMemo.fadeDuration), value: style.rawValue)
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(mountain.name), \(mountain.trail.name)")
    }

    private var placeholder: some View {
        PlaceholderScene(mountain: mountain, progress: progress, now: now, focusX: focusX,
                         showTrail: showTrail, posterLabel: posterLabel, hourShift: hourShift)
    }
}

/// The sun and moon discs of a scene in the view's coordinates (with a little room
/// for a low sun's halo), so overlaid type can keep clear of them.
struct SceneDiscsKey: PreferenceKey {
    static let defaultValue: [CGRect] = []
    static func reduce(value: inout [CGRect], nextValue: () -> [CGRect]) { value += nextValue() }

    static func discs(of scene: SceneModel, size: CGSize) -> [CGRect] {
        let vp = scene.viewport
        guard vp.width > 0 else { return [] }
        let k = size.width / vp.width
        return [scene.sun, scene.moon].compactMap { $0 }.map { c in
            let r = c.radius * (c.low ? 1.8 : 1.2) * k
            let x = (c.center.x - vp.minX) * k, y = (c.center.y - vp.minY) * k
            return CGRect(x: x - r, y: y - r, width: 2 * r, height: 2 * r)
        }
    }
}

/// The sky's clouds (behind and in front of the mountain) as boxes in the view's
/// coordinates at the drawn time `time` (seconds since the scene started), from each
/// cloud asset's bounds placed the way the renderer places it, so overlaid type can
/// keep clear of them. Clouds drift slowly (a few frame units a second).
struct SceneCloudsKey: PreferenceKey {
    static let defaultValue: [CGRect] = []
    static func reduce(value: inout [CGRect], nextValue: () -> [CGRect]) { value += nextValue() }

    static func clouds(of scene: SceneModel, assets: AssetLibrary, size: CGSize, time: Double) -> [CGRect] {
        let vp = scene.viewport
        guard vp.width > 0 else { return [] }
        let k = size.width / vp.width
        return (scene.backClouds + scene.frontClouds).compactMap { c in
            guard let a = assets[c.asset] else { return nil }
            // The renderer's cloud transform: translate to (x(t), anchor.y), scale (mirrored when flipped).
            let t = CGAffineTransform(translationX: c.x(at: time), y: c.anchor.y)
                .scaledBy(x: c.flip ? -c.scale : c.scale, y: c.scale)
            let drawn = a.layers.filter { $0.tone == .base || $0.tone == .line }
                .map { $0.path.cgPath.boundingBoxOfPath }.reduce(CGRect.null) { $0.union($1) }
            // The drawn silhouette (base/line paths; lit/shade layers carry big clip boxes), else the viewBox.
            let r = (drawn.isNull ? a.viewBox : drawn).applying(t)
            let v = CGRect(x: (r.minX - vp.minX) * k, y: (r.minY - vp.minY) * k, width: r.width * k, height: r.height * k)
            return v.intersects(CGRect(origin: .zero, size: size)) ? v : nil
        }
    }
}

/// The summit's point in the view's coordinates, so overlaid type can keep clear of it.
struct SceneSummitKey: PreferenceKey {
    static let defaultValue: CGPoint? = nil
    static func reduce(value: inout CGPoint?, nextValue: () -> CGPoint?) { value = nextValue() ?? value }

    static func summit(of scene: SceneModel, size: CGSize) -> CGPoint? {
        let vp = scene.viewport
        guard vp.width > 0 else { return nil }
        let k = size.width / vp.width
        let s = scene.trail.summit
        return CGPoint(x: (s.x - vp.minX) * k, y: (s.y - vp.minY) * k)
    }
}

/// The top edge of the land (every ridge line) sampled every `step` points across the
/// view, in the view's coordinates (infinity where no ridge rises), so overlaid type can
/// stay in the sky.
struct SceneSkylineKey: PreferenceKey {
    static let step: CGFloat = 8
    static let defaultValue: [CGFloat] = []
    static func reduce(value: inout [CGFloat], nextValue: () -> [CGFloat]) {
        let n = nextValue()
        if !n.isEmpty { value = n }
    }

    static func skyline(of scene: SceneModel, size: CGSize) -> [CGFloat] {
        let vp = scene.viewport
        guard vp.width > 0, size.width > 0 else { return [] }
        let k = size.width / vp.width
        let n = Int(size.width / step) + 1
        var ys = [CGFloat](repeating: .infinity, count: n)
        for ridge in scene.ridges {
            let p = ridge.points
            guard p.count > 1 else { continue }
            for i in 0..<(p.count - 1) {
                let ax = (p[i].x - vp.minX) * k, ay = (p[i].y - vp.minY) * k
                let bx = (p[i + 1].x - vp.minX) * k, by = (p[i + 1].y - vp.minY) * k
                let lo = max(0, Int((min(ax, bx) / step).rounded(.up)))
                let hi = min(n - 1, Int((max(ax, bx) / step).rounded(.down)))
                guard lo <= hi else { continue }
                for j in lo...hi {
                    let x = CGFloat(j) * step
                    let t = bx == ax ? 0 : (x - ax) / (bx - ax)
                    let y = bx == ax ? min(ay, by) : ay + (by - ay) * t
                    if y < ys[j] { ys[j] = y }
                }
            }
        }
        return ys
    }
}

/// Rebuilds the scene only when something visible changes: the mountain's
/// content (any sketch parameter or landscape), the look (set-off time, season),
/// the size, the in-game light (every 3 game minutes) or the hiker's position.
/// A change of content or look starts a short crossfade from the old scene.
final class SceneHostMemo {
    static let fadeDuration = 0.42

    private var key = ""
    private var cached: SceneModel?
    private var withLandscape: (id: String, mountain: Mountain)?
    /// Identity of what the scene shows (mountain content + look), not of the clock or size.
    private(set) var contentID = 0
    /// The previous scene while a crossfade runs.
    private(set) var under: SceneModel?
    private(set) var underID = 0
    private(set) var fadeStart: Date?

    func scene(mountain: Mountain, library: MountainLibrary?, assets: AssetLibrary, progress: Double,
               size: CGSize, focusX: CGFloat?, hourShift: Double, season: Season?, fades: Bool) -> SceneModel? {
        guard size.width > 1, size.height > 1 else { return cached }
        var hasher = Hasher()
        hasher.combine(mountain)
        hasher.combine(season)
        hasher.combine(Int((hourShift * 100).rounded()))
        let content = hasher.finalize()

        var m = mountain
        if m.landscape == nil, !m.custom, let library {
            if withLandscape?.id != m.id, let full = try? library.mountainWithLandscape(id: m.id) { withLandscape = (m.id, full) }
            if let full = withLandscape, full.id == m.id { m.landscape = full.mountain.landscape }
        }
        let p = max(0, min(1, progress))
        let hour = m.trail.hour(at: p) + hourShift
        let k = "\(content)|\(Int((hour * 20).rounded()))|\(Int((p * 2000).rounded()))|\(Int(size.width))x\(Int(size.height))|\(focusX.map { "\($0)" } ?? "-")"
        if k == key, let cached { return cached }
        let s = SceneBuilder(assets: assets).build(mountain: m, progress: p, hour: hour, season: season, size: size,
                                                   focusX: focusX)
        if content != contentID {
            if fades, let old = cached, old.size == s.size {
                under = old
                underID = contentID
                fadeStart = Date()
            }
            contentID = content
        }
        key = k
        cached = s
        return s
    }

    /// Opacity of the new scene during a crossfade (1 when none runs).
    func fadeAlpha(at date: Date) -> Double {
        guard let t0 = fadeStart, under != nil else { return 1 }
        let x = min(1, max(0, date.timeIntervalSince(t0) / Self.fadeDuration))
        return x * x * (3 - 2 * x)
    }

    func endFade() {
        guard let t0 = fadeStart, Date().timeIntervalSince(t0) >= Self.fadeDuration else { return }
        under = nil
        fadeStart = nil
    }
}

// MARK: - Placeholder renderer

/// Flat inks for one sky phase (a subset of extension/lib/palette.js KEYS).
private struct Inks {
    var sky, sky2, sun, far, mid, hero, heroShade, snow, snowShade, near, water, cloud, label: RGB
    var stars: Double

    func mixed(_ o: Inks, _ t: Double) -> Inks {
        Inks(sky: sky.mixed(o.sky, t), sky2: sky2.mixed(o.sky2, t), sun: sun.mixed(o.sun, t), far: far.mixed(o.far, t),
             mid: mid.mixed(o.mid, t), hero: hero.mixed(o.hero, t), heroShade: heroShade.mixed(o.heroShade, t),
             snow: snow.mixed(o.snow, t), snowShade: snowShade.mixed(o.snowShade, t), near: near.mixed(o.near, t),
             water: water.mixed(o.water, t), cloud: cloud.mixed(o.cloud, t), label: label.mixed(o.label, t),
             stars: stars + (o.stars - stars) * t)
    }

    static func of(_ phase: SkyPhase) -> Inks {
        switch phase {
        case .night:
            Inks(sky: RGB(0x1E2849), sky2: RGB(0x283661), sun: RGB(0xF3ECD2), far: RGB(0x303F68), mid: RGB(0x27345C),
                 hero: RGB(0x202B4E), heroShade: RGB(0x19223F), snow: RGB(0xCAD3EA), snowShade: RGB(0x8E9AC0),
                 near: RGB(0x121A33), water: RGB(0x233159), cloud: RGB(0x3C4B79), label: RGB(0xCAD3EA), stars: 1)
        case .blue:
            Inks(sky: RGB(0x34437A), sky2: RGB(0x4F5A8E), sun: RGB(0xF3ECD2), far: RGB(0x56608F), mid: RGB(0x47517F),
                 hero: RGB(0x384270), heroShade: RGB(0x2C3560), snow: RGB(0xBCC3E2), snowShade: RGB(0x868FBC),
                 near: RGB(0x1D2645), water: RGB(0x3D4979), cloud: RGB(0x636E9F), label: RGB(0xE6E7F5), stars: 0.5)
        case .dawn:
            Inks(sky: RGB(0xF6CDB0), sky2: RGB(0xF2B596), sun: RGB(0xFFF3DC), far: RGB(0xCFA1AA), mid: RGB(0xA6849C),
                 hero: RGB(0x6F5C80), heroShade: RGB(0x564872), snow: RGB(0xFBEAE1), snowShade: RGB(0xD5C0DA),
                 near: RGB(0x3E4A5E), water: RGB(0x8A8FB0), cloud: RGB(0xFDE6D8), label: RGB(0xFFF3DC), stars: 0.12)
        case .dusk:
            Inks(sky: RGB(0xF5A96E), sky2: RGB(0xEA8670), sun: RGB(0xFFE3AB), far: RGB(0xD48672), mid: RGB(0xA6677B),
                 hero: RGB(0x714D70), heroShade: RGB(0x593D5F), snow: RGB(0xFFDAC4), snowShade: RGB(0xD2A4B6),
                 near: RGB(0x3B304B), water: RGB(0x9C6B7A), cloud: RGB(0xFFCFAA), label: RGB(0xFFE3AB), stars: 0.18)
        case .goldenAM:
            Inks(sky: RGB(0xA7CDE2), sky2: RGB(0xE3DFD8), sun: RGB(0xFFF5E2), far: RGB(0xBBB9C8), mid: RGB(0x9196AE),
                 hero: RGB(0x5C6886), heroShade: RGB(0x474F70), snow: RGB(0xFFF7EF), snowShade: RGB(0xD5D1E5),
                 near: RGB(0x355747), water: RGB(0x7298B1), cloud: RGB(0xFFF7F1), label: RGB(0xFFFAF2), stars: 0)
        case .goldenPM:
            Inks(sky: RGB(0xA1CBE0), sky2: RGB(0xE0DCCB), sun: RGB(0xFFF0C8), far: RGB(0xBCB7B8), mid: RGB(0x9196A3),
                 hero: RGB(0x5D6A80), heroShade: RGB(0x48536A), snow: RGB(0xFFF4E2), snowShade: RGB(0xD9CFDC),
                 near: RGB(0x3A5A49), water: RGB(0x6F97AA), cloud: RGB(0xFFF6E6), label: RGB(0xFFF8EA), stars: 0)
        case .day:
            Inks(sky: RGB(0xB4DBE6), sky2: RGB(0xD4EBEE), sun: RGB(0xFFF7DA), far: RGB(0xA4C6CC), mid: RGB(0x77A0AA),
                 hero: RGB(0x53727F), heroShade: RGB(0x405D6A), snow: RGB(0xFFFFFF), snowShade: RGB(0xD4E4EA),
                 near: RGB(0x2F5B4D), water: RGB(0x5F99AA), cloud: RGB(0xFFFFFF), label: RGB(0xFFFFFF), stars: 0)
        }
    }

    static func of(_ sky: SkyState) -> Inks {
        let a = of(sky.from)
        guard sky.from != sky.to else { return a }
        return a.mixed(of(sky.to), sky.blend)
    }
}

private struct PlaceholderScene: View {
    var mountain: Mountain
    var progress: Double
    var now: Date
    var focusX: CGFloat?
    var showTrail: Bool
    var posterLabel: Bool
    var hourShift: Double = 0

    private static let frameW: CGFloat = 1600
    private static let frameH: CGFloat = 900

    var body: some View {
        Canvas(rendersAsynchronously: false) { ctx, size in
            draw(&ctx, size)
        }
    }

    private func draw(_ ctx: inout GraphicsContext, _ size: CGSize) {
        let m = mountain
        let hour = m.trail.hour(at: progress) + hourShift
        let sky = SkyState(mountain: m, hour: hour)
        let ink = Inks.of(sky)

        // Aspect-fill the 1600x900 frame, keeping the summit near `focusX`.
        let s = max(size.width / Self.frameW, size.height / Self.frameH)
        let drawnW = Self.frameW * s
        var ox = (size.width - drawnW) / 2
        if let fx = focusX {
            ox = fx * size.width - CGFloat(m.summit.x) * s
            ox = min(0, max(size.width - drawnW, ox))
        }
        let oy = size.height - Self.frameH * s
        func pt(_ x: Double, _ y: Double) -> CGPoint { CGPoint(x: ox + CGFloat(x) * s, y: oy + CGFloat(y) * s) }

        // Sky: four flat bands, sky2 at the horizon.
        let horizon = m.projection.horizonY
        let bands = 4
        for i in 0..<bands {
            let t = Double(i) / Double(bands - 1)
            let y0 = horizon * Double(i) / Double(bands) - (i == 0 ? 2000 : 0)
            let y1 = horizon * Double(i + 1) / Double(bands) + 1
            let r = CGRect(x: 0, y: pt(0, y0).y, width: size.width, height: pt(0, y1).y - pt(0, y0).y)
            ctx.fill(Path(r), with: .color(ink.sky.mixed(ink.sky2, t * t).color))
        }
        ctx.fill(Path(CGRect(x: 0, y: pt(0, horizon).y, width: size.width, height: size.height)), with: .color(ink.sky2.color))

        // Stars at night (seeded, fixed positions).
        if ink.stars > 0.05 {
            var seed: UInt32 = 0x9E3779B9 &* UInt32(truncatingIfNeeded: m.id.hashValueStable)
            for _ in 0..<70 {
                seed = seed &* 1664525 &+ 1013904223
                let x = Double(seed % 1600)
                seed = seed &* 1664525 &+ 1013904223
                let y = Double(seed % UInt32(max(1, horizon - 120)))
                let p = pt(x, y)
                let r: CGFloat = seed % 3 == 0 ? 1.6 : 1.0
                ctx.fill(Path(CGRect(x: p.x, y: p.y, width: r, height: r)), with: .color(Color.white.opacity(0.75 * ink.stars)))
            }
        }

        // Sun or moon on the projection (azimuth/elevation).
        let proj = m.projection
        var dAz = sky.sunAzimuth - proj.azimuth
        while dAz > 180 { dAz -= 360 }
        while dAz < -180 { dAz += 360 }
        if sky.sunElevation > -3, abs(dAz) < proj.fov {
            let c = pt(800 + dAz * proj.pxPerDegX, horizon - sky.sunElevation * proj.pxPerDegY)
            let r = 30 * s
            ctx.fill(Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r)), with: .color(ink.sun.color))
        } else if sky.night > 0.4 {
            let c = pt(1240, 150)
            let r = 22 * s
            ctx.fill(Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r)), with: .color(ink.sun.color))
            ctx.fill(Path(ellipseIn: CGRect(x: c.x - r * 0.45, y: c.y - r * 1.05, width: 2 * r, height: 2 * r)),
                     with: .color(ink.sky.color))
        }

        // Clouds: flat, hard-edged, drifting slowly.
        let drift = now.timeIntervalSinceReferenceDate.truncatingRemainder(dividingBy: 2400) / 2400
        for (i, c) in [(0.12, 150.0, 220.0), (0.58, 96.0, 170.0), (0.83, 230.0, 140.0)].enumerated() {
            var x = (c.0 + drift * (0.6 + Double(i) * 0.2)).truncatingRemainder(dividingBy: 1.15) * 1800 - 150
            if x > 1650 { x -= 1800 }
            let p = pt(x, c.1)
            let w = c.2 * s, h = 13 * s
            let top = Path(roundedRect: CGRect(x: p.x + w * 0.18, y: p.y - h, width: w * 0.5, height: h + 1), cornerRadius: h / 2)
            let base = Path(roundedRect: CGRect(x: p.x, y: p.y, width: w, height: h), cornerRadius: h / 2)
            ctx.fill(top, with: .color(ink.cloud.color.opacity(0.92)))
            ctx.fill(base, with: .color(ink.cloud.color.opacity(0.92)))
        }

        // Ridge layers: far ranges, the peak layer, the near ground.
        let layers = m.layers
        func ridgePath(_ ridge: [Double]) -> Path {
            var p = Path()
            guard !ridge.isEmpty else { return p }
            let step = 1600.0 / Double(max(1, ridge.count - 1))
            p.move(to: pt(0, 900))
            for (i, y) in ridge.enumerated() { p.addLine(to: pt(Double(i) * step, y)) }
            p.addLine(to: pt(1600, 900))
            p.closeSubpath()
            return p
        }
        let waterY = m.water?.y
        for (i, layer) in layers.enumerated() {
            let path = ridgePath(layer.ridge)
            if i < m.peakLayer {
                let t = m.peakLayer <= 1 ? 1 : Double(i) / Double(m.peakLayer - 1)
                ctx.fill(path, with: .color(ink.far.mixed(ink.mid, t).color))
            } else if i == m.peakLayer {
                ctx.fill(path, with: .color(ink.hero.color))
                // One shadow face (away from the light), and a flat snow cap with its own shade.
                let sunLeft = dAz < 0
                let face = shadeFace(summit: pt(m.summit.x, m.summit.y), scale: s, size: size, sunLeft: sunLeft)
                var shade = ctx
                shade.clip(to: path)
                shade.fill(face, with: .color(ink.heroShade.color))
                if let cap = snowCap(ridge: layer.ridge, pt: pt) {
                    ctx.fill(cap, with: .color(ink.snow.color))
                    var capShade = ctx
                    capShade.clip(to: cap)
                    capShade.fill(face, with: .color(ink.snowShade.color))
                }
            } else {
                ctx.fill(path, with: .color(ink.near.color))
            }
        }

        // Water over the foot of everything (scene.js order): flat, with the
        // peak mirrored in a blend of water and rock, cut by a few lines, and
        // short light bars under the sun.
        if let wy = waterY, m.peakLayer < layers.count {
            let top = pt(0, wy).y
            ctx.fill(Path(CGRect(x: 0, y: top, width: size.width, height: size.height - top)), with: .color(ink.water.color))
            if m.landscape?.reflect != false {
                let ridge = layers[m.peakLayer].ridge
                let step = 1600.0 / Double(max(1, ridge.count - 1))
                var mirror = Path()
                mirror.move(to: pt(0, wy))
                for (i, y) in ridge.enumerated() { mirror.addLine(to: pt(Double(i) * step, max(wy, 2 * wy - y))) }
                mirror.addLine(to: pt(1600, wy))
                mirror.closeSubpath()
                var w = ctx
                w.clip(to: Path(CGRect(x: 0, y: top, width: size.width, height: size.height - top)))
                w.fill(mirror, with: .color(ink.water.mixed(ink.hero, 0.42).color))
                for i in 0..<10 {
                    let y = pt(0, wy + 7 + Double(i * i) * 2.4).y
                    w.fill(Path(CGRect(x: 0, y: y, width: size.width, height: max(1, (1.1 + Double(i) * 0.3) * s))),
                           with: .color(ink.water.color))
                }
            }
            if sky.sunElevation > -3, abs(dAz) < proj.fov {
                let ox = 800 + dAz * proj.pxPerDegX
                for i in 0..<4 {
                    let len = 36.0 + Double(i) * 22
                    let r = CGRect(x: pt(ox - len / 2, 0).x, y: pt(0, wy + 12 + Double(i) * 15).y, width: len * s, height: max(1, 2 * s))
                    ctx.fill(Path(r), with: .color(ink.sun.mixed(RGB(0xFFFFFF), 0.3).color))
                }
            }
        }

        // Trail: dashed ahead, solid accent behind, the hiker on top.
        if showTrail, m.trail.points.count > 1 {
            let pts = m.trail.points
            var ahead = Path(), walked = Path()
            var started = false
            for p in pts {
                let q = pt(p.x, p.y)
                if !started { ahead.move(to: q); started = true } else { ahead.addLine(to: q) }
            }
            let lw = max(1.4, 2.2 * s)
            ctx.stroke(ahead, with: .color(ink.label.color.opacity(0.8)), style: StrokeStyle(lineWidth: lw, lineCap: .round, lineJoin: .round, dash: [lw * 1.6, lw * 2.2]))
            if let pos = m.trail.position(at: progress) {
                var first = true
                for p in pts where p.t <= progress {
                    let q = pt(p.x, p.y)
                    if first { walked.move(to: q); first = false } else { walked.addLine(to: q) }
                }
                if !first { walked.addLine(to: pt(pos.x, pos.y)) }
                ctx.stroke(walked, with: .color(Palette.accent), style: StrokeStyle(lineWidth: lw * 1.1, lineCap: .round, lineJoin: .round))
                let c = pt(pos.x, pos.y)
                let r = max(4.5, 7 * s)
                let dot = Path(ellipseIn: CGRect(x: c.x - r, y: c.y - r, width: 2 * r, height: 2 * r))
                if pos.visible {
                    ctx.fill(dot, with: .color(Palette.accent))
                    ctx.stroke(dot, with: .color(.white), lineWidth: max(1.5, 2.2 * s))
                } else {
                    ctx.stroke(dot, with: .color(Palette.accent), lineWidth: max(1.5, 2.2 * s))
                }
            }
            // Summit flag.
            let top = pt(m.summit.x, m.summit.y)
            var pole = Path()
            pole.move(to: top)
            pole.addLine(to: CGPoint(x: top.x, y: top.y - 22 * s))
            ctx.stroke(pole, with: .color(ink.label.color), lineWidth: max(1, 1.6 * s))
            var flag = Path()
            flag.move(to: CGPoint(x: top.x, y: top.y - 22 * s))
            flag.addLine(to: CGPoint(x: top.x + 13 * s, y: top.y - 18 * s))
            flag.addLine(to: CGPoint(x: top.x, y: top.y - 14 * s))
            flag.closeSubpath()
            ctx.fill(flag, with: .color(Palette.accent))
        }

        if posterLabel {
            let text = Text(m.name.uppercased())
                .font(Typo.display(max(14, 34 * s)))
                .tracking(2)
                .foregroundStyle(ink.label.color.opacity(0.92))
            ctx.draw(text, at: CGPoint(x: size.width - 28, y: 30), anchor: .topTrailing)
        }
    }

    /// The shadow face: everything on the far side of a line slanting from the
    /// summit down to the foot (away from the light).
    private func shadeFace(summit: CGPoint, scale s: CGFloat, size: CGSize, sunLeft: Bool) -> Path {
        let foot = (size.height - summit.y) * 0.42
        var p = Path()
        p.move(to: summit)
        if sunLeft {
            p.addLine(to: CGPoint(x: summit.x + foot, y: size.height + 10))
            p.addLine(to: CGPoint(x: size.width + 10, y: size.height + 10))
            p.addLine(to: CGPoint(x: size.width + 10, y: -10))
            p.addLine(to: CGPoint(x: summit.x, y: -10))
        } else {
            p.addLine(to: CGPoint(x: summit.x - foot, y: size.height + 10))
            p.addLine(to: CGPoint(x: -10, y: size.height + 10))
            p.addLine(to: CGPoint(x: -10, y: -10))
            p.addLine(to: CGPoint(x: summit.x, y: -10))
        }
        p.closeSubpath()
        return p
    }

    /// A flat snow cap (after scene.js snowPolys): the band below the ridge down
    /// to the snowline, deeper on gentle ground and thin on steep faces. The
    /// snowline comes from the landscape's fraction (default 0.3 when the
    /// mountain has snow).
    private func snowCap(ridge: [Double], pt: (Double, Double) -> CGPoint) -> Path? {
        let m = mountain
        let frac = m.landscape?.snowline ?? (m.snow != nil ? 0.3 : 0)
        let n = ridge.count
        guard frac > 0, n > 2 else { return nil }
        let step = 1600.0 / Double(n - 1)
        let top = ridge.min() ?? m.summit.y
        let line = top + frac * (m.projection.horizonY - top)
        let seed = Double(m.id.utf8.count * 13)
        func nz(_ x: Double) -> Double { 0.5 + 0.5 * sin(x * 1.31 + seed) * cos(x * 0.57 + seed * 0.3) }
        var lower = [Double?](repeating: nil, count: n)
        for i in 0..<n where ridge[i] < line {
            let a = ridge[max(0, i - 2)], b = ridge[min(n - 1, i + 2)]
            let steep = min(1, abs(b - a) / (4 * step) / 1.5)
            let x = Double(i) * step
            let depth = (line - ridge[i]) * (0.35 + 0.5 * nz(x * 0.012) + 0.4 * nz(x * 0.045 + 20)) * (1 - 0.6 * steep)
            if depth > 2 { lower[i] = ridge[i] + depth }
        }
        var cap = Path()
        var i = 0
        var any = false
        while i < n {
            guard lower[i] != nil else { i += 1; continue }
            var j = i
            while j + 1 < n, lower[j + 1] != nil { j += 1 }
            if j > i {
                any = true
                cap.move(to: pt(Double(i) * step, ridge[i]))
                for k in i...j { cap.addLine(to: pt(Double(k) * step, ridge[k])) }
                for k in stride(from: j, through: i, by: -2) { cap.addLine(to: pt(Double(k) * step, lower[k] ?? ridge[k])) }
                cap.closeSubpath()
            }
            i = j + 1
        }
        return any ? cap : nil
    }
}

private extension String {
    /// A hash that is stable across launches (Swift's hashValue is seeded per process).
    var hashValueStable: Int {
        var h: UInt32 = 2166136261
        for b in utf8 { h = (h ^ UInt32(b)) &* 16777619 }
        return Int(h)
    }
}
