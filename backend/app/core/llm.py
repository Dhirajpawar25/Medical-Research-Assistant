"""LLM helpers for hosted and local inference providers."""

import asyncio
import logging
from functools import lru_cache
from typing import Any

import requests

from app.core.config import get_settings

logger = logging.getLogger(__name__)


@lru_cache()
def get_llm() -> Any:
    """Create the configured LLM client."""
    settings = get_settings()
    provider = settings.LLM_PROVIDER.lower().strip()

    if provider == "ollama":
        try:
            from langchain_ollama import OllamaLLM
            return OllamaLLM(
                model=settings.LLM_MODEL,
                base_url=settings.LLM_BASE_URL,
                temperature=settings.LLM_TEMPERATURE,
            )
        except ImportError:
            logger.warning("langchain_ollama not installed, falling back to openai-compatible")
            return "openai-compatible"

    return "openai-compatible"


def _generate_openai_compatible(prompt: str) -> str:
    """Generate text from an OpenAI-compatible hosted LLM endpoint."""
    settings = get_settings()

    if not settings.LLM_API_KEY:
        raise ValueError("LLM_API_KEY is required for hosted LLM providers")

    base_url = settings.LLM_BASE_URL.rstrip("/")
    response = requests.post(
        f"{base_url}/chat/completions",
        headers={
            "Authorization": f"Bearer {settings.LLM_API_KEY}",
            "Content-Type": "application/json",
        },
        json={
            "model": settings.LLM_MODEL,
            "messages": [
                {"role": "user", "content": prompt},
            ],
            "temperature": settings.LLM_TEMPERATURE,
        },
        timeout=settings.API_TIMEOUT,
    )
    response.raise_for_status()
    payload = response.json()
    return payload["choices"][0]["message"]["content"]


async def generate_text(prompt: str) -> str:
    """Generate text from the configured LLM."""
    llm = get_llm()

    # Check if it's an OllamaLLM instance (handle case where import failed)
    if hasattr(llm, 'invoke') and llm.__class__.__name__ == 'OllamaLLM':
        response = await asyncio.to_thread(llm.invoke, prompt)
        return response if isinstance(response, str) else str(response)

    if llm == "openai-compatible":
        return await asyncio.to_thread(_generate_openai_compatible, prompt)

    raise ValueError("Unsupported LLM provider configuration")
