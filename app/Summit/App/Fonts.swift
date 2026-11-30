import CoreText
import Foundation

/// Registers the bundled handwriting face (Caveat, SIL OFL; extension/lib/fonts)
/// for this process. CoreText reads the WOFF2 file directly.
enum Fonts {
    /// The family name SwiftUI asks for.
    static let handFamily = "Caveat"

    private static var registered = false

    static func registerBundled() {
        guard !registered else { return }
        registered = true
        guard let url = Bundle.main.url(forResource: "caveat", withExtension: "woff2") else { return }
        CTFontManagerRegisterFontsForURL(url as CFURL, .process, nil)
    }
}
