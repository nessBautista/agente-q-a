import A2UICore
import Foundation

// 1
enum ClientEvent: Encodable, Equatable {
    case userMessage(threadID: String, text: String)
    case uiAction(threadID: String, name: String, message: String)

    private enum CodingKeys: String, CodingKey {
        case type
        case threadID = "thread_id"
        case text
        case name
        case message
    }

    func encode(to encoder: Encoder) throws {
        var container = encoder.container(keyedBy: CodingKeys.self)
        switch self {
        case .userMessage(let threadID, let text):
            try container.encode("user_message", forKey: .type)
            try container.encode(threadID, forKey: .threadID)
            try container.encode(text, forKey: .text)
        case .uiAction(let threadID, let name, let message):
            try container.encode("ui_action", forKey: .type)
            try container.encode(threadID, forKey: .threadID)
            try container.encode(name, forKey: .name)
            try container.encode(message, forKey: .message)
        }
    }
}

enum ServerEvent: Decodable, Equatable {
    case runStarted(runID: String)
    case step(runID: String, node: String, summary: String)
    case text(runID: String, text: String)
    // 2
    case a2ui(runID: String, messages: [AgentToRendererMessage])
    case runFinished(runID: String)
    case error(runID: String?, message: String)
    case unknown(type: String)

    private enum CodingKeys: String, CodingKey {
        case type
        case runID = "run_id"
        case text
        case message
        case node
        case summary
        case messages
    }

    init(from decoder: Decoder) throws {
        let container = try decoder.container(keyedBy: CodingKeys.self)
        let type = try container.decode(String.self, forKey: .type)
        switch type {
        case "run_started":
            self = .runStarted(runID: try container.decode(String.self, forKey: .runID))
        case "step":
            self = .step(
                runID: try container.decode(String.self, forKey: .runID),
                node: try container.decode(String.self, forKey: .node),
                summary: try container.decode(String.self, forKey: .summary)
            )
        case "text":
            self = .text(
                runID: try container.decode(String.self, forKey: .runID),
                text: try container.decode(String.self, forKey: .text)
            )
        // 3
        case "a2ui":
            self = .a2ui(
                runID: try container.decode(String.self, forKey: .runID),
                messages: try container.decode(
                    [AgentToRendererMessage].self, forKey: .messages)
            )
        case "run_finished":
            self = .runFinished(runID: try container.decode(String.self, forKey: .runID))
        case "error":
            self = .error(
                runID: try container.decodeIfPresent(String.self, forKey: .runID),
                message: try container.decode(String.self, forKey: .message)
            )
        default:
            self = .unknown(type: type)
        }
    }
}
// Edited line for testing
