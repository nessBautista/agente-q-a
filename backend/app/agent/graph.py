from langchain_core.language_models import BaseChatModel
from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import END, START, StateGraph

from app.agent.compose import make_compose_node
from app.agent.nodes import make_agent_node, make_tools_node, should_continue
from app.agent.state import AgentState
from app.tools.search import SearchProvider


def build_graph(
    model: BaseChatModel,
    search: SearchProvider,
    checkpointer: BaseCheckpointSaver | None = None,
):
    graph = StateGraph(AgentState)
    # 1
    graph.add_node("agent", make_agent_node(model))
    graph.add_node("tools", make_tools_node(search))
    graph.add_node("compose", make_compose_node(model))
    # 2
    graph.add_edge(START, "agent")
    graph.add_conditional_edges("agent", should_continue, ["tools", "compose"])
    graph.add_edge("tools", "agent")
    graph.add_edge("compose", END)
    # 3
    return graph.compile(checkpointer=checkpointer)
