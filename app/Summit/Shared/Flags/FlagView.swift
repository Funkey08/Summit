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
}

/// A clean, flat, rectangular country flag from assets/flags/<cc>.svg; a
/// neutral rounded rectangle while the asset is missing. Never emoji.
struct FlagView: View {
    var code: String?
    var height: CGFloat = 12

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
