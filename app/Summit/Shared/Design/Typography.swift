import SwiftUI

/// Type tokens. A regular typeface everywhere (Avenir Next, with its condensed
/// cut for peak names and big numbers); handwriting (Caveat) only in the logbook.
enum Typo {
    static func body(_ size: CGFloat, _ weight: Font.Weight = .regular) -> Font {
        .custom("Avenir Next", size: size).weight(weight)
    }

    /// Condensed display face for peak names and readouts.
    static func display(_ size: CGFloat, _ weight: Font.Weight = .bold) -> Font {
        .custom("Avenir Next Condensed", size: size).weight(weight)
    }

    /// Travel-poster title for peak names (Expedition, permit, postcards): the chosen
    /// ``FontPairing``'s title face; `classic` is ``display(_:_:)``.
    static func poster(_ size: CGFloat, _ weight: Font.Weight = .bold, pairing: FontPairing? = nil) -> Font {
        let p = pairing ?? FontPairing.current
        guard let face = p.titleFace else { return display(size, weight) }
        return .custom(face, size: size * p.titleScale)
    }

    /// Letter spacing to pair with ``poster(_:_:)`` at a size.
    static func posterTracking(_ size: CGFloat, pairing: FontPairing? = nil) -> CGFloat {
        size * (pairing ?? FontPairing.current).titleTracking
    }

    /// The logbook hand (the chosen ``FontPairing``'s handwriting; Caveat by default; bundled,
    /// registered by ``Fonts``). Logbook only.
    static func hand(_ size: CGFloat, _ weight: Font.Weight = .regular, pairing: FontPairing? = nil) -> Font {
        let p = pairing ?? FontPairing.current
        if p == .classic { return .custom(Fonts.handFamily, size: size).weight(weight) }
        let bold = weight == .bold || weight == .semibold || weight == .heavy || weight == .black
        return .custom(p.handFace(bold: bold), size: size * p.handScale)
    }

    static let kicker = body(11, .medium)
    static let label = body(12.5, .regular)
    static let button = body(14, .semibold)
}

/// Bold logbook hand for faces that ship one weight: the line drawn again a fraction of a
/// point right and up (``FontPairing/handFauxBold``), like a pen going over it twice. A plain
/// pass-through for classic and Field book, whose hands have a real bold.
struct HandBold: ViewModifier {
    var offset = FontPairing.current.handFauxBold
    @Environment(\.displayScale) private var scale

    func body(content: Content) -> some View {
        if offset > 0 {
            // Text lands on whole device pixels, so round to them (at least one) to keep the
            // effect the same on 1x and 2x screens.
            let d = max(1, (offset * scale).rounded()) / scale
            content
                .overlay { content.offset(x: d).accessibilityHidden(true) }
                .overlay { content.offset(x: d / 2, y: -d / 2).accessibilityHidden(true) }
        } else {
            content
        }
    }
}

extension View {
    /// The small uppercase, letter-spaced label used above values and sections.
    func kickerStyle(_ color: Color = Palette.muted, size: CGFloat = 11) -> some View {
        font(Typo.body(size, .medium))
            .textCase(.uppercase)
            .tracking(size * 0.12)
            .foregroundStyle(color)
    }
}
