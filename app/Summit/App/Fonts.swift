import CoreText
import Foundation

/// Registers the bundled handwriting face (Caveat, SIL OFL; extension/lib/fonts)
/// for this process. CoreText reads the WOFF2 file directly.
enum Fonts {
    /// The family name SwiftUI asks for.
    static let handFamily = "Caveat"
    /// Poster lettering (Bebas Neue, SIL OFL, Resources/Fonts): the Expedition's peak name.
    static let posterFamily = "Bebas Neue"
    /// A felt-tip hand (Kalam, SIL OFL, Resources/Fonts) for the Expedition's luggage tag.
    static let tagHandFamily = "Kalam"

    private static var registered = false

    static func registerBundled() {
        guard !registered else { return }
        registered = true
        for (name, ext) in [("caveat", "woff2"), ("BebasNeue-Regular", "ttf"), ("Kalam-Regular", "ttf"),
                          ("SummitFieldFigures-Regular", "ttf")] {
            guard let url = Bundle.main.url(forResource: name, withExtension: ext) else { continue }
            CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
        }
    }
}
