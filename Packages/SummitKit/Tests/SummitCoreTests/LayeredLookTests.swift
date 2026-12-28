import Foundation
import Testing
@testable import SummitCore

// summit-looks/2 (docs/looks-format.md): the parser, and the motion and crossfade maths against the Python
// exporter's own results (Tests/fixtures/looks-motion.json, made by tools/looks/make_motion_fixture.py).

@Suite("Looks v2: parser")
struct LayeredLookParserTests {
    nonisolated(unsafe) static let good: [String: Any] = [
        "format": "summit-looks/2", "size": [2560, 1640],
        "route": ["slot": "back", "points": [[1630, 960, 0.0], [1436, 220, 1.0]]],
        "phases": [
            "h12.00": ["loop": 144, "layers": [
                ["name": "back", "file": "h12.00/back.jpg", "x": 0, "y": 0, "w": 2560, "h": 1640],
                ["name": "near", "file": "h12.00/near.png", "x": 0, "y": 1312, "w": 2560, "h": 328],
            ], "sprites": [
                ["name": "cloud", "z": "back", "frames": ["h12.00/cloud.png"], "x": -560, "y": 170, "w": 487, "h": 122,
                 "motion": ["type": "drift", "vx": 43.33, "period": 72]],
            ]],
            "h21.00": ["loop": 9, "layers": [
                ["name": "back", "file": "h21.00/back.jpg", "x": 0, "y": 0, "w": 2560, "h": 1640],
            ]],
        ],
    ]

    static func data(_ edit: (inout [String: Any]) -> Void = { _ in }) -> Data {
        var d = good
        edit(&d)
        return try! JSONSerialization.data(withJSONObject: d)
    }

