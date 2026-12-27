import CoreGraphics
import Foundation
import SummitCore
@testable import SummitPosterTheme
@testable import SummitScene
import Testing

// MARK: fixtures

enum Repo {
    static let root: URL = {
        var dir = URL(fileURLWithPath: #filePath)
        for _ in 0..<8 {
            dir = dir.deletingLastPathComponent()
            if FileManager.default.fileExists(atPath: dir.appendingPathComponent("extension/data/catalog.json").path) { return dir }
        }
        return dir
    }()
    static let library: MountainLibrary = try! MountainLibrary(directory: root.appendingPathComponent("extension/data"))
    static let assets: AssetLibrary = try! AssetLibrary(directory: root.appendingPathComponent("assets/scenery"))
    static let hours: [Double?] = [2, 6.2, 12, 19.3]
}

func elements(_ p: CGPath) -> [(CGPathElementType, [CGPoint])] {
    var out: [(CGPathElementType, [CGPoint])] = []
    p.applyWithBlock { e in
        let n: Int
        switch e.pointee.type {
        case .moveToPoint, .addLineToPoint: n = 1
        case .addQuadCurveToPoint: n = 2
        case .addCurveToPoint: n = 3
        default: n = 0
        }
        out.append((e.pointee.type, (0..<n).map { e.pointee.points[$0] }))
    }
    return out
}

// MARK: SVG path parser

@Suite("Scene route edits")
struct RouteEditTests {
    @Test func routeEditsReplaceARangeAndKeepTheDataT() {
        let pts = (0..<6).map { TrailPoint(x: Double($0) * 10, y: 0, elevation: Double($0) * 100, visible: true, t: Double($0) / 5) }
        let edit = JSONValue.object(["from": .number(2), "to": .number(3),
                                     "points": .array([.array([.number(25), .number(5), .number(0)])])])
        let out = SceneBuilder.routeEdited(pts, edits: [edit])
        #expect(out.count == 5)
        #expect(out[2].x == 25 && out[2].y == 5 && !out[2].visible)
        #expect(out[2].t > pts[1].t && out[2].t < pts[4].t)
        #expect(out[3].t == pts[4].t && out.last?.t == 1)
    }
}

@Suite("SVG path parser")
struct SVGPathTests {
    @Test func absoluteCommands() throws {
        let e = elements(try SVGPath.parse("M 0,0 L 10,0 C 10,5 5,10 0,10 Q -5,5 0,0 Z"))
        #expect(e.map(\.0) == [.moveToPoint, .addLineToPoint, .addCurveToPoint, .addQuadCurveToPoint, .closeSubpath])
        #expect(e[1].1 == [CGPoint(x: 10, y: 0)])
        #expect(e[2].1 == [CGPoint(x: 10, y: 5), CGPoint(x: 5, y: 10), CGPoint(x: 0, y: 10)])
        #expect(e[3].1 == [CGPoint(x: -5, y: 5), CGPoint(x: 0, y: 0)])
    }

    @Test func relativeCommands() throws {
        let e = elements(try SVGPath.parse("m 10,10 l 5,0 c 0,5 -5,5 -5,0 q 2,-3 4,0 z"))
        #expect(e[0].1 == [CGPoint(x: 10, y: 10)])
        #expect(e[1].1 == [CGPoint(x: 15, y: 10)])
        #expect(e[2].1 == [CGPoint(x: 15, y: 15), CGPoint(x: 10, y: 15), CGPoint(x: 10, y: 10)])
        #expect(e[3].1 == [CGPoint(x: 12, y: 7), CGPoint(x: 14, y: 10)])
    }

    @Test func implicitRepeatAndCompactNumbers() throws {
        // after M, extra pairs are line-tos; "1-2" and ".5.5" and exponents parse
        let e = elements(try SVGPath.parse("M0 0 10 0 10-10 .5.5 1e1,2E-1"))
        #expect(e.map(\.0) == [.moveToPoint, .addLineToPoint, .addLineToPoint, .addLineToPoint, .addLineToPoint])
        #expect(e[2].1 == [CGPoint(x: 10, y: -10)])
        #expect(e[3].1 == [CGPoint(x: 0.5, y: 0.5)])
        #expect(abs(e[4].1[0].x - 10) < 1e-9 && abs(e[4].1[0].y - 0.2) < 1e-9)
        let rel = elements(try SVGPath.parse("m1,1 2,0 0,2"))
        #expect(rel.last!.1 == [CGPoint(x: 3, y: 3)])
    }

    @Test func horizontalVerticalAndSmooth() throws {
        let e = elements(try SVGPath.parse("M0,0 H10 V5 h-2 v-1 S 2,2 0,0 T 4,4"))
        #expect(e[1].1 == [CGPoint(x: 10, y: 0)])
        #expect(e[2].1 == [CGPoint(x: 10, y: 5)])
        #expect(e[3].1 == [CGPoint(x: 8, y: 5)])
        #expect(e[4].1 == [CGPoint(x: 8, y: 4)])
        #expect(e[5].0 == .addCurveToPoint)
        #expect(e[6].0 == .addQuadCurveToPoint)
    }

    @Test func arcsBecomeCurves() throws {
        let p = try SVGPath.parse("M0,0 A10,10 0 0 1 20,0")
        let e = elements(p)
        #expect(e.count >= 2)
        #expect(e.allSatisfy { $0.0 == .moveToPoint || $0.0 == .addCurveToPoint })
        let end = e.last!.1.last!
        #expect(abs(end.x - 20) < 1e-6 && abs(end.y) < 1e-6)
        // a half circle of radius 10 bulges 10 units
        #expect(abs(p.boundingBoxOfPath.height - 10) < 0.5)
    }

    @Test func multipleSubpaths() throws {
        let e = elements(try SVGPath.parse("M0,0 L1,0 Z M5,5 l1,1 Z"))
        #expect(e.filter { $0.0 == .moveToPoint }.count == 2)
        #expect(e.filter { $0.0 == .closeSubpath }.count == 2)
    }

