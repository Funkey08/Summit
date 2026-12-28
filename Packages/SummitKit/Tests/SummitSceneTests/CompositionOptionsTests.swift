import CoreGraphics
import Foundation
import SummitCore
@testable import SummitPosterTheme
@testable import SummitScene
import Testing

// The composition options added for nights, faces, seasons, foregrounds, relief, rivers and forests
// (docs/scene-composition.md). Each test builds a peak from a copy of its repo composition with a few
// fields changed, so the options are checked on real data.

enum Comp {
    /// The repo composition of `id` as plain JSON, changed by `edit`, as a builder.
    static func builder(_ id: String, _ edit: (inout [String: Any]) -> Void) throws -> SceneBuilder {
        let url = Repo.root.appendingPathComponent("extension/data/scenes/\(id).json")
        var obj = try #require(try JSONSerialization.jsonObject(with: Data(contentsOf: url)) as? [String: Any])
        edit(&obj)
        let data = try JSONSerialization.data(withJSONObject: obj)
        return SceneBuilder(assets: Repo.assets, compositions: [id: try SceneComposition(id: id, json: data)])
    }

    static func mountain(_ obj: inout [String: Any], _ edit: (inout [String: Any]) -> Void) {
        var m = obj["mountain"] as? [String: Any] ?? [:]
        edit(&m)
        obj["mountain"] = m
    }

    static func elements(_ obj: inout [String: Any], _ edit: (inout [[String: Any]]) -> Void) {
        var e = obj["elements"] as? [[String: Any]] ?? []
        edit(&e)
        obj["elements"] = e
    }

    static let app = CGSize(width: 1280, height: 820)
}

@Suite("Composition options")
struct CompositionOptionsTests {
    @Test func seasonalSnowLine() throws {
        let m = try Repo.library.mountainWithLandscape(id: "kosciuszko")
        let b = try Comp.builder("kosciuszko") { o in
            Comp.mountain(&o) { $0["snow"] = ["line": ["winter": 0.55, "spring": 0.2, "default": 0], "seed": 23] }
        }
        func hero(_ s: Season) throws -> RidgeLayer {
            try #require(b.build(mountain: m, progress: 0.4, hour: 12, season: s).ridges.first { $0.role == .hero })
        }
        let winter = try hero(.winter), summer = try hero(.summer), autumn = try hero(.autumn)
        #expect(!winter.snow.isEmpty)
        #expect(summer.snow.isEmpty, "the default (0) holds in summer")
        // autumn is not given: default before the nearest season
        #expect(autumn.snow.isEmpty)
        let lowest = winter.snow.flatMap { $0 }.map { Double($0.y) }.max() ?? 0
        #expect(lowest > m.summit.y + 60, "a winter cap reaches well down the mountain")
    }

