"""Ask the agent one question from a terminal and print what comes back.

Usage: python scripts/ask.py <socket address> "<question>"
Set CLIENT_TOKEN in the environment when the server requires a token.
"""

import asyncio
import json
import os
import sys

import websockets


# The card's content as plain text: every Text in order, with button labels marked.
def card_text(components: list[dict]) -> str:
    button_labels = {
        part.get("child") for part in components if part["component"] == "Button"
    }
    lines = []
    for part in components:
        if part["component"] == "Text":
            mark = "[botón] " if part["id"] in button_labels else ""
            lines.append(mark + part.get("text", ""))
    return "\n".join("         " + line for line in "\n".join(lines).splitlines())


async def ask(address: str, question: str) -> None:
    token = os.environ.get("CLIENT_TOKEN")
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    async with websockets.connect(address, additional_headers=headers) as socket:
        await socket.send(
            json.dumps(
                {"type": "user_message", "thread_id": "terminal", "text": question}
            )
        )
        async for raw in socket:
            event = json.loads(raw)
            kind = event["type"]
            if kind == "step":
                print(f"  step   {event['summary']}")
            elif kind == "text":
                print(f"  text   {event['text']}")
            elif kind == "a2ui":
                components = event["messages"][0]["createSurface"]["components"]
                print(f"  a2ui   {[part['component'] for part in components]}")
                print(card_text(components))
            elif kind == "error":
                print(f"  error  {event['message']}")
            if kind in ("run_finished", "error"):
                return


if __name__ == "__main__":
    asyncio.run(ask(sys.argv[1], sys.argv[2]))
