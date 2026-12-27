import SummitCore
import SwiftUI

/// What the trail-closed panel is covering.
enum TrailClosedSubject: Equatable {
    /// A blocked app (hidden by AppBlocker).
    case app(name: String, bundleID: String?)
    /// A blocked website in a browser's front tab, as listed by the user ("reddit.com").
    case site(domain: String)

    /// The name in the sentence "<name> waits at the trailhead."
    var name: String {
        switch self {
        case .app(let name, _): return name
        case .site(let domain): return Self.siteName(domain)
        }
    }

    /// A curated site's display name ("Reddit"), else the domain itself.
    static func siteName(_ domain: String) -> String {
        let site = Blocklist.siteGroups.lazy.flatMap(\.sites).first { $0.domain == domain }
        return site.map { $0.name.replacingOccurrences(of: " (Twitter)", with: "") } ?? domain
    }
}

/// The trail-closed screen, laid over a blocked app or a browser showing a
/// blocked website (via SummitBlocking's TrailClosedOverlay). Design: the
/// "Trail closed, refined" card of design/concepts/stopping-v1.html, with the
/// headline set large.
struct TrailClosedView: View {
    var model: AppModel
    var subject: TrailClosedSubject
    var backToWork: () -> Void

    var body: some View {
        ZStack {
            Palette.ink.opacity(0.97)
            VStack(spacing: 0) {
                if let s = model.session, let m = model.climbMountain {
                    climb(s, m)
                } else {
                    badge
                    headline.padding(.top, 22)
                }
                Button("Back to work") { backToWork() }
                    .buttonStyle(FilledButtonStyle(height: 46))
                    .frame(width: 220)
                    .keyboardShortcut(.defaultAction)
                    .padding(.top, 30)
                    .help(isSite ? "Closes this tab." : "Hides \(subject.name).")
            }
            .padding(40)
        }
        .ignoresSafeArea()
    }

    private var isSite: Bool { if case .site = subject { return true } else { return false } }

    @ViewBuilder private func climb(_ s: Session, _ m: Mountain) -> some View {
        let now = model.now.timeIntervalSince1970 * 1000
        let p = s.progress(at: now)
        let here = m.trail.position(at: p)?.elevation ?? m.elevation
        SceneHost(mountain: m, progress: p, now: model.now, look: model.climbLook)
            .environment(\.sceneStyle, model.settings.sceneStyle)
            .frame(width: 560, height: 280)
            .clipShape(RoundedRectangle(cornerRadius: 18, style: .continuous))
        badge.padding(.top, -40)
        headline.padding(.top, 20)
        Text("You're at \(SummitFormat.elevation(here)) m on \(m.name). It opens again at the summit.")
            .font(Typo.body(15))
            .foregroundStyle(.white.opacity(0.68))
            .multilineTextAlignment(.center)
            .padding(.top, 6)
        TrailProgress(mountain: m, progress: p, rail: .white.opacity(0.18), campAhead: .white.opacity(0.35))
            .frame(width: 460, height: 16)
            .padding(.top, 28)
        HStack(spacing: 72) {
            stat(SummitFormat.remaining(s.remainingMs(at: now)), "Time left")
            stat(SummitFormat.elevation(m.elevation) + " m", "Summit")
        }
        .padding(.top, 16)
    }

    private var headline: some View {
        VStack(spacing: 8) {
            Text("This trail is closed.")
                .font(Typo.display(72))
                .foregroundStyle(.white)
                .lineLimit(1)
                .minimumScaleFactor(0.6)
                .accessibilityAddTraits(.isHeader)
            Text("\(subject.name) waits at the trailhead.")
                .font(Typo.body(21, .semibold))
                .foregroundStyle(.white.opacity(0.9))
        }
    }

    /// The site's mark (or the app's icon) with a small accent lock.
    private var badge: some View {
        ZStack(alignment: .bottomTrailing) {
            switch subject {
            case .site(let domain):
                // A white tile, ringed in the panel's ink where it overlaps the scene.
                SiteLogoView(domain: domain, name: subject.name, size: 68, brandColor: true)
                    .padding(5)
                    .background(RoundedRectangle(cornerRadius: 23, style: .continuous).fill(Palette.ink))
            case .app(let name, let id):
                // macOS icons bring their own shape and shadow margin: no ring.
                AppIconView(bundleID: id ?? "", name: name, size: 88)
            }
            Image(systemName: "lock.fill")
                .font(.system(size: 12, weight: .bold))
                .foregroundStyle(.white)
                .frame(width: 28, height: 28)
                .background(Circle().fill(Palette.accent))
                .background(Circle().fill(Palette.ink).padding(-4))
                .offset(x: 9, y: 9)
        }
        .accessibilityElement()
        .accessibilityLabel("\(subject.name) is blocked")
    }

    private func stat(_ value: String, _ caption: String) -> some View {
        VStack(spacing: 4) {
            Text(value)
                .font(Typo.display(40))
                .monospacedDigit()
                .foregroundStyle(.white)
                .contentTransition(.numericText())
            Text(caption).kickerStyle(.white.opacity(0.6), size: 10.5)
        }
    }
}
