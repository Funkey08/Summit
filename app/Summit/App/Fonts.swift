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
    case classic, fieldbook, riviera, alpine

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
        }
    }

    /// Plain names of the two faces, for Settings and VoiceOver.
    var faces: String {
        switch self {
        case .classic: "Avenir Next Condensed with Caveat"
        case .fieldbook: "Bebas Neue with Kalam"
        case .riviera: "Limelight with Patrick Hand"
        case .alpine: "Playfair Display SC with Shadows Into Light Two"
        }
    }

    /// PostScript name of the title face (nil = Avenir Next Condensed with the asked weight).
    var titleFace: String? {
        switch self {
        case .classic: nil
        case .fieldbook: "BebasNeue-Regular"
        case .riviera: "Limelight-Regular"
        case .alpine: "PlayfairDisplaySC-Bold"
        }
    }

    /// Size factor that gives each title face about the cap height and width of the classic one.
    var titleScale: CGFloat {
        switch self {
        case .classic: 1
        case .fieldbook: 1.08
        case .riviera: 0.88
        case .alpine: 0.86
        }
    }

    /// Letter spacing for titles, as a share of the size.
    var titleTracking: CGFloat {
        switch self {
        case .fieldbook: 0.03
        case .alpine: 0.02
        default: 0
        }
    }

    /// PostScript name of the hand for a weight.
    func handFace(bold: Bool) -> String {
        switch self {
        case .classic: Fonts.handFamily
        case .fieldbook: bold ? "Kalam-Bold" : "Kalam-Regular"
        case .riviera: "PatrickHand-Regular"
        case .alpine: "ShadowsIntoLightTwo-Regular"
        }
    }

    /// Size factor that matches each hand's x-height to Caveat's (Caveat runs small).
    var handScale: CGFloat {
        switch self {
        case .classic: 1
        case .fieldbook: 0.8
        case .riviera: 0.9
        case .alpine: 0.86
        }
    }
}
