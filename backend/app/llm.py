import os

from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings


def chat_model() -> BaseChatModel:
    return ChatOpenAI(
        model=os.environ.get("LLM_MODEL", "anthropic/claude-sonnet-5.5"),
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ.get("OPENROUTER_API_KEY") or "missing",
    )


def judge_model() -> BaseChatModel:
    return ChatOpenAI(
        model=os.environ.get("JUDGE_MODEL", "openai/gpt-5.1"),
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ.get("OPENROUTER_API_KEY") or "missing",
        temperature=0,
    )


# The index and the queries must use the same model. Changing it means
# rebuilding the index with `just index`.
EMBEDDING_MODEL = "openai/text-embedding-3-small"


def embedding_model() -> Embeddings:
    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ.get("OPENROUTER_API_KEY") or "missing",
        # Send plain text. The default sends token numbers, which only OpenAI accepts.
        check_embedding_ctx_length=False,
    )
