import os

from app.tools.local import local_search_provider
from app.tools.search import SearchProvider
from app.tools.tavily import tavily_search_provider


def search_provider_name() -> str:
    return os.environ.get("SEARCH_PROVIDER", "local")


# "local" searches our own copy of the bank's pages. "tavily" searches the live site.
def search_provider() -> SearchProvider:
    if search_provider_name() == "tavily":
        return tavily_search_provider()
    return local_search_provider()