    @Test func errors() {
        #expect(throws: SVGPath.ParseError.self) { try SVGPath.parse("L 1,1") }
        #expect(throws: SVGPath.ParseError.self) { try SVGPath.parse("M 1") }
        #expect(throws: SVGPath.ParseError.self) { try SVGPath.parse("M 1,1 X 2,2") }
    }
}

// MARK: assets

@Suite("Asset library")
struct AssetTests {
    @Test func parsesAnAssetFile() throws {
        let svg = """
        <svg xmlns="http://www.w3.org/2000/svg" viewBox="-8 -104 16 106" data-kind="structure.flagpole" data-height-m="4.5" data-lighting="left" data-tip="1.4 -99" data-ref="pole">
          <path class="pole base" d="M -1.7,1.5 L 2.1,-99.5 Z"/>
          <path class="pole line" d="M -1.3,-22 L 1.3,-22" fill="none" stroke-width="0.6" stroke-linecap="round"/>
        </svg>
        """
        let a = try SceneryAsset(name: "structure/flag-pole-x", svg: svg)
        #expect(a.kind == "structure.flagpole")
        #expect(a.heightM == 4.5)
        #expect(a.tip == CGPoint(x: 1.4, y: -99))
        #expect(a.unitHeight == 102)
        #expect(a.layers.count == 2)
        #expect(a.layers[1].tone == .line && a.layers[1].strokeWidth == 0.6)
        #expect(a.basePath(of: "pole") != nil)
    }

    @Test func topAnchoredCloth() throws {
        let svg = #"<svg viewBox="-1 -1 13 14" data-height-m="0.3" data-anchor="top"><path class="cloth base" d="M0,0 L10,0 L10,11 Z"/></svg>"#
        let a = try SceneryAsset(name: "cloth/x", svg: svg)
        #expect(a.anchorTop)
        #expect(a.unitHeight == 12)
    }

    @Test func repoLibraryLoadsCleanly() {
        let lib = Repo.assets
        #expect(lib.assets.count >= 30)
        #expect(lib.failures.isEmpty, "\(lib.failures)")
        #expect(!lib.variants("tree/maple").isEmpty)
        #expect(lib.variants("tree/maple").allSatisfy { $0.hasPrefix("tree/maple-") })
        for a in lib.assets.values {
            #expect(a.heightM > 0)
            #expect(!a.layers.isEmpty, "\(a.name) has no paths")
        }
    }

    @Test func mappingParsesWeightedChoices() throws {
        let json = ##"{"biomes": {"alpine": {"trees": [["tree/fir", "conifer", 3], "tree/pine"]}}, "features": {"town.japan": ["house/minka"]}, "leaf": {"x": ["#000000", "#111111", "#222222"]}}"##
        let m = try BiomeMapping(json: Data(json.utf8))
        #expect(m.biomes["alpine"]?["trees"] == [AssetChoice("tree/fir", "conifer", 3), AssetChoice("tree/pine")])
        #expect(m.features["town.japan"] == [AssetChoice("house/minka")])
        #expect(m.leaf["x"]?.count == 3)
    }

    @Test func unknownKindsDegradeGracefully() {
        let mapping = FeatureMapping(assets: Repo.assets, mountainID: "x", biome: "alpine", season: .summer, latitude: 45)
        #expect(mapping.trees("no-such-tree").isEmpty)
        #expect(mapping.landmark("no-such-landmark").isEmpty)
        var f = Repo.library.entries.first.flatMap { try? Repo.library.mountainWithLandscape(id: $0.id) }!
        f.landscape = Landscape(fields: ["features": .array([.object(["type": .string("ufo"), "x": .number(3)]),
                                                             .object(["type": .string("trees"), "at": .array([.array([.number(100), .number(880), .number(40), .string("moonTree")])])])])])
        // the old landscape path (no composition), whichever peak comes first in the catalog
        let scene = SceneBuilder(assets: Repo.assets, compositions: [:]).build(mountain: f, progress: 0.3)
        #expect(scene.skipped.contains("feature.ufo"))
    }
}

// MARK: builder

@Suite("Scene builder")
struct BuilderTests {
    func fingerprint(_ s: SceneModel) -> String {
        (s.instances.map { "\($0.asset)@\(Int($0.anchor.x * 10)),\(Int($0.anchor.y * 10))x\(Int($0.scale * 1000))" }
            + s.backClouds.map { "\($0.asset)@\(Int($0.anchor.x)),\(Int($0.anchor.y))" }
            + s.ridges.map { "\($0.points.count)/\($0.faces.count)/\($0.snow.count)" }).joined(separator: ";")
    }

    @Test func deterministicForASeed() throws {
        let m = try Repo.library.mountainWithLandscape(id: "kilimanjaro")
        let b = SceneBuilder(assets: Repo.assets)
        let a1 = b.build(mountain: m, progress: 0.4, hour: 12, seed: 7, size: CGSize(width: 1600, height: 900))
        let a2 = b.build(mountain: m, progress: 0.4, hour: 12, seed: 7, size: CGSize(width: 1600, height: 900))
        let c = b.build(mountain: m, progress: 0.4, hour: 12, seed: 8, size: CGSize(width: 1600, height: 900))
        #expect(fingerprint(a1) == fingerprint(a2))
        #expect(fingerprint(a1) != fingerprint(c))
        #expect(!a1.instances.isEmpty)
    }

