import A2UICore
import ComposableArchitecture
import Foundation

@Reducer
struct ChatFeature {
    @ObservableState
    struct State: Equatable {
        var steps: [String] = []
        var messages: [Message] = []
        var draft = ""
        var status: Status = .connecting
        var isRunning = false
        var threadID = UUID().uuidString
    }

    struct Message: Equatable, Identifiable {
        enum Role { case user, assistant, error }
        let id: UUID
        let role: Role
        let text: String
        var steps: [String] = []
        // 1
        var ui: [AgentToRendererMessage] = []
    }

    enum Status: Equatable { case connecting, connected, disconnected }

    enum Action: BindableAction {
        case binding(BindingAction<State>)
        case task
        case sendTapped
        // 2
        case cardTapped(name: String, message: String)
        case client(ChatClient.Event)
    }

    @Dependency(\.chatClient) var chatClient
    @Dependency(\.uuid) var uuid

    var body: some ReducerOf<Self> {
        BindingReducer()
        Reduce { state, action in
            switch action {
            case .binding:
                return .none

            case .task:
                state.status = .connecting
                return .run { send in
                    for await event in await chatClient.connect(
                        LocalConfig.serverURL,
                        LocalConfig.clientToken
                    ) {
                        await send(.client(event))
                    }
                }

            case .sendTapped:
                let text = state.draft.trimmingCharacters(in: .whitespacesAndNewlines)
                guard !text.isEmpty, state.status == .connected, !state.isRunning else {
                    return .none
                }
                state.draft = ""
                return start(
                    .userMessage(threadID: state.threadID, text: text),
                    shownAs: text,
                    in: &state
                )

            // 3
            case .cardTapped(let name, let message):
                return start(
                    .uiAction(threadID: state.threadID, name: name, message: message),
                    shownAs: message,
                    in: &state
                )

            case .client(.connected):
                state.status = .connected
                return .none

            case .client(.disconnected):
                state.status = .disconnected
                state.isRunning = false
                return .none

            case .client(.event(.runStarted)):
                return .none

            case .client(.event(.step(_, _, let summary))):
                state.steps.append(summary)
                return .none

            case .client(.event(.text(_, let text))):
                state.messages.append(
                    Message(id: uuid(), role: .assistant, text: text, steps: state.steps)
                )
                state.steps = []
                return .none

            // 4
            case .client(.event(.a2ui(_, let messages))):
                if let last = state.messages.indices.last, state.messages[last].role == .assistant {
                    state.messages[last].ui = messages
                } else {
                    state.messages.append(
                        Message(id: uuid(), role: .assistant, text: "", steps: state.steps, ui: messages)
                    )
                    state.steps = []
                }
                return .none

            case .client(.event(.runFinished)):
                state.isRunning = false
                return .none

            case .client(.event(.error(_, let message))):
                state.messages.append(Message(id: uuid(), role: .error, text: message))
                state.isRunning = false
                return .none

            case .client(.event(.unknown)):
                return .none
            }
        }
    }

    // 5
    private func start(
        _ event: ClientEvent, shownAs text: String, in state: inout State
    ) -> Effect<Action> {
        guard state.status == .connected, !state.isRunning else { return .none }
        state.messages.append(Message(id: uuid(), role: .user, text: text))
        state.isRunning = true
        state.steps = []
        return .run { _ in
            try await chatClient.send(event)
        } catch: { _, send in
            await send(.client(.disconnected))
        }
    }
}
