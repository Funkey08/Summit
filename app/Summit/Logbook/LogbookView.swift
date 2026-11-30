import SummitCore
import SwiftUI

/// The summit logbook: a notebook spread on the desk. Stamps and totals on the
/// left; handwritten entries on ruled paper on the right (the only place the
/// handwriting face appears).
struct LogbookView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var appeared = false

    var body: some View {
        let entries = model.logbook
        let stats = Logbook.stats(entries)
        HStack(spacing: 0) {
            leftPage(entries: entries, stats: stats)
            Rectangle().fill(Palette.ink.opacity(0.12)).frame(width: 1)
            rightPage(entries: entries)
        }
        .background(
            RoundedRectangle(cornerRadius: 14, style: .continuous).fill(Palette.paper)
                .background(RoundedRectangle(cornerRadius: 14, style: .continuous).fill(Palette.kraftDeep).offset(y: 7))
        )
        .clipShape(RoundedRectangle(cornerRadius: 14, style: .continuous))
        .padding(.top, TopBar.height + 8)
        .padding(.horizontal, 40)
        .padding(.bottom, 30)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Palette.kraft)
        .onAppear {
            withAnimation(Motion.respecting(reduceMotion, (Animation.spring(response: 0.5, dampingFraction: 0.75)).delay(0.05))) { appeared = true }
        }
    }

    private func leftPage(entries: [LogEntry], stats: LogbookStats) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            Text("Summit logbook").font(Typo.body(24, .semibold)).foregroundStyle(Palette.ink)
            Text("Every climb you finish is stamped here.").font(Typo.body(13)).foregroundStyle(Palette.muted).padding(.top, 2)
            HStack(spacing: 30) {
                StatCell(value: "\(stats.peaks)", caption: stats.peaks == 1 ? "Summit" : "Summits", valueFont: Typo.display(34))
                StatCell(value: SummitFormat.elevation(stats.metres) + " m", caption: "Climbed", valueFont: Typo.display(34))
                StatCell(value: hours(stats.minutes), caption: "Focused", valueFont: Typo.display(34))
            }
            .padding(.top, 20)
            Text("Stamps").kickerStyle(size: 10.5).padding(.top, 26)
            let stamps = Array(entries.filter { $0.status == .summited }.prefix(9))
            if stamps.isEmpty {
                Text("Your first summit stamp lands here.")
                    .font(Typo.body(13))
                    .foregroundStyle(Palette.muted)
                    .padding(.top, 10)
            } else {
                LazyVGrid(columns: Array(repeating: GridItem(.fixed(150), spacing: 18), count: 3), alignment: .leading, spacing: 14) {
                    ForEach(Array(stamps.enumerated()), id: \.element.id) { i, e in
                        SummitStamp(name: e.name, elevation: e.elevation, date: Date(timeIntervalSince1970: e.endedAt / 1000),
                                    size: 132, angle: [-8, 5, -3, 7, -6, 2, -9, 4, -2][i % 9])
                            .scaleEffect(appeared ? 1 : 1.4)
                            .opacity(appeared ? 1 : 0)
                            .animation(Motion.respecting(reduceMotion, (Animation.spring(response: 0.32, dampingFraction: 0.6)).delay(Double(i) * 0.05)),
                                       value: appeared)
                    }
                }
                .padding(.top, 12)
            }
            Spacer(minLength: 0)
        }
        .padding(34)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    private func rightPage(entries: [LogEntry]) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text("Date").frame(width: 92, alignment: .leading)
                Text("Climb").frame(maxWidth: .infinity, alignment: .leading)
                Text("Reached").frame(width: 92, alignment: .trailing)
            }
            .kickerStyle(size: 10)
            .padding(.horizontal, 30)
            .padding(.top, 34)
            .padding(.bottom, 8)
            Rectangle().fill(Palette.accent.opacity(0.55)).frame(height: 1.2)
            if entries.isEmpty {
                Text("No climbs yet. Plan one and tear the permit.")
                    .font(Typo.hand(24))
                    .foregroundStyle(Palette.pen.opacity(0.7))
                    .padding(30)
                Spacer()
            } else {
                ScrollView {
                    LazyVStack(spacing: 0) {
                        ForEach(Array(entries.enumerated()), id: \.element.id) { i, e in
                            LogRow(entry: e, look: model.look(of: e))
                                .offset(y: appeared ? 0 : 10)
                                .opacity(appeared ? 1 : 0)
                                .animation(Motion.respecting(reduceMotion, (Motion.standard).delay(Double(min(i, 10)) * 0.03)), value: appeared)
                        }
                    }
                }
                .scrollIndicators(.never)
            }
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topLeading)
    }

    private func hours(_ minutes: Int) -> String {
        minutes < 60 ? "\(minutes) min" : String(format: "%.1f h", Double(minutes) / 60)
    }
}

/// One handwritten logbook line on a ruled row.
struct LogRow: View {
    var entry: LogEntry
    /// The set-off time and season the climb was made in (shown when not the real ones).
    var look: SceneLook = .real

    var body: some View {
        let date = Date(timeIntervalSince1970: entry.startedAt / 1000)
        HStack(alignment: .top, spacing: 0) {
            Text(date.formatted(.dateTime.day().month(.abbreviated)))
                .font(Typo.hand(22))
                .foregroundStyle(Palette.pen)
                .frame(width: 92, alignment: .leading)
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 8) {
                    Text(entry.name).font(Typo.hand(26, .bold)).foregroundStyle(Palette.pen).lineLimit(1)
                    if entry.status == .turnedBack {
                        Text("turned back").font(Typo.hand(19)).foregroundStyle(Palette.accentDeep)
                    }
                    if let note = look.note {
                        Text(note).font(Typo.hand(19)).foregroundStyle(Palette.pen.opacity(0.6)).lineLimit(1)
                    }
                }
                Text([entry.task, entry.trail.map { "\($0), \(SummitFormat.minutes(entry.minutes))" }].compactMap { $0 }.joined(separator: " · "))
                    .font(Typo.hand(19))
                    .foregroundStyle(Palette.pen.opacity(0.78))
                    .lineLimit(1)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            VStack(alignment: .trailing, spacing: 0) {
                Text(SummitFormat.elevation(entry.reachedElevation ?? entry.elevation) + " m")
                    .font(Typo.hand(22, .bold))
                    .foregroundStyle(Palette.pen)
                if let t = entry.gameTime {
                    Text("at \(t)").font(Typo.hand(18)).foregroundStyle(Palette.pen.opacity(0.7))
                }
            }
            .frame(width: 92, alignment: .trailing)
        }
        .padding(.horizontal, 30)
        .padding(.vertical, 9)
        .overlay(alignment: .bottom) { Rectangle().fill(Palette.rule).frame(height: 1) }
    }
}