    @Test func nearCeilingLowersOnlyTheNearLayersAndRibsLieOverSnow() throws {
        let m = try Repo.library.mountainWithLandscape(id: "manaslu")
        let with = try Comp.builder("manaslu") { _ in }
        let without = try Comp.builder("manaslu") { o in
            Comp.mountain(&o) { mo in
                var n = mo["near"] as? [String: Any] ?? [:]
                n.removeValue(forKey: "ceiling")
                mo["near"] = n
                mo["bands"] = (mo["bands"] as? [[String: Any]] ?? []).map { b in var b = b; b.removeValue(forKey: "over"); return b }
            }
        }
        let a = try with.build(mountain: m, progress: 0.4, hour: 12, season: .autumn)
        let b = try without.build(mountain: m, progress: 0.4, hour: 12, season: .autumn)
        let comp = try #require(try JSONSerialization.jsonObject(with: Data(contentsOf: Repo.root.appendingPathComponent(
            "extension/data/scenes/manaslu.json"))) as? [String: Any])
        let ceil = try #require(((comp["mountain"] as? [String: Any])?["near"] as? [String: Any])?["ceiling"] as? [[Double]])
        let pts = ceil.map { CGPoint(x: $0[0], y: $0[1]) }
        let nearA = a.ridges.filter { $0.role == .near }, nearB = b.ridges.filter { $0.role == .near }
        #expect(!nearA.isEmpty && nearA.count == nearB.count)
        var lowered = false
        for (la, lb) in zip(nearA, nearB) {
            for p in la.points where p.x >= pts[0].x && p.x <= pts[pts.count - 1].x {
                #expect(Double(p.y) >= Double(Geo.yAt(pts, Double(p.x))) - 0.5, "a near ridge rises above its ceiling at x \(p.x)")
            }
            let topA = la.points.map(\.y).min() ?? 0, topB = lb.points.map(\.y).min() ?? 0
            if topA > topB + 100 { lowered = true }
        }
        #expect(lowered, "the ceiling lowers Manaslu's tall left foothill")
        let heroA = try #require(a.ridges.first { $0.role == .hero }), heroB = try #require(b.ridges.first { $0.role == .hero })
        #expect(heroA.points == heroB.points, "the ceiling leaves the hero alone")
        #expect(heroA.bands.contains { $0.overSnow } && !heroB.bands.contains { $0.overSnow })
    }

    @Test func tracedFaceFollowsItsPointsAndReplacesComputedFaces() throws {
        let m = try Repo.library.mountainWithLandscape(id: "manaslu")
        let poly: [[Double]] = [[801, 150], [1234, 150], [1234, 430], [1150, 520], [1030, 520], [930, 352], [801, 205]]
        let traced = try Comp.builder("manaslu") { o in
            Comp.mountain(&o) { $0["faces"] = [["points": poly, "strength": 0.45]] }
        }
        let computed = try Comp.builder("manaslu") { o in
            Comp.mountain(&o) { $0["faces"] = [["x": 802, "side": "right", "strength": 0.45]] }
        }
        let t = try #require(traced.build(mountain: m, progress: 0.4, hour: 12, season: .autumn).ridges.first { $0.role == .hero })
        let c = try #require(computed.build(mountain: m, progress: 0.4, hour: 12, season: .autumn).ridges.first { $0.role == .hero })
        #expect(t.faces.count == 1, "only the traced face, no computed ones")
        #expect(t.faces.first == poly.map { CGPoint(x: $0[0], y: $0[1]) })
        #expect(t.faceStrength(0) == 0.45)
        #expect(c.faces.count == 1 && c.faces.first != t.faces.first)
    }

    @Test func seasonsFilterSeasonalAssetsAndWinterGround() throws {
        let m = try Repo.library.mountainWithLandscape(id: "kosciuszko")
        let b = try Comp.builder("kosciuszko") { o in
            o["winterGround"] = "snow"
            Comp.elements(&o) { e in
                e.append(["type": "rocks", "on": "lookout", "seasons": ["winter"], "at": [[600, 10]], "species": [["rock/snowy-a", NSNull(), 1]]])
                e.append(["type": "framing", "on": "lookout", "side": "left", "inset": 20, "scale": 30,
                          "asset": ["summer": "tent/dome-a", "winter": NSNull()]])
            }
        }
        let w = b.build(mountain: m, progress: 0.4, hour: 12, season: .winter, size: Comp.app, focusX: 0.66)
        let s = b.build(mountain: m, progress: 0.4, hour: 12, season: .summer, size: Comp.app, focusX: 0.66)
        #expect(w.instances.contains { $0.asset.hasPrefix("rock/snowy") })
        #expect(!s.instances.contains { $0.asset.hasPrefix("rock/snowy") })
        #expect(s.instances.contains { $0.asset == "tent/dome-a" })
        #expect(!w.instances.contains { $0.asset == "tent/dome-a" })
        #expect(w.skipped.isEmpty && s.skipped.isEmpty, "\(w.skipped) \(s.skipped)")
        // vegetated grounds turn snowy in winter only; roads keep their colour
        func covers(_ scene: SceneModel) -> [String?] {
            (scene.mid + scene.fore).compactMap { if case .ground(let g) = $0.kind, g.ink != "road", g.ink != "mat.concrete" { return g.winter } else { return nil } }
        }
        #expect(covers(w).contains("snow"))
        #expect(covers(s).allSatisfy { $0 == nil })
    }

    @Test func seasonalInkResolves() throws {
        let m = try Repo.library.mountainWithLandscape(id: "kosciuszko")
        let b = try Comp.builder("kosciuszko") { o in
            Comp.elements(&o) { e in
                for i in e.indices where e[i]["name"] as? String == "lookout" { e[i]["ink"] = ["summer": "ground1", "autumn": "mat.tussock"] }
            }
        }
        func ink(_ s: Season) -> String? {
            for item in b.build(mountain: m, progress: 0.4, hour: 12, season: s).fore {
                if case .ground(let g) = item.kind, g.surface >= 0, g.inkMix?.0 == "mat.granite" { return g.ink }
            }
            return nil
        }
        #expect(ink(.summer) == "ground1")
        #expect(ink(.autumn) == "mat.tussock")
        #expect(ink(.winter) == "mat.tussock", "winter falls back to autumn")
    }

    @Test func facesAreGentleAndHandPlaceable() throws {
        let m = try Repo.library.mountainWithLandscape(id: "teide")
        // default: a gentle step, never the full shade ink
        let d = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        let hero = try #require(d.ridges.first { $0.role == .hero })
        #expect(!hero.faces.isEmpty)
        #expect((0..<hero.faces.count).allSatisfy { hero.faceStrength($0) == BuildContext.defaultShade && BuildContext.defaultShade < 0.7 })
        // the spur edge wanders: never a straight line from the summit
        let spine = try #require(hero.faces.first)
        let xs = spine.map { Double($0.x) }
        #expect(Set(xs.map { Int($0) }).count > 8)
        // hand-placed: exactly the faces given, with their strength and depth
        let b = try Comp.builder("teide") { o in
            Comp.mountain(&o) { $0["faces"] = [["x": m.summit.x, "side": "left", "strength": 0.3, "depth": 0.5]]; $0["shade"] = 0.4 }
        }
        let s = b.build(mountain: m, progress: 0.4, hour: 12)
        let h2 = try #require(s.ridges.first { $0.role == .hero })
        #expect(h2.faces.count == 1)
        #expect(h2.faceStrength(0) == 0.3)
        #expect(h2.shade == 0.4)
        // left of the summit, and stopping about half way down
        let face = h2.faces[0]
        #expect(face.map { Double($0.x) }.min()! < m.summit.x - 10)
        let base = m.water?.y ?? m.projection.horizonY
        #expect(face.map { Double($0.y) }.max()! < m.summit.y + 0.6 * (max(base, 900) - m.summit.y) + 50)
    }

    @Test func exaggerationLiftsTheMountainNotTheForeground() throws {
        let m = try Repo.library.mountain(id: "kosciuszko")
        let e = SceneBuilder.exaggerated(m, by: 1.5)
        let hz = m.projection.horizonY
        #expect(e.summit.y < m.summit.y)
        #expect(abs((hz - e.summit.y) - min(1.5, (hz - 60) / (hz - m.summit.y)) * (hz - m.summit.y)) < 1e-6)
        for i in m.layers.indices where i > m.peakLayer { #expect(e.layers[i].ridge == m.layers[i].ridge) }
        // clamped to the allowed 1-2x, never out of the frame
        let big = SceneBuilder.exaggerated(m, by: 9)
        #expect(big.summit.y >= 59.99)
        #expect((hz - big.summit.y) <= 2 * (hz - m.summit.y) + 1e-6)
        #expect(SceneBuilder.exaggerated(m, by: 0.5).summit.y == m.summit.y)
    }

    @Test func reliefFlattensEveryLayerAboutTheHorizon() throws {
        let m = try Repo.library.mountain(id: "table-mountain")
        let hz = m.projection.horizonY
        let f = SceneBuilder.flattened(m, by: 0.6)
        #expect(abs((hz - f.summit.y) - 0.6 * (hz - m.summit.y)) < 1e-6)
        // every layer moves (near ones too), and nothing at or below the horizon moves
        for i in m.layers.indices {
            for (a, b) in zip(m.layers[i].ridge, f.layers[i].ridge) where a.isFinite {
                let ok = a >= hz ? b == a : abs((hz - b) - 0.6 * (hz - a)) < 1e-6
                #expect(ok)
            }
        }
        for (a, b) in zip(m.trail.points, f.trail.points) { #expect(a.x == b.x) }
        // clamped to 0.5-1: 1 (or more) changes nothing, 0.1 acts as 0.5
        #expect(SceneBuilder.flattened(m, by: 1.2).summit.y == m.summit.y)
        let low = SceneBuilder.flattened(m, by: 0.1)
        #expect(abs((hz - low.summit.y) - 0.5 * (hz - m.summit.y)) < 1e-6)
    }

    @Test func riverLiesOnItsGroundAndWidensTowardTheViewer() throws {
        let m = try Repo.library.mountainWithLandscape(id: "kosciuszko")
        let b = try Comp.builder("kosciuszko") { o in
            Comp.elements(&o) { e in
                let i = e.firstIndex { $0["name"] as? String == "swell" }!
                e.insert(["type": "river", "on": "swell", "points": [[980, 0.0], [1010, 0.2], [900, 0.5], [820, 1.0]], "width": [3, 50], "reflect": true], at: i + 1)
                e.append(["type": "river", "on": "nowhere", "points": [[0, 0], [10, 1]]])
            }
        }
        let s = b.build(mountain: m, progress: 0.4, hour: 12)
        var rivers: [GroundShape] = []
        for item in s.mid + s.fore { if case .ground(let g) = item.kind, g.water { rivers.append(g) } }
        let r = try #require(rivers.first)
        #expect(rivers.count == 1)
        #expect(s.skipped.contains("river.on"))
        #expect(!r.streaks.isEmpty)
        // narrow far (top), wide near (bottom): the polygon is the left bank then the right bank reversed
        let n = r.polygon.count / 2
        func width(_ k: Int) -> Double {
            let a = r.polygon[k], b = r.polygon[r.polygon.count - 1 - k]
            return hypot(Double(a.x - b.x), Double(a.y - b.y))
        }
        #expect(Double(r.polygon[0].y) < Double(r.polygon[n - 1].y))
        #expect(width(n - 1) > 3 * max(1, width(0)), "\(width(0)) -> \(width(n - 1))")
    }

    @Test func forestRowsFollowTheSlope() throws {
        let m = try Repo.library.mountainWithLandscape(id: "victoria-peak")
        let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12)
        let hero = try #require(s.ridges.first { $0.role == .hero })
        let f = try #require(hero.forest)
        #expect(f.rows.count >= 6)
        #expect(f.rows.count == f.tones.count)
        // never above the outline: every crown top sits on or below the ridge
        for row in f.rows.prefix(3) {
            for p in row where Double(p.x) > 10 && Double(p.x) < 1590 {
                #expect(Double(p.y) >= Geo.yAt(hero.points, Double(p.x)) - 40)
            }
        }
    }

    @Test func coniferForestDrawsSpireTips() throws {
        // `forest.kind: "conifer"` (Rainier's subalpine fir wall): the top row is a ragged line of pointed tips,
        // many more and sharper than the default soft crowns of the same forest
        let m = try Repo.library.mountainWithLandscape(id: "rainier")
        func tips(_ kind: String?) throws -> Int {
            let s = try Comp.builder("rainier") { o in
                var mo = o["mountain"] as? [String: Any] ?? [:]
                var fo = mo["forest"] as? [String: Any] ?? [:]
                fo["kind"] = kind
                mo["forest"] = fo
                o["mountain"] = mo
            }.build(mountain: m, progress: 0.4, hour: 12)
            let f = try #require(s.ridges.compactMap { $0.forest }.first)
            let top = f.rows[0].filter { Double($0.x) > 0 && Double($0.x) < 1600 }
            var n = 0
            for i in 1..<(top.count - 1) where top[i].y < top[i - 1].y - 2 && top[i].y < top[i + 1].y - 2 { n += 1 }
            return n
        }
        let spires = try tips("conifer"), soft = try tips(nil)
        #expect(spires > 2 * max(1, soft), "\(spires) spire tips vs \(soft) soft crowns")
    }

    @Test func bandsOverTheSnowAndMirrorTintAreOptIn() throws {
        // Rainier's rock cleavers (`mountain.bands[].over`) are kept apart from the bands under the snow, and the
        // lake's `mirrorTint` is read from the scene; without either key the defaults hold
        let m = try Repo.library.mountainWithLandscape(id: "rainier")
        let s = try Comp.builder("rainier") { _ in }.build(mountain: m, progress: 0.4, hour: 12)
        let hero = try #require(s.ridges.first { $0.role == .hero })
        let overs = hero.bands.filter { $0.overSnow }
        // two pale cleavers (Gibraltar Rock, Kautz) plus Little Tahoma's lit and shaded faces, all calm heather
        #expect(overs.count == 4)
        #expect(overs.filter { $0.material == "heather" }.count == 4)
        #expect(abs((s.water?.mirrorTint ?? 0) - 0.62) < 1e-9)
        let plain = try Comp.builder("rainier") { o in
            var mo = o["mountain"] as? [String: Any] ?? [:]
            mo["bands"] = nil
            o["mountain"] = mo
            var wa = o["water"] as? [String: Any] ?? [:]
            wa["mirrorTint"] = nil
            o["water"] = wa
        }.build(mountain: m, progress: 0.4, hour: 12)
        let plainHero = try #require(plain.ridges.first { $0.role == .hero })
        let noOver = plainHero.bands.allSatisfy { !$0.overSnow }
        #expect(noOver)
        #expect(abs((plain.water?.mirrorTint ?? 0) - 0.36) < 1e-9)
    }

    @Test func foregroundCrestIsBigAndTheCheckNotices() throws {
        let m = try Repo.library.mountainWithLandscape(id: "kosciuszko")
        let small = try Comp.builder("kosciuszko") { o in
            Comp.elements(&o) { e in e.removeAll { ($0["type"] as? String) == "framing" || ($0["on"] as? String) == "lookout" } }
        }.build(mountain: m, progress: 0.4, hour: 12, size: Comp.app, focusX: 0.66)
        #expect(small.notes.contains { $0.hasPrefix("foreground.small") })
        let big = try Comp.builder("kosciuszko") { o in
            Comp.elements(&o) { e in
                e.removeAll { ($0["type"] as? String) == "framing" || ($0["on"] as? String) == "lookout" }
                e.append(["type": "foreground", "side": "left", "rise": 100, "items": [["asset": "tree/snow-gum", "h": 220, "x": 50], ["asset": "rock/granite-pile-a", "h": 60, "x": 190]]])
            }
        }.build(mountain: m, progress: 0.4, hour: 12, size: Comp.app, focusX: 0.66)
        #expect(big.notes.isEmpty, "\(big.notes)")
        #expect(big.skipped.isEmpty, "\(big.skipped)")
        let tree = try #require(big.instances.first { $0.asset.hasPrefix("tree/snow-gum") })
        #expect(abs(Double(tree.anchor.x) - (Double(big.viewport.minX) + 50)) < 2)
        #expect((Repo.assets[tree.asset]?.heightM ?? 0) * tree.pxPerMetre > 180)
        // the crest and its things are drawn after everything else
        let last = try #require(big.fore.last)
        #expect(last.depth >= BuildContext.foregroundDepth)
    }

    @Test func fallbackKitesAndStadium() throws {
        let m = try Repo.library.mountainWithLandscape(id: "table-mountain")
        let s = SceneBuilder(assets: Repo.assets, compositions: [:]).build(mountain: m, progress: 0.4, hour: 12)
        #expect(!s.kites.isEmpty)
        #expect(!s.skipped.contains("feature.kites") && !s.skipped.contains("landmark.stadium"), "\(s.skipped)")
        let k = s.kites[0]
        #expect(k.kite(at: 3).y < k.rider(at: 3).y)
        let x0 = k.rider(at: 0).x, x1 = k.rider(at: k.period * 0.25).x
        #expect(x0 != x1, "riders move")
    }
}

