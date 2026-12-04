import json

import pytest
from fastapi.testclient import TestClient
from langchain_core.messages import AIMessage
from starlette.websockets import WebSocketDisconnect

from app.llm import chat_model
from app.main import app
from app.tools.provider import search_provider
from tests.fakes import FakeSearch, card, scripted, search_call

client = TestClient(app)


def question(text: str = "Capital of France?", thread_id: str = "thread-1") -> str:
    return json.dumps({"type": "user_message", "thread_id": thread_id, "text": text})


def use_model(*replies: AIMessage) -> None:
    model = scripted(*replies)
    app.dependency_overrides[chat_model] = lambda: model


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    monkeypatch.delenv("CLIENT_TOKEN", raising=False)
    use_model(AIMessage("Paris."), card("Paris."))
    app.dependency_overrides[search_provider] = lambda: FakeSearch()
    yield
    app.dependency_overrides.clear()


def events_until_done(socket) -> list[dict]:
    events = []
    while True:
        events.append(socket.receive_json())
        if events[-1]["type"] in ("run_finished", "error"):
            return events


def types(events: list[dict]) -> list[str]:
    return [event["type"] for event in events]


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_ready_reports_presence_not_values(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    monkeypatch.delenv("TAVILY_API_KEY", raising=False)
    assert client.get("/ready").json() == {
        "openrouter_api_key": True,
        "tavily_api_key": False,
        "client_token": False,
    }


# 1
def test_an_answer_arrives_as_text_and_a_card():
    with client.websocket_connect("/ws") as socket:
        socket.send_text(question(thread_id="card"))
        events = events_until_done(socket)

    assert types(events) == ["run_started", "step", "text", "a2ui", "run_finished"]
    assert events[1]["summary"] == "Preparando la respuesta"
    assert events[2]["text"] == "Here you go."
    assert events[3]["messages"][0]["createSurface"]["surfaceId"] == "answer"


def test_a_search_is_reported_as_steps_before_the_answer():
    use_model(search_call("capital of France"), AIMessage("Paris."), card("Paris."))
    with client.websocket_connect("/ws") as socket:
        socket.send_text(question(thread_id="search"))
        events = events_until_done(socket)

    assert types(events) == [
        "run_started",
        "step",
        "step",
        "step",
        "text",
        "a2ui",
        "run_finished",
    ]
    assert [event["summary"] for event in events[1:4]] == [
        "Buscando: capital of France",
        "Leyendo los resultados",
        "Preparando la respuesta",
    ]


# 2
def test_rejected_ui_falls_back_to_text_only():
    bad = card("Paris.", component="Carousel")
    use_model(AIMessage("Paris."), bad, bad)
    with client.websocket_connect("/ws") as socket:
        socket.send_text(question(thread_id="fallback"))
        events = events_until_done(socket)

    assert types(events) == ["run_started", "step", "text", "run_finished"]
    assert events[2]["text"] == "Paris."


# 3
def test_a_button_tap_starts_a_run_with_its_message():
    tap = {"type": "ui_action", "thread_id": "tap", "name": "ask", "message": "More?"}
    with client.websocket_connect("/ws") as socket:
        socket.send_text(json.dumps(tap))
        events = events_until_done(socket)

    assert types(events) == ["run_started", "step", "text", "a2ui", "run_finished"]


def test_a_malformed_message_gets_an_error_and_the_socket_stays_open():
    with client.websocket_connect("/ws") as socket:
        socket.send_text("hello")
        assert socket.receive_json()["type"] == "error"
        socket.send_text(question(thread_id="malformed"))
        assert socket.receive_json()["type"] == "run_started"


def test_a_failing_model_becomes_an_error_event():
    use_model()
    with client.websocket_connect("/ws") as socket:
        socket.send_text(question(thread_id="failing"))
        events = events_until_done(socket)

    assert events[-1] == {
        "type": "error",
        "run_id": events[0]["run_id"],
        "message": "No se pudo completar la respuesta.",
    }


def test_socket_requires_the_token_when_one_is_set(monkeypatch):
    monkeypatch.setenv("CLIENT_TOKEN", "s3cret")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws"):
            pass
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws", headers={"Authorization": "Bearer wrong"}):
            pass
    # A token in the address no longer counts: addresses end up in logs.
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws?token=s3cret"):
            pass
    with client.websocket_connect(
        "/ws", headers={"Authorization": "Bearer s3cret"}
    ) as socket:
        socket.send_text(question(thread_id="token"))
        assert socket.receive_json()["type"] == "run_started"
