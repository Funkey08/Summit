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
        let scene = SceneBuilder(assets: Repo.assets).build(mountain: f, progress: 0.3)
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
                #expect(s.trail.points.count == m.trail.points.count)
                for r in s.ridges { #expect(r.points.allSatisfy { $0.x.isFinite && $0.y.isFinite }, "\(e.id)") }
                for i in s.instances { #expect(i.scale.isFinite && i.scale > 0, "\(e.id) \(i.asset)") }
            }
        }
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
        for season in Season.allCases {
            let s = SceneBuilder(assets: Repo.assets).build(mountain: m, progress: 0.4, hour: 12, season: season)
            let conifers = s.instances.filter { i in
                ["fir", "spruce", "pine", "cedar", "cryptomeria", "larch", "juniper", "conifer"].contains { i.asset.contains($0) }
            }
            #expect(conifers.isEmpty, "\(season): \(conifers.map(\.asset))")
            #expect(s.instances.contains { $0.asset.hasPrefix("tree/") })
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
