// swift-tools-version: 6.0
// SummitKit: Summit's UI-free core, shared by the macOS app and its extensions,
// plus the blocking layer (app blocking, the website-blocking root helper and its CLI).
import PackageDescription

let swift6: [SwiftSetting] = [.swiftLanguageMode(.v6)]

let package = Package(
    name: "SummitKit",
    platforms: [.macOS(.v15)],
    products: [
        .library(name: "SummitCore", targets: ["SummitCore"]),
        .library(name: "SummitBlocking", targets: ["SummitBlocking"]),
        .library(name: "SummitBlockDaemonCore", targets: ["SummitBlockDaemonCore"]),
        .executable(name: "summit-blockd", targets: ["summit-blockd"]),
        .executable(name: "summit-blockctl", targets: ["summit-blockctl"]),
    ],
    targets: [
        .target(
            name: "SummitCore",
            swiftSettings: swift6
        ),
        // Everything the root helper does, Foundation only, testable without root.
        .target(
            name: "SummitBlockDaemonCore",
            dependencies: ["SummitCore"],
            swiftSettings: swift6
        ),
        // App side: app blocking, the trail-closed overlay, the helper client and installer.
        .target(
            name: "SummitBlocking",
            dependencies: ["SummitCore", "SummitBlockDaemonCore"],
            exclude: ["MANUAL_TEST.md"],
            swiftSettings: swift6
        ),
        // The root LaunchDaemon.
        .executableTarget(
            name: "summit-blockd",
            dependencies: ["SummitBlockDaemonCore"],
            swiftSettings: swift6
        ),
        // A small CLI for manual testing of the helper and the app blocker.
        .executableTarget(
            name: "summit-blockctl",
            dependencies: ["SummitBlocking"],
            swiftSettings: swift6
        ),
        .testTarget(
            name: "SummitCoreTests",
            dependencies: ["SummitCore"],
            swiftSettings: swift6
        ),
        .testTarget(
            name: "SummitBlockingTests",
            dependencies: ["SummitBlocking", "SummitBlockDaemonCore", "SummitCore"],
            swiftSettings: swift6
        ),
    ]
)
