import Foundation

/// Which websites a climb blocks (port of the blocklist rules in core.js).
/// During a climb the list may grow but never shrink (hard stop).
public enum Blocklist {
    /// A website offered on the Rules page.
    public struct Site: Sendable, Hashable, Codable {
        /// Bare domain, e.g. "youtube.com".
        public var domain: String
        /// Display name, e.g. "YouTube".
        public var name: String
    }

    /// A group of sites; groups with `defaultOn` are blocked on a fresh install.
    public struct SiteGroup: Sendable, Hashable, Codable, Identifiable {
        public var id: String
        public var label: String
        public var defaultOn: Bool
        public var sites: [Site]
    }

    private static func group(_ id: String, _ label: String, defaultOn: Bool = false, _ sites: [(String, String)]) -> SiteGroup {
        SiteGroup(id: id, label: label, defaultOn: defaultOn, sites: sites.map { Site(domain: $0.0, name: $0.1) })
    }

    /// Sites offered on the Rules page, grouped. Social media is on by default.
    public static let siteGroups: [SiteGroup] = [
        group("social", "Social media", defaultOn: true, [
            ("instagram.com", "Instagram"), ("tiktok.com", "TikTok"), ("x.com", "X (Twitter)"),
            ("facebook.com", "Facebook"), ("reddit.com", "Reddit"), ("youtube.com", "YouTube"),
            ("snapchat.com", "Snapchat"), ("threads.net", "Threads"), ("pinterest.com", "Pinterest"),
            ("linkedin.com", "LinkedIn"), ("tumblr.com", "Tumblr"), ("bsky.app", "Bluesky"),
            ("mastodon.social", "Mastodon"), ("discord.com", "Discord"),
        ]),
        group("video", "Video and streaming", [
            ("netflix.com", "Netflix"), ("twitch.tv", "Twitch"), ("primevideo.com", "Prime Video"),
            ("disneyplus.com", "Disney+"), ("max.com", "Max"), ("hulu.com", "Hulu"),
        ]),
        group("news", "News", [
            ("news.ycombinator.com", "Hacker News"), ("nytimes.com", "New York Times"), ("cnn.com", "CNN"),
            ("bbc.com", "BBC"), ("theguardian.com", "The Guardian"), ("cbc.ca", "CBC"),
        ]),
        group("shopping", "Shopping", [
            ("amazon.com", "Amazon"), ("ebay.com", "eBay"), ("etsy.com", "Etsy"),
            ("temu.com", "Temu"), ("shein.com", "Shein"), ("aliexpress.com", "AliExpress"),
        ]),
    ]

    /// Every site of the default-on groups.
    public static let defaultList: [String] = siteGroups.filter(\.defaultOn).flatMap { $0.sites.map(\.domain) }
    /// Version 1 shipped with YouTube alone as the default.
    public static let legacyDefaultList: [String] = ["youtube.com"]
    /// The current stored-blocklist version.
    public static let version = 2

    /// Domains that must be blocked together for a site to be truly unreachable.
    public static let aliases: [String: [String]] = [
        "youtube.com": ["youtube.com", "youtu.be", "youtube-nocookie.com", "googlevideo.com"],
        "twitter.com": ["twitter.com", "x.com", "t.co"],
        "x.com": ["x.com", "twitter.com", "t.co"],
        "reddit.com": ["reddit.com", "redd.it", "redditmedia.com"],
        "instagram.com": ["instagram.com", "cdninstagram.com"],
        "facebook.com": ["facebook.com", "fb.com", "fbcdn.net", "messenger.com"],
        "tiktok.com": ["tiktok.com", "tiktokcdn.com", "tiktokv.com"],
        "threads.net": ["threads.net", "threads.com"],
        "pinterest.com": ["pinterest.com", "pinimg.com"],
        "bsky.app": ["bsky.app", "bsky.social"],
        "discord.com": ["discord.com", "discord.gg", "discordapp.com"],
        "twitch.tv": ["twitch.tv", "ttvnw.net"],
    ]

