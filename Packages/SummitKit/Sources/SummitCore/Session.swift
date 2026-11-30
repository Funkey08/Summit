import Foundation

/// The mountain as stored on a session and its log entry: a light copy of the
/// peak (`snapshotOf` in extension/lib/app-state.js), same JSON shape.
public struct MountainSnapshot: Codable, Sendable, Hashable {
    public var id: String
    public var name: String
    public var localName: String?
    public var country: String?
    public var region: String?
    /// Summit height, metres.
    public var elevation: Double
    /// Trailhead height, metres.
    public var startElevation: Double?
    /// Trail name.
    public var trail: String?
    public var minutes: Int?
    public var clockStart: Double?
    public var clockEnd: Double?
    public var custom: Bool
    /// Builder parameters, for custom mountains.
    public var params: CustomMountainParams?

    public init(id: String, name: String, localName: String? = nil, country: String? = nil, region: String? = nil,
                elevation: Double, startElevation: Double? = nil, trail: String? = nil, minutes: Int? = nil,
                clockStart: Double? = nil, clockEnd: Double? = nil, custom: Bool = false, params: CustomMountainParams? = nil) {
        self.id = id; self.name = name; self.localName = localName; self.country = country; self.region = region
        self.elevation = elevation; self.startElevation = startElevation; self.trail = trail; self.minutes = minutes
        self.clockStart = clockStart; self.clockEnd = clockEnd; self.custom = custom; self.params = params
    }

    /// The snapshot of a full mountain, as `snapshotOf` builds it.
    public init(_ m: Mountain) {
        self.init(id: m.id, name: m.name, localName: m.localName, country: m.country, region: m.region,
                  elevation: m.elevation, startElevation: m.startElevation ?? m.trail.points.first?.elevation,
                  trail: m.trail.name, minutes: m.minutes, clockStart: m.trail.clock.first?.hour,
                  clockEnd: m.trail.clock.last?.hour, custom: m.custom, params: m.custom ? m.params : nil)
    }
}

/// A focus session: one climb. Same JSON shape as the extension's stored
/// `session`; times are milliseconds since 1970 (JavaScript `Date.now()`).
public struct Session: Codable, Sendable, Hashable, Identifiable {
    public var id: String
    public var mountain: MountainSnapshot
    /// What the climb is for, cleaned by ``cleanTask(_:)``; nil when empty.
    public var task: String?
    public var minutes: Int
    public var startedAt: Double
    public var endsAt: Double

    public init(id: String, mountain: MountainSnapshot, task: String?, minutes: Int, startedAt: Double, endsAt: Double) {
        self.id = id; self.mountain = mountain; self.task = task; self.minutes = minutes
        self.startedAt = startedAt; self.endsAt = endsAt
    }

    /// Starts a session as background.js does: minutes are rounded and must be
    /// 1...600, the task is cleaned, and the id is the ISO start time plus the
    /// mountain id. Nil for a bad request.
    public static func start(mountain: MountainSnapshot, minutes: Double, task: String?, now: Double) -> Session? {
        let m = JS.round(minutes)
        guard !mountain.id.isEmpty, m >= 1, m <= 600 else { return nil }
        let cleaned = cleanTask(task)
        return Session(id: isoString(now) + "-" + mountain.id, mountain: mountain, task: cleaned.isEmpty ? nil : cleaned,
                       minutes: Int(m), startedAt: now, endsAt: now + m * 60000)
    }

    /// Climb progress 0...1 at `now` (1 for an empty or negative span).
    public func progress(at now: Double) -> Double {
        let span = endsAt - startedAt
        if span <= 0 { return 1 }
        return JS.clamp((now - startedAt) / span, 0, 1)
    }

    /// Milliseconds left at `now`, never negative.
    public func remainingMs(at now: Double) -> Double { Swift.max(0, endsAt - now) }

    /// True once `now` reaches the end.
    public func isDue(at now: Double) -> Bool { now >= endsAt }

    /// A short, single-line task: whitespace runs collapse to one space, the ends
    /// are trimmed, and the result is capped at 140 UTF-16 units ("" when absent).
    public static func cleanTask(_ task: String?) -> String {
        guard let task else { return "" }
        var view = String.UnicodeScalarView()
        var inSpace = false
        for u in task.unicodeScalars {
            if JS.isWhitespace(u) {
                if !inSpace { view.append(" ") }
                inSpace = true
            } else {
                view.append(u)
                inSpace = false
            }
        }
        return JS.prefixUTF16(JS.trim(String(view)), 140)
    }

