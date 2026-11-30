import Foundation

/// Address ranges of shared anycast CDNs. One address in these ranges serves
/// thousands of unrelated sites, so putting it in the pf table would cut off
/// far more than the blocked site. The helper leaves such addresses out of pf;
/// those sites are still blocked by the /etc/hosts entries.
///
/// Sources (fetched 2026-11-30): https://api.cloudflare.com/client/v4/ips and
/// https://api.fastly.com/public-ip-list.
public enum SharedCDN {
    public static let ranges: [String] = [
        // Cloudflare
        "173.245.48.0/20", "103.21.244.0/22", "103.22.200.0/22", "103.31.4.0/22", "141.101.64.0/18",
        "108.162.192.0/18", "190.93.240.0/20", "188.114.96.0/20", "197.234.240.0/22", "198.41.128.0/17",
        "162.158.0.0/15", "104.16.0.0/13", "104.24.0.0/14", "172.64.0.0/13", "131.0.72.0/22",
        "2400:cb00::/32", "2606:4700::/32", "2803:f800::/32", "2405:b500::/32", "2405:8100::/32",
        "2a06:98c0::/29", "2c0f:f248::/32",
        // Fastly
        "23.235.32.0/20", "43.249.72.0/22", "90.98.0.0/17", "90.98.128.0/18", "103.244.50.0/24",
        "103.245.222.0/23", "103.245.224.0/24", "104.156.80.0/20", "140.248.64.0/18", "140.248.128.0/17",
        "146.75.0.0/17", "151.101.0.0/16", "157.52.64.0/18", "167.82.0.0/17", "167.82.128.0/20",
        "167.82.160.0/20", "167.82.224.0/20", "172.111.64.0/18", "185.31.16.0/22", "199.27.72.0/21",
        "199.232.0.0/16", "2a04:4e40::/32", "2a04:4e42::/31", "2a04:4e44::/32",
    ]

    private static let parsed: [(bytes: [UInt8], prefix: Int)] = ranges.compactMap { cidr in
        let parts = cidr.split(separator: "/")
        guard parts.count == 2, let p = Int(parts[1]), let b = IPAddress.bytes(String(parts[0])) else { return nil }
        return (b, p)
    }

    /// True when `address` lies in one of ``ranges``.
    public static func contains(_ address: String) -> Bool {
        guard let a = IPAddress.bytes(address) else { return false }
        return parsed.contains { r in r.bytes.count == a.count && IPAddress.prefixMatches(a, r.bytes, bits: r.prefix) }
    }
}

extension IPAddress {
    /// The 4 or 16 network-order bytes of an address, or nil.
    static func bytes(_ s: String) -> [UInt8]? {
        if isIPv4(s) {
            var a = in_addr()
            guard s.withCString({ inet_pton(AF_INET, $0, &a) }) == 1 else { return nil }
            return withUnsafeBytes(of: &a) { Array($0) }
        }
        if isIPv6(s) {
            var a = in6_addr()
            guard s.withCString({ inet_pton(AF_INET6, $0, &a) }) == 1 else { return nil }
            return withUnsafeBytes(of: &a) { Array($0) }
        }
        return nil
    }

    static func prefixMatches(_ a: [UInt8], _ b: [UInt8], bits: Int) -> Bool {
        var left = bits
        var i = 0
        while left > 0, i < a.count {
            let n = Swift.min(8, left)
            let mask = UInt8(truncatingIfNeeded: 0xFF << (8 - n))
            if a[i] & mask != b[i] & mask { return false }
            left -= n
            i += 1
        }
        return true
    }
}
