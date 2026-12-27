import CoreText
import Foundation

/// Registers the bundled faces for this process: Caveat (SIL OFL; extension/lib/fonts), the
/// logbook hand, and the alternative pairings' faces in the `Fonts` folder (all SIL OFL, from
/// github.com/google/fonts, each with its OFL.txt). CoreText reads WOFF2 and TTF directly.
enum Fonts {
    /// The family name SwiftUI asks for.
    static let handFamily = "Caveat"

    private static var registered = false

    static func registerBundled() {
        guard !registered else { return }
        registered = true
        if let url = Bundle.main.url(forResource: "caveat", withExtension: "woff2") {
            CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
        }
        if let dir = Bundle.main.resourceURL?.appendingPathComponent("Fonts", isDirectory: true),
           let files = FileManager.default.enumerator(at: dir, includingPropertiesForKeys: nil) {
            for case let url as URL in files where url.pathExtension.lowercased() == "ttf" {
                CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
            }
        }
    }
}

/// A title face for peak names (travel-poster titles) paired with a handwriting face for the
/// logbook. `classic` is the original Avenir Next Condensed + Caveat. Chosen in Settings;
/// `SUMMIT_FONT_PAIRING=<id>` overrides it (snapshots render every pairing).
enum FontPairing: String, Codable, CaseIterable, Identifiable, Sendable {
    case classic, fieldbook, riviera, alpine, trailhead

    var id: String { rawValue }

    /// The pairing in use. Set at launch from settings (or the env override) and on change.
    static var current: FontPairing = envOverride ?? .classic

    static var envOverride: FontPairing? {
        ProcessInfo.processInfo.environment["SUMMIT_FONT_PAIRING"].flatMap(FontPairing.init(rawValue:))
    }

    var label: String {
        switch self {
        case .classic: "Classic"
        case .fieldbook: "Field book"
        case .riviera: "Riviera"
        case .alpine: "Alpine club"
        case .trailhead: "Trailhead"
        }
    }

    /// Plain names of the two faces, for Settings and VoiceOver.
    var faces: String {
        switch self {
        case .classic: "Avenir Next Condensed with Caveat"
        case .fieldbook: "Bebas Neue with Kalam"
        case .riviera: "Alfa Slab One and Zilla Slab with Patrick Hand"
        case .alpine: "Playfair Display SC with Handlee"
        case .trailhead: "Bebas Neue with Mali"
        }
    }

    /// PostScript name of the title face (nil = Avenir Next Condensed with the asked weight).
    var titleFace: String? {
        switch self {
        case .classic: nil
        case .fieldbook, .trailhead: "BebasNeue-Regular"
        case .riviera: "AlfaSlabOne-Regular"
        // Cycle 6: Summit Alpine Caps = Playfair Display SC Bold with its lining figures as the
        // default digits (the old-style 3 of "30 MIN" dropped below the line; SwiftUI cannot
        // turn on `lnum`, and a CoreText font changed the line height). app/Fonts/summitalpinecaps.
        case .alpine: "SummitAlpineCaps-Bold"
        }
    }

    /// Size factor that gives each title face about the cap height and width of the classic one.
    var titleScale: CGFloat {
        switch self {
        case .classic: 1
        case .fieldbook, .trailhead: 1.08
        case .riviera: 0.78
        case .alpine: 0.86
        }
    }

    /// A lighter title face for small titles: Alfa Slab One's counters clog below poster
    /// sizes (review c4: "MORNING RIDGE" at 24 pt), so Riviera sets titles under `below` pt in
    /// Zilla Slab Bold (cap height matched to the Alfa titles: 0.778 x 0.78 / 0.650).
    /// Cycle 7: Summit Riviera Slab = Zilla Slab Bold with its lining figures as the default
    /// digits (the old-style figures made the stamp read "3o MIN"); app/Fonts/summitrivieraslab.
    var smallTitle: (face: String, scale: CGFloat, below: CGFloat)? {
        switch self {
        case .riviera: ("SummitRivieraSlab-Bold", 0.93, 40)
        default: nil
        }
    }

    /// Letter spacing for titles, as a share of the size.
    var titleTracking: CGFloat {
        switch self {
        case .fieldbook, .trailhead: 0.03
        case .alpine: 0.02
        default: 0
        }
    }

    /// PostScript name of the hand for a weight.
    func handFace(bold: Bool) -> String {
        switch self {
        case .classic: Fonts.handFamily
        // Field book: Kalam Bold names were heavier than the Bebas title (review), so bold
        // lines use Kalam Regular gone over once (faux bold) instead.
        case .fieldbook: "Kalam-Regular"
        case .riviera: "PatrickHand-Regular"
        // Cycle 5: Itim read as a typeset sans (review c4). Handlee is a ballpoint print hand
        // (open, even strokes, flagged 1); Gaegu was tried and set like a typewriter, with a
        // fallback capital for the o-umlaut. Cycle 8: its u (pointed foot, no stem) read as v,
        // so the face is Summit Alpine Hand, Handlee with a turned n for u (FONTLOG.txt).
        case .alpine: "SummitAlpineHand-Regular"
        // Trailhead: Mali, an upright print hand with native distinct 1 (flagged), 7 (crossed),
        // l and I (serifed), and a real SemiBold for names.
        case .trailhead: bold ? "Mali-SemiBold" : "Mali-Regular"
        }
    }

