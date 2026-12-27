import CoreGraphics
import Foundation
import SummitCore

/// The season of a scene: tree colours follow it.
public enum Season: String, Sendable, Hashable, Codable, CaseIterable {
    case spring, summer, autumn, winter

    /// The season of an "MM-DD" date at a latitude (southern seasons are flipped; the tropics count as summer).
    public static func typical(date: String?, latitude: Double) -> Season {
        let doy = Sky.dayOfYear(date)
        if abs(latitude) < 15 { return .summer }
        var s: Season
        switch doy {
        case 60..<152: s = .spring
        case 152..<244: s = .summer
        case 244..<335: s = .autumn
        default: s = .winter
        }
        if latitude < 0 {
            switch s {
            case .spring: s = .autumn
            case .summer: s = .winter
            case .autumn: s = .spring
            case .winter: s = .summer
            }
        }
        return s
    }
}

/// A renderer-agnostic description of one scene. Every coordinate is in the
/// 1600 x 900 design frame (y down); ``viewport`` says which part of the frame
/// to show at ``size``. A theme turns roles (`leaf.mapleRed`, `mat.moraine`,
/// `rock`, `snow`) into colours for ``sky``.
public struct SceneModel: Sendable {
    /// The design frame.
    public static let frame = CGSize(width: 1600, height: 900)

    public var mountainID: String
    public var mountainName: String
    /// The requested output size (points or pixels; only the aspect and level of detail matter here).
    public var size: CGSize
    /// The visible part of the frame.
    public var viewport: CGRect
    /// Where the summit sits across the view (0...1) when the frame is wider than the view; nil = centred.
    public var focusX: Double?
    /// True when the scene was drawn from a hand-made composition (`data/scenes/<id>.json`).
    public var composed: Bool
    public var seed: UInt32
    /// In-game hour and progress the scene was built for.
    public var hour: Double
    public var progress: Double
    /// The sky at ``hour`` (phase pair, blend, sun, night level).
    public var sky: SkyState
    public var season: Season
    /// True when the light comes from the left of the frame.
    public var lightFromLeft: Bool
    public var horizonY: Double
    /// Frame units per metre of altitude at the mountain's distance.
    public var pxPerMetre: Double
    /// The sun disc (nil when below the horizon or behind the viewer).
    public var sun: Celestial?
    /// The moon (night and twilight only).
    public var moon: Celestial?
    public var stars: [Star]
    /// Ridge layers, far to near (including the peak layer).
    public var ridges: [RidgeLayer]
    public var peakLayer: Int
    /// Clouds farther than the mountain (drawn behind the peak layer).
    public var backClouds: [CloudInstance]
    /// Clouds at the mountain's distance or nearer (drawn after the ridges, before the landscape).
    public var frontClouds: [CloudInstance]
    public var plume: Plume?
    /// Landscape behind the lake (or all of it without water), depth-sorted.
    public var mid: [DepthItem]
    public var water: WaterModel?
    public var trail: TrailModel
    /// Landscape in front of the lake, depth-sorted.
    public var fore: [DepthItem]
    public var flagStrings: [FlagString]
    public var birds: [BirdSpec]
    public var grass: [GrassTuft]
    public var boats: [BoatLane]
    public var trains: [TrainSpec]
    /// Other climbers' headlamps along the trail (drawn at night only).
    public var headlamps: [CGPoint]
    /// The ground every placed instance stands on (for checks and for themes).
    public var surfaces: [Surface]
    /// Feature kinds that had no asset or handler and were skipped.
    public var skipped: [String]
    /// Art-direction warnings from the builder's checks (`foreground.small: ...`), for tools like
    /// summit-scene-snap; never shown in the app.
    public var notes: [String] = []
    /// Kitesurfers on the water (kite, line and rider), drawn as moving details.
    public var kites: [KiteSpec] = []

    /// Every placed instance, mid then fore.
    public var instances: [PlacedInstance] {
        (mid + fore).compactMap { if case .instance(let i) = $0.kind { return i } else { return nil } }
    }
}

/// The sun or the moon.
public struct Celestial: Sendable, Hashable {
    public var center: CGPoint
    public var radius: Double
    /// True for a low sun (large disc with a halo, long glitter path).
    public var low: Bool
}

/// A star (frame units); `brightness` 0...1, `phase` for twinkling.
public struct Star: Sendable, Hashable {
    public var point: CGPoint
    public var radius: Double
    public var brightness: Double
    public var phase: Double
}

/// A role for a ridge's fill.
public enum RidgeRole: String, Sendable, Hashable {
    case far, hero, near
}

