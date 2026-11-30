import Foundation

/// Small helpers that reproduce JavaScript number and string semantics, so the
/// port gives the same answers as `extension/lib/*.js` bit for bit where it matters.
enum JS {
    /// `Math.round`: the nearest integer, ties toward +infinity.
    static func round(_ x: Double) -> Double {
        if !x.isFinite { return x }
        let f = x.rounded(.down)
        let r = x - f >= 0.5 ? f + 1 : f
        return r == 0 && x.sign == .minus ? -0.0 : r // -0.5...-0 rounds to -0
    }

    /// `ToUint32` (what `x >>> 0` does to a number).
    static func toUint32(_ x: Double) -> UInt32 {
        guard x.isFinite else { return 0 }
        var m = x.rounded(.towardZero).truncatingRemainder(dividingBy: 4_294_967_296)
        if m < 0 { m += 4_294_967_296 }
        return UInt32(m)
    }

    /// V8's `Math.hypot`: values normalised by the largest, Kahan-summed squares.
    static func hypot(_ a: Double, _ b: Double) -> Double {
        if a.isInfinite || b.isInfinite { return .infinity }
        if a.isNaN || b.isNaN { return .nan }
        let values = [Swift.abs(a), Swift.abs(b)]
        let maxValue = Swift.max(values[0], values[1])
        if maxValue == 0 { return 0 }
        var sum = 0.0
        var compensation = 0.0
        for v in values {
            let n = v / maxValue
            let summand = n * n - compensation
            let preliminary = sum + summand
            compensation = (preliminary - sum) - summand
            sum = preliminary
        }
        return sum.squareRoot() * maxValue
    }

    /// `Math.min(hi, Math.max(lo, v))`.
    static func clamp(_ v: Double, _ lo: Double, _ hi: Double) -> Double {
        Swift.min(hi, Swift.max(lo, v))
    }

    /// `String(number)`: the shortest round-trip digits in JavaScript's layout
    /// ("7", "3.7", "1e+21", "1e-7").
    static func string(_ x: Double) -> String {
        if x.isNaN { return "NaN" }
        if x.isInfinite { return x < 0 ? "-Infinity" : "Infinity" }
        if x == 0 { return "0" }
        if x == x.rounded(), Swift.abs(x) < 1e21 { return String(Int64(x)) }
        // Swift's description is also the shortest round-trip form; re-lay it out.
        var text = "\(Swift.abs(x))"
        var exp10 = 0
        if let e = text.firstIndex(where: { $0 == "e" || $0 == "E" }) {
            exp10 = Int(text[text.index(after: e)...]) ?? 0
            text = String(text[..<e])
        }
        let parts = text.split(separator: ".", omittingEmptySubsequences: false)
        let intPart = String(parts[0])
        let fracPart = parts.count > 1 ? String(parts[1]) : ""
        var digits = intPart + fracPart
        var n = intPart.count + exp10 // value = 0.digits * 10^n
        while digits.hasPrefix("0"), digits.count > 1 { digits.removeFirst(); n -= 1 }
        while digits.hasSuffix("0"), digits.count > 1 { digits.removeLast() }
        let k = digits.count
        var out: String
        if k <= n, n <= 21 {
            out = digits + String(repeating: "0", count: n - k)
        } else if n > 0, n <= 21 {
            let i = digits.index(digits.startIndex, offsetBy: n)
            out = String(digits[..<i]) + "." + String(digits[i...])
        } else if n > -6, n <= 0 {
            out = "0." + String(repeating: "0", count: -n) + digits
        } else {
            let e = n - 1
            let mantissa = k == 1 ? digits : String(digits.prefix(1)) + "." + String(digits.dropFirst())
            out = mantissa + "e" + (e < 0 ? "-" : "+") + String(Swift.abs(e))
        }
        return x < 0 ? "-" + out : out
    }

    /// `s.slice(0, n)` in UTF-16 code units. A surrogate pair cut in half
    /// becomes U+FFFD (Swift strings cannot hold a lone surrogate).
    static func prefixUTF16(_ s: String, _ n: Int) -> String {
        let units = s.utf16
        if units.count <= n { return s }
        return String(decoding: Array(units.prefix(n)), as: UTF16.self)
    }

    /// Characters matched by JavaScript's `\s` and stripped by `String.prototype.trim`.
    static func isWhitespace(_ u: Unicode.Scalar) -> Bool {
        switch u.value {
        case 0x09...0x0D, 0x20, 0xA0, 0x1680, 0x2000...0x200A, 0x2028, 0x2029, 0x202F, 0x205F, 0x3000, 0xFEFF:
            return true
        default:
            return false
        }
    }

    /// `String.prototype.trim`.
    static func trim(_ s: String) -> String {
        let scalars = Array(s.unicodeScalars)
        var lo = 0
        var hi = scalars.count
        while lo < hi, isWhitespace(scalars[lo]) { lo += 1 }
        while hi > lo, isWhitespace(scalars[hi - 1]) { hi -= 1 }
        var view = String.UnicodeScalarView()
        view.append(contentsOf: scalars[lo..<hi])
        return String(view)
    }

    /// A stable sort (JavaScript's `Array.prototype.sort` is stable).
    static func stableSorted<T>(_ list: [T], by less: (T, T) -> Double) -> [T] {
        list.enumerated().sorted { a, b in
            let c = less(a.element, b.element)
            if c != 0 && !c.isNaN { return c < 0 }
            return a.offset < b.offset
        }.map(\.element)
    }
}
