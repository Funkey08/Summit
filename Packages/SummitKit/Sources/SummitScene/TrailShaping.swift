import CoreGraphics
import Foundation

/// Fits the trail's visibility (line of sight over the real terrain, baked into the data) to the ridges the
/// scene actually draws. The drawn silhouettes are simplified and the hero is exaggerated while the near
/// layers keep their height, so the data's visible/hidden switches often land mid-slope, where nothing in
/// the picture hides the path, and leave specks of trail shorter than one dash. This pass:
/// 1. ends each visible run where the path crosses behind a drawn ridge line (hero or near), when such a
///    crossing lies within ``snapReach`` of the data's switch, inserting the exact crossing point;
/// 2. closes hidden gaps that no drawn ridge explains (no ridge has the gap's points behind it while both
///    of its ends are in front), up to ``fillReach`` long;
/// 3. drops visible runs shorter than ``minRun`` (they read as stray dashes).
public enum TrailShaping {
    /// Frame units the run end may move to meet a ridge line.
    public static let snapReach = 70.0
    /// Longest hidden gap closed when no drawn ridge explains it.
    public static let fillReach = 90.0
    /// Shortest visible run kept (one dash period at the app's size is about 7 frame units).
    public static let minRun = 9.0
    /// Tolerance (frame units) for "at a ridge line" in ``stats``.
    public static let ridgeTolerance = 6.0

    /// The ridge's y at `x` (its line interpolated), nil outside its span.
    public static func ridgeY(_ pts: [CGPoint], _ x: Double) -> Double? {
        guard let first = pts.first, let last = pts.last, x >= Double(first.x), x <= Double(last.x) else { return nil }
        var lo = 0, hi = pts.count - 1
        while hi - lo > 1 {
            let mid = (lo + hi) / 2
            if Double(pts[mid].x) <= x { lo = mid } else { hi = mid }
        }
        let a = pts[lo], b = pts[hi]
        let dx = Double(b.x - a.x)
        if abs(dx) < 1e-9 { return min(Double(a.y), Double(b.y)) }
        let f = (x - Double(a.x)) / dx
        let y = Double(a.y) + Double(b.y - a.y) * f
        return y.isFinite ? y : nil
    }

    /// Lines that can hide the path: the hero and the near layers (far ranges sit behind it).
    static func occluders(_ ridges: [RidgeLayer]) -> [[CGPoint]] {
        ridges.filter { $0.role != .far }.map { $0.points.filter { $0.x.isFinite && $0.y.isFinite }.sorted { $0.x < $1.x } }
    }

    /// True when `p` is below (behind the face of) ridge `r`.
    static func inside(_ p: CGPoint, _ r: [CGPoint]) -> Bool {
        guard let y = ridgeY(r, Double(p.x)) else { return false }
        return Double(p.y) > y + 0.5
    }

    /// The point where segment a -> b meets ridge r (bisection on the sign of the height above the line).
    static func crossing(_ a: TrailModel.Point, _ b: TrailModel.Point, _ r: [CGPoint]) -> TrailModel.Point {
        var lo = 0.0, hi = 1.0
        let ina = inside(a.point, r)
        func at(_ f: Double) -> CGPoint {
            CGPoint(x: Double(a.point.x) + Double(b.point.x - a.point.x) * f, y: Double(a.point.y) + Double(b.point.y - a.point.y) * f)
        }
        for _ in 0..<24 {
            let m = (lo + hi) / 2
            if inside(at(m), r) == ina { lo = m } else { hi = m }
        }
        let f = (lo + hi) / 2
        return TrailModel.Point(point: at(f), visible: true, t: a.t + (b.t - a.t) * f)
    }

    static func dist(_ a: CGPoint, _ b: CGPoint) -> Double { hypot(Double(a.x - b.x), Double(a.y - b.y)) }

    /// Runs of equal visibility: (start, end inclusive, visible).
    static func runs(_ pts: [TrailModel.Point]) -> [(Int, Int, Bool)] {
        var out: [(Int, Int, Bool)] = []
        var s = 0
        for i in 1...max(1, pts.count) where i == pts.count || pts[i].visible != pts[s].visible {
            if s < pts.count { out.append((s, i - 1, pts[s].visible)) }
            s = i
        }
        return out
    }

    public static func length(_ pts: [TrailModel.Point], _ a: Int, _ b: Int) -> Double {
        var l = 0.0
        if b > a { for k in (a + 1)...b { l += dist(pts[k - 1].point, pts[k].point) } }
        return l
    }

