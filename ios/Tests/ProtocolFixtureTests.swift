import XCTest

@testable import AgentChat

final class ProtocolFixtureTests: XCTestCase {
    // 1
    private func fixtures() throws -> [String: Any] {
        let repo = URL(fileURLWithPath: #filePath)
            .deletingLastPathComponent()  // ios/Tests
            .deletingLastPathComponent()  // ios
            .deletingLastPathComponent()  // repo root
        let file = repo.appendingPathComponent("backend/tests/fixtures/protocol.json")
        let object = try JSONSerialization.jsonObject(with: Data(contentsOf: file))
        return try XCTUnwrap(object as? [String: Any])
    }

    // 2
    func testEveryServerEventInTheFixtureDecodes() throws {
        let clientEvents: Set<String> = ["user_message", "ui_action"]
        for (name, value) in try fixtures() where !clientEvents.contains(name) {
            let data = try JSONSerialization.data(withJSONObject: value)
            let event = try JSONDecoder().decode(ServerEvent.self, from: data)
            if case .unknown = event {
                XCTFail("The app has no case for the server event '\(name)'")
            }
        }
    }

    // 3
    func testClientEventsEncodeToTheFixture() throws {
        let all = try fixtures()
        try assertEncodes(
            .userMessage(threadID: "thread-1", text: "What is the capital of France?"),
            to: all["user_message"])
        try assertEncodes(
            .uiAction(threadID: "thread-1", name: "ask", message: "Tell me more about Paris"),
            to: all["ui_action"])
    }

    private func assertEncodes(
        _ event: ClientEvent, to expected: Any?, line: UInt = #line
    ) throws {
        let encoded = try JSONSerialization.jsonObject(with: JSONEncoder().encode(event))
        XCTAssertEqual(encoded as? NSDictionary, expected as? NSDictionary, line: line)
    }
}