    /// Upgrades a stored list: nothing stored gives the default; an untouched
    /// version-1 list (YouTube only) moves to the social-media default; anything
    /// the user edited is kept. `version` nil or 0 counts as 1.
    public static func migrate(_ stored: [String]?, version: Int?) -> [String] {
        guard let stored else { return defaultList }
        let v = (version == nil || version == 0) ? 1 : version!
        if v < 2 && stored == legacyDefaultList { return defaultList }
        return stored
    }

    /// Turns user input ("https://www.YouTube.com/watch?v=1") into a bare domain
    /// ("youtube.com"), or nil when it is not a plausible domain.
    public static func normalizeDomain(_ input: String) -> String? {
        var s = Array(JS.trim(input).lowercased().unicodeScalars)
        if s.isEmpty { return nil }
        // scheme: ^[a-z][a-z0-9+.-]*://
        if let first = s.first, isLower(first) {
            var i = 1
            while i < s.count, isLower(s[i]) || isDigit(s[i]) || s[i] == "+" || s[i] == "." || s[i] == "-" { i += 1 }
            if i + 2 < s.count, s[i] == ":", s[i + 1] == "/", s[i + 2] == "/" { s.removeFirst(i + 3) }
        }
        if let cut = s.firstIndex(where: { $0 == "/" || $0 == "?" || $0 == "#" }) { s = Array(s[..<cut]) }
        if let at = s.lastIndex(of: "@") { s = Array(s[(at + 1)...]) }
        // port: :\d+$
        var j = s.count
        while j > 0, isDigit(s[j - 1]) { j -= 1 }
        if j < s.count, j > 0, s[j - 1] == ":" { s = Array(s[..<(j - 1)]) }
        if s.starts(with: Array("*.".unicodeScalars)) { s.removeFirst(2) }
        if s.starts(with: Array("www.".unicodeScalars)) { s.removeFirst(4) }
        if s.last == "." { s.removeLast() }
        // ^(?=.{1,253}$)([a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$
        guard s.count >= 1, s.count <= 253 else { return nil }
        let labels = s.split(separator: ".", omittingEmptySubsequences: false)
        guard labels.count >= 2, let tld = labels.last, tld.count >= 2, tld.count <= 63, tld.allSatisfy(isLower) else { return nil }
        for label in labels.dropLast() {
            guard label.count >= 1, label.count <= 63,
                  label.allSatisfy({ isLower($0) || isDigit($0) || $0 == "-" }),
                  label.first != "-", label.last != "-" else { return nil }
        }
        var view = String.UnicodeScalarView()
        view.append(contentsOf: s)
        return String(view)
    }

    /// The list normalised, de-duplicated and expanded with ``aliases``; invalid entries are dropped.
    public static func expand(_ list: [String]?) -> [String] {
        var out: [String] = []
        var seen = Set<String>()
        for raw in list ?? [] {
            guard let d = normalizeDomain(raw) else { continue }
            for a in aliases[d] ?? [d] where !seen.contains(a) {
                seen.insert(a)
                out.append(a)
            }
        }
        return out
    }

    /// During a climb the list may grow but never shrink: the current list
    /// (normalised) plus every new domain of the proposed one.
    public static func mergeDuringClimb(current: [String]?, proposed: [String]?) -> [String] {
        var out = (current ?? []).compactMap(normalizeDomain)
        for d in (proposed ?? []).compactMap(normalizeDomain) where !out.contains(d) { out.append(d) }
        return out
    }

    private static func isLower(_ u: Unicode.Scalar) -> Bool { u.value >= 0x61 && u.value <= 0x7A }
    private static func isDigit(_ u: Unicode.Scalar) -> Bool { u.value >= 0x30 && u.value <= 0x39 }
}
