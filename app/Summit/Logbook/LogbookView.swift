import SummitCore
import SwiftUI

/// The summit logbook: a notebook spread on the desk. Stamps and totals on the
/// left; handwritten entries on ruled paper on the right (the only place the
/// handwriting face appears).
struct LogbookView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var appeared = false
    /// Edit mode on the entries page: each line gets a remove button.
    @State private var editing = false
    /// The entry waiting for "Remove" in the confirmation dialog.
    @State private var pendingRemoval: LogEntry?

    /// The left page's text inset inside the paper.
    static let pageInset: CGFloat = 34
    /// Three stamp columns (132 pt stamps in 140 pt cells), two 16 pt gaps and the page insets.
    static let stampCell: CGFloat = 140
    static let stampGap: CGFloat = 16
    static let leftPageWidth: CGFloat = 3 * stampCell + 2 * stampGap + 2 * pageInset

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
        // The left page's text (34 pt inside the paper) starts on the SUMMIT logo's left edge.
        .padding(.horizontal, TopBar.leading - Self.pageInset)
        .padding(.bottom, 30)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Palette.kraft)
        .onAppear {
            withAnimation(Motion.respecting(reduceMotion, (Animation.spring(response: 0.5, dampingFraction: 0.75)).delay(0.05))) { appeared = true }
        }
        .onChange(of: entries.isEmpty) { _, empty in if empty { editing = false } }
        .confirmationDialog(removalTitle, isPresented: Binding(get: { pendingRemoval != nil }, set: { if !$0 { pendingRemoval = nil } }),
                            titleVisibility: .visible, presenting: pendingRemoval) { e in
            Button("Remove", role: .destructive) {
                withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.removeLogEntry(id: e.id) }
                pendingRemoval = nil
            }
            Button("Cancel", role: .cancel) { pendingRemoval = nil }
        } message: { e in
            Text(e.status == .summited
                 ? "Its stamp and its height and time in your totals go with it. This can't be undone."
                 : "Its height and time in your totals go with it. This can't be undone.")
        }
    }

    private var isEditing: Bool { editing || model.snapshotLogbookEditing }

    private var removalTitle: String {
        guard let e = pendingRemoval else { return "" }
        let date = Date(timeIntervalSince1970: e.startedAt / 1000).formatted(.dateTime.day().month(.wide))
        return "Remove \(e.name), \(date), from your logbook?"
    }

    /// Right-click on a stamp or a line.
    @ViewBuilder private func removeMenu(_ e: LogEntry) -> some View {
        Button(role: .destructive) { pendingRemoval = e } label: {
            Label("Remove from Logbook…", systemImage: "trash")
        }
    }

    private func leftPage(entries: [LogEntry], stats: LogbookStats) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            Text("Summit logbook")
                .font(FontPairing.current == .classic ? Typo.body(24, .semibold) : Typo.poster(30))
                .tracking(FontPairing.current == .classic ? 0 : Typo.posterTracking(30))
                .foregroundStyle(Palette.ink)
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
                LazyVGrid(columns: Array(repeating: GridItem(.fixed(Self.stampCell), spacing: Self.stampGap), count: 3), alignment: .leading, spacing: 14) {
                    ForEach(Array(stamps.enumerated()), id: \.element.id) { i, e in
                        SummitStamp(name: e.name, elevation: e.elevation, date: Date(timeIntervalSince1970: e.endedAt / 1000),
                                    size: 132, angle: [-8, 5, -3, 7, -6, 2, -9, 4, -2][i % 9])
                            .contentShape(Circle())
                            .contextMenu { removeMenu(e) }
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
        .padding(Self.pageInset)
        // The left page is as wide as its three stamp columns (it took half the spread before, which left
        // a blank strip beside the stamps at 1280 and cut task lines short on the right page).
        .frame(width: Self.leftPageWidth)
        .frame(maxHeight: .infinity, alignment: .topLeading)
    }

    private func rightPage(entries: [LogEntry]) -> some View {
        VStack(alignment: .leading, spacing: 0) {
            // Spacing 0, like LogRow: the default 8 pt put the Climb kicker 8 pt right of the names.
            HStack(spacing: 0) {
                Text("Date").frame(width: 92, alignment: .leading)
                Text("Climb").frame(maxWidth: .infinity, alignment: .leading)
                Text("Reached").frame(width: 92, alignment: .trailing)
                if isEditing { Color.clear.frame(width: 34, height: 1) }
            }
            .kickerStyle(size: 10)
            .padding(.horizontal, LogbookView.pageInset)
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
                            LogRow(entry: e, look: model.look(of: e), onRemove: isEditing ? { pendingRemoval = e } : nil)
                                .contextMenu { removeMenu(e) }
                                .transition(.opacity.combined(with: .move(edge: .leading)))
                                .offset(y: appeared ? 0 : 10)
                                .opacity(appeared ? 1 : 0)
                                .animation(Motion.respecting(reduceMotion, (Motion.standard).delay(Double(min(i, 10)) * 0.03)), value: appeared)
                        }
                    }
                }
                .scrollIndicators(.never)
                // Lines running under the foot fade into the paper (a flat gradient, no blur).
                .overlay(alignment: .bottom) {
                    LinearGradient(colors: [Palette.paper.opacity(0), Palette.paper], startPoint: .top, endPoint: .bottom)
                        .frame(height: 22)
                        .allowsHitTesting(false)
                }
                // Edit sits at the page foot, under the last line, printed like the app's other small
                // buttons (it stood alone above the column headings before).
                HStack {
                    Spacer(minLength: 0)
                    Button(isEditing ? "Done" : "Edit entries") {
                        withAnimation(Motion.respecting(reduceMotion, Motion.quick)) { editing.toggle() }
                    }
                    .buttonStyle(OutlineButtonStyle(tint: isEditing ? Palette.accentInk : Palette.ink, height: 30))
                    .help(editing ? "Finish removing entries" : "Remove entries from the logbook")
                }
                .padding(.horizontal, LogbookView.pageInset)
                .padding(.top, 10)
                .padding(.bottom, 20)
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
    /// Shown in edit mode: a remove button at the end of the line.
    var onRemove: (() -> Void)? = nil

    var body: some View {
        let date = Date(timeIntervalSince1970: entry.startedAt / 1000)
        HStack(alignment: .top, spacing: 0) {
            Typo.handText(date.formatted(.dateTime.day().month(.abbreviated)), 22)
                .foregroundStyle(Palette.pen)
                .frame(width: 92, alignment: .leading)
            VStack(alignment: .leading, spacing: 0) {
                HStack(spacing: 8) {
                    // The slanted bold hands ink past the last glyph's advance and SwiftUI clips
                    // the ink at the line box ("Half Dom|e"): an invisible trailing period widens it.
                    (Typo.handText(entry.name, 26, .bold) + Text(".").font(Typo.hand(26, .bold)).foregroundColor(.clear))
                        .font(Typo.hand(26, .bold)).foregroundStyle(Palette.pen).lineLimit(1)
                        .accessibilityLabel(entry.name)
                        .modifier(HandBold())
                        // The peak's name keeps its room; a note beside it gives way first.
                        .layoutPriority(1)
                    if entry.status == .turnedBack {
                        Typo.handText("turned back", 19).foregroundStyle(Palette.accentInk).lineLimit(1)
                    }
                    if let note = look.note {
                        Typo.handText(note, 19).foregroundStyle(Palette.pen.opacity(0.8)).lineLimit(1)
                    }
                }
                .modifier(WritingLine())
                Typo.handText([entry.task, entry.trail.map { "\($0), \(SummitFormat.minutes(entry.minutes))" }].compactMap { $0 }.joined(separator: " · "), 19)
                    .foregroundStyle(Palette.pen.opacity(0.78))
                    .lineLimit(1)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
            VStack(alignment: .trailing, spacing: 0) {
                // Same clip as the names: the slanted hands ink past the last glyph ("4,478 |m",
                // "07:2|5"), so each right-aligned figure ends in an invisible period that holds its ink.
                let reached = SummitFormat.elevation(entry.reachedElevation ?? entry.elevation) + " m"
                (Typo.handText(reached, 22, .bold) + Text(".").font(Typo.hand(22, .bold)).foregroundColor(.clear))
                    .foregroundStyle(Palette.pen)
                    .accessibilityLabel(reached)
                    .modifier(HandBold(offset: FontPairing.current.handFigureBold.offset, up: FontPairing.current.handFigureBold.up))
                if let t = entry.gameTime {
                    (Typo.handText("at \(t)", 18) + Text(".").font(Typo.hand(18)).foregroundColor(.clear))
                        .foregroundStyle(Palette.pen.opacity(0.8))
                        .accessibilityLabel("at \(t)")
                }
            }
            .frame(width: 92, alignment: .trailing)
            if let onRemove {
                Button(action: onRemove) {
                    Image(systemName: "minus.circle.fill")
                        .font(.system(size: 17, weight: .semibold))
                        .symbolRenderingMode(.palette)
                        .foregroundStyle(.white, Palette.accentDeep)
                        .frame(width: 34, height: 28, alignment: .trailing)
                        .contentShape(Rectangle())
                }
                .buttonStyle(PressableStyle())
                .help("Remove this entry")
                .accessibilityLabel("Remove \(entry.name) from the logbook")
                .transition(.opacity.combined(with: .scale(scale: 0.6)))
            }
        }
        .padding(.horizontal, LogbookView.pageInset)
        .padding(.top, FontPairing.current.logRowInsets.top)
        .padding(.bottom, FontPairing.current.logRowInsets.bottom)
        .overlay(alignment: .bottom) { Rectangle().fill(Palette.rule).frame(height: 1) }
    }
}