    /// `new Date(ms).toISOString()`.
    static func isoString(_ ms: Double) -> String {
        let f = ISO8601DateFormatter()
        f.formatOptions = [.withInternetDateTime, .withFractionalSeconds]
        f.timeZone = TimeZone(identifier: "UTC")
        return f.string(from: Date(timeIntervalSince1970: ms / 1000))
    }
}

/// How a climb ended.
public enum ClimbStatus: String, Codable, Sendable, Hashable {
    case summited
    case turnedBack = "turned-back"
}

/// A logbook entry for a finished or abandoned climb (same JSON shape as `makeLogEntry`).
public struct LogEntry: Codable, Sendable, Hashable, Identifiable {
    public var id: String
    public var mountainId: String
    public var name: String
    public var localName: String?
    public var country: String?
    public var region: String?
    public var elevation: Double
    /// Trail name.
    public var trail: String?
    public var startElevation: Double?
    public var minutes: Int
    public var startedAt: Double
    public var endedAt: Double
    public var status: ClimbStatus
    /// Height reached, metres (nil only when neither a height nor the trailhead was known).
    public var reachedElevation: Double?
    /// In-game time at the end, "HH:MM".
    public var gameTime: String?
    public var custom: Bool
    public var task: String?

    public init(id: String, mountainId: String, name: String, localName: String? = nil, country: String? = nil,
                region: String? = nil, elevation: Double, trail: String? = nil, startElevation: Double? = nil,
                minutes: Int, startedAt: Double, endedAt: Double, status: ClimbStatus, reachedElevation: Double?,
                gameTime: String? = nil, custom: Bool = false, task: String? = nil) {
        self.id = id; self.mountainId = mountainId; self.name = name; self.localName = localName
        self.country = country; self.region = region; self.elevation = elevation; self.trail = trail
        self.startElevation = startElevation; self.minutes = minutes; self.startedAt = startedAt
        self.endedAt = endedAt; self.status = status; self.reachedElevation = reachedElevation
        self.gameTime = gameTime; self.custom = custom; self.task = task
    }
}

/// Totals for the logbook header.
public struct LogbookStats: Codable, Sendable, Hashable {
    /// Summits reached.
    public var peaks: Int
    /// Metres climbed.
    public var metres: Double
    /// Minutes spent climbing.
    public var minutes: Int
}

/// Logbook rules (port of core.js).
public enum Logbook {
    /// The entry for a session that ended at `now` (`makeLogEntry`). A turned-back
    /// climb records `reachedElevation` rounded (default: the trailhead); a summit
    /// records the summit and, without `gameTime`, the clock at the summit.
    public static func makeEntry(session: Session, now: Double, status: ClimbStatus,
                                 reachedElevation: Double? = nil, gameTime: String? = nil) -> LogEntry {
        let m = session.mountain
        let summited = status == .summited
        let reached: Double?
        if summited { reached = m.elevation } else { reached = (reachedElevation ?? m.startElevation).map(JS.round) }
        var time: String? = (gameTime?.isEmpty ?? true) ? nil : gameTime
        if time == nil, summited, let end = m.clockEnd { time = SummitFormat.clock(end) }
        return LogEntry(
            id: session.id, mountainId: m.id, name: m.name,
            localName: (m.localName?.isEmpty ?? true) ? nil : m.localName,
            country: m.country, region: m.region, elevation: m.elevation, trail: m.trail,
            startElevation: m.startElevation, minutes: session.minutes, startedAt: session.startedAt, endedAt: now,
            status: summited ? .summited : .turnedBack, reachedElevation: reached, gameTime: time,
            custom: m.custom, task: (session.task?.isEmpty ?? true) ? nil : session.task
        )
    }

    /// Summits, metres gained and minutes climbed over `entries` (`logbookStats`).
    public static func stats(_ entries: [LogEntry]) -> LogbookStats {
        var peaks = 0
        var metres = 0.0
        var minutes = 0
        for e in entries {
            if e.status == .summited { peaks += 1 }
            metres += Swift.max(0, nonzero(e.reachedElevation) - nonzero(e.startElevation))
            minutes += Int(Swift.max(0, JS.round((e.endedAt - e.startedAt) / 60000)))
        }
        return LogbookStats(peaks: peaks, metres: metres, minutes: minutes)
    }

    /// `x || 0`.
    private static func nonzero(_ x: Double?) -> Double {
        guard let x, !x.isNaN else { return 0 }
        return x
    }
}