/// One silhouette layer, simplified with RDP.
public struct RidgeLayer: Sendable {
    public var index: Int
    public var role: RidgeRole
    /// The ridge line from x = 0 to 1600; themes close it down to the frame bottom.
    public var points: [CGPoint]
    /// 0 (farthest) ... 1 (just behind the peak): how much the far colour leans to rock.
    public var distanceTone: Double
    /// Material of a near layer (landscape `near`), a palette material name.
    public var material: String?
    /// True when a near layer is drawn as rock (faces and snow) rather than ground cover.
    public var rocky: Bool
    /// Shaded faces (one per real summit, away from the light).
    public var faces: [[CGPoint]]
    /// A few small mid-tone facets (peak layer only).
    public var facets: [[CGPoint]]
    /// Snow shapes (drawn over the rock, shaded where they cross ``faces``).
    public var snow: [[CGPoint]]
    /// Rock islands cut out of ``snow`` (composition `snow.lobes.islands`); empty for most peaks.
    public var snowHoles: [[CGPoint]] = []
    /// Bands of another material above a line inside this layer.
    public var bands: [RidgeBand]
    /// How dark each face is, parallel to ``faces`` (0 = the lit tone, 1 = the full shade ink);
    /// empty = ``shade`` for every face.
    public var faceStrengths: [Double] = []
    /// The layer's face strength (composition `mountain.shade`): a gentle step by default.
    public var shade: Double = 1
    /// A forested slope (composition `mountain.forest`): rows of soft crowns along the contours.
    public var forest: RidgeForest? = nil
    /// Winter cover of a vegetated near layer (`snow`, `straw`, `frost`), as ``GroundShape/winter``.
    public var winter: String? = nil

    /// The strength of face `i`.
    public func faceStrength(_ i: Int) -> Double { i < faceStrengths.count ? faceStrengths[i] : shade }
}

/// Forest over part of a ridge layer, as rows of soft crowns that follow the slope's contours
/// (never a speckle of tiny trees). Rows are drawn top to bottom, each over the lower part of the
/// one behind it, so every row reads as a line of crowns.
public struct RidgeForest: Sendable {
    /// Row polygons, farthest (highest) first; each top edge is a scallop of crowns.
    public var rows: [[CGPoint]]
    /// Tone of each row: 0 = the leaf's base, 1 = its shade, negative = toward its lit tone.
    public var tones: [Double]
    /// Leaf palette key (`deep`, `rainforest`...).
    public var leaf: String
    /// Haze toward the horizon colour.
    public var haze: Double
}

/// A kitesurfer: a rider crossing the water and the kite above, on its line.
public struct KiteSpec: Sendable {
    /// The water lane (frame y) and the stretch the rider crosses.
    public var y: Double
    public var from: Double
    public var to: Double
    /// Seconds per crossing, and a phase offset.
    public var period: Double
    public var offset: Double
    /// Kite height above the rider and its span (frame units).
    public var height: Double
    public var size: Double
    /// How far the kite leads the rider downwind.
    public var reach: Double
    public var reverse: Bool
    /// Kite asset (`cloth/kite-a`), nil = a simple arc.
    public var asset: String?
    /// Cloth colour index (0...4).
    public var color: Int

    /// The rider at time t.
    public func rider(at t: Double) -> CGPoint {
        var ph = ((t + offset) / period).truncatingRemainder(dividingBy: 1)
        if ph < 0 { ph += 1 }
        // there and back: a long reach one way, then the other
        let u = ph < 0.5 ? ph * 2 : 2 - ph * 2
        let x = reverse ? to - (to - from) * u : from + (to - from) * u
        return CGPoint(x: x, y: y + sin(t * 1.7 + offset) * 0.6)
    }

    /// Heading of the rider at time t (+1 = to the right).
    public func heading(at t: Double) -> Double {
        var ph = ((t + offset) / period).truncatingRemainder(dividingBy: 1)
        if ph < 0 { ph += 1 }
        return (ph < 0.5) != reverse ? 1 : -1
    }

    /// The kite at time t (it swings slowly in the wind window, ahead of the rider).
    public func kite(at t: Double) -> CGPoint {
        let p = rider(at: t)
        let sway = sin(t * 0.6 + offset * 1.3)
        return CGPoint(x: Double(p.x) + heading(at: t) * reach * (0.6 + 0.4 * sway), y: Double(p.y) - height * (0.9 + 0.1 * cos(t * 0.6 + offset)))
    }
}

/// Another material painted over the top of a layer (`band` feature).
public struct RidgeBand: Sendable {
    /// Area to fill, clipped to the layer.
    public var polygon: [CGPoint]
    public var material: String
    public var haze: Double
    /// Drawn over the layer's snow cap (rock ribs standing out of a snow face), not under it.
    public var overSnow: Bool = false
    /// Drawn over the layer's snow cap (dark rock ribs and cleavers standing out of a glacier cap).
    public var over: Bool = false
}

/// One item in a depth-sorted landscape list.
public struct DepthItem: Sendable {
    /// Larger = nearer (drawn later).
    public var depth: Double
    public var kind: Kind

