import Foundation
import Testing
@testable import SummitCore

/// Locations of the golden fixtures (Tests/fixtures, made by make_golden.mjs) and
/// the shipped data (extension/data), found from this source file.
enum Paths {
    static let testsDir = URL(fileURLWithPath: #filePath).deletingLastPathComponent().deletingLastPathComponent()
    static let fixtures = testsDir.appendingPathComponent("fixtures")
    static let repo = testsDir.deletingLastPathComponent().deletingLastPathComponent().deletingLastPathComponent()
    static let data = repo.appendingPathComponent("extension").appendingPathComponent("data")
}

enum Fixture {
    static func load(_ name: String) throws -> JSONValue {
        let url = Paths.fixtures.appendingPathComponent(name + ".json")
        return try JSONDecoder().decode(JSONValue.self, from: Data(contentsOf: url))
    }

    static func library() throws -> MountainLibrary { try MountainLibrary(directory: Paths.data) }
}

extension JSONValue {
    var d: Double { number ?? .nan }
    var i: Int { Int(number ?? .nan) }
    var s: String { string ?? "" }
    var list: [JSONValue] { array ?? [] }
    var strings: [String] { list.map(\.s) }
    var optString: String? { isNull ? nil : string }
    var optDouble: Double? { isNull ? nil : number }
}

/// Floats from arithmetic that uses libm (sin, pow, exp...) may differ from V8's
/// fdlibm in the last bit, so they are compared with a relative tolerance of 1e-9
/// (ten million times wider than one ulp, far tighter than anything visible).
func close(_ a: Double, _ b: Double, _ tol: Double = 1e-9) -> Bool {
    if a.isNaN && b.isNaN { return true }
    return Swift.abs(a - b) <= tol * Swift.max(1, Swift.abs(a), Swift.abs(b))
}

/// The bit pattern of a double as 16 hex digits (what make_golden.mjs writes for noise).
func bits(_ v: Double) -> String {
    let h = String(v.bitPattern, radix: 16)
    return String(repeating: "0", count: 16 - h.count) + h
}

extension LogEntry {
    /// A log entry decoded leniently from a JS object (missing fields as defaults).
    init(json e: JSONValue) {
        self.init(
            id: e["id"]?.string ?? "", mountainId: e["mountainId"]?.string ?? "", name: e["name"]?.string ?? "",
            localName: e["localName"]?.string, country: e["country"]?.string, region: e["region"]?.string,
            elevation: e["elevation"]?.number ?? 0, trail: e["trail"]?.string, startElevation: e["startElevation"]?.number,
            minutes: Int(e["minutes"]?.number ?? 0), startedAt: e["startedAt"]?.number ?? 0, endedAt: e["endedAt"]?.number ?? 0,
            status: e["status"]?.string == "summited" ? .summited : .turnedBack, reachedElevation: e["reachedElevation"]?.number,
            gameTime: e["gameTime"]?.string, custom: e["custom"]?.bool ?? false, task: e["task"]?.string
        )
    }
}
