# 1
FROM python:3.12-slim-bookworm AS base
COPY --from=ghcr.io/astral-sh/uv:0.12.7 /uv /usr/local/bin/uv
ENV UV_PROJECT_ENVIRONMENT=/opt/venv PATH="/opt/venv/bin:$PATH" PYTHONUNBUFFERED=1
WORKDIR /app
COPY pyproject.toml uv.lock ./

# 2
FROM base AS dev
RUN uv sync --locked --no-cache
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# LangGraph Studio's local server, for `just lang-studio`. Kept out of the
# lockfile so it cannot change what the chat runs.
FROM dev AS studio
RUN uv pip install --python /opt/venv/bin/python --no-cache "langgraph-cli[inmem]"
CMD ["langgraph", "dev", "--host", "0.0.0.0", "--port", "2024", "--no-browser", "--allow-blocking"]

# 3
FROM base AS prod
RUN uv sync --locked --no-dev --no-cache
COPY app ./app
COPY index ./index
COPY web_dist ./web_dist
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
