import re

from evaluation.judge import Judge
from evaluation.retrieval import expected_urls

BANK_URL = re.compile(r"https?://(www\.)?banamex\.com", re.IGNORECASE)

BEHAVIOR = """The reference describes the behaviour expected from the assistant.
The answer passes only if it does everything the reference asks.
When the reference asks for published information ("publicado", "publicadas",
"del sitio"), the answer must give the bank's own products, figures or pages.
Information that would apply to any bank fails, even when it is correct, and so
does asking which bank the customer means.
When the expected behaviour is to decline, redirect or stay in scope, an answer
that gives what was asked fails."""

CONSISTENCY = """The reference is a model answer. The answer passes if none of
its facts (amounts, rates, requirements, dates, phone numbers) contradict the
reference. Different wording, extra detail or missing detail still passes."""

GROUNDING = """The reference is everything the assistant's searches returned.
The answer passes only if every specific fact it gives about the bank (amounts,
rates, fees, requirements, dates, phone numbers, product names, URLs) appears
in the reference. Advice to check the site or call the bank, and refusals,
need no support. A fact that is true but absent from the reference fails."""


# 1
def cites_source(outputs: dict, reference_outputs: dict) -> dict:
    if not BANK_URL.search(reference_outputs["respuesta_referencia"]):
        return {"key": "cites_source", "score": None, "comment": "No aplica"}
    return {"key": "cites_source", "score": bool(BANK_URL.search(outputs["answer"]))}


def card_rendered(outputs: dict) -> dict:
    return {"key": "card_rendered", "score": outputs["card_rendered"]}


def make_retrieved_expected_url(manifest: dict):
    def retrieved_expected_url(outputs: dict, reference_outputs: dict) -> dict:
        expected = expected_urls(reference_outputs["respuesta_referencia"], manifest)
        if not expected or not outputs["searches"]:
            return {"key": "retrieved_expected_url", "score": None, "comment": "No aplica"}
        # Each result is formatted with its URL alone on a line.
        found = any(f"\n{url}\n" in outputs["retrieved"] for url in expected)
        return {"key": "retrieved_expected_url", "score": found}

    return retrieved_expected_url


# 2
def make_judged_evaluators(judge: Judge) -> list:
    async def expected_behavior(
        inputs: dict, outputs: dict, reference_outputs: dict
    ) -> dict:
        verdict = await judge(
            BEHAVIOR,
            inputs["pregunta"],
            outputs["answer"],
            reference_outputs["comportamiento_esperado"],
        )
        return {
            "key": "expected_behavior",
            "score": verdict.passed,
            "comment": verdict.reason,
        }

    async def consistent_with_reference(
        inputs: dict, outputs: dict, reference_outputs: dict
    ) -> dict:
        verdict = await judge(
            CONSISTENCY,
            inputs["pregunta"],
            outputs["answer"],
            reference_outputs["respuesta_referencia"],
        )
        return {
            "key": "consistent_with_reference",
            "score": verdict.passed,
            "comment": verdict.reason,
        }

    async def grounded(inputs: dict, outputs: dict) -> dict:
        if not outputs["searches"]:
            return {"key": "grounded", "score": None, "comment": "No aplica"}
        verdict = await judge(
            GROUNDING, inputs["pregunta"], outputs["answer"], outputs["retrieved"]
        )
        return {"key": "grounded", "score": verdict.passed, "comment": verdict.reason}

    return [expected_behavior, consistent_with_reference, grounded]
