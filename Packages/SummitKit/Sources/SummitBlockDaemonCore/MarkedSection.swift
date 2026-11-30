import Foundation

/// A block of lines owned by Summit inside a system text file (/etc/hosts,
/// /etc/pf.conf), fenced by marker comments. Everything outside the markers is
/// preserved byte for byte: `strip(append(x)) == x` for any `x` without markers.
///
/// Works on raw bytes, so files with CRLF line ends, odd encodings or no final
/// newline survive untouched.
public struct MarkedSection: Sendable {
    /// The begin line starts with this text.
    public var beginPrefix: String
    /// Begin line used when the file did not end with a newline and one had to
    /// be added before the section; stripping removes that newline again.
    public var beginJoinedPrefix: String
    /// Text after the begin prefix (a human note).
    public var beginNote: String
    public var endLine: String
    /// Lines that belong to an orphaned section (a begin marker without its end
    /// marker, from a crash mid-write) and are removed with it.
    public var orphanLinePrefixes: [String]

    public init(beginPrefix: String, beginJoinedPrefix: String, beginNote: String, endLine: String, orphanLinePrefixes: [String]) {
        self.beginPrefix = beginPrefix; self.beginJoinedPrefix = beginJoinedPrefix; self.beginNote = beginNote
        self.endLine = endLine; self.orphanLinePrefixes = orphanLinePrefixes
    }

    /// True when the data holds at least one begin marker.
    public func contains(_ data: Data) -> Bool {
        lines(of: [UInt8](data)).contains { starts(lineText($0, in: [UInt8](data)), with: beginPrefix) }
    }

    /// The data with every Summit section removed.
    public func strip(_ data: Data) -> Data {
        let bytes = [UInt8](data)
        let ls = lines(of: bytes)
        var out: [UInt8] = []
        out.reserveCapacity(bytes.count)
        var i = 0
        while i < ls.count {
            let text = lineText(ls[i], in: bytes)
            guard starts(text, with: beginPrefix) else {
                out.append(contentsOf: bytes[ls[i]])
                i += 1
                continue
            }
            let joined = starts(text, with: beginJoinedPrefix)
            var j = i + 1
            var closed = false
            while j < ls.count {
                let t = lineText(ls[j], in: bytes)
                if t == Array(endLine.utf8) { closed = true; break }
                if starts(t, with: beginPrefix) { break }
                j += 1
            }
            var next: Int
            if closed {
                next = j + 1
            } else {
                // Orphaned begin marker: drop it and the generated lines after it only.
                next = i + 1
                while next < ls.count, orphanLinePrefixes.contains(where: { starts(lineText(ls[next], in: bytes), with: $0) }) {
                    next += 1
                }
            }
            if joined, next >= ls.count, out.last == 0x0A {
                out.removeLast()
            }
            i = next
        }
        return Data(out)
    }

    /// Strips any old section, then appends `body` lines inside fresh markers.
    /// An empty body leaves the file without a section.
    public func replace(in data: Data, body: [String]) -> Data {
        var out = [UInt8](strip(data))
        guard !body.isEmpty else { return Data(out) }
        let joined = !out.isEmpty && out.last != 0x0A
        if joined { out.append(0x0A) }
        var text = (joined ? beginJoinedPrefix : beginPrefix) + beginNote + "\n"
        for line in body { text += line + "\n" }
        text += endLine + "\n"
        out.append(contentsOf: Array(text.utf8))
        return Data(out)
    }

    // MARK: - Byte helpers

    /// Line ranges including their "\n" terminator (the last line may lack one).
    private func lines(of bytes: [UInt8]) -> [Range<Int>] {
        var out: [Range<Int>] = []
        var start = 0
        for (i, b) in bytes.enumerated() where b == 0x0A {
            out.append(start..<(i + 1))
            start = i + 1
        }
        if start < bytes.count { out.append(start..<bytes.count) }
        return out
    }

    /// A line's bytes without "\n" or "\r\n".
    private func lineText(_ r: Range<Int>, in bytes: [UInt8]) -> [UInt8] {
        var end = r.upperBound
        if end > r.lowerBound, bytes[end - 1] == 0x0A { end -= 1 }
        if end > r.lowerBound, bytes[end - 1] == 0x0D { end -= 1 }
        return Array(bytes[r.lowerBound..<end])
    }

    private func starts(_ line: [UInt8], with prefix: String) -> Bool {
        line.starts(with: Array(prefix.utf8))
    }
}

/// Summit's section of /etc/hosts: each blocked host name pointed at 0.0.0.0 and ::.
public enum HostsFile {
    public static let section = MarkedSection(
        beginPrefix: "# >>> summit-blockd begin",
        beginJoinedPrefix: "# >>> summit-blockd begin (newline added)",
        beginNote: ": managed by Summit, removed automatically when the climb ends",
        endLine: "# <<< summit-blockd end",
        orphanLinePrefixes: ["0.0.0.0 ", ":: "]
    )

    /// The hosts file with Summit's section set to `hostnames` (none: removed).
    /// Names that are not plain lower-case host names are skipped (defence in depth).
    public static func render(_ original: Data, hostnames: [String]) -> Data {
        section.replace(in: original, body: lines(for: hostnames))
    }

    /// The hosts file without Summit's section.
    public static func strip(_ data: Data) -> Data { section.strip(data) }

    public static func lines(for hostnames: [String]) -> [String] {
        hostnames.filter(RequestValidator.isHostCharset).flatMap { ["0.0.0.0 \($0)", ":: \($0)"] }
    }
}