    /// A hand that fills letters the main hand lacks (before the system's fallback): Handlee has
    /// no macron or breve letters (Waikīkī, Pouākai, Doğubayazıt), so Alpine borrows them from
    /// Patrick Hand, a print hand of the same build, instead of a typeset system face.
    var handFallback: String? {
        switch self {
        case .alpine: "PatrickHand-Regular"
        default: nil
        }
    }

    /// Face for the digits inside handwritten lines (nil = the hand's own). Kalam Regular's 1 is
    /// a bare serifed stroke that reads as I ("15 min" read "IS min"), so Field book writes
    /// every numeral, in every line, with Summit Field Figures (Kalam Regular's figures with a
    /// drawn flag on the 1; the same 1 at every weight).
    var handDigitsFace: String? {
        switch self {
        // Cycle 4: Kalam Bold's figures read heavier than the words (figure/word ink 1.43);
        // Summit Field Figures is Kalam Regular's figures with a drawn flag on the 1 (0.91,
        // like the plain Kalam figures; app/Fonts/summitfieldfigures/FONTLOG.txt).
        case .fieldbook: "SummitFieldFigures-Regular"
        default: nil
        }
    }

    /// Word space removed from the hand, as a share of the hand's em (``Typo/handText``).
    /// Kalam's space is 0.40 em (Caveat 0.24, Patrick Hand 0.23, Handlee 0.23), so Field book's
    /// lines read typed out (review c6: "Mt.  Fuji"); 0.16 brings it to Caveat's 0.24 em.
    var handSpaceTrim: CGFloat {
        switch self {
        case .fieldbook: 0.16
        default: 0
        }
    }

    /// Faux-bold offset, pt, for hands without a usable bold (Patrick Hand, Itim ship one
    /// weight; Kalam Bold is heavier than Field book's title): bold lines are drawn again this
    /// far right and half as far up, about a pen stroke heavier (one device pixel on a 2x
    /// screen; text snaps to whole pixels). 0 = the face's real bold.
    var handFauxBold: CGFloat {
        switch self {
        case .fieldbook, .riviera, .alpine: 0.5
        default: 0
        }
    }

    /// How far below the name's baseline the pencil writing line runs, pt (``WritingLine``).
    /// Upright print hands with flat feet (Handlee, Mali) read as floating 2-3 pt above a line
    /// 3 pt down (review c9); the slanted, looped hands sit on it at 3 pt.
    var writingLineDrop: CGFloat {
        switch self {
        case .alpine, .trailhead: 1.5
        default: 3
        }
    }

    /// Faux bold for the logbook's elevation figures (``HandBold``): offset, pt, and whether to
    /// add a pass straight up. Alpine's figures (22 pt) read lighter than its bold names (26 pt)
    /// at the names' two passes (review c9); a whole extra device pixel sideways overshot
    /// (stroke 1.21x the names'), so they get a third pass up instead.
    var handFigureBold: (offset: CGFloat, up: Bool) {
        switch self {
        case .alpine: (handFauxBold, true)
        default: (handFauxBold, false)
        }
    }

    /// Letter spacing for digit runs in handwritten lines, as a share of the hand's size
    /// (``Typo/handText``). Patrick Hand's figures are narrow and tightly fitted ("8-9-5 almost
    /// touch; the comma crowds the 1", review c9), so Riviera opens them a little.
    var handFigureTracking: CGFloat {
        switch self {
        case .riviera: 0.05
        default: 0
        }
    }

    /// Logbook row padding (top, bottom), pt, so every hand keeps classic's 75 pt row pitch and
    /// sets its last line's baseline the same 14.5 pt above the rule (measured on snapshots).
    var logRowInsets: (top: CGFloat, bottom: CGFloat) {
        switch self {
        case .classic: (9, 9)
        case .fieldbook: (11.5, 6.5)
        case .riviera: (11, 10)
        case .alpine: (21, 9)
        case .trailhead: (22, 12)
        }
    }

    /// Size factor that matches each hand's x-height to Caveat's (Caveat runs small).
    var handScale: CGFloat {
        switch self {
        case .classic: 1
        case .fieldbook: 0.8
        case .riviera: 0.9
        // Handlee's x-height is 0.493 em (Itim 0.441 at 0.8): 0.75 sets it a touch larger
        // than Itim was, and the longest note still fits.
        case .alpine: 0.75
        // Mali is wide: 0.7 is the largest size at which the longest sample note fits the column.
        case .trailhead: 0.7
        }
    }
}
