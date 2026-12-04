import A2UICore
import A2UISwiftUI
import BasicCatalogSwiftUI
import SwiftUI

// 1
struct A2UICardView: View {
    @StateObject private var model: A2UICardModel

    init(
        messages: [AgentToRendererMessage],
        onAction: @escaping @MainActor @Sendable (_ name: String, _ message: String) -> Void
    ) {
        _model = StateObject(
            wrappedValue: A2UICardModel(messages: messages, onAction: onAction))
    }

    var body: some View {
        if let surface = model.surface {
            Surface(viewModel: surface, catalogs: model.catalogs)
        } else {
            Text("This card could not be shown.")
                .font(.caption)
                .foregroundStyle(.secondary)
        }
    }
}

// 2
@MainActor
final class A2UICardModel: ObservableObject {
    let catalogs = [BasicCatalogImplementation.makeCatalog(version: .v10)]
    @Published var surface: SurfaceViewModel?

    private let processor: MessageProcessor
    private let handler: TapHandler

    init(
        messages: [AgentToRendererMessage],
        onAction: @escaping @MainActor @Sendable (String, String) -> Void
    ) {
        handler = TapHandler(onAction: onAction)
        processor = MessageProcessor(catalogs: catalogs, actionHandler: handler)
        // 3
        processor.process(messages: messages)
        surface = processor.surfaceGroupModel.surfacesMap.values.first
    }
}

// 4
private final class TapHandler: ActionHandling {
    let onAction: @MainActor @Sendable (String, String) -> Void

    init(onAction: @escaping @MainActor @Sendable (String, String) -> Void) {
        self.onAction = onAction
    }

    func handle(action: ResolvedAction, from surfaceID: String) {
        guard case .event(let name, _, let userMessage) = action.identity else { return }
        let onAction = self.onAction
        Task { @MainActor in onAction(name, userMessage ?? name) }
    }

    func handle(error: RendererError, from surfaceID: String) {
        print("A2UI renderer error on \(surfaceID): \(error)")
    }
}