@Suite("Moonlit palette")
struct MoonlitPaletteTests {
    func lab(_ c: RGB) -> (Double, Double, Double) { OKLab.from(c) }

    @Test func nightKeepsHueFamiliesAndValueOrder() throws {
        let m = try Repo.library.mountain(id: "fuji")
        let night = PosterPalette(sky: SkyState(mountain: m, hour: 1.0))
        #expect(night.night > 0.9)
        let meadow = lab(night.material("meadow")), sand = lab(night.material("sand")), rock = lab(night.ink("rock0"))
        // not one navy: meadow greener than rock, sand warmer than meadow and rock
        #expect(meadow.1 < rock.1 - 0.005)
        #expect(sand.2 > rock.2 + 0.02)
        // the mountain reads lighter than the land in front of it, and snow glows pale
        #expect(rock.0 > lab(night.ink("ground1")).0)
        #expect(lab(night.ink("snow0")).0 > 0.8)
        // the face is a step darker than the lit side
        #expect(lab(night.ink("rock1")).0 < rock.0 - 0.05)
    }

    @Test func blueHourIsLighterThanNight() throws {
        let night = PosterPalette.table[.night]!, blue = PosterPalette.table[.blue]!
        for k in ["sky0", "sky3", "rock0", "ground1", "water"] {
            #expect(OKLab.from(blue.c[k]!).0 > OKLab.from(night.c[k]!).0, "\(k)")
        }
    }

