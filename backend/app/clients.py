"""OpenAI and Pinecone clients, shared by ingestion and answering."""
import logging

from openai import OpenAI
from pinecone import Pinecone

from app import config

openai_client = OpenAI(api_key=config.OPENAI_API_KEY, timeout=20, max_retries=2)
index = Pinecone(api_key=config.PINECONE_API_KEY).Index(config.PINECONE_INDEX)


def log_usage(call: str, response) -> None:
    """Token counts as reported by OpenAI. Embedding calls have no output tokens."""
    usage = response.usage
    logging.getLogger("usage").info(
        "TOKENS    %-9s %s  input=%d output=%d total=%d",
        call, response.model, usage.prompt_tokens,
        getattr(usage, "completion_tokens", 0), usage.total_tokens)


def embed(texts: list[str]) -> list[list[float]]:
    """Same model for KB chunks and questions, so the vectors are comparable."""
    response = openai_client.embeddings.create(model=config.EMBED_MODEL, input=texts)
    log_usage("embedding", response)
    return [item.embedding for item in response.data]
