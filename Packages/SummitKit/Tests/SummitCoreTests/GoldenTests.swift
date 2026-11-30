import Foundation
import Testing
@testable import SummitCore

@Suite("Golden: noise (bit-exact)")
struct NoiseGoldenTests {
    @Test func hashString() throws {
        let f = try Fixture.load("noise")
        for c in f["hashes"]!.list { #expect(Noise.hashString(c["s"]!.s) == UInt32(c["h"]!.d), "\(c["s"]!.s)") }
    }

    @Test func rngSequences() throws {
        let f = try Fixture.load("noise")
        for c in f["rngs"]!.list {
            let seed = c["seed"]!
            var r = seed.string.map { SeededRandom(seed: $0) } ?? SeededRandom(seed: seed.d)
            let got = (0..<64).map { _ in r.next() * 4_294_967_296 }
            #expect(got == c["values"]!.list.map(\.d), "seed \(seed)")
        }
    }

    @Test func valueNoiseFbmRidged() throws {
        let f = try Fixture.load("noise")
        let xs = f["xs"]!.list.map(\.d)
        for c in f["values"]!.list {
            let n = ValueNoise(seed: c["seed"]!.d)
            #expect(xs.map { bits(n($0)) } == c["value"]!.strings)
            #expect(xs.map { bits(Noise.fbm(n, $0, octaves: 5)) } == c["fbm"]!.strings)
            #expect(xs.map { bits(Noise.fbm(n, $0 / 120 + 40, octaves: 3)) } == c["fbm3"]!.strings)
            #expect(xs.map { bits(Noise.fbm(n, $0, octaves: 4, gain: 0.6, lacunarity: 2.3)) } == c["fbmCustom"]!.strings)
            #expect(xs.map { bits(Noise.ridged(n, $0, octaves: 5)) } == c["ridged"]!.strings)
            #expect(xs.map { bits(Noise.ridged(n, $0 / 70, octaves: 4)) } == c["ridged4"]!.strings)
        }
    }
}

@Suite("Golden: names and Surprise me (exact)")
struct NamesGoldenTests {
    @Test func mountainNames() throws {
        let f = try Fixture.load("names")
        var count = 0
        for set in f["sets"]!.list {
            let shape = set["shape"]!.s
            let biome = set["biome"]!.s
            let got = (0..<300).map { MountainNames.name(seed: Double($0), shape: shape, biome: biome) }
            #expect(got == set["names"]!.strings, "\(shape) \(biome)")
            count += got.count
        }
        #expect(count >= 300 * 4 * 11)
        for b in f["big"]!.list {
            #expect(MountainNames.name(seed: b["seed"]!.d, shape: "horn", biome: "alpine") == b["name"]!.s)
        }
        #expect((0..<50).map { MountainNames.name(seed: Double($0)) } == f["noOpts"]!.strings)
    }

    @Test func randomParams() throws {
        let f = try Fixture.load("randomparams")
        #expect(Procedural.shapes.map(\.id) == f["shapes"]!.list.map { $0["id"]!.s })
        #expect(Procedural.shapes.map(\.label) == f["shapes"]!.list.map { $0["label"]!.s })
        #expect(Procedural.landscapes.map(\.id) == f["landscapes"]!.list.map { $0["id"]!.s })
        #expect(Procedural.landscapes.map(\.label) == f["landscapes"]!.list.map { $0["label"]!.s })
        #expect(Procedural.summitTimes.map(\.id) == f["summitTimes"]!.list.map { $0["id"]!.s })
        #expect(Procedural.summitTimes.map(\.label) == f["summitTimes"]!.list.map { $0["label"]!.s })
        let d = Procedural.defaultParams()
        let fd = f["defaults"]!
        #expect(d.name == fd["name"]!.s && d.minutes == fd["minutes"]!.d && d.height == fd["height"]!.d)
        #expect(d.shape == fd["shape"]!.s && d.biome == fd["biome"]!.s && d.water == fd["water"]!.bool && d.summitAt == fd["summitAt"]!.s && d.seed == fd["seed"]!.d)
        let cases = f["params"]!.list
        #expect(cases.count == 200)
        for c in cases {
            let p = Procedural.randomParams(seed: c["seed"]!.d, minutes: c["keep"]!.optDouble)
            let e = c["params"]!
            #expect(p.name == e["name"]!.s)
            #expect(p.minutes == e["minutes"]!.d)
            #expect(p.height == e["height"]!.d)
            #expect(p.shape == e["shape"]!.s)
            #expect(p.biome == e["biome"]!.s)
            #expect(p.water == e["water"]!.bool)
            #expect(p.village == e["village"]!.bool)
            #expect(p.summitAt == e["summitAt"]!.s)
            #expect(p.seed == e["seed"]!.d)
        }
    }
}

@Suite("Golden: generated mountains")
struct GeneratedGoldenTests {
    /// `Object.assign(defaultParams(), input)`.
    static func params(_ j: JSONValue) -> CustomMountainParams {
        var p = Procedural.defaultParams()
        if let v = j["id"]?.string { p.id = v }
        if let v = j["name"]?.string { p.name = v }
        if let v = j["minutes"]?.number { p.minutes = v }
        if let v = j["height"]?.number { p.height = v }
        if let v = j["shape"]?.string { p.shape = v }
        if let v = j["biome"]?.string { p.biome = v }
        if let v = j["water"]?.bool { p.water = v }
        if let v = j["village"]?.bool { p.village = v }
        if let v = j["summitAt"]?.string { p.summitAt = v }
        if let v = j["seed"]?.number { p.seed = v }
        return p
    }

