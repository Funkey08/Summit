import AppKit
import SummitCore
import SwiftUI

/// The dot-matrix world (data/world-dots.json, Natural Earth land, public
/// domain) plus a simplified Antarctic band so the polar peaks stand on land.
struct WorldDots {
    var step: Double
    var latMax: Double
    var lonMin: Double
    var rows: [String]

    /// Map extent: everything from the Arctic edge down past the southernmost peaks.
    static let latTop = 82.0
    static let latBottom = -84.0

    private struct File: Decodable {
        var step: Double
        var latMax: Double
        var lonMin: Double
        var rows: [String]
    }

    static func load(from dir: URL?) -> WorldDots? {
        guard let dir, let data = try? Data(contentsOf: dir.appendingPathComponent("world-dots.json")),
              let f = try? JSONDecoder().decode(File.self, from: data) else { return nil }
        return WorldDots(step: f.step, latMax: f.latMax, lonMin: f.lonMin, rows: f.rows)
    }

    /// Land cells as (lon, lat) centres.
    func cells() -> [(Double, Double)] {
        var out: [(Double, Double)] = []
        for (i, row) in rows.enumerated() {
            let lat = latMax - Double(i) * step
            for (j, ch) in row.utf8.enumerated() where ch == UInt8(ascii: "1") {
                out.append((lonMin + Double(j) * step, lat))
            }
        }
        // Antarctica, simplified: an uneven coast near 66-72°S with the Ross and
        // Weddell Sea bays and the Antarctic Peninsula reaching north.
        var lon = -179.0
        while lon <= 179 {
            var coast = -68.0 + 1.6 * sin(lon * .pi / 47) - 1.2 * cos(lon * .pi / 23)
            if lon > 160 || lon < -150 { coast = -77.5 }            // Ross Sea / Ross Ice Shelf edge
            if lon > -62 && lon < -28 { coast = -74 }               // Weddell Sea
            if lon > -70 && lon < -56 { coast = -64 }               // Antarctic Peninsula
            var lat = (coast / step).rounded(.down) * step
            while lat >= -84 {
                out.append((lon, lat))
                lat -= step
            }
            lon += step
        }
        return out
    }
}

/// Text measurement for map labels (AppKit, so the layout matches what is drawn).
enum LabelMetrics {
    @MainActor private static var cache: [String: CGSize] = [:]

    @MainActor
    static func size(_ text: String, size: CGFloat, weight: NSFont.Weight) -> CGSize {
        let key = "\(text)|\(size)|\(weight.rawValue)"
        if let hit = cache[key] { return hit }
        let base = NSFont(name: "Avenir Next", size: size) ?? .systemFont(ofSize: size)
        let desc = base.fontDescriptor.addingAttributes([.traits: [NSFontDescriptor.TraitKey.weight: weight]])
        let font = NSFont(descriptor: desc, size: size) ?? base
        let s = (text as NSString).size(withAttributes: [.font: font])
        let out = CGSize(width: ceil(s.width), height: ceil(s.height))
        cache[key] = out
        return out
    }
}

/// One peak to draw and label on the map.
struct MapPeak: Identifiable {
    var id: String
    var point: CGPoint
    var label: String
    /// Marker half-size (triangle).
    var marker: CGFloat
    var fontSize: CGFloat
    var bold: Bool
    /// Placement order: lower first.
    var priority: Int
}

/// Where a label went: its box, and whether a leader line joins it to the marker.
struct LabelPlacement {
    var rect: CGRect
    var anchor: CGPoint
    var leader: Bool
}

