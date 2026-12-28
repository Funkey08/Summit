import Foundation

/// Pacing and hiker state for a picture look's own route (`trail.json`: points `[x, y, t]` in 1280 x 820
/// image px, t = route progress 0...1).
///
/// The climb's progress walks the WHOLE route by its real t, visible and hidden stretches alike, so at
/// progress 0.4 the hiker is 40% of the way up even when only the top of the route shows. The walked line is
/// drawn only where the route shows; the hiker is solid where it shows, outlined (an accent ring, as Colour
/// Block draws it behind a ridge) where nearer ground covers it inside the picture, and not drawn off the
/// picture.
public enum LookRoute {
    public struct Point: Sendable, Hashable {
        public var x: Double, y: Double, t: Double
        public init(x: Double, y: Double, t: Double) { self.x = x; self.y = y; self.t = t }
    }

    public enum Hiker: Sendable, Hashable { case solid, outlined, hidden }

    /// Picture size in image px.
    public static let imageW = 1280.0, imageH = 820.0

    /// Route t for climb progress `p`: the real t along the whole route, clamped to the route's own t range
    /// (a route that starts at t 0.2 keeps its hiker at its first point until then).
    public static func routeT(_ p: Double, points: [Point]) -> Double {
        guard let a = points.first?.t, let b = points.last?.t else { return p }
        return max(a, min(b, p))
    }

    /// The route point at route t (linear between points; points sorted by t).
    public static func point(at t: Double, points: [Point]) -> (x: Double, y: Double) {
        guard let last = points.last else { return (0, 0) }
        guard let i = points.firstIndex(where: { $0.t >= t }) else { return (last.x, last.y) }
        if i == 0 { return (points[0].x, points[0].y) }
        let a = points[i - 1], b = points[i]
        let u = b.t > a.t ? (t - a.t) / (b.t - a.t) : 1
        return (a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u)
    }

    /// How the hiker at route point (x, y) is drawn: solid where the route shows, outlined where it is
    /// covered inside the picture, hidden off the picture.
    public static func hiker(x: Double, y: Double, shows: (Double, Double) -> Bool) -> Hiker {
        if shows(x, y) { return .solid }
        let inside = x >= 0 && x < imageW && y >= 0 && y < imageH
        return inside ? .outlined : .hidden
    }

    /// Route t and hiker state for climb progress `p` in one call.
    public static func pace(_ p: Double, points: [Point], shows: (Double, Double) -> Bool) -> (t: Double, hiker: Hiker) {
        let t = routeT(p, points: points)
        let c = point(at: t, points: points)
        return (t, hiker(x: c.x, y: c.y, shows: shows))
    }

    /// Shortest shown stretch (image px at 1280 x 820) of a projected route worth drawing: anything shorter
    /// reads as a stub (a few dashes ending mid-air or on a roof), so it is dropped. 96 px = 7.5% of the
    /// picture's width: 48 kept Aconcagua Golden Age's ~67 px mid-face stub.
    public static let minRun = 96.0

    /// Length of a polyline in px.
    public static func length(_ run: [(x: Double, y: Double)]) -> Double {
        guard run.count > 1 else { return 0 }
        return (1..<run.count).reduce(0) { $0 + hypot(run[$1].x - run[$1 - 1].x, run[$1].y - run[$1 - 1].y) }
    }

    /// The runs at least `minLength` px long (in order); empty = draw no route at all.
    public static func longRuns(_ runs: [[(x: Double, y: Double)]], minLength: Double = minRun) -> [[(x: Double, y: Double)]] {
        runs.filter { length($0) >= minLength }
    }

    /// How a hiker on a stretch that does not show is marked.
    /// `lastSeen` (default): once the hiker has passed a stretch in view, a small outlined marker where it was
    /// last seen (the walked line ends there); before any stretch in view, the Colour Block way (`ring`).
    /// `ahead`: as `lastSeen`, but before any stretch in view the marker waits where the hiker will come into
    /// view (on Half Dome / Denali that is at the summit at 40%, which reads as nearly there).
    /// `ring`: always the Colour Block way (an outlined ring at the true, covered position; nothing when the
    /// position is off the picture).
    public enum HiddenMark: String, Sendable { case lastSeen, ahead, ring }

    /// Whether to draw the last-seen marker for a result of `lastSeen(t:points:shows:)` under `mode`.
    public static func marksLastSeen(passed: Bool, mode: HiddenMark = hiddenMark) -> Bool {
        switch mode {
        case .lastSeen: return passed
        case .ahead: return true
        case .ring: return false
        }
    }

    /// Default: `lastSeen`. Snapshot env `SUMMIT_HIDDEN_WALKER=ahead|ring` shows the others for review.
    public static let hiddenMark: HiddenMark =
        ProcessInfo.processInfo.environment["SUMMIT_HIDDEN_WALKER"].flatMap(HiddenMark.init(rawValue:)) ?? .lastSeen

    /// Where to mark a hiker at route t whose own point does not show: the last route point at or before t
    /// that shows (walking back along the route in `step` px samples), else the first one after t (the route
    /// has not come into view yet: the marker waits where the hiker will appear), else nil (nothing shows).
    public static func lastSeen(t: Double, points: [Point], shows: (Double, Double) -> Bool,
                                step: Double = 2) -> (x: Double, y: Double, t: Double, passed: Bool)? {
        guard points.count > 1 else {
            if let p = points.first, shows(p.x, p.y) { return (p.x, p.y, p.t, true) }
            return nil
        }
        var samples: [(x: Double, y: Double, t: Double)] = [(points[0].x, points[0].y, points[0].t)]
        for i in 1..<points.count {
            let a = points[i - 1], b = points[i]
            let n = max(1, Int((hypot(b.x - a.x, b.y - a.y) / step).rounded(.up)))
            for s in 1...n {
                let u = Double(s) / Double(n)
                samples.append((a.x + (b.x - a.x) * u, a.y + (b.y - a.y) * u, a.t + (b.t - a.t) * u))
            }
        }
        if let s = samples.last(where: { $0.t <= t && shows($0.x, $0.y) }) { return (s.x, s.y, s.t, true) }
        if let s = samples.first(where: { $0.t > t && shows($0.x, $0.y) }) { return (s.x, s.y, s.t, false) }
        return nil
    }
}
