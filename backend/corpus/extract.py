from bs4 import BeautifulSoup

# 1
NOISE = ["script", "style", "noscript", "header", "footer", "nav", "svg", "form", "iframe"]
HEADINGS = {"h1": "# ", "h2": "## ", "h3": "### ", "h4": "#### "}
BLOCKS = ["div", "section", "article", "p", "ul", "ol", "li", "table", "tr", "td", "th", *HEADINGS]


def extract(html: str) -> tuple[str, str]:
    """Return the title and the readable text of a page."""
    soup = BeautifulSoup(html, "html.parser")
    title = soup.title.get_text(strip=True) if soup.title else ""
    for tag in soup(NOISE):
        tag.decompose()
    for tag in soup.find_all("br"):
        tag.replace_with(" ")

    # 2
    lines = []
    for block in soup.find_all(BLOCKS):
        if block.find(BLOCKS):
            continue
        text = " ".join(block.get_text(" ").split())
        if not text:
            continue
        # 3
        if block.name in HEADINGS:
            text = HEADINGS[block.name] + text
        elif block.name == "li":
            text = "- " + text
        if not lines or text != lines[-1]:
            lines.append(text)
    return title, "\n".join(lines)
