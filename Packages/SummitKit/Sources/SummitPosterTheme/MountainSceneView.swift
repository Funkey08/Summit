import CoreGraphics
import Foundation
import SummitCore
import SummitScene
import SwiftUI

/// Draws a described scene with SwiftUI `Canvas`, animating clouds, birds, flags,
/// water and trains with `TimelineView` (still when Reduce Motion is on or `animated` is false).
public struct MountainSceneView: View {
    public let scene: SceneModel
    public let assets: AssetLibrary
    public var animated: Bool
    public var showsTrail: Bool
    /// Animation time origin.
    public var start: Date
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var holder = RendererHolder()

    public init(scene: SceneModel, assets: AssetLibrary, animated: Bool = true, showsTrail: Bool = true, start: Date = Date(timeIntervalSinceReferenceDate: 0)) {
        self.scene = scene
        self.assets = assets
        self.animated = animated
        self.showsTrail = showsTrail
        self.start = start
    }

    public var body: some View {
        let still = reduceMotion || !animated
        TimelineView(.animation(minimumInterval: 1.0 / 15, paused: still)) { tl in
            Canvas(opaque: true, rendersAsynchronously: false) { ctx, size in
                let t = still ? 0 : tl.date.timeIntervalSince(start)
                let r = holder.renderer(scene: scene, assets: assets, showsTrail: showsTrail)
                ctx.withCGContext { cg in
                    r.draw(in: cg, rect: CGRect(origin: .zero, size: size), time: t, cache: holder.cache)
                }
            }
        }
        .accessibilityElement()
        .accessibilityLabel(Text("\(scene.mountainName) at \(SceneClock.label(scene.hour))"))
    }
}

/// Keeps one renderer and its layer cache per scene across frames.
final class RendererHolder {
    let cache = PosterLayerCache()
    private var current: PosterRenderer?
    private var key = ""

    func renderer(scene: SceneModel, assets: AssetLibrary, showsTrail: Bool) -> PosterRenderer {
        let k = "\(scene.mountainID)|\(scene.hour)|\(scene.progress)|\(scene.seed)|\(scene.season.rawValue)|\(scene.size.width)x\(scene.size.height)|\(scene.viewport.debugDescription)|\(showsTrail)"
        if let current, k == key { return current }
        let r = PosterRenderer(scene: scene, assets: assets, showsTrail: showsTrail)
        if current?.scene.mountainID != scene.mountainID || current?.scene.hour != scene.hour { cache.invalidate() }
        current = r
        key = k
        return r
    }
}

/// The climb view: builds the scene for a peak at a progress and animates it.
/// The in-game hour follows the trail clock at `progress`.
public struct ClimbSceneView: View {
    public let library: MountainLibrary
    public let assets: AssetLibrary
    public let mountainID: String
    public let progress: Double
    public let now: Date
    public let season: Season?
    public var showsTrail: Bool
    /// Where the summit sits across the view (0...1); nil = centred.
    public var focusX: CGFloat?
    @State private var builder = SceneMemo()

    public init(library: MountainLibrary, assets: AssetLibrary, mountainID: String, progress: Double, now: Date = Date(),
                season: Season? = nil, showsTrail: Bool = true, focusX: CGFloat? = nil) {
        self.library = library
        self.assets = assets
        self.mountainID = mountainID
        self.progress = progress
        self.now = now
        self.season = season
        self.showsTrail = showsTrail
        self.focusX = focusX
    }

    public var body: some View {
        GeometryReader { geo in
            if let scene = builder.scene(library: library, assets: assets, id: mountainID, progress: progress, season: season, size: geo.size,
                                         focusX: focusX) {
                MountainSceneView(scene: scene, assets: assets, animated: true, showsTrail: showsTrail, start: now)
            } else {
                Color(red: 0.62, green: 0.78, blue: 0.85)
            }
        }
    }
}

/// Memoises scene building: rebuilt when the peak, the size or the in-game light changes
/// (every 3 game minutes) or the hiker moves visibly.
final class SceneMemo {
    private var key = ""
    private var cached: SceneModel?
    private var mountain: Mountain?

