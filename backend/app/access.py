"""Who may open the socket.

There is one shared secret, CLIENT_TOKEN. The iOS app sends it in a header.
A browser cannot add headers to a WebSocket, so the web client trades the
token for a session cookie once, and the browser sends that cookie by itself.
"""

import hashlib
import hmac
import os
import secrets
import time

SESSION_COOKIE = "agent_chat_session"
SESSION_SECONDS = 12 * 60 * 60


def client_token() -> str | None:
    return os.environ.get("CLIENT_TOKEN") or None


# 1
def token_is_valid(token: str | None) -> bool:
    expected = client_token()
    if expected is None:
        return True
    return token is not None and secrets.compare_digest(token, expected)


# 2
def sign(expires: int, key: str) -> str:
    return hmac.new(key.encode(), str(expires).encode(), hashlib.sha256).hexdigest()


def new_session(now: float | None = None) -> str:
    expires = int(now or time.time()) + SESSION_SECONDS
    return f"{expires}.{sign(expires, client_token() or '')}"


# 3
def session_is_valid(session: str | None, now: float | None = None) -> bool:
    key = client_token()
    if key is None:
        return True
    expires, _, signature = (session or "").partition(".")
    if not expires.isdigit() or int(expires) < (now or time.time()):
        return False
    return hmac.compare_digest(signature, sign(int(expires), key))