    @Test func parsesAGoodFile() throws {
        let look = try LayeredLook.parse(Self.data())
        #expect(look.phaseKeys == ["h12.00", "h21.00"])
        #expect(look.drawOrder("h12.00").count == 4)  // back, route, cloud, near
        #expect(look.drawOrder("h12.00")[1] == .route)
        if case .sprite(let s) = look.drawOrder("h12.00")[2] { #expect(s.name == "cloud") } else { Issue.record("order") }
        #expect(LayeredLook.hour(ofPhase: "h06.30") == 6.5)
        #expect(LayeredLook.hour(ofPhase: "noon") == nil)
    }

    @Test func rejectsBadFiles() {
        let bad: [(String, (inout [String: Any]) -> Void)] = [
            ("format", { $0["format"] = "summit-looks/1" }),
            ("size", { $0["size"] = [1280, 820] }),
            ("night missing", { d in var p = d["phases"] as! [String: Any]; p["h21.00"] = nil; d["phases"] = p }),
            ("bad key", { d in var p = d["phases"] as! [String: Any]; p["dusk"] = p["h21.00"]; d["phases"] = p }),
            ("slot", { $0["route"] = ["slot": "sky", "points": [[0, 0, 0.0], [1, 1, 1.0]]] }),
            ("route t", { $0["route"] = ["slot": "back", "points": [[0, 0, 0.5], [1, 1, 0.2]]] }),
            ("period", { d in
                var p = d["phases"] as! [String: Any]; var n = p["h12.00"] as! [String: Any]
                n["sprites"] = [["name": "c", "z": "back", "frames": ["a.png"], "x": 0, "y": 0, "w": 9, "h": 9,
                                 "motion": ["type": "drift", "vx": 1, "period": 50]]]
                p["h12.00"] = n; d["phases"] = p
            }),
            ("motion", { d in
                var p = d["phases"] as! [String: Any]; var n = p["h12.00"] as! [String: Any]
                n["sprites"] = [["name": "c", "z": "back", "frames": ["a.png"], "x": 0, "y": 0, "w": 9, "h": 9,
                                 "motion": ["type": "spin", "period": 9]]]
                p["h12.00"] = n; d["phases"] = p
            }),
            ("z", { d in
                var p = d["phases"] as! [String: Any]; var n = p["h12.00"] as! [String: Any]
                n["sprites"] = [["name": "c", "z": "far", "frames": ["a.png"], "x": 0, "y": 0, "w": 9, "h": 9]]
                p["h12.00"] = n; d["phases"] = p
            }),
            ("back", { d in
                var p = d["phases"] as! [String: Any]; var n = p["h21.00"] as! [String: Any]
                n["layers"] = [["name": "back", "file": "b.png", "x": 0, "y": 10, "w": 2560, "h": 1000]]
                p["h21.00"] = n; d["phases"] = p
            }),
        ]
        for (why, edit) in bad {
            #expect(throws: LayeredLookError.self, "\(why)") { _ = try LayeredLook.parse(Self.data(edit)) }
        }
        #expect(throws: LayeredLookError.self) { _ = try LayeredLook.parse(Data("{".utf8)) }
    }

    @Test func staticRunsStopAtTheRouteAndSprites() throws {
        // back (route + cloud above) | near
        let look = try LayeredLook.parse(Self.data())
        #expect(look.staticRuns("h12.00") == [[0], [1]])
        #expect(look.staticRuns("h21.00") == [[0]])
        // Five layers, sprites above "far", route at "hero": sky+far | mid+hero | near+fore.
        let five = try LayeredLook.parse(Self.data { d in
            var p = d["phases"] as! [String: Any]; var n = p["h12.00"] as! [String: Any]
            let L = { (s: String, y: Int) -> [String: Any] in ["name": s, "file": s + ".png", "x": 0, "y": y, "w": 2560, "h": 100] }
            n["layers"] = [["name": "sky", "file": "sky.jpg", "x": 0, "y": 0, "w": 2560, "h": 1640],
                           L("far", 300), L("mid", 500), L("hero", 700), L("near", 900), L("fore", 1100)]
            n["sprites"] = [["name": "c", "z": "far", "frames": ["c.png"], "x": 0, "y": 0, "w": 9, "h": 9,
                             "motion": ["type": "drift", "vx": 1, "period": 72]]]
            p["h12.00"] = n; d["phases"] = p
            d["route"] = ["slot": "hero", "points": [[0, 0, 0.0], [1, 1, 1.0]]]
            var night = p["h21.00"] as! [String: Any]
            night["layers"] = n["layers"]; p["h21.00"] = night; d["phases"] = p
        })
        #expect(five.staticRuns("h12.00") == [[0, 1], [2, 3], [4, 5]])
        #expect(five.staticRuns("h21.00") == [[0, 1, 2, 3], [4, 5]])
    }

    @Test func routeFallsBackToTheLayerBeforeTheNearest() throws {
        // No route in layers.json: the app's route (v1 trail.json or its projection) goes just before the last layer.
        let look = try LayeredLook.parse(Self.data { $0["route"] = nil })
        #expect(look.drawOrder("h12.00").count == 3)                       // no route unless asked
        #expect(look.routeSlot("h12.00") == nil)
        #expect(look.routeSlot("h12.00", fallback: true) == "back")        // back, near -> before near
        #expect(look.drawOrder("h12.00", fallbackRoute: true)[1] == .route)
        #expect(look.routeSlot("h21.00", fallback: true) == "back")        // one layer -> the back layer
        let l = { (n: String) in LayeredLook.Layer(name: n, file: n + ".png", x: 0, y: 0, w: 1, h: 1) }
        #expect(LayeredLook.defaultSlot([l("sky"), l("far"), l("hero"), l("near")]) == "hero")
        #expect(LayeredLook.defaultSlot([]) == nil)
        // An explicit route always wins.
        let own = try LayeredLook.parse(Self.data())
        #expect(own.routeSlot("h12.00", fallback: true) == "back")
    }

    @Test func optionalDawnAndDuskPhasesJustWork() throws {
        let look = try LayeredLook.parse(Self.data { d in
            var p = d["phases"] as! [String: Any]
            p["h18.00"] = p["h21.00"]; p["h06.00"] = p["h21.00"]
            d["phases"] = p
        })
        #expect(look.phaseKeys == ["h06.00", "h12.00", "h18.00", "h21.00"])
        let hours = look.phaseKeys.compactMap(LayeredLook.hour(ofPhase:))
        let at = { (h: Double) in LookMaths.blend(hour: h, phases: hours) }
        #expect(at(17).a == 1 && at(17).t > 0)        // noon -> dusk ring starts 18 - 1.5
        #expect(at(18.2).a == 2 && at(18.2).t == 0)   // dusk alone
        #expect(at(20.5).a == 2 && at(20.5).b == 3)   // dusk -> night (span 3, fade 1.5)
        #expect(at(5).a == 3 && at(5).b == 0)         // night -> dawn across midnight
        #expect(at(30).a == at(6).a)                  // clock hours past 24 wrap
    }

    @Test func manifestsV1AndV2() {
        let v1 = Data(#"{"format": "summit-looks/1", "id": "terrain", "name": "Terrain", "projection": true}"#.utf8)
        let v2 = Data(#"{"format": "summit-looks/2", "id": "demo", "name": "Motion demo", "hidden": true}"#.utf8)
        let none = Data(#"{"id": "old", "name": "Old"}"#.utf8)
        let v9 = Data(#"{"format": "summit-looks/9", "id": "x", "name": "X"}"#.utf8)
        #expect(LookManifestFile.parse(v1)?.projection == true)
        #expect(LookManifestFile.parse(v2)?.hidden == true)
        #expect(LookManifestFile.parse(none) != nil)
        #expect(LookManifestFile.parse(v9) == nil)
        #expect(LookManifestFile.parse(Data("[]".utf8)) == nil)
    }

    @Test func bundledDemoLookParses() throws {
        let url = Paths.repo.appendingPathComponent("assets/looks/demo-motion/fuji/layers.json")
        let look = try LayeredLook.parse(Data(contentsOf: url))
        #expect(look.route?.slot == "back")
        for key in look.phaseKeys {
            for case .layer(let l) in look.drawOrder(key) {
                #expect(FileManager.default.fileExists(atPath: url.deletingLastPathComponent().appendingPathComponent(l.file).path))
            }
        }
    }
    @Test func everyBundledLayeredLookIsValid() throws {
        // The checks tools/looks/layers.py validate() makes that need no image decoding: schema, motions,
        // periods, slots (LayeredLook.check) and every layer/sprite file present. Names the failing file.
        let root = Paths.repo.appendingPathComponent("assets/looks")
        let fm = FileManager.default
        var n = 0
        for look in (try? fm.contentsOfDirectory(atPath: root.path)) ?? [] {
            for peak in (try? fm.contentsOfDirectory(atPath: root.appendingPathComponent(look).path)) ?? [] {
                let dir = root.appendingPathComponent(look).appendingPathComponent(peak)
                let url = dir.appendingPathComponent("layers.json")
                guard fm.fileExists(atPath: url.path) else { continue }
                n += 1
                let parsed: LayeredLook
                do { parsed = try LayeredLook.parse(Data(contentsOf: url)) } catch {
                    Issue.record("assets/looks/\(look)/\(peak)/layers.json: \(error)"); continue
                }
                for key in parsed.phaseKeys {
                    var files: [String] = []
                    for item in parsed.drawOrder(key) {
                        switch item {
                        case .layer(let l): files.append(l.file)
                        case .sprite(let s): files += s.frames
                        case .route: break
                        }
                    }
                    for f in files where !fm.fileExists(atPath: dir.appendingPathComponent(f).path) {
                        Issue.record("assets/looks/\(look)/\(peak)/layers.json: missing file \(f)")
                    }
                }
            }
        }
        #expect(n >= 1)
    }
}

@Suite("Looks v2: maths equal the Python preview")
struct LookMathsTests {
    @Test func spriteDrawsMatchPython() throws {
        let f = try Fixture.load("looks-motion")
        var n = 0
        for c in f["sprites"]!.list {
            let data = try JSONEncoder().encode(c["sprite"]!)
            let sp = try JSONDecoder().decode(LayeredLook.Sprite.self, from: data)
            let got = LookMaths.draws(sp, t: c["t"]!.d)
            let want = c["draws"]!.list
            #expect(got.count == want.count, "\(sp.name) t=\(c["t"]!.d)")
            for (g, w) in zip(got, want) {
                #expect(g.frame == w["frame"]!.i, "\(sp.name) frame t=\(c["t"]!.d)")
                for (a, b) in [(g.x, w["x"]!.d), (g.y, w["y"]!.d), (g.w, w["w"]!.d), (g.h, w["h"]!.d), (g.alpha, w["alpha"]!.d)] {
                    #expect(close(a, b), "\(sp.name) t=\(c["t"]!.d): \(a) vs \(b)")
                }
                n += 1
            }
        }
        #expect(n > 80)
    }

    @Test func crossfadeMatchesPython() throws {
        let f = try Fixture.load("looks-motion")
        for c in f["blends"]!.list {
            let hours = c["hours"]!.list.map(\.d)
            let order = hours.indices.sorted { hours[$0] < hours[$1] }
            let b = LookMaths.blend(hour: c["hour"]!.d, phases: order.map { hours[$0] })
            let w = c["weights"]!.list
            let label = "hours \(hours) at \(c["hour"]!.d)"
            #expect(order[b.a] == w[0].list[0].i, "\(label)")
            if w.count == 2 {
                #expect(order[b.b] == w[1].list[0].i, "\(label)")
                #expect(close(b.t, w[1].list[1].d), "\(label)")
            } else {
                #expect(b.t == 0, "\(label)")
            }
        }
    }

    @Test func crossfadeWrapsPast24() {
        // Clock hours run past 24 (Vinson 31.38): 31.38 = 07:23, night holding.
        let b = LookMaths.blend(hour: 31.38, phases: [12, 21])
        #expect(b.a == 1 && b.t == 0)
        // 10:30 -> 12:00 crossfades night into noon; halfway weight 0.5.
        let m = LookMaths.blend(hour: 35.25, phases: [12, 21])
        #expect(m.a == 1 && m.b == 0 && close(m.t, 0.5))
        #expect(LookMaths.blend(hour: -3, phases: [12, 21]).a == 1)
    }

    @Test func everyMotionLoops() {
        let sp = LayeredLook.Sprite(name: "c", z: "back", frames: ["a", "b", "c"], x: 5, y: 7, w: 20, h: 10,
                                    motion: .init(type: "bob", period: 9, fps: 2, ax: 3, ay: 2))
        for t in [0.0, 1.3, 4.4] {
            let a = LookMaths.draws(sp, t: t), b = LookMaths.draws(sp, t: t + 9)
            #expect(a.count == b.count)
            for (p, q) in zip(a, b) { #expect(p.frame == q.frame && close(p.x, q.x, 1e-6) && close(p.y, q.y, 1e-6)) }
        }
    }
}
