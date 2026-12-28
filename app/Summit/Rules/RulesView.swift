import SummitBlocking
import SummitCore
import SwiftUI

/// Rules of the trail: which websites and apps are closed during a climb.
/// During a climb the list can grow but never shrink (switches lock on).
struct RulesView: View {
    @Environment(AppModel.self) private var model
    var compact = false

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 18) {
                header
                HStack(alignment: .top, spacing: 22) {
                    VStack(alignment: .leading, spacing: 16) {
                        Text("Websites").kickerStyle(Palette.ink, size: 11.5)
                        ForEach(Blocklist.siteGroups) { g in SiteGroupCard(group: g) }
                        OwnSitesCard()
                    }
                    VStack(alignment: .leading, spacing: 16) {
                        Text("Apps").kickerStyle(Palette.ink, size: 11.5)
                        ForEach(AppGroups.groups) { g in AppGroupCard(group: g) }
                        HelperCard()
                    }
                }
            }
            .padding(.top, compact ? 22 : TopBar.height + 10)
            // The page's text starts on the SUMMIT logo's left edge and ends with the tabs' right edge.
            .padding(.leading, compact ? 32 : TopBar.leading)
            .padding(.trailing, compact ? 32 : 24)
            .padding(.bottom, 28)
        }
        .scrollIndicators(.never)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
        .background(Palette.sand)
        .onAppear { model.refreshHelper?() }
    }

    private var header: some View {
        VStack(alignment: .leading, spacing: 4) {
            Text("Rules of the trail").font(Typo.body(24, .semibold)).foregroundStyle(Palette.ink)
            HStack(spacing: 6) {
                if model.isClimbing {
                    Image(systemName: "lock.fill").font(.system(size: 11, weight: .semibold)).foregroundStyle(Palette.accentDeep)
                    Text("You're climbing: you can close more trails, but none reopen until the summit.")
                } else {
                    Text("Everything switched on is closed while you climb. Mid-climb the list can only grow.")
                }
            }
            .font(Typo.body(13))
            .foregroundStyle(Palette.mutedOnSand)
        }
    }
}

/// One site group with a switch per site and one for the group.
struct SiteGroupCard: View {
    @Environment(AppModel.self) private var model
    var group: Blocklist.SiteGroup

    var body: some View {
        let domains = group.sites.map(\.domain)
        let on = domains.filter { model.isSiteBlocked($0) }.count
        let all = on == domains.count
        RuleCard {
            HStack {
                Text(group.label).font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
                Text("\(on) of \(domains.count)").font(Typo.body(12)).foregroundStyle(Palette.muted).contentTransition(.numericText())
                Spacer()
                Toggle(isOn: Binding(get: { all }, set: { model.setSites(domains, blocked: $0) })) { EmptyView() }
                    .toggleStyle(TrailSwitchStyle(locked: model.isClimbing && on > 0))
                    .disabled(all && model.isClimbing)
            }
            LazyVGrid(columns: [GridItem(.flexible(), spacing: 10), GridItem(.flexible(), spacing: 10)], spacing: 8) {
                ForEach(group.sites, id: \.domain) { s in
                    RuleRow(icon: AnyView(SiteLogoView(domain: s.domain, name: s.name, size: 26)), title: s.name, detail: s.domain,
                            isOn: model.isSiteBlocked(s.domain), locked: !model.canRemove(site: s.domain)) { v in
                        model.setSite(s.domain, blocked: v)
                    }
                }
            }
        }
    }
}

/// One app group (SummitBlocking.AppGroups).
struct AppGroupCard: View {
    @Environment(AppModel.self) private var model
    var group: AppGroups.Group

    var body: some View {
        let ids = group.apps.map(\.bundleID)
        let on = ids.filter { model.isAppBlocked($0) }.count
        RuleCard {
            HStack {
                Text(group.label).font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
                Text("\(on) of \(ids.count)").font(Typo.body(12)).foregroundStyle(Palette.muted).contentTransition(.numericText())
                Spacer()
                Toggle(isOn: Binding(get: { on == ids.count }, set: { model.setApps(ids, blocked: $0) })) { EmptyView() }
                    .toggleStyle(TrailSwitchStyle(locked: model.isClimbing && on > 0))
                    .disabled(on == ids.count && model.isClimbing)
            }
            LazyVGrid(columns: [GridItem(.flexible(), spacing: 10), GridItem(.flexible(), spacing: 10)], spacing: 8) {
                ForEach(group.apps) { a in
                    RuleRow(icon: AnyView(AppIconView(bundleID: a.bundleID, name: a.name, size: 26)), title: a.name, detail: nil,
                            isOn: model.isAppBlocked(a.bundleID), locked: !model.canRemove(app: a.bundleID)) { v in
                        model.setApps([a.bundleID], blocked: v)
                    }
                }
            }
        }
    }
}

/// Sites the user typed in.
struct OwnSitesCard: View {
    @Environment(AppModel.self) private var model
    @State private var input = ""
    @State private var error: String?