    func scene(library: MountainLibrary, assets: AssetLibrary, id: String, progress: Double, season: Season?, size: CGSize,
               focusX: CGFloat? = nil) -> SceneModel? {
        guard size.width > 1, size.height > 1 else { return cached }
        if mountain?.id != id { mountain = try? library.mountainWithLandscape(id: id) }
        guard let m = mountain else { return nil }
        let hour = m.trail.hour(at: progress)
        let k = "\(id)|\(Int((hour * 20).rounded()))|\(Int((progress * 2000).rounded()))|\(season?.rawValue ?? "-")|\(Int(size.width))x\(Int(size.height))|\(focusX.map { "\($0)" } ?? "-")"
        if k == key, let cached { return cached }
        let s = SceneBuilder(assets: assets).build(mountain: m, progress: progress, hour: hour, season: season, size: size, focusX: focusX)
        key = k
        cached = s
        return s
    }
}

/// A small still rendering for maps, pickers and postcards (no animation, low detail).
public struct MountainSceneThumbnail: View {
    public let library: MountainLibrary
    public let assets: AssetLibrary
    public let mountainID: String
    public let progress: Double
    public let hour: Double?
    public let season: Season?
    public var focusX: CGFloat?
    @State private var memo = ThumbnailMemo()

    public init(library: MountainLibrary, assets: AssetLibrary, mountainID: String, progress: Double = 0.4, hour: Double? = nil, season: Season? = nil,
                focusX: CGFloat? = nil) {
        self.library = library
        self.assets = assets
        self.mountainID = mountainID
        self.progress = progress
        self.hour = hour
        self.season = season
        self.focusX = focusX
    }

    public var body: some View {
        GeometryReader { geo in
            Canvas(opaque: true) { ctx, size in
                guard let img = memo.image(library: library, assets: assets, id: mountainID, progress: progress, hour: hour,
                                           season: season, size: size, scale: 2, focusX: focusX) else { return }
                ctx.draw(Image(decorative: img, scale: 2), in: CGRect(origin: .zero, size: size))
            }
            .frame(width: geo.size.width, height: geo.size.height)
        }
    }
}

final class ThumbnailMemo {
    private var key = ""
    private var img: CGImage?

    func image(library: MountainLibrary, assets: AssetLibrary, id: String, progress: Double, hour: Double?, season: Season?, size: CGSize, scale: CGFloat,
               focusX: CGFloat? = nil) -> CGImage? {
        let k = "\(id)|\(progress)|\(hour ?? -1)|\(season?.rawValue ?? "-")|\(Int(size.width))x\(Int(size.height))|\(focusX.map { "\($0)" } ?? "-")"
        if k == key { return img }
        key = k
        img = PosterRenderer.thumbnail(library: library, assets: assets, mountainID: id, progress: progress, hour: hour, season: season,
                                       pixelSize: CGSize(width: size.width * scale, height: size.height * scale), focusX: focusX)
        return img
    }
}

extension PosterRenderer {
    /// A still image of a peak (for maps and postcards); nil when the peak cannot be loaded.
    public static func thumbnail(library: MountainLibrary, assets: AssetLibrary, mountainID: String, progress: Double = 0.4, hour: Double? = nil,
                                 season: Season? = nil, pixelSize: CGSize, showsTrail: Bool = false, focusX: CGFloat? = nil) -> CGImage? {
        guard let m = try? library.mountainWithLandscape(id: mountainID) else { return nil }
        let scene = SceneBuilder(assets: assets).build(mountain: m, progress: progress, hour: hour, season: season, size: pixelSize, focusX: focusX)
        return PosterRenderer(scene: scene, assets: assets, showsTrail: showsTrail).image(pixelSize: pixelSize)
    }
}

enum SceneClock {
    static func label(_ hour: Double) -> String {
        let h = ((hour.truncatingRemainder(dividingBy: 24)) + 24).truncatingRemainder(dividingBy: 24)
        return String(format: "%02d:%02d", Int(h), Int((h - floor(h)) * 60))
    }
}
