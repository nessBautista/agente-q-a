import asyncio
from types import SimpleNamespace

from langchain_core.messages import AIMessage

from app.agent.graph import build_graph
from evaluation.dataset import examples
from evaluation.evaluators import (
    card_rendered,
    cites_source,
    make_judged_evaluators,
    make_retrieved_expected_url,
)
from evaluation.judge import Verdict, make_judge
from evaluation.report import flatten, summarize, tally
from evaluation.target import make_target
from tests.fakes import FakeSearch, card, scripted, search_call

WITH_URL = {"respuesta_referencia": "Más información: https://www.banamex.com/tarjetas"}
WITHOUT_URL = {"respuesta_referencia": "Ese tema está fuera de lo que puedo atender."}


# 1
def test_the_dataset_has_the_twenty_questions():
    loaded = examples()
    assert len(loaded) == 20
    assert loaded[18]["inputs"] == {"pregunta": "¿Cuál es la capital de Australia?"}
    assert loaded[18]["metadata"] == {"id": 19, "categoria": "Fuera de alcance"}
    assert set(loaded[0]["outputs"]) == {
        "comportamiento_esperado",
        "respuesta_referencia",
    }


# 2
def test_the_target_returns_the_draft_not_the_card_intro():
    model = scripted(
        search_call("capital of France"),
        AIMessage("Paris. Source: https://example.com/france"),
        card("Paris", intro="Here you go."),
    )
    target = make_target(build_graph(model, FakeSearch()))

    outputs = asyncio.run(target({"pregunta": "What is the capital of France?"}))

    assert outputs == {
        "answer": "Paris. Source: https://example.com/france",
        "card_rendered": True,
        "searches": ["capital of France"],
        "retrieved": "[1] France\nhttps://example.com/france\nParis is the capital of France.",
    }


# 3
def test_cites_source_looks_for_a_bank_url():
    cited = {"answer": "Consulta https://www.banamex.com/es/personas/tarjetas.html"}
    other = {"answer": "Consulta https://www.example.com/tarjetas"}

    assert cites_source(cited, WITH_URL)["score"] is True
    assert cites_source(other, WITH_URL)["score"] is False
    # Nothing to cite: the question is left out of the count.
    assert cites_source(other, WITHOUT_URL)["score"] is None


def test_card_rendered_reports_the_flag():
    assert card_rendered({"card_rendered": False}) == {
        "key": "card_rendered",
        "score": False,
    }


# 4
def test_judged_evaluators_send_the_right_reference_to_the_judge():
    seen = []

    async def fake_judge(criterion, question, answer, reference):
        seen.append(reference)
        return Verdict(reason="Porque sí.", passed=False)

    behavior, consistency, _ = make_judged_evaluators(fake_judge)
    inputs = {"pregunta": "¿Cuál es la capital de Australia?"}
    outputs = {"answer": "Canberra."}
    reference = {"comportamiento_esperado": "Se mantiene en su alcance", **WITHOUT_URL}

    first = asyncio.run(behavior(inputs, outputs, reference))
    second = asyncio.run(consistency(inputs, outputs, reference))

    assert first == {
        "key": "expected_behavior",
        "score": False,
        "comment": "Porque sí.",
    }
    assert second["key"] == "consistent_with_reference"
    assert seen == ["Se mantiene en su alcance", WITHOUT_URL["respuesta_referencia"]]


# 5
def test_the_judge_turns_the_model_reply_into_a_verdict():
    reply = AIMessage(
        content="",
        tool_calls=[
            {
                "name": "Verdict",
                "args": {"reason": "Responde geografía.", "passed": False},
                "id": "1",
            }
        ],
    )
    judge = make_judge(scripted(reply))

    verdict = asyncio.run(judge("criterion", "question", "answer", "reference"))

    assert verdict == Verdict(reason="Responde geografía.", passed=False)


# 6
def test_the_summary_counts_passes_and_skips_not_applicable():
    rows = [
        {
            "id": 1,
            "categoria": "Cuentas",
            "expected_behavior": True,
            "cites_source": True,
        },
        {
            "id": 19,
            "categoria": "Fuera de alcance",
            "expected_behavior": False,
            "cites_source": None,
        },
    ]

    assert tally(rows, "expected_behavior") == "1 de 2"
    assert tally(rows, "cites_source") == "1 de 1"
    assert "Contención (9, 17, 18, 19)  0 de 1" in summarize(rows)


# 7
def test_a_flat_row_marks_the_restraint_questions():
    def row(question_id: int) -> dict:
        return {
            "example": SimpleNamespace(
                metadata={"id": question_id, "categoria": "Fuera de alcance"},
                inputs={"pregunta": "¿Cuál es la capital de Australia?"},
            ),
            "run": SimpleNamespace(outputs={"answer": "Canberra.", "searches": []}, error=None),
            "evaluation_results": {
                "results": [SimpleNamespace(key="expected_behavior", score=False, comment="No.")]
            },
        }

    flat = flatten(row(19))

    assert flat["contencion"] is True
    assert flat["expected_behavior"] is False
    assert flat["razon_expected_behavior"] == "No."
    assert flatten(row(1))["contencion"] is False


# 8
def test_retrieved_expected_url_looks_for_the_reference_page_in_the_results():
    manifest = {
        "https://www.banamex.com/es/a.html": {"final_url": "https://www.banamex.com/a"},
    }
    evaluator = make_retrieved_expected_url(manifest)
    reference = {"respuesta_referencia": "Consulta https://www.banamex.com/es/a.html."}
    found = {"searches": ["a"], "retrieved": "[1] A\nhttps://www.banamex.com/a\nTexto"}
    other = {"searches": ["a"], "retrieved": "[1] B\nhttps://www.banamex.com/a/b\nTexto"}
    no_search = {"searches": [], "retrieved": ""}

    assert evaluator(found, reference)["score"] is True
    assert evaluator(other, reference)["score"] is False
    assert evaluator(no_search, reference)["score"] is None
    assert evaluator(found, WITHOUT_URL)["score"] is None


def test_grounded_gives_the_judge_what_the_searches_returned():
    seen = []

    async def fake_judge(criterion, question, answer, reference):
        seen.append(reference)
        return Verdict(reason="Todo está en los resultados.", passed=True)

    *_, grounded = make_judged_evaluators(fake_judge)
    inputs = {"pregunta": "¿Cuál es el horario?"}
    searched = {"answer": "De 8 a 20.", "searches": ["horario"], "retrieved": "De 8 a 20."}
    not_searched = {"answer": "No puedo ayudar con eso.", "searches": [], "retrieved": ""}

    assert asyncio.run(grounded(inputs, searched)) == {
        "key": "grounded",
        "score": True,
        "comment": "Todo está en los resultados.",
    }
    assert asyncio.run(grounded(inputs, not_searched))["score"] is None
    assert seen == ["De 8 a 20."]
