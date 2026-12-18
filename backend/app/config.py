from functools import lru_cache

from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# Provider SDKs (Gemini, Groq, OpenAI...) read their API keys straight from
# os.environ, so .env has to be exported, not just parsed into Settings.
load_dotenv()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "sqlite:///./jobportal.db"
    secret_key: str = "dev-only-secret-change-me-before-deploying-0000"
    access_token_expire_minutes: int = 60 * 24
    cors_origins: str = "http://localhost:5173"

    # "<provider>:<model>" as understood by langchain.chat_models.init_chat_model
    llm_model: str = "groq:llama-3.3-70b-versatile"
    # None = the provider's default. Lower (e.g. 0.2) gives more repeatable scores,
    # but some newer models are tuned for their default, so it is opt-in.
    llm_temperature: float | None = None

    max_resume_mb: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()
