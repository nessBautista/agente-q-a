import ComposableArchitecture
import XCTest

@testable import AgentChat

@MainActor
final class ChatFeatureTests: XCTestCase {
    // 1
    private func connected(draft: String = "") -> ChatFeature.State {
        var state = ChatFeature.State()
        state.status = .connected
        state.threadID = "thread-1"
        state.draft = draft
        return state
    }

    // 2
    func testSendingAQuestionStartsARun() async {
        let sent = LockIsolated<[ClientEvent]>([])
        let store = TestStore(initialState: connected(draft: "Capital of France?")) {
            ChatFeature()
        } withDependencies: {
            $0.uuid = .incrementing
            $0.chatClient.send = { event in sent.withValue { $0.append(event) } }
        }

        await store.send(.sendTapped) {
            $0.draft = ""
            $0.messages = [.init(id: UUID(0), role: .user, text: "Capital of France?")]
            $0.isRunning = true
        }

        XCTAssertEqual(
            sent.value, [.userMessage(threadID: "thread-1", text: "Capital of France?")])
    }

    // 3
    func testARunCollectsStepsAndAttachesThemToTheAnswer() async {
        var state = connected()
        state.isRunning = true
        let store = TestStore(initialState: state) {
            ChatFeature()
        } withDependencies: {
            $0.uuid = .incrementing
        }

        await store.send(.client(.event(.step(runID: "r", node: "agent", summary: "Searching")))) {
            $0.steps = ["Searching"]
        }
        await store.send(.client(.event(.text(runID: "r", text: "Paris.")))) {
            $0.messages = [
                .init(id: UUID(0), role: .assistant, text: "Paris.", steps: ["Searching"])
            ]
            $0.steps = []
        }
        await store.send(.client(.event(.runFinished(runID: "r")))) {
            $0.isRunning = false
        }
    }

    // 4
    func testAnErrorEndsTheRunAndIsShown() async {
        var state = connected()
        state.isRunning = true
        let store = TestStore(initialState: state) {
            ChatFeature()
        } withDependencies: {
            $0.uuid = .incrementing
        }

        await store.send(.client(.event(.error(runID: "r", message: "The run failed.")))) {
            $0.messages = [.init(id: UUID(0), role: .error, text: "The run failed.")]
            $0.isRunning = false
        }
    }

    // 5
    func testTappingACardButtonAsksItsQuestion() async {
        let sent = LockIsolated<[ClientEvent]>([])
        let store = TestStore(initialState: connected()) {
            ChatFeature()
        } withDependencies: {
            $0.uuid = .incrementing
            $0.chatClient.send = { event in sent.withValue { $0.append(event) } }
        }

        await store.send(.cardTapped(name: "ask", message: "Tell me more")) {
            $0.messages = [.init(id: UUID(0), role: .user, text: "Tell me more")]
            $0.isRunning = true
        }

        XCTAssertEqual(
            sent.value, [.uiAction(threadID: "thread-1", name: "ask", message: "Tell me more")])
    }

    // 6
    func testNothingIsSentWhileARunIsInProgress() async {
        var state = connected(draft: "Another question")
        state.isRunning = true
        let store = TestStore(initialState: state) {
            ChatFeature()
        }

        await store.send(.sendTapped)
        await store.send(.cardTapped(name: "ask", message: "Tell me more"))
    }
}
