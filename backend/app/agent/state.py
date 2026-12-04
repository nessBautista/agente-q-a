from typing import Annotated, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict):
    # 1
    messages: Annotated[list[AnyMessage], add_messages]
    # 2
    steps: int
    answer: str
    ui: list[dict]
