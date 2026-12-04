import Foundation

// Copy to Sources/LocalConfig.swift, which git ignores, and edit it there.
enum LocalConfig {
    static let serverURL = URL(string: "ws://localhost:8000/ws")!
    static let clientToken: String? = nil
}
