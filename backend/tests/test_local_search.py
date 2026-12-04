import asyncio

from langchain_core.embeddings import DeterministicFakeEmbedding

from app.tools.local import LocalSearch, open_collection
from app.tools.search import SearchResult
from corpus.chunk import split
from evaluation.retrieval import expected_urls, rank
from tests.fakes import FakeSearch


# 1
def test_a_heading_starts_a_new_chunk_once_there_is_enough_text():
    text = "# Tarjetas\nuno dos tres\n## Requisitos\ncuatro cinco seis\n## Costos\nsiete"

    assert split(text, size=100, min_size=10) == [
        "# Tarjetas\nuno dos tres",
        "## Requisitos\ncuatro cinco seis",
        "## Costos\nsiete",
    ]
    # Short sections stay together.
    assert split(text, size=100, min_size=50) == [
        "# Tarjetas\nuno dos tres\n## Requisitos\ncuatro cinco seis\n## Costos\nsiete",
    ]


def test_a_long_section_is_cut_and_keeps_its_heading():
    chunks = split("## Comisiones\n" + "palabra " * 60, size=200, min_size=50)

    assert len(chunks) == 3
    assert all(chunk.startswith("## Comisiones\n") for chunk in chunks)
    assert all(len(chunk) <= 220 for chunk in chunks)


# 2
def test_local_search_returns_the_closest_chunk_with_its_page(tmp_path):
    embeddings = DeterministicFakeEmbedding(size=8)
    documents = ["Requisitos de la tarjeta", "Horario de atención", "Seguro de auto"]
    collection = open_collection(tmp_path)
    collection.add(
        ids=["a", "b", "c"],
        documents=documents,
        embeddings=embeddings.embed_documents(documents),
        metadatas=[
            {"url": f"https://www.banamex.com/{name}", "title": name.title(), "section": "x"}
            for name in ("tarjetas", "telefonos", "seguros")
        ],
    )
    search = LocalSearch(embeddings, collection)

    results = asyncio.run(search.search("Horario de atención", max_results=2))

    assert len(results) == 2
    assert results[0] == SearchResult(
        title="Telefonos", url="https://www.banamex.com/telefonos", content="Horario de atención"
    )


# 3
def test_expected_urls_follow_the_redirects_in_the_manifest():
    manifest = {
        "https://www.banamex.com/es/a.html": {"final_url": "https://www.banamex.com/a"},
    }
    reference = "Más información: https://www.banamex.com/es/a.html. Y https://otro.example/x"

    assert expected_urls(reference, manifest) == {"https://www.banamex.com/a"}


def test_rank_is_the_position_of_the_expected_page():
    search = FakeSearch()

    assert asyncio.run(rank(search, "France", {"https://example.com/france"})) == 1
    assert asyncio.run(rank(search, "France", {"https://example.com/spain"})) is None
