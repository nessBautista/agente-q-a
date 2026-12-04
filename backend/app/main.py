import logging
import os
from pathlib import Path
from uuid import uuid4

from fastapi import Depends, FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage
from langgraph.checkpoint.memory import InMemorySaver
from pydantic import BaseModel, TypeAdapter, ValidationError

from app.access import (
    SESSION_COOKIE,
    SESSION_SECONDS,
    new_session,
    session_is_valid,
    token_is_valid,
)
from app.agent.graph import build_graph
from app.llm import chat_model
from app.protocol import (
    A2ui,
    ClientEvent,
    Error,
    RunFinished,
    RunStarted,
    ServerEvent,
    Step,
    Text,
    UserMessage,
)
from app.tools.search import SearchProvider
from app.tools.provider import search_provider

app = FastAPI(title="agent-chat")
logger = logging.getLogger("uvicorn.error")

# The settings the server expects from its environment. On AWS they come from
# Secrets Manager; on your Mac they come from the .env file, if you made one.
SETTINGS = ["OPENROUTER_API_KEY", "TAVILY_API_KEY", "CLIENT_TOKEN"]

MEMORY = InMemorySaver()

# 1
CLIENT_EVENT = TypeAdapter(ClientEvent)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, bool]:
    return {name.lower(): bool(os.environ.get(name)) for name in SETTINGS}


def bearer_token(socket: WebSocket) -> str | None:
    scheme, _, token = socket.headers.get("authorization", "").partition(" ")
    return token if scheme.lower() == "bearer" and token else None


class Login(BaseModel):
    token: str


# The web client's two questions: "am I in?" and "let me in".
@app.get("/session")
def session(request: Request) -> dict[str, bool]:
    return {"signed_in": session_is_valid(request.cookies.get(SESSION_COOKIE))}


@app.post("/login")
def login(body: Login, request: Request, response: Response) -> dict[str, bool]:
    if not token_is_valid(body.token):
        response.status_code = 401
        return {"signed_in": False}
    response.set_cookie(
        SESSION_COOKIE,
        new_session(),
        max_age=SESSION_SECONDS,
        httponly=True,
        samesite="strict",
        # CloudFront adds this header. Over https the cookie never travels in the clear.
        secure=request.headers.get("cloudfront-forwarded-proto") == "https",
    )
    return {"signed_in": True}


async def send(socket: WebSocket, event: ServerEvent) -> None:
    await socket.send_text(event.model_dump_json())


def agent_graph(
    model: BaseChatModel = Depends(chat_model),
    search: SearchProvider = Depends(search_provider),
):
    return build_graph(model, search, checkpointer=MEMORY)


# 2
def describe(node: str, change: dict) -> str | None:
    if node == "tools":
        return "Leyendo los resultados"
    if node == "agent":
        calls = change["messages"][-1].tool_calls
        if not calls:
            return "Preparando la respuesta"
        queries = ", ".join(call["args"].get("query", "") for call in calls)
        return f"Buscando: {queries}"
    return None


async def run(socket: WebSocket, raw: str, graph) -> None:
    # 3
    try:
        event = CLIENT_EVENT.validate_json(raw)
    except ValidationError:
        await send(socket, Error(message="Expected a user_message or ui_action event."))
        return
    text = event.text if isinstance(event, UserMessage) else event.message

    run_id = uuid4().hex
    await send(socket, RunStarted(run_id=run_id))
    question = {"messages": [HumanMessage(text)], "steps": 0}
    config = {"configurable": {"thread_id": event.thread_id}}
    answer, ui = "", []
    try:
        async for update in graph.astream(question, config, stream_mode="updates"):
            for node, change in update.items():
                # 4
                if node == "compose":
                    answer, ui = change["answer"], change["ui"]
                elif summary := describe(node, change):
                    await send(socket, Step(run_id=run_id, node=node, summary=summary))
    except Exception:
        logger.exception("run %s failed", run_id)
        await send(
            socket, Error(run_id=run_id, message="No se pudo completar la respuesta.")
        )
        return

    # 5
    if answer:
        await send(socket, Text(run_id=run_id, text=answer))
    if ui:
        await send(socket, A2ui(run_id=run_id, messages=ui))
    await send(socket, RunFinished(run_id=run_id))


@app.websocket("/ws")
async def chat(socket: WebSocket, graph=Depends(agent_graph)) -> None:
    # iOS proves itself with the token; a browser with the cookie from /login.
    allowed = token_is_valid(bearer_token(socket)) or session_is_valid(
        socket.cookies.get(SESSION_COOKIE)
    )
    if not allowed:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        while True:
            await run(socket, await socket.receive_text(), graph)
    except WebSocketDisconnect:
        pass


# 6
WEB_DIR = Path(__file__).parent.parent / "web_dist"


def serve_web(app: FastAPI, directory: Path = WEB_DIR) -> None:
    if directory.is_dir():
        app.mount("/", StaticFiles(directory=directory, html=True), name="web")


# Keep this last: a mount at "/" answers every path the routes above did not.
serve_web(app)
