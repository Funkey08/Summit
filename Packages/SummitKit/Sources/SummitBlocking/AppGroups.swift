import Foundation

/// Curated groups of distracting Mac apps, mirroring the site groups of
/// ``SummitCore/Blocklist``. Only apps whose bundle identifier was verified
/// are listed; each entry records how it was verified.
public enum AppGroups {
    /// How a bundle identifier was checked.
    public enum Verification: Sendable, Hashable, Codable {
        /// Read from the app's Info.plist on the developer's Mac (`defaults read`).
        case installedApp
        /// From a public source (URL): the Homebrew cask (its `quit` and `zap`
        /// entries name the app's bundle id and ~/Library folders), or a crash
        /// report / `codesign -dv` output that prints the app's Identifier.
        case source(String)
    }

    public struct App: Sendable, Hashable, Codable, Identifiable {
        public var bundleID: String
        public var name: String
        /// Blocked on a fresh install when its group is on.
        public var defaultOn: Bool
        public var verification: Verification
        public var id: String { bundleID }
    }

    public struct Group: Sendable, Hashable, Codable, Identifiable {
        public var id: String
        public var label: String
        /// Groups with `defaultOn` start enabled (social and messaging, like the site default).
        public var defaultOn: Bool
        public var apps: [App]
    }

    private static func cask(_ name: String) -> Verification {
        .source("https://formulae.brew.sh/api/cask/\(name).json")
    }

    public static let groups: [Group] = [
        Group(id: "social", label: "Social and messaging", defaultOn: true, apps: [
            App(bundleID: "com.hnc.Discord", name: "Discord", defaultOn: true, verification: .installedApp),
            App(bundleID: "net.whatsapp.WhatsApp", name: "WhatsApp", defaultOn: true, verification: .installedApp),
            App(bundleID: "ru.keepcoder.Telegram", name: "Telegram", defaultOn: true, verification: cask("telegram")),
            App(bundleID: "com.tdesktop.Telegram", name: "Telegram Desktop", defaultOn: true, verification: cask("telegram-desktop")),
            // Often used for work or family: available, but off by default.
            App(bundleID: "com.apple.MobileSMS", name: "Messages", defaultOn: false, verification: .installedApp),
            App(bundleID: "org.whispersystems.signal-desktop", name: "Signal", defaultOn: false, verification: cask("signal")),
            // Facebook Messenger for Mac is left out: Meta discontinued it and its
            // Homebrew cask is disabled, so no current bundle id could be verified.
        ]),
        Group(id: "games", label: "Games", defaultOn: false, apps: [
            App(bundleID: "com.valvesoftware.steam", name: "Steam", defaultOn: true, verification: .installedApp),
            App(bundleID: "com.epicgames.EpicGamesLauncher", name: "Epic Games Launcher", defaultOn: true, verification: .source("https://fleetdm.com/software-catalog/epic-games-darwin")),
            App(bundleID: "net.battle.app", name: "Battle.net", defaultOn: true, verification: .source("https://eu.forums.blizzard.com/en/wow/t/mac-issues-crashing-lagging-and-stuttering-after-83/119195?page=27")),
            App(bundleID: "com.mojang.minecraftlauncher", name: "Minecraft Launcher", defaultOn: true, verification: .source("https://github.com/PrismLauncher/PrismLauncher/issues/141")),
        ]),
        Group(id: "video", label: "Video and streaming", defaultOn: false, apps: [
            App(bundleID: "com.apple.TV", name: "Apple TV", defaultOn: true, verification: .installedApp),
            App(bundleID: "com.amazon.aiv.AIVApp", name: "Prime Video", defaultOn: true,
                verification: .source("https://developer.apple.com/forums/thread/126847")),
            // Netflix has no Mac app (web only); its site is in the video site group.
        ]),
        // For people who skip the website helper: other browsers would get round
        // Safari's extension rules, so they can be closed off during a climb.
        Group(id: "browsers", label: "Other browsers", defaultOn: false, apps: [
            App(bundleID: "com.google.Chrome", name: "Google Chrome", defaultOn: true, verification: cask("google-chrome")),
            App(bundleID: "org.mozilla.firefox", name: "Firefox", defaultOn: true, verification: cask("firefox")),
            App(bundleID: "company.thebrowser.Browser", name: "Arc", defaultOn: true, verification: cask("arc")),
            App(bundleID: "com.brave.Browser", name: "Brave", defaultOn: true, verification: cask("brave-browser")),
            App(bundleID: "com.microsoft.edgemac", name: "Microsoft Edge", defaultOn: true, verification: cask("microsoft-edge")),
            App(bundleID: "com.operasoftware.Opera", name: "Opera", defaultOn: true, verification: cask("opera")),
            App(bundleID: "com.vivaldi.Vivaldi", name: "Vivaldi", defaultOn: true, verification: cask("vivaldi")),
        ]),
    ]

    /// Bundle ids blocked on a fresh install: default-on apps of default-on groups.
    public static let defaultBundleIDs: [String] =
        groups.filter(\.defaultOn).flatMap { $0.apps.filter(\.defaultOn).map(\.bundleID) }

    /// Every curated app.
    public static var allApps: [App] { groups.flatMap(\.apps) }

    /// The curated entry for a bundle id.
    public static func app(bundleID: String) -> App? { allApps.first { $0.bundleID == bundleID } }
}
