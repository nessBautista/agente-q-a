"""Measure the search tool on its own: does it find the page of each reference answer?

Usage: python -m evaluation.retrieval
"""

import asyncio
import json
import re
from pathlib import Path

from app.tools.local import local_search_provider
from app.tools.search import SearchProvider
from evaluation.dataset import examples

MANIFEST = Path(__file__).parent.parent / "corpus" / "manifest.json"
TOP = 5


# 1
def expected_urls(reference: str, manifest: dict) -> set[str]:
    cited = [url.rstrip(".,") for url in re.findall(r"https?://\S+", reference)]
    return {manifest[url]["final_url"] for url in cited if url in manifest}


# 2
async def rank(search: SearchProvider, question: str, expected: set[str]) -> int | None:
    results = await search.search(question, max_results=TOP)
    for position, result in enumerate(results, start=1):
        if result.url in expected:
            return position
    return None


async def main() -> None:
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    search = local_search_provider()
    found = total = 0
    for example in examples():
        expected = expected_urls(example["outputs"]["respuesta_referencia"], manifest)
        if not expected:
            continue
        position = await rank(search, example["inputs"]["pregunta"], expected)
        total += 1
        found += position is not None
        # 3
        mark = f"posición {position}" if position else "no está"
        print(f"{example['metadata']['id']:>2}  {mark:<12} {example['inputs']['pregunta']}")
    print(f"\nPágina esperada entre los {TOP} primeros: {found} de {total}")


if __name__ == "__main__":
    asyncio.run(main())
