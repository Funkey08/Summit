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
}
