"""Quick check that both AI models are reachable and behave as expected.

    cd backend
    .venv\\Scripts\\python tests\\ai_check.py

1. Ollama embedding: must return EMBED_DIM (768) numbers.
2. Azure chat model: must return JSON matching a tiny Pydantic schema.
Never prints the API key.
"""
import sys
import time
from pathlib import Path
from typing import Literal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))  # so "import app..." works

from fastapi import HTTPException  # noqa: E402
from pydantic import BaseModel  # noqa: E402

from app.core.config import settings  # noqa: E402
from app.services.assistant import llm  # noqa: E402


class TinyAnswer(BaseModel):
    verdict: Literal["likely_covered", "not_covered", "unclear"]
    reason: str


def check_embed() -> bool:
    start = time.perf_counter()
    try:
        docs = llm.embed(["Hospitalisation for dengue is covered.", "Cosmetic surgery is excluded."], "document")
        query = llm.embed(["I was admitted to hospital with dengue fever"], "query")[0]
    except HTTPException as exc:
        print(f"  FAIL  Ollama embed: {exc.detail}")
        return False
    # cosine similarity: the dengue question should be closer to the dengue sentence
    def cos(a, b):
        dot = sum(x * y for x, y in zip(a, b))
        return dot / ((sum(x * x for x in a) ** 0.5) * (sum(y * y for y in b) ** 0.5))
    s_dengue, s_cosmetic = cos(query, docs[0]), cos(query, docs[1])
    ok = len(query) == settings.EMBED_DIM and s_dengue > s_cosmetic
    print(f"  {'OK  ' if ok else 'FAIL'}  Ollama embed: {len(query)} numbers "
          f"(expected {settings.EMBED_DIM}); similarity dengue={s_dengue:.3f} > cosmetic={s_cosmetic:.3f} "
          f"[{time.perf_counter() - start:.1f}s]")
    return ok


def check_chat() -> bool:
    start = time.perf_counter()
    try:
        answer = llm.chat_json(
            "You check insurance coverage. Use only the given text. Reply in the required JSON format.",
            "Policy text: 'In-patient hospitalisation for 24 hours or more is covered.'\n"
            "Situation: 'I was in hospital for 3 days with dengue.'",
            TinyAnswer,
        )
    except HTTPException as exc:
        print(f"  FAIL  Azure chat: {exc.detail}")
        return False
    except llm.LLMOutputError as exc:
        print(f"  FAIL  Azure chat: {exc}")
        return False
    print(f"  OK    Azure chat ({settings.AZURE_CHAT_DEPLOYMENT}): verdict={answer.verdict!r} "
          f"reason={answer.reason[:90]!r} [{time.perf_counter() - start:.1f}s]")
    return True


if __name__ == "__main__":
    print("AI check")
    results = [check_embed(), check_chat()]
    print("All AI checks passed." if all(results) else "Some AI checks FAILED.")
    sys.exit(0 if all(results) else 1)
