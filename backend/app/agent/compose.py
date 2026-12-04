import logging

from a2ui.core.exceptions import A2uiError
from langchain_core.language_models import BaseChatModel
from langchain_core.messages import HumanMessage, SystemMessage

from app.agent.state import AgentState
from app.ui import a2ui

# 1
COMPOSE_PROMPT = """You turn a finished answer into a small native UI card for a
mobile chat app.

Rules:
- Write one short plain-text sentence that leads into the answer, without
  mentioning cards or UI. Then write exactly one A2UI block.
- The card must contain the whole answer. Do not add facts that are not in it.
- Use a Card as the root component with a Column inside it.
- Use Text components for the content. Text supports simple Markdown.
- End the card with one to three Buttons that offer useful follow-up questions.
  Give each Button this action, with the follow-up question as the userMessage:
  {"event": {"name": "ask", "userMessage": "<the follow-up question>"}}
- Use "answer" as the surfaceId.
- Everything the customer reads is in Spanish: the sentence, the card's texts and
  the Buttons' labels and questions.
- Keep every URL that appears in the answer.
- The follow-up questions must be about the bank's products and services.
"""

MAX_ATTEMPTS = 2

logger = logging.getLogger(__name__)


def make_compose_node(model: BaseChatModel):
    # 2
    system = SystemMessage(COMPOSE_PROMPT + "\n" + a2ui.instructions())

    async def compose(state: AgentState) -> dict:
        # 3
        draft = state["messages"][-1].text
        question = next(
            message.text
            for message in reversed(state["messages"])
            if isinstance(message, HumanMessage)
        )
        conversation = [
            system,
            HumanMessage(f"Question:\n{question}\n\nAnswer to present:\n{draft}"),
        ]

        for _ in range(MAX_ATTEMPTS):
            reply = await model.ainvoke(conversation)
            # 4
            try:
                text, ui = a2ui.parse(reply.text)
            except A2uiError as error:
                # 5
                logger.warning("A2UI rejected: %s", error)
                conversation += [
                    reply,
                    HumanMessage(
                        f"That A2UI block was rejected: {error}\n"
                        "Write the reply again with a corrected block."
                    ),
                ]
                continue
            if ui:
                return {"answer": text, "ui": ui}
            break

        # 6
        return {"answer": draft, "ui": []}

    return compose
