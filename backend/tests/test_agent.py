import asyncio

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage
from langgraph.checkpoint.memory import InMemorySaver

from app.agent.graph import build_graph
from app.agent.nodes import MAX_STEPS
from tests.fakes import BrokenSearch, FakeSearch, card, scripted, search_call

# The compose node asks the model once more. A reply with no A2UI block makes it
# fall back to the plain answer, which is all the loop tests need.
NO_UI = AIMessage("Nothing to draw.")


def ask(graph, text: str, thread_id: str = "thread-1") -> dict:
    return asyncio.run(
        graph.ainvoke(
            {"messages": [HumanMessage(text)], "steps": 0},
            {"configurable": {"thread_id": thread_id}},
        )
    )


def test_answers_directly_when_no_search_is_needed():
    search = FakeSearch()
    graph = build_graph(scripted(AIMessage("Four."), NO_UI), search)

    state = ask(graph, "What is 2 + 2?")

    assert state["messages"][-1].text == "Four."
    assert state["steps"] == 1
    assert search.queries == []


def test_searches_then_answers():
    search = FakeSearch()
    model = scripted(search_call("capital of France"), AIMessage("Paris."), NO_UI)
    graph = build_graph(model, search)

    state = ask(graph, "What is the capital of France?")

    kinds = [type(message) for message in state["messages"]]
    assert kinds == [HumanMessage, AIMessage, ToolMessage, AIMessage]
    assert search.queries == ["capital of France"]
    assert "Paris is the capital" in state["messages"][2].content
    assert state["messages"][-1].text == "Paris."
    assert state["steps"] == 2


def test_a_failed_search_is_reported_to_the_model_not_raised():
    model = scripted(search_call("anything"), AIMessage("I could not search."), NO_UI)
    graph = build_graph(model, BrokenSearch())

    state = ask(graph, "What happened today?")

    assert "The search failed" in state["messages"][2].content
    assert state["messages"][-1].text == "I could not search."


def test_stops_at_the_step_limit():
    search = FakeSearch()
    replies = [search_call(f"query {n}", f"call-{n}") for n in range(MAX_STEPS - 1)]
    model = scripted(*replies, AIMessage("Best effort answer."), NO_UI)
    graph = build_graph(model, search)

    state = ask(graph, "Something hard")

    assert state["steps"] == MAX_STEPS
    assert len(search.queries) == MAX_STEPS - 1
    assert state["messages"][-1].text == "Best effort answer."


def test_remembers_the_thread():
    model = scripted(AIMessage("Paris."), NO_UI, AIMessage("About two million."), NO_UI)
    graph = build_graph(model, FakeSearch(), checkpointer=InMemorySaver())

    ask(graph, "What is the capital of France?", thread_id="a")
    state = ask(graph, "And its population?", thread_id="a")

    assert [message.text for message in state["messages"]] == [
        "What is the capital of France?",
        "Paris.",
        "And its population?",
        "About two million.",
    ]


# 1
def test_compose_turns_the_answer_into_a_card():
    model = scripted(AIMessage("Paris."), card("Paris."))
    state = ask(build_graph(model, FakeSearch()), "Capital of France?")

    assert state["answer"] == "Here you go."
    surface = state["ui"][0]["createSurface"]
    assert [part["component"] for part in surface["components"]] == ["Card", "Text"]


# 2
def test_compose_retries_once_when_the_ui_is_rejected():
    model = scripted(
        AIMessage("Paris."),
        card("Paris.", component="Carousel"),
        card("Paris.", intro="Second try."),
    )
    state = ask(build_graph(model, FakeSearch()), "Capital of France?")

    assert state["answer"] == "Second try."
    assert state["ui"][0]["createSurface"]["components"][0]["component"] == "Card"


# 3
def test_compose_falls_back_to_plain_text_after_two_rejections():
    model = scripted(
        AIMessage("Paris."),
        card("Paris.", component="Carousel"),
        card("Paris.", component="Carousel"),
    )
    state = ask(build_graph(model, FakeSearch()), "Capital of France?")

    assert state["answer"] == "Paris."
    assert state["ui"] == []


# 4
def test_the_card_is_not_added_to_the_conversation():
    model = scripted(AIMessage("Paris."), card("Paris."))
    state = ask(build_graph(model, FakeSearch()), "Capital of France?")

    assert [message.text for message in state["messages"]] == [
        "Capital of France?",
        "Paris.",
    ]
