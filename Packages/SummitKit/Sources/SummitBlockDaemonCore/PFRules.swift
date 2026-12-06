import Foundation

/// IP address checks (inet_pton), used to accept only real addresses from
/// resolver output before they reach a pf rule.
public enum IPAddress {
    public static func isIPv4(_ s: String) -> Bool {
        guard s.utf8.count <= 15 else { return false }
        var a = in_addr()
        return s.withCString { inet_pton(AF_INET, $0, &a) } == 1
    }

    public static func isIPv6(_ s: String) -> Bool {
        guard s.utf8.count <= 45, !s.contains("%") else { return false }
        var a = in6_addr()
        return s.withCString { inet_pton(AF_INET6, $0, &a) } == 1
    }

    /// Addresses that must never be blocked by pf: unspecified, loopback,
    /// link-local and private ranges (a sinkholed or split-horizon answer).
    public static func isBlockable(_ s: String) -> Bool {
        if isIPv4(s) {
            let p = s.split(separator: ".").compactMap { Int($0) }
            guard p.count == 4 else { return false }
            if p[0] == 0 || p[0] == 127 || p[0] == 10 || p[0] >= 224 { return false }
            if p[0] == 169 && p[1] == 254 { return false }
            if p[0] == 172 && (16...31).contains(p[1]) { return false }
            if p[0] == 192 && p[1] == 168 { return false }
            if p[0] == 100 && (64...127).contains(p[1]) { return false }
            return true
        }
        if isIPv6(s) {
            let l = s.lowercased()
            if l == "::" || l == "::1" { return false }
            if l.hasPrefix("fe8") || l.hasPrefix("fe9") || l.hasPrefix("fea") || l.hasPrefix("feb") { return false }
            if l.hasPrefix("fc") || l.hasPrefix("fd") || l.hasPrefix("ff") { return false }
            if l.hasPrefix("::ffff:") { return false }
            return true
        }
        return false
    }
}

/// Rendering of Summit's pf anchor and of the include lines in /etc/pf.conf.
public enum PFRules {
    /// The anchor file: a table of the blocked sites' addresses and rules that
    /// refuse outgoing traffic to them (TCP gets a reset, UDP an ICMP
    /// unreachable, so browsers fail fast rather than hang). With no addresses
    /// the file holds comments only, which loads as an empty ruleset.
    public static func anchorRules(addresses: [String]) -> String {
        let v4 = Array(Set(addresses.filter(IPAddress.isIPv4))).sorted()
        let v6 = Array(Set(addresses.filter(IPAddress.isIPv6))).sorted()
        var s = "# Managed by summit-blockd. Empty when no climb is active.\n"
        let all = v4 + v6
        guard !all.isEmpty else { return s }
        s += "table <\(HelperConstants.tableName)> const { \(all.joined(separator: ", ")) }\n"
        s += "block return out quick inet from any to <\(HelperConstants.tableName)>\n"
        s += "block return out quick inet6 from any to <\(HelperConstants.tableName)>\n"
        return s
    }

    public static let confSection = MarkedSection(
        beginPrefix: "# >>> summit-blockd begin",
        beginJoinedPrefix: "# >>> summit-blockd begin (newline added)",
        beginNote: ": Summit's website-blocking anchor, removed on uninstall",
        endLine: "# <<< summit-blockd end",
        orphanLinePrefixes: ["anchor \"\(HelperConstants.anchorName)\"", "load anchor \"\(HelperConstants.anchorName)\""]
    )

    /// The two pf.conf lines that hook the anchor into the main ruleset.
    public static func includeLines(anchorFile: URL) -> [String] {
        let path = anchorFile.path
        precondition(!path.contains("\"") && !path.contains("\n"), "anchor path must not contain quotes or newlines")
        return [
            "anchor \"\(HelperConstants.anchorName)\"",
            "load anchor \"\(HelperConstants.anchorName)\" from \"\(path)\"",
        ]
    }

    /// pf.conf with the include lines present exactly once (idempotent).
    public static func installInclude(into conf: Data, anchorFile: URL) -> Data {
        confSection.replace(in: conf, body: includeLines(anchorFile: anchorFile))
    }