    @Test func everyPeakBuildsAtFourHours() throws {
        let b = SceneBuilder(assets: Repo.assets)
        #expect(Repo.library.entries.count == 48)
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            for h in Repo.hours {
                let s = b.build(mountain: m, progress: 0.4, hour: h, size: CGSize(width: 1200, height: 675))
                #expect(s.ridges.count == m.layers.count, "\(e.id)")
                #expect(s.viewport.width > 0 && s.viewport.maxX <= 1600.5 && s.viewport.maxY <= 900.5, "\(e.id)")
                // the route may be cut to the frame and gain the points where it meets a ridge line; it stays in
                // order and always keeps the summit end
                let ordered = zip(s.trail.points, s.trail.points.dropFirst()).allSatisfy { $0.t <= $1.t }
                #expect(ordered && s.trail.points.last?.t == 1, "\(e.id)")
                for r in s.ridges { #expect(r.points.allSatisfy { $0.x.isFinite && $0.y.isFinite }, "\(e.id)") }
                for i in s.instances { #expect(i.scale.isFinite && i.scale > 0, "\(e.id) \(i.asset)") }
            }
        }
    }

    /// Routes that start behind or beside the viewpoint (Kosciuszko from its lookout, Mount Kenya, Mount Stanley,
    /// Half Dome) must not throw points across the frame, and the hiker stays in view on every peak.
    @Test func routeStaysOnFrameAndHikerInView() throws {
        let b = SceneBuilder(assets: Repo.assets)
        let box = CGRect(x: 0, y: 0, width: 1600, height: 900).insetBy(dx: -TrailModel.routeMargin, dy: -TrailModel.routeMargin)
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            for p in [0.05, 0.4, 0.95] {
                let s = b.build(mountain: m, progress: p, hour: 12, size: CGSize(width: 1280, height: 820), focusX: 0.5)
                let inBox = s.trail.points.allSatisfy { box.insetBy(dx: -0.01, dy: -0.01).contains($0.point) }
                #expect(inBox, "\(e.id) route point outside the frame margin at \(p)")
                let h = try #require(s.trail.hiker, "\(e.id)")
                #expect(s.viewport.contains(h), "\(e.id) hiker off screen at \(p): \(h)")
            }
        }
        // the cut itself: a prefix wrapping behind the viewer is dropped, an excursion is clamped to the box
        let P = { (x: Double, y: Double, t: Double) in TrailModel.Point(point: CGPoint(x: x, y: y), visible: true, t: t) }
        let cut = TrailModel.onFrame([P(11000, 930, 0), P(-9400, 915, 0.1), P(100, 700, 0.2), P(-5000, 600, 0.3), P(800, 300, 1)],
                                     frame: CGRect(x: 0, y: 0, width: 1600, height: 900))
        #expect(cut.map(\.t) == [0.2, 0.3, 1])
        #expect(cut[1].point == CGPoint(x: -TrailModel.routeMargin, y: 600))
        let k = TrailModel.holdIndex(cut, hiker: CGPoint(x: -3000, y: 650), progress: 0.25, view: CGRect(x: 0, y: 0, width: 1600, height: 900))
        #expect(k == 0)
        #expect(TrailModel.holdIndex(cut, hiker: CGPoint(x: 500, y: 500), progress: 0.5, view: CGRect(x: 0, y: 0, width: 1600, height: 900)) == nil)
    }

    /// Distance from `p` to the segment ab.
    static func segDist(_ p: CGPoint, _ a: CGPoint, _ b: CGPoint) -> Double {
        let dx = Double(b.x - a.x), dy = Double(b.y - a.y), l2 = dx * dx + dy * dy
        let f = l2 > 0 ? max(0, min(1, (Double(p.x - a.x) * dx + Double(p.y - a.y) * dy) / l2)) : 0
        return hypot(Double(p.x - a.x) - f * dx, Double(p.y - a.y) - f * dy)
    }

    /// True when every walked run lies on the visible run it starts in: walked = visible dashes turned solid.
    static func walkedInsideVisible(_ walked: [[CGPoint]], _ visible: [[CGPoint]]) -> Bool {
        guard walked.count <= visible.count else { return false }
        for (w, v) in zip(walked, visible) {
            guard w.count <= v.count + 1, w.first == v.first else { return false }
            for (i, p) in w.enumerated() where p != v[min(i, v.count - 1)] {
                // only the last walked point may differ: cut on the visible segment it ends in
                guard i == w.count - 1, i > 0, i < v.count, segDist(p, v[i - 1], v[i]) < 1e-6 else { return false }
            }
        }
        return true
    }

    @Test func walkedRunsStayOnVisibleRuns() throws {
        // a hidden stretch between two visible runs: the walked line stops at the switch and resumes after it
        let P = { (x: Double, v: Bool, t: Double) in TrailModel.Point(point: CGPoint(x: x, y: 500), visible: v, t: t) }
        let pts = [P(0, true, 0), P(100, true, 0.2), P(200, false, 0.4), P(300, false, 0.6), P(400, true, 0.8), P(500, true, 1)]
        #expect(TrailModel.visibleRuns(pts).count == 2)
        #expect(TrailModel.visibleRuns(pts, upto: 0.5) == [[CGPoint(x: 0, y: 500), CGPoint(x: 100, y: 500)]])
        #expect(TrailModel.visibleRuns(pts, upto: 0.9).last == [CGPoint(x: 400, y: 500), CGPoint(x: 450, y: 500)])
        // every peak at every checked progress
        let b = SceneBuilder(assets: Repo.assets)
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            for p in [0.05, 0.4, 0.95] {
                let tr = b.build(mountain: m, progress: p, hour: 12).trail
                let ok = Self.walkedInsideVisible(TrailModel.visibleRuns(tr.points, upto: tr.progress), TrailModel.visibleRuns(tr.points))
                #expect(ok, "\(e.id) at p=\(p): walked line leaves the visible trail")
            }
        }
    }

