import SummitCore
import SummitScene
import SwiftUI

/// The alternative Expedition layouts (drawer, framed print) and their own snapshot states.
/// Temporary for c-ui-layouts: the Settings "Layout" choice (c-ui-picked) replaces the env hook.
extension RootView {
    /// Snapshot-only: SUMMIT_SNAPSHOT_LAYOUT=drawer|framed shows that layout (else the ticket).
    static var snapshotLayout: String? { ProcessInfo.processInfo.environment["SUMMIT_SNAPSHOT_LAYOUT"] }
}

#if DEBUG
extension SnapshotRunner {
    /// The drawer layout's extra states (c-poster-drawer's screen names).
    static var drawerShots: [(String, (AppModel) -> Void)] {
        [
            // The poster with its plan rail slid out (day, and the night-winter look of 17).
            ("01c-expedition-settings-open", { m in m.tab = .expedition; m.planRailOpen = true }),
            ("01d-expedition-settings-open-night", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .night, season: .winter)
                m.planRailOpen = true
            }),
            ("02c-expedition-90min-settings-open", { m in m.selectDuration(90); m.planRailOpen = true }),
            // A bright midday snow peak behind the poster title (contrast check).
            ("01e-expedition-matterhorn-midday", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
            }),
            // The open plan printed over a bright midday snow scene (legibility of the white type).
            ("01g-expedition-settings-open-midday", { m in
                m.selectPeak("matterhorn")
                m.look = SceneLook(timeOfDay: .morning, season: .summer)
                m.planRailOpen = true
            }),
            // A long name under the moon (a tight sky: small title, short kicker).
            ("01f-expedition-carstensz-night", { m in
                m.selectDuration(90)
                m.selectPeak("carstensz")
                m.look = SceneLook(timeOfDay: .night, season: .winter)
            }),
        ]
    }

    /// The framed print (luggage tag) layout's extra states (c-poster-tag's screen names).
    static var framedShots: [(String, (AppModel) -> Void)] {
        [
            // The Expedition poster with a printed slip open.
            ("01c-expedition-settings-open", { m in
                m.look = SceneLook(timeOfDay: .dawn, season: .autumn)
                m.snapshotExpeditionMenu = "time"
            }),
            ("01d-expedition-peak-list", { m in m.snapshotExpeditionMenu = "peak" }),
            ("01e-expedition-task-written", { m in m.task = "Draft the chapter 3 outline and send it to Maya" }),
            // The tag layout across peaks of every length category, name length and sky.
            ("01g-expedition-k2-afternoon", { m in
                m.selectDuration(120); m.selectPeak("k2")
                m.look = SceneLook(timeOfDay: .afternoon, season: .summer)
            }),
            ("01h-expedition-carstensz-dawn", { m in
                m.selectDuration(90); m.selectPeak("carstensz")
                m.look = SceneLook(timeOfDay: .dawn, season: nil)
            }),
            ("01i-expedition-ojos-night", { m in
                m.selectDuration(120); m.selectPeak("ojos-del-salado")
                m.look = SceneLook(timeOfDay: .night, season: .winter)
            }),
            ("01j-expedition-aoraki-morning", { m in
                m.selectDuration(60); m.selectPeak("aoraki")
                m.look = SceneLook(timeOfDay: .morning, season: .spring)
            }),
            ("01k-expedition-grouse-evening", { m in
                m.selectDuration(15); m.selectPeak("grouse-mountain")
                m.look = SceneLook(timeOfDay: .evening, season: .autumn)
            }),
            ("01l-expedition-kosciuszko-real", { m in
                m.selectDuration(25); m.selectPeak("kosciuszko")
            }),
            // Each remaining printed word's strip open, under its word (set-off is 01c, peak 01d).
            ("01m-expedition-length-open", { m in
                m.selectDuration(120); m.selectPeak("ojos-del-salado")
                m.snapshotExpeditionMenu = "length"
            }),
            ("01n-expedition-season-open", { m in
                m.selectDuration(25); m.selectPeak("kosciuszko")
                m.look = SceneLook(timeOfDay: .afternoon, season: .winter)
                m.snapshotExpeditionMenu = "season"
            }),
            ("01o-expedition-time-open-long", { m in
                m.selectDuration(90); m.selectPeak("carstensz")
                m.look = SceneLook(timeOfDay: .afternoon, season: nil)
                m.snapshotExpeditionMenu = "time"
            }),
        ]
    }
}
#endif