    @Test func generateMountain() throws {
        let f = try Fixture.load("generated")
        let sets = f["sets"]!.list
        #expect(sets.count >= 40)
        var inexact = 0
        for (n, c) in sets.enumerated() {
            let m = Procedural.generateMountain(Self.params(c["params"]!))
            let e = c["mountain"]!
            let tag = "set \(n) \(e["id"]!.s)"
            #expect(m.id == e["id"]!.s, "\(tag)")
            #expect(m.name == e["name"]!.s, "\(tag)")
            #expect(m.elevation == e["elevation"]!.d && m.startElevation == e["startElevation"]!.d, "\(tag)")
            #expect(Double(m.minutes) == e["minutes"]!.d, "\(tag)")
            #expect(m.biome == e["biome"]!.s && m.custom && m.country == "Custom" && m.region == "Custom", "\(tag)")
            #expect(m.lat == e["lat"]!.d && m.lon == e["lon"]!.d, "\(tag)")
            #expect(m.params?.minutes == e["params"]!["minutes"]!.d && m.params?.height == e["params"]!["height"]!.d
                && m.params?.seed == e["params"]!["seed"]!.d && m.params?.name == e["params"]!["name"]!.s, "\(tag)")
            #expect(m.view.name == e["view"]!["name"]!.s && m.view.elevation == e["view"]!["elevation"]!.d && m.view.distanceKm == 12, "\(tag)")
            let pj = e["projection"]!
            #expect(close(m.projection.azimuth, pj["azimuth"]!.d) && m.projection.fov == pj["fov"]!.d
                && m.projection.pxPerDegX == pj["pxPerDegX"]!.d && m.projection.pxPerDegY == pj["pxPerDegY"]!.d
                && m.projection.horizonY == pj["horizonY"]!.d, "\(tag) projection")
            #expect(m.peakLayer == e["peakLayer"]!.i)
            let layers = e["layers"]!.list
            #expect(m.layers.count == layers.count)
            for (k, layer) in layers.enumerated() {
                #expect(m.layers[k].km == layer["km"]!.list.map(\.d))
                let want = layer["ridge"]!.list.map(\.d)
                #expect(m.layers[k].ridge.count == 401)
                #expect(zip(m.layers[k].ridge, want).allSatisfy { close($0, $1) }, "\(tag) layer \(k)")
                inexact += zip(m.layers[k].ridge, want).filter { $0 != $1 }.count
            }
            if e["snow"]!.isNull {
                #expect(m.snow == nil, "\(tag) snow")
            } else {
                let want = e["snow"]!["lower"]!.list.map(\.optDouble)
                let got = m.snow?.lower ?? []
                #expect(got.count == want.count, "\(tag) snow")
                #expect(zip(got, want).allSatisfy { a, b in (a == nil && b == nil) || (a != nil && b != nil && close(a!, b!)) }, "\(tag) snow")
            }
            #expect(m.water?.y == e["water"]!["y"]?.number, "\(tag) water")
            #expect(close(m.summit.x, e["summit"]!["x"]!.d) && close(m.summit.y, e["summit"]!["y"]!.d), "\(tag) summit")
            let t = e["trail"]!
            #expect(m.trail.name == t["name"]!.s && m.trail.source == "procedural" && m.trail.date == t["date"]!.s, "\(tag)")
            let pts = t["points"]!.list
            #expect(m.trail.points.count == pts.count, "\(tag) points")
            for (k, q) in pts.enumerated() where k < m.trail.points.count {
                let p = m.trail.points[k]
                let ok = close(p.x, q[0]!.d) && close(p.y, q[1]!.d) && p.elevation == q[2]!.d && p.visible == (q[3]!.d != 0) && close(p.t, q[4]!.d)
                #expect(ok, "\(tag) point \(k)")
                if !ok { break }
            }
            #expect(m.trail.camps.map(\.name) == t["camps"]!.list.map { $0["name"]!.s }, "\(tag) camps")
            #expect(m.trail.camps.map(\.elevation) == t["camps"]!.list.map { $0["elevation"]!.d }, "\(tag) camps")
            #expect(zip(m.trail.camps.map(\.t), t["camps"]!.list.map { $0["t"]!.d }).allSatisfy { close($0, $1) }, "\(tag) camps")
            #expect(m.trail.clock.map(\.t) == t["clock"]!.list.map { $0[0]!.d }, "\(tag) clock")
            #expect(m.trail.clock.map(\.hour) == t["clock"]!.list.map { $0[1]!.d }, "\(tag) clock")
            #expect(m.attribution.isEmpty)
            inexact += zip(m.trail.points, pts).filter { $0.x != $1[0]!.d || $0.y != $1[1]!.d || $0.t != $1[4]!.d }.count
        }
        // Every ridge and trail value is round1-ed, so libm's last-bit differences never
        // show: they must all be identical to the JS output, not just close.
        #expect(inexact == 0, "\(inexact) ridge/trail values differ from the JS output")
    }

    @Test func roundTripsThroughJSON() throws {
        let m = Procedural.generateMountain(Procedural.randomParams(seed: 5, minutes: 30))
        let back = try JSONDecoder().decode(Mountain.self, from: JSONEncoder().encode(m))
        #expect(back == m)
        let json = try JSONDecoder().decode(JSONValue.self, from: JSONEncoder().encode(Procedural.generateMountain(Procedural.defaultParams())))
        #expect(json["water"] != nil, "water is written (as an object or null)")
        #expect(json["snow"] != nil, "snow is written (as an object or null)")
    }
}

