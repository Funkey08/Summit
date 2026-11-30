import CoreGraphics
import Foundation

/// One path of an asset: a material (`foliage`, `wall`, `roof`...) and a tone.
public struct AssetLayer: Sendable {
    /// What the path is made of; themes colour by material.
    public var material: String
    /// `base`, `lit`, `shade`, `line` or `glow`.
    public var tone: AssetTone
    /// The geometry in asset units (origin = anchor, y down).
    public var path: SendablePath
    /// Stroke width for `line` tones, in asset units.
    public var strokeWidth: CGFloat
}

/// The tone of an asset path.
public enum AssetTone: String, Sendable, Hashable, CaseIterable {
    case base, lit, shade, line, glow
}

/// An immutable `CGPath` that can cross concurrency domains (CGPath is immutable and thread-safe).
public struct SendablePath: @unchecked Sendable {
    public let cgPath: CGPath
    public init(_ path: CGPath) { cgPath = path }
}

/// A designed scenery asset (`assets/scenery/<kind>/<name>.svg`), see assets/scenery/README.md.
public struct SceneryAsset: Sendable, Identifiable {
    /// Library name: the relative path without `.svg`, e.g. `tree/maple-a`.
    public var name: String
    public var id: String { name }
    /// `data-kind`, e.g. `tree.maple`.
    public var kind: String
    /// The SVG viewBox in asset units.
    public var viewBox: CGRect
    /// `data-height-m`: the real height of the object in metres.
    public var heightM: Double
    /// True when `data-lighting="left"` (lit tones on the left); false for right.
    public var litFromLeft: Bool
    /// `data-anchor="top"`: the anchor is the top edge (hanging cloth).
    public var anchorTop: Bool
    /// `data-tip`: a named attachment point (pole tops), in asset units.
    public var tip: CGPoint?
    /// `data-species`, when given.
    public var species: String?
    /// `data-ref`, the real-world reference.
    public var reference: String?
    /// Every other `data-*` attribute of the root element.
    public var data: [String: String]
    /// Paths in drawing order.
    public var layers: [AssetLayer]

    /// The drawn height in asset units (the viewBox minus its 2-unit ground margin).
    public var unitHeight: CGFloat {
        anchorTop ? max(1, viewBox.height - 2) : max(1, -viewBox.minY - 2)
    }

    /// Asset units per metre of real height.
    public var unitsPerMetre: CGFloat { unitHeight / CGFloat(max(0.01, heightM)) }

    /// Real width in metres (from the viewBox).
    public var widthM: Double { Double(viewBox.width / unitsPerMetre) }

    /// Materials used by this asset, in first-use order.
    public var materials: [String] {
        var seen: [String] = []
        for l in layers where !seen.contains(l.material) { seen.append(l.material) }
        return seen
    }

    /// The base (silhouette) path of a material, if any.
    public func basePath(of material: String) -> CGPath? {
        let bases = layers.filter { $0.material == material && $0.tone == .base }
        if bases.count == 1 { return bases[0].path.cgPath }
        if bases.isEmpty { return nil }
        let p = CGMutablePath()
        for b in bases { p.addPath(b.path.cgPath) }
        return p
    }

    /// Errors raised while parsing an asset file.
    public enum ParseError: Error, Equatable {
        case noSVGElement
        case badViewBox(String)
        case missingHeight
        case badPath(String, String)
    }