    public enum Kind: Sendable {
        case ground(GroundShape)
        case instance(PlacedInstance)
        case patches([FieldPatch])
        case flowers(FlowerBed)
        case tower(TowerBlock)
        case fence(FenceSpec)
        case track([CGPoint])
        /// One depth layer of a distant city skyline (composition `skyline`).
        case skyline(SkylineLayer)
        /// Flat block-art shapes: a wood, meadow patches, a house or a tree of a town grown into the land.
        case art(ArtGroup)
    }
}

/// Flat block-art shapes drawn by the composition's `wood`, `meadows`, `scrub`, `grove` and `town`
/// elements: crisp polygons in theme inks (so they follow the hour like everything else), never lines,
/// blur or noise.
public struct ArtGroup: Sendable {
    public var shapes: [ArtShape]
    /// Haze toward the horizon colour, 0...1.
    public var haze: Double = 0
    /// Clip every shape to this region (the ground the art lies on); nil = no clip.
    public var clip: [CGPoint]? = nil
    /// Windows lit at night (warm, sparse).
    public var windows: [CGRect] = []
}

/// One flat fill: the union of its polygons in one ink.
public struct ArtShape: Sendable {
    public var polygons: [[CGPoint]]
    public var ink: ArtInk
    /// Clip to the polygons of an earlier shape of the same group (a wood's body inside its crowns).
    public var clipTo: Int? = nil
    public var alpha: Double = 1

    public init(_ polygons: [[CGPoint]], _ ink: ArtInk, clipTo: Int? = nil, alpha: Double = 1) {
        self.polygons = polygons
        self.ink = ink
        self.clipTo = clipTo
        self.alpha = alpha
    }
}

/// A colour for art: a theme ink, optionally mixed toward a second one and lightened (`shift` > 0) or
/// darkened (`shift` < 0). Keys: `leaf.<key>.<0-2>` (base, lit, shade), `wall.<key>.<k>`, `roof.<key>.<k>`,
/// `mat.<material>`, `M.<material>.<k>`, palette inks (`road`, `field1`, `snow0`), `surface:<i>` (the colour
/// of the ground with that surface index) and `ridge:<i>` (the lit colour of a ridge layer).
public struct ArtInk: Sendable, Hashable {
    public var key: String
    public var mix: String? = nil
    public var amount: Double = 0
    public var shift: Double = 0

    public init(_ key: String, mix: String? = nil, _ amount: Double = 0, shift: Double = 0) {
        self.key = key
        self.mix = mix
        self.amount = amount
        self.shift = shift
    }
}

/// One depth layer of a city seen across water or a plain: irregular stepped buildings,
/// hazed by distance, with sparse lit windows at night (never uniform stripes).
public struct SkylineLayer: Sendable {
    /// 0 = farthest layer.
    public var index: Int
    public var buildings: [SkylineBuilding]
    /// Haze toward the horizon colour, 0...1.
    public var haze: Double
}

public struct SkylineBuilding: Sendable {
    /// The silhouette (closed polygon, base on the ground line), masts and roof boxes included.
    public var outline: [CGPoint]
    /// The side away from the light (clipped to the outline by the theme).
    public var shade: [CGPoint]
    /// A thin sunlit edge along the roof line toward the light (clipped to the outline).
    public var lit: [CGPoint]
    /// Palette key of the facade (`wall.cream`, `wall.concrete`, `glass`...).
    public var tone: String
    /// A small colour shift, -1...1.
    public var variation: Double
    /// Lit windows at night (frame units), sparse and irregular.
    public var windows: [CGRect]
    /// Up to a few warm neon or crown lights at night (landmark tops).
    public var crown: [CGRect]
    /// Pitched roof faces of a village house (`gable`, `hip`, `saddle` roofs), drawn over the walls.
    public var roof: [SkylineRoofFace] = []
    /// Palette key of the roof (`roof.rust`, `roof.tin`...); nil = the facade's tone.
    public var roofTone: String? = nil
    /// Window openings seen by day (the skyline's `dayWindows`), drawn a step darker than the shade; none by default.
    public var dayWindows: [CGRect] = []
    /// Parapet lips along flat tops, drawn in the lit tone by day.
    public var lips: [CGRect] = []
    /// The main body (x, top, width, height), and the boxes standing on it (setback tiers, roof boxes, masts):
    /// what the skyline's `blocks` look draws as town blocks.
    public var box: CGRect = .zero
    public var parts: [CGRect] = []
}

/// One flat face of a pitched roof; `shade` faces take the roof's shade tone.
public struct SkylineRoofFace: Sendable {
    public var points: [CGPoint]
    public var shade: Bool
}


