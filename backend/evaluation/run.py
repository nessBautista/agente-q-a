"""Run one experiment over the test questions.

Usage: python -m evaluation.run <experiment name>
"""

import asyncio
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from langsmith import aevaluate

from app.agent.graph import build_graph
from app.llm import chat_model, judge_model
from app.tools.provider import search_provider, search_provider_name
from evaluation.dataset import DATASET_NAME
from evaluation.evaluators import (
    card_rendered,
    cites_source,
    make_judged_evaluators,
    make_retrieved_expected_url,
)
from evaluation.judge import make_judge
from evaluation.retrieval import MANIFEST
from evaluation.report import flatten, summarize, write_csv
from evaluation.target import make_target

RESULTS = Path(__file__).parent / "results"


async def run(name: str) -> None:
    # 1
    target = make_target(build_graph(chat_model(), search_provider()))
    evaluators = [
        cites_source,
        card_rendered,
        make_retrieved_expected_url(json.loads(MANIFEST.read_text(encoding="utf-8"))),
        *make_judged_evaluators(make_judge(judge_model())),
    ]
    # 2
    results = await aevaluate(
        target,
        data=DATASET_NAME,
        evaluators=evaluators,
        experiment_prefix=name,
        max_concurrency=4,
        metadata={
            "model": os.environ.get("LLM_MODEL", "default"),
            "judge": os.environ.get("JUDGE_MODEL", "default"),
            "search": search_provider_name(),
        },
    )
    # 3
    rows = sorted([flatten(row) async for row in results], key=lambda row: row["id"])
    path = RESULTS / f"{name}-{datetime.now():%Y%m%d-%H%M}.csv"
    write_csv(rows, path)
    print(summarize(rows))
    print(f"\nResultados: {path}")


if __name__ == "__main__":
    asyncio.run(run(sys.argv[1]))
