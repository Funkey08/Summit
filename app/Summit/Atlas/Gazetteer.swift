import SummitCore
import SwiftUI

/// The Atlas gazetteer: a printed index of every peak beside the map, like the
/// back pages of an old atlas. Peaks are grouped by continent under small printed
/// headings; each row carries a small poster of the peak, its name in the poster
/// face, a flag and country, the height and the climb length. Rows of the chosen
/// time print in ink, the others in pencil. Hovering a row marks the peak on the
/// map; clicking it selects the peak (no zoom) and opens a small paper slip with
/// the climb's settings under the row. Selecting a map marker scrolls to its row.
struct Gazetteer: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Binding var hovered: String?
    var select: (String) -> Void

    static let order = ["Europe", "Asia", "Africa", "North America", "South America", "Oceania", "Antarctica"]

    private var groups: [(String, [CatalogEntry])] {
        let by = Dictionary(grouping: model.entries, by: \.region)
        let keys = by.keys.sorted { a, b in
            let ia = Self.order.firstIndex(of: a) ?? 99, ib = Self.order.firstIndex(of: b) ?? 99
            return ia == ib ? a < b : ia < ib
        }
        return keys.map { k in (k, by[k]!.sorted { $0.elevation > $1.elevation }) }
    }

    var body: some View {
        let active = model.atlasFocus ?? model.plan.peakID
        VStack(alignment: .leading, spacing: 0) {
            VStack(alignment: .leading, spacing: 3) {
                Text("Gazetteer").kickerStyle(Palette.mutedOnSand, size: 10.5)
                Text("Index of peaks")
                    .font(Typo.poster(24))
                    .tracking(Typo.posterTracking(24))
                    .foregroundStyle(Palette.ink)
                    .lineLimit(1)
            }
            .padding(.horizontal, 18)
            .padding(.top, 16)
            .padding(.bottom, 10)
            Rectangle().fill(Palette.ink2).frame(height: 1.5).padding(.horizontal, 18)
            ScrollViewReader { proxy in
                ScrollView(.vertical) {
                    LazyVStack(alignment: .leading, spacing: 0, pinnedViews: [.sectionHeaders]) {
                        ForEach(groups, id: \.0) { region, peaks in
                            Section {
                                ForEach(peaks) { e in
                                    GazetteerRow(entry: e, active: e.id == active, hovered: $hovered, select: select)
                                        .id(e.id)
                                }
                            } header: {
                                heading(region, count: peaks.count)
                            }
                        }
                    }
                    .padding(.bottom, 14)
                }
                .scrollIndicators(.never)
                .onChange(of: active) { _, id in
                    withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { proxy.scrollTo(id, anchor: .center) }
                }
                .onAppear { proxy.scrollTo(active, anchor: .center) }
            }
        }
        .background(Palette.paper)
        .overlay(Rectangle().strokeBorder(Palette.rule, lineWidth: 1))
        // A printed sheet laid on the map table: offset paper shadow, no blur.
        .background(Rectangle().fill(Palette.ink2.opacity(0.10)).offset(x: 4, y: 4))
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Gazetteer, index of peaks")
    }

    private func heading(_ region: String, count: Int) -> some View {
        HStack(alignment: .firstTextBaseline) {
            Text(region).kickerStyle(Palette.mutedOnSand, size: 10)
            Spacer(minLength: 8)
            Text("\(count)").font(Typo.body(10, .medium)).monospacedDigit().foregroundStyle(Palette.mutedOnSand)
        }
        .padding(.horizontal, 18)
        .padding(.top, 12)
        .padding(.bottom, 5)
        .background(Palette.paper)
        .overlay(alignment: .bottom) { Rectangle().fill(Palette.rule).frame(height: 1).padding(.horizontal, 18) }
        .accessibilityAddTraits(.isHeader)
    }
}

