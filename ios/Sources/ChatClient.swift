import ComposableArchitecture
import Foundation

// 1
@DependencyClient
struct ChatClient {
    var connect: @Sendable (URL, String?) async -> AsyncStream<Event> = { _, _ in .finished }
    var send: @Sendable (ClientEvent) async throws -> Void
    
    
    enum Event: Equatable {
        case connected
        case event(ServerEvent)
        case disconnected
    }
}

extension ChatClient: DependencyKey {
    // 2
    static let liveValue: ChatClient = {
        let socket = LockIsolated<URLSessionWebSocketTask?>(nil)
        
        return ChatClient(
            connect: { url, token in
                var request = URLRequest(url: url)
                if let token {
                    request.setValue("Bearer \(token)", forHTTPHeaderField: "Authorization")
                }
                let task = URLSession.shared.webSocketTask(with: request)
                socket.setValue(task)
                task.resume()
                
                return AsyncStream { continuation in
                    // 3
                    task.sendPing { error in
                        if error == nil { continuation.yield(.connected) }
                    }
                    // 4
                    let reader = Task {
                        do {
                            while true {
                                if case .string(let text) = try await task.receive() {
                                    do {
                                        let event = try JSONDecoder().decode(
                                            ServerEvent.self, from: Data(text.utf8))
                                        continuation.yield(.event(event))
                                    } catch {
                                        print("Could not decode event: \(error)")
                                    }
                                }
                            }
                        } catch {
                            continuation.yield(.disconnected)
                            continuation.finish()
                        }
                    }
                    // 5
                    continuation.onTermination = { _ in
                        reader.cancel()
                        task.cancel(with: .goingAway, reason: nil)
                    }
                }
            },
            send: { message in
                let data = try JSONEncoder().encode(message)
                try await socket.value?.send(.string(String(decoding: data, as: UTF8.self)))
            }
        )
    }()
}

extension DependencyValues {
    var chatClient: ChatClient {
        get { self[ChatClient.self] }
        set { self[ChatClient.self] = newValue }
    }
}
