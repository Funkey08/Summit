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

    /// The logbook hand (Caveat, bundled, registered by ``Fonts``). Logbook only.
    static func hand(_ size: CGFloat, _ weight: Font.Weight = .regular) -> Font {
        .custom(Fonts.handFamily, size: size).weight(weight)
    }

    /// Travel-poster capitals (Bebas Neue, bundled): the peak name on the Expedition.
    static func poster(_ size: CGFloat) -> Font {
        .custom(Fonts.posterFamily, size: size)
    }

    /// The luggage-tag hand (Kalam, bundled): the task written on the Expedition's tag.
    static func tagHand(_ size: CGFloat) -> Font {
        .custom(Fonts.tagHandFamily, size: size)
    }

    /// The tag hand with its figures set in Summit Field Figures (Kalam's own figures with a
    /// flagged 1, SIL OFL), so \"STAT139\" never reads \"STATI39\". Digit runs get their own font.
    static func tagHandText(_ s: String, _ size: CGFloat) -> Text {
        var out = Text("")
        var run = ""
        var runIsDigit = false
        func flush() {
            guard !run.isEmpty else { return }
            out = out + Text(run).font(runIsDigit ? .custom("SummitFieldFigures-Regular", size: size) : tagHand(size))
            run = ""
        }
        for ch in s {
            let d = ch.isASCII && ch.isNumber
            if d != runIsDigit { flush(); runIsDigit = d }
            run.append(ch)
        }
        flush()
        return out
    }

    static let kicker = body(11, .medium)
    static let label = body(12.5, .regular)
    static let button = body(14, .semibold)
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
