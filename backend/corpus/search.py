"""Search the local index from a terminal and print what comes back.

Usage: python -m corpus.search "<query>"
"""

import asyncio
import sys

from app.tools.local import local_search_provider


async def main(query: str) -> None:
    for number, result in enumerate(
        await local_search_provider().search(query), start=1
    ):
        print(f"[{number}] {result.title}\n    {result.url}")
        print("    " + result.content.replace("\n", "\n    ")[:400] + "\n")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
