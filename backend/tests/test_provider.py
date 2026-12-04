from app.tools import provider
from app.tools.provider import search_provider


def test_the_local_index_is_the_default(monkeypatch):
    monkeypatch.delenv("SEARCH_PROVIDER", raising=False)
    monkeypatch.setattr(provider, "local_search_provider", lambda: "local")

    assert search_provider() == "local"


def test_tavily_can_be_selected(monkeypatch):
    monkeypatch.setenv("SEARCH_PROVIDER", "tavily")
    monkeypatch.setattr(provider, "tavily_search_provider", lambda: "tavily")

    assert search_provider() == "tavily"
