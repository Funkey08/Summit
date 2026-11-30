import SummitCore
import SummitScene
import SwiftUI

/// The poster: a large postcard of one peak's art, opened from the Atlas route
/// panel's scene card. The art grows out of the card (a matched transition that
/// only scales the already-built scene) while the paper and controls fade in.
/// The set-off time and season controls change the art at once (crossfade) and
/// are the plan's, as on the Expedition. Put it away with a click on the art or
/// the backdrop, the close button, or Esc.
struct PosterView: View {
    @Environment(AppModel.self) private var model
    @Environment(\.posterNamespace) private var posterNS
    @Environment(\.accessibilityReduceMotion) private var reduceMotion
    var id: String
    @State private var shown = false

    var body: some View {
        @Bindable var model = model
        GeometryReader { geo in
            let mat: CGFloat = 16
            let cardW = min(geo.size.width - 200, (geo.size.height - 300) * 16 / 9 + mat * 2)
            let art = CGSize(width: cardW - mat * 2, height: ((cardW - mat * 2) * 9 / 16).rounded())
            ZStack {
                Palette.ink.opacity(shown ? 0.62 : 0)
                    .ignoresSafeArea()
                    .contentShape(Rectangle())
                    .onTapGesture { close() }
                if let m = model.mountain(id) {
                    let f = PeakFacts(mountain: m, look: model.look)
                    let season = model.look.shownSeason(for: m)
                    VStack(spacing: 18) {
                        Postcard(kicker: "\(m.country) · \(m.trail.name)",
                                 title: m.name,
                                 caption: caption(m, f, season: season),
                                 stamp: "\(m.minutes) MIN",
                                 titleSize: 46, mat: mat) {
                            ScaledScene(renderSize: art, scene: SceneHost(mountain: m, progress: 0, showTrail: false, look: model.look))
                                .frame(width: art.width, height: art.height)
                                .clipShape(RoundedRectangle(cornerRadius: 3, style: .continuous))
                                .posterMatch(m.id, in: posterNS)
                                .onTapGesture { close() }
                                .help("Click to put the poster away")
                        }
                        .frame(width: cardW)
                        LookControls(mountain: m, look: $model.look, dark: true, stacked: false)
                            .opacity(shown ? 1 : 0)
                            .offset(y: shown ? 0 : 8)
                    }
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
                }
                Button { close() } label: {
                    Image(systemName: "xmark")
                        .font(.system(size: 13, weight: .bold))
                        .foregroundStyle(.white)
                        .frame(width: 32, height: 32)
                        .background(Circle().fill(Palette.glass))
                }
                .buttonStyle(PressableStyle())
                .keyboardShortcut(.cancelAction)
                .accessibilityLabel("Close the poster")
                .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .topTrailing)
                .padding(.top, 16)
                .padding(.trailing, 22)
                .opacity(shown ? 1 : 0)
            }
        }
        .onAppear {
            if reduceMotion { shown = true } else { withAnimation(.smooth(duration: 0.38)) { shown = true } }
        }
    }

    private func caption(_ m: Mountain, _ f: PeakFacts, season: Season) -> String {
        var parts = ["\(f.summit)", "\(f.gain) climb", "set off \(f.setOff)", "top \(f.top)"]
        if SeasonRule.applies(to: m) { parts.append(season.lookLabel.lowercased()) }
        return parts.joined(separator: " · ")
    }

    private func close() {
        withAnimation(Motion.respecting(reduceMotion, .smooth(duration: 0.4))) {
            shown = false
            model.poster = nil
        }
    }
}
