import asyncio

from app.tools.search import SearchResult
from app.tools.tavily import BANK_DOMAINS, TavilySearch, tavily_search_provider


class RecordingClient:
    def __init__(self) -> None:
        self.calls: list[dict] = []

    async def search(self, query: str, **options) -> dict:
        self.calls.append({"query": query, **options})
        return {
            "results": [
                {
                    "title": "Tarjetas",
                    "url": "https://www.banamex.com/tarjetas",
                    "content": "Requisitos.",
                    "score": 0.9,
                }
            ]
        }


def test_the_search_is_limited_to_the_given_domains():
    search = TavilySearch(api_key="test", domains=["banamex.com"])
    search._client = RecordingClient()

    results = asyncio.run(search.search("requisitos tarjeta"))

    assert search._client.calls == [
        {
            "query": "requisitos tarjeta",
            "max_results": 5,
            "include_domains": ["banamex.com"],
        }
    ]
    assert results == [
        SearchResult(
            title="Tarjetas",
            url="https://www.banamex.com/tarjetas",
            content="Requisitos.",
        )
    ]


def test_the_real_provider_only_searches_the_bank():
    assert BANK_DOMAINS == ["banamex.com"]
    assert tavily_search_provider()._domains == BANK_DOMAINS