/// A filled piece of ground: a polygon whose top edge is the terrain line.
public struct GroundShape: Sendable {
    public var polygon: [CGPoint]
    /// A thin sunlit lip along the top, when lit.
    public var lip: [CGPoint]?
    /// Palette material (`meadow`, `moraine`, ...).
    public var material: String
    public var haze: Double
    /// Darken factor (forest floors under a canopy).
    public var shade: Double
    /// Index into ``SceneModel/surfaces``.
    public var surface: Int
    /// Also mirrored in the lake (a far-shore forest).
    public var reflect: Bool = false
    /// A theme ink (`ground1`, `road`, `field2`, `leaf.mapleRed`) used instead of ``material``;
    /// composed grounds keep their colour (no automatic darkening of the nearest band).
    public var ink: String? = nil
    /// Mix toward another ink by an amount (`["haze", 0.45]`): far bands fade into the air.
    public var inkMix: (String, Double)? = nil
    /// Water lying on the ground (a `river`): the water ink with the sky reflected in it.
    public var water: Bool = false
    /// Thin streaks of reflected sky light on ``water`` shapes.
    public var streaks: [[CGPoint]] = []
    /// Winter cover of this ground (composition `winterGround`): `snow` (snow-dusted), `straw`
    /// (dry winter grass) or `frost`; nil = the ink as it is.
    public var winter: String? = nil
    /// The top edge (the polygon without its first and last point) is a ground line that catches the
    /// moonlight on slopes facing the moon (banks, plains, a foreground crest).
    public var rim: Bool = false
}

/// Hand-drawn field patches on a plain (board style).
public struct FieldPatch: Sendable {
    public var polygon: [CGPoint]
    /// `field.0` ... `field.3` (farmland inks), or `mat.<material>.<0-3>` (a shade of a ground material).
    public var role: String
    /// Winter cover (`snow`, `straw`, `frost`), as ``GroundShape/winter``.
    public var winter: String? = nil
}

/// A bed of flowers: tiny shapes, never assets.
public struct FlowerBed: Sendable {
    public enum Shape: String, Sendable { case dot, spike, puff, mound }
    public var shape: Shape
    /// x, y, size, colour index.
    public var items: [FlowerDot]
    /// Palette material names indexed by ``FlowerDot/color``.
    public var colors: [String]
}

public struct FlowerDot: Sendable {
    public var point: CGPoint
    public var size: Double
    public var color: Int
}

/// A distant tower block of a city skyline (used only when no tower asset exists).
public struct TowerBlock: Sendable {
    public var base: CGPoint
    public var width: Double
    public var height: Double
    /// A slight taper or lean so no edge is ruler-straight.
    public var lean: Double
    public var material: String
    public var haze: Double
    public var seed: UInt32
}

/// A wooden fence along a line.
public struct FenceSpec: Sendable {
    public var from: CGPoint
    public var to: CGPoint
    public var height: Double
    public var posts: [CGPoint]
}

/// What holds a placed instance up.
public enum Support: Sendable, Hashable {
    /// Stands on ``SceneModel/surfaces``[i].
    case ground(Int)
    /// Rests on another instance (cairn stones).
    case stacked
    /// Floats on the water (boats).
    case water
}

/// One asset instance standing in the scene.
public struct PlacedInstance: Sendable {
    /// Asset name (`tree/maple-a`).
    public var asset: String
    /// The asset's anchor (base centre, or top for hanging cloth) in frame units.
    public var anchor: CGPoint
    /// Frame units per asset unit.
    public var scale: Double
    /// Frame units per metre at this instance (for reference).
    public var pxPerMetre: Double
    /// Mirror horizontally (already includes the light-side mirror).
    public var flip: Bool
    /// Degrees, clockwise.
    public var rotation: Double
    /// skewX in degrees.
    public var skew: Double
    /// 0 (none) ... 1 (all haze).
    public var haze: Double
    /// material -> palette key overrides (`foliage` -> `leaf.mapleRed`, `roof` -> `roof.rust`).
    public var tints: [String: String]
    /// A small seeded colour shift, -1...1 (themes lighten or darken a few percent).
    public var variation: Double
    public var support: Support
    /// Also drawn mirrored in the lake.
    public var reflect: Bool
    /// Seat: a frame-space polygon the instance is clipped to (everything above its ground's line), so the
    /// part sunk into the ground stays buried instead of showing a flat bottom across the ground's body.
    public var seat: [CGPoint]? = nil
}

/// A ground line instances can stand on, sampled every 4 units from x = -40 to 1640.
public struct Surface: Sendable {
    public enum Kind: String, Sendable { case ridge, ground, canopyFloor, plain }
    public var kind: Kind
    public var name: String
    /// y of the top edge at x = -40 + 4 i.
    public var top: [Double]
    /// Lowest y covered (nil = to the frame bottom).
    public var bottom: Double?
    /// Horizontal extent.
    public var xRange: ClosedRange<Double>

    public static let x0 = -40.0
    public static let step = 4.0

