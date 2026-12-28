import SwiftUI

/// The app's colour tokens (Expedition and Atlas looks, design/concepts/polish-v1).
/// Views use these names only, so a later theme (pixel art) can swap the set.
enum Palette {
    /// Print ink: headings and body on paper.
    static let ink = Color(hex: 0x22252B)
    /// Slightly softer ink, used on the Atlas.
    static let ink2 = Color(hex: 0x2B2F3A)
    /// Secondary labels.
    static let muted = Color(hex: 0x6B6F78)
    /// Secondary labels printed straight on the sand sheet (muted is 4.1:1 there; this is 4.8:1).
    static let mutedOnSand = Color(hex: 0x5E626B)
    /// Accent for small type on paper (accentDeep is 3.3:1 there; this is 4.9:1).
    static let accentInk = Color(hex: 0xB8431C)
    /// The paper card.
    static let paper = Color(hex: 0xF7F3EA)
    /// Panels on the Atlas.
    static let panel = Color(hex: 0xF8F4EA)
    /// The Atlas sheet.
    static let sand = Color(hex: 0xEFE8D8)
    /// Land dots and hairlines on the Atlas.
    static let land = Color(hex: 0xD6CBB3)
    static let graticule = Color(hex: 0xE2D9C4)
    /// Rules between rows on paper.
    static let rule = Color(hex: 0xDDD5C4)
    /// The one accent: walked trail, hiker, chosen things, the permit tag.
    static let accent = Color(hex: 0xFF6B3D)
    static let accentDeep = Color(hex: 0xE8562A)
    /// Handwriting ink (logbook only).
    static let pen = Color(hex: 0x27457A)
    /// The desk behind paper (permit, logbook).
    static let kraft = Color(hex: 0xC9B28E)
    static let kraftDeep = Color(hex: 0xB49C77)
    /// Translucent dark pill on top of scenes.
    static let glass = Color(red: 20 / 255, green: 22 / 255, blue: 30 / 255).opacity(0.58)
    /// Offset paper shadow (no blur).
    static let shadow = Color.black.opacity(0.16)
    static let good = Color(hex: 0x3E7D5A)
}

extension Color {
    /// A colour from 0xRRGGBB.
    init(hex: UInt32, opacity: Double = 1) {
        self.init(.sRGB,
                  red: Double((hex >> 16) & 0xFF) / 255,
                  green: Double((hex >> 8) & 0xFF) / 255,
                  blue: Double(hex & 0xFF) / 255,
                  opacity: opacity)
    }

    /// A colour from "#rrggbb" (nil when malformed).
    init?(css: String) {
        var s = css.trimmingCharacters(in: .whitespaces)
        if s.hasPrefix("#") { s.removeFirst() }
        if s.count == 3 { s = s.map { "\($0)\($0)" }.joined() }
        guard s.count == 6, let v = UInt32(s, radix: 16) else { return nil }
        self.init(hex: v)
    }
}

/// Linear RGB mix for placeholder art (the real theme blends in OKLab).
struct RGB: Hashable, Sendable {
    var r: Double, g: Double, b: Double

    init(_ hex: UInt32) {
        r = Double((hex >> 16) & 0xFF) / 255
        g = Double((hex >> 8) & 0xFF) / 255
        b = Double(hex & 0xFF) / 255
    }

    init(r: Double, g: Double, b: Double) { self.r = r; self.g = g; self.b = b }

    func mixed(_ o: RGB, _ t: Double) -> RGB {
        RGB(r: r + (o.r - r) * t, g: g + (o.g - g) * t, b: b + (o.b - b) * t)
    }

    var color: Color { Color(.sRGB, red: r, green: g, blue: b, opacity: 1) }
}
