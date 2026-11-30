import CoreGraphics
import Foundation

/// A parsed SVG path `d` attribute: absolute and relative M/L/H/V/C/S/Q/T/A/Z,
/// implicit command repetition, compact number syntax (`1-2`, `.5.5`, `1e-3`).
public enum SVGPath {
    /// Why a path string could not be parsed.
    public enum ParseError: Error, Equatable, Sendable {
        /// A character that is neither a command nor part of a number, at a UTF-8 offset.
        case unexpectedCharacter(Character, offset: Int)
        /// A command ran out of numbers.
        case missingNumbers(command: Character)
        /// Numbers before the first command.
        case missingMoveTo
    }

    /// Parses `d` into a `CGPath` (y down, as in the SVG).
    public static func parse(_ d: String) throws -> CGPath {
        let path = CGMutablePath()
        try parse(d, into: path)
        return path.copy() ?? path
    }

    /// Parses `d` and appends its subpaths to `path`.
    public static func parse(_ d: String, into path: CGMutablePath) throws {
        var scanner = Scanner(Array(d.utf8))
        var cmd: UInt8 = 0
        var current = CGPoint.zero
        var start = CGPoint.zero
        var lastControl: CGPoint?    // for S/T reflection
        var lastWasCubic = false
        var lastWasQuad = false
        var open = false

        while true {
            scanner.skipSeparators()
            guard let c = scanner.peek() else { break }
            if Scanner.isCommand(c) {
                if cmd == 0 && c != UInt8(ascii: "M") && c != UInt8(ascii: "m") { throw ParseError.missingMoveTo }
                cmd = c
                scanner.index += 1
                if c == UInt8(ascii: "Z") || c == UInt8(ascii: "z") {
                    if open { path.closeSubpath() }
                    open = false
                    current = start
                    lastWasCubic = false
                    lastWasQuad = false
                    continue
                }
            } else if !Scanner.isNumberStart(c) {
                throw ParseError.unexpectedCharacter(Character(UnicodeScalar(c)), offset: scanner.index)
            } else if cmd == 0 {
                throw ParseError.missingMoveTo
            } else if cmd == UInt8(ascii: "Z") || cmd == UInt8(ascii: "z") {
                throw ParseError.unexpectedCharacter(Character(UnicodeScalar(c)), offset: scanner.index)
            }
            let rel = cmd >= UInt8(ascii: "a")
            let upper = rel ? cmd - 32 : cmd
            func num() throws -> CGFloat {
                guard let v = scanner.number() else { throw ParseError.missingNumbers(command: Character(UnicodeScalar(cmd))) }
                return CGFloat(v)
            }
            func pt() throws -> CGPoint {
                let x = try num()
                let y = try num()
                return rel ? CGPoint(x: current.x + x, y: current.y + y) : CGPoint(x: x, y: y)
            }
            var cubic = false
            var quad = false
            switch upper {
            case UInt8(ascii: "M"):
                let p = try pt()
                path.move(to: p)
                current = p
                start = p
                open = true
                cmd = rel ? UInt8(ascii: "l") : UInt8(ascii: "L")   // further pairs are line-tos
            case UInt8(ascii: "L"):
                let p = try pt()
                path.addLine(to: p)
                current = p
            case UInt8(ascii: "H"):
                let x = try num()
                let p = CGPoint(x: rel ? current.x + x : x, y: current.y)
                path.addLine(to: p)
                current = p
            case UInt8(ascii: "V"):
                let y = try num()
                let p = CGPoint(x: current.x, y: rel ? current.y + y : y)
                path.addLine(to: p)
                current = p
            case UInt8(ascii: "C"):
                let c1 = try pt()
                let c2 = try pt()
                let p = try pt()
                path.addCurve(to: p, control1: c1, control2: c2)
                lastControl = c2
                current = p
                cubic = true
            case UInt8(ascii: "S"):
                let c1 = lastWasCubic && lastControl != nil
                    ? CGPoint(x: 2 * current.x - lastControl!.x, y: 2 * current.y - lastControl!.y) : current
                let c2 = try pt()
                let p = try pt()
                path.addCurve(to: p, control1: c1, control2: c2)
                lastControl = c2
                current = p
                cubic = true
            case UInt8(ascii: "Q"):
                let c = try pt()
                let p = try pt()
                path.addQuadCurve(to: p, control: c)
                lastControl = c
                current = p
                quad = true
            case UInt8(ascii: "T"):
                let c = lastWasQuad && lastControl != nil
                    ? CGPoint(x: 2 * current.x - lastControl!.x, y: 2 * current.y - lastControl!.y) : current
                let p = try pt()
                path.addQuadCurve(to: p, control: c)
                lastControl = c
                current = p
                quad = true
            case UInt8(ascii: "A"):
                let rx = abs(try num())
                let ry = abs(try num())
                let rot = try num()
                guard let large = scanner.flag(), let sweep = scanner.flag() else {
                    throw ParseError.missingNumbers(command: Character(UnicodeScalar(cmd)))
                }
                let p = try pt()
                addArc(path, from: current, to: p, rx: rx, ry: ry, rotation: rot, large: large, sweep: sweep)
                current = p
            default:
                throw ParseError.unexpectedCharacter(Character(UnicodeScalar(cmd)), offset: scanner.index)
            }
            lastWasCubic = cubic
            lastWasQuad = quad
        }
    }

