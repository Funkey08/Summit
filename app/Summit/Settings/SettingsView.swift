import SafariServices
import SummitCore
import SwiftUI

/// Settings: the planning menu, the summit, blocking, and Legal (credits behind a button).
struct SettingsView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    @State private var creditsShown = false
    var creditsInitiallyShown = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                Text("Settings").font(Typo.body(24, .semibold)).foregroundStyle(Palette.ink)
                menuSection
                LayoutSettingsSection()
                StartSettingsSection()
                typeSection
                lookSection
                summitSection
                safariSection
                HelperCard()
                legalSection
                Text("Summit \(Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String ?? "")")
                    .font(Typo.body(11.5))
                    .foregroundStyle(Palette.muted)
                    .frame(maxWidth: .infinity)
                    .padding(.top, 4)
            }
            .frame(width: 680)
            .padding(.top, TopBar.height + 10)
            .padding(.bottom, 30)
            .frame(maxWidth: .infinity)
        }
        .scrollIndicators(.never)
        .defaultScrollAnchor(creditsInitiallyShown ? .bottom : .top)
        .background(Palette.sand)
        .onAppear {
            creditsShown = creditsInitiallyShown
            model.refreshHelper?()
        }
    }

    private var menuSection: some View {
        RuleCard {
            Text("Plan your climbs on").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            HStack(spacing: 14) {
                ForEach(MenuStyle.allCases) { style in
                    MenuChoice(style: style, selected: model.menu == style, layout: model.expeditionLayout) {
                        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.menu = style }
                    }
                }
            }
            Text("Summit opens on this one. Both stay a click away in the top bar (Climb and Map).")
                .font(Typo.body(12))
                .foregroundStyle(Palette.muted)
        }
    }

    private var typeSection: some View {
        RuleCard {
            Text("Type").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            LazyVGrid(columns: [GridItem(.flexible(), spacing: 14), GridItem(.flexible(), spacing: 14)], spacing: 14) {
                ForEach(FontPairing.allCases) { pairing in
                    FontPairingChoice(pairing: pairing, selected: model.fontPairing == pairing) {
                        withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { model.fontPairing = pairing }
                    }
                }
            }
            Text("Peak names are set in the title face; the logbook is written in the hand.")
                .font(Typo.body(12))
                .foregroundStyle(Palette.muted)
        }
    }

    private var lookSection: some View {
        @Bindable var model = model
        return RuleCard {
            Text("Look").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            // Nine looks no longer fit one segmented control (it ran past the card): rows of choice chips
            // (plain stacks, not a lazy grid, so `--snapshot` draws them).
            let all = Array(SceneStyle.allCases)
            VStack(alignment: .leading, spacing: 8) {
                ForEach(Array(stride(from: 0, to: all.count, by: 5)), id: \.self) { r in
                    HStack(spacing: 8) {
                        ForEach(r..<(r + 5), id: \.self) { i in
                            if i < all.count { lookChip(all[i]) } else { Color.clear.frame(maxWidth: .infinity, maxHeight: 1) }
                        }
                    }
                }
            }
            Text("Each look draws the mountains it has art for; the others stay in Colour Block.")
                .font(Typo.body(12))
                .foregroundStyle(Palette.muted)
        }
    }

    private func lookChip(_ s: SceneStyle) -> some View {
        let on = model.settings.sceneStyle == s
        return Button { model.settings.sceneStyle = s } label: {
            Text(s.label)
                .font(Typo.body(13, on ? .semibold : .regular))
                .lineLimit(1)
                .frame(maxWidth: .infinity)
                .padding(.vertical, 7)
                .foregroundStyle(on ? Palette.ink : Palette.muted)
                .background(RoundedRectangle(cornerRadius: 8, style: .continuous)
                    .fill(on ? Palette.accent.opacity(0.12) : Color.clear))
                .overlay(RoundedRectangle(cornerRadius: 8, style: .continuous)
                    .stroke(on ? Palette.accent : Palette.rule, lineWidth: on ? 1.5 : 1))
                .contentShape(Rectangle())
        }
        .buttonStyle(.plain)
        .accessibilityAddTraits(on ? .isSelected : [])
    }

    private var summitSection: some View {
        @Bindable var model = model
        return RuleCard {
            Text("At the summit").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            settingRow("Bring Summit forward to celebrate", isOn: $model.settings.openTabOnSummit)
            settingRow("Play a sound", isOn: $model.settings.summitSound)
        }
    }

    private var safariSection: some View {
        RuleCard {
            HStack(spacing: 10) {
                Image(systemName: "safari").font(.system(size: 18, weight: .semibold)).foregroundStyle(Palette.ink2)
                Text("Safari extension").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            }
            Text("Turn on Summit in Safari's Extensions settings so Safari closes your sites during a climb. Builds without a developer signature also need Safari > Settings > Developer > \"Allow unsigned extensions\".")
                .font(Typo.body(12.5))
                .foregroundStyle(Palette.muted)
                .fixedSize(horizontal: false, vertical: true)
            Button("Open Safari Extensions settings") {
                SFSafariApplication.showPreferencesForExtension(withIdentifier: "com.funkey08.Summit.Extension") { _ in }
            }
            .buttonStyle(OutlineButtonStyle(height: 34))
        }
    }

    private var legalSection: some View {
        RuleCard {
            HStack {
                Text("Legal").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
                Spacer()
                Button {
                    withAnimation(Motion.respecting(reduceMotion, Motion.standard)) { creditsShown.toggle() }
                } label: {
                    HStack(spacing: 6) {
                        Text(creditsShown ? "Hide credits" : "Map and data credits")
                        Image(systemName: "chevron.down")
                            .font(.system(size: 10, weight: .bold))
                            .rotationEffect(.degrees(creditsShown ? 180 : 0))
                    }
                }
                .buttonStyle(OutlineButtonStyle(height: 32))
            }
            if creditsShown {
                CreditsList()
                    .transition(.opacity.combined(with: .move(edge: .top)))
            }
        }
        .clipped()
    }

    private func settingRow(_ title: String, isOn: Binding<Bool>) -> some View {
        HStack {
            Text(title).font(Typo.body(13.5)).foregroundStyle(Palette.ink)
            Spacer()
            Toggle(isOn: isOn) { EmptyView() }.toggleStyle(TrailSwitchStyle())
        }
    }
}