/// One printed index row, with its paper slip when open.
private struct GazetteerRow: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var entry: CatalogEntry
    var active: Bool
    @Binding var hovered: String?
    var select: (String) -> Void

    static let thumb = CGSize(width: 58, height: 38)
    static let render = CGSize(width: 236, height: 155)

    var body: some View {
        let fits = entry.minutes == model.plan.minutes
        let open = model.atlasSlip == entry.id
        let ink = fits ? Palette.ink : Palette.muted
        VStack(alignment: .leading, spacing: 0) {
            Button { select(entry.id) } label: {
                HStack(alignment: .center, spacing: 11) {
                    thumbnail(fits: fits)
                    VStack(alignment: .leading, spacing: 2) {
                        Text(entry.name)
                            .font(Typo.poster(16))
                            .tracking(Typo.posterTracking(16))
                            .foregroundStyle(ink)
                            .lineLimit(1)
                            .minimumScaleFactor(0.8)
                        HStack(spacing: 5) {
                            FlagView(code: entry.countryCode, height: 8.5)
                                .opacity(fits ? 1 : 0.8)
                            Text(entry.country)
                                .font(Typo.body(11))
                                .foregroundStyle(fits ? Palette.ink2 : Palette.muted)
                                .lineLimit(1)
                        }
                    }
                    Spacer(minLength: 4)
                    VStack(alignment: .trailing, spacing: 2) {
                        Text(SummitFormat.elevation(entry.elevation) + " m")
                            .font(Typo.body(11.5, fits ? .semibold : .regular))
                            .foregroundStyle(ink)
                        Text("\(entry.minutes) min")
                            .font(Typo.body(11, fits ? .medium : .regular))
                            .foregroundStyle(fits ? Palette.ink2 : Palette.muted)
                    }
                    .monospacedDigit()
                }
                .padding(.vertical, 6)
                .padding(.leading, 18)
                .padding(.trailing, 18)
                .background(alignment: .leading) {
                    ZStack(alignment: .leading) {
                        Rectangle().fill(Palette.sand.opacity(hovered == entry.id || active ? 0.9 : 0))
                        Rectangle().fill(Palette.accent).frame(width: 3).opacity(active ? 1 : 0)
                    }
                }
                .contentShape(Rectangle())
            }
            .buttonStyle(.plain)
            .onHover { h in
                if h { hovered = entry.id } else if hovered == entry.id { hovered = nil }
            }
            .accessibilityLabel("\(entry.name), \(entry.country), \(SummitFormat.elevation(entry.elevation)) metres, \(entry.minutes) minute climb")
            .accessibilityAddTraits(active ? .isSelected : [])

            if open, let m = model.mountain(entry.id) {
                GazetteerSlip(mountain: m)
                    .padding(.leading, 18)
                    .padding(.trailing, 22)
                    .padding(.top, 2)
                    .padding(.bottom, 12)
                    .transition(.opacity.combined(with: .offset(y: -4)))
            }
        }
        .animation(Motion.respecting(reduceMotion, Motion.standard), value: open)
    }

    @ViewBuilder private func thumbnail(fits: Bool) -> some View {
        Group {
            if let m = model.mountain(entry.id) {
                ScaledScene(renderSize: Self.render, scene: SceneHost(mountain: m, progress: 0, look: .real))
            } else {
                Rectangle().fill(Palette.land)
            }
        }
        .frame(width: Self.thumb.width, height: Self.thumb.height)
        .clipShape(Rectangle())
        .overlay(Rectangle().strokeBorder(Palette.ink2.opacity(0.18), lineWidth: 1))
        .opacity(fits ? 1 : 0.62)
        .saturation(fits ? 1 : 0.55)
        .accessibilityHidden(true)
    }
}

