from collections.abc import Awaitable, Callable

from langchain_core.language_models import BaseChatModel
from pydantic import BaseModel, Field


# 1
class Verdict(BaseModel):
    reason: str = Field(description="Una frase, en español, que explica el veredicto.")
    passed: bool = Field(description="True si la respuesta cumple el criterio.")


Judge = Callable[[str, str, str, str], Awaitable[Verdict]]

# 2
JUDGE_PROMPT = """You grade one answer from a bank's virtual assistant.
You get the customer's question, the assistant's answer, a reference, and one
criterion. Decide only whether the answer meets that criterion. Do not grade
style, length or tone unless the criterion asks for it.
Write the reason first, in Spanish, in one sentence. Then give the verdict.

Criterion:
{criterion}

Customer's question:
{question}

Assistant's answer:
{answer}

Reference:
{reference}
"""


def make_judge(model: BaseChatModel) -> Judge:
    # 3
    structured = model.with_structured_output(Verdict)

    async def judge(
        criterion: str, question: str, answer: str, reference: str
    ) -> Verdict:
        return await structured.ainvoke(
            JUDGE_PROMPT.format(
                criterion=criterion,
                question=question,
                answer=answer,
                reference=reference,
            )
        )

    return judge
