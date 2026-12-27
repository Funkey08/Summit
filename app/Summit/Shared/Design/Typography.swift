import CoreText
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
        if let small = p.smallTitle, size < small.below { return .custom(small.face, size: size * small.scale) }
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
        let face = p.handFace(bold: bold), sz = size * p.handScale
        if let fallback = p.handFallback {
            // Cascade list: letters missing from the hand come from the fallback hand first.
            let attrs: [CFString: Any] = [
                kCTFontNameAttribute: face,
                kCTFontCascadeListAttribute: [CTFontDescriptorCreateWithNameAndSize(fallback as CFString, sz)],
            ]
            let desc = CTFontDescriptorCreateWithAttributes(attrs as CFDictionary)
            return Font(CTFontCreateWithFontDescriptor(desc, sz, nil))
        }
        return .custom(face, size: sz)
    }

    /// The framed-print (luggage tag) layout's poster capitals: Bebas Neue whatever the pairing.
    static func tagPoster(_ size: CGFloat) -> Font {
        .custom("Bebas Neue", size: size)
    }

    /// The luggage-tag hand (Kalam, bundled): the task written on the framed print's tag.
    static func tagHand(_ size: CGFloat) -> Font {
        .custom("Kalam", size: size)
    }

    /// The tag hand with its figures set in Summit Field Figures (Kalam's own figures with a
    /// flagged 1, SIL OFL), so "STAT139" never reads "STATI39". Digit runs get their own font.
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

    /// A handwritten line whose numerals may come from another face
    /// (``FontPairing/handDigitsFace``): digit runs get that face at the hand's size, the rest
    /// the hand. Without a digits face it is plain `Text(s)` in the hand.
    /// Spaces are narrowed by ``FontPairing/handSpaceTrim`` (Kalam's 0.40 em word space read
    /// typed, review c6): each space run is its own `Text` with negative kerning.
    static func handText(_ s: String, _ size: CGFloat, _ weight: Font.Weight = .regular) -> Text {
        let p = FontPairing.current
        let trim = p == .classic ? 0 : p.handSpaceTrim
        let figTrack = p == .classic ? 0 : p.handFigureTracking
        let splitDigits = p.handDigitsFace != nil || figTrack > 0
        guard p != .classic, splitDigits || trim > 0 else { return Text(s).font(hand(size, weight)) }
        enum Kind { case word, digit, space }
        var out = Text("")
        var run = ""
        var kind = Kind.word
        func flush() {
            guard !run.isEmpty else { return }
            switch kind {
            case .digit:
                let face = p.handDigitsFace
                let t = Text(run).font(face.map { .custom($0, size: size * p.handScale) } ?? hand(size, weight))
                out = out + (figTrack > 0 ? t.tracking(figTrack * size * p.handScale) : t)
            case .space:
                out = out + Text(run).font(hand(size, weight)).kerning(-trim * size * p.handScale)
            case .word:
                out = out + Text(run).font(hand(size, weight))
            }
            run = ""
        }
        var prevDigit = false
        for ch in s {
            let isDigit = ch.isASCII && ch.isNumber
            // With figure tracking, a thousands comma between digits is spaced with them.
            let k: Kind = ch == " " && trim > 0 ? .space
                : ((isDigit || (figTrack > 0 && prevDigit && ch == ",")) && splitDigits ? .digit : .word)
            prevDigit = isDigit
            if k != kind { flush(); kind = k }
            run.append(ch)
        }
        flush()
        return out
    }
}

/// A faint pencil writing line under a handwritten line, at its last baseline (2 pt below), so
/// the hand sits on a line like ink in a field book. Flat, 1 pt (2 device px), pencil #6a645c.
struct WritingLine: ViewModifier {
    func body(content: Content) -> some View {
        content
            .frame(maxWidth: .infinity, alignment: .leading)
            .overlay(alignment: Alignment(horizontal: .leading, vertical: .lastTextBaseline)) {
                Rectangle()
                    .fill(Color(red: 0x6a / 255, green: 0x64 / 255, blue: 0x5c / 255).opacity(0.28))
                    .frame(height: 1)
                    .alignmentGuide(.lastTextBaseline) { _ in -FontPairing.current.writingLineDrop }
                    .accessibilityHidden(true)
            }
    }
}

/// Bold logbook hand for faces that ship one weight: the line drawn again a fraction of a
/// point right and up (``FontPairing/handFauxBold``), like a pen going over it twice. A plain
/// pass-through for classic and Field book, whose hands have a real bold.
struct HandBold: ViewModifier {
    var offset = FontPairing.current.handFauxBold
    /// A third pass straight up, for lines that need a little more weight than the names.
    var up = false
    @Environment(\.displayScale) private var scale

    init(offset: CGFloat = FontPairing.current.handFauxBold, up: Bool = false) {
        self.offset = offset
        self.up = up
    }

    func body(content: Content) -> some View {
        if offset > 0 {
            // Text lands on whole device pixels, so round to them (at least one) to keep the
            // effect the same on 1x and 2x screens.
            let d = max(1, (offset * scale).rounded()) / scale
            content
                .overlay { content.offset(x: d).accessibilityHidden(true) }
                .overlay { content.offset(x: d / 2, y: -d / 2).accessibilityHidden(true) }
                .overlay { if up { content.offset(y: -d).accessibilityHidden(true) } }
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
