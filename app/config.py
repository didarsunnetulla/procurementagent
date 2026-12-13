from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # "mock" — local demo dataset, "goszakup" — live OWS API of goszakup.gov.kz
    data_source: Literal["mock", "goszakup"] = "mock"
    goszakup_api_url: str = "https://ows.goszakup.gov.kz/v3/graphql"
    goszakup_token: str = ""

    # LLM for the agent. "auto": Gemini if GEMINI_API_KEY is set, else Claude
    # if ANTHROPIC_API_KEY is set, else the rule-based fallback.
    llm_provider: Literal["auto", "gemini", "anthropic", "fallback"] = "auto"
    gemini_api_key: str = ""
    gemini_model: str = "gemini-flash-latest"
    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-5-5"
    agent_max_steps: int = 6


@lru_cache
def get_settings() -> Settings:
    return Settings()
