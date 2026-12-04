from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import serve_web


def test_the_web_app_is_served_when_it_was_built(tmp_path):
    (tmp_path / "index.html").write_text("<h1>agent-chat</h1>", encoding="utf-8")
    app = FastAPI()

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    serve_web(app, tmp_path)
    client = TestClient(app)

    assert client.get("/").text == "<h1>agent-chat</h1>"
    assert client.get("/health").json() == {"status": "ok"}


def test_nothing_is_served_when_it_was_not_built(tmp_path):
    app = FastAPI()
    serve_web(app, tmp_path / "missing")

    assert TestClient(app).get("/").status_code == 404