    @Test func walkedLineEndsAtTheHikerOnASeenRoute() throws {
        // the walk is paced along the route as seen: on every peak at every checked progress the hiker stands on a
        // drawn dash in view and the walked line (solid accent) is not empty and ends exactly at the hiker
        let P = { (x: Double, v: Bool, t: Double) in TrailModel.Point(point: CGPoint(x: x, y: 500), visible: v, t: t) }
        let pts = [P(0, false, 0), P(100, false, 0.3), P(200, true, 0.5), P(400, true, 1)]
        let w = TrailModel.seenWalk(pts, progress: 0.4, view: CGRect(x: 0, y: 0, width: 1600, height: 900))
        #expect(w?.0 == CGPoint(x: 280, y: 500), "40% of the seen route, though its first half is hidden")
        let b = SceneBuilder(assets: Repo.assets)
        var unseen = Set<String>()
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            for p in [0.05, 0.4, 0.95] {
                let tr = b.build(mountain: m, progress: p, hour: 12).trail
                guard let h = tr.hiker else { Issue.record("\(e.id) at p=\(p): no hiker"); continue }
                // a route with no dash drawn at all (Denali: the West Buttress is on the far side) has nothing to walk
                if !TrailModel.visibleRuns(tr.points).contains(where: { $0.count > 1 }) { unseen.insert(e.id); continue }
                let end = TrailModel.visibleRuns(tr.points, upto: tr.progress).last { $0.count > 1 }?.last
                let joined = end.map { hypot(Double($0.x - h.x), Double($0.y - h.y)) < 0.5 } ?? false
                #expect(tr.hikerVisible && joined, "\(e.id) at p=\(p): walked line ends at \(String(describing: end)), hiker at \(h)")
            }
        }
        #expect(unseen.isSubset(of: ["denali"]), "routes with no drawn dash: \(unseen.sorted())")
    }

    @Test func walkedLineComesOutOfHidingWithALeadIn() throws {
        // a walked run never starts from nothing mid-route: each one starts at the drawn route's first point
        // (trailhead, frame edge or routeFrom) or right after a hidden stretch, whose last leadIn units are dotted
        // in the accent and fade in toward it (walkEmerges + dots(along:)); on every peak at 0.05/0.4/0.95
        let P = { (x: Double, v: Bool, t: Double) in TrailModel.Point(point: CGPoint(x: x, y: 500), visible: v, t: t) }
        let pts = [P(0, true, 0), P(50, true, 0.1), P(100, false, 0.3), P(300, false, 0.5), P(400, true, 0.6), P(500, true, 1)]
        #expect(TrailModel.walkEmerges(pts, upto: 0.7) == [4])
        #expect(TrailModel.walkEmerges(pts, upto: 0.55).isEmpty, "not walked yet: no lead-in")
        var village = pts
        village[3].behindArt = true
        #expect(TrailModel.walkEmerges(village, upto: 0.7).isEmpty, "out from behind houses or trees: no accent dots over them")
        let d = TrailModel.dots(along: [CGPoint(x: 50, y: 500), CGPoint(x: 400, y: 500)], gap: 7)
        let toEnd = d.map(\.1)
        let falling = zip(toEnd, toEnd.dropFirst()).allSatisfy { $0 > $1 }
        #expect(falling && (toEnd.last ?? 99) <= 7, "lead-in dots run up to the walked line")
        let b = SceneBuilder(assets: Repo.assets)
        var leads = 0
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            for p in [0.05, 0.4, 0.95] {
                let tr = b.build(mountain: m, progress: p, hour: 12).trail
                let q = tr.points
                let em = Set(TrailModel.walkEmerges(q, upto: tr.progress))
                leads += em.count
                for k in q.indices where k > 0 && k + 1 < q.count && q[k].visible && q[k + 1].visible
                    && !q[k - 1].visible && q[k].t <= tr.progress {
                    let behindArt = q[..<k].reversed().prefix { !$0.visible }.contains { $0.behindArt }
                    #expect(em.contains(k) != behindArt, "\(e.id) at p=\(p): walked run from \(q[k].point): lead-in \(em.contains(k)), behind art \(behindArt)")
                }
            }
        }
        #expect(leads > 0)
    }

    @Test func routeHiddenBehindMiddleGroundHousesAndTrees() throws {
        // no visible route point lies inside a middle-ground house, tree or town shape above its foot (where it
        // would be drawn over the roof or crown), on any peak; a `routeFrom` scene draws nothing before it
        let b = SceneBuilder(assets: Repo.assets)
        var outlines = 0
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            let s = b.build(mountain: m, progress: 0.4, hour: 12)
            let standing = BuildContext.standingOutlines(s.mid, assets: Repo.assets)
            outlines += standing.count
            let bad = s.trail.points.filter { q in q.visible && standing.contains { $0.hides(q.point) } }
            #expect(bad.isEmpty, "\(e.id): \(bad.count) visible route points behind a house or tree, first \(String(describing: bad.first?.point))")
        }
        #expect(outlines > 0)
        let s = b.build(mountain: try Repo.library.mountainWithLandscape(id: "aconcagua"), progress: 0.01, hour: 12)
        let first = s.trail.points.first?.t ?? 0
        #expect(first >= 0.04, "aconcagua's route should start where it enters the middle distance")
        #expect(s.trail.progress >= 0.04, "the hiker waits where the drawn route begins")
    }

    @Test func noUnsupportedFlagStrings() throws {
        let b = SceneBuilder(assets: Repo.assets)
        var strings = 0
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            for h in Repo.hours {
                let s = b.build(mountain: m, progress: 0.4, hour: h)
                strings += s.flagStrings.count
                #expect(s.unsupportedFlagEnds(assets: Repo.assets) == 0, "\(e.id) at \(String(describing: h))")
                for f in s.flagStrings {
                    for (p, sup) in [(f.from, f.fromSupport), (f.to, f.toSupport)] {
                        if case .offFrame = sup { #expect(p.x < 0 || p.x > 1600 || p.y > 900, "\(e.id) offFrame end inside the frame") }
                    }
                }
            }
        }
        #expect(strings > 0, "the flag peaks (Everest, Manaslu, Ama Dablam, Cho Oyu) should have strings")
    }

    @Test func everyInstanceStandsOnTheGround() throws {
        let b = SceneBuilder(assets: Repo.assets)
        for e in Repo.library.entries {
            let m = try Repo.library.mountainWithLandscape(id: e.id)
            let s = b.build(mountain: m, progress: 0.4, hour: 12)
            var stacked = 0
            for i in s.instances {
                switch i.support {
                case .ground(let k):
                    #expect(s.surfaces.indices.contains(k))
                    #expect(s.surfaces[k].supports(i.anchor, tolerance: 3), "\(e.id): \(i.asset) at \(i.anchor) floats above \(s.surfaces[k].name) (top \(s.surfaces[k].topAt(i.anchor.x)))")
                    if let wy = m.water?.y {
                        // behind the lake nothing stands in the water
                        let fore = s.fore.contains { if case .instance(let j) = $0.kind { return j.anchor == i.anchor && j.asset == i.asset } else { return false } }
                        if !fore { #expect(Double(i.anchor.y) <= wy + 2, "\(e.id): \(i.asset) stands in the lake") }
                    }
                case .stacked: stacked += 1
                case .water: break
                }
            }
            #expect(stacked <= 12, "\(e.id): only cairn stones are stacked")
        }
    }

    @Test func noEvergreensAroundLakeKawaguchi() throws {
        let m = try Repo.library.mountainWithLandscape(id: "fuji")
        // both the composition and the old landscape fallback
        for builder in [SceneBuilder(assets: Repo.assets), SceneBuilder(assets: Repo.assets, compositions: [:])] {
            for season in Season.allCases {
                let s = builder.build(mountain: m, progress: 0.4, hour: 12, season: season)
                let conifers = s.instances.filter { i in
                    ["fir", "spruce", "pine", "cedar", "cryptomeria", "larch", "juniper", "conifer"].contains { i.asset.contains($0) }
                }
                #expect(conifers.isEmpty, "\(season): \(conifers.map(\.asset))")
                #expect(s.instances.contains { $0.asset.hasPrefix("tree/") })
            }
        }
    }

    @Test func cloudsSitAtTheirAltitude() throws {
        let m = try Repo.library.mountainWithLandscape(id: "fuji")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        let pxPerM = (m.projection.horizonY - m.summit.y) / (m.elevation - m.view.elevation)
        for c in s.backClouds + s.frontClouds {
            let expected = m.projection.horizonY - (c.altitude - m.view.elevation) * pxPerM / c.distance
            #expect(abs(Double(c.anchor.y) - expected) < 0.01)
            #expect(c.distance >= 1)
        }
        // the flank belt is below the summit and above the lake
        #expect(s.frontClouds.allSatisfy { Double($0.anchor.y) > m.summit.y && Double($0.anchor.y) < m.water!.y })
    }

    @Test func noBirdsAtNight() throws {
        let m = try Repo.library.mountainWithLandscape(id: "kilimanjaro")
        let night = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 2)
        let day = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        #expect(night.birds.isEmpty)
        #expect(!day.birds.isEmpty)
    }

    @Test func customMountainsBuild() {
        for (i, biome) in Procedural.landscapes.map(\.id).enumerated() {
            var p = Procedural.randomParams(seed: Double(3 + i))
            p.biome = biome
            p.village = true
            let m = Procedural.generateMountain(p)
            let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.5, hour: 9)
            #expect(s.ridges.count == m.layers.count)
            for i in s.instances {
                if case .ground(let k) = i.support { #expect(s.surfaces[k].supports(i.anchor, tolerance: 3), "\(biome) \(i.asset)") }
            }
        }
    }
}

