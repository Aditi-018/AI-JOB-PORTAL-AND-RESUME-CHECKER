"""One place that knows which LLM the app talks to.

Everything else calls `llm.get_chat_model()`, so switching provider is a change
to LLM_MODEL in .env (and installing that provider's langchain package).
"""

import os
import re
from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models.chat_models import BaseChatModel

from ..config import get_settings


RATE_LIMIT_MESSAGE = "The AI provider's rate limit was reached. Wait a minute and try again."
BAD_KEY_MESSAGE = "The AI provider rejected the API key. Check the key in backend/.env and restart the backend."
GENERIC_MESSAGE = "The AI model could not complete this request. Try again in a moment."

# Which environment variable holds the key for each provider prefix in LLM_MODEL.
_KEY_VARIABLES = {
    "groq": ("GROQ_API_KEY",),
    "google_genai": ("GOOGLE_API_KEY", "GEMINI_API_KEY"),
    "openai": ("OPENAI_API_KEY",),
}


class LLMError(Exception):
    """The AI model is unavailable or returned something unusable."""


def is_rate_limit(exc: Exception) -> bool:
    """Free tiers (Groq, Gemini) cap requests and tokens per minute and per day."""
    if getattr(exc, "status_code", None) == 429:
        return True
    return re.search(r"\b429\b|rate.?limit", str(exc), re.IGNORECASE) is not None


def is_bad_key(exc: Exception) -> bool:
    if getattr(exc, "status_code", None) in (401, 403):
        return True
    return re.search(r"\b401\b|invalid.?api.?key|unauthorized", str(exc), re.IGNORECASE) is not None


def is_permanent(exc: Exception) -> bool:
    """Errors that an immediate retry cannot fix."""
    return is_rate_limit(exc) or is_bad_key(exc)


def user_message(exc: Exception) -> str:
    """What to tell the user. Provider error text is logged, never shown."""
    if is_rate_limit(exc):
        return RATE_LIMIT_MESSAGE
    if is_bad_key(exc):
        return BAD_KEY_MESSAGE
    return GENERIC_MESSAGE


def _missing_key_variable(model: str) -> str | None:
    """Some clients (Groq) accept an empty key and only fail on the first request,
    so check up front. An unfilled .env line like "GROQ_API_KEY=" counts as missing."""
    names = _KEY_VARIABLES.get(model.split(":", 1)[0])
    if names and not any(os.environ.get(name, "").strip() for name in names):
        return names[0]
    return None


@lru_cache
def get_chat_model() -> BaseChatModel:
    settings = get_settings()
    if variable := _missing_key_variable(settings.llm_model):
        raise LLMError(f"{variable} is not set. Add your key to backend/.env and restart the backend.")
    options = {} if settings.llm_temperature is None else {"temperature": settings.llm_temperature}
    try:
        return init_chat_model(settings.llm_model, **options)
    except Exception as exc:  # missing API key, unknown provider, package not installed
        raise LLMError(
            f"AI model '{settings.llm_model}' is not available. "
            "Check LLM_MODEL and the provider's API key in backend/.env."
        ) from exc
