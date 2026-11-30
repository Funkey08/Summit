import Foundation

/// Where the hiker is on the trail at a fraction t (`trailPointAt` in core.js).
public struct TrailPosition: Sendable, Hashable {
    public var x: Double
    public var y: Double
    /// Metres.
    public var elevation: Double
    /// Whether the hiker can be seen from the viewpoint.
    public var visible: Bool
    /// Index of the segment's starting point.
    public var index: Int
}

/// The session engine's trail and clock maths (port of core.js).
public enum Climb {
    /// In-game hour (may exceed 24) at trail fraction `t` from `[t, hour]`
    /// keyframes, piecewise linear; 12 with no keyframes.
    public static func clockHour(_ clock: [ClockKey], at t: Double) -> Double {
        guard let first = clock.first else { return 12 }
        let tt = JS.clamp(t, 0, 1)
        if tt <= first.t { return first.hour }
        for i in 1..<Swift.max(1, clock.count) {
            let k1 = clock[i]
            let k0 = clock[i - 1]
            if tt <= k1.t {
                let f = k1.t == k0.t ? 1 : (tt - k0.t) / (k1.t - k0.t)
                return k0.hour + (k1.hour - k0.hour) * f
            }
        }
        return clock[clock.count - 1].hour
    }

    /// Position on a trail at fraction `t` (clamped to 0...1): interpolated x, y,
    /// elevation, visibility of the nearer end, and the segment index. Nil for an empty trail.
    public static func trailPoint(_ points: [TrailPoint], at t: Double) -> TrailPosition? {
        guard !points.isEmpty else { return nil }
        let tt = JS.clamp(t, 0, 1)
        var lo = 0
        var hi = points.count - 1
        if tt <= points[0].t {
            let p = points[0]
            return TrailPosition(x: p.x, y: p.y, elevation: p.elevation, visible: p.visible, index: 0)
        }
        if tt >= points[hi].t {
            let p = points[hi]
            return TrailPosition(x: p.x, y: p.y, elevation: p.elevation, visible: p.visible, index: hi)
        }
        while hi - lo > 1 {
            let mid = (lo + hi) >> 1
            if points[mid].t <= tt { lo = mid } else { hi = mid }
        }
        let a = points[lo]
        let b = points[hi]
        let f = b.t == a.t ? 0 : (tt - a.t) / (b.t - a.t)
        return TrailPosition(
            x: a.x + (b.x - a.x) * f,
            y: a.y + (b.y - a.y) * f,
            elevation: a.elevation + (b.elevation - a.elevation) * f,
            visible: f < 0.5 ? a.visible : b.visible,
            index: lo
        )
    }

    /// The next camp strictly ahead of `t` (nil once all are passed).
    public static func nextCamp(_ camps: [Camp], after t: Double) -> Camp? {
        camps.first { $0.t > t + 1e-6 }
    }

    /// The last camp at or behind `t`.
    public static func lastCamp(_ camps: [Camp], at t: Double) -> Camp? {
        camps.last { $0.t <= t + 1e-6 }
    }
}

extension Mountain.Trail {
    /// The hiker's position at trail fraction `t`.
    public func position(at t: Double) -> TrailPosition? { Climb.trailPoint(points, at: t) }
    /// The in-game hour at trail fraction `t`.
    public func hour(at t: Double) -> Double { Climb.clockHour(clock, at: t) }
    /// The next camp strictly ahead of `t`.
    public func nextCamp(after t: Double) -> Camp? { Climb.nextCamp(camps, after: t) }
    /// The last camp at or behind `t`.
    public func lastCamp(at t: Double) -> Camp? { Climb.lastCamp(camps, at: t) }
}
