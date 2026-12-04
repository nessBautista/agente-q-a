# agent-chat: instructions for coding agents

Read `docs/rules.md` first. Those rules are binding.

## Layout

- `backend/app/main.py`: the transport layer. HTTP checks, the WebSocket, and
  the mapping from graph updates to protocol events.
- `backend/app/protocol.py`: the wire protocol. Mirrored by
  `ios/Sources/Protocol.swift`.
- `backend/app/agent/`: the LangGraph agent. `state.py`, `nodes.py` (agent and
  tools), `compose.py` (answer to A2UI), `graph.py` (wiring).
- `backend/app/tools/`: the `SearchProvider` protocol and its implementations.
  `provider.py` picks one: the local index by default.
- `backend/app/ui/a2ui.py`: the only module that uses the A2UI SDK.
- `backend/app/llm.py`: the only module that knows the model provider.
- `backend/app/access.py`: who may open the socket. The shared token and the
  session cookie.
- `backend/evaluation/`: the evaluation module. Dataset, target function,
  evaluators, judge and the experiment runner. Not part of the production image.
- `backend/corpus/`: the local copy of the bank's public pages. `urls.txt` (the
  scope), `collect.py`, `extract.py`, `manifest.json` (URL and download date)
  and `pages/` (the extracted text).
- `backend/index/`: the Chroma index built from the corpus. Generated; never
  edit it by hand. `backend/app/tools/local.py` searches it.
- `ios/Sources/`: the app. `ChatFeature` (reducer), `ChatClient` (socket
  dependency), `A2UICardView` (the only file that uses the A2UI renderer).
- `web/src/`: the web client, a mirror of the iOS app. `chat.ts` (state and
  reducer), `useChat.ts` (socket), `A2UICard.tsx` (the only file that uses the
  A2UI renderer). `just web-build` writes it to `backend/web_dist/`, which the
  backend serves at `/`.
- `infra/`: CloudFormation templates. `foundation` is created once; `host` is
  disposable.

## How to work

- Run backend tests with `just test`. They must pass before you finish.
- Run iOS tests in Xcode with the `AgentChat` scheme.
- A protocol change needs five edits together: `protocol.py`, the fixture
  `backend/tests/fixtures/protocol.json`, `Protocol.swift`, `web/src/protocol.ts`,
  and the tests.
- Run web tests with `just web-test`.
- Run an experiment with `just eval <name>`. It calls real models and costs money.
- Do not run `just collect`. A human decides what is downloaded and when.
- Do not run commands that change AWS. A human runs `just release`.
- `main` holds the prototype. `WOR-239-chat-foundations` is the exploration
  branch it was rebuilt from; keep it as a record.
- The tag `stage-1` marks the end of stage 1. Never move or delete it.
