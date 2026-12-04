import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from app.access import SESSION_COOKIE, SESSION_SECONDS, new_session, session_is_valid
from app.main import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("CLIENT_TOKEN", "s3cret")
    return TestClient(app)


# 1
def test_a_session_is_valid_until_it_expires(monkeypatch):
    monkeypatch.setenv("CLIENT_TOKEN", "s3cret")
    session = new_session(now=1000)

    assert session_is_valid(session, now=1000 + SESSION_SECONDS - 1)
    assert not session_is_valid(session, now=1000 + SESSION_SECONDS + 1)


def test_a_session_cannot_be_forged_or_outlive_the_token(monkeypatch):
    monkeypatch.setenv("CLIENT_TOKEN", "s3cret")
    session = new_session(now=1000)
    expires, _, signature = session.partition(".")

    assert not session_is_valid(f"{int(expires) + 60}.{signature}", now=1000)
    assert not session_is_valid(None, now=1000)
    assert not session_is_valid("nonsense", now=1000)
    # Rotating the token ends every session.
    monkeypatch.setenv("CLIENT_TOKEN", "another")
    assert not session_is_valid(session, now=1000)


def test_everything_is_open_when_no_token_is_set(monkeypatch):
    monkeypatch.delenv("CLIENT_TOKEN", raising=False)

    assert session_is_valid(None)
    assert TestClient(app).get("/session").json() == {"signed_in": True}


# 2
def test_login_rejects_a_wrong_token(client):
    assert client.get("/session").json() == {"signed_in": False}

    response = client.post("/login", json={"token": "wrong"})

    assert response.status_code == 401
    assert SESSION_COOKIE not in response.cookies
    assert client.get("/session").json() == {"signed_in": False}


# 3
def test_login_gives_a_cookie_that_opens_the_socket(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws"):
            pass

    response = client.post("/login", json={"token": "s3cret"})

    assert response.json() == {"signed_in": True}
    header = response.headers["set-cookie"].lower()
    assert "httponly" in header and "samesite=strict" in header
    assert client.get("/session").json() == {"signed_in": True}
    with client.websocket_connect("/ws") as socket:
        socket.send_text("not json")
        assert socket.receive_json()["type"] == "error"


def test_the_cookie_is_secure_behind_cloudfront(client):
    plain = client.post("/login", json={"token": "s3cret"})
    behind = client.post(
        "/login", json={"token": "s3cret"}, headers={"CloudFront-Forwarded-Proto": "https"}
    )

    assert "secure" not in plain.headers["set-cookie"].lower()
    assert "secure" in behind.headers["set-cookie"].lower()