    /// The top of the surface at x (clamped to the sampled range).
    public func topAt(_ x: Double) -> Double {
        let f = max(0, min(Double(top.count - 1) - 0.001, (x - Self.x0) / Self.step))
        let i = Int(f)
        // samples outside the surface hold an "absent" sentinel (>= 999): at the edge of a short
        // surface, use the defined neighbour instead of blending towards the sentinel
        let a = top[i], b = top[i + 1]
        if a >= 999, b < 999 { return b }
        if b >= 999, a < 999 { return a }
        return a + (b - a) * (f - Double(i))
    }

    /// True when `p` lies on or inside this surface (within `tolerance` above the top edge).
    public func supports(_ p: CGPoint, tolerance: Double = 3) -> Bool {
        let x = Double(p.x), y = Double(p.y)
        guard xRange.contains(x) else { return false }
        if y < topAt(x) - tolerance { return false }
        if let b = bottom, y > b + tolerance { return false }
        return true
    }
}

/// A drifting cloud asset at its real altitude.
public struct CloudInstance: Sendable {
    public var asset: String
    public var anchor: CGPoint
    public var scale: Double
    public var flip: Bool
    public var haze: Double
    /// Frame units per second.
    public var speed: Double
    /// Altitude (metres) and distance factor (1 = the mountain's distance, larger = farther).
    public var altitude: Double
    public var distance: Double
    /// Also mirrored in the lake.
    public var mirrored: Bool

    /// The anchor x at time `t`, wrapping across the frame.
    public func x(at t: Double) -> Double {
        let span = Double(SceneModel.frame.width) + 900
        var dx = (Double(anchor.x) + 450 + speed * t).truncatingRemainder(dividingBy: span)
        if dx < 0 { dx += span }
        return dx - 450
    }
}

/// The summit snow plume.
public struct Plume: Sendable {
    public var origin: CGPoint
    /// +1 blows right, -1 left.
    public var direction: Double
}

/// Lake or sea: flat water with the mirrored peak, wind lines and a glitter path.
public struct WaterModel: Sendable {
    public var y: Double
    /// Mirror the mountain.
    public var reflect: Bool
    /// Vertical foreshortening of the reflection (<= 1, so the snow shows).
    public var fit: Double
    /// Ridges mirrored (indices into ``SceneModel/ridges``).
    public var reflectedRidges: [Int]
    /// Wind lines that break the mirror.
    public var windLines: [CGRect]
    /// The glitter path under the sun or moon: rectangles with opacity.
    public var glitter: [GlitterBar]
    /// True when the glitter is moonlight.
    public var moonlit: Bool
    /// City lights mirrored in the water at night (short warm dashes under a skyline).
    public var lights: [GlitterBar] = []
    /// How far the mirrored mountain is mixed toward the water ink (`water.mirrorTint`; 0.36 by default).
    public var mirrorTint: Double = 0.36
    /// Mirror the front clouds marked `mirror` (`water.mirrorClouds: false` drops them).
    public var mirrorClouds: Bool = true
}

public struct GlitterBar: Sendable {
    public var rect: CGRect
    public var opacity: Double
    public var phase: Double
}

/// The route and the hiker.
public struct TrailModel: Sendable {
    public struct Point: Sendable {
        public var point: CGPoint
        public var visible: Bool
        public var t: Double
        /// Inside a middle-ground house, tree or town shape (above its foot): the route runs behind its art here.
        public var behindArt: Bool = false
        public init(point: CGPoint, visible: Bool, t: Double, behindArt: Bool = false) {
            self.point = point; self.visible = visible; self.t = t; self.behindArt = behindArt
        }
    }
    public struct CampMark: Sendable {
        public var name: String
        public var point: CGPoint
        public var visible: Bool
        public var reached: Bool
    }
    public var points: [Point]
    public var progress: Double
    public var hiker: CGPoint?
    public var hikerVisible: Bool
    public var camps: [CampMark]
    public var summit: CGPoint
    public var reached: Bool
}

extension TrailModel {
    /// Route points further than this outside the 1600 x 900 frame are cut (frame units).
    public static let routeMargin: CGFloat = 160
    /// The hiker is held this far inside the visible viewport (frame units).
    public static let hikerInset: CGFloat = 24

    /// The route cut to the frame. A route that starts behind or beside the viewpoint projects far outside the
    /// frame (cylindrical projection: x jumps by the frame's width times 360 / fov where the azimuth wraps at
    /// +-180 degrees behind the viewer), and a straight line between two such points can cross the whole view.
    /// Points before the route first reaches the frame (plus `routeMargin`) and after it last leaves it are
    /// dropped; points of an excursion out of the frame in between are clamped to that margin box, so the
    /// line stays out of view there.
    public static func onFrame(_ pts: [Point], frame: CGRect) -> [Point] {
        let box = frame.insetBy(dx: -routeMargin, dy: -routeMargin)
        guard let first = pts.firstIndex(where: { box.contains($0.point) }),
              let last = pts.lastIndex(where: { box.contains($0.point) }) else { return pts }
        var out = Array(pts[first...last])
        for i in out.indices where !box.contains(out[i].point) {
            out[i].point = CGPoint(x: min(max(out[i].point.x, box.minX), box.maxX), y: min(max(out[i].point.y, box.minY), box.maxY))
        }
        return out
    }