/// Greedy label placement: each label tries the four spots beside its marker,
/// then rings of spots further out (drawn with a leader line), and takes the
/// first that stays inside the map and overlaps no placed label and no marker.
enum AtlasLabelLayout {
    static func place(_ peaks: [MapPeak], in bounds: CGRect, avoiding obstacles: [CGRect] = []) -> [String: LabelPlacement] {
        var placed: [String: LabelPlacement] = [:]
        var boxes: [CGRect] = []
        let fixed = obstacles
        var leaders: [(CGPoint, CGPoint)] = []
        let markers = peaks.map { p in
            CGRect(x: p.point.x - p.marker, y: p.point.y - p.marker, width: p.marker * 2, height: p.marker * 1.7)
        }
        let inner = bounds.insetBy(dx: 4, dy: 4)

        for p in peaks.sorted(by: { ($0.priority, $0.point.x) < ($1.priority, $1.point.x) }) {
            let sz = LabelMetrics.size(p.label, size: p.fontSize, weight: p.bold ? .semibold : .medium)
            let w = sz.width + 4, h = sz.height
            let c = p.point
            let gap = p.marker + 3
            var candidates: [(CGRect, Bool)] = [
                (CGRect(x: c.x + gap, y: c.y - h / 2, width: w, height: h), false),
                (CGRect(x: c.x - gap - w, y: c.y - h / 2, width: w, height: h), false),
                (CGRect(x: c.x - w / 2, y: c.y - p.marker - h - 1, width: w, height: h), false),
                (CGRect(x: c.x - w / 2, y: c.y + p.marker + 1, width: w, height: h), false),
            ]
            for r in [16.0, 26, 38, 52, 68, 86, 108, 132] {
                for k in 0..<16 {
                    let a = Double(k) / 16 * 2 * .pi
                    let ex = c.x + CGFloat(cos(a) * r), ey = c.y + CGFloat(sin(a) * r * 0.8)
                    // Anchor the label's near side at the ring point.
                    let x = cos(a) >= 0.2 ? ex : (cos(a) <= -0.2 ? ex - w : ex - w / 2)
                    let y = sin(a) >= 0.2 ? ey : (sin(a) <= -0.2 ? ey - h : ey - h / 2)
                    candidates.append((CGRect(x: x, y: y, width: w, height: h), true))
                }
            }
            // Strict pass first; then allow crossing leaders, then touching other markers.
            var best: (CGRect, Bool)?
            for strictness in 0..<3 where best == nil {
                for (rect, leader) in candidates {
                    guard inner.contains(rect) else { continue }
                    let padded = rect.insetBy(dx: -2, dy: -1)
                    if boxes.contains(where: { $0.intersects(padded) }) { continue }
                    if fixed.contains(where: { $0.intersects(padded) }) { continue }
                    if strictness < 2, markers.contains(where: { $0.intersects(padded) }) { continue }
                    if leader {
                        let end = nearestPoint(on: rect, to: c)
                        if boxes.contains(where: { segment(c, end, hits: $0) }) { continue }
                        if strictness < 1, leaders.contains(where: { segmentsCross($0.0, $0.1, c, end) }) { continue }
                    }
                    best = (rect, leader)
                    break
                }
            }
            // Nothing free (very dense): fall back to the nearest spot inside the map.
            let chosen = best ?? (clamp(candidates[0].0, into: inner), false)
            boxes.append(chosen.0)
            let anchor = nearestPoint(on: chosen.0, to: c)
            if chosen.1 { leaders.append((c, anchor)) }
            placed[p.id] = LabelPlacement(rect: chosen.0, anchor: anchor, leader: chosen.1)
        }
        return placed
    }

    static func nearestPoint(on r: CGRect, to p: CGPoint) -> CGPoint {
        CGPoint(x: min(max(p.x, r.minX), r.maxX), y: min(max(p.y, r.minY), r.maxY))
    }

    private static func clamp(_ r: CGRect, into b: CGRect) -> CGRect {
        var o = r
        o.origin.x = min(max(o.minX, b.minX), b.maxX - o.width)
        o.origin.y = min(max(o.minY, b.minY), b.maxY - o.height)
        return o
    }

    private static func segment(_ a: CGPoint, _ b: CGPoint, hits r: CGRect) -> Bool {
        let rr = r.insetBy(dx: 1, dy: 1)
        for i in 1..<10 {
            let t = CGFloat(i) / 10
            if rr.contains(CGPoint(x: a.x + (b.x - a.x) * t, y: a.y + (b.y - a.y) * t)) { return true }
        }
        return false
    }

    private static func segmentsCross(_ p1: CGPoint, _ p2: CGPoint, _ q1: CGPoint, _ q2: CGPoint) -> Bool {
        func cross(_ o: CGPoint, _ a: CGPoint, _ b: CGPoint) -> CGFloat { (a.x - o.x) * (b.y - o.y) - (a.y - o.y) * (b.x - o.x) }
        let d1 = cross(q1, q2, p1), d2 = cross(q1, q2, p2), d3 = cross(p1, p2, q1), d4 = cross(p1, p2, q2)
        return ((d1 > 0 && d2 < 0) || (d1 < 0 && d2 > 0)) && ((d3 > 0 && d4 < 0) || (d3 < 0 && d4 > 0))
    }
}
