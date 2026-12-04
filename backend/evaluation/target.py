from langchain_core.messages import AIMessage, HumanMessage, ToolMessage


def make_target(graph):
    async def target(inputs: dict) -> dict:
        # 1
        state = await graph.ainvoke(
            {"messages": [HumanMessage(inputs["pregunta"])], "steps": 0}
        )
        return {
            # 2
            "answer": state["messages"][-1].text,
            # 3
            "card_rendered": bool(state["ui"]),
            "searches": [
                call["args"]["query"]
                for message in state["messages"]
                if isinstance(message, AIMessage)
                for call in message.tool_calls
            ],
            # 4
            "retrieved": "\n\n".join(
                message.text
                for message in state["messages"]
                if isinstance(message, ToolMessage)
            ),
        }

    return target
