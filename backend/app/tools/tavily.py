import os

from tavily import AsyncTavilyClient

from app.tools.search import SearchProvider, SearchResult

BANK_DOMAINS = ["banamex.com"]


class TavilySearch:
    def __init__(self, api_key: str, domains: list[str] | None = None) -> None:
        self._client = AsyncTavilyClient(api_key=api_key)
        self._domains = domains

    async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        response = await self._client.search(
            query, max_results=max_results, include_domains=self._domains
        )
        return [
            SearchResult(title=item["title"], url=item["url"], content=item["content"])
            for item in response["results"]
        ]


def tavily_search_provider() -> SearchProvider:
    return TavilySearch(
        api_key=os.environ.get("TAVILY_API_KEY") or "missing", domains=BANK_DOMAINS
    )
