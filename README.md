# agent-chat

A prototype of a virtual assistant that answers customers' questions using only
the public content of banamex.com. It is an evaluation exercise, not an official
channel of the bank.

- `backend/`: a FastAPI server with a LangGraph ReAct agent. It searches a local
  copy of the bank's public pages and answers with a native UI card (A2UI).
- `ios/`: the iOS client, built with TCA.
- `web/`: a web client that mirrors the iOS app, served by the backend.
- `backend/evaluation/`: the experiments over the case's test questions.
- `infra/`: the CloudFormation templates for AWS.

## Run it

- Start the backend: `just up`
- Build the web client once: `just web-install`, then `just web-build`. It is
  served at `http://localhost:8000`
- Run its tests: `just test`
- Ask a question from the terminal: `just ask "..."`
- All commands: `just`

It needs an `.env` file with `OPENROUTER_API_KEY`.

Rules for changing this code are in `docs/rules.md`. Coding agents start at
`AGENTS.md`.
test
test
test
test
