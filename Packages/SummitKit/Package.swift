// swift-tools-version: 6.0
// SummitKit: Summit's UI-free core, shared by the macOS app and its extensions.
import PackageDescription

let package = Package(
    name: "SummitKit",
    platforms: [.macOS(.v15)],
    products: [
        .library(name: "SummitCore", targets: ["SummitCore"]),
    ],
    targets: [
        .target(
            name: "SummitCore",
            swiftSettings: [.swiftLanguageMode(.v6)]
        ),
        .testTarget(
            name: "SummitCoreTests",
            dependencies: ["SummitCore"],
            swiftSettings: [.swiftLanguageMode(.v6)]
        ),
    ]
)
