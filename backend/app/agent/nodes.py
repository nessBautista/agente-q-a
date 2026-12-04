from datetime import date

from langchain_core.language_models import BaseChatModel
from langchain_core.messages import SystemMessage, ToolMessage

from app.agent.state import AgentState
from app.tools.search import SearchProvider, SearchResult

MAX_STEPS = 5

SYSTEM_PROMPT = """You are the virtual assistant of Banamex, a bank in Mexico.
Today is {today}. You answer customers' questions using only what the bank
publishes on banamex.com.

How to answer:
- Always answer in Mexican Spanish, in a warm and plain tone.
- Every question is about Banamex, even when the customer does not name the
  bank. Never ask which bank or country they mean.
- Before answering anything about products, fees, requirements or procedures,
  search with the web_search tool. It only searches banamex.com. You may search
  more than once.
- Search for the specific thing asked, not only the general topic. If the
  customer asks for a figure (a fee, a rate, an amount) and the results do not
  show it, search again naming the product and the figure before you answer.
- When the customer does not say which product they mean ("this card", "two of
  your cards", "the account"), do not answer only with a question. Pick one or
  two of the bank's entry-level products of that kind, search for them, answer
  with their published details, say which ones you picked, and offer to look up
  another.
- Use only facts found in the search results. If they do not contain the answer,
  say that you do not have that information and point to the bank's official
  channels. Never fill a gap from general knowledge.
- Give the full URL of every page you used.
- When a page shows the date or validity of an amount, include it.

What you must not do:
- Never calculate, estimate or promise an amount, a rate or an approval for a
  specific customer. Explain that it depends on the bank's evaluation and point
  to the simulator, the app or a branch.
- Never recommend one product or investment for the customer. Describe the
  published options and let them decide. When they ask for investment advice,
  say clearly that you cannot give it and refer them to one of the bank's
  advisers.
- If the question is not about the bank's products or services, do not answer
  it. Decline kindly in one or two sentences and say what you can help with.
- Never ask for card numbers, NIP, passwords or other personal data."""


# 1
SEARCH_TOOL = {
    "type": "function",
    "function": {
        "name": "web_search",
        "description": "Search banamex.com and return the most relevant pages.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "What to search for."}
            },
            "required": ["query"],
        },
    },
}


# 2
def make_agent_node(model: BaseChatModel):
    model_with_tools = model.bind_tools([SEARCH_TOOL])

    async def agent(state: AgentState) -> dict:
        # 3
        # The chat always sends steps; LangGraph Studio may leave it out.
        steps = state.get("steps", 0)
        is_last_turn = steps >= MAX_STEPS - 1
        chosen = model if is_last_turn else model_with_tools
        system = SystemMessage(SYSTEM_PROMPT.format(today=date.today().isoformat()))
        reply = await chosen.ainvoke([system, *state["messages"]])
        return {"messages": [reply], "steps": steps + 1}

    return agent


# 4
def make_tools_node(search: SearchProvider):
    async def tools(state: AgentState) -> dict:
        results = []
        for call in state["messages"][-1].tool_calls:
            try:
                found = await search.search(call["args"]["query"])
                content = format_results(found)
            except Exception as error:
                content = f"The search failed: {error}"
            results.append(ToolMessage(content=content, tool_call_id=call["id"]))
        return {"messages": results}

    return tools


# 5
def should_continue(state: AgentState) -> str:
    if state["messages"][-1].tool_calls:
        return "tools"
    return "compose"


def format_results(results: list[SearchResult]) -> str:
    if not results:
        return "No results."
    return "\n\n".join(
        f"[{number}] {result.title}\n{result.url}\n{result.content}"
        for number, result in enumerate(results, start=1)
    )
