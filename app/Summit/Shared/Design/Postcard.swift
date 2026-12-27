import SummitCore
import SwiftUI

// MARK: - Postcard

/// A postcard / travel poster: the art on a paper mat, with a printed band under
/// it (a small kicker, the name set large in condensed capitals like a travel
/// poster, a caption line) and a postage stamp with its postmark in the corner.
struct Postcard<Art: View>: View {
    var kicker: String
    var title: String
    var caption: String
    var stamp: String
    var titleSize: CGFloat = 40
    var mat: CGFloat = 14
    @ViewBuilder var art: Art

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            art
            HStack(alignment: .center, spacing: 14) {
                VStack(alignment: .leading, spacing: 1) {
                    Text(kicker)
                        .kickerStyle(size: 10)
                        .lineLimit(1)
                    Text(title.uppercased())
                        .font(Typo.poster(titleSize))
                        .tracking(titleSize * 0.05)
                        .foregroundStyle(Palette.ink)
                        .lineLimit(1)
                        .minimumScaleFactor(0.5)
                        .contentTransition(.opacity)
                    Text(caption)
                        .font(Typo.body(12.5, .medium))
                        .foregroundStyle(Palette.muted)
                        .lineLimit(1)
                        .contentTransition(.opacity)
                }
                Spacer(minLength: 10)
                ZStack(alignment: .leading) {
                    PostageStamp(text: stamp)
                        .padding(.leading, 42)
                    Postmark()
                        .offset(y: 16)
                }
                .padding(.trailing, 4)
            }
            .padding(.top, mat * 0.85)
            .padding(.horizontal, 6)
            .padding(.bottom, 2)
        }
        .padding(mat)
        .background {
            RoundedRectangle(cornerRadius: 6, style: .continuous)
                .fill(Palette.shadow)
                .offset(y: 6)
            RoundedRectangle(cornerRadius: 6, style: .continuous)
                .fill(Palette.paper)
        }
    }
}

/// A small postage stamp: a perforated white edge around an accent field with
/// the mountain mark and a short value ("45 MIN").
struct PostageStamp: View {
    var text: String
    var size = CGSize(width: 56, height: 68)

    var body: some View {
        ZStack {
            Canvas { ctx, sz in
                let r = CGRect(origin: .zero, size: sz)
                ctx.fill(Path(r), with: .color(.white))
                // Perforations: paper-coloured bites along every edge.
                let hole: CGFloat = 2.4, step: CGFloat = 7
                var bites = Path()
                var x = step / 2
                while x < sz.width {
                    bites.addEllipse(in: CGRect(x: x - hole, y: -hole, width: hole * 2, height: hole * 2))
                    bites.addEllipse(in: CGRect(x: x - hole, y: sz.height - hole, width: hole * 2, height: hole * 2))
                    x += step
                }
                var y = step / 2
                while y < sz.height {
                    bites.addEllipse(in: CGRect(x: -hole, y: y - hole, width: hole * 2, height: hole * 2))
                    bites.addEllipse(in: CGRect(x: sz.width - hole, y: y - hole, width: hole * 2, height: hole * 2))
                    y += step
                }
                ctx.fill(bites, with: .color(Palette.paper))
                ctx.fill(Path(r.insetBy(dx: 6, dy: 6)), with: .color(Palette.accent))
            }
            VStack(spacing: 4) {
                MountainGlyph().fill(.white).frame(width: 26, height: 16)
                Text(text)
                    .font(Typo.poster(11.5))
                    .tracking(0.6)
                    .foregroundStyle(.white)
                    .lineLimit(1)
                    .minimumScaleFactor(0.6)
                    // The accent field is size.width - 12 wide. The poster faces of the other
                    // pairings are wider than Avenir Condensed and filled it edge to edge, so they
                    // shrink inside an even 5 pt margin each side; classic keeps its old box.
                    .frame(maxWidth: FontPairing.current == .classic ? size.width - 16 : size.width - 22)
            }
            .padding(.top, 4)
        }
        .frame(width: size.width, height: size.height)
        .rotationEffect(.degrees(3))
        .accessibilityHidden(true)
    }
}

/// The round postmark that cancels the stamp: two rings, SUMMIT and the date,
/// and three wavy cancel lines running off to the left.
struct Postmark: View {
    var date = Date()

    var body: some View {
        ZStack {
            Circle().strokeBorder(Palette.ink.opacity(0.5), lineWidth: 1.4)
            Circle().strokeBorder(Palette.ink.opacity(0.35), lineWidth: 0.8).padding(4)
            VStack(spacing: 0) {
                Text("SUMMIT").font(Typo.body(7.5, .bold)).tracking(1.2)
                Text(date.formatted(.dateTime.day().month(.abbreviated)).uppercased())
                    .font(Typo.body(8.5, .semibold))
            }
            .foregroundStyle(Palette.ink.opacity(0.55))
        }
        .frame(width: 50, height: 50)
        .background(alignment: .trailing) {
            Canvas { ctx, sz in
                for i in 0..<3 {
                    var p = Path()
                    let y = sz.height / 2 - 9 + CGFloat(i) * 9
                    p.move(to: CGPoint(x: 0, y: y))
                    var x: CGFloat = 0
                    while x < sz.width {
                        p.addQuadCurve(to: CGPoint(x: x + 8, y: y), control: CGPoint(x: x + 4, y: y + (Int(x / 8) % 2 == 0 ? -3 : 3)))
                        x += 8
                    }
                    ctx.stroke(p, with: .color(Palette.ink.opacity(0.32)), lineWidth: 1.1)
                }
            }
            .frame(width: 48, height: 50)
            .offset(x: -40)
        }
        .rotationEffect(.degrees(-12))
        .accessibilityHidden(true)
    }
}

// MARK: - Scaled scene

/// A scene rendered at a fixed size and scaled to fill its frame. Resizing it
/// (the poster's matched transition) only changes a transform: the scene is
/// never rebuilt mid-animation.
struct ScaledScene: View {
    var renderSize: CGSize
    var scene: SceneHost

    var body: some View {
        GeometryReader { g in
            let s = max(g.size.width / max(1, renderSize.width), g.size.height / max(1, renderSize.height))
            scene
                .frame(width: renderSize.width, height: renderSize.height)
                .scaleEffect(s)
                .frame(width: g.size.width, height: g.size.height)
        }
        .clipped()
    }
}

// MARK: - Poster transition

extension EnvironmentValues {
    /// The namespace shared by the Atlas route panel's scene card and the poster view.
    @Entry var posterNamespace: Namespace.ID? = nil
}

extension View {
    /// Matches the route panel's scene card with the poster's art.
    @ViewBuilder func posterMatch(_ id: String, in ns: Namespace.ID?) -> some View {
        if let ns {
            matchedGeometryEffect(id: "poster-\(id)", in: ns)
        } else {
            self
        }
    }
}
