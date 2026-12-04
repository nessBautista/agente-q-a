import json
import re
from pathlib import Path

from corpus.collect import allowed, read_urls, slug
from corpus.extract import extract

BACKEND = Path(__file__).parent.parent

PAGE = """
<html><head><title>Crédito Personal | Banamex</title><script>track()</script></head>
<body>
  <header><a href="/">Inicio</a></header>
  <h1>Crédito <span>Personal</span></h1>
  <div>Obtén un monto de <b>hasta</b> $750,000</div>
  <ul><li>Tener entre 21 y 79 años</li><li>Ingreso mínimo de $8,000</li></ul>
  <footer>Aviso de privacidad</footer>
</body></html>
"""


# 1
def test_extract_keeps_the_content_and_drops_the_noise():
    title, text = extract(PAGE)

    assert title == "Crédito Personal | Banamex"
    assert text.splitlines() == [
        "# Crédito Personal",
        "Obtén un monto de hasta $750,000",
        "- Tener entre 21 y 79 años",
        "- Ingreso mínimo de $8,000",
    ]


# 2
def test_urls_are_read_with_their_section():
    text = "# a comment\n\n## Cuentas\nhttps://www.banamex.com/a\n## Seguros\nhttps://www.banamex.com/b\n"

    assert read_urls(text) == [
        ("Cuentas", "https://www.banamex.com/a"),
        ("Seguros", "https://www.banamex.com/b"),
    ]


def test_a_slug_is_a_safe_file_name():
    assert slug("https://www.banamex.com/es/personas/creditos/credito-personal.html") == (
        "es-personas-creditos-credito-personal"
    )
    assert slug("https://www.banamex.com") == "inicio"


# 3
class AllowEverything:
    def can_fetch(self, agent: str, url: str) -> bool:
        return True


def test_pdf_and_xls_files_are_never_collected():
    robots = AllowEverything()

    assert allowed(robots, "https://www.banamex.com/personas/cuentas")
    assert not allowed(robots, "https://www.banamex.com/resources/pdf/folleto.PDF")
    assert not allowed(robots, "https://www.banamex.com/tarifas.xls")


# 4
def test_every_reference_url_is_in_the_list():
    dataset = json.loads(
        (BACKEND / "evaluation/data/preguntas_prueba.json").read_text(encoding="utf-8")
    )
    listed = {url for _, url in read_urls((BACKEND / "corpus/urls.txt").read_text(encoding="utf-8"))}

    for row in dataset:
        for url in re.findall(r"https?://\S+", row["respuesta_referencia"]):
            assert url.rstrip(".,") in listed, f"Question {row['id']}: {url} is not in urls.txt"
