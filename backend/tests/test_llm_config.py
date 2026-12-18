import pytest

from app.ai import llm
from app.config import Settings


def _load_model_with(monkeypatch, settings):
    """Run the real get_chat_model() and capture what it asks LangChain for."""
    asked = {}
    monkeypatch.setenv("GROQ_API_KEY", "test-key")
    monkeypatch.setattr(llm, "get_settings", lambda: settings)
    monkeypatch.setattr(llm, "init_chat_model", lambda model, **kw: asked.update(model=model, kwargs=kw) or object())
    llm.get_chat_model.cache_clear()
    try:
        llm.get_chat_model()
    finally:
        llm.get_chat_model.cache_clear()
    return asked


def test_provider_default_temperature_is_used_unless_one_is_configured(monkeypatch):
    monkeypatch.delenv("LLM_TEMPERATURE", raising=False)

    asked = _load_model_with(monkeypatch, Settings(llm_model="groq:some-model", _env_file=None))

    assert asked == {"model": "groq:some-model", "kwargs": {}}


def test_configured_temperature_is_passed_to_the_model(monkeypatch):
    settings = Settings(llm_model="groq:some-model", llm_temperature=0.1, _env_file=None)

    assert _load_model_with(monkeypatch, settings)["kwargs"] == {"temperature": 0.1}


def test_unknown_provider_becomes_an_llm_error_with_a_fix_hint(monkeypatch):
    monkeypatch.setattr(llm, "get_settings", lambda: Settings(llm_model="nosuch:model", _env_file=None))
    llm.get_chat_model.cache_clear()

    with pytest.raises(llm.LLMError, match="LLM_MODEL"):
        llm.get_chat_model()


def test_default_model_is_a_groq_model(monkeypatch):
    monkeypatch.delenv("LLM_MODEL", raising=False)

    assert Settings(_env_file=None).llm_model.startswith("groq:")


def _real_model_with_key(monkeypatch, key):
    if key is None:
        monkeypatch.delenv("GROQ_API_KEY", raising=False)
    else:
        monkeypatch.setenv("GROQ_API_KEY", key)
    monkeypatch.setattr(llm, "get_settings", lambda: Settings(llm_model="groq:llama-3.3-70b-versatile", _env_file=None))
    llm.get_chat_model.cache_clear()
    try:
        return llm.get_chat_model()
    finally:
        llm.get_chat_model.cache_clear()


def test_missing_api_key_names_the_variable_to_set(monkeypatch):
    with pytest.raises(llm.LLMError, match="GROQ_API_KEY"):
        _real_model_with_key(monkeypatch, None)


def test_empty_api_key_from_an_unfilled_env_file_counts_as_missing(monkeypatch):
    # .env.example ships with "GROQ_API_KEY=" - the Groq client accepts an empty string.
    with pytest.raises(llm.LLMError, match="GROQ_API_KEY"):
        _real_model_with_key(monkeypatch, "  ")


def test_a_key_makes_the_groq_model_available(monkeypatch):
    assert type(_real_model_with_key(monkeypatch, "any-key")).__name__ == "ChatGroq"