/// One planning-menu option with a tiny drawing of its layout.
struct MenuChoice: View {
    var style: MenuStyle
    var selected: Bool
    /// The Expedition layout chosen under Layout (its line names where the plan sits).
    var layout: ExpeditionLayout = .ticket
    var action: () -> Void

    var body: some View {
        Button(action: action) {
            VStack(alignment: .leading, spacing: 8) {
                ZStack(alignment: .bottomLeading) {
                    if style == .expedition {
                        ExpeditionThumb(layout: layout)
                    } else {
                        Palette.sand
                        Canvas { ctx, size in
                            // The dot map centred over the route panel, as on the Atlas page (it sat
                            // against the tile's left edge with the bottom row touching the panel).
                            let ox = ((size.width - (13 * 13 + 6)) / 2).rounded(), oy = 8.0
                            for i in 0..<14 { for j in 0..<6 where (i * 7 + j * 3) % 5 != 0 {
                                ctx.fill(Path(CGRect(x: ox + Double(i) * 13, y: oy + Double(j) * 9, width: 6, height: 6)), with: .color(Palette.land))
                            } }
                            var tri = Path()
                            tri.move(to: CGPoint(x: ox + 102, y: oy + 24)); tri.addLine(to: CGPoint(x: ox + 108, y: oy + 14)); tri.addLine(to: CGPoint(x: ox + 114, y: oy + 24))
                            ctx.fill(tri, with: .color(Palette.accent))
                            ctx.fill(Path(roundedRect: CGRect(x: size.width - 110, y: size.height - 21, width: 100, height: 15), cornerRadius: 3),
                                     with: .color(Palette.panel))
                        }
                    }
                }
                .frame(height: 84)
                .clipShape(RoundedRectangle(cornerRadius: 8, style: .continuous))
                HStack {
                    Text(style.label).font(Typo.body(14, .semibold)).foregroundStyle(Palette.ink)
                    Spacer()
                    Image(systemName: selected ? "checkmark.circle.fill" : "circle")
                        .foregroundStyle(selected ? Palette.accent : Palette.muted.opacity(0.6))
                        .contentTransition(.symbolEffect(.replace))
                }
                Text(style == .expedition ? layout.menuLine : "The map first, with a time scale and a route panel.")
                    .font(Typo.body(11.5))
                    .foregroundStyle(Palette.muted)
                    .fixedSize(horizontal: false, vertical: true)
            }
            .padding(10)
            .background(RoundedRectangle(cornerRadius: 12, style: .continuous).fill(selected ? Color.white : Color.clear))
            .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(selected ? Palette.accent : Palette.land, lineWidth: selected ? 2 : 1))
        }
        .buttonStyle(PressableStyle())
        .accessibilityAddTraits(selected ? .isSelected : [])
    }
}

/// One type pairing with a preview: a peak name in the title face and a logbook line in the hand.
struct FontPairingChoice: View {
    var pairing: FontPairing
    var selected: Bool
    var action: () -> Void

    /// Poster size of the sample title: at or above every pairing's `smallTitle.below`.
    static let sampleSize: CGFloat = 40

