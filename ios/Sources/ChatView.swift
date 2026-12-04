import ComposableArchitecture
import SwiftUI

struct ChatView: View {
    @Bindable var store: StoreOf<ChatFeature>

    // The same palette as web/src/styles.css, so both clients look like one product.
    private let accent = Color(red: 0.06, green: 0.43, blue: 0.42)
    private let warning = Color(red: 1.0, green: 0.96, blue: 0.76)
    private let warningInk = Color(red: 0.36, green: 0.29, blue: 0.0)
    private let danger = Color(red: 0.71, green: 0.14, blue: 0.09)

    var body: some View {
        VStack(spacing: 0) {
            Text("Ejercicio de evaluación. No es un canal oficial de Banamex.")
                .font(.footnote.weight(.semibold))
                .foregroundStyle(warningInk)
                .multilineTextAlignment(.center)
                .frame(maxWidth: .infinity)
                .padding(.horizontal, 16)
                .padding(.vertical, 7)
                .background(warning)
            HStack {
                Text("Asistente virtual")
                    .font(.headline)
                Spacer()
                statusBadge
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
            Divider()

            // 1
            ScrollViewReader { proxy in
                ScrollView {
                    VStack(alignment: .leading, spacing: 18) {
                        ForEach(store.messages) { message in
                            row(for: message)
                        }
                        if store.isRunning {
                            VStack(alignment: .leading, spacing: 6) {
                                stepLines(store.steps)
                                HStack(spacing: 8) {
                                    ProgressView()
                                        .controlSize(.small)
                                    Text("Thinking…")
                                }
                                .font(.footnote)
                                .foregroundStyle(accent)
                                .padding(.horizontal, 12)
                                .padding(.vertical, 6)
                                .background(accent.opacity(0.12), in: Capsule())
                            }
                        }
                        Color.clear
                            .frame(height: 1)
                            .id(bottomID)
                    }
                    .padding(20)
                }
                .scrollDismissesKeyboard(.interactively)
                .onChange(of: contentVersion) {
                    withAnimation {
                        proxy.scrollTo(bottomID, anchor: .bottom)
                    }
                }
            }

            Divider()
            HStack(spacing: 8) {
                TextField("Message", text: $store.draft)
                    .padding(.horizontal, 16)
                    .padding(.vertical, 10)
                    .background(Color(.secondarySystemBackground), in: Capsule())
                    .onSubmit { store.send(.sendTapped) }
                Button("Send") { store.send(.sendTapped) }
                    .buttonStyle(.borderedProminent)
                    .buttonBorderShape(.capsule)
                    .disabled(store.status != .connected || store.isRunning)
            }
            .padding(.horizontal, 20)
            .padding(.vertical, 12)
        }
        .tint(accent)
        // One light theme, on purpose, like the web client. The cards follow it.
        .preferredColorScheme(.light)
        .task { await store.send(.task).finish() }
    }

    // 2
    @ViewBuilder
    private func row(for message: ChatFeature.Message) -> some View {
        VStack(alignment: .leading, spacing: 6) {
            stepLines(message.steps)
            if !message.text.isEmpty {
                bubble(for: message)
                    .frame(
                        maxWidth: .infinity,
                        alignment: message.role == .user ? .trailing : .leading
                    )
            }
            // 3
            if !message.ui.isEmpty {
                A2UICardView(messages: message.ui) { name, text in
                    store.send(.cardTapped(name: name, message: text))
                }
            }
        }
    }

    // The customer's question is a bubble; the assistant's answer is plain text.
    @ViewBuilder
    private func bubble(for message: ChatFeature.Message) -> some View {
        switch message.role {
        case .user:
            Text(message.text)
                .foregroundStyle(.white)
                .padding(.horizontal, 14)
                .padding(.vertical, 9)
                .background(accent, in: RoundedRectangle(cornerRadius: 16))
        case .assistant:
            Text(message.text)
        case .error:
            Text(message.text)
                .foregroundStyle(danger)
                .padding(.horizontal, 14)
                .padding(.vertical, 9)
                .background(danger.opacity(0.1), in: RoundedRectangle(cornerRadius: 16))
        }
    }

    // Quiet when connected, loud when not.
    private var statusBadge: some View {
        let isDown = store.status == .disconnected
        return HStack(spacing: 6) {
            Circle()
                .fill(statusColor)
                .frame(width: 8, height: 8)
            Text(statusText)
        }
        .font(.footnote.weight(isDown ? .semibold : .regular))
        .foregroundStyle(isDown ? danger : Color.secondary)
        .padding(.horizontal, isDown ? 10 : 0)
        .padding(.vertical, isDown ? 3 : 0)
        .background(isDown ? danger.opacity(0.1) : Color.clear, in: Capsule())
    }

    private var statusColor: Color {
        switch store.status {
        case .connecting: .orange
        case .connected: .green
        case .disconnected: danger
        }
    }

    private func stepLines(_ steps: [String]) -> some View {
        ForEach(Array(steps.enumerated()), id: \.offset) { _, step in
            Label(step, systemImage: "magnifyingglass")
                .font(.caption)
                .foregroundStyle(.secondary)
        }
    }

    private let bottomID = "bottom"

    // Changes whenever something is added to the chat: a message, a step, a card,
    // or the "Thinking…" row.
    private var contentVersion: [Int] {
        [
            store.messages.count,
            store.steps.count,
            store.messages.last?.ui.count ?? 0,
            store.isRunning ? 1 : 0,
        ]
    }

    private var statusText: String {
        switch store.status {
        case .connecting: "Connecting…"
        case .connected: "Connected"
        case .disconnected: "Disconnected"
        }
    }
}