@Suite("Golden: sky")
struct SkyGoldenTests {
    @Test func dayOfYear() throws {
        let f = try Fixture.load("solar")
        for c in f["doys"]!.list {
            let got = Sky.dayOfYear(c["input"]!.optString)
            #expect(got == c["doy"]!.d, "\(c["input"]!)")
        }
    }

    @Test func solarPositions() throws {
        let f = try Fixture.load("solar")
        let rows = f["solar"]!.list
        #expect(rows.count > 3000)
        for row in rows {
            let r = row.list.map(\.d)
            let p = Sky.solarPosition(latitude: r[0], dayOfYear: r[1], hour: r[2])
            #expect(close(p.elevation, r[3]) && close(p.azimuth, r[4]), "\(r)")
        }
    }

    @Test func sunriseAndSunset() throws {
        let f = try Fixture.load("solar")
        for row in f["sunrise"]!.list {
            let lat = row[0]!.d
            let doy = row[1]!.d
            #expect(Sky.sunriseHour(latitude: lat, dayOfYear: doy) == row[2]!.optDouble, "\(lat) \(doy)")
            #expect(Sky.sunsetHour(latitude: lat, dayOfYear: doy) == row[3]!.optDouble, "\(lat) \(doy)")
        }
    }

    @Test func phasesForEveryPeak() throws {
        let f = try Fixture.load("skyphase")
        let lib = try Fixture.library()
        let peaks = f["peaks"]!.list
        #expect(peaks.count == lib.entries.count + 2)
        for peak in peaks {
            let lat = peak["lat"]!.optDouble
            let date = peak["date"]!.optString
            if let id = peak["id"]?.string, let entry = lib.entry(id: id) {
                let m = try lib.mountain(id: entry.id)
                #expect(m.lat == lat && m.trail.date == date)
            }
            for s in peak["samples"]!.list {
                let st = SkyState(latitude: lat, date: date, hour: s["hour"]!.d)
                let tag = "\(peak["id"]!.s) @ \(s["hour"]!.d)"
                #expect(st.solarHour == s["solar"]!.d && st.evening == s["evening"]!.bool, "\(tag)")
                #expect(close(st.sunElevation, s["elevation"]!.d) && close(st.sunAzimuth, s["azimuth"]!.d), "\(tag)")
                #expect(st.from.rawValue == s["from"]!.s && st.to.rawValue == s["to"]!.s, "\(tag)")
                #expect(st.transition.rawValue == s["mode"]!.s, "\(tag)")
                // smoothstep of a ratio of libm-derived elevations: 1e-7 absolute
                #expect(Swift.abs(st.blend - s["t"]!.d) <= 1e-7, "\(tag)")
                #expect(Swift.abs(st.night - s["night"]!.d) <= 1e-9 && Swift.abs(st.level - s["level"]!.d) <= 1e-9, "\(tag)")
            }
        }
    }
}

