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
        .library(name: "SummitScene", targets: ["SummitScene"]),
        .library(name: "SummitPosterTheme", targets: ["SummitPosterTheme"]),
        .library(name: "SummitPixelTheme", targets: ["SummitPixelTheme"]),
        .executable(name: "summit-scene-snap", targets: ["summit-scene-snap"]),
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
        // Renderer-agnostic scene description and the SVG asset library (Foundation + CoreGraphics).
        .target(
            name: "SummitScene",
            dependencies: ["SummitCore"],
            swiftSettings: swift6
        ),
        // The Poster (Colour Block) theme: draws a scene description with CoreGraphics / SwiftUI Canvas.
        .target(
            name: "SummitPosterTheme",
            dependencies: ["SummitCore", "SummitScene"],
            swiftSettings: swift6
        ),
        // The pixel theme's engine: indexed canvas, keyframe palettes, integer scaling, frame clock, motion
        // (docs/pixel-engine.md). Reads SummitCore/SummitScene, changes nothing in them.
        .target(
            name: "SummitPixelTheme",
            dependencies: ["SummitCore", "SummitScene"],
            swiftSettings: swift6
        ),
        // Renders scenes to PNG for visual checks and contact sheets.
        .executableTarget(
            name: "summit-scene-snap",
            dependencies: ["SummitCore", "SummitScene", "SummitPosterTheme", "SummitPixelTheme"],
            swiftSettings: swift6
        ),
        .testTarget(
            name: "SummitPixelThemeTests",
            dependencies: ["SummitPixelTheme", "SummitScene", "SummitCore"],
            swiftSettings: swift6
        ),
        .testTarget(
            name: "SummitSceneTests",
            dependencies: ["SummitScene", "SummitPosterTheme", "SummitCore"],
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
