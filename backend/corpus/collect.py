"""Download the pages listed in urls.txt and keep a local copy of each.

Usage: python -m corpus.collect
"""

import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from urllib.robotparser import RobotFileParser

import httpx

from corpus.extract import extract

HERE = Path(__file__).parent
MANIFEST = HERE / "manifest.json"
USER_AGENT = "agent-chat-evaluation-exercise/0.1 (prototipo no oficial)"
DELAY_SECONDS = 3
# robots.txt also says "Disallow: /*.pdf$" and "/*.xls$". Python's parser does
# not understand wildcards, so those two rules are applied here.
FORBIDDEN_ENDINGS = (".pdf", ".xls")


# 1
def read_urls(text: str) -> list[tuple[str, str]]:
    section, urls = "General", []
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("## "):
            section = line[3:]
        elif line and not line.startswith("#"):
            urls.append((section, line))
    return urls


# 2
def slug(url: str) -> str:
    path = re.sub(r"\.html?$", "", urlparse(url).path.strip("/"))
    return re.sub(r"[^a-z0-9]+", "-", path.lower()).strip("-") or "inicio"


def allowed(robots: RobotFileParser, url: str) -> bool:
    path = urlparse(url).path.lower()
    return not path.endswith(FORBIDDEN_ENDINGS) and robots.can_fetch(USER_AGENT, url)


def main() -> None:
    (HERE / "raw").mkdir(exist_ok=True)
    (HERE / "pages").mkdir(exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}

    # 3
    robots = RobotFileParser("https://www.banamex.com/robots.txt")
    robots.read()

    with httpx.Client(
        headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=30
    ) as client:
        for section, url in read_urls((HERE / "urls.txt").read_text(encoding="utf-8")):
            name = slug(url)
            # 4
            if manifest.get(url, {}).get("status") == 200:
                print(f"ya está   {url}")
                continue
            if not allowed(robots, url):
                print(f"prohibida {url}")
                continue

            # 5
            time.sleep(DELAY_SECONDS)
            response = client.get(url)
            entry = {
                "section": section,
                "status": response.status_code,
                "final_url": str(response.url),
                "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            }
            if response.status_code == 200:
                title, text = extract(response.text)
                (HERE / "raw" / f"{name}.html").write_text(response.text, encoding="utf-8")
                (HERE / "pages" / f"{name}.md").write_text(text + "\n", encoding="utf-8")
                entry |= {"title": title, "file": f"pages/{name}.md", "characters": len(text)}
            manifest[url] = entry
            # 6
            MANIFEST.write_text(
                json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
            print(f"{response.status_code}       {url}  ({entry.get('characters', 0)} caracteres)")


if __name__ == "__main__":
    main()