@Suite("Golden: trail, clock and camps on every shipped peak")
struct TrailGoldenTests {
    @Test func everyPeak() throws {
        let f = try Fixture.load("trail")
        let lib = try Fixture.library()
        #expect(lib.entries.count == 48)
        #expect(f["count"]!.i == lib.entries.count)
        for peak in f["peaks"]!.list {
            let m = try lib.mountain(id: peak["id"]!.s)
            for s in peak["samples"]!.list {
                let t = s["t"]!.d
                let tag = "\(m.id) t=\(t)"
                let p = try #require(m.trail.position(at: t))
                #expect(p.x == s["x"]!.d && p.y == s["y"]!.d && p.elevation == s["elevation"]!.d, "\(tag)")
                #expect(p.visible == s["visible"]!.bool && p.index == s["index"]!.i, "\(tag)")
                let hour = m.trail.hour(at: t)
                #expect(hour == s["hour"]!.d, "\(tag)")
                #expect(SummitFormat.clock(hour) == s["clock"]!.s, "\(tag)")
                #expect(m.trail.nextCamp(after: t)?.name == s["next"]!.optString, "\(tag)")
                #expect(m.trail.nextCamp(after: t)?.t == s["nextT"]!.optDouble, "\(tag)")
                #expect(m.trail.lastCamp(at: t)?.name == s["last"]!.optString, "\(tag)")
            }
        }
    }

    @Test func clockKeyframes() throws {
        let f = try Fixture.load("trail")
        for c in f["clockCases"]!.list {
            let clock = c["clock"]!.list.map { ClockKey(t: $0[0]!.d, hour: $0[1]!.d) }
            #expect(Climb.clockHour(clock, at: c["t"]!.d) == c["hour"]!.d)
        }
    }
}

