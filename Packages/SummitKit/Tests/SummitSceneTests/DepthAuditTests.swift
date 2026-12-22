import CoreGraphics
import Foundation
import Testing
@testable import SummitScene

/// Diagnostic: things that stand on a ground but are painted over a NEARER ground, or art painted
/// under a farther thing standing on the same ground.
@Suite struct DepthAuditTests {
    static func contains(_ poly: [CGPoint], _ p: CGPoint) -> Bool {
        var inside = false
        var j = poly.count - 1
        for i in 0..<poly.count {
            let a = poly[i], b = poly[j]
            if (a.y > p.y) != (b.y > p.y), p.x < (b.x - a.x) * (p.y - a.y) / (b.y - a.y) + a.x { inside.toggle() }
            j = i
        }
        return inside
    }

    @Test func audit() throws {
        guard ProcessInfo.processInfo.environment["SUMMIT_DEPTH_AUDIT"] != nil else { return }
        let b = SceneBuilder(assets: Repo.assets)
        var lines: [String] = []
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            let s = b.build(mountain: m, progress: 0.4, hour: 12)
            for (stageName, list) in [("mid", s.mid), ("fore", s.fore)] {
                var groundAt: [Int: Int] = [:]   // surface -> index in list
                for (k, it) in list.enumerated() { if case .ground(let g) = it.kind, g.surface >= 0 { groundAt[g.surface] = k } }
                var over = 0, samples: [String] = []
                for (k, it) in list.enumerated() {
                    var base: CGPoint? = nil, gi: Int? = nil, what = ""
                    switch it.kind {
                    case .instance(let i):
                        if case .ground(let si) = i.support { base = i.anchor; gi = groundAt[si]; what = i.asset }
                    case .skyline(let L):
                        if let bb = L.buildings.first, let maxY = bb.outline.map(\.y).max() {
                            let xs = bb.outline.map(\.x)
                            base = CGPoint(x: (xs.min()! + xs.max()!) / 2, y: maxY - 2); what = "skyline"
                        }
                    default: break
                    }
                    guard let p = base else { continue }
                    // grounds drawn between this thing's own ground and it, that cover its base
                    let start = (gi ?? -1) + 1
                    if start > k {
                        over += 1
                        if samples.count < 4 { samples.append("\(what)@(\(Int(p.x)),\(Int(p.y))) BEFORE its own ground#\(start - 1)") }
                        continue
                    }
                    for h in start..<k {
                        if case .ground(let g) = list[h].kind, (gi == nil || h != gi), Self.contains(g.polygon, CGPoint(x: p.x, y: p.y - 1.5)) {
                            // a skyline has no ground index: only count grounds whose line is clearly above its base
                            over += 1
                            if samples.count < 4 { let own = gi.flatMap { if case .ground(let og) = list[$0].kind { return s.surfaces[og.surface].name } else { return nil } } ?? "?"; samples.append("\(what)@(\(Int(p.x)),\(Int(p.y))) on \(own) over \(g.surface >= 0 ? s.surfaces[g.surface].name : "ground#\(h)") d=\(Int(list[h].depth))/\(Int(it.depth))") }
                            break
                        }
                    }
                }
                if over > 0 { lines.append("\(e.id) [\(stageName)] over-nearer-ground: \(over)  \(samples.joined(separator: "; "))") }
            }
        }
        let out = lines.joined(separator: "\n")
        try out.write(toFile: ProcessInfo.processInfo.environment["SUMMIT_DEPTH_AUDIT"]!, atomically: true, encoding: .utf8)
    }
}