// MARK: compositions

@Suite("Scene compositions")
struct CompositionTests {
    static let composed = ["fuji", "kilimanjaro", "everest", "victoria-peak"]

    @Test func compositionsLoadFromTheRepo() {
        for id in Self.composed { #expect(Repo.assets.compositions[id] != nil, "\(id)") }
        #expect(!Repo.assets.failures.contains { $0.0.hasPrefix("scenes/") }, "\(Repo.assets.failures)")
        for (id, c) in Repo.assets.compositions {
            #expect(!c.elements.isEmpty, "\(id) has no elements")
            #expect(Repo.library.entry(id: id) != nil, "scenes/\(id).json names no catalog peak")
        }
    }

    @Test func composedScenesAreRestrainedAndComplete() throws {
        let b = SceneBuilder(assets: Repo.assets)
        for id in Self.composed {
            let m = try Repo.library.mountainWithLandscape(id: id)
            for h in Repo.hours {
                let s = b.build(mountain: m, progress: 0.4, hour: h, size: CGSize(width: 1280, height: 820), focusX: 0.66)
                #expect(s.composed, "\(id)")
                // every vocabulary word and asset resolved
                #expect(s.skipped.isEmpty, "\(id) at \(String(describing: h)): \(s.skipped)")
                // restraint: a scene is a few deliberate things, never a carpet of thousands
                #expect(s.instances.count < 220, "\(id): \(s.instances.count) instances")
                // no old-style tower boxes or block rows
                for item in s.mid + s.fore { if case .tower = item.kind { Issue.record("\(id): tower block") } }
                #expect(!s.instances.contains { $0.asset.hasPrefix("city/block") }, "\(id)")
            }
        }
    }

    /// Towns grown into the land (Gergeti, Doğubayazıt, Metepec) and balanced greens: flat art pieces drawn after
    /// their ground, roofs in several inks, a few lit windows, nothing skipped; snow on most roofs in a snowy winter.
    @Test func townsAreGrownIntoTheirGround() throws {
        let b = SceneBuilder(assets: Repo.assets)
        let size = CGSize(width: 1280, height: 820)
        func art(_ s: SceneModel) -> [ArtGroup] {
            (s.mid + s.fore).compactMap { if case .art(let g) = $0.kind { return g } else { return nil } }
        }
        for id in ["kazbek", "ararat", "nevado-de-toluca"] {
            let m = try Repo.library.mountainWithLandscape(id: id)
            let s = b.build(mountain: m, progress: 0.4, hour: 12, season: .summer, size: size, focusX: 0.66)
            let pieces = art(s)
            #expect(pieces.count > 80, "\(id): \(pieces.count) art pieces")
            let inks = pieces.flatMap { $0.shapes.map(\.ink.key) }
            #expect(Set(inks.filter { $0.hasPrefix("roof.") }).count >= 2, "\(id): roofs in several colours")
            #expect(pieces.contains { !$0.windows.isEmpty }, "\(id): lit windows")
            #expect(!s.skipped.contains { $0.hasPrefix("town") || $0.hasPrefix("wood") || $0.hasPrefix("meadows") || $0.hasPrefix("grove") || $0.hasPrefix("scrub") },
                    "\(id) skipped \(s.skipped)")
            // every shape is a real polygon
            #expect(pieces.allSatisfy { $0.shapes.allSatisfy { $0.polygons.allSatisfy { $0.count > 2 } } })
        }
        let kazbek = try Repo.library.mountainWithLandscape(id: "kazbek")
        let winter = art(b.build(mountain: kazbek, progress: 0.4, hour: 12, season: .winter, size: size, focusX: 0.66)).flatMap { $0.shapes.map(\.ink.key) }
        #expect(winter.filter { $0 == "snow" }.count > winter.filter { $0.hasPrefix("roof.") }.count, "snow on most roofs")
    }

    @Test func fallsBackToTheLandscapeWithoutAComposition() throws {
        // every catalog peak now has a composition; the fallback is the builder without one
        let m = try Repo.library.mountainWithLandscape(id: "matterhorn")
        #expect(SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12).composed)
        let s = SceneBuilder(assets: Repo.assets, compositions: [:]).build(mountain: m, progress: 0.4, hour: 12)
        #expect(!s.composed)
        let fuji = try Repo.library.mountainWithLandscape(id: "fuji")
        #expect(!SceneBuilder(assets: Repo.assets, compositions: [:]).build(mountain: fuji, progress: 0.4, hour: 12).composed)
    }