@Suite("Golden: session engine, formatting, durations")
struct EngineGoldenTests {
    @Test func engine() throws {
        let f = try Fixture.load("engine")
        for c in f["engine"]!.list {
            let s = Session(id: "x", mountain: MountainSnapshot(id: "x", name: "X", elevation: 1), task: nil, minutes: 1,
                            startedAt: c["session"]!["startedAt"]!.d, endsAt: c["session"]!["endsAt"]!.d)
            let now = c["now"]!.d
            #expect(s.progress(at: now) == c["progress"]!.d)
            #expect(s.remainingMs(at: now) == c["remaining"]!.d)
            #expect(s.isDue(at: now) == c["due"]!.bool)
        }
        for c in f["remaining"]!.list {
            #expect(SummitFormat.remaining(c["ms"]!.d) == c["text"]!.s, "\(c["ms"]!.d)")
            #expect(SummitFormat.badge(c["ms"]!.d) == c["badge"]!.s, "\(c["ms"]!.d)")
        }
        for c in f["clocks"]!.list { #expect(SummitFormat.clock(c["hour"]!.d) == c["text"]!.s, "\(c["hour"]!.d)") }
        for c in f["elevations"]!.list { #expect(SummitFormat.elevation(c["m"]!.d) == c["text"]!.s, "\(c["m"]!.d)") }
        for c in f["minutes"]!.list { #expect(SummitFormat.minutes(c["min"]!.i) == c["text"]!.s) }
    }

    @Test func durations() throws {
        let f = try Fixture.load("durations")
        let catalog = try Fixture.library().entries
        #expect(Durations.all == f["durations"]!.list.map(\.i))
        for c in f["categories"]!.list { #expect(Durations.category(for: c["minutes"]!.d) == c["category"]!.i, "\(c["minutes"]!.d)") }
        for c in f["byDuration"]!.list {
            #expect(Durations.peaks(catalog, for: c["minutes"]!.i).map(\.id) == c["ids"]!.strings)
        }
        for c in f["ranked"]!.list {
            #expect(Durations.ranked(catalog, by: c["minutes"]!.d).map(\.id) == c["ids"]!.strings)
        }
    }
}

@Suite("Golden: blocklist rules")
struct BlocklistGoldenTests {
    @Test func constants() throws {
        let f = try Fixture.load("blocklist")
        let groups = f["siteGroups"]!.list
        #expect(Blocklist.siteGroups.count == groups.count)
        for (g, j) in zip(Blocklist.siteGroups, groups) {
            #expect(g.id == j["id"]!.s && g.label == j["label"]!.s && g.defaultOn == (j["defaultOn"]?.bool ?? false))
            #expect(g.sites.map(\.domain) == j["sites"]!.list.map { $0[0]!.s })
            #expect(g.sites.map(\.name) == j["sites"]!.list.map { $0[1]!.s })
        }
        #expect(Blocklist.defaultList == f["defaultBlocklist"]!.strings)
        #expect(Blocklist.legacyDefaultList == f["legacyDefault"]!.strings)
        #expect(Blocklist.version == f["version"]!.i)
        let aliases = f["aliases"]!.object!
        #expect(Blocklist.aliases.count == aliases.count)
        for (k, v) in aliases { #expect(Blocklist.aliases[k] == v.strings, "\(k)") }
    }

    @Test func rules() throws {
        let f = try Fixture.load("blocklist")
        for c in f["normalize"]!.list {
            #expect(Blocklist.normalizeDomain(c["input"]!.s) == c["output"]!.optString, "\(c["input"]!.s.debugDescription)")
        }
        for c in f["expand"]!.list { #expect(Blocklist.expand(c["list"]!.strings) == c["output"]!.strings) }
        for c in f["migrate"]!.list {
            let stored: [String]? = c["stored"]!.isNull ? nil : c["stored"]!.strings
            let version: Int? = c["version"]!.isNull ? nil : c["version"]!.i
            #expect(Blocklist.migrate(stored, version: version) == c["output"]!.strings, "\(c)")
        }
        for c in f["tasks"]!.list { #expect(Session.cleanTask(c["input"]!.s) == c["output"]!.s, "\(c["input"]!.s.debugDescription)") }
        for c in f["merge"]!.list {
            let cur: [String]? = c["current"]!.isNull ? nil : c["current"]!.strings
            let prop: [String]? = c["proposed"]!.isNull ? nil : c["proposed"]!.strings
            #expect(Blocklist.mergeDuringClimb(current: cur, proposed: prop) == c["output"]!.strings)
        }
    }
}

@Suite("Golden: logbook")
struct LogbookGoldenTests {
    static func session(_ j: JSONValue) throws -> Session {
        try JSONDecoder().decode(Session.self, from: JSONEncoder().encode(j))
    }

    @Test func entriesAndStats() throws {
        let f = try Fixture.load("logbook")
        for c in f["entries"]!.list {
            let s = try Self.session(c["session"]!)
            let extra = c["extra"]!
            let status: ClimbStatus = c["status"]!.s == "summited" ? .summited : .turnedBack
            let got = Logbook.makeEntry(session: s, now: c["now"]!.d, status: status,
                                        reachedElevation: extra["reachedElevation"]?.number, gameTime: extra["gameTime"]?.string)
            let want = try JSONDecoder().decode(LogEntry.self, from: JSONEncoder().encode(c["entry"]!))
            #expect(got == want)
            // same JSON shape as the JS object
            let gotJSON = try JSONDecoder().decode(JSONValue.self, from: JSONEncoder().encode(got))
            #expect(gotJSON == c["entry"]!)
        }
        for c in f["stats"]!.list {
            let entries = c["entries"]!.list.map(LogEntry.init(json:))
            let st = Logbook.stats(entries)
            #expect(st.peaks == c["stats"]!["peaks"]!.i && st.metres == c["stats"]!["metres"]!.d && st.minutes == c["stats"]!["minutes"]!.i)
        }
    }
}