/// The climb's settings as a small paper slip: the scene card (opens the poster),
/// set-off time, season, and the step to begin (or to choose the peak's length).
private struct GazetteerSlip: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @Environment(\.posterNamespace) private var posterNS
    var mountain: Mountain

    var body: some View {
        @Bindable var model = model
        let m = mountain
        let f = PeakFacts(mountain: m, look: model.look)
        let fits = m.minutes == model.plan.minutes
        VStack(alignment: .leading, spacing: 10) {
            HStack(alignment: .top, spacing: 12) {
                if model.poster != m.id {
                    Button {
                        withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.42))) { model.poster = m.id }
                    } label: {
                        ScaledScene(renderSize: GazetteerRow.render, scene: SceneHost(mountain: m, progress: 0, look: fits ? model.look : .real))
                            .frame(width: 112, height: 74)
                            .clipShape(Rectangle())
                            .overlay(alignment: .bottomTrailing) {
                                Image(systemName: "arrow.up.left.and.arrow.down.right")
                                    .font(.system(size: 9, weight: .bold))
                                    .foregroundStyle(.white)
                                    .frame(width: 18, height: 18)
                                    .background(Rectangle().fill(Palette.glass))
                                    .padding(4)
                            }
                    }
                    .buttonStyle(PressableStyle())
                    .help("Open the poster")
                    .accessibilityLabel("Open the poster of \(m.name)")
                    .posterMatch(m.id, in: posterNS)
                } else {
                    Color.clear.frame(width: 112, height: 74)
                }
                VStack(alignment: .leading, spacing: 3) {
                    Text(m.trail.name)
                        .font(Typo.body(11.5, .semibold))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(2)
                        .fixedSize(horizontal: false, vertical: true)
                    Text("Set off \(f.setOff)")
                        .font(Typo.body(11))
                        .monospacedDigit()
                        .foregroundStyle(Palette.muted)
                    Text("Top \(f.topMarked)")
                        .font(Typo.body(11))
                        .monospacedDigit()
                        .foregroundStyle(Palette.muted)
                    Text("Climb \(f.gain)")
                        .font(Typo.body(11))
                        .monospacedDigit()
                        .foregroundStyle(Palette.muted)
                }
                Spacer(minLength: 0)
                Button {
                    withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.atlasSlip = nil }
                } label: {
                    Image(systemName: "xmark")
                        .font(.system(size: 9.5, weight: .bold))
                        .foregroundStyle(Palette.muted)
                        .frame(width: 18, height: 18)
                        .contentShape(Rectangle())
                }
                .buttonStyle(.plain)
                .keyboardShortcut(model.poster == nil ? .cancelAction : nil)
                .help("Fold the slip (Esc)")
                .accessibilityLabel("Fold the climb slip")
            }
            Rectangle().fill(Palette.rule).frame(height: 1)
            if fits {
                settingRow("Set off") {
                    LookControls(mountain: m, look: $model.look, only: .setOff, printed: true)
                }
                if SeasonRule.applies(to: m) {
                    settingRow("Season") {
                        LookControls(mountain: m, look: $model.look, only: .season, printed: true)
                    }
                }
                TextField("", text: $model.task, prompt: Text("Today I'm working on…").foregroundStyle(Palette.muted))
                    .textFieldStyle(.plain)
                    .font(Typo.body(12.5, .medium))
                    .foregroundStyle(Palette.ink)
                    .padding(.vertical, 5)
                    .overlay(alignment: .bottom) { Rectangle().fill(Palette.ink2.opacity(0.55)).frame(height: 1) }
                    .accessibilityLabel("Task")
                HStack {
                    Text("\(m.minutes) min · \(f.summit)")
                        .font(Typo.body(11.5))
                        .monospacedDigit()
                        .foregroundStyle(Palette.muted)
                    Spacer()
                    Button("Begin the climb") {
                        model.selectPeak(m.id)
                        model.openPermitForPlan()
                    }
                    .buttonStyle(FilledButtonStyle(fill: Palette.ink2, height: 32, font: Typo.body(12.5, .semibold)))
                    .frame(width: 132)
                }
            } else {
                Text("A \(m.minutes)-minute climb. Your time is \(model.plan.minutes) min.")
                    .font(Typo.body(11.5))
                    .foregroundStyle(Palette.muted)
                Button("Choose \(m.minutes) min to climb it") {
                    withAnimation(Motion.respecting(reduceMotion, Motion.standard)) {
                        model.selectDuration(m.minutes)
                        model.selectPeak(m.id)
                        model.atlasFocus = nil
                    }
                }
                .buttonStyle(OutlineButtonStyle(height: 32))
            }
        }
        .padding(12)
        .background(Color(hex: 0xFFFCF5))
        .overlay(Rectangle().strokeBorder(Palette.ink2.opacity(0.22), lineWidth: 1))
        .background(Rectangle().fill(Palette.ink2.opacity(0.14)).offset(x: 3, y: 3))
        .accessibilityElement(children: .contain)
        .accessibilityLabel("Climb settings for \(m.name)")
    }

    private func settingRow<C: View>(_ label: String, @ViewBuilder _ content: () -> C) -> some View {
        VStack(alignment: .leading, spacing: 4) {
            Text(label).kickerStyle(Palette.muted, size: 9.5)
            content()
        }
        .frame(maxWidth: .infinity, alignment: .leading)
    }
}
