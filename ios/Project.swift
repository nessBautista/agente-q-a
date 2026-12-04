import ProjectDescription

let project = Project(
    name: "AgentChat",
    // 1
    packages: [
        .remote(
            url: "https://github.com/pointfreeco/swift-composable-architecture",
            requirement: .upToNextMajor(from: "1.17.0")
        ),
        .remote(
            url: "https://github.com/a2ui-project/a2ui",
            requirement: .upToNextMinor(from: "0.12.0")
        ),

    ],
    targets: [
        .target(
            name: "AgentChat",
            // 2
            destinations: [.iPhone],
            product: .app,
            bundleId: "dev.agentchat.app",
            deploymentTargets: .iOS("17.0"),
            // 3
            infoPlist: .extendingDefault(with: [
                "UILaunchScreen": [:],
                "NSAppTransportSecurity": ["NSAllowsArbitraryLoads": true],
            ]),
            sources: ["Sources/**"],
            dependencies: [
                .package(product: "ComposableArchitecture"),
                .package(product: "A2UISwiftCore"),
                .package(product: "A2UISwiftUI"),
                .package(product: "BasicCatalog"),
                .package(product: "BasicCatalogSwiftUI"),
            ]
        ),
        .target(
            name: "AgentChatTests",
            destinations: [.iPhone],
            product: .unitTests,
            bundleId: "dev.agentchat.app.tests",
            deploymentTargets: .iOS("17.0"),
            sources: ["Tests/**"],
            dependencies: [
                .target(name: "AgentChat")
            ]
        ),
    ]
)