    /// When the hiker at `progress` is outside the visible `view` (inset by `hikerInset`) or `covered` (painted over
    /// by a nearer foreground), the index of the route point in view and uncovered nearest in t: the hiker waits
    /// where the route comes into view (and the walked line runs to it) rather than walking off screen or under
    /// the foreground. Nil when the hiker is in view or no route point is.
    public static func holdIndex(_ pts: [Point], hiker: CGPoint, progress: Double, view: CGRect,
                                 covered: (CGPoint) -> Bool = { _ in false }) -> Int? {
        let v = view.insetBy(dx: hikerInset, dy: hikerInset)
        guard !v.contains(hiker) || covered(hiker) else { return nil }
        return pts.indices.filter { v.contains(pts[$0].point) && !covered(pts[$0].point) }
            .min { abs(pts[$0].t - progress) < abs(pts[$1].t - progress) }
    }

    /// The walk paced along the route as it is seen: the drawn segments (both ends visible) inside `view` (inset by
    /// `hikerInset`) and not `covered`, chained in route order; `progress` (0...1) is the share of their length
    /// walked. Returns the hiker's point and the route t it stands at, always on a drawn dash, so the walked line
    /// (``visibleRuns(_:upto:)`` at that t) ends exactly at the hiker. Nil when no drawn segment is in view.
    public static func seenWalk(_ pts: [Point], progress: Double, view: CGRect,
                                covered: (CGPoint) -> Bool = { _ in false }) -> (CGPoint, Double)? {
        let v = view.insetBy(dx: hikerInset, dy: hikerInset)
        let shown = pts.map { $0.visible && v.contains($0.point) && !covered($0.point) }
        var segs: [(Int, Double)] = [], total = 0.0
        for k in pts.indices.dropFirst() where shown[k - 1] && shown[k] && pts[k].t >= pts[k - 1].t {
            let len = hypot(Double(pts[k].point.x - pts[k - 1].point.x), Double(pts[k].point.y - pts[k - 1].point.y))
            segs.append((k, len)); total += len
        }
        guard total > 1e-9 else { return nil }
        var want = max(0, min(1, progress)) * total
        var k = segs[segs.count - 1].0, f = 1.0
        for (j, len) in segs {
            if want <= len { k = j; f = len > 1e-9 ? want / len : 1; break }
            want -= len
        }
        let a = pts[k - 1], b = pts[k], span = b.t - a.t
        if span <= 1e-12 {
            // repeated t: the walked line takes every point of that t, so the hiker stands on the last of them
            var e = k
            while e + 1 < pts.count, pts[e + 1].visible, pts[e + 1].t - b.t <= 1e-12 { e += 1 }
            return (pts[e].point, b.t)
        }
        if f >= 1 {
            var e = k
            while e + 1 < pts.count, pts[e + 1].visible, pts[e + 1].t - b.t <= 1e-12 { e += 1 }
            return (pts[e].point, b.t)
        }
        let p = CGPoint(x: Double(a.point.x) + Double(b.point.x - a.point.x) * f,
                        y: Double(a.point.y) + Double(b.point.y - a.point.y) * f)
        return (p, a.t + span * f)
    }

    /// Frame units of hidden route, before the walked line's first dash, dotted in the accent (the walked lead-in).
    public static let leadIn: CGFloat = 90
    /// A lead-in with fewer dots than this (a hidden stretch shorter than ~3 dot gaps) is left out.
    public static let leadInMinDots = 3

    /// Where the walked line comes out of hiding: the first drawn point of each walked run (visible runs at `upto`)
    /// whose route just before is hidden behind a ridge. The hidden stretch's last ``leadIn`` units are dotted in
    /// the accent, fading in toward the walked line, so the walk reads as coming from behind the ridge instead of
    /// starting from nothing on an open face. A run starting where the drawn route starts (its first point, cut at
    /// the frame or by `routeFrom`) has no lead-in, nor one coming out from behind houses or trees (`behindArt`
    /// anywhere on the hidden stretch): accent dots there would be painted over roofs and crowns.
    public static func walkEmerges(_ pts: [Point], upto: Double) -> [Int] {
        pts.indices.filter { f in
            guard f > 0 && f + 1 < pts.count && pts[f].visible && pts[f + 1].visible && !pts[f - 1].visible
                    && pts[f].t <= upto else { return false }
            var k = f - 1
            while k >= 0, !pts[k].visible {
                if pts[k].behindArt { return false }
                k -= 1
            }
            return true
        }
    }

