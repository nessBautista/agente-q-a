import ComposableArchitecture
import SwiftUI

@main
struct AgentChatApp: App {
    static let store = Store(initialState: ChatFeature.State()) {
        ChatFeature()
    }

    var body: some Scene {
        WindowGroup {
            ChatView(store: Self.store)
        }
    }
}