    @Test func focusPutsTheSummitWhereTheAppDoes() throws {
        let m = try Repo.library.mountainWithLandscape(id: "victoria-peak")
        let size = CGSize(width: 1280, height: 820)
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0, hour: 12, size: size, focusX: 0.66)
        let vb = s.viewport
        #expect(abs(Double(vb.height) - 900) < 0.01 && abs(Double(vb.width) - 900 * 1280 / 820) < 0.01)
        // SceneHost's formula: origin.x = clamp(summit.x - fx * width, 0, 1600 - width)
        let expected = max(0, min(1600 - Double(vb.width), m.summit.x - 0.66 * Double(vb.width)))
        #expect(abs(Double(vb.minX) - expected) < 0.01)
        #expect(s.focusX == 0.66)
        // without focus the summit is centred (as before)
        let c = SceneBuilder.viewport(for: size, summit: CGPoint(x: m.summit.x, y: m.summit.y))
        #expect(abs(Double(c.midX) - max(Double(c.width) / 2, min(1600 - Double(c.width) / 2, m.summit.x))) < 0.01)
    }

    @Test func viewShiftBringsLionsHeadIntoTheCrop() throws {
        // Table Mountain's `view.shift` slides the app crop right so Lion's Head (frame x ~1500) shows, for every
        // focus the app uses, while the summit stays in view and the crop stays inside the frame
        let m = try Repo.library.mountainWithLandscape(id: "table-mountain")
        for fx in [nil, 0.64, 0.66, 0.7] as [CGFloat?] {
            let vb = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12,
                                                             size: CGSize(width: 1280, height: 820), focusX: fx).viewport
            #expect(vb.maxX >= 1540 && vb.minX >= 0 && vb.maxX <= 1600.01)
            #expect(Double(vb.minX) < m.summit.x - 30 && Double(vb.maxX) > m.summit.x + 30)
        }
        // a scene without the option keeps the old crop
        let size = CGSize(width: 1280, height: 820), s = CGPoint(x: 640, y: 292)
        #expect(SceneBuilder.viewport(for: size, summit: s) == SceneBuilder.viewport(for: size, summit: s, shift: 0))
    }

    @Test func nearProfileRedrawsMountKenyasSpires() throws {
        // `mountain.near.profile` draws Batian and Nelion on the near layer: two summits with the Gate of the Mists
        // notch between them, Batian (right) the higher; `near.bands` adds the ice in their gullies
        let m = try Repo.library.mountainWithLandscape(id: "mount-kenya")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        let near = try #require(s.ridges.first { $0.role == .near })
        let y = { (x: Double) in Double(Geo.yAt(near.points, x)) }
        #expect(y(848) < y(796) && y(796) < y(820) - 10 && y(848) < y(820) - 20)
        // ice only in the two couloir heads, the couloirs themselves dark (roofDark)
        #expect(near.bands.filter { $0.material == "ice" }.count == 2)
        #expect(near.bands.filter { $0.material == "roofDark" }.count == 2)
    }

    @Test func framingTreeSitsAtTheVisibleEdge() throws {
        let m = try Repo.library.mountainWithLandscape(id: "fuji")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0, hour: 12, size: CGSize(width: 1280, height: 820), focusX: 0.66)
        let right = Double(s.viewport.maxX)
        #expect(s.instances.contains { abs(Double($0.anchor.x) - (right - 10)) < 1 && $0.pxPerMetre > 30 }, "no framing tree at x \(right - 10)")
    }

    @Test func snowCapIsCalmNotTeeth() throws {
        // the lower edge of Fuji's cap: a few gullies of different lengths, never a comb or a saw
        let m = try Repo.library.mountainWithLandscape(id: "fuji")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        let hero = try #require(s.ridges.first { $0.role == .hero })
        #expect(!hero.snow.isEmpty)
        let line = m.summit.y + 0.24 * (m.water!.y - m.summit.y)
        var teeth = 0
        for poly in hero.snow {
            var inTooth = false
            for p in poly {
                let deep = Double(p.y) > line + 26
                if deep && !inTooth { teeth += 1 }
                inTooth = deep
            }
            // the cap covers the top quarter: nothing hangs far below the snowline
            #expect(poly.allSatisfy { Double($0.y) < line + 100 })
        }
        #expect(teeth <= 5, "\(teeth) teeth")
        // the cap edge never wanders by more than the board's two sines between gullies
        let caps = MountainShapes.snowCap(m.layers[m.peakLayer].ridge, summitY: m.summit.y, base: m.water!.y, fraction: 0.24, seed: 41, streaks: 0)
        for poly in caps { #expect(poly.allSatisfy { Double($0.y) < line + 18 }) }
    }

    @Test func lobedSnowIsBroadAndOptIn() throws {
        // `snow.lobes`: a narrow, deep lobe is clamped to a broad bump (never a fang or a drip)
        let m = try Repo.library.mountainWithLandscape(id: "rainier")
        let ridge = m.layers[m.peakLayer].ridge
        let line = m.summit.y + 0.3 * ((m.water?.y ?? 900) - m.summit.y)
        let lobed = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: m.water?.y ?? 900, fraction: 0.3, seed: 41, wander: 0,
                                             lobes: [[700, 8, 300]], islands: [[700, 300, 40, 30]], fields: [])
        let deepest = lobed.shapes.flatMap { $0 }.map { Double($0.y) }.max() ?? 0
        #expect(deepest <= line + 30.5, "lobe reaches \(deepest - line) below the line")
        #expect(lobed.holes.count == 1)
        // fields: no snow outside the ranges
        let fielded = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: m.water?.y ?? 900, fraction: 0.3, seed: 41, wander: 0,
                                               lobes: [], islands: [], fields: [[600, 900]])
        let xs = fielded.shapes.flatMap { $0 }.map { Double($0.x) }
        #expect(!xs.isEmpty)
        #expect(xs.allSatisfy { $0 >= 596 && $0 <= 904 })
        // opt-in: Rainier's scene cuts rock islands, Cho Oyu's cap has none
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        let hero = try #require(s.ridges.first { $0.role == .hero })
        #expect(!hero.snow.isEmpty)
        #expect(!hero.snowHoles.isEmpty)
        let cho = try Repo.library.mountainWithLandscape(id: "cho-oyu")
        let fs = SceneBuilder(assets: Repo.assets).build(mountain: cho, progress: 0.4, hour: 12)
        let fh = try #require(fs.ridges.first { $0.role == .hero })
        #expect(fh.snowHoles.isEmpty)
    }

    @Test func taperedSnowRunsCloseOntoTheSkyline() throws {
        // `snow.lobes.taper`: 0 leaves the runs exactly as before; > 0 closes each run's ends onto the
        // skyline (the edge meets the top line), so a cap never ends in a vertical step
        let m = try Repo.library.mountainWithLandscape(id: "rainier")
        let ridge = m.layers[m.peakLayer].ridge
        let base = m.water?.y ?? 900
        let plain = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: base, fraction: 0.3, seed: 41, wander: 0,
                                             lobes: [[700, 60, 30]], islands: [], fields: [[600, 900]])
        let zero = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: base, fraction: 0.3, seed: 41, wander: 0,
                                            lobes: [[700, 60, 30]], islands: [], fields: [[600, 900]], taper: 0)
        #expect(plain.shapes == zero.shapes)
        let tapered = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: base, fraction: 0.3, seed: 41, wander: 0,
                                               lobes: [[700, 60, 30]], islands: [], fields: [[600, 900]], taper: 40)
        #expect(!tapered.shapes.isEmpty)
        let closed = tapered.shapes.allSatisfy { p in
            guard let a = p.first, let b = p.last else { return false }
            return abs(a.x - b.x) < 0.01 && abs(a.y - b.y) < 0.01
        }
        #expect(closed)
    }

    @Test func angularLobesHaveFlatFronts() throws {
        // `snow.lobes.profile: "angular"`: absent leaves the cosine lobes exactly as before; angular gives a
        // blunt trapezoid tongue, as deep as the cosine one but with a flat front at least 0.45 of its width
        let m = try Repo.library.mountainWithLandscape(id: "rainier")
        let ridge = m.layers[m.peakLayer].ridge
        let base = m.water?.y ?? 900
        func cut(_ angular: Bool?) -> [[CGPoint]] {
            if let a = angular {
                return MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: base, fraction: 0.3, seed: 41, wander: 0,
                                                lobes: [[700, 60, 30]], islands: [], fields: [[600, 900]], angular: a).shapes
            }
            return MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: base, fraction: 0.3, seed: 41, wander: 0,
                                            lobes: [[700, 60, 30]], islands: [], fields: [[600, 900]]).shapes
        }
        #expect(cut(nil) == cut(false))
        // on a level skyline (no ridge cuts the tongue) the angular tongue is as deep as the cosine one
        // and flat across its front
        let level = [Double](repeating: 300, count: 401)
        func flat(_ a: Bool) -> [CGPoint] {
            MountainShapes.snowLobed(level, summitY: 300, base: 900, fraction: 0.3, seed: 41, wander: 0,
                                     lobes: [[700, 60, 30]], islands: [], fields: [], angular: a).shapes.flatMap { $0 }
                .filter { abs($0.x - 700) <= 60 && $0.y > 310 }
        }
        let angular = flat(true)
        let round = flat(false)
        #expect(angular != round)
        let low = angular.map(\.y).max() ?? 0
        #expect(abs(low - (round.map(\.y).max() ?? 0)) < 0.5)
        #expect(abs(low - (300 + 0.3 * 600 + 30)) < 0.5)
        // within the outline simplification's tolerance (1.2) of the deepest point
        let front = angular.filter { abs($0.y - low) < 1.5 }.map(\.x)
        #expect((front.max() ?? 0) - (front.min() ?? 0) >= 0.45 * 120 - 8)
    }

    @Test func leanedFaceAndIcePatches() throws {
        // a face's `lean` swings its shade line out along the ridge; 0 keeps the default face exactly
        let m = try Repo.library.mountainWithLandscape(id: "kilimanjaro")
        let ridge = m.layers[m.peakLayer].ridge
        let x = m.summit.x
        let plain = MountainShapes.shadeFaces(ridge, away: 1, seed: 5, minProminence: 40, bottom: 800, specs: [FaceSpec(x: x)])
        let zero = MountainShapes.shadeFaces(ridge, away: 1, seed: 5, minProminence: 40, bottom: 800, specs: [FaceSpec(x: x, lean: 0)])
        let leaned = MountainShapes.shadeFaces(ridge, away: 1, seed: 5, minProminence: 40, bottom: 800, specs: [FaceSpec(x: x, lean: 0.6)])
        #expect(plain.map(\.polygon) == zero.map(\.polygon))
        let area = { (p: [CGPoint]) -> Double in
            abs(zip(p, p.dropFirst() + [p[0]]).reduce(0) { $0 + Double($1.0.x * $1.1.y - $1.1.x * $1.0.y) }) / 2
        }
        #expect(area(leaned[0].polygon) < area(plain[0].polygon))
        // `patches`: stand-alone ice fields, each one closed shape where it is placed
        let lobed = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: 800, fraction: 0.05, seed: 41, wander: 0,
                                             lobes: [], islands: [], fields: [[x - 30, x + 30]], patches: [[x - 70, m.summit.y + 40, 60, 14, -1]])
        #expect(lobed.shapes.count == 2)
        let patch = lobed.shapes[1]
        #expect(patch.allSatisfy { abs(Double($0.x) - (x - 70)) < 34 && abs(Double($0.y) - (m.summit.y + 40)) < 34 })
        // a field with a depth lies along the skyline: every lower-edge point sits within that depth of the ridge
        let banded = MountainShapes.snowLobed(ridge, summitY: m.summit.y, base: 800, fraction: 0.05, seed: 41, wander: 0,
                                              lobes: [], islands: [], fields: [[x - 120, x - 40, 14]])
        #expect(banded.shapes.count == 1)
        let deep = banded.shapes[0].map { p -> Double in
            let j = max(0, min(ridge.count - 1, Int((Double(p.x) / 4).rounded())))
            return Double(p.y) - ridge[j]
        }
        let within = deep.allSatisfy { $0 <= 16 }
        #expect(within)
    }

    @Test func nightCloudsAreFewAndSoft() throws {
        for id in Self.composed {
            let m = try Repo.library.mountainWithLandscape(id: id)
            let day = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
            let night = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 1.5)
            let n = night.backClouds + night.frontClouds
            #expect(n.count <= 3, "\(id): \(n.count) night clouds")
            #expect(n.filter { $0.asset.contains("stratus") }.count <= 1, "\(id): more than one belt piece at night")
            for c in n {
                let twin = (day.backClouds + day.frontClouds).first { $0.asset == c.asset && $0.altitude == c.altitude }
                if let twin { #expect(c.scale < twin.scale && c.haze > twin.haze, "\(id) \(c.asset)") }
            }
        }
    }

    @Test func skylineIsHazedVariedAndLitSparsely() throws {
        let m = try Repo.library.mountainWithLandscape(id: "victoria-peak")
        // the flat skyline look (Victoria Peak draws its towers as town blocks, `look: "blocks"`; see below)
        let flat = try Comp.builder("victoria-peak") { o in
            Comp.elements(&o) { els in for i in els.indices where els[i]["type"] as? String == "skyline" { els[i]["look"] = nil } }
        }
        let s = flat.build(mountain: m, progress: 0, hour: 22, size: CGSize(width: 1280, height: 820), focusX: 0.66)
        var layers: [SkylineLayer] = []
        for item in s.mid + s.fore { if case .skyline(let l) = item.kind { layers.append(l) } }
        #expect(layers.count >= 3)
        let buildings = layers.flatMap(\.buildings)
        #expect(buildings.count > 80)
        // varied: many distinct heights and widths, several tones
        let heights = Set(buildings.map { b in Int((b.outline.map { Double($0.y) }.max()! - b.outline.map { Double($0.y) }.min()!) / 3) })
        #expect(heights.count > 12)
        #expect(Set(buildings.map(\.tone)).count >= 4)
        // sparse lights: well under a third of the window grid, and some buildings dark
        var cells = 0.0, lit = 0.0
        for b in buildings {
            let xs = b.outline.map { Double($0.x) }, ys = b.outline.map { Double($0.y) }
            cells += (xs.max()! - xs.min()!) * (ys.max()! - ys.min()!) / (2.3 * 2.7)
            lit += Double(b.windows.count)
        }
        #expect(lit / cells < 0.3, "window density \(lit / cells)")
        #expect(buildings.filter { $0.windows.isEmpty }.count > 3)
        // lights mirrored in the harbour; the towers at their true size (tools/scenes/vp_city.py): Central's blocks
        // climb high against the Peak but no plain block reaches the summit line (only Two IFC does, see below)
        #expect(!(s.water?.lights.isEmpty ?? true))
        let summitY = m.summit.y, base = m.water!.y
        let below = buildings.allSatisfy { b in b.outline.allSatisfy { Double($0.y) > summitY + 0.05 * (base - summitY) } }
        #expect(below)
        // and none is a sliver: true widths (28-50 m) keep every tower at most about 14 times as tall as wide
        let slender = buildings.filter { b in
            let xs = b.outline.map { Double($0.x) }, ys = b.outline.map { Double($0.y) }
            return (ys.max()! - ys.min()!) > 14 * (xs.max()! - xs.min()!)
        }
        #expect(slender.isEmpty, "\(slender.count) sliver towers")
        // the landmark towers
        for name in ["city/highrise-b", "city/ifc-a", "city/the-center-a"] { #expect(s.instances.contains { $0.asset == name }, "\(name)") }
    }

    @Test func skylineInTheBlocksLookIsDrawnLikeTownBlocks() throws {
        let m = try Repo.library.mountainWithLandscape(id: "victoria-peak")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0, hour: 22, size: CGSize(width: 1280, height: 820), focusX: 0.66)
        // the far hazed mass stays a silhouette; every detailed layer turns into art groups (one per building)
        var groups: [ArtGroup] = []
        for item in s.mid + s.fore { if case .art(let g) = item.kind, g.clip == nil { groups.append(g) } }
        // towers at their true 28-50 m widths: fewer, wider blocks than the old slivers (about 50 at 1280x820)
        #expect(groups.count > 40, "\(groups.count) block buildings")
        // lit windows at night, and some buildings dark
        #expect(groups.filter { !$0.windows.isEmpty }.count > 20)
        #expect(groups.filter { $0.windows.isEmpty }.count > 3)
        // sized from the view (tools/scenes/vp_city.py): no block reaches the summit line, but Central stands well
        // up the slope, and Two IFC (412 m at 1.84 km) rises above the Peak (552 m at 3.55 km), as from the Avenue
        // of Stars; the city is never a thin strip at the foot of the hill
        let summitY = m.summit.y, base = m.water!.y
        let tops = groups.compactMap { g in g.shapes.flatMap { $0.polygons.flatMap { $0 } }.map { Double($0.y) }.min() }
        let belowSummit = tops.allSatisfy { $0 > summitY + 0.05 * (base - summitY) }
        #expect(belowSummit)
        #expect(tops.contains { $0 < summitY + 0.5 * (base - summitY) }, "no block climbs half way up the Peak")
        let ifc = try #require(s.instances.first { $0.asset == "city/ifc-a" })
        let ifcTop = Double(ifc.anchor.y) - Double(ifc.pxPerMetre) * 412
        #expect(ifcTop < summitY, "Two IFC tops out at \(ifcTop), the summit at \(summitY)")
    }

    @Test func everestFlagsHangFromTheCairnAndThePole() throws {
        let m = try Repo.library.mountainWithLandscape(id: "everest")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        #expect(s.flagStrings.count == 3)
        #expect(s.unsupportedFlagEnds(assets: Repo.assets) == 0)
        #expect(s.flagStrings.contains { if case .poleTip = $0.toSupport { return true } else { return false } })
        #expect(s.flagStrings.allSatisfy { if case .cairn = $0.fromSupport { return true } else { return false } })
    }
}