    var body: some View {
        Button(action: action) {
            VStack(alignment: .leading, spacing: 6) {
                VStack(alignment: .leading, spacing: 2) {
                    // Cycle 6: the title at a poster size (40 pt, near the Expedition's 44), so each
                    // card shows the face its big titles really use (Riviera: Alfa Slab One, not the
                    // Zilla Slab it takes under 40 pt); a short name keeps every face at full size.
                    Text("Mount Cook")
                        .font(Typo.poster(Self.sampleSize, pairing: pairing))
                        .tracking(Typo.posterTracking(Self.sampleSize, pairing: pairing))
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .minimumScaleFactor(0.6)
                    Text("Kīlauea · 1,247 m · 7°C, clear")
                        .font(Typo.hand(22, pairing: pairing))
                        .foregroundStyle(Palette.pen)
                        .lineLimit(1)
                        .minimumScaleFactor(0.7)
                }
                .padding(.horizontal, 12)
                .padding(.vertical, 10)
                .frame(maxWidth: .infinity, minHeight: 84, alignment: .leading)
                .background(RoundedRectangle(cornerRadius: 8, style: .continuous).fill(Palette.paper))
                HStack {
                    Text(pairing.label).font(Typo.body(14, .semibold)).foregroundStyle(Palette.ink)
                    Spacer()
                    Image(systemName: selected ? "checkmark.circle.fill" : "circle")
                        .foregroundStyle(selected ? Palette.accent : Palette.muted.opacity(0.6))
                        .contentTransition(.symbolEffect(.replace))
                }
                Text(pairing.faces)
                    .font(Typo.body(11.5))
                    .foregroundStyle(Palette.muted)
                    .lineLimit(1)
                    .minimumScaleFactor(0.8)
            }
            .padding(10)
            .background(RoundedRectangle(cornerRadius: 12, style: .continuous).fill(selected ? Color.white : Color.clear))
            .overlay(RoundedRectangle(cornerRadius: 12, style: .continuous)
                .strokeBorder(selected ? Palette.accent : Palette.land, lineWidth: selected ? 2 : 1))
        }
        .buttonStyle(PressableStyle())
        .accessibilityElement(children: .ignore)
        .accessibilityLabel("\(pairing.label) type: \(pairing.faces)")
        .accessibilityAddTraits(selected ? [.isButton, .isSelected] : .isButton)
    }
}

/// Credits from the mountain data itself (each file's `attribution`), plus the
/// world map and the handwriting face.
struct CreditsList: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        let groups = credits()
        VStack(alignment: .leading, spacing: 12) {
            Text("Mountain shapes are traced from real elevation data, and trails, huts and camps from OpenStreetMap. No elevation data ships with Summit; only silhouettes and trail lines derived from it.")
                .font(Typo.body(12.5))
                .foregroundStyle(Palette.muted)
                .fixedSize(horizontal: false, vertical: true)
            ForEach(groups, id: \.0) { title, lines in
                VStack(alignment: .leading, spacing: 5) {
                    Text(title).kickerStyle(size: 10)
                    ForEach(lines, id: \.self) { line in
                        HStack(alignment: .firstTextBaseline, spacing: 6) {
                            Text("•").foregroundStyle(Palette.muted)
                            Text(line).font(Typo.body(12)).foregroundStyle(Palette.ink).fixedSize(horizontal: false, vertical: true)
                                .textSelection(.enabled)
                        }
                    }
                }
            }
        }
    }

    private func credits() -> [(String, [String])] {
        var counts: [String: Int] = [:]
        var order: [String] = []
        for e in model.entries {
            for a in model.mountain(e.id)?.attribution ?? [] {
                if counts[a] == nil { order.append(a) }
                counts[a, default: 0] += 1
            }
        }
        let sorted = order.sorted { (counts[$0] ?? 0, $1) > (counts[$1] ?? 0, $0) }
        let elevation = sorted.filter { s in ["DEM", "elevation", "Elevation", "lidar", "swissALTI3D", "3DEP", "GSI"].contains { s.contains($0) } }
        let trails = sorted.filter { !elevation.contains($0) }
        return [
            ("Elevation data", elevation),
            ("Trails, huts and camps", trails),
            ("World map", ["Natural Earth 1:110m land (public domain)"]),
            ("Type", ["Caveat © 2014 The Caveat Project Authors, SIL Open Font License 1.1 (logbook handwriting)",
                      "Bebas Neue © 2010 Dharma Type; Kalam © 2014 Indian Type Foundry; Alfa Slab One © 2016 The Alfa Slab One Project Authors; Patrick Hand © 2010-2012 Patrick Wagesreiter; Summit Riviera Slab, a modified Zilla Slab © 2017 The Mozilla Foundation (lining figures); Summit Alpine Caps, a modified Playfair Display SC © 2017 The Playfair Display Project Authors (lining figures); Handlee © 2011 Joe Prince (Summit Alpine Hand, a modified Handlee: its u); Mali © 2018 The Mali Project Authors; Summit Field Figures, a modified Kalam (digits). All SIL Open Font License 1.1 (type pairings)"]),
        ].filter { !$0.1.isEmpty }
    }
}