    /// Dots spaced `gap` along `path` (from one spacing in), each with its distance to the path's end.
    public static func dots(along path: [CGPoint], gap: Double) -> [(CGPoint, Double)] {
        guard path.count > 1, gap > 0 else { return [] }
        let lens = zip(path, path.dropFirst()).map { hypot(Double($1.x - $0.x), Double($1.y - $0.y)) }
        let total = lens.reduce(0, +)
        var out: [(CGPoint, Double)] = [], carry = gap, done = 0.0
        for k in 1..<path.count {
            let a = path[k - 1], b = path[k], seg = lens[k - 1]
            var s = carry
            while s < seg - 0.5 * gap || (s < seg && k < path.count - 1) {
                let f = s / max(seg, 1e-9)
                out.append((CGPoint(x: Double(a.x) + Double(b.x - a.x) * f, y: Double(a.y) + Double(b.y - a.y) * f), total - done - s))
                s += gap
            }
            carry = s - seg; done += seg
        }
        return out
    }

    /// The visible runs of the route (the dashed line): consecutive visible points, split wherever the route
    /// passes out of sight. With `upto`, only the part walked by then: each run is cut at t = `upto`, its last
    /// point interpolated on the drawn segment (never a link to a point off the drawn route), so the walked line
    /// is always the visible dashes turned solid and never crosses a hidden stretch.
    public static func visibleRuns(_ pts: [Point], upto: Double = .infinity) -> [[CGPoint]] {
        var out: [[CGPoint]] = [], run: [CGPoint] = []
        for (k, q) in pts.enumerated() {
            if q.t > upto {
                if !run.isEmpty, k > 0, pts[k - 1].visible, q.visible {
                    let a = pts[k - 1], span = q.t - a.t
                    let f = span > 1e-12 ? max(0, min(1, (upto - a.t) / span)) : 0
                    let e = CGPoint(x: a.point.x + (q.point.x - a.point.x) * f, y: a.point.y + (q.point.y - a.point.y) * f)
                    if e != run[run.count - 1] { run.append(e) }
                }
                break
            }
            if q.visible { run.append(q.point) } else if !run.isEmpty { out.append(run); run = [] }
        }
        if !run.isEmpty { out.append(run) }
        return out
    }
}

/// A string of prayer flags between two supported ends, sagging as a catenary.
public struct FlagString: Sendable {
    public var from: CGPoint
    public var to: CGPoint
    public var sag: Double
    /// Flags along the string.
    public var flags: [FlagCloth]
    public var seed: UInt32
    /// What holds each end: a pole tip, a cairn, a rock on the ground, or the frame edge.
    public var fromSupport: FlagSupport
    public var toSupport: FlagSupport

    /// Point on the string at u (0...1) with a wind factor 0...1.
    public func point(_ u: Double, gust: Double = 0.6) -> CGPoint {
        let s = sag * (1 - 0.18 * gust)
        return CGPoint(x: Double(from.x) + Double(to.x - from.x) * u,
                       y: Double(from.y) + Double(to.y - from.y) * u + s * 4 * u * (1 - u))
    }

    /// Wind gust 0.2...1 at time t.
    public func gust(at t: Double) -> Double { 0.6 + 0.4 * sin(t * 0.7 + Double(seed % 97)) }

    /// Poses of the flags at time `t` (t = 0 for a still frame).
    public func poses(at t: Double) -> [FlagPose] {
        let g = gust(at: t)
        return flags.map { f in
            let p = point(f.u, gust: g)
            let q = point(min(1, f.u + 0.01), gust: g)
            let tangent = atan2(Double(q.y - p.y), Double(q.x - p.x)) * 180 / .pi
            let flutter = sin(t * 3.1 + f.phase) * 9 * g + f.lean
            let skew = 10 * g + sin(t * 2.3 + f.phase * 1.3) * 6
            return FlagPose(asset: f.asset, point: p, rotation: tangent + flutter, skew: skew, scale: f.scale, color: f.color, fade: f.fade)
        }
    }
}

public enum FlagSupport: Sendable, Hashable {
    case poleTip(CGPoint)
    case cairn(CGPoint)
    case groundStake(CGPoint)
    case offFrame
}

public struct FlagCloth: Sendable {
    public var u: Double
    public var asset: String
    public var scale: Double
    /// 0...4: blue, white, red, green, yellow (lungta order).
    public var color: Int
    public var fade: Double
    public var lean: Double
    public var phase: Double
}

public struct FlagPose: Sendable {
    public var asset: String
    public var point: CGPoint
    public var rotation: Double
    public var skew: Double
    public var scale: Double
    public var color: Int
    public var fade: Double
}

