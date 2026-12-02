"""The ONLY file that talks to AI models.

- embed():     turns text into 768 numbers ("embeddings") using nomic-embed-text on the local Ollama server.
               Texts with similar meaning get similar numbers, which is how we find relevant chunks.
- chat_json(): asks gpt-4.1-nano on Azure AI Foundry a question and gets back JSON that must match a
               Pydantic model ("structured output"), so the reply is always in a shape our code can read.

If a model cannot be reached we raise a 503 error ("service unavailable") — the rest of the app keeps working.
"""
import logging
from functools import lru_cache
from typing import Literal, TypeVar

import httpx
from fastapi import HTTPException, status
from openai import APIConnectionError, APIStatusError, APITimeoutError, OpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from app.core.config import settings

log = logging.getLogger(__name__)
Model = TypeVar("Model", bound=BaseModel)

EMBED_BATCH_SIZE = 32
# nomic-embed-text was trained with these prefixes; using them makes search noticeably better
PREFIXES = {"document": "search_document: ", "query": "search_query: "}


class LLMOutputError(Exception):
    """The chat model answered, but twice in a row not in the required JSON shape."""


def unavailable(message: str) -> HTTPException:
    return HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, message)


# ---------- Embeddings (Ollama) ----------
def embed(texts: list[str], kind: Literal["document", "query"]) -> list[list[float]]:
    """Returns one list of EMBED_DIM numbers per text. Sends texts in batches to keep requests small."""
    vectors: list[list[float]] = []
    prefix = PREFIXES[kind]
    try:
        with httpx.Client(base_url=settings.OLLAMA_URL, timeout=120) as client:
            for start in range(0, len(texts), EMBED_BATCH_SIZE):
                batch = [prefix + t for t in texts[start:start + EMBED_BATCH_SIZE]]
                response = client.post("/api/embed", json={"model": settings.OLLAMA_EMBED_MODEL, "input": batch})
                response.raise_for_status()
                vectors.extend(response.json()["embeddings"])
    except httpx.HTTPStatusError as exc:
        raise unavailable(f"Embedding model error ({exc.response.status_code}). Is "
                          f"'{settings.OLLAMA_EMBED_MODEL}' pulled in Ollama?") from exc
    except httpx.HTTPError as exc:
        raise unavailable("The Policy Help assistant is offline: cannot reach Ollama at "
                          f"{settings.OLLAMA_URL}.") from exc
    if any(len(v) != settings.EMBED_DIM for v in vectors):
        raise unavailable(f"Embedding size mismatch: expected {settings.EMBED_DIM} numbers per text.")
    return vectors


# ---------- Chat with structured output (Azure AI Foundry) ----------
def _base_url(endpoint: str) -> str:
    """The openai library needs the base address (…/openai/v1). Accept a full call URL too."""
    url = endpoint.strip().rstrip("/")
    for suffix in ("/responses", "/chat/completions"):
        if url.endswith(suffix):
            url = url[: -len(suffix)]
    return url


@lru_cache(maxsize=1)
def _client() -> OpenAI:
    if not settings.AZURE_FOUNDRY_ENDPOINT or not settings.AZURE_FOUNDRY_API_KEY:
        raise unavailable("The Policy Help assistant is not configured (Azure settings missing in .env).")
    return OpenAI(base_url=_base_url(settings.AZURE_FOUNDRY_ENDPOINT),
                  api_key=settings.AZURE_FOUNDRY_API_KEY, timeout=60, max_retries=1)


def chat_json(system: str, user: str, schema: type[Model]) -> Model:
    """Asks the chat model and returns a validated `schema` object.
    The JSON schema sent to the model is generated from the Pydantic class. Retries once if the answer
    does not validate; then raises LLMOutputError so the caller can fall back to a safe answer."""
    messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    for attempt in (1, 2):
        try:
            completion = _client().chat.completions.parse(
                model=settings.AZURE_CHAT_DEPLOYMENT,
                messages=messages,
                response_format=schema,  # → JSON schema built from the Pydantic model (strict mode)
                temperature=0,           # same question → same answer, as far as possible
            )
            parsed = completion.choices[0].message.parsed
            if parsed is not None:
                return schema.model_validate(parsed.model_dump())  # validate once more with Pydantic
            log.warning("Chat model returned no parsable answer (attempt %s)", attempt)
        except (APIConnectionError, APITimeoutError) as exc:
            raise unavailable("The Policy Help assistant is offline: cannot reach the Azure chat model.") from exc
        except APIStatusError as exc:
            # Never include the API key or the full response in logs
            log.warning("Azure chat model returned HTTP %s", exc.status_code)
            if exc.status_code in (401, 403, 404):
                raise unavailable(f"The Azure chat model rejected the request (HTTP {exc.status_code}). "
                                  "Check AZURE_FOUNDRY_ENDPOINT / AZURE_CHAT_DEPLOYMENT / the key.") from exc
            if attempt == 2:
                raise unavailable(f"The Azure chat model is unavailable (HTTP {exc.status_code}).") from exc
        except (ValidationError, ValueError, OpenAIError) as exc:  # bad JSON, cut-off answer, content filter...
            log.warning("Chat model answer failed validation (attempt %s): %s", attempt, type(exc).__name__)
    raise LLMOutputError("Model did not return valid structured output")