    /// SVG elliptical arc (endpoint parameterisation) as cubic Béziers.
    static func addArc(_ path: CGMutablePath, from p0: CGPoint, to p1: CGPoint, rx rx0: CGFloat, ry ry0: CGFloat,
                       rotation: CGFloat, large: Bool, sweep: Bool) {
        if p0 == p1 { return }
        if rx0 == 0 || ry0 == 0 { path.addLine(to: p1); return }
        let phi = rotation * .pi / 180
        let cosP = cos(phi), sinP = sin(phi)
        let dx = (p0.x - p1.x) / 2, dy = (p0.y - p1.y) / 2
        let x1 = cosP * dx + sinP * dy
        let y1 = -sinP * dx + cosP * dy
        var rx = rx0, ry = ry0
        let lambda = (x1 * x1) / (rx * rx) + (y1 * y1) / (ry * ry)
        if lambda > 1 { rx *= sqrt(lambda); ry *= sqrt(lambda) }
        let num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
        let den = rx * rx * y1 * y1 + ry * ry * x1 * x1
        var coef = sqrt(max(0, num / den))
        if large == sweep { coef = -coef }
        let cxp = coef * rx * y1 / ry
        let cyp = -coef * ry * x1 / rx
        let cx = cosP * cxp - sinP * cyp + (p0.x + p1.x) / 2
        let cy = sinP * cxp + cosP * cyp + (p0.y + p1.y) / 2
        func angle(_ ux: CGFloat, _ uy: CGFloat, _ vx: CGFloat, _ vy: CGFloat) -> CGFloat {
            let a = atan2(ux * vy - uy * vx, ux * vx + uy * vy)
            return a
        }
        let t1 = angle(1, 0, (x1 - cxp) / rx, (y1 - cyp) / ry)
        var dt = angle((x1 - cxp) / rx, (y1 - cyp) / ry, (-x1 - cxp) / rx, (-y1 - cyp) / ry)
        if !sweep && dt > 0 { dt -= 2 * .pi }
        if sweep && dt < 0 { dt += 2 * .pi }
        let segs = max(1, Int(ceil(abs(dt) / (.pi / 2))))
        let step = dt / CGFloat(segs)
        let k = 4 / 3 * tan(step / 4)
        var t = t1
        func point(_ a: CGFloat) -> CGPoint {
            let ex = rx * cos(a), ey = ry * sin(a)
            return CGPoint(x: cx + cosP * ex - sinP * ey, y: cy + sinP * ex + cosP * ey)
        }
        func deriv(_ a: CGFloat) -> CGPoint {
            let ex = -rx * sin(a), ey = ry * cos(a)
            return CGPoint(x: cosP * ex - sinP * ey, y: sinP * ex + cosP * ey)
        }
        for _ in 0..<segs {
            let a = point(t), b = point(t + step)
            let da = deriv(t), db = deriv(t + step)
            path.addCurve(to: b, control1: CGPoint(x: a.x + k * da.x, y: a.y + k * da.y),
                          control2: CGPoint(x: b.x - k * db.x, y: b.y - k * db.y))
            t += step
        }
    }

    struct Scanner {
        var bytes: [UInt8]
        var index = 0
        init(_ bytes: [UInt8]) { self.bytes = bytes }

        func peek() -> UInt8? { index < bytes.count ? bytes[index] : nil }

        static func isCommand(_ c: UInt8) -> Bool {
            switch c {
            case UInt8(ascii: "M"), UInt8(ascii: "m"), UInt8(ascii: "L"), UInt8(ascii: "l"), UInt8(ascii: "H"), UInt8(ascii: "h"),
                 UInt8(ascii: "V"), UInt8(ascii: "v"), UInt8(ascii: "C"), UInt8(ascii: "c"), UInt8(ascii: "S"), UInt8(ascii: "s"),
                 UInt8(ascii: "Q"), UInt8(ascii: "q"), UInt8(ascii: "T"), UInt8(ascii: "t"), UInt8(ascii: "A"), UInt8(ascii: "a"),
                 UInt8(ascii: "Z"), UInt8(ascii: "z"):
                return true
            default: return false
            }
        }

        static func isNumberStart(_ c: UInt8) -> Bool {
            (c >= UInt8(ascii: "0") && c <= UInt8(ascii: "9")) || c == UInt8(ascii: "-") || c == UInt8(ascii: "+") || c == UInt8(ascii: ".")
        }

        mutating func skipSeparators() {
            while let c = peek(), c == 32 || c == 9 || c == 10 || c == 13 || c == UInt8(ascii: ",") { index += 1 }
        }

        /// An arc flag: a single 0 or 1 (may be written without separators).
        mutating func flag() -> Bool? {
            skipSeparators()
            guard let c = peek() else { return nil }
            if c == UInt8(ascii: "0") { index += 1; return false }
            if c == UInt8(ascii: "1") { index += 1; return true }
            return nil
        }

        mutating func number() -> Double? {
            skipSeparators()
            let begin = index
            if let c = peek(), c == UInt8(ascii: "-") || c == UInt8(ascii: "+") { index += 1 }
            var digits = 0
            while let c = peek(), c >= UInt8(ascii: "0") && c <= UInt8(ascii: "9") { index += 1; digits += 1 }
            if let c = peek(), c == UInt8(ascii: ".") {
                index += 1
                while let c = peek(), c >= UInt8(ascii: "0") && c <= UInt8(ascii: "9") { index += 1; digits += 1 }
            }
            guard digits > 0 else { index = begin; return nil }
            if let c = peek(), c == UInt8(ascii: "e") || c == UInt8(ascii: "E") {
                let save = index
                index += 1
                if let s = peek(), s == UInt8(ascii: "-") || s == UInt8(ascii: "+") { index += 1 }
                var expDigits = 0
                while let c = peek(), c >= UInt8(ascii: "0") && c <= UInt8(ascii: "9") { index += 1; expDigits += 1 }
                if expDigits == 0 { index = save }
            }
            return Double(String(decoding: bytes[begin..<index], as: UTF8.self))
        }
    }
}
