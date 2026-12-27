import SummitCore
import SummitPixelTheme
import SwiftUI

// The Pixel look (Settings > Look = Pixel).
//
// A peak draws in pixel art when the bundle has a layer folder for it,
// `pixel/<peak id>/` (assets/pixel, format docs/pixel-layers.md); every other
// peak, and every sketched mountain, keeps the Colour Block look.
//
// Scaling rule (crisp pixels): the 320 x 205 art is drawn at the smallest WHOLE
// number of points per art pixel that covers the view, k = ceil(max(W / 320,
// H / 205)), with nearest-neighbour sampling, so every art pixel is k x k points
// (2k x 2k device pixels on Retina). The art sits on the view's bottom edge
// (the ground is never cut) and is centred across, or keeps `focusX` of the art
// at `focusX` of the view when the art is wider; what overflows (sky at the
// top, the sides) is cropped. At the 1280 x 820 window k = 4: an exact fit.
//
// Motion: frames advance at the layer set's own rate, capped at 12 fps, and
// stop when the view is gone, the app is not active, or Reduce Motion is on.
// The trail and hiker come from the folder's `trail` item, drawn from the
// climb's progress (a folder without one shows only what its art bakes in,
// e.g. the board Fuji's trail at progress 0.55).

enum PixelLook {
    /// Loaded scenes by peak id (nil = no folder or it failed to load), loaded once each.
    private static var cache: [String: PixelLayerScene?] = [:]

    /// The bundled layer folder (`pixel`), if any.
    static let root: URL? = Bundle.main.url(forResource: "pixel", withExtension: nil)

    /// The pixel scene for a catalog peak, or nil when it has no layer folder.
    static func scene(for mountain: Mountain, library: MountainLibrary?) -> PixelLayerScene? {
        guard !mountain.custom, let root else { return nil }
        if let hit = cache[mountain.id] { return hit }
        var loaded: PixelLayerScene? = nil
        if let dir = PixelLayerScene.directory(forPeak: mountain.id, in: root) {
            loaded = try? PixelLayerScene(directory: dir, mountain: mountain)
        }
        cache[mountain.id] = loaded
        return loaded
    }

    /// Whole points per art pixel so the art covers `size` (at least 1).
    static func scale(for size: CGSize, art: CGSize) -> CGFloat {
        guard art.width > 0, art.height > 0 else { return 1 }
        return max(1, ceil(max(size.width / art.width, size.height / art.height) - 1e-6))
    }

    /// Top-left of the scaled art inside `size` (bottom-aligned; centred or held at focusX across).
    static func origin(for size: CGSize, drawn: CGSize, focusX: CGFloat?) -> CGPoint {
        let fx = focusX ?? 0.5
        var x = fx * size.width - fx * drawn.width
        x = min(0, max(size.width - drawn.width, x))
        return CGPoint(x: x.rounded(.down), y: size.height - drawn.height)
    }
}

struct PixelSceneView: View {
    var scene: PixelLayerScene
    /// In-game hour (picks the palette keyframe).
    var hour: Double
    /// Climb progress 0...1 for the layer folder's `trail` item (walked route + hiker); nil hides the trail.
    var progress: Double?
    var focusX: CGFloat?
    /// When the animation clock started (seconds since then drive the loop).
    var start: Date
    var animated: Bool

    @Environment(\.scenePhase) private var scenePhase
    @State private var visible = false

    /// The loop's frame rate, capped at 12 fps.
    private var fps: Double {
        let set = scene.keyframe(hour: hour).set
        return min(12, max(1, scene.sets[set]?.fps ?? 12))
    }

    var body: some View {
        GeometryReader { geo in
            let art = CGSize(width: scene.width, height: scene.height)
            let k = PixelLook.scale(for: geo.size, art: art)
            let drawn = CGSize(width: art.width * k, height: art.height * k)
            let o = PixelLook.origin(for: geo.size, drawn: drawn, focusX: focusX)
            TimelineView(.animation(minimumInterval: 1 / fps, paused: !animated || !visible || scenePhase != .active)) { tl in
                let seconds = animated ? max(0, tl.date.timeIntervalSince(start)) : 0
                let frame = FrameClockTime.quantised(seconds, fps: fps)
                if let image = PixelRenderer.render(scene, at: PixelTime(hour: hour, seconds: frame, progress: progress), scale: 1).image {
                    Image(decorative: image, scale: 1)
                        .resizable()
                        .interpolation(.none)
                        .antialiased(false)
                        .frame(width: drawn.width, height: drawn.height)
                        .offset(x: o.x, y: o.y)
                        .frame(width: geo.size.width, height: geo.size.height, alignment: .topLeading)
                } else {
                    Color.black
                }
            }
            .clipped()
        }
        .onAppear { visible = true }
        .onDisappear { visible = false }
    }
}

/// Snaps animation seconds to whole frames, so a 30 fps display tick never shows an in-between time.
enum FrameClockTime {
    static func quantised(_ seconds: Double, fps: Double) -> Double {
        Double(FrameClock.frame(seconds: seconds, fps: fps)) / fps
    }
}
