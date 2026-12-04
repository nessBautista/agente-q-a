"""Build the search index from the collected pages.

Usage: python -m corpus.index
"""

import json
import shutil
from pathlib import Path

from app.llm import embedding_model
from app.tools.local import INDEX_DIR, open_collection
from corpus.chunk import split

HERE = Path(__file__).parent


# 1
def records() -> list[dict]:
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    pages = {
        url: (HERE / entry["file"]).read_text(encoding="utf-8")
        for url, entry in manifest.items()
        if entry["status"] == 200
    }

    found = []
    for url, text in pages.items():
        entry = manifest[url]
        for number, chunk in enumerate(split(text)):
            found.append(
                {
                    "id": f"{Path(entry['file']).stem}-{number}",
                    # 2
                    "document": f"{entry['title']}\n{chunk}",
                    # 3
                    "metadata": {
                        "url": entry["final_url"],
                        "title": entry["title"],
                        "section": entry["section"],
                    },
                }
            )
    return found


def main() -> None:
    found = records()
    documents = [record["document"] for record in found]
    # 4
    vectors = embedding_model().embed_documents(documents)

    # 5
    shutil.rmtree(INDEX_DIR, ignore_errors=True)
    open_collection().add(
        ids=[record["id"] for record in found],
        documents=documents,
        embeddings=vectors,
        metadatas=[record["metadata"] for record in found],
    )
    print(
        f"Indexed {len(found)} chunks from {len({r['metadata']['url'] for r in found})} pages."
    )


if __name__ == "__main__":
    main()
