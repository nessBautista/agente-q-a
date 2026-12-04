"""The chat's graph, exported for LangGraph Studio (`just lang-studio`).

Studio keeps its own conversation memory, so the graph is built without the
server's checkpointer. Everything else is what the chat runs.
"""

from app.agent.graph import build_graph
from app.llm import chat_model
from app.tools.provider import search_provider

graph = build_graph(chat_model(), search_provider())
