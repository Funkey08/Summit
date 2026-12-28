import Foundation
import Testing
@testable import SummitCore

// Drifting clouds keep out of the poster title band by default (decision m-cloud-title).

@Suite("Looks v2: clouds clear the title")
struct LookTitleBandTests {
    @Test func spritesMissingTheBandStay() {
        #expect(LayeredLook.clearTitleY(450, h: 100) == 450)
        #expect(LayeredLook.clearTitleY(0, h: 120) == 0)
    }

    @Test func overlappingSpritesMoveBelowOrAbove() {
        // Cloud at 170, 122 tall: 270 down vs 172 up, but up does not fit -> just below the band.
        #expect(LayeredLook.clearTitleY(170, h: 122) == 440)
        // A small cloud grazing the band's top: up is the smaller move and fits.
        #expect(LayeredLook.clearTitleY(60, h: 80) == 40)
        // A tall cloud that cannot fit above goes below.
        #expect(LayeredLook.clearTitleY(100, h: 200) == 440)
    }

    static func doc(_ clear: Bool?) -> Data {
        var d: [String: Any] = [
            "format": "summit-looks/2", "size": [2560, 1640],
            "phases": [
                "h12.00": ["loop": 144, "layers": [
                    ["name": "back", "file": "h12.00/back.jpg", "x": 0, "y": 0, "w": 2560, "h": 1640],
                ], "sprites": [
                    ["name": "cloud", "z": "back", "frames": ["h12.00/cloud.png"], "x": -560, "y": 170, "w": 487, "h": 122,
                     "motion": ["type": "drift", "vx": 43.33, "period": 72]],
                    ["name": "boat", "z": "back", "frames": ["h12.00/boat.png"], "x": 900, "y": 200, "w": 40, "h": 20,
                     "motion": ["type": "bob", "ax": 3, "period": 6]],
                ]],
                "h21.00": ["loop": 9, "layers": [
                    ["name": "back", "file": "h21.00/back.jpg", "x": 0, "y": 0, "w": 2560, "h": 1640],
                ]],
            ],
        ]
        if let clear { d["cloudsClearTitle"] = clear }
        return try! JSONSerialization.data(withJSONObject: d)
    }

    @Test func driftingCloudsClearTheTitleByDefault() throws {
        let look = try LayeredLook.parse(Self.doc(nil)).clearingTitle()
        let sps = look.phases["h12.00"]?.sprites ?? []
        #expect(sps.first { $0.name == "cloud" }?.y == 440)
        #expect(sps.first { $0.name == "boat" }?.y == 200)   // only drifting sprites move
    }

    @Test func optOutKeepsTheArtistsPlace() throws {
        let look = try LayeredLook.parse(Self.doc(false)).clearingTitle()
        #expect(look.phases["h12.00"]?.sprites?.first { $0.name == "cloud" }?.y == 170)
    }
}
