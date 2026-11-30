// The assertions of tests/core.test.mjs, tests/picker.test.mjs and
// tests/data.test.mjs, ported to SummitCore (buildBlockRules and flagEmoji are
// not ported, so their tests are not either).
import Foundation
import Testing
@testable import SummitCore

@Suite("Ported: core.test.mjs")
struct CorePortedTests {
    @Test func normalizeDomain() {
        #expect(Blocklist.normalizeDomain("https://www.YouTube.com/watch?v=1") == "youtube.com")
        #expect(Blocklist.normalizeDomain("m.youtube.com:443/feed") == "m.youtube.com")
        #expect(Blocklist.normalizeDomain("*.reddit.com") == "reddit.com")
        #expect(Blocklist.normalizeDomain("  news.ycombinator.com  ") == "news.ycombinator.com")
        #expect(Blocklist.normalizeDomain("not a domain") == nil)
        #expect(Blocklist.normalizeDomain("localhost") == nil)
        #expect(Blocklist.normalizeDomain("") == nil)
    }

    @Test func expandAddsAliasesOnce() {
        #expect(Blocklist.expand(["youtube.com", "https://youtube.com", "example.org"])
            == ["youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com", "example.org"])
    }

    @Test func growButNotShrink() {
        #expect(Blocklist.mergeDuringClimb(current: ["youtube.com"], proposed: []) == ["youtube.com"])
        #expect(Blocklist.mergeDuringClimb(current: ["youtube.com"], proposed: ["reddit.com"]) == ["youtube.com", "reddit.com"])
    }

    @Test func progressRemainingBadge() {
        let s = Session(id: "s", mountain: MountainSnapshot(id: "m", name: "M", elevation: 1), task: nil, minutes: 45,
                        startedAt: 1000, endsAt: 1000 + 45 * 60000)
        #expect(s.progress(at: 1000) == 0)
        #expect(s.progress(at: s.endsAt + 5) == 1)
        #expect(Swift.abs(s.progress(at: 1000 + 15 * 60000) - 1.0 / 3) < 1e-9)
        #expect(SummitFormat.remaining(s.remainingMs(at: 1000)) == "45:00")
        #expect(SummitFormat.remaining(90 * 60000 + 5000) == "1:30:05")
        #expect(SummitFormat.badge(44 * 60000 + 1) == "45")
        #expect(SummitFormat.badge(30000) == "1")
        #expect(SummitFormat.badge(0) == "")
        #expect(SummitFormat.badge(119 * 60000) == "1h")
    }

    @Test func clockKeyframes() {
        let clock = [ClockKey(t: 0, hour: 8), ClockKey(t: 0.45, hour: 14), ClockKey(t: 0.46, hour: 24.5), ClockKey(t: 1, hour: 30.5)]
        #expect(Climb.clockHour(clock, at: 0) == 8)
        #expect(Climb.clockHour(clock, at: 0.45) == 14)
        #expect(Swift.abs(Climb.clockHour(clock, at: 0.455) - 19.25) < 1e-9)
        #expect(Climb.clockHour(clock, at: 1) == 30.5)
        #expect(SummitFormat.clock(30.5) == "06:30")
        #expect(SummitFormat.clock(23.999) == "00:00")
        #expect(SummitFormat.clock(21.5) == "21:30")
    }

    @Test func trailPointAt() {
        let pts = [TrailPoint(x: 0, y: 100, elevation: 1000, visible: true, t: 0),
                   TrailPoint(x: 10, y: 50, elevation: 2000, visible: false, t: 0.5),
                   TrailPoint(x: 20, y: 0, elevation: 3000, visible: true, t: 1)]
        let p = Climb.trailPoint(pts, at: 0.25)
        #expect(p?.x == 5 && p?.y == 75 && p?.elevation == 1500)
        #expect(Climb.trailPoint(pts, at: 1)?.elevation == 3000)
        #expect(Climb.trailPoint(pts, at: -1)?.elevation == 1000)
        #expect(Climb.trailPoint([], at: 0.5) == nil)
    }

    @Test func campsAheadAndBehind() {
        let camps = [Camp(name: "A", elevation: 0, t: 0), Camp(name: "B", elevation: 0, t: 0.4), Camp(name: "C", elevation: 0, t: 0.8)]
        #expect(Climb.nextCamp(camps, after: 0)?.name == "B")
        #expect(Climb.nextCamp(camps, after: 0.5)?.name == "C")
        #expect(Climb.nextCamp(camps, after: 0.9) == nil)
        #expect(Climb.lastCamp(camps, at: 0.5)?.name == "B")
    }

    @Test func logEntriesAndStats() {
        let fuji = MountainSnapshot(id: "fuji", name: "Mt. Fuji", country: "Japan", elevation: 3776, startElevation: 2305,
                                    trail: "Yoshida Trail", clockEnd: 28.75)
        let session = Session(id: "s1", mountain: fuji, task: nil, minutes: 45, startedAt: 0, endsAt: 45 * 60000)
        let done = Logbook.makeEntry(session: session, now: 45 * 60000, status: .summited)
        #expect(done.status == .summited)
        #expect(done.reachedElevation == 3776)
        #expect(done.gameTime == "04:45")
        let back = Logbook.makeEntry(session: session, now: 20 * 60000, status: .turnedBack, reachedElevation: 2890.4, gameTime: "01:10")
        #expect(back.status == .turnedBack)
        #expect(back.reachedElevation == 2890)
        let stats = Logbook.stats([done, back])
        #expect(stats.peaks == 1)
        #expect(stats.metres == Double((3776 - 2305) + (2890 - 2305)))
        #expect(stats.minutes == 65)
    }

    @Test func rankByDuration() {
        struct P: PeakSummary { var id: String; var minutes: Int; var elevation = 0.0; var startElevationOrNil: Double? = nil }
        let list = [P(id: "a", minutes: 15), P(id: "b", minutes: 45), P(id: "c", minutes: 60)]
        #expect(Durations.ranked(list, by: 50).map(\.id) == ["b", "c", "a"])
    }

    @Test func siteGroups() {
        let social = Blocklist.siteGroups.first { $0.id == "social" }
        #expect(social?.defaultOn == true)
        #expect(Blocklist.defaultList == social?.sites.map(\.domain))
        for g in Blocklist.siteGroups { for s in g.sites { #expect(Blocklist.normalizeDomain(s.domain) == s.domain) } }
        #expect(Blocklist.expand(["threads.net"]).contains("threads.com"))
        let all = Blocklist.siteGroups.flatMap { $0.sites.map(\.domain) }
        #expect(Set(all).count == all.count, "no domain in two groups")
    }

    @Test func migrate() {
        #expect(Blocklist.migrate(nil, version: 0) == Blocklist.defaultList)
        #expect(Blocklist.migrate(["youtube.com"], version: nil) == Blocklist.defaultList)
        #expect(Blocklist.migrate(["youtube.com"], version: 2) == ["youtube.com"])
        #expect(Blocklist.migrate(["reddit.com"], version: 1) == ["reddit.com"])
        #expect(Blocklist.migrate([], version: 1) == [])
        #expect(Blocklist.migrate(["youtube.com"], version: 1) == Blocklist.defaultList)
        #expect(Blocklist.migrate(nil, version: nil) == Blocklist.defaultList)
        #expect(Blocklist.migrate(["youtube.com", "cnn.com"], version: 1) == ["youtube.com", "cnn.com"])
        #expect(Blocklist.migrate(["youtube.com"], version: Blocklist.version) == ["youtube.com"])
    }

    @Test func cleanTask() {
        #expect(Session.cleanTask("  read   ch. 4 \n notes ") == "read ch. 4 notes")
        #expect(Session.cleanTask("  Finish   the\nSTAT139 set  ") == "Finish the STAT139 set")
        #expect(Session.cleanTask(nil) == "")
        #expect(Session.cleanTask(String(repeating: "x", count: 300)).count == 140)
    }

    @Test func startSession() throws {
        let m = MountainSnapshot(id: "fuji", name: "Mt. Fuji", elevation: 3776)
        let s = try #require(Session.start(mountain: m, minutes: 44.6, task: "  write   ", now: 1_700_000_000_000))
        #expect(s.id == "2023-11-14T22:13:20.000Z-fuji")
        #expect(s.minutes == 45 && s.endsAt == 1_700_000_000_000 + 45 * 60000 && s.task == "write")
        #expect(Session.start(mountain: m, minutes: 0.4, task: nil, now: 0) == nil)
        #expect(Session.start(mountain: m, minutes: 601, task: nil, now: 0) == nil)
        #expect(Session.start(mountain: m, minutes: 30, task: "   ", now: 0)?.task == nil)
    }
}

@Suite("Ported: picker.test.mjs")
struct PickerPortedTests {
    @Test func durationCategories() {
        #expect(Durations.all == [15, 25, 45, 60, 90, 120])
        #expect(Durations.category(for: 50) == 45)
        #expect(Durations.category(for: 75) == 60)
        #expect(Durations.category(for: 500) == 120)
        #expect(Durations.category(for: 1) == 15)
    }

    @Test func catalogCategoriesAndCodes() throws {
        for m in try Fixture.library().entries {
            #expect(Durations.all.contains(m.minutes), "\(m.id)")
            #expect(m.countryCode.count == 2 && m.countryCode.allSatisfy { $0.isASCII && $0.isUppercase }, "\(m.id)")
        }
    }

    @Test func peaksForDuration() throws {
        let catalog = try Fixture.library().entries
        let list = Durations.peaks(catalog, for: 45)
        #expect(!list.isEmpty)
        #expect(list.allSatisfy { $0.minutes == 45 })
        for i in 1..<list.count {
            #expect(list[i - 1].elevation - list[i - 1].startElevation <= list[i].elevation - list[i].startElevation)
        }
        #expect(Durations.peaks(catalog, for: 33).isEmpty)
    }

    @Test func namesDeterministicVariedRealWords() throws {
        #expect(MountainNames.name(seed: 42, shape: "horn", biome: "alpine") == MountainNames.name(seed: 42, shape: "horn", biome: "alpine"))
        var names = Set<String>()
        let shapes = ["horn", "cone", "ridge", "mesa"]
        for i in 0..<200 { names.insert(MountainNames.name(seed: Double(i), shape: shapes[i % 4], biome: "alpine")) }
        #expect(names.count > 120, "only \(names.count) distinct names in 200")
        let pattern = try Regex("^[A-ZÀ-Ý][\\p{L}' -]+$")
        for n in names { #expect(n.wholeMatch(of: pattern) != nil, "\(n)") }
    }

    @Test func surpriseMe() {
        let a = Procedural.randomParams(seed: 1, minutes: 37)
        let b = Procedural.randomParams(seed: 2, minutes: 37)
        #expect(a.minutes == 37)
        #expect(a != b)
        #expect(Procedural.randomParams(seed: 1, minutes: 37) == a, "seeded")
        var shapes = Set<String>(), biomes = Set<String>(), times = Set<String>()
        for i in 0..<300 {
            let p = Procedural.randomParams(seed: Double(i), minutes: 25)
            shapes.insert(p.shape); biomes.insert(p.biome); times.insert(p.summitAt)
            #expect(p.height >= 500 && p.height <= 8849, "height \(p.height)")
            #expect(p.name.count > 2)
        }
        #expect(shapes.count == Procedural.shapes.count)
        #expect(biomes.count == Procedural.landscapes.count)
        #expect(times.count == Procedural.summitTimes.count)
        var withId = a
        withId.id = "custom-test"
        let m = Procedural.generateMountain(withId)
        #expect(m.name == a.name)
        #expect(m.minutes == 37)
        #expect(m.id == "custom-test")
        #expect(m.layers[m.peakLayer].ridge.count == 401)
    }
}

@Suite("Ported: data.test.mjs (decoded through MountainLibrary)")
struct DataPortedTests {
    @Test func catalogAgreesWithFiles() throws {
        let lib = try Fixture.library()
        #expect(lib.catalog.schema == 1)
        let ids = lib.entries.map(\.id)
        #expect(Set(ids).count == ids.count, "catalog ids are unique")
        let files = try FileManager.default.contentsOfDirectory(atPath: Paths.data.appendingPathComponent("mountains").path)
            .filter { $0.hasSuffix(".json") }.map { String($0.dropLast(5)) }
        #expect(ids.sorted() == files.sorted())
        for e in lib.entries {
            let m = try lib.mountain(id: e.id)
            #expect(e.name == m.name && e.country == m.country && e.region == m.region && e.lat == m.lat && e.lon == m.lon, "\(e.id)")
            #expect(e.elevation == m.elevation && e.minutes == m.minutes && e.biome == m.biome, "\(e.id)")
            #expect(e.trail == m.trail.name && e.view == m.view.name, "\(e.id)")
            #expect(e.startElevation == m.trail.camps[0].elevation, "\(e.id)")
            #expect(e.clockStart == m.trail.clock.first?.hour && e.clockEnd == m.trail.clock.last?.hour, "\(e.id)")
            #expect(m.countryCode == e.countryCode)
        }
    }

    @Test func starterPeaksShipped() throws {
        let ids = try Fixture.library().entries.map(\.id)
        for id in ["table-mountain", "half-dome", "fuji", "matterhorn", "rainier", "robson", "kilimanjaro", "everest"] {
            #expect(ids.contains(id), "missing \(id)")
        }
    }

    @Test func everyMountainFollowsTheSchema() throws {
        let lib = try Fixture.library()
        for m in try lib.allMountains() {
            #expect(m.schema == 1 && !m.custom && m.elevation > 0, "\(m.id)")
            let p = m.projection
            #expect(Swift.abs(p.pxPerDegX - 1600 / p.fov) < 0.02)
            let ex = p.pxPerDegY / p.pxPerDegX
            #expect(ex >= 1 - 1e-6 && ex <= 2.2 + 1e-6)
            #expect(p.horizonY >= 600 && p.horizonY <= 700)
            #expect(m.summit.x >= 560 && m.summit.x <= 1040 && m.summit.y >= 230 && m.summit.y <= 320, "\(m.id)")
            #expect(m.layers.count >= 3 && m.layers.count <= 5)
            for (i, l) in m.layers.enumerated() {
                #expect(l.ridge.count == 401 && l.ridge.allSatisfy { $0.isFinite && $0 >= 0 && $0 <= 900 }, "\(m.id) layer \(i)")
                if i > 0 { #expect(m.layers[i - 1].km[0] >= l.km[1] - 1e-9, "layers run far to near") }
            }
            #expect(m.peakLayer >= 0 && m.peakLayer < m.layers.count)
            #expect(Swift.abs(m.layers[m.peakLayer].ridge.min()! - m.summit.y) <= 20, "\(m.id)")
            #expect(m.layers.last!.ridge.contains { $0 < 899 })
            if let snow = m.snow { #expect(snow.lower.count == 401) }
            if let w = m.water { #expect(w.y > 0 && w.y < 900) }
            let pts = m.trail.points
            #expect(pts.count >= 120 && pts.count <= 400, "\(m.id) points")
            #expect(["OpenStreetMap", "waypoints"].contains(m.trail.source))
            #expect(pts.first!.t == 0 && pts.last!.t == 1)
            for k in 1..<pts.count { #expect(pts[k].t >= pts[k - 1].t) }
            #expect(JS.hypot(pts.last!.x - m.summit.x, pts.last!.y - m.summit.y) <= 25)
            #expect(Swift.abs(pts.last!.elevation - m.elevation) <= 0.015 * m.elevation)
            let camps = m.trail.camps
            #expect(camps[0].t == 0)
            for k in 1..<camps.count { #expect(camps[k].t >= camps[k - 1].t && camps[k].t <= 1) }
            #expect(Swift.abs(pts[0].elevation - camps[0].elevation) <= Swift.max(60, 0.05 * camps[0].elevation))
            let clock = m.trail.clock
            #expect(clock.first!.t == 0 && clock.last!.t == 1)
            for k in 1..<clock.count { #expect(clock[k].t >= clock[k - 1].t && clock[k].hour >= clock[k - 1].hour) }
            #expect(m.trail.date.wholeMatch(of: /(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])/) != nil)
            #expect(!m.attribution.isEmpty)
        }
    }

    @Test func landscapesDecodeAndKeepEveryField() throws {
        let lib = try Fixture.library()
        let dir = Paths.data.appendingPathComponent("landscapes")
        let files = try FileManager.default.contentsOfDirectory(atPath: dir.path).filter { $0.hasSuffix(".json") }
        #expect(!files.isEmpty)
        for file in files {
            let id = String(file.dropLast(5))
            let l = try #require(try lib.landscape(id: id))
            let raw = try JSONDecoder().decode(JSONValue.self, from: Data(contentsOf: dir.appendingPathComponent(file)))
            #expect(l.features.count == (raw["features"]?.array?.count ?? 0), "\(id)")
            #expect(l.features.allSatisfy { !$0.type.isEmpty }, "\(id)")
            // nothing is lost: re-encoding gives the same JSON
            let again = try JSONDecoder().decode(JSONValue.self, from: JSONEncoder().encode(l))
            #expect(again == raw, "\(id)")
        }
        let fuji = try lib.mountainWithLandscape(id: "fuji")
        #expect(fuji.landscape?.features.contains { $0.type == "headlamps" } == true)
        #expect(try lib.landscape(id: "no-such-peak") == nil)
        #expect(throws: MountainLibrary.LoadError.unknownMountain("no-such-peak")) { try lib.mountain(id: "no-such-peak") }
    }

    @Test func unknownLandscapeFieldsSurvive() throws {
        let json = #"{"near":"rock","future":{"a":[1,true,null]},"features":[{"type":"rocket","fuel":3.5,"stages":[1,2]}]}"#
        let l = try JSONDecoder().decode(Landscape.self, from: Data(json.utf8))
        #expect(l.near == "rock")
        #expect(l.fields["future"]?["a"]?[1]?.bool == true)
        #expect(l.features.first?.type == "rocket")
        #expect(l.features.first?["fuel"]?.number == 3.5)
    }

    @Test func sessionRoundTripsWithJSShape() throws {
        let js = #"{"id":"2026-11-30T12:00:00.000Z-fuji","mountain":{"id":"fuji","name":"Mt. Fuji","localName":"富士山","country":"Japan","region":"Asia","elevation":3776,"startElevation":2305,"trail":"Yoshida Trail","minutes":45,"clockStart":21.5,"clockEnd":28.5,"custom":false},"task":"read","minutes":45,"startedAt":1796040000000,"endsAt":1796042700000}"#
        let s = try JSONDecoder().decode(Session.self, from: Data(js.utf8))
        #expect(s.mountain.localName == "富士山" && s.task == "read" && s.minutes == 45)
        let back = try JSONDecoder().decode(JSONValue.self, from: JSONEncoder().encode(s))
        #expect(back == (try JSONDecoder().decode(JSONValue.self, from: Data(js.utf8))))
        let lib = try Fixture.library()
        let snap = MountainSnapshot(try lib.mountain(id: "fuji"))
        #expect(snap.startElevation != nil && snap.clockEnd != nil && snap.trail != nil && snap.params == nil)
    }
}