    var body: some View {
        RuleCard {
            Text("Your own sites").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
            HStack(spacing: 8) {
                TextField("", text: $input, prompt: Text("Add a site, e.g. chess.com").foregroundStyle(Palette.muted.opacity(0.8)))
                    .textFieldStyle(.plain)
                    .font(Typo.body(13.5))
                    .padding(.horizontal, 10)
                    .frame(height: 34)
                    .background(RoundedRectangle(cornerRadius: 9).strokeBorder(Palette.rule, lineWidth: 1.2))
                    .onSubmit(add)
                Button("Add", action: add)
                    .buttonStyle(OutlineButtonStyle(height: 34))
                    .disabled(input.trimmingCharacters(in: .whitespaces).isEmpty)
            }
            if let error {
                Text(error).font(Typo.body(12)).foregroundStyle(Palette.accentDeep).transition(.opacity)
            }
            ForEach(model.ownSites, id: \.self) { d in
                RuleRow(icon: AnyView(SiteLogoView(domain: d, name: d, size: 26)), title: d, detail: nil,
                        isOn: true, locked: !model.canRemove(site: d)) { v in
                    if !v { withAnimation(Motion.standard) { model.setSite(d, blocked: false) } }
                }
                .transition(.opacity.combined(with: .move(edge: .top)))
            }
        }
        .animation(Motion.standard, value: model.ownSites)
        .animation(Motion.quick, value: error)
    }

    private func add() {
        error = model.addSite(input)
        if error == nil { input = "" }
    }
}

/// A white rounded card on the sand page.
struct RuleCard<Content: View>: View {
    @ViewBuilder var content: Content

    var body: some View {
        VStack(alignment: .leading, spacing: 12) { content }
            .padding(16)
            .frame(maxWidth: .infinity, alignment: .leading)
            .background(RoundedRectangle(cornerRadius: 14, style: .continuous).fill(Palette.panel))
            .overlay(RoundedRectangle(cornerRadius: 14, style: .continuous).strokeBorder(Palette.land.opacity(0.8), lineWidth: 1))
    }
}

/// Logo, name, optional detail and a switch (locked on during a climb).
struct RuleRow: View {
    var icon: AnyView
    var title: String
    var detail: String?
    var isOn: Bool
    var locked: Bool
    var set: (Bool) -> Void

    var body: some View {
        HStack(spacing: 10) {
            icon
            VStack(alignment: .leading, spacing: 0) {
                // A long app name with no detail line takes a second line rather than an ellipsis
                // ("Epic Games Launcher" in the 1100 pt window).
                Text(title).font(Typo.body(13, .medium)).foregroundStyle(Palette.ink).lineLimit(detail == nil ? 2 : 1)
                    .fixedSize(horizontal: false, vertical: true)
                if let detail { Text(detail).font(Typo.body(11)).foregroundStyle(Palette.muted).lineLimit(1) }
            }
            Spacer(minLength: 4)
            Toggle(isOn: Binding(get: { isOn }, set: { v in if v || !locked { set(v) } })) { EmptyView() }
                .toggleStyle(TrailSwitchStyle(locked: locked))
                .help(locked ? "Closed until the summit" : "")
        }
        .padding(.vertical, 3)
    }
}

/// Offers the website helper (every browser), with a plain explanation. Never installs by itself.
struct HelperCard: View {
    @Environment(AppModel.self) private var model

    var body: some View {
        let st = model.webStatus
        RuleCard {
            HStack(spacing: 10) {
                Image(systemName: "network.badge.shield.half.filled")
                    .font(.system(size: 18, weight: .semibold))
                    .foregroundStyle(Palette.ink2)
                Text("Block websites in every browser").font(Typo.body(15, .semibold)).foregroundStyle(Palette.ink)
                Spacer()
                statusPill(st)
            }
            Text("Safari closes your sites through Summit's extension. To close them in Chrome, Firefox and every other browser too, Summit can install a small helper. It asks for your administrator password once, blocks only the sites on your list and only during a climb, and lifts the block by itself when the climb ends, even if Summit has quit.")
                .font(Typo.body(12.5))
                .foregroundStyle(Palette.muted)
                .fixedSize(horizontal: false, vertical: true)
            if !st.isInstalled {
                HStack {
                    Button("Install the helper…") { model.installHelper?() }
                        .buttonStyle(FilledButtonStyle(fill: Palette.ink2, height: 36, font: Typo.body(13, .semibold)))
                        .frame(width: 190)
                        .disabled(!model.helperBundled || model.installHelper == nil)
                    if !model.helperBundled {
                        Text("Not included in this build.").font(Typo.body(12)).foregroundStyle(Palette.muted)
                    }
                }
            }
            if st.isOutdated {
                HStack(spacing: 10) {
                    Button("Update the helper…") { model.installHelper?() }
                        .buttonStyle(FilledButtonStyle(fill: Palette.accentDeep, height: 36, font: Typo.body(13, .semibold)))
                        .frame(width: 190)
                        .disabled(!model.helperBundled || model.installHelper == nil)
                    Text("Version \(st.version ?? "?") is installed; this Summit brings a newer one with fixes. It asks for your password once, and a running climb keeps its block.")
                        .font(Typo.body(12))
                        .foregroundStyle(Palette.muted)
                        .fixedSize(horizontal: false, vertical: true)
                }
            }
            if let msg = model.helperMessage {
                Text(msg).font(Typo.body(12)).foregroundStyle(Palette.ink2)
            }
        }
    }

    private func statusPill(_ st: WebBlockerStatus) -> some View {
        let (text, color): (String, Color) = st.isInstalled
            ? (!st.isRunning ? ("Installed, not answering", Palette.accentDeep)
               : st.isOutdated ? ("Update available", Palette.accentDeep) : ("On", Palette.good))
            : ("Not installed", Palette.muted)
        return HStack(spacing: 5) {
            Circle().fill(color).frame(width: 7, height: 7)
            Text(text).font(Typo.body(11.5, .semibold)).foregroundStyle(color)
        }
        .padding(.horizontal, 9)
        .frame(height: 22)
        .background(Capsule().fill(color.opacity(0.1)))
    }
}