    public static func shape(_ input: [TrailModel.Point], ridges: [RidgeLayer]) -> [TrailModel.Point] {
        guard input.count > 2 else { return input }
        let occ = occluders(ridges)
        var pts = input
        // 1. snap switches to drawn ridge lines
        var i = 0
        while i < pts.count - 1 {
            let a = pts[i], b = pts[i + 1]
            if a.visible && !b.visible {
                // walk forward over the hidden points to where the path goes behind a ridge
                var reach = 0.0, j = i + 1, found: (Int, Int)? = nil
                while j < pts.count, !pts[j].visible, reach <= snapReach {
                    if let r = occ.firstIndex(where: { !inside(pts[j - 1].point, $0) && inside(pts[j].point, $0) }) { found = (j, r); break }
                    reach += dist(pts[j - 1].point, pts[j].point); j += 1
                }
                if let (j, r) = found {
                    for k in (i + 1)..<j { pts[k].visible = true }
                    var c = crossing(pts[j - 1], pts[j], occ[r]); c.visible = true
                    pts.insert(c, at: j)
                    i = j + 1
                    continue
                }
            } else if !a.visible && b.visible {
                // walk back over the hidden points to where the path comes out from behind a ridge
                var reach = 0.0, j = i, found: (Int, Int)? = nil
                while j >= 0, !pts[j].visible, reach <= snapReach {
                    if let r = occ.firstIndex(where: { inside(pts[j].point, $0) && !inside(pts[j + 1].point, $0) }) { found = (j, r); break }
                    if j > 0 { reach += dist(pts[j - 1].point, pts[j].point) }
                    j -= 1
                }
                if let (j, r) = found {
                    for k in stride(from: j + 1, through: i, by: 1) { pts[k].visible = true }
                    var c = crossing(pts[j], pts[j + 1], occ[r]); c.visible = true
                    pts.insert(c, at: j + 1)
                    i += 2
                    continue
                }
            }
            i += 1
        }
        // 2. close hidden gaps no drawn ridge explains
        for (s, e, vis) in runs(pts) where !vis && s > 0 && e < pts.count - 1 {
            let a = pts[s - 1].point, b = pts[e + 1].point
            let explained = occ.contains { r in !inside(a, r) && !inside(b, r) && (s...e).contains { inside(pts[$0].point, r) } }
                || occ.contains { r in (inside(a, r) != inside(b, r)) }
            if !explained && length(pts, s - 1, e + 1) <= fillReach { for k in s...e { pts[k].visible = true } }
        }
        // 3. drop specks
        return dropSpecks(pts)
    }

    /// A route point this far (frame units) or less above a standing thing's foot passes in front of it.
    public static let footClear: CGFloat = 3

    /// Dashes shorter than this (frame units) between two stretches hidden behind houses or trees stay hidden.
    public static let bridgeRun = 30.0

    /// Widens hidden gaps between two visible runs that are shorter than ``minRun`` or than five points (a thin trunk or a roof corner
    /// over the route: they would draw as one stray dot) by hiding the neighbouring points on both sides until the
    /// gap is a real hidden stretch.
    public static func widenGaps(_ input: [TrailModel.Point]) -> [TrailModel.Point] {
        var pts = input
        for (s0, e0, vis) in runs(input) where !vis && s0 > 0 && e0 < input.count - 1 {
            var s = s0, e = e0
            while (length(pts, s - 1, e + 1) < minRun || e - s < 4) && (s > 1 || e < pts.count - 2) {
                if s > 1 { s -= 1; pts[s].visible = false }
                if e < pts.count - 2 { e += 1; pts[e].visible = false }
            }
        }
        return pts
    }

    /// Hides visible runs shorter than ``minRun`` (they read as stray dashes); a route that is one run stays.
    public static func dropSpecks(_ input: [TrailModel.Point]) -> [TrailModel.Point] {
        var pts = input
        for (s, e, vis) in runs(pts) where vis && length(pts, s, e) < minRun && !(s == 0 && e == pts.count - 1) {
            for k in s...e { pts[k].visible = false }
        }
        return pts
    }

    /// Visibility of the path at trail fraction `t` (the nearer of the bracketing points).
    public static func visible(_ pts: [TrailModel.Point], at t: Double) -> Bool? {
        guard !pts.isEmpty else { return nil }
        if t <= pts[0].t { return pts[0].visible }
        for k in 1..<pts.count where pts[k].t >= t {
            let a = pts[k - 1], b = pts[k]
            if a.visible == b.visible { return a.visible }
            return (t - a.t) < (b.t - t) ? a.visible : b.visible
        }
        return pts[pts.count - 1].visible
    }

    /// Counts for the trail audit, inside `view` (frame coordinates).
    public struct Stats: Sendable {
        public var runs = 0
        /// Visible runs shorter than one dash period at the app's size.
        public var specks = 0
        /// Run ends (a visible/hidden switch) with no drawn ridge line within ``ridgeTolerance``.
        public var midSlopeEnds = 0
        /// Hidden runs in view whose path is shorter than ``minRun`` (they draw as one or two stray dots).
        public var strayHidden = 0
    }

    public static func stats(_ trail: TrailModel, ridges: [RidgeLayer], view: CGRect, speck: Double = 7) -> Stats {
        let occ = occluders(ridges)
        let pts = trail.points
        var st = Stats()
        guard pts.count > 1 else { return st }
        let inner = view.insetBy(dx: 4, dy: 4)
        func atRidge(_ p: CGPoint) -> Bool {
            occ.contains { r in ridgeY(r, Double(p.x)).map { abs($0 - Double(p.y)) <= ridgeTolerance } ?? false }
        }
        for (s, e, vis) in runs(pts) {
            if !vis {
                if (s...e).contains(where: { view.contains(pts[$0].point) }), length(pts, max(0, s - 1), min(pts.count - 1, e + 1)) < speck { st.strayHidden += 1 }
                continue
            }
            guard (s...e).contains(where: { view.contains(pts[$0].point) }) else { continue }
            st.runs += 1
            if length(pts, s, e) < speck { st.specks += 1 }
            if s > 0, inner.contains(pts[s].point), !atRidge(pts[s].point) { st.midSlopeEnds += 1 }
            if e < pts.count - 1, inner.contains(pts[e].point), !atRidge(pts[e].point) { st.midSlopeEnds += 1 }
        }
        return st
    }
}