    /// Parses an asset from its SVG text.
    public init(name: String, svg: String) throws {
        self.name = name
        guard let root = SVGMarkup.firstTag("svg", in: svg) else { throw ParseError.noSVGElement }
        let attrs = SVGMarkup.attributes(of: root)
        let vb = (attrs["viewBox"] ?? "").split(whereSeparator: { $0 == " " || $0 == "," || $0 == "\t" || $0 == "\n" }).compactMap { Double($0) }
        guard vb.count == 4, vb[2] > 0, vb[3] > 0 else { throw ParseError.badViewBox(attrs["viewBox"] ?? "") }
        viewBox = CGRect(x: vb[0], y: vb[1], width: vb[2], height: vb[3])
        guard let h = attrs["data-height-m"].flatMap(Double.init), h > 0 else { throw ParseError.missingHeight }
        heightM = h
        kind = attrs["data-kind"] ?? name.replacingOccurrences(of: "/", with: ".")
        litFromLeft = (attrs["data-lighting"] ?? "left") != "right"
        anchorTop = attrs["data-anchor"] == "top"
        if let t = attrs["data-tip"] {
            let v = t.split(whereSeparator: { $0 == " " || $0 == "," }).compactMap { Double($0) }
            tip = v.count == 2 ? CGPoint(x: v[0], y: v[1]) : nil
        } else {
            tip = nil
        }
        species = attrs["data-species"]
        reference = attrs["data-ref"]
        var data: [String: String] = [:]
        for (k, v) in attrs where k.hasPrefix("data-") { data[String(k.dropFirst(5))] = v }
        self.data = data
        var layers: [AssetLayer] = []
        for tag in SVGMarkup.tags("path", in: svg) {
            let a = SVGMarkup.attributes(of: tag)
            guard let d = a["d"] else { continue }
            let classes = (a["class"] ?? "").split(separator: " ").map(String.init)
            let material = classes.first ?? "misc"
            let tone = classes.dropFirst().compactMap { AssetTone(rawValue: $0) }.first ?? .base
            let path: CGPath
            do { path = try SVGPath.parse(d) } catch { throw ParseError.badPath(name, "\(error)") }
            let sw = a["stroke-width"].flatMap(Double.init) ?? 1
            layers.append(AssetLayer(material: material, tone: tone, path: SendablePath(path), strokeWidth: CGFloat(sw)))
        }
        self.layers = layers
    }
}

/// Minimal markup scanning for the asset files: tags and their attributes.
enum SVGMarkup {
    /// Every `<name ...>` opening tag (including self-closing), as raw text.
    static func tags(_ name: String, in text: String) -> [Substring] {
        var out: [Substring] = []
        var search = text.startIndex
        let open = "<" + name
        while let r = text.range(of: open, range: search..<text.endIndex) {
            // the tag name must end here
            let after = r.upperBound
            guard after < text.endIndex else { break }
            let next = text[after]
            guard next == " " || next == "\n" || next == "\t" || next == ">" || next == "/" else { search = after; continue }
            guard let close = text.range(of: ">", range: after..<text.endIndex) else { break }
            out.append(text[r.lowerBound..<close.upperBound])
            search = close.upperBound
        }
        return out
    }

    static func firstTag(_ name: String, in text: String) -> Substring? { tags(name, in: text).first }

    /// Attributes `key="value"` or `key='value'` of one tag.
    static func attributes(of tag: Substring) -> [String: String] {
        var out: [String: String] = [:]
        let chars = Array(tag)
        var i = 0
        // skip the tag name
        while i < chars.count, chars[i] != " " && chars[i] != "\n" && chars[i] != "\t" { i += 1 }
        while i < chars.count {
            while i < chars.count, chars[i] == " " || chars[i] == "\n" || chars[i] == "\t" || chars[i] == "\r" { i += 1 }
            let ks = i
            while i < chars.count, chars[i] != "=" && chars[i] != " " && chars[i] != ">" && chars[i] != "/" && chars[i] != "\n" { i += 1 }
            let key = String(chars[ks..<i])
            guard i < chars.count, chars[i] == "=" else { i += 1; continue }
            i += 1
            guard i < chars.count, chars[i] == "\"" || chars[i] == "'" else { continue }
            let q = chars[i]
            i += 1
            let vs = i
            while i < chars.count, chars[i] != q { i += 1 }
            if !key.isEmpty { out[key] = String(chars[vs..<min(i, chars.count)]) }
            i += 1
        }
        return out
    }
}
