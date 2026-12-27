import AppKit
import SwiftUI

/// Loads SVG files bundled as folder references (assets/flags, assets/sites)
/// through NSImage, which renders SVG natively on current macOS. Cached; a
/// missing file is remembered as missing.
@MainActor
enum BundledSVG {
    private static var cache: [String: NSImage] = [:]
    private static var missing: Set<String> = []

    /// The image `<folder>/<name>.svg` in the app's resources, if present.
    static func image(folder: String, name: String) -> NSImage? {
        let key = folder + "/" + name
        if let hit = cache[key] { return hit }
        if missing.contains(key) { return nil }
        guard let dir = Bundle.main.resourceURL?.appendingPathComponent(folder, isDirectory: true) else { return nil }
        let url = dir.appendingPathComponent(name + ".svg")
        guard FileManager.default.fileExists(atPath: url.path), let img = NSImage(contentsOf: url), img.size.width > 0 else {
            missing.insert(key)
            return nil
        }
        cache[key] = img
        return img
    }

    /// The `data-color` brand colour (0xRRGGBB) of `<folder>/<name>.svg`, if it declares one.
    static func brandColor(folder: String, name: String) -> UInt32? {
        guard let url = Bundle.main.resourceURL?.appendingPathComponent(folder).appendingPathComponent(name + ".svg"),
              let text = try? String(contentsOf: url, encoding: .utf8),
              let r = text.range(of: ##"data-color="#([0-9A-Fa-f]{6})""##, options: .regularExpression) else { return nil }
        return UInt32(text[r].dropFirst(13).prefix(6), radix: 16)
    }
}

/// A clean, flat, rectangular country flag from assets/flags/<cc>.svg; a
/// neutral rounded rectangle while the asset is missing. Never emoji.
struct FlagView: View {
    var code: String?
    var height: CGFloat = 12

    /// The flag's drawn width at `height` (for layouts that measure a line before drawing it).
    static func width(code: String?, height: CGFloat) -> CGFloat {
        let img = code.flatMap { c in
            BundledSVG.image(folder: "flags", name: c.lowercased()) ?? BundledSVG.image(folder: "flags", name: c.uppercased())
        }
        return height * (img.map { $0.size.width / max(1, $0.size.height) } ?? 1.5)
    }

    var body: some View {
        let img = code.flatMap { c in
            BundledSVG.image(folder: "flags", name: c.lowercased()) ?? BundledSVG.image(folder: "flags", name: c.uppercased())
        }
        let aspect = img.map { $0.size.width / max(1, $0.size.height) } ?? 1.5
        Group {
            if let img {
                Image(nsImage: img)
                    .resizable()
                    .interpolation(.high)
            } else {
                Palette.land.opacity(0.9)
            }
        }
        .frame(width: height * aspect, height: height)
        .clipShape(RoundedRectangle(cornerRadius: max(1, height * 0.12), style: .continuous))
        .overlay(
            RoundedRectangle(cornerRadius: max(1, height * 0.12), style: .continuous)
                .strokeBorder(Color.black.opacity(0.14), lineWidth: 0.6)
        )
        .accessibilityHidden(true)
    }
}

/// The flag printed on a poster kicker line, before the country: the kicker's cap height tall
/// (12 pt Avenir Next Demi Bold caps = 8.5 pt), its foot on the text baseline. Decorative.
struct KickerFlag: View {
    var code: String?
    static let height: CGFloat = 8.5
    static let gap: CGFloat = 7
    /// The room the flag takes on the line (flag + gap), 0 when the peak has no flag.
    static func room(_ code: String?) -> CGFloat {
        guard let code, !code.isEmpty else { return 0 }
        return FlagView.width(code: code, height: height) + gap
    }

    var body: some View {
        FlagView(code: code, height: Self.height)
            .alignmentGuide(.firstTextBaseline) { d in d[.bottom] }
            .accessibilityHidden(true)
    }
}
