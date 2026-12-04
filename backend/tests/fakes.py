from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
from langchain_core.messages import AIMessage
import json

from app.tools.search import SearchResult


# 1
class ScriptedModel(GenericFakeChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def scripted(*replies: AIMessage) -> ScriptedModel:
    return ScriptedModel(messages=iter(replies))


# 2
def search_call(query: str, call_id: str = "call-1") -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": "web_search", "args": {"query": query}, "id": call_id}],
    )


CATALOG_ID = "https://a2ui.org/specification/v1_0/catalogs/basic/catalog.json"


def card(text: str, intro: str = "Here you go.", component: str = "Card") -> AIMessage:
    surface = {
        "version": "1.0",
        "createSurface": {
            "surfaceId": "answer",
            "catalogId": CATALOG_ID,
            "components": [
                {"id": "root", "component": component, "child": "body"},
                {"id": "body", "component": "Text", "text": text},
            ],
        },
    }
    return AIMessage(f"{intro}\n<a2ui-json>\n{json.dumps([surface])}\n</a2ui-json>")


# 3
class FakeSearch:
    def __init__(self) -> None:
        self.queries: list[str] = []

    async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        self.queries.append(query)
        return [
            SearchResult(
                title="France",
                url="https://example.com/france",
                content="Paris is the capital of France.",
            )
        ]


class BrokenSearch:
    async def search(self, query: str, max_results: int = 5) -> list[SearchResult]:
        raise RuntimeError("search is down")
