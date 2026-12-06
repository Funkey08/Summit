import AppKit
import SwiftUI

/// A website's mark from assets/sites/<domain>.svg, on a white tile; a
/// monogram tile (stable colour per domain) while the asset is missing.
struct SiteLogoView: View {
    var domain: String
    var name: String
    var size: CGFloat = 28
    /// Draw the mark in the site's brand colour (the SVG's `data-color`) instead of black.
    var brandColor = false

    var body: some View {
        let img = BundledSVG.image(folder: "sites", name: domain)
        let tint = brandColor ? BundledSVG.brandColor(folder: "sites", name: domain).map { Color(hex: $0) } : nil
        ZStack {
            RoundedRectangle(cornerRadius: size * 0.26, style: .continuous)
                .fill(img == nil ? monogramTint : Color.white)
            if let img {
                Image(nsImage: img)
                    .resizable()
                    .renderingMode(tint == nil ? .original : .template)
                    .interpolation(.high)
                    .aspectRatio(contentMode: .fit)
                    .foregroundStyle(tint ?? .black)
                    .padding(size * 0.16)
            } else {
                Text(monogram)
                    .font(Typo.body(size * 0.46, .bold))
                    .foregroundStyle(.white)
            }
        }
        .frame(width: size, height: size)
        .overlay(
            RoundedRectangle(cornerRadius: size * 0.26, style: .continuous)
                .strokeBorder(Color.black.opacity(0.08), lineWidth: 0.8)
        )
        .accessibilityHidden(true)
    }

    private var monogram: String {
        let letters = name.filter { $0.isLetter || $0.isNumber }
        return letters.first.map { String($0).uppercased() } ?? "•"
    }

    /// A muted poster colour picked by the domain's hash (stable across launches).
    private var monogramTint: Color {
        let inks: [UInt32] = [0x53727F, 0x714D70, 0x3E4A5E, 0xA6677B, 0x5C6886, 0x6F5C80, 0x2F5B4D, 0x8A6A4F]
        var h: UInt32 = 2166136261
        for b in domain.utf8 { h = (h ^ UInt32(b)) &* 16777619 }
        return Color(hex: inks[Int(h % UInt32(inks.count))])
    }
}

/// An app's tile on the Rules page: its real icon when installed, else a monogram.
struct AppIconView: View {
    var bundleID: String
    var name: String
    var size: CGFloat = 28

    var body: some View {
        if let url = NSWorkspace.shared.urlForApplication(withBundleIdentifier: bundleID) {
            Image(nsImage: NSWorkspace.shared.icon(forFile: url.path))
                .resizable()
                .frame(width: size, height: size)
                .accessibilityHidden(true)
        } else {
            SiteLogoView(domain: bundleID, name: name, size: size)
                .opacity(0.85)
        }
    }
}
