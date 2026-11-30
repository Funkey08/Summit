import Foundation

/// Text formatting shared by every screen (port of core.js).
public enum SummitFormat {
    /// Time left as "mm:ss" under an hour, "h:mm:ss" above (seconds rounded up).
    public static func remaining(_ ms: Double) -> String {
        let total = Swift.max(0, (ms / 1000).rounded(.up))
        let h = (total / 3600).rounded(.down)
        let m = (total.truncatingRemainder(dividingBy: 3600) / 60).rounded(.down)
        let s = total.truncatingRemainder(dividingBy: 60)
        return h > 0 ? JS.string(h) + ":" + pad(m) + ":" + pad(s) : pad(m) + ":" + pad(s)
    }

    /// Badge text: whole minutes left, rounded up ("1" in the final minute,
    /// hours as "2h" from 100 minutes, "" when done).
    public static func badge(_ ms: Double) -> String {
        if ms <= 0 { return "" }
        let minutes = (ms / 60000).rounded(.up)
        return minutes >= 100 ? JS.string((minutes / 60).rounded(.down)) + "h" : JS.string(minutes)
    }

    /// An in-game hour as a 24-hour clock: 28.75 -> "04:45".
    public static func clock(_ hour: Double) -> String {
        let wrapped = (hour.truncatingRemainder(dividingBy: 24) + 24).truncatingRemainder(dividingBy: 24)
        var mins = JS.round(wrapped * 60)
        if mins >= 1440 { mins -= 1440 }
        return pad((mins / 60).rounded(.down)) + ":" + pad(mins.truncatingRemainder(dividingBy: 60))
    }

    /// Metres rounded with en-US grouping: 8848.86 -> "8,849".
    public static func elevation(_ metres: Double) -> String {
        let r = JS.round(metres)
        guard r.isFinite else { return r.isNaN ? "NaN" : (r < 0 ? "-∞" : "∞") }
        let digits = JS.string(Swift.abs(r))
        var out = ""
        for (i, ch) in digits.enumerated() {
            if i > 0, (digits.count - i) % 3 == 0 { out.append(",") }
            out.append(ch)
        }
        return (r.sign == .minus ? "-" : "") + out
    }

    /// "45 min", "1 h", "2 h 15 min".
    public static func minutes(_ min: Int) -> String {
        if min < 60 { return "\(min) min" }
        let h = min / 60
        let r = min % 60
        return r != 0 ? "\(h) h \(r) min" : "\(h) h"
    }

    private static func pad(_ n: Double) -> String {
        let s = JS.string(n)
        return s.count < 2 ? String(repeating: "0", count: 2 - s.count) + s : s
    }
}

/// Focus-session lengths and picking peaks by time (port of core.js).
public enum Durations {
    /// The six focus-session categories, in minutes. Every shipped peak belongs to exactly one.
    public static let all: [Int] = [15, 25, 45, 60, 90, 120]

    /// The category nearest to any number of minutes (the shorter one on a tie).
    public static func category(for minutes: Double) -> Int {
        var best = all[0]
        for d in all where Swift.abs(Double(d) - minutes) < Swift.abs(Double(best) - minutes) { best = d }
        return best
    }

    /// The peaks of one category, shortest climb first (by height gained, then height).
    public static func peaks<P: PeakSummary>(_ list: [P], for minutes: Int) -> [P] {
        JS.stableSorted(list.filter { $0.minutes == minutes }) { a, b in
            let gain = (a.elevation - startOf(a)) - (b.elevation - startOf(b))
            return gain != 0 && !gain.isNaN ? gain : a.elevation - b.elevation
        }
    }

    /// All peaks, closest session length to `minutes` first (ties: shorter first, then list order).
    public static func ranked<P: PeakSummary>(_ list: [P], by minutes: Double) -> [P] {
        JS.stableSorted(list) { a, b in
            let da = Swift.abs(Double(a.minutes) - minutes)
            let db = Swift.abs(Double(b.minutes) - minutes)
            let d = da - db
            return d != 0 && !d.isNaN ? d : Double(a.minutes - b.minutes)
        }
    }

    private static func startOf<P: PeakSummary>(_ p: P) -> Double {
        guard let s = p.startElevationOrNil, !s.isNaN else { return 0 }
        return s
    }
}