    /// True when pf.conf still names Summit's anchor (marked section or a stray line).
    public static func referencesAnchor(_ conf: Data) -> Bool {
        String(decoding: conf, as: UTF8.self).contains("\"\(HelperConstants.anchorName)\"")
    }

    /// pf.conf with the include lines removed, everything else untouched.
    public static func removeInclude(from conf: Data) -> Data { confSection.strip(conf) }
}

/// A command run as an argument array (never through a shell).
public struct Command: Sendable, Equatable, CustomStringConvertible {
    public var executable: String
    public var arguments: [String]
    public init(_ executable: String, _ arguments: [String]) { self.executable = executable; self.arguments = arguments }
    public var description: String { ([executable] + arguments).joined(separator: " ") }
}

/// The system commands the helper runs.
public enum SystemCommands {
    public static let pfctl = "/sbin/pfctl"
    public static let dscacheutil = "/usr/bin/dscacheutil"
    public static let killall = "/usr/bin/killall"
    public static let dig = "/usr/bin/dig"

    /// Empties the system DNS cache so a new hosts entry takes effect at once.
    public static let flushDNS: [Command] = [
        Command(dscacheutil, ["-flushcache"]),
        Command(killall, ["-HUP", "mDNSResponder"]),
    ]

    public static func loadAnchor(file: URL) -> Command {
        Command(pfctl, ["-a", HelperConstants.anchorName, "-f", file.path])
    }

    public static let flushAnchor = Command(pfctl, ["-a", HelperConstants.anchorName, "-F", "all"])

    public static func reloadMainRuleset(conf: URL) -> Command { Command(pfctl, ["-f", conf.path]) }

    /// Enables pf with a reference (macOS `pfctl -E`); the token is released with ``releasePF(token:)``.
    public static let enablePF = Command(pfctl, ["-E"])

    /// pf status ("Status: Enabled ..." on stdout).
    public static let pfInfo = Command(pfctl, ["-s", "info"])

    public static func releasePF(token: String) -> Command { Command(pfctl, ["-X", token]) }

    /// The main ruleset's anchors (`pfctl -s Anchors`), to check ours is still hooked in.
    public static let showAnchors = Command(pfctl, ["-s", "Anchors"])

    /// pf's state table (`pfctl -s states`), to kill connections only where some exist.
    public static let showStates = Command(pfctl, ["-s", "states"])

    /// The addresses that appear in `pfctl -s states` output
    /// (`ALL tcp 192.168.1.2:50000 -> 157.240.1.35:443 ...`, IPv6 as `addr[port]`).
    public static func parseStateAddresses(_ output: String) -> Set<String> {
        var out = Set<String>()
        for token in output.split(whereSeparator: { $0 == " " || $0 == "\t" || $0.isNewline }) {
            var t = String(token)
            if let b = t.firstIndex(of: "[") { t = String(t[..<b]) }
            if IPAddress.isIPv4(t) || IPAddress.isIPv6(t) { out.insert(t); continue }
            // IPv4 with a port: a.b.c.d:port
            if let colon = t.lastIndex(of: ":"), t.filter({ $0 == ":" }).count == 1 {
                let host = String(t[..<colon])
                if IPAddress.isIPv4(host) { out.insert(host) }
            }
        }
        return out
    }

    /// Kills open connections to `address`, so already-open tabs stop too.
    public static func killStates(to address: String) -> Command {
        Command(pfctl, ["-k", IPAddress.isIPv6(address) ? "::/0" : "0.0.0.0/0", "-k", address])
    }

    /// The token printed by `pfctl -E` ("Token : 1234").
    public static func parseToken(_ output: String) -> String? {
        for line in output.split(whereSeparator: \.isNewline) {
            let parts = line.split(separator: ":", maxSplits: 1)
            guard parts.count == 2, parts[0].trimmingCharacters(in: .whitespaces) == "Token" else { continue }
            let token = parts[1].trimmingCharacters(in: .whitespaces)
            if !token.isEmpty, token.allSatisfy(\.isNumber) { return token }
        }
        return nil
    }
}