// MARK: poster theme

@Suite("Poster theme")
struct PosterTests {
    @Test func rendersAStillImage() throws {
        let m = try Repo.library.mountainWithLandscape(id: "everest")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 19.3, size: CGSize(width: 320, height: 180))
        let img = PosterRenderer(scene: s, assets: Repo.assets).image(pixelSize: CGSize(width: 320, height: 180), time: 3)
        #expect(img?.width == 320 && img?.height == 180)
    }

    @Test func paletteSweepsWarmToCoolInkByInk() throws {
        // inside a warm-cool window every ink is one of the two pure keyframe inks (never a beige mix),
        // and the sky switches before the ground
        let m = try Repo.library.mountain(id: "rainier")
        var checked = 0
        var h = 3.0
        while h < 22 {
            let sky = SkyState(mountain: m, hour: h)
            if sky.transition == .sweep {
                let p = PosterPalette(sky: sky)
                let a = PosterPalette.table[sky.from]!, b = PosterPalette.table[sky.to]!
                for key in ["sky0", "rock0", "water", "ground1", "M.foliage.0"] {
                    let c = p.ink(key)
                    #expect(c == a.c[key]! || c == b.c[key]!, "\(key) at \(h)")
                }
                let skySwitched = p.ink("sky0") == b.c["sky0"]!
                let groundSwitched = p.ink("ground1") == b.c["ground1"]!
                #expect(skySwitched || !groundSwitched, "ground switched before sky at \(h)")
                checked += 1
            }
            h += 0.01
        }
        #expect(checked > 3)
    }
}
