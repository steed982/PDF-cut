// swift-tools-version: 6.0
// The swift-tools-version declares the minimum version of Swift required to build this package.

import PackageDescription

let package = Package(
    name: "PDFCutSwift",
    platforms: [
        .macOS(.v13)
    ],
    products: [
        .executable(name: "PDFCutSwift", targets: ["PDFCutSwift"])
    ],
    targets: [
        .executableTarget(
            name: "PDFCutSwift",
            path: "Sources"
        ),
    ]
)