/// Birds: soaring raptors or a small flapping flock.
public struct BirdSpec: Sendable {
    public enum Kind: String, Sendable { case soar, flock }
    public var kind: Kind
    public var center: CGPoint
    public var radius: Double
    public var omega: Double
    public var phase: Double
    public var wingspan: Double
    public var speed: Double
    /// Flock member offsets (x, y, phase, wingspan).
    public var members: [SIMD4<Double>]

    /// Bird poses at time t: position, wingspan, wing lift, rotation (degrees).
    public func poses(at t: Double) -> [BirdPose] {
        switch kind {
        case .soar:
            let a = phase + t * omega
            let x = Double(center.x) + radius * cos(a)
            let y = Double(center.y) + radius * 0.32 * sin(a)
            let w = wingspan * (1 + 0.12 * sin(a))
            let beat = max(0, sin(t * 0.45 + phase * 3)) > 0.93 ? sin(t * 9) : 0
            return [BirdPose(point: CGPoint(x: x, y: y), wingspan: w, lift: w * (0.1 + 0.2 * beat), rotation: -10 * cos(a))]
        case .flock:
            let span = Double(SceneModel.frame.width) + 400
            return members.map { m in
                var x = (Double(center.x) + speed * t + m.x).truncatingRemainder(dividingBy: span)
                if x < 0 { x += span }
                x -= 200
                let y = Double(center.y) + m.y + 7 * sin(t * 1.4 + m.z)
                return BirdPose(point: CGPoint(x: x, y: y), wingspan: m.w, lift: m.w * 0.38 * sin(t * 13 + m.z * 2), rotation: 0)
            }
        }
    }
}

public struct BirdPose: Sendable {
    public var point: CGPoint
    public var wingspan: Double
    public var lift: Double
    public var rotation: Double
}

/// A tuft of grass in the near foreground, swaying.
public struct GrassTuft: Sendable {
    public var base: CGPoint
    public var height: Double
    public var lean: Double
    public var phase: Double
    public var material: String
}

/// Boats crossing the water.
public struct BoatLane: Sendable {
    public enum Kind: String, Sendable { case sail, ship }
    public var kind: Kind
    /// Asset to use, when one exists; nil = the theme's simple hull.
    public var asset: String?
    public var y: Double
    public var from: Double
    public var to: Double
    public var period: Double
    public var offset: Double
    public var size: Double
    public var reverse: Bool
    public var hull: String

    /// Boat position at time t.
    public func position(at t: Double) -> CGPoint {
        var ph = ((t + offset) / period).truncatingRemainder(dividingBy: 1)
        if ph < 0 { ph += 1 }
        let x = reverse ? to - (to - from) * ph : from + (to - from) * ph
        return CGPoint(x: x, y: y + sin(t * 1.3 + offset) * 0.5)
    }
}

/// A train along a polyline.
public struct TrainSpec: Sendable {
    public var path: [CGPoint]
    public var cars: Int
    public var carLength: Double
    public var carHeight: Double
    public var period: Double
    public var duty: Double
    public var reverse: Bool
    public var loco: String?
    public var colors: [String]
    public var band: String?
    public var freight: Bool

    /// Car poses (centre point, angle in radians) at time t; empty while the train is away.
    public func cars(at t: Double) -> [(CGPoint, Double, Int)] {
        let len = Self.length(path)
        guard len > 0 else { return [] }
        let total = Double(cars) * (carLength + 1.6)
        var ph = (t / period).truncatingRemainder(dividingBy: 1)
        if ph < 0 { ph += 1 }
        guard ph <= duty else { return [] }
        let head = (ph / duty) * (len + total * 2) - total
        var out: [(CGPoint, Double, Int)] = []
        for i in 0..<cars {
            let d0 = head - Double(i) * (carLength + 1.6)
            let dd = reverse ? len - d0 : d0
            if dd < -carLength || dd > len + carLength { continue }
            let (p, a) = Self.along(path, max(0, min(len, dd)))
            out.append((p, a, i))
        }
        return out
    }

    static func length(_ path: [CGPoint]) -> Double {
        var s = 0.0
        for i in 1..<max(1, path.count) { s += hypot(Double(path[i].x - path[i - 1].x), Double(path[i].y - path[i - 1].y)) }
        return s
    }

    static func along(_ path: [CGPoint], _ d0: Double) -> (CGPoint, Double) {
        var d = d0
        for i in 1..<path.count {
            let a = path[i - 1], b = path[i]
            let l = hypot(Double(b.x - a.x), Double(b.y - a.y))
            if d <= l || i == path.count - 1 {
                let t = l > 0 ? max(0, min(1, d / l)) : 0
                return (CGPoint(x: Double(a.x) + Double(b.x - a.x) * t, y: Double(a.y) + Double(b.y - a.y) * t), atan2(Double(b.y - a.y), Double(b.x - a.x)))
            }
            d -= l
        }
        return (path.first ?? .zero, 0)
    }
}
