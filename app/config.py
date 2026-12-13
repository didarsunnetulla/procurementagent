from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # "mock" — local demo dataset, "goszakup" — live OWS API of goszakup.gov.kz
    data_source: Literal["mock", "goszakup"] = "mock"
    goszakup_api_url: str = "https://ows.goszakup.gov.kz/v3/graphql"
    goszakup_token: str = ""

    # LLM for the agent. "auto" picks the first key that is set:
    # OPENAI_API_KEY (any OpenAI-compatible API, Groq by default) → GEMINI_API_KEY
    # → ANTHROPIC_API_KEY → rule-based fallback.
    llm_provider: Literal["auto", "openai", "gemini", "anthropic", "fallback"] = "auto"
    openai_api_key: str = Field("", validation_alias=AliasChoices("GROQ_API_KEY", "OPENAI_API_KEY"))
    openai_base_url: str = "https://api.groq.com/openai/v1"
    openai_model: str = "openai/gpt-oss-120b"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-5-5"
    agent_max_steps: int = 6


@lru_cache
def get_settings() -> Settings:
    return Settings()