    @Test func nightScenesRenderWithRimsGlowsAndKites() throws {
        for id in ["fuji", "kilimanjaro", "table-mountain"] {
            let m = try Repo.library.mountainWithLandscape(id: id)
            for comps in [nil, [String: SceneComposition]()] as [[String: SceneComposition]?] {
                let s = SceneBuilder(assets: Repo.assets, compositions: comps).build(mountain: m, progress: 0.4, hour: 22, size: CGSize(width: 320, height: 200))
                let img = PosterRenderer(scene: s, assets: Repo.assets).image(pixelSize: CGSize(width: 320, height: 200), time: 4)
                #expect(img?.width == 320)
            }
        }
    }

    @Test func glowHaloFollowsEachWindow() {
        let p = CGMutablePath()
        p.addRect(CGRect(x: 0, y: 0, width: 2, height: 3))
        p.addRect(CGRect(x: 10, y: 0, width: 2, height: 3))
        let b = PosterRenderer.subpathBounds(p)
        #expect(b.count == 2)
        #expect(b[1].minX == 10)
    }

    @Test func skyHasNoHardSteps() throws {
        let m = try Repo.library.mountain(id: "vinson")
        for h in [2.0, 6.0, 12.0, 18.0, 22.0] {
            let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: h)
            let r = PosterRenderer(scene: s, assets: Repo.assets)
            let bands = r.skyBands
            #expect(bands.count >= 10)
            for (a, b) in zip(bands, bands.dropFirst()) {
                let la = OKLab.from(a.color), lb = OKLab.from(b.color)
                let d = ((la.0 - lb.0) * (la.0 - lb.0) + (la.1 - lb.1) * (la.1 - lb.1) + (la.2 - lb.2) * (la.2 - lb.2)).squareRoot()
                #expect(d < 0.06, "sky step \(d) at \(h) h")
            }
        }
    }
}
